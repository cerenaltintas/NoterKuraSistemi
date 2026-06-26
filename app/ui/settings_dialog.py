"""
Ayarlar diyaloğu: kurum adı, logo, arşiv klasörü, animasyon hızı.
"""
import customtkinter as ctk
from tkinter import filedialog, TclError
from pathlib import Path
import webbrowser
from app.ui.theme import COLORS, FONTS, CORNER_RADIUS, PAD
from app.core import settings as cfg
from app.core.logger import logger


class SettingsDialog(ctk.CTkToplevel):
    def __init__(self, master, on_saved=None, **kwargs):
        super().__init__(master, **kwargs)
        self._after_ids = []
        self.on_saved = on_saved
        self.title("Ayarlar")
        self.geometry("520x480")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["bg_dark"])
        if self.winfo_exists():
            try:
                self.grab_set()       # modal
                self.lift()
            except TclError:
                logger.debug("Yok edilmiş bir pencereye erişim engellendi (init).")
        self._data = cfg.load()
        self._original_data = dict(self._data)
        self._build_ui()

    def after(self, ms, func=None, *args):
        after_id = super().after(ms, func, *args)
        if hasattr(self, '_after_ids') and self._after_ids is not None:
            self._after_ids.append(after_id)
        return after_id

    def destroy(self):
        if hasattr(self, '_after_ids') and self._after_ids is not None:
            for after_id in self._after_ids:
                try:
                    self.after_cancel(after_id)
                except Exception:
                    pass
            self._after_ids.clear()
            self._after_ids = None
        
        try:
            if self.winfo_exists():
                super().destroy()
        except TclError:
            pass

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Başlık
        ctk.CTkLabel(self, text="⚙️  Ayarlar", font=FONTS["heading"],
                     text_color=COLORS["text_primary"]
                     ).grid(row=0, column=0, pady=(PAD, 0))

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.grid(row=1, column=0, sticky="nsew", padx=PAD, pady=PAD)
        scroll.grid_columnconfigure(0, weight=1)

        # ── Kurum bilgileri ──
        self._section(scroll, 0, "🏛  Kurum Bilgileri")

        self._label(scroll, 1, "Kurum Adı")
        self._inst_entry = self._entry(scroll, 2,
                                       self._data.get("institution", ""),
                                       "Örn: Kadıköy 1. Noterliği")

        self._label(scroll, 3, "Kurum Logosu (PNG/JPG)")
        logo_row = ctk.CTkFrame(scroll, fg_color="transparent")
        logo_row.grid(row=4, column=0, sticky="ew", pady=(0, 8))
        logo_row.grid_columnconfigure(0, weight=1)
        self._logo_lbl = ctk.CTkLabel(
            logo_row,
            text=Path(self._data.get("logo_path","")).name or "Seçilmedi",
            font=FONTS["small"], text_color=COLORS["text_muted"], anchor="w",
        )
        self._logo_lbl.grid(row=0, column=0, sticky="w", padx=(0, 8))
        ctk.CTkButton(logo_row, text="Seç", width=70, height=30,
                      fg_color=COLORS["accent_alt"], hover_color="#4D9EFF",
                      font=FONTS["small"], command=self._pick_logo
                      ).grid(row=0, column=1)
        if self._data.get("logo_path"):
            ctk.CTkButton(logo_row, text="Kaldır", width=70, height=30,
                          fg_color=COLORS["bg_input"], hover_color=COLORS["accent_danger"],
                          text_color=COLORS["text_secondary"], font=FONTS["small"],
                          command=self._clear_logo
                          ).grid(row=0, column=2, padx=(4, 0))

        # ── Arşiv ──
        self._section(scroll, 5, "📚  Arşiv")
        self._label(scroll, 6, "Arşiv Klasörü")
        arch_row = ctk.CTkFrame(scroll, fg_color="transparent")
        arch_row.grid(row=7, column=0, sticky="ew", pady=(0, 8))
        arch_row.grid_columnconfigure(0, weight=1)
        self._arch_lbl = ctk.CTkLabel(
            arch_row,
            text=self._data.get("archive_dir") or "Seçilmedi (varsayılan: uygulama klasörü)",
            font=FONTS["small"], text_color=COLORS["text_muted"], anchor="w", wraplength=300,
        )
        self._arch_lbl.grid(row=0, column=0, sticky="w", padx=(0, 8))
        ctk.CTkButton(arch_row, text="Seç", width=70, height=30,
                      fg_color=COLORS["accent_alt"], hover_color="#4D9EFF",
                      font=FONTS["small"], command=self._pick_archive
                      ).grid(row=0, column=1)

        # ── Animasyon ──
        self._section(scroll, 8, "🎬  Animasyon")
        self._label(scroll, 9, "Kura Çekiş Hızı")
        self._speed_var = ctk.StringVar(value=self._data.get("draw_speed", "normal"))
        speed_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        speed_frame.grid(row=10, column=0, sticky="w", pady=(0, 8))
        for val, txt in [("slow", "Yavaş"), ("normal", "Normal"), ("fast", "Hızlı")]:
            ctk.CTkRadioButton(speed_frame, text=txt, variable=self._speed_var,
                               value=val, font=FONTS["body"],
                               text_color=COLORS["text_primary"],
                               fg_color=COLORS["accent"]
                               ).pack(side="left", padx=8)

        # Otomatik kayıt
        self._label(scroll, 11, "Otomatik PDF/Excel Kayıt")
        self._auto_var = ctk.BooleanVar(value=self._data.get("auto_save", True))
        ctk.CTkSwitch(scroll, text="Her çekilişi otomatik kaydet",
                      variable=self._auto_var, font=FONTS["body"],
                      text_color=COLORS["text_primary"],
                      progress_color=COLORS["accent"],
                      ).grid(row=12, column=0, sticky="w", pady=(0, PAD))

        # ── Görünüm Teması ──
        self._section(scroll, 13, "🎨  Görünüm Teması")
        self._label(scroll, 14, "Tema Seçimi")
        self._theme_var = ctk.StringVar(value=self._data.get("theme", "dark"))
        theme_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        theme_frame.grid(row=15, column=0, sticky="w", pady=(0, PAD))
        for val, txt in [("dark", "Koyu Tema"), ("light", "Açık Tema"), ("system", "Sistem Teması")]:
            ctk.CTkRadioButton(theme_frame, text=txt, variable=self._theme_var,
                               value=val, font=FONTS["body"],
                               text_color=COLORS["text_primary"],
                               fg_color=COLORS["accent"]
                               ).pack(side="left", padx=8)

        # ── Hakkında (Geliştirici Bilgisi) ──
        self._section(scroll, 16, "ℹ️  Hakkında")
        about_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        about_frame.grid(row=17, column=0, sticky="w", pady=(0, PAD))
        
        # 1. Başlık
        ctk.CTkLabel(about_frame, text="NoterKura", 
                     font=("Segoe UI", 14, "bold"), text_color=COLORS["text_primary"]).grid(row=0, column=0, sticky="w", pady=(0, 2))
        
        # 2. Açıklama
        ctk.CTkLabel(
            about_frame, 
            text="NoterKura, kura işlemlerinizi şeffaf ve hızlı bir şekilde yönetmenizi sağlayan bir araçtır.", 
            font=FONTS["body"], 
            text_color=COLORS["text_secondary"], 
            wraplength=450, 
            justify="left",
            anchor="w"
        ).grid(row=1, column=0, sticky="w", pady=(0, 10))
        
        # 3. Geliştirici
        ctk.CTkLabel(about_frame, text="Geliştirici: Ceren Altıntaş", 
                     font=FONTS["small"], text_color=COLORS["text_secondary"]).grid(row=2, column=0, sticky="w")
        
        # 4. GitHub (Clickable)
        lbl_github = ctk.CTkLabel(about_frame, text="GitHub: github.com/cerenaltintas", 
                                  font=FONTS["small"], text_color=COLORS.get("primary", "#1f538d"), cursor="hand2")
        lbl_github.grid(row=3, column=0, sticky="w")
        lbl_github.bind("<Button-1>", lambda e: webbrowser.open_new("https://github.com/cerenaltintas"))
        
        # 5. İletişim (Clickable)
        lbl_contact = ctk.CTkLabel(about_frame, text="Geri Bildirim & İletişim: altntsc@gmail.com", 
                                   font=FONTS["small"], text_color=COLORS.get("primary", "#1f538d"), cursor="hand2")
        lbl_contact.grid(row=4, column=0, sticky="w")
        lbl_contact.bind("<Button-1>", lambda e: webbrowser.open_new("mailto:altntsc@gmail.com"))
        
        # 6. Sürüm ve Telif
        ctk.CTkLabel(about_frame, text="Sürüm: v2.0.0 | © 2026", 
                     font=FONTS["small"], text_color=COLORS["text_muted"]).grid(row=5, column=0, sticky="w", pady=(10, 0))
        
        disclaimer_text = (
            "Yasal Uyarı: NoterKura, süreçleri kolaylaştırmak amacıyla geliştirilmiş bağımsız bir "
            "araçtır ve 'olduğu gibi' sunulmaktadır. Çıktıların resmi/hukuki bağlayıcılığı yoktur. "
            "Kullanımdan, sonuçlardan veya teknik aksaklıklardan doğabilecek zararlardan geliştirici "
            "sorumlu tutulamaz."
        )
        ctk.CTkLabel(
            about_frame, 
            text=disclaimer_text,
            font=("Segoe UI", 10, "italic"),
            text_color=COLORS.get("text_muted", "#888888"),
            wraplength=450,
            justify="left",
            anchor="w"
        ).grid(row=6, column=0, sticky="w", pady=(10, 0))

        # Butonlar
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=2, column=0, sticky="ew", padx=PAD, pady=(0, PAD))
        btn_frame.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(btn_frame, text="İptal", height=40, corner_radius=8,
                      fg_color=COLORS["bg_input"], hover_color=COLORS["bg_card2"],
                      text_color=COLORS["text_secondary"], font=FONTS["body"],
                      command=self.destroy
                      ).grid(row=0, column=0, sticky="ew", padx=(0, 4))
        self._save_btn = ctk.CTkButton(btn_frame, text="💾  Kaydet", height=40, corner_radius=8,
                      fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
                      font=FONTS["body"], command=self._save
                      )
        self._save_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        # İlk durum kontrolü
        self._check_changes()

        # Değişiklik takibi için olayları bağla
        self._inst_entry.bind("<KeyRelease>", self._check_changes)
        self._speed_var.trace_add("write", self._check_changes)
        self._auto_var.trace_add("write", self._check_changes)
        self._theme_var.trace_add("write", self._check_changes)

    # ── Helpers ───────────────────────────────────────────────────────────────
    def _section(self, parent, row, text):
        f = ctk.CTkFrame(parent, fg_color=COLORS["bg_card2"], corner_radius=6)
        f.grid(row=row, column=0, sticky="ew", pady=(12, 6))
        ctk.CTkLabel(f, text=text, font=FONTS["body"],
                     text_color=COLORS["accent_alt"]
                     ).grid(padx=10, pady=6, sticky="w")

    def _label(self, parent, row, text):
        ctk.CTkLabel(parent, text=text, font=FONTS["small"],
                     text_color=COLORS["text_secondary"], anchor="w"
                     ).grid(row=row, column=0, sticky="w", pady=(0, 2))

    def _entry(self, parent, row, value, placeholder):
        e = ctk.CTkEntry(parent, font=FONTS["body"], height=36,
                         placeholder_text=placeholder,
                         fg_color=COLORS["bg_input"], border_color=COLORS["border"],
                         text_color=COLORS["text_primary"])
        e.grid(row=row, column=0, sticky="ew", pady=(0, 8))
        if value:
            e.insert(0, value)
        return e

    def _pick_logo(self):
        if not self.winfo_exists(): return
        try:
            path = filedialog.askopenfilename(
                title="Logo Seç", filetypes=[("Resim", "*.png *.jpg *.jpeg *.bmp")])
            if path:
                self._data["logo_path"] = path
                self._logo_lbl.configure(text=Path(path).name, text_color=COLORS["accent"])
                self._check_changes()
        except TclError:
            logger.debug("Yok edilmiş bir pencereye erişim engellendi.")

    def _clear_logo(self):
        if not self.winfo_exists(): return
        try:
            self._data["logo_path"] = ""
            self._logo_lbl.configure(text="Seçilmedi", text_color=COLORS["text_muted"])
            self._check_changes()
        except TclError:
            logger.debug("Yok edilmiş bir pencereye erişim engellendi.")

    def _pick_archive(self):
        if not self.winfo_exists(): return
        try:
            path = filedialog.askdirectory(title="Arşiv Klasörü Seç")
            if path:
                self._data["archive_dir"] = path
                self._arch_lbl.configure(text=path, text_color=COLORS["accent"])
                self._check_changes()
        except TclError:
            logger.debug("Yok edilmiş bir pencereye erişim engellendi.")

    def _check_changes(self, *args):
        if not self.winfo_exists(): return
        try:
            # 1. Kurum adı karşılaştırması
            inst_changed = self._original_data.get("institution", "").strip() != self._inst_entry.get().strip()

            # 2. Logo path karşılaştırması
            logo_changed = self._original_data.get("logo_path", "") != self._data.get("logo_path", "")

            # 3. Arşiv klasörü karşılaştırması
            arch_changed = self._original_data.get("archive_dir", "") != self._data.get("archive_dir", "")

            # 4. Kura hızı karşılaştırması
            speed_changed = self._original_data.get("draw_speed", "normal") != self._speed_var.get()

            # 5. Otomatik kayıt karşılaştırması
            auto_changed = bool(self._original_data.get("auto_save", True)) != bool(self._auto_var.get())

            # 6. Tema karşılaştırması
            theme_changed = self._original_data.get("theme", "dark") != self._theme_var.get()

            has_changed = inst_changed or logo_changed or arch_changed or speed_changed or auto_changed or theme_changed

            if has_changed:
                self._save_btn.configure(
                    state="normal",
                    fg_color=COLORS["accent"],
                    hover_color=COLORS["accent_hover"],
                    text_color="#FFFFFF"
                )
            else:
                self._save_btn.configure(
                    state="disabled",
                    fg_color=COLORS["bg_input"],
                    text_color=COLORS["text_secondary"]
                )
        except TclError:
            logger.debug("Yok edilmiş bir pencereye erişim engellendi.")

    def _save(self):
        if not self.winfo_exists(): return
        try:
            self._data["institution"] = self._inst_entry.get().strip()
            self._data["draw_speed"]  = self._speed_var.get()
            self._data["auto_save"]   = self._auto_var.get()
            self._data["theme"]       = self._theme_var.get()
            cfg.save(self._data)
            if self.on_saved:
                self.on_saved(self._data)
            self.destroy()
        except TclError:
            logger.debug("Yok edilmiş bir pencereye erişim engellendi.")
