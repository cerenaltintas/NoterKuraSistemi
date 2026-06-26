"""
Geçmiş çekiliş arşivi ekranı.
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox, filedialog
from pathlib import Path
from app.ui.theme import COLORS, FONTS, CORNER_RADIUS, PAD
from app.core.archive import Archive
from app.core import settings as cfg


class ArchiveScreen(ctk.CTkFrame):
    def __init__(self, master, on_back, on_view_result, **kwargs):
        super().__init__(master, fg_color=COLORS["bg_dark"], **kwargs)
        self.on_back        = on_back
        self.on_view_result = on_view_result   # callback(draw_id)
        self._archive: Archive | None = None
        self._draws: list[dict] = []
        self._build_ui()
        self._load_archive()

    # ── Arşiv bağlantısı ─────────────────────────────────────────────────────
    def _get_archive(self) -> Archive | None:
        arch_dir = cfg.get("archive_dir", "")
        if not arch_dir:
            arch_dir = str(cfg.get_data_dir())
        db_path = str(Path(arch_dir) / "kura_arsiv.db")
        try:
            return Archive(db_path)
        except Exception as e:
            messagebox.showerror("Arşiv Hatası", f"Arşiv açılamadı:\n{e}")
            return None

    def _load_archive(self):
        self._archive = self._get_archive()
        if not self._archive:
            return
        self._draws = self._archive.list_draws()
        self._render_list()

    # ── UI ───────────────────────────────────────────────────────────────────
    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Başlık
        header = ctk.CTkFrame(self, fg_color=COLORS["bg_card"], corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(header, text="← Geri", font=FONTS["body"],
                      width=90, height=36, corner_radius=8,
                      fg_color=COLORS["bg_input"], hover_color=COLORS["bg_card2"],
                      text_color=COLORS["text_secondary"], command=self.on_back,
                      ).grid(row=0, column=0, padx=PAD, pady=PAD)

        ctk.CTkLabel(header, text="📚  Çekiliş Arşivi",
                     font=FONTS["heading"], text_color=COLORS["text_primary"],
                     ).grid(row=0, column=1, sticky="w")

        ctk.CTkButton(header, text="🔄 Yenile", font=FONTS["small"],
                      width=80, height=32, corner_radius=8,
                      fg_color=COLORS["bg_input"], hover_color=COLORS["bg_card2"],
                      text_color=COLORS["text_secondary"], command=self._load_archive,
                      ).grid(row=0, column=2, padx=PAD, pady=PAD)

        # Liste alanı
        self._list_frame = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0,
        )
        self._list_frame.grid(row=1, column=0, sticky="nsew", padx=PAD, pady=PAD)
        self._list_frame.grid_columnconfigure(0, weight=1)

    def _render_list(self):
        # Eski widgetları temizle
        for w in self._list_frame.winfo_children():
            w.destroy()

        if not self._draws:
            ctk.CTkLabel(self._list_frame,
                         text="📭  Henüz arşivlenmiş çekiliş bulunmuyor.",
                         font=FONTS["body"], text_color=COLORS["text_muted"],
                         ).grid(row=0, column=0, pady=60)
            return

        for i, draw in enumerate(self._draws):
            self._draw_row(i, draw)

    def _draw_row(self, row_idx: int, draw: dict):
        card = ctk.CTkFrame(
            self._list_frame,
            fg_color=COLORS["bg_card"],
            corner_radius=CORNER_RADIUS,
            border_width=1,
            border_color=COLORS["border"],
        )
        card.grid(row=row_idx, column=0, sticky="ew", pady=(0, 8))
        card.grid_columnconfigure(1, weight=1)

        # Sol renk bandı
        band_color = COLORS["accent"] if row_idx % 2 == 0 else COLORS["accent_alt"]
        band = ctk.CTkFrame(card, fg_color=band_color, corner_radius=0, width=6)
        band.grid(row=0, column=0, rowspan=2, sticky="nsw")
        band.grid_propagate(False)

        # Tarih ve başlık
        title_text = draw.get("title") or "İsimsiz Çekiliş"
        date_val   = draw.get("date", "")
        from datetime import datetime
        date_text = date_val
        for fmt in ("%d.%m.%Y", "%Y-%m-%d"):
            try:
                date_text = datetime.strptime(date_val, fmt).strftime("%d.%m.%Y")
                break
            except Exception:
                continue
        ctk.CTkLabel(card,
                     text=f"📅  {date_text}  —  {title_text}",
                     font=FONTS["heading"], text_color=COLORS["text_primary"], anchor="w",
                     ).grid(row=0, column=1, sticky="w", padx=12, pady=(10, 2))

        # Alt bilgi
        info = (f"👥 {draw.get('total_count', 0)} katılımcı   "
                f"🏆 {draw.get('winner_count', 0)} asil   "
                f"⭐ {draw.get('alt_count', 0)} yedek   "
                f"🕐 {draw.get('time', '')}")
        ctk.CTkLabel(card, text=info, font=FONTS["small"],
                     text_color=COLORS["text_muted"], anchor="w",
                     ).grid(row=1, column=1, sticky="w", padx=12, pady=(0, 10))

        # Butonlar
        btn_frame = ctk.CTkFrame(card, fg_color="transparent")
        btn_frame.grid(row=0, column=2, rowspan=2, padx=12, pady=8, sticky="ns")

        ctk.CTkButton(btn_frame, text="Görüntüle", font=FONTS["small"],
                      width=100, height=32, corner_radius=6,
                      fg_color=COLORS["accent_alt"], hover_color="#4D9EFF",
                      command=lambda did=draw["id"]: self.on_view_result(did),
                      ).pack(pady=(0, 4))

        if draw.get("pdf_path") and Path(draw["pdf_path"]).exists():
            ctk.CTkButton(btn_frame, text="PDF Aç", font=FONTS["small"],
                          width=100, height=32, corner_radius=6,
                          fg_color=COLORS["bg_input"], hover_color=COLORS["bg_card2"],
                          text_color=COLORS["text_secondary"],
                          command=lambda p=draw["pdf_path"]: self._open_pdf(p),
                          ).pack(pady=(0, 4))

        ctk.CTkButton(btn_frame, text="İsmi Düzenle", font=FONTS["small"],
                      width=100, height=32, corner_radius=6,
                      fg_color=COLORS["bg_input"], hover_color=COLORS["bg_card2"],
                      text_color=COLORS["text_secondary"],
                      command=lambda did=draw["id"], t=draw.get("title", ""): self._edit_title(did, t),
                      ).pack(pady=(0, 4))

        ctk.CTkButton(btn_frame, text="Sil", font=FONTS["small"],
                      width=100, height=32, corner_radius=6,
                      fg_color=COLORS["bg_input"], hover_color=COLORS["accent_danger"],
                      text_color=COLORS["text_secondary"],
                      command=lambda did=draw["id"]: self._delete(did),
                      ).pack(pady=(0, 4))
                      
        ctk.CTkButton(btn_frame, text="Doğrula", font=FONTS["small"],
                      width=100, height=32, corner_radius=6,
                      fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"],
                      command=lambda d=draw: self._verify_draw(d),
                      ).pack()

    def _verify_draw(self, draw: dict) -> None:
        from app.ui.verification_window import VerificationWindow
        VerificationWindow(
            self,
            draw_id=draw["id"],
            server_seed=draw.get("server_seed", ""),
            client_seed=draw.get("client_seed", ""),
            num_winners=int(draw.get("winner_count", 0)),
            num_alternates=int(draw.get("alt_count", 0)),
            total_count=int(draw.get("total_count", 0)),
            db_path=str(self._archive.db_path),
        )

    def _edit_title(self, draw_id: str, old_title: str):
        dialog = ctk.CTkInputDialog(text="Çekiliş için yeni bir isim girin:", title="Kura İsmini Düzenle")
        new_title = dialog.get_input()
        if new_title is not None:
            new_title = new_title.strip()
            if new_title:
                if self._archive:
                    self._archive.update_title(draw_id, new_title)
                self._load_archive()

    def _open_pdf(self, path: str):
        import subprocess, os
        try:
            os.startfile(path)
        except Exception:
            try:
                subprocess.Popen(["start", path], shell=True)
            except Exception as e:
                messagebox.showerror("Hata", f"PDF açılamadı:\n{e}")

    def _delete(self, draw_id: str):
        if messagebox.askyesno("Sil", "Bu çekiliş kalıcı olarak silinecek. Emin misiniz?"):
            if self._archive:
                self._archive.delete_draw(draw_id)
            self._load_archive()
