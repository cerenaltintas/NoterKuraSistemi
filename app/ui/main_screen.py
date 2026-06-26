"""
Ana ekran: Tab sistemi (Excel yükle / Manuel giriş) + ayarlar paneli.
"""
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
from pathlib import Path

from app.ui.theme import COLORS, FONTS, CORNER_RADIUS, PAD, get_color
from app.core.excel_handler import ExcelHandler
from app.models.participant import Participant
from app.ui.filter_dialog import FilterDialog
from app.core.filter_engine import FilterEngine

MAX_TABLE_COLS = 100
COL_WIDTH      = 150
ROW_HEIGHT     = 32
MANUAL_COL     = "Ad Soyad"          # Manuel girişte kullanılan tek sütun adı


class MainScreen(ctk.CTkFrame):
    def __init__(self, master, on_start_draw, **kwargs):
        super().__init__(master, fg_color=COLORS["bg_dark"], **kwargs)
        self.on_start_draw = on_start_draw
        self.participants:  list[Participant] = []
        self.filtered_participants: list[Participant] = []
        self._filter_rules = []
        self._filter_engine = FilterEngine()
        self.column_names:  list[str]         = []
        self.source_file:   str               = ""
        self._active_tab:   str               = "excel"   # "excel" | "manual"

        # Manuel liste için iç veri
        self._manual_rows:  list[dict]  = []   # her biri bir isim
        self._row_widgets:  list[dict] = []   # tablo satır widgetları
        self._focus_new_col: int       = 0     # Yeni satırda odaklanılacak sütun indeksi

        # Canvas referansları (tablo)
        self._table_header_frame = None
        self._table_body_frame   = None
        self._table_canvas       = None
        self._current_page       = 0
        self._rows_per_page      = 100
        self._nav_frame          = None

        self._build_ui()

    # ══════════════════════════════════════════════════════════════════════════
    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=0)

        # ── Başlık ──
        header = ctk.CTkFrame(self, fg_color=COLORS["bg_card"], corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(header, text="🎰  KURA SİSTEMİ",
                     font=FONTS["title"], text_color=COLORS["text_primary"]
                     ).grid(row=0, column=0, pady=(20, 4))
        ctk.CTkLabel(header, text="Adil, şeffaf ve güvenli elektronik kura çekimi",
                     font=FONTS["subtitle"], text_color=COLORS["text_secondary"]
                     ).grid(row=1, column=0, pady=(0, 16))

        # ── İçerik: sol (katılımcılar) + sağ (ayarlar) ──
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=1, column=0, sticky="nsew", padx=16, pady=12)
        content.grid_columnconfigure(0, weight=1)
        content.grid_columnconfigure(1, weight=0)
        content.grid_rowconfigure(0, weight=1)

        self._build_left_panel(content)
        self._build_settings_panel(content)

        # ── Alt buton ──
        self.start_btn = ctk.CTkButton(
            self, text="🎯  KURAYA BAŞLA",
            font=FONTS["heading"], height=54, corner_radius=0,
            fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
            text_color="#FFFFFF", state="disabled", command=self._on_start,
        )
        self.start_btn.grid(row=2, column=0, sticky="ew")

    # ══════════════════════════════════════════════════════════════════════════
    #  SOL PANEL — Tab sistemi
    # ══════════════════════════════════════════════════════════════════════════
    def _build_left_panel(self, parent):
        self._left_panel = ctk.CTkFrame(
            parent, fg_color=COLORS["bg_card"],
            corner_radius=CORNER_RADIUS, border_width=1, border_color=COLORS["border"],
        )
        self._left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self._left_panel.grid_rowconfigure(2, weight=1)
        self._left_panel.grid_columnconfigure(0, weight=1)

        # ── Tab butonları ──
        tab_bar = ctk.CTkFrame(self._left_panel, fg_color=COLORS["bg_input"], corner_radius=8)
        tab_bar.grid(row=0, column=0, sticky="ew", padx=PAD, pady=(PAD, 8))
        tab_bar.grid_columnconfigure((0, 1), weight=1)

        self._tab_excel_btn = ctk.CTkButton(
            tab_bar, text="📂  Excel Yükle",
            font=FONTS["body"], height=36, corner_radius=6,
            fg_color=COLORS["accent_alt"], hover_color="#4D9EFF",
            command=lambda: self._switch_tab("excel"),
        )
        self._tab_excel_btn.grid(row=0, column=0, sticky="ew", padx=(4, 2), pady=4)

        self._tab_manual_btn = ctk.CTkButton(
            tab_bar, text="✏️  Manuel Giriş",
            font=FONTS["body"], height=36, corner_radius=6,
            fg_color=COLORS["bg_card2"], hover_color=COLORS["bg_dark"],
            text_color=COLORS["text_secondary"],
            command=lambda: self._switch_tab("manual"),
        )
        self._tab_manual_btn.grid(row=0, column=1, sticky="ew", padx=(2, 4), pady=4)

        # ── Bilgi çubuğu (her iki tab için ortak) ──
        self._info_bar = ctk.CTkFrame(
            self._left_panel, fg_color=COLORS["bg_input"], corner_radius=6,
            border_width=1, border_color=COLORS["border"],
        )
        self._info_bar.grid(row=1, column=0, sticky="ew", padx=PAD, pady=(0, 6))
        self._info_bar.grid_columnconfigure(0, weight=1)

        self._info_lbl = ctk.CTkLabel(
            self._info_bar,
            text="Bir Excel dosyası seçin  veya  isimler girin",
            font=FONTS["small"], text_color=COLORS["text_muted"], anchor="w",
        )
        self._info_lbl.grid(row=0, column=0, sticky="w", padx=10, pady=6)

        self._count_badge = ctk.CTkLabel(
            self._info_bar, text="",
            font=("Segoe UI", 11, "bold"), text_color="#FFFFFF",
            fg_color=COLORS["accent"], corner_radius=10,
        )

        # ── İçerik alanı (tab'a göre değişir) ──
        self._tab_content = ctk.CTkFrame(
            self._left_panel, fg_color=COLORS["bg_dark"],
            corner_radius=6, border_width=1, border_color=COLORS["border"],
        )
        self._tab_content.grid(row=2, column=0, sticky="nsew", padx=PAD, pady=(0, PAD))
        self._tab_content.grid_rowconfigure(0, weight=1)
        self._tab_content.grid_columnconfigure(0, weight=1)

        # Excel ekranını başlangıçta göster
        self._excel_frame  = self._build_excel_tab(self._tab_content)
        self._manual_frame = self._build_manual_tab(self._tab_content)
        self._switch_tab("excel")

    # ── Tab geçişi ────────────────────────────────────────────────────────────
    def _switch_tab(self, tab: str):
        self._active_tab = tab
        # Tablo var mı temizle
        if self._table_header_frame:
            self._table_header_frame.destroy()
            self._table_header_frame = None
        if self._table_body_frame:
            self._table_body_frame.destroy()
            self._table_body_frame = None
        self._table_canvas = None

        if tab == "excel":
            self._manual_frame.grid_remove()
            self._excel_frame.grid(row=0, column=0, sticky="nsew")
            self._tab_excel_btn.configure(
                fg_color=COLORS["accent_alt"], text_color="#FFFFFF")
            self._tab_manual_btn.configure(
                fg_color=COLORS["bg_card2"], text_color=COLORS["text_secondary"])
            # Önceki Excel verisi varsa tabloyu yeniden çiz
            if self.participants and self.column_names and self.source_file:
                self._render_table(self._excel_table_frame)
        else:
            self._excel_frame.grid_remove()
            self._manual_frame.grid(row=0, column=0, sticky="nsew")
            self._tab_manual_btn.configure(
                fg_color=COLORS["accent_alt"], text_color="#FFFFFF")
            self._tab_excel_btn.configure(
                fg_color=COLORS["bg_card2"], text_color=COLORS["text_secondary"])
            # Manuel verileri yükle
            from app.core import settings as app_settings
            self.column_names  = app_settings.get("manual_columns", ["Ad Soyad", "TC Kimlik No", "Telefon", "E-Posta", "Grup/Açıklama"])
            if not self._manual_rows:
                self._manual_rows = [{col: "" for col in self.column_names} for _ in range(10)]
            self.participants  = self._build_manual_participants()
            self.filtered_participants = list(self.participants)
            self.source_file   = ""
            self._refresh_manual_table()
            self._update_info()

    # ══════════════════════════════════════════════════════════════════════════
    #  EXCEL TABI
    # ══════════════════════════════════════════════════════════════════════════
    def _build_excel_tab(self, parent) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid_rowconfigure(1, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        # ── Sürükle-Bırak alanı (Drop Zone) ──
        drop_zone = ctk.CTkFrame(
            frame, fg_color=COLORS["bg_card2"], corner_radius=12,
            border_width=2, border_color=COLORS["border"],
            height=100,
        )
        drop_zone.grid(row=0, column=0, sticky="ew", padx=PAD, pady=(PAD, 8))
        drop_zone.grid_columnconfigure(0, weight=1)
        drop_zone.grid_propagate(False)

        self._drop_icon_lbl = ctk.CTkLabel(
            drop_zone,
            text="📂  Dosyayı buraya sürükleyin\nveya aşağıdaki butondan seçin",
            font=FONTS["body"], text_color=COLORS["text_muted"],
            justify="center",
        )
        self._drop_icon_lbl.grid(row=0, column=0, pady=(10, 4))

        # Sürükle-bırak desteği (windnd — opsiyonel)
        try:
            import windnd
            def _on_drop_files(files):
                if files:
                    filepath = files[0].decode('gbk') if isinstance(files[0], bytes) else str(files[0])
                    self._load_excel_from_path(filepath)
            windnd.hook_dropfiles(drop_zone, func=_on_drop_files)
        except ImportError:
            pass  # windnd yüklü değilse sadece buton modu

        # ── Buton satırı (Excel) ──
        btn_row = ctk.CTkFrame(drop_zone, fg_color="transparent")
        btn_row.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))
        btn_row.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(
            btn_row, text="📂 Excel Dosyası Yükle (.xlsx / .xls)",
            font=FONTS["small"], height=32, corner_radius=6,
            fg_color=COLORS["bg_input"], hover_color=COLORS["bg_card2"],
            border_width=1, border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            command=self._load_excel,
        ).grid(row=0, column=0, sticky="ew", padx=0)

        # Tablo placeholder
        self._excel_table_frame = ctk.CTkFrame(
            frame, fg_color="transparent",
        )
        self._excel_table_frame.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)
        self._excel_table_frame.grid_rowconfigure(1, weight=1)
        self._excel_table_frame.grid_columnconfigure(0, weight=1)

        self._excel_empty_lbl = ctk.CTkLabel(
            self._excel_table_frame,
            text="Excel (.xlsx/.xls) dosyası yüklendiğinde\nkatılımcılar burada görünecek",
            font=FONTS["body"], text_color=COLORS["text_muted"], justify="center",
        )
        self._excel_empty_lbl.grid(row=0, column=0, pady=60)

        return frame

    def _load_excel(self):
        from tkinter import filedialog
        filepath = filedialog.askopenfilename(
            title="Katılımcı Dosyasını Seçin",
            filetypes=[("Excel Dosyaları", "*.xlsx;*.xls")]
        )
        if not filepath:
            return
        self._load_excel_from_path(filepath)

    def _show_warning(self, msg: str):
        messagebox.showwarning("Uyarı", msg)
        if self._excel_empty_lbl.winfo_exists():
            self._excel_empty_lbl.configure(text="Excel (.xlsx/.xls) dosyası yüklendiğinde\nkatılımcılar burada görünecek")

    def _load_excel_from_path(self, filepath: str):
        """Sürükle-bırak ile gelen dosya yolunu yükler."""
        ext = Path(filepath).suffix.lower()
        if self._excel_empty_lbl.winfo_exists():
            self._excel_empty_lbl.grid()
            self._excel_empty_lbl.configure(text="⏳ Dosya yükleniyor, lütfen bekleyin...")
        self.update_idletasks()
        
        def _worker():
            if ext in (".xlsx", ".xls"):
                return ExcelHandler.import_participants(filepath)
            else:
                return None
                
        def _done(res):
            if res is None:
                messagebox.showerror("Desteklenmeyen Dosya",
                                     f"Bu dosya formatı desteklenmiyor: {ext}\n"
                                     "Lütfen sadece Excel dosyası (.xlsx, .xls) seçin.")
                if self._excel_empty_lbl.winfo_exists():
                    self._excel_empty_lbl.configure(text="Excel (.xlsx/.xls) dosyası yüklendiğinde\nkatılımcılar burada görünecek")
                return
            participants, columns, fpath = res
            if not participants:
                if self._excel_empty_lbl.winfo_exists():
                    self._excel_empty_lbl.configure(text="Excel (.xlsx/.xls) dosyası yüklendiğinde\nkatılımcılar burada görünecek")
                return
            self._apply_loaded_data(participants, columns, fpath)
            
        import threading
        def _thread_run():
            try:
                res = _worker()
                self.after(0, lambda: _done(res))
            except ValueError as e:
                err_msg = str(e)
                if err_msg == "DUPLICATE":
                    self.after(0, lambda: self._show_warning("Mükerrer değer tespit edildi, lütfen düzenleyip tekrar yükleyin."))
                elif err_msg == "NULL_VALUE":
                    self.after(0, lambda: self._show_warning("Boş değerler tespit edildi, lütfen düzenleyip tekrar yükleyin."))
                else:
                    self.after(0, lambda: _done(None))
            except Exception:
                self.after(0, lambda: _done(None))

        threading.Thread(target=_thread_run, daemon=True).start()


    def _apply_loaded_data(self, participants, columns, filepath):
        """Yüklenen veriyi (Excel) ortak şekilde uygular."""
        self.participants = participants
        self.filtered_participants = list(participants)
        self._current_page = 0
        self._filter_rules.clear()
        self._filter_engine.clear()

        # Filtre butonu stilini sıfırla
        self.filter_btn.configure(
            text="🔍  Filtreleme Ayarları",
            border_color=COLORS["border"],
            text_color=COLORS["text_primary"]
        )

        self.column_names = columns
        self.source_file  = filepath
        self._excel_empty_lbl.grid_remove()
        self._render_table(self._excel_table_frame)
        self._update_info()
        self._update_summary()
        self.start_btn.configure(state="normal")
        self.filter_btn.configure(state="normal")

    # ══════════════════════════════════════════════════════════════════════════
    #  MANUEL GİRİŞ TABI
    # ══════════════════════════════════════════════════════════════════════════
    def _build_manual_tab(self, parent) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid_rowconfigure(1, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        # ── Üst Buton Çubuğu (Tümünü Sil, Sayaç) ──
        ctrl_bar = ctk.CTkFrame(frame, fg_color=COLORS["bg_card2"], corner_radius=8)
        ctrl_bar.grid(row=0, column=0, sticky="ew", padx=PAD, pady=(PAD, 8))
        ctrl_bar.grid_columnconfigure(0, weight=1)

        self._manual_count_lbl = ctk.CTkLabel(
            ctrl_bar, text="Henüz kayıt girilmedi",
            font=FONTS["small"], text_color=COLORS["text_secondary"], anchor="w"
        )
        self._manual_count_lbl.grid(row=0, column=0, padx=12, pady=8, sticky="w")

        ctk.CTkButton(
            ctrl_bar, text="🗑  Tümünü Temizle", font=FONTS["small"],
            width=120, height=32, corner_radius=6,
            fg_color=COLORS["bg_input"], hover_color=COLORS["accent_danger"],
            text_color=COLORS["text_secondary"],
            command=self._clear_manual
        ).grid(row=0, column=1, padx=(4, 10), pady=8, sticky="e")

        # ── Tablo alanı ──
        self._manual_table_outer = ctk.CTkFrame(
            frame, fg_color="transparent"
        )
        self._manual_table_outer.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)
        self._manual_table_outer.grid_rowconfigure(0, weight=1)
        self._manual_table_outer.grid_columnconfigure(0, weight=1)

        return frame

    def _add_manual_row_empty(self):
        new_row = {col: "" for col in self.column_names}
        self._manual_rows.append(new_row)
        self._focus_new_row = True
        self._apply_manual_changes()



    def _remove_manual_row(self, index: int):
        if 0 <= index < len(self._manual_rows):
            self._manual_rows.pop(index)
        self._apply_manual_changes()

    def _clear_manual(self):
        if not self._manual_rows:
            return
        if messagebox.askyesno("Onay", "Tüm satırlar silinecek. Emin misiniz?"):
            self._manual_rows = [{col: "" for col in self.column_names} for _ in range(10)]
            self._apply_manual_changes()

    def _delete_column_direct(self, col_idx):
        if len(self.column_names) <= 1:
            messagebox.showwarning("Uyarı", "En az bir sütun bulunmalıdır!")
            return

        col_name = self.column_names[col_idx]
        has_data = False
        for row in self._manual_rows:
            if str(row.get(col_name, "")).strip():
                has_data = True
                break

        if has_data:
            if not messagebox.askyesno(
                "Sütun Silme Onayı",
                f"'{col_name}' sütununda kayıtlı veriler bulunmaktadır.\n"
                "Sütunu silerseniz bu veriler kalıcı olarak kaybolacaktır.\n"
                "Yine de silmek istiyor musunuz?"
            ):
                return

        new_cols = list(self.column_names)
        new_cols.pop(col_idx)

        # Update manual rows preserving key-value association for the remaining columns
        updated_rows = []
        for row in self._manual_rows:
            new_row = {col: row.get(col, "") for col in new_cols}
            updated_rows.append(new_row)

        self.column_names = new_cols
        self._manual_rows = updated_rows
        self._apply_manual_changes()

        # Kalıcı ayarları kaydet
        from app.core import settings as app_settings
        app_settings.set_value("manual_columns", new_cols)

    def _apply_column_changes(self, new_cols):
        old_cols = list(self.column_names)
        
        updated_rows = []
        for row in self._manual_rows:
            new_row = {}
            for idx, new_col in enumerate(new_cols):
                if idx < len(old_cols):
                    old_col = old_cols[idx]
                    new_row[new_col] = row.get(old_col, "")
                else:
                    new_row[new_col] = ""
            updated_rows.append(new_row)
            
        self.column_names = list(new_cols)
        self._manual_rows = updated_rows
        self._apply_manual_changes()

    def _normalize_manual_rows(self):
        # En az 10 satırı koruyarak sondaki tamamen boş satırları temizle
        while len(self._manual_rows) > 10:
            last_row = self._manual_rows[-1]
            if not any(str(val).strip() for val in last_row.values()):
                self._manual_rows.pop()
            else:
                break
        # 10 satırın altındaysa boş satırlarla 10'a tamamla
        while len(self._manual_rows) < 10:
            self._manual_rows.append({col: "" for col in self.column_names})

    def _apply_manual_changes(self):
        self._normalize_manual_rows()
        self.participants  = self._build_manual_participants()
        self.filtered_participants = list(self.participants)
        self._filter_rules.clear()
        self._filter_engine.clear()

        # Filtre butonu stilini sıfırla
        self.filter_btn.configure(
            text="🔍  Filtreleme Ayarları",
            border_color=COLORS["border"],
            text_color=COLORS["text_primary"]
        )

        self.source_file   = ""
        self._refresh_manual_table()
        self._update_info()
        self._update_summary()
        
        state = "normal" if self.participants else "disabled"
        self.start_btn.configure(state=state)
        self.filter_btn.configure(state=state)

    def _update_manual_cell(self, row_idx, col_name, value):
        if 0 <= row_idx < len(self._manual_rows):
            self._manual_rows[row_idx][col_name] = value
            self.participants = self._build_manual_participants()
            self.filtered_participants = list(self.participants)
            
            state = "normal" if self.participants else "disabled"
            self.start_btn.configure(state=state)
            self.filter_btn.configure(state=state)
            self._update_info()
            self._update_summary()

    def _build_manual_participants(self) -> list[Participant]:
        if not self.column_names:
            return []
        primary_col = self.column_names[0]
        return [
            Participant(row_index=i + 1, fields=row_data)
            for i, row_data in enumerate(self._manual_rows)
            if row_data.get(primary_col, "").strip()
        ]

    def _refresh_manual_table(self):
        # Eski içeriği temizle
        for w in self._manual_table_outer.winfo_children():
            w.destroy()

        self._render_manual_table()

        filled_count = len(self.participants)
        if filled_count == 0:
            n_lbl_text = "Henüz kayıt girilmedi"
        else:
            n_lbl_text = f"{filled_count} kayıt girildi"

        self._manual_count_lbl.configure(text=n_lbl_text)

    def _render_manual_table(self):
        """Manuel listeyi Excel benzeri düzenlenebilir bir tablo olarak çizer."""
        outer = self._manual_table_outer
        self._manual_entries = {}

        cols = list(self.column_names)
        col_widths = []
        for col in cols:
            max_len = len(col)
            for r in self._manual_rows:
                val = str(r.get(col, ""))
                if len(val) > max_len:
                    max_len = len(val)
            w_px = max_len * 7 + 24
            w_px = max(110, min(300, w_px))
            col_widths.append(w_px)

        # ── Gövde (Canvas ve Scrollbarlar) ──
        body = tk.Frame(outer, bg=get_color("bg_dark"))
        body.grid(row=0, column=0, sticky="nsew")
        outer.grid_rowconfigure(0, weight=1)
        outer.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=1)

        v_sc = tk.Scrollbar(body, orient="vertical")
        v_sc.grid(row=0, column=1, sticky="ns")
        h_sc = tk.Scrollbar(body, orient="horizontal")
        h_sc.grid(row=1, column=0, sticky="ew")

        canvas = tk.Canvas(body, bg=get_color("bg_dark"), highlightthickness=0,
                           yscrollcommand=v_sc.set, xscrollcommand=h_sc.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        v_sc.config(command=canvas.yview)
        h_sc.config(command=canvas.xview)
        
        # Referansları kaydet (odaklama ve kaydırma için)
        self._table_canvas = canvas

        inner = tk.Frame(canvas, bg=get_color("border"))
        self._table_inner_frame = inner
        win_id = canvas.create_window((0, 0), window=inner, anchor="nw")

        # Dinamik genişlik ve scrollregion güncellemesi
        def adjust_width(e=None):
            cw = canvas.winfo_width()
            rw = inner.winfo_reqwidth()
            canvas.itemconfig(win_id, width=max(cw, rw))
            canvas.configure(scrollregion=canvas.bbox("all"))

        inner.bind("<Configure>", lambda e: adjust_width())
        canvas.bind("<Configure>", lambda e: adjust_width())
        
        # Fare tekerleğiyle kaydırma desteği (Dikey ve Shift+Tekerlek Yatay)
        def _on_mousewheel(event):
            # Shift tuşu basılı ise veya yatay kaydırma isteniyorsa yatay kaydır
            if event.state & 0x0001:  # Shift basılı
                canvas.xview_scroll(int(-1 * (event.delta / 120)), "units")
            else:
                canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", _on_mousewheel))
        canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))

        # Sütun Grid Tanımlamaları
        inner.grid_columnconfigure(0, minsize=40, weight=0)
        for j in range(len(cols)):
            inner.grid_columnconfigure(j + 1, minsize=col_widths[j], weight=0)
        inner.grid_columnconfigure(len(cols) + 1, minsize=30, weight=0)
        inner.grid_columnconfigure(len(cols) + 2, minsize=50, weight=0)

        # ── Başlık Satırı ──
        hdr_bg = get_color("bg_card2")
        
        lbl_num = tk.Label(inner, text="#", font=("Segoe UI", 9, "bold"),
                           bg=hdr_bg, fg=get_color("text_muted"),
                           anchor="center", height=2)
        lbl_num.grid(row=0, column=0, sticky="nsew", padx=(1, 1), pady=(1, 1))

        for j, col in enumerate(cols):
            cell_f = tk.Frame(inner, bg=hdr_bg)
            cell_f.grid(row=0, column=j + 1, sticky="nsew", padx=(0, 1), pady=(1, 1))

            lbl = tk.Label(cell_f, text=col, font=("Segoe UI", 10, "bold"),
                           bg=hdr_bg, fg=get_color("text_secondary"),
                           anchor="w", padx=10
                           )
            lbl.pack(side="left", fill="both", expand=True)

            col_del_btn = tk.Button(
                cell_f, text="✕", font=("Segoe UI", 8, "bold"),
                bg=hdr_bg, fg=hdr_bg,
                activebackground=get_color("accent_danger"),
                activeforeground="#FFFFFF",
                relief="flat", bd=0, cursor="hand2", width=2,
                command=lambda idx=j: self._delete_column_direct(idx)
            )
            col_del_btn.pack(side="right", fill="y", padx=(0, 2))

            # Hover (Üzerine gelme) olayları
            def make_on_cell_enter(btn=col_del_btn):
                return lambda e: btn.configure(fg=get_color("text_secondary"))

            def make_on_cell_leave(btn=col_del_btn, cell=cell_f):
                def handler(e):
                    x, y = cell.winfo_pointerxy()
                    target = cell.winfo_containing(x, y)
                    if target == cell or (target and target.master == cell):
                        return
                    btn.configure(fg=hdr_bg)
                return handler

            def make_on_btn_enter(btn=col_del_btn):
                return lambda e: btn.configure(fg=get_color("accent_danger"), bg=get_color("bg_input"))

            def make_on_btn_leave(btn=col_del_btn):
                return lambda e: btn.configure(fg=get_color("text_secondary"), bg=hdr_bg)

            on_enter_fn = make_on_cell_enter()
            on_leave_fn = make_on_cell_leave()

            cell_f.bind("<Enter>", on_enter_fn)
            cell_f.bind("<Leave>", on_leave_fn)
            lbl.bind("<Enter>", on_enter_fn)
            lbl.bind("<Leave>", on_leave_fn)

            col_del_btn.bind("<Enter>", make_on_btn_enter())
            col_del_btn.bind("<Leave>", make_on_btn_leave())

            lbl.bind("<Double-1>", lambda e, c=col, index=j, l=lbl, h=inner: self._rename_column_inline(c, index, l, h))

        # Sağdan Sütun Ekle (+) Sütun Başlığı
        add_col_btn = tk.Button(
            inner, text="＋", font=("Segoe UI", 11, "bold"),
            bg=hdr_bg, fg=get_color("accent"),
            activebackground=get_color("accent"), activeforeground="#FFFFFF",
            relief="flat", bd=0, cursor="hand2", width=3,
            command=self._add_column_on_right
        )
        add_col_btn.grid(row=0, column=len(cols) + 1, sticky="nsew", padx=(0, 1), pady=(1, 1))

        # Sil sütunu başlığı
        lbl_sil = tk.Label(inner, text="Sil", font=("Segoe UI", 9, "bold"),
                           bg=hdr_bg, fg=get_color("text_muted"),
                           anchor="center")
        lbl_sil.grid(row=0, column=len(cols) + 2, sticky="nsew", padx=(0, 1), pady=(1, 1))

        # ── Veri Satırları ──
        for i, row_data in enumerate(self._manual_rows):
            row_bg   = get_color("bg_input") if i % 2 == 0 else get_color("bg_card2")
            hover_bg = get_color("bg_card2") if i % 2 == 0 else get_color("bg_input")
            row_widgets = []

            # Sıra No Hücresi
            lbl_idx = tk.Label(inner, text=str(i + 1), font=("Segoe UI", 9),
                               bg=row_bg, fg=get_color("text_muted"),
                               anchor="center", height=2)
            lbl_idx.grid(row=i + 1, column=0, sticky="nsew", padx=(1, 1), pady=(0, 1))
            row_widgets.append(lbl_idx)

            # Hücre Verileri (Flat Entry)
            first_entry = None
            for j, col in enumerate(cols):
                val = str(row_data.get(col, ""))
                
                entry = tk.Entry(
                    inner, font=("Segoe UI", 10),
                    bg=row_bg, fg=get_color("text_primary"),
                    insertbackground=get_color("text_primary"),
                    selectbackground=get_color("accent_alt"),
                    selectforeground="#FFFFFF",
                    relief="flat", bd=0, highlightthickness=0
                )
                entry.insert(0, val)
                entry.grid(row=i + 1, column=j + 1, sticky="nsew", padx=(0, 1), pady=(0, 1))
                
                if j == 0:
                    first_entry = entry

                self._manual_entries[(i, j)] = entry
                row_widgets.append(entry)

                # Odaklanma efektleri
                entry.bind("<FocusIn>", lambda e, ent=entry: ent.config(bg=get_color("bg_input"), highlightthickness=1, highlightcolor=get_color("border_focus")))
                entry.bind("<FocusOut>", lambda e, ent=entry, bg=row_bg: ent.config(bg=bg, highlightthickness=0))
                
                # Veriyi anlık güncelle
                entry.bind("<KeyRelease>", lambda e, r=i, c=col, ent=entry: self._update_manual_cell(r, c, ent.get()))

                # Excel tarzı tuş takımı yönlendirme
                entry.bind("<Up>", lambda e, r=i, c=j: self._handle_arrow_up(r, c))
                entry.bind("<Down>", lambda e, r=i, c=j: self._handle_arrow_down(r, c))
                entry.bind("<Return>", lambda e, r=i, c=j: self._handle_enter(r, c))
                entry.bind("<Tab>", lambda e, r=i, c=j: self._handle_tab(r, c, shift=False))
                entry.bind("<Shift-Tab>", lambda e, r=i, c=j: self._handle_tab(r, c, shift=True))
                try:
                    entry.bind("<ISO_Left_Tab>", lambda e, r=i, c=j: self._handle_tab(r, c, shift=True))
                except tk.TclError:
                    pass

            # Hizalama Hücresi
            lbl_blank = tk.Label(inner, bg=row_bg)
            lbl_blank.grid(row=i + 1, column=len(cols) + 1, sticky="nsew", padx=(0, 1), pady=(0, 1))
            row_widgets.append(lbl_blank)

            # Sil Düğmesi
            del_btn = tk.Button(
                inner, text="✕",
                font=("Segoe UI", 9, "bold"),
                bg=row_bg, fg=get_color("text_muted"),
                activebackground=get_color("accent_danger"),
                activeforeground="#FFFFFF",
                relief="flat", bd=0, cursor="hand2", width=4,
                command=lambda idx=i: self._remove_manual_row(idx),
            )
            del_btn.grid(row=i + 1, column=len(cols) + 2, sticky="nsew", padx=(0, 1), pady=(0, 1))
            row_widgets.append(del_btn)

            # Satır hover tetikleyicileri
            def make_row_enter(widgets=row_widgets, h_bg=hover_bg):
                return lambda e: [w.configure(bg=h_bg) for w in widgets if not (isinstance(w, tk.Entry) and w.focus_get() == w)]

            def make_row_leave(widgets=row_widgets, r_bg=row_bg):
                def handler(e):
                    x, y = inner.winfo_pointerxy()
                    target = inner.winfo_containing(x, y)
                    if target in widgets:
                        return
                    for w in widgets:
                        if isinstance(w, tk.Entry) and w.focus_get() == w:
                            continue
                        w.configure(bg=r_bg)
                return handler

            row_enter_fn = make_row_enter()
            row_leave_fn = make_row_leave()
            for w in row_widgets:
                w.bind("<Enter>", row_enter_fn, add="+")
                w.bind("<Leave>", row_leave_fn, add="+")

            # Yeni satıra odaklama
            if i == len(self._manual_rows) - 1 and getattr(self, "_focus_new_row", False):
                col_idx = getattr(self, "_focus_new_col", 0)
                if (i, col_idx) in self._manual_entries:
                    widget = self._manual_entries[(i, col_idx)]
                    widget.focus_set()
                    widget.selection_range(0, tk.END)
                    widget.icursor(tk.END)
                    self._scroll_to_widget(widget)
                self._focus_new_row = False
                self._focus_new_col = 0

        # ── Satır Ekleme Butonu (Sıra sütunu altında "+" şeklinde yer alır) ──
        add_row_idx = len(self._manual_rows) + 1
        add_row_btn = tk.Button(
            inner, text="＋", font=("Segoe UI", 11, "bold"),
            bg=get_color("bg_card2"), fg=get_color("accent"),
            activebackground=get_color("accent"), activeforeground="#FFFFFF",
            relief="flat", bd=0, cursor="hand2", width=4, height=1,
            command=self._add_manual_row_empty
        )
        add_row_btn.grid(row=add_row_idx, column=0, sticky="nsew", padx=(1, 1), pady=(0, 1))

        # Kılavuz çizgisi bütünlüğü için kalan hücreleri boş doldur
        for j in range(len(cols) + 2):
            lbl_empty = tk.Label(inner, bg=get_color("bg_dark"))
            lbl_empty.grid(row=add_row_idx, column=j + 1, sticky="nsew", padx=(0, 1), pady=(0, 1))

    def _add_column_on_right(self):
        counter = len(self.column_names) + 1
        new_name = f"Yeni Sütun {counter}"
        while new_name in self.column_names:
            counter += 1
            new_name = f"Yeni Sütun {counter}"

        new_cols = list(self.column_names) + [new_name]
        self._apply_column_changes(new_cols)

        # Kalıcı ayarları kaydet
        from app.core import settings as app_settings
        app_settings.set_value("manual_columns", new_cols)

    def _rename_column_inline(self, col_name, col_idx, label_widget, hdr_widget):
        parent = hdr_widget
        
        entry = tk.Entry(
            parent, font=("Segoe UI", 10, "bold"),
            bg=get_color("bg_input"), fg=get_color("text_primary"),
            insertbackground=get_color("text_primary"),
            relief="solid", bd=1
        )
        entry.insert(0, col_name)
        entry.grid(row=0, column=col_idx + 1, sticky="nsew", padx=(0, 1), pady=(0, 1))
        entry.focus_set()
        entry.selection_range(0, tk.END)
        
        def save_rename(event=None):
            new_name = entry.get().strip()
            entry.destroy()
            if not new_name or new_name == col_name:
                return
                
            if new_name in self.column_names:
                messagebox.showerror("Hata", f"'{new_name}' isimli sütun zaten var. Benzersiz isimler olmalı!")
                return
                
            new_cols = list(self.column_names)
            new_cols[col_idx] = new_name
            self._apply_column_changes(new_cols)
            
            from app.core import settings as app_settings
            app_settings.set_value("manual_columns", new_cols)

        entry.bind("<Return>", save_rename)
        entry.bind("<FocusOut>", lambda e: save_rename())

    def _focus_cell(self, r, c):
        if (r, c) in self._manual_entries:
            widget = self._manual_entries[(r, c)]
            widget.focus_set()
            widget.selection_range(0, tk.END)
            widget.icursor(tk.END)
            self._scroll_to_widget(widget)
            return True
        return False

    def _handle_arrow_up(self, r, c):
        self._focus_cell(r - 1, c)
        return "break"

    def _handle_arrow_down(self, r, c):
        self._focus_cell(r + 1, c)
        return "break"

    def _handle_enter(self, r, c):
        # Bir alt satıra odaklan, yoksa yeni satır ekle
        if not self._focus_cell(r + 1, c):
            self._focus_new_col = c
            self._add_manual_row_empty()
        return "break"

    def _handle_tab(self, r, c, shift=False):
        num_cols = len(self.column_names)
        if shift:
            # Sola git
            if c > 0:
                self._focus_cell(r, c - 1)
            elif r > 0:
                self._focus_cell(r - 1, num_cols - 1)
        else:
            # Sağa git
            if c < num_cols - 1:
                self._focus_cell(r, c + 1)
            else:
                # Satır sonu ise bir alt satırın ilk hücresine, o da yoksa yeni satır ekle
                if not self._focus_cell(r + 1, 0):
                    self._focus_new_col = 0
                    self._add_manual_row_empty()
        return "break"

    def _scroll_to_widget(self, widget):
        if not self._table_canvas:
            return
        self.update_idletasks()
        try:
            canvas_height = self._table_canvas.winfo_height()
            canvas_width = self._table_canvas.winfo_width()
            
            inner_frame = getattr(self, "_table_inner_frame", None)
            if not inner_frame:
                return
                
            # Resolve relative coordinates of widget inside inner_frame recursively
            widget_y = 0
            widget_x = 0
            curr = widget
            while curr and curr != inner_frame:
                widget_y += curr.winfo_y()
                widget_x += curr.winfo_x()
                curr = curr.master
                
            widget_height = widget.winfo_height()
            widget_width = widget.winfo_width()
            
            scrollregion = self._table_canvas.cget("scrollregion")
            if not scrollregion:
                return
            _, _, sr_width, sr_height = map(int, scrollregion.split())
            
            # Dikey scroll hizalama
            y_view = self._table_canvas.yview()
            current_y_top = y_view[0] * sr_height
            current_y_bottom = y_view[1] * sr_height
            
            if widget_y < current_y_top:
                self._table_canvas.yview_moveto(widget_y / sr_height)
            elif (widget_y + widget_height) > current_y_bottom:
                new_top = (widget_y + widget_height - canvas_height) / sr_height
                self._table_canvas.yview_moveto(max(0.0, new_top))
                
            # Yatay scroll hizalama
            x_view = self._table_canvas.xview()
            current_x_left = x_view[0] * sr_width
            current_x_right = x_view[1] * sr_width
            
            if widget_x < current_x_left:
                self._table_canvas.xview_moveto(widget_x / sr_width)
            elif (widget_x + widget_width) > current_x_right:
                new_left = (widget_x + widget_width - canvas_width) / sr_width
                self._table_canvas.xview_moveto(max(0.0, new_left))
        except Exception:
            pass

    def _manual_hover(self, frame: tk.Frame, del_btn: tk.Button, color: str):
        frame.configure(bg=color)
        for child in frame.winfo_children():
            try:
                if isinstance(child, tk.Entry):
                    if frame.focus_get() != child:
                        child.configure(bg=color)
                else:
                    child.configure(bg=color)
            except Exception:
                pass
    def _render_table(self, container: ctk.CTkFrame):
        """Excel verilerini tablo olarak çizer (kaydırılabilir başlık, gövde ve sayfalama ile)."""
        if self._table_header_frame:
            self._table_header_frame.destroy()
            self._table_header_frame = None
        if self._table_body_frame:
            self._table_body_frame.destroy()
            self._table_body_frame = None
        if hasattr(self, "_nav_frame") and self._nav_frame:
            self._nav_frame.destroy()
            self._nav_frame = None

        cols = self.column_names[:MAX_TABLE_COLS]
        
        # Sayfalama hesaplamaları
        total_rows = len(self.filtered_participants)
        num_pages = (total_rows + self._rows_per_page - 1) // self._rows_per_page if total_rows > 0 else 1
        
        if self._current_page >= num_pages:
            self._current_page = num_pages - 1
        if self._current_page < 0:
            self._current_page = 0
            
        start_idx = self._current_page * self._rows_per_page
        end_idx = min(start_idx + self._rows_per_page, total_rows)
        page_participants = self.filtered_participants[start_idx:end_idx]

        # Sütun genişliklerini içerik ve başlığa göre dinamik hesapla (İlk 200 satırı baz alır)
        preview_data = self.filtered_participants[:200]
        col_widths = []
        for col in cols:
            max_len = len(col)
            for p in preview_data:
                val = str(p.fields.get(col, ""))
                if len(val) > max_len:
                    max_len = len(val)
            
            # Segoe UI 10 için karakter başına ~7px + 24px boşluk payı
            w_px = max_len * 7 + 24
            w_px = max(70, min(300, w_px))
            col_widths.append(w_px)
            
        total_width = 40 + sum(col_widths)
        if len(self.column_names) > MAX_TABLE_COLS:
            total_width += 50

        # ── Gövde (Canvas ve Scrollbarlar) ──
        body = tk.Frame(container, bg=get_color("bg_dark"))
        body.grid(row=0, column=0, sticky="nsew")
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=1)

        v_sc = tk.Scrollbar(body, orient="vertical")
        v_sc.grid(row=0, column=1, sticky="ns")
        h_sc = tk.Scrollbar(body, orient="horizontal")
        h_sc.grid(row=1, column=0, sticky="ew")

        canvas = tk.Canvas(body, bg=get_color("bg_dark"), highlightthickness=0,
                           yscrollcommand=v_sc.set, xscrollcommand=h_sc.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        v_sc.config(command=canvas.yview)
        h_sc.config(command=canvas.xview)

        inner = tk.Frame(canvas, bg=get_color("bg_dark"))
        win_id = canvas.create_window((0, 0), window=inner, anchor="nw")

        inner.bind("<Configure>",
                   lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",
                    lambda e, w=win_id, tw=total_width: canvas.itemconfig(w, width=max(e.width, tw)))

        # ── Başlık (Inner Frame içinde en üst satırda) ──
        hdr = tk.Frame(inner, bg=get_color("bg_card2"), height=ROW_HEIGHT, width=total_width)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_propagate(False)

        # # sütunu
        tk.Label(hdr, text="#", font=("Segoe UI", 9, "bold"),
                 bg=get_color("bg_card2"), fg=get_color("text_muted"),
                 width=4, anchor="center").grid(row=0, column=0, sticky="ns", padx=(4, 0))
        hdr.grid_columnconfigure(0, minsize=40, weight=0)

        for j, col in enumerate(cols):
            w_px = col_widths[j]
            tk.Label(hdr, text=col, font=("Segoe UI", 10, "bold"),
                     bg=get_color("bg_card2"), fg=get_color("text_secondary"),
                     anchor="w", padx=10
                     ).grid(row=0, column=j + 1, sticky="nsew", padx=(0, 1))
            hdr.grid_columnconfigure(j + 1, minsize=w_px, weight=0)

        if len(self.column_names) > MAX_TABLE_COLS:
            extra = len(self.column_names) - MAX_TABLE_COLS
            tk.Label(hdr, text=f"+{extra}", font=("Segoe UI", 9),
                     bg=get_color("bg_card2"), fg=get_color("text_muted"),
                     padx=6).grid(row=0, column=len(cols) + 1, sticky="ns")
            hdr.grid_columnconfigure(len(cols) + 1, minsize=50, weight=0)

        self._table_header_frame = hdr

        # ── Satırlar ──
        for idx_in_page, p in enumerate(page_participants):
            row_bg   = get_color("bg_input") if idx_in_page % 2 == 0 else get_color("bg_card2")
            hover_bg = get_color("bg_card2") if idx_in_page % 2 == 0 else get_color("bg_input")

            rf = tk.Frame(inner, bg=row_bg, height=ROW_HEIGHT, width=total_width)
            rf.grid(row=idx_in_page + 1, column=0, sticky="ew")
            rf.grid_propagate(False)
            inner.grid_columnconfigure(0, weight=1)

            # Global sıra numarası
            global_idx = start_idx + idx_in_page + 1
            tk.Label(rf, text=str(global_idx), font=("Segoe UI", 9),
                     bg=row_bg, fg=get_color("text_muted"),
                     width=4, anchor="center").grid(row=0, column=0, sticky="ns")
            rf.grid_columnconfigure(0, minsize=40, weight=0)

            for j, col in enumerate(cols):
                w_px = col_widths[j]
                val = Participant.mask_value(col, p.fields.get(col, ""))
                disp = val[:28] + "…" if len(val) > 28 else val
                cell = tk.Label(rf, text=disp, font=("Segoe UI", 10),
                                bg=row_bg, fg=get_color("text_primary"),
                                anchor="w", padx=8)
                cell.grid(row=0, column=j + 1, sticky="nsew", padx=(0, 1))
                rf.grid_columnconfigure(j + 1, minsize=w_px, weight=0)

                cell.bind("<Enter>", lambda e, f=rf, h=hover_bg: self._row_hover(f, h))
                cell.bind("<Leave>", lambda e, f=rf, c=row_bg:   self._row_hover(f, c))

        self._table_body_frame = body
        self._table_canvas = canvas

        # ── Sayfalama Kontrolleri (Pagination) ──
        if total_rows > 0:
            nav_frame = ctk.CTkFrame(container, fg_color=COLORS["bg_card"], height=40, corner_radius=6)
            nav_frame.grid(row=1, column=0, sticky="ew", pady=(8, 0))
            container.grid_rowconfigure(1, weight=0)
            nav_frame.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)

            first_btn = ctk.CTkButton(
                nav_frame, text="⏮", font=("Segoe UI", 12, "bold"), width=32, height=26, corner_radius=4,
                fg_color=COLORS["bg_input"], hover_color=COLORS["bg_card2"],
                text_color=COLORS["text_primary"],
                state="normal" if self._current_page > 0 else "disabled",
                command=self._go_first_page
            )
            first_btn.grid(row=0, column=0, padx=4, pady=6)

            prev_btn = ctk.CTkButton(
                nav_frame, text="◀", font=("Segoe UI", 12, "bold"), width=32, height=26, corner_radius=4,
                fg_color=COLORS["bg_input"], hover_color=COLORS["bg_card2"],
                text_color=COLORS["text_primary"],
                state="normal" if self._current_page > 0 else "disabled",
                command=self._go_prev_page
            )
            prev_btn.grid(row=0, column=1, padx=4, pady=6)

            page_lbl = ctk.CTkLabel(
                nav_frame, text=f"Sayfa {self._current_page + 1} / {num_pages}  ({total_rows:,} katılımcı)",
                font=FONTS["small"], text_color=COLORS["text_secondary"]
            )
            page_lbl.grid(row=0, column=2, padx=4, pady=6)

            next_btn = ctk.CTkButton(
                nav_frame, text="▶", font=("Segoe UI", 12, "bold"), width=32, height=26, corner_radius=4,
                fg_color=COLORS["bg_input"], hover_color=COLORS["bg_card2"],
                text_color=COLORS["text_primary"],
                state="normal" if self._current_page < num_pages - 1 else "disabled",
                command=self._go_next_page
            )
            next_btn.grid(row=0, column=3, padx=4, pady=6)

            last_btn = ctk.CTkButton(
                nav_frame, text="⏭", font=("Segoe UI", 12, "bold"), width=32, height=26, corner_radius=4,
                fg_color=COLORS["bg_input"], hover_color=COLORS["bg_card2"],
                text_color=COLORS["text_primary"],
                state="normal" if self._current_page < num_pages - 1 else "disabled",
                command=self._go_last_page
            )
            last_btn.grid(row=0, column=4, padx=4, pady=6)
            
            self._nav_frame = nav_frame

        # Güncel layout boyutlarını zorla ve başlangıç genişlik/scrollregion'ı belirle
        container.update_idletasks()
        canvas.itemconfig(win_id, width=max(canvas.winfo_width(), total_width))
        canvas.configure(scrollregion=canvas.bbox("all"))

        # Mousewheel için güvenli bind (bind_all kullanıp diğer widgetları bozmamak için)
        def _bind_mousewheel(w):
            w.bind("<MouseWheel>", lambda ev, c=canvas: c.yview_scroll(int(-1*ev.delta/120), "units"))
            for child in w.winfo_children():
                _bind_mousewheel(child)
        _bind_mousewheel(canvas)

    def _go_first_page(self):
        self._current_page = 0
        self._render_table(self._excel_table_frame)

    def _go_prev_page(self):
        if self._current_page > 0:
            self._current_page -= 1
            self._render_table(self._excel_table_frame)

    def _go_next_page(self):
        total_rows = len(self.filtered_participants)
        num_pages = (total_rows + self._rows_per_page - 1) // self._rows_per_page
        if self._current_page < num_pages - 1:
            self._current_page += 1
            self._render_table(self._excel_table_frame)

    def _go_last_page(self):
        total_rows = len(self.filtered_participants)
        num_pages = (total_rows + self._rows_per_page - 1) // self._rows_per_page
        self._current_page = max(0, num_pages - 1)
        self._render_table(self._excel_table_frame)

    def _row_hover(self, frame: tk.Frame, color: str):
        frame.configure(bg=color)
        for child in frame.winfo_children():
            try:
                child.configure(bg=color)
            except Exception:
                pass

    # ══════════════════════════════════════════════════════════════════════════
    #  ORTAK YARDIMCILAR
    # ══════════════════════════════════════════════════════════════════════════
    def _update_info(self):
        n_total = len(self.participants)
        n_filtered = len(self.filtered_participants)

        if self._active_tab == "excel" and self.source_file:
            fname = Path(self.source_file).name
            if self._filter_rules:
                self._info_lbl.configure(
                    text=f"🔍  Filtrelendi: {fname}", text_color=COLORS["accent_warn"])
            else:
                self._info_lbl.configure(
                    text=f"✅  {fname}", text_color=COLORS["accent"])
        elif self._active_tab == "manual":
            self._info_lbl.configure(
                text=f"✏️  Manuel liste — {n_filtered} kişi" if n_filtered else "Manuel liste — henüz isim yok",
                text_color=COLORS["accent_alt"] if n_filtered else COLORS["text_muted"],
            )

        if n_total:
            if self._filter_rules:
                text = f"  Filtrelendi: {n_filtered:,} / {n_total:,}  "
                bg_color = COLORS["accent_warn"]
            else:
                text = f"  {n_total:,} katılımcı  "
                bg_color = COLORS["accent"]

            self._count_badge.configure(text=text, fg_color=bg_color)
            self._count_badge.grid(row=0, column=1, sticky="e", padx=8, pady=6)
        else:
            self._count_badge.grid_remove()

    # ══════════════════════════════════════════════════════════════════════════
    #  AYARLAR PANELİ
    # ══════════════════════════════════════════════════════════════════════════
    def _build_settings_panel(self, parent):
        # Sağ paneli CTkScrollableFrame yaparak dikey kaydırma çubuğu ekledik
        panel = ctk.CTkScrollableFrame(
            parent, fg_color=COLORS["bg_card"],
            corner_radius=CORNER_RADIUS, border_width=1,
            border_color=COLORS["border"], width=260,
            scrollbar_button_color=COLORS["border"],
            scrollbar_button_hover_color=COLORS["bg_card2"]
        )
        panel.grid(row=0, column=1, sticky="ns")
        panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(panel, text="⚙️  Çekiliş Ayarları",
                     font=FONTS["heading"], text_color=COLORS["text_primary"], anchor="w",
                     ).grid(row=0, column=0, sticky="w", padx=10, pady=(10, 10))

        # Çekiliş Başlığı
        ctk.CTkLabel(panel, text="Çekiliş Başlığı (İsteğe Bağlı)",
                     font=FONTS["small"], text_color=COLORS["text_secondary"], anchor="w",
                     ).grid(row=1, column=0, sticky="w", padx=10, pady=(0, 2))
        
        self.title_entry = ctk.CTkEntry(
            panel, font=FONTS["body"], placeholder_text="Örn: Konut Kurası",
            height=32, fg_color=COLORS["bg_input"], border_color=COLORS["border"],
            text_color=COLORS["text_primary"]
        )
        self.title_entry.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 8))

        # Çekiliş Güvenlik Kodu (Client Seed)
        import secrets
        ctk.CTkLabel(panel, text="Çekiliş Güvenlik Kodu (Otomatik)",
                     font=FONTS["small"], text_color=COLORS["accent_warn"], anchor="w",
                     ).grid(row=3, column=0, sticky="w", padx=10, pady=(0, 2))

        self.client_seed_entry = ctk.CTkEntry(
            panel, font=FONTS["body"],
            height=32, fg_color=COLORS["bg_input"], border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
        )
        self.client_seed_entry.grid(row=4, column=0, sticky="ew", padx=10, pady=(0, 8))
        # ── Güvenlik Kodu: Sadece Okunur (Security-Immutable Field) ──────────
        # 1) Değeri normal state'de yaz (readonly state insert'i reddeder)
        self.client_seed_entry.insert(0, secrets.token_hex(4).upper())  # 8 kar. kriptografik seed
        # 2) CTkEntry'yi readonly yap; text rengi COLORS["text_primary"] açık kalır
        #    (state="disabled" grilestirdiğinden tercih edilmez)
        self.client_seed_entry.configure(state="readonly")
        # 3) Native Tk entry widget'ını al ve etkileşimi katman katman kapat
        _native = self.client_seed_entry._entry  # type: ignore[attr-defined]
        _native.configure(takefocus=False, cursor="arrow")  # tab odağı yok, ok imleci
        _native.bind("<Button-1>",   lambda e: "break")  # fare tıklamasını yut
        _native.bind("<Button-3>",   lambda e: "break")  # sağ tıklamayı yut (kopyalama menüsü)
        _native.bind("<FocusIn>",    lambda e: self.client_seed_entry.master.focus_set())  # odağı ana widget'a kaydır
        _native.bind("<Key>",        lambda e: "break")  # her klavye tuşunu yut

        ctk.CTkFrame(panel, height=1, fg_color=COLORS["border"]
                     ).grid(row=5, column=0, sticky="ew", padx=10, pady=4)        # Filtreleme Butonu
        self.filter_btn = ctk.CTkButton(
            panel, text="🔍  Filtreleme Ayarları",
            font=FONTS["body"], height=32, corner_radius=8,
            fg_color=COLORS["bg_input"], hover_color=COLORS["bg_card2"],
            border_width=1, border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            state="disabled",
            command=self._open_filter_dialog,
        )
        self.filter_btn.grid(row=6, column=0, sticky="ew", padx=10, pady=(0, 8))

        ctk.CTkFrame(panel, height=1, fg_color=COLORS["border"]
                     ).grid(row=7, column=0, sticky="ew", padx=10, pady=4)

        # Asil
        ctk.CTkLabel(panel, text="Asil Kazanan Sayısı",
                     font=FONTS["small"], text_color=COLORS["text_secondary"], anchor="w",
                     ).grid(row=8, column=0, sticky="w", padx=10, pady=(0, 2))

        asil_box = ctk.CTkFrame(panel, fg_color=COLORS["bg_input"], corner_radius=8)
        asil_box.grid(row=9, column=0, sticky="ew", padx=10, pady=(0, 2))
        asil_box.grid_columnconfigure(0, weight=1)
        self.winners_entry = ctk.CTkEntry(
            asil_box, font=("Segoe UI", 20, "bold"), placeholder_text="10",
            height=44, fg_color="transparent", border_width=0,
            text_color=COLORS["accent"], justify="center",
        )
        self.winners_entry.grid(row=0, column=0, sticky="ew", padx=8, pady=2)
        self.winners_entry.insert(0, "10")
        self._spin_buttons(panel, row=10, entry=self.winners_entry, color=COLORS["accent"])

        ctk.CTkFrame(panel, height=1, fg_color=COLORS["border"]
                     ).grid(row=11, column=0, sticky="ew", padx=10, pady=6)

        # Yedek
        ctk.CTkLabel(panel, text="Yedek Kazanan Sayısı",
                     font=FONTS["small"], text_color=COLORS["text_secondary"], anchor="w",
                     ).grid(row=12, column=0, sticky="w", padx=10, pady=(0, 2))

        yedek_box = ctk.CTkFrame(panel, fg_color=COLORS["bg_input"], corner_radius=8)
        yedek_box.grid(row=13, column=0, sticky="ew", padx=10, pady=(0, 2))
        yedek_box.grid_columnconfigure(0, weight=1)
        self.alternates_entry = ctk.CTkEntry(
            yedek_box, font=("Segoe UI", 20, "bold"), placeholder_text="5",
            height=44, fg_color="transparent", border_width=0,
            text_color=COLORS["accent_warn"], justify="center",
        )
        self.alternates_entry.grid(row=0, column=0, sticky="ew", padx=8, pady=2)
        self.alternates_entry.insert(0, "5")
        self._spin_buttons(panel, row=14, entry=self.alternates_entry, color=COLORS["accent_warn"])

        ctk.CTkFrame(panel, height=1, fg_color=COLORS["border"]
                     ).grid(row=15, column=0, sticky="ew", padx=10, pady=6)

        self.summary_lbl = ctk.CTkLabel(
            panel, text="", font=FONTS["small"],
            text_color=COLORS["text_muted"], wraplength=220, justify="center",
        )
        self.summary_lbl.grid(row=16, column=0, padx=10, pady=(0, 10))
        self._update_summary()

        self.winners_entry.bind("<KeyRelease>",   lambda e: self._update_summary())
        self.alternates_entry.bind("<KeyRelease>", lambda e: self._update_summary())

    def _spin_buttons(self, parent, row, entry, color):
        bf = ctk.CTkFrame(parent, fg_color="transparent")
        bf.grid(row=row, column=0, sticky="ew", padx=10, pady=(0, 2))
        bf.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(bf, text="−", font=("Segoe UI", 16, "bold"),
                      width=60, height=26, corner_radius=6,
                      fg_color=COLORS["bg_input"], hover_color=COLORS["bg_card2"],
                      text_color=color,
                      command=lambda e=entry: self._spin(e, -1),
                      ).grid(row=0, column=0, sticky="ew", padx=(0, 4))
        ctk.CTkButton(bf, text="+", font=("Segoe UI", 16, "bold"),
                      width=60, height=26, corner_radius=6,
                      fg_color=COLORS["bg_input"], hover_color=COLORS["bg_card2"],
                      text_color=color,
                      command=lambda e=entry: self._spin(e, +1),
                      ).grid(row=0, column=1, sticky="ew", padx=(4, 0))

    def _spin(self, entry, delta):
        try:
            val = max(0, int(entry.get() or "0") + delta)
        except ValueError:
            val = 0
        entry.delete(0, "end")
        entry.insert(0, str(val))
        self._update_summary()

    def _update_summary(self):
        try:
            w = int(self.winners_entry.get() or "0")
            a = int(self.alternates_entry.get() or "0")
            total_req = w + a
            total_avail = len(self.filtered_participants)

            if self.participants:
                text = f"Havuz: {total_avail} kişi\nToplam {total_req} kişi seçilecek\n({w} asil + {a} yedek)"
            else:
                text = f"Toplam {total_req} kişi seçilecek\n({w} asil + {a} yedek)"

            self.summary_lbl.configure(
                text=text,
                text_color=COLORS["text_secondary"],
            )
        except ValueError:
            self.summary_lbl.configure(
                text="Geçersiz sayı", text_color=COLORS["accent_danger"])

    # ══════════════════════════════════════════════════════════════════════════
    #  BAŞLAT
    # ══════════════════════════════════════════════════════════════════════════
    def _on_start(self):

        try:
            num_w = int(self.winners_entry.get().strip() or "0")
            num_a = int(self.alternates_entry.get().strip() or "0")
        except ValueError:
            messagebox.showerror("Hata", "Lütfen geçerli sayılar girin.")
            return
        if num_w < 1:
            messagebox.showerror("Hata", "Asil kazanan sayısı en az 1 olmalıdır.")
            return
        if num_a < 0:
            messagebox.showerror("Hata", "Yedek sayısı negatif olamaz.")
            return
        total = num_w + num_a
        
        # Mükerrer kayıt kontrolü (Sadece kimlik kolonları için)
        key_field = None
        for col in self.column_names:
            col_lower = col.strip().lower()
            if any(x in col_lower for x in ["tc", "t.c", "kimlik", "vatandas", "pasaport", "passport"]):
                key_field = col
                break

        participants_to_draw = list(self.filtered_participants)

        if key_field:
            from app.core.filter_engine import FilterEngine
            duplicates = FilterEngine.find_duplicates(participants_to_draw, key_field)
            if duplicates:
                dup_details = []
                for val, indices in list(duplicates.items())[:5]:
                    rows_str = ", ".join(str(participants_to_draw[idx].row_index) for idx in indices)
                    dup_details.append(f"- {key_field} '{val}' (Satırlar: {rows_str})")
                
                detail_text = "\n".join(dup_details)
                if len(duplicates) > 5:
                    detail_text += f"\n... ve diğer {len(duplicates) - 5} mükerrer kayıt."
                
                msg = (
                    f"Listede {len(duplicates)} adet mükerrer (tekrarlanan) kayıt tespit edildi!\n\n"
                    f"{detail_text}\n\n"
                    "Bu mükerrer kayıtları otomatik olarak temizleyip (her kaydın sadece ilkini koruyarak) kuraya devam etmek istiyor musunuz?\n\n"
                    "EVET: Mükerrerleri siler ve kuraya başlar.\n"
                    "HAYIR: Mükerrerleri silmeden kuraya başlar.\n"
                    "İPTAL: Çekilişi başlatmayı iptal eder."
                )
                
                ans = messagebox.askyesnocancel("Mükerrer Kayıt Uyarısı", msg)
                if ans is None:  # İptal
                    return
                elif ans is True:  # Evet: mükerrerleri temizle
                    seen_vals = set()
                    cleaned_participants = []
                    for p in participants_to_draw:
                        val = str(p.fields.get(key_field, "")).strip()
                        if not val:
                            cleaned_participants.append(p)
                        elif val not in seen_vals:
                            seen_vals.add(val)
                            cleaned_participants.append(p)
                    participants_to_draw = cleaned_participants

        if total > len(participants_to_draw):
            messagebox.showerror(
                "Hata",
                f"Toplam seçilecek kişi sayısı ({total}), "
                f"katılımcı sayısını ({len(participants_to_draw)}) aşıyor!"
            )
            return

        self.on_start_draw(
            participants=participants_to_draw,
            column_names=self.column_names,
            source_file=self.source_file,
            num_winners=num_w,
            num_alternates=num_a,
            draw_title=self.title_entry.get().strip(),
            client_seed=self.client_seed_entry.get().strip(),
        )

    def _open_filter_dialog(self):
        if not self.column_names:
            return
        FilterDialog(
            self,
            column_names=self.column_names,
            participants=self.participants,
            current_rules=self._filter_rules,
            on_apply=self._apply_filter_rules
        )

    def _apply_filter_rules(self, rules):
        self._filter_rules = rules
        self._filter_engine.rules = rules
        self.filtered_participants = self._filter_engine.apply(self.participants)
        self._current_page = 0

        # Filtre butonunun stilini güncelle (aktifse vurgula)
        if rules:
            self.filter_btn.configure(
                text=f"🔍  Filtre Aktif ({len(rules)} Kural)",
                border_color=COLORS["accent_warn"],
                text_color=COLORS["accent_warn"]
            )
        else:
            self.filter_btn.configure(
                text="🔍  Filtreleme Ayarları",
                border_color=COLORS["border"],
                text_color=COLORS["text_primary"]
            )

        # Tabloyu yenile
        if self._active_tab == "excel":
            self._render_table(self._excel_table_frame)
        else:
            self._refresh_manual_table()

        self._update_info()
        self._update_summary()
