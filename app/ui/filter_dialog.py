"""
Gelişmiş filtreleme ayarları diyaloğu.
"""
import customtkinter as ctk
from app.ui.theme import COLORS, FONTS, CORNER_RADIUS, PAD
from app.core.filter_engine import FilterRule, OPERATORS

OP_DISPLAY_MAP = {
    "==": "Eşittir",
    "!=": "Eşit Değildir",
    ">=": "Büyük Eşittir",
    "<=": "Küçük Eşittir",
    ">": "Büyüktür",
    "<": "Küçüktür",
    "içerir": "İçerir",
    "ile başlar": "İle Başlar",
    "ile biter": "İle Biter"
}
DISPLAY_TO_OP = {v: k for k, v in OP_DISPLAY_MAP.items()}



class FilterDialog(ctk.CTkToplevel):
    def __init__(self, master, column_names, participants, current_rules, on_apply, **kwargs):
        super().__init__(master, **kwargs)
        self.column_names = column_names
        self.participants = participants
        self.current_rules = current_rules
        self.on_apply = on_apply
        self.title("Gelişmiş Filtreleme Ayarları")
        self.geometry("540x480")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["bg_dark"])
        self.grab_set()       # Modal diyalog
        self.lift()

        # Kopya kural listesi
        self._rules = [FilterRule(r.field, r.operator, r.value) for r in current_rules]

        # Sütun isimlerini kullanıcı dostu yapmak için sözlük
        self._col_to_display = {c: c.replace("_", " ") for c in self.column_names}
        self._display_to_col = {v: k for k, v in self._col_to_display.items()}

        # Sütun değerlerini analiz et
        self._analyze_columns()

        self._build_ui()

    def _analyze_columns(self):
        """
        Her sütunun benzersiz değerlerini analiz eder.
        Eğer benzersiz değer sayısı 40'tan az ve toplam katılımcı sayısının %15'inden azsa (veya 15'ten azsa),
        o sütun 'seçilebilir' (kategorik) olarak belirlenir.
        """
        self._categorical_data = {}  # field -> list of unique values
        
        total_count = len(self.participants)
        if total_count == 0:
            return

        for col in self.column_names:
            unique_vals = set()
            for p in self.participants:
                val = str(p.fields.get(col, "")).strip()
                if val:
                    unique_vals.add(val)
            
            num_unique = len(unique_vals)
            
            # Kategorik eşiği
            is_categorical = num_unique <= 40 and (num_unique / total_count <= 0.15 or num_unique <= 15)
            
            if is_categorical:
                self._categorical_data[col] = sorted(list(unique_vals))

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)  # Kurallar listesi esnek

        # ── Başlık ──
        ctk.CTkLabel(
            self, text="🔍  Gelişmiş Filtreleme Ayarları",
            font=FONTS["heading"], text_color=COLORS["text_primary"]
        ).grid(row=0, column=0, pady=(16, 8))

        # ── Kural Ekleme Formu ──
        form_frame = ctk.CTkFrame(
            self, fg_color=COLORS["bg_card"], corner_radius=CORNER_RADIUS,
            border_width=1, border_color=COLORS["border"]
        )
        form_frame.grid(row=1, column=0, sticky="ew", padx=PAD, pady=6)
        form_frame.grid_columnconfigure((0, 1, 2), weight=1)

        # 1. Kolon Seçimi
        ctk.CTkLabel(
            form_frame, text="Filtrelenecek Alan", font=FONTS["small"],
            text_color=COLORS["text_secondary"]
        ).grid(row=0, column=0, sticky="w", padx=10, pady=(6, 2))
        
        self._col_combo = ctk.CTkComboBox(
            form_frame, values=list(self._display_to_col.keys()), font=FONTS["body"],
            state="readonly", height=32, fg_color=COLORS["bg_input"],
            border_color=COLORS["border"], button_color=COLORS["border"],
            command=self._on_column_changed
        )
        self._col_combo.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="ew")

        # 2. Operatör Seçimi
        self._op_label = ctk.CTkLabel(
            form_frame, text="Arama Tipi", font=FONTS["small"],
            text_color=COLORS["text_secondary"]
        )
        self._op_label.grid(row=0, column=1, sticky="w", padx=10, pady=(6, 2))
        
        self._op_combo = ctk.CTkComboBox(
            form_frame, values=list(OP_DISPLAY_MAP.values()), font=FONTS["body"],
            state="readonly", height=32, fg_color=COLORS["bg_input"],
            border_color=COLORS["border"], button_color=COLORS["border"]
        )
        self._op_combo.grid(row=1, column=1, padx=10, pady=(0, 10), sticky="ew")
        self._op_combo.set("İçerir")

        # 3. Değer
        ctk.CTkLabel(
            form_frame, text="Aranan Kelime / Seçiminiz", font=FONTS["small"],
            text_color=COLORS["text_secondary"]
        ).grid(row=0, column=2, sticky="w", padx=10, pady=(6, 2))

        val_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        val_frame.grid(row=1, column=2, padx=10, pady=(0, 10), sticky="ew")
        val_frame.grid_columnconfigure(0, weight=1)

        self._val_entry = ctk.CTkEntry(
            val_frame, placeholder_text="Arama metni veya sayı...",
            font=FONTS["body"], height=32, fg_color=COLORS["bg_input"],
            border_color=COLORS["border"]
        )
        self._val_entry.bind("<Return>", lambda e: self._add_rule())

        self._val_combo = ctk.CTkComboBox(
            val_frame, values=[], font=FONTS["body"],
            state="readonly", height=32, fg_color=COLORS["bg_input"],
            border_color=COLORS["border"], button_color=COLORS["border"]
        )
        
        self._current_input_type = "entry"

        ctk.CTkButton(
            val_frame, text="➕", width=32, height=32, corner_radius=6,
            fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
            font=("Segoe UI", 12, "bold"), command=self._add_rule
        ).grid(row=0, column=1, padx=(4, 0))

        # İlk sütun değişim durumunu kontrol et ve doğru widget'ı yerleştir
        if self.column_names:
            self._col_combo.set(self.column_names[0])
            self._on_column_changed(self.column_names[0])
        else:
            self._val_entry.grid(row=0, column=0, sticky="ew")

        # ── Bilgi ve Etiket ──
        list_label_frame = ctk.CTkFrame(self, fg_color="transparent")
        list_label_frame.grid(row=2, column=0, sticky="ew", padx=PAD, pady=(6, 2))
        list_label_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            list_label_frame, text="Adayların sağlaması gereken koşullar:",
            font=FONTS["small"], text_color=COLORS["text_secondary"]
        ).grid(row=0, column=0, sticky="w")

        # ── Scrollable Kurallar Listesi ──
        self._rules_scroll = ctk.CTkScrollableFrame(
            self, fg_color=COLORS["bg_card"], corner_radius=CORNER_RADIUS,
            border_width=1, border_color=COLORS["border"]
        )
        self._rules_scroll.grid(row=3, column=0, sticky="nsew", padx=PAD, pady=(0, 12))
        self._rules_scroll.grid_columnconfigure(0, weight=1)

        # ── Butonlar ──
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=4, column=0, sticky="ew", padx=PAD, pady=(0, PAD))
        btn_frame.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btn_frame, text="İptal", height=40, corner_radius=8,
            fg_color=COLORS["bg_input"], hover_color=COLORS["bg_card2"],
            text_color=COLORS["text_secondary"], font=FONTS["body"],
            command=self.destroy
        ).grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self._apply_btn = ctk.CTkButton(
            btn_frame, text="💾  Filtreyi Uygula", height=40, corner_radius=8,
            fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
            font=FONTS["body"], command=self._save
        )
        self._apply_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        # Arayüz tamamen kurulduktan sonra kuralları ve butonu yenile
        self._refresh_rules_list()

    def _on_column_changed(self, selected_display_col):
        """Kolon değiştiğinde eğer kategorikse Değer alanını combo'ya, değilse entry'ye çevirir."""
        selected_col = self._display_to_col.get(selected_display_col, selected_display_col)

        if selected_col in self._categorical_data:
            self._val_entry.grid_remove()
            
            unique_vals = self._categorical_data[selected_col]
            self._val_combo.configure(values=unique_vals)
            if unique_vals:
                self._val_combo.set(unique_vals[0])
            
            self._val_combo.grid(row=0, column=0, sticky="ew")
            self._current_input_type = "combo"
            self._op_combo.set("Eşittir")
            self._op_label.grid_remove()
            self._op_combo.grid_remove()
        else:
            self._val_combo.grid_remove()
            self._val_entry.grid(row=0, column=0, sticky="ew")
            self._current_input_type = "entry"
            self._op_combo.set("İçerir")
            self._op_label.grid(row=0, column=1, sticky="w", padx=10, pady=(6, 2))
            self._op_combo.grid(row=1, column=1, padx=10, pady=(0, 10), sticky="ew")

    def _add_rule(self):
        display_col = self._col_combo.get().strip()
        col = self._display_to_col.get(display_col, display_col)
        display_op = self._op_combo.get().strip()
        op = DISPLAY_TO_OP.get(display_op, "==")
        
        if self._current_input_type == "combo":
            val = self._val_combo.get().strip()
        else:
            val = self._val_entry.get().strip()

        if not col or not val:
            return

        self._rules.append(FilterRule(col, op, val))
        if self._current_input_type == "entry":
            self._val_entry.delete(0, "end")
        self._refresh_rules_list()

    def _remove_rule(self, index):
        if 0 <= index < len(self._rules):
            self._rules.pop(index)
        self._refresh_rules_list()

    def _rules_changed(self) -> bool:
        if len(self._rules) != len(self.current_rules):
            return True
        for r1, r2 in zip(self._rules, self.current_rules):
            if r1.field != r2.field or r1.operator != r2.operator or r1.value != r2.value:
                return True
        return False

    def _refresh_rules_list(self):
        for w in self._rules_scroll.winfo_children():
            w.destroy()

        if hasattr(self, "_apply_btn"):
            has_changed = self._rules_changed()
            if not self._rules and len(self.current_rules) > 0:
                text_val = "🗑️ Filtreyi Temizle"
            else:
                text_val = "💾  Filtreyi Uygula"

            if has_changed:
                self._apply_btn.configure(
                    state="normal",
                    fg_color=COLORS["accent"],
                    hover_color=COLORS["accent_hover"],
                    text_color="#FFFFFF",
                    text=text_val
                )
            else:
                self._apply_btn.configure(
                    state="disabled",
                    fg_color=COLORS["bg_input"],
                    text_color=COLORS["text_secondary"],
                    text=text_val
                )

        if not self._rules:
            ctk.CTkLabel(
                self._rules_scroll, text="Aşağıdaki şartları sağlayan adaylar kuraya dahil edilecektir:\n(Şu an kural yok, herkes dahil edilecek)",
                font=FONTS["body"], text_color=COLORS["text_muted"]
            ).grid(row=0, column=0, pady=30, padx=20)
            return

        from collections import defaultdict
        groups = defaultdict(list)
        for idx, rule in enumerate(self._rules):
            groups[rule.field].append((idx, rule))

        row_counter = 0
        for field, rules_list in groups.items():
            # Grup kutusu
            group_frame = ctk.CTkFrame(self._rules_scroll, fg_color=COLORS["bg_card2"], corner_radius=6, border_width=1, border_color=COLORS["border"])
            group_frame.grid(row=row_counter, column=0, sticky="ew", padx=4, pady=4)
            group_frame.grid_columnconfigure(0, weight=1)
            row_counter += 1

            display_field = self._col_to_display.get(field, field)
            has_or = any(r.operator == "==" for _, r in rules_list) and len(rules_list) > 1
            extra_text = " (Aşağıdakilerden herhangi biri olabilir)" if has_or else ""
            header_text = f"📌 {display_field}{extra_text}"

            # Başlık
            ctk.CTkLabel(group_frame, text=header_text, font=FONTS["heading"], text_color=COLORS["accent_alt"]).grid(row=0, column=0, sticky="w", padx=10, pady=(6, 2))

            for i, (idx, rule) in enumerate(rules_list):
                if i > 0 and rule.operator != "==":
                    ctk.CTkLabel(group_frame, text="── VE ──", font=("Segoe UI", 11, "italic"), text_color=COLORS["text_muted"]).grid(row=i*2, column=0, pady=2)

                rf = ctk.CTkFrame(group_frame, fg_color=COLORS["bg_input"], corner_radius=6)
                rf.grid(row=i*2 + 1, column=0, sticky="ew", padx=8, pady=4)
                rf.grid_columnconfigure(0, weight=1)

                if rule.operator == "==":
                    rule_text = f"· {rule.value}"
                else:
                    op_text = OP_DISPLAY_MAP.get(rule.operator, rule.operator).lower()
                    rule_text = f"· {op_text}  \"{rule.value}\""
                ctk.CTkLabel(
                    rf, text=rule_text, font=FONTS["body"], text_color=COLORS["text_primary"], anchor="w"
                ).grid(row=0, column=0, sticky="w", padx=10, pady=6)

                ctk.CTkButton(
                    rf, text="✕", width=28, height=28, corner_radius=4,
                    fg_color="transparent", hover_color=COLORS["accent_danger"],
                    text_color=COLORS["text_secondary"], font=("Segoe UI", 9, "bold"),
                    command=lambda index=idx: self._remove_rule(index)
                ).grid(row=0, column=1, padx=6, pady=4)

            # Farklı gruplar arasına VE ekle (son grup değilse)
            if row_counter < len(groups) * 2 - 1:
                ctk.CTkLabel(self._rules_scroll, text="-- Ve ayrıca şu kural da sağlanmalı --", font=FONTS["small"], text_color=COLORS["text_muted"]).grid(row=row_counter, column=0, pady=4)
                row_counter += 1

    def _save(self):
        self.on_apply(self._rules)
        self.destroy()
