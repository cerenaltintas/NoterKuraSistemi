"""
Ana pencere — ekranlar arası geçiş, üst navigasyon çubuğu,
tam ekran (F11), arşiv, ayarlar.
"""
import sys
import os
import customtkinter as ctk


def _resource(relative_path: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__ + "/../../")))
    return os.path.join(base, relative_path)
from app.ui.theme import COLORS, FONTS, WINDOW_WIDTH, WINDOW_HEIGHT
from app.ui.main_screen    import MainScreen
from app.ui.lottery_window import DrawScreen as LotteryWindow
from app.ui.results_screen import ResultsScreen
from app.ui.archive_screen import ArchiveScreen
from app.ui.settings_dialog import SettingsDialog
from app.core.logger       import DrawLogger
from app.core.lottery      import ALGORITHM_NAME
from app.core              import settings as cfg
from app.models.participant import Participant


class MainWindow(ctk.CTk):
    def report_callback_exception(self, exc, val, tb):
        try:
            from pathlib import Path
            from datetime import datetime
            import traceback
            from app.core import settings as cfg
            log_dir = cfg.get_data_dir() / "logs"
            log_dir.mkdir(parents=True, exist_ok=True)
            with open(log_dir / "error.log", "a", encoding="utf-8") as f:
                f.write(f"=== ERROR {datetime.now().isoformat()} ===\n")
                traceback.print_exception(exc, val, tb, file=f)
                f.write("\n")
        except Exception:
            pass
        super().report_callback_exception(exc, val, tb)

    def __init__(self):
        super().__init__()
        self.title("Kura Sistemi — Noter Uygulaması")
        self._settings = cfg.load()
        theme = self._settings.get("theme", "dark")
        ctk.set_appearance_mode(theme)
        ctk.set_default_color_theme("dark-blue")
        self.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.minsize(860, 580)
        self.configure(fg_color=COLORS["bg_dark"])

        self._fullscreen = False
        self._current_frame: ctk.CTkFrame | None = None

        try:
            self.iconbitmap(_resource("assets/icon.ico"))
        except Exception:
            pass

        self.bind("<F11>", self._toggle_fullscreen)
        self.bind("<Escape>", self._exit_fullscreen)

        self._build_navbar()
        self._content = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        self._content.pack(fill="both", expand=True)

        self.show_main()

    # ── Navigasyon çubuğu ─────────────────────────────────────────────────────
    def _build_navbar(self):
        nb = ctk.CTkFrame(self, fg_color=COLORS["bg_card"],
                          corner_radius=0, height=44)
        nb.pack(fill="x", side="top")
        nb.pack_propagate(False)

        # Sol: uygulama adı
        ctk.CTkLabel(nb, text="🎰  KURA SİSTEMİ",
                     font=("Segoe UI", 13, "bold"),
                     text_color=COLORS["text_primary"],
                     ).pack(side="left", padx=16)

        # Sağ: butonlar
        ctk.CTkButton(nb, text="⚙️ Ayarlar",
                      font=FONTS["small"], width=90, height=30, corner_radius=6,
                      fg_color=COLORS["bg_input"], hover_color=COLORS["bg_card2"],
                      text_color=COLORS["text_secondary"],
                      command=self._open_settings,
                      ).pack(side="right", padx=(4, 12))

        ctk.CTkButton(nb, text="📚 Arşiv",
                      font=FONTS["small"], width=80, height=30, corner_radius=6,
                      fg_color=COLORS["bg_input"], hover_color=COLORS["bg_card2"],
                      text_color=COLORS["text_secondary"],
                      command=self.show_archive,
                      ).pack(side="right", padx=4)



    # ── Tam ekran ─────────────────────────────────────────────────────────────
    def _toggle_fullscreen(self, event=None):
        self._fullscreen = not self._fullscreen
        if self._fullscreen:
            self.attributes("-fullscreen", True)
        else:
            self.attributes("-fullscreen", False)
            self.state("normal")
            self.update_idletasks()
            # Windows'ta CustomTkinter başlık çubuğu rengini ve kenarlıklarını zorla yenile
            if hasattr(self, "_windows_set_titlebar_color"):
                try:
                    self._windows_set_titlebar_color(self._get_appearance_mode())
                except Exception:
                    pass

    def _exit_fullscreen(self, event=None):
        if self._fullscreen:
            self._fullscreen = False
            self.attributes("-fullscreen", False)
            self.state("normal")
            self.update_idletasks()
            # Windows'ta CustomTkinter başlık çubuğu rengini ve kenarlıklarını zorla yenile
            if hasattr(self, "_windows_set_titlebar_color"):
                try:
                    self._windows_set_titlebar_color(self._get_appearance_mode())
                except Exception:
                    pass

    # ── Ayarlar ───────────────────────────────────────────────────────────────
    def _open_settings(self):
        SettingsDialog(self, on_saved=self._on_settings_saved)

    def _on_settings_saved(self, new_settings: dict):
        self._settings = new_settings
        inst = new_settings.get("institution", "")
        self.title(f"Kura Sistemi — {inst}" if inst else "Kura Sistemi — Noter Uygulaması")
        
        # Temayı uygula
        theme = new_settings.get("theme", "dark")
        ctk.set_appearance_mode(theme)

        # Windows'ta başlık çubuğu rengini yenile
        if hasattr(self, "_windows_set_titlebar_color"):
            try:
                self._windows_set_titlebar_color(self._get_appearance_mode())
            except Exception:
                pass

        # Standart Tkinter bileşenlerinin renklerini güncellemek için ekranı yenile
        if self._current_frame:
            if isinstance(self._current_frame, MainScreen):
                self.show_main()
            elif isinstance(self._current_frame, ArchiveScreen):
                self.show_archive()
            elif isinstance(self._current_frame, LotteryWindow):
                if hasattr(self._current_frame, "update_settings"):
                    self._current_frame.update_settings()

    # ── Ekran geçişleri ───────────────────────────────────────────────────────
    def _clear(self):
        if self._current_frame:
            self._current_frame.destroy()
            self._current_frame = None

    def show_main(self):
        self._clear()
        frame = MainScreen(self._content, on_start_draw=self._on_start_draw)
        frame.pack(fill="both", expand=True)
        self._current_frame = frame

    def show_archive(self):
        self._clear()
        frame = ArchiveScreen(
            self._content,
            on_back=self.show_main,
            on_view_result=self._view_archived_result,
        )
        frame.pack(fill="both", expand=True)
        self._current_frame = frame

    def _view_archived_result(self, draw_id: str):
        """Arşivden bir çekiliş sonucunu görüntüler."""
        from app.core.archive import Archive
        from pathlib import Path
        arch_dir = cfg.get("archive_dir", "") or str(cfg.get_data_dir())
        try:
            db = Archive(str(Path(arch_dir) / "kura_arsiv.db"))
            draw_meta = db.get_draw(draw_id)
            winners, alternates, non_winners = db.get_results(draw_id, include_non_winners=True)
            import json
            col_names = json.loads(draw_meta.get("column_names", '["Ad Soyad"]'))

            draw_info = {
                "cekilis_id":       draw_meta["id"],
                "baslik":           draw_meta.get("title", ""),
                "tarih":            draw_meta.get("date", ""),
                "saat":             draw_meta.get("time", ""),
                "tarih_gosterim":   draw_meta.get("date","").replace("-","."),
                "saat_gosterim":    draw_meta.get("time",""),
                "tarih_saat":       f"{draw_meta.get('date','')} {draw_meta.get('time','')}",
                "toplam_katilimci": draw_meta.get("total_count", 0),
                "asil_sayisi":      draw_meta.get("winner_count", 0),
                "yedek_sayisi":     draw_meta.get("alt_count", 0),
                "kaynak_dosya":     draw_meta.get("source_file", ""),
                "pre_hash":         draw_meta.get("pre_hash", ""),
                "result_hash":      draw_meta.get("result_hash", ""),
                "algoritma":        draw_meta.get("algorithm", ALGORITHM_NAME),
                "server_seed":      draw_meta.get("server_seed", ""),
                "server_seed_commitment": draw_meta.get("server_seed_commitment", ""),
                "client_seed":      draw_meta.get("client_seed", ""),
            }
            self._show_results(winners, alternates, col_names, draw_info, non_winners)
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Hata", f"Arşiv kaydı açılamadı:\n{e}")

    def _on_start_draw(self, participants, column_names, source_file,
                       num_winners, num_alternates, draw_title="", client_seed=""):
        self._participants   = participants
        self._column_names   = column_names
        self._source_file    = source_file
        self._num_winners    = num_winners
        self._num_alternates = num_alternates
        self._draw_title     = draw_title

        # UI thread'i dondurmamak için bir "Loading" mesajı gösterelim
        loading_frame = ctk.CTkFrame(self._content, fg_color="transparent")
        loading_frame.pack(fill="both", expand=True)
        self._clear()
        self._current_frame = loading_frame
        
        ctk.CTkLabel(
            loading_frame, text="⏳ Kura Başlatılıyor...\nKriptografik hesaplamalar yapılıyor, lütfen bekleyin.",
            font=("Segoe UI", 24, "bold"), text_color=COLORS["text_primary"]
        ).place(relx=0.5, rely=0.5, anchor="center")
        self.update_idletasks()

        def _worker():
            from app.core.lottery import LotteryEngine
            import hashlib, json, secrets
            from datetime import datetime

            now = datetime.now()
            pre_timestamp = now.isoformat()
            server_seed = secrets.token_hex(32)
            
            engine = LotteryEngine(participants, server_seed=server_seed, client_seed=client_seed)
            
            pre_data = (
                json.dumps([p.fields for p in participants], ensure_ascii=False, sort_keys=True)
                + pre_timestamp
                + engine.server_seed
                + engine.client_seed
            )
            pre_hash = hashlib.sha256(pre_data.encode("utf-8")).hexdigest()

            pre_winners, pre_alternates = engine.draw(num_winners, num_alternates)
            
            return {
                "pre_hash": pre_hash,
                "pre_timestamp": pre_timestamp,
                "server_seed": engine.server_seed,
                "server_seed_commitment": engine.server_seed_commitment,
                "client_seed": engine.client_seed,
                "pre_winners": pre_winners,
                "pre_alternates": pre_alternates
            }

        def _done(result):
            self._pre_draw_info = result
            self._clear()
            frame = LotteryWindow(
                self._content,
                participants=participants,
                num_winners=num_winners,
                num_alternates=num_alternates,
                on_finished=self._on_draw_finished,
                pre_winners=result["pre_winners"],
                pre_alternates=result["pre_alternates"],
                pre_hash=result["pre_hash"],
                on_cancel=self.show_main,   # Kullanıcı iptali → ana menüye güvenli dönüş
            )
            frame.pack(fill="both", expand=True)
            self._current_frame = frame

        import threading
        def _thread_run():
            try:
                res = _worker()
                self.after(0, _done, res)
            except Exception as e:
                def _err():
                    from tkinter import messagebox
                    messagebox.showerror("Hata", f"Çekiliş başlatılırken hata oluştu:\n{e}")
                    self.show_main()
                self.after(0, _err)
                
        threading.Thread(target=_thread_run, daemon=True).start()

    def _on_draw_finished(self, winners: list[Participant], alternates: list[Participant]):
        settings = cfg.load()
        draw_info = DrawLogger.create_draw_info(
            participants=self._participants,
            winners=winners,
            alternates=alternates,
            source_file=self._source_file,
            title=getattr(self, "_draw_title", ""),
            pre_hash=self._pre_draw_info["pre_hash"],
            pre_timestamp=self._pre_draw_info["pre_timestamp"],
            server_seed=self._pre_draw_info["server_seed"],
            server_seed_commitment=self._pre_draw_info["server_seed_commitment"],
            client_seed=self._pre_draw_info["client_seed"],
        )
        
        winner_row_indices = {p.row_index for p in winners + alternates}
        non_winners = [p for p in self._participants if p.row_index not in winner_row_indices]
        self._show_results(winners, alternates, self._column_names, draw_info, non_winners)

    def _show_results(self, winners, alternates, column_names, draw_info, non_winners=None):
        self._clear()
        frame = ResultsScreen(
            self._content,
            winners=winners,
            alternates=alternates,
            column_names=column_names,
            draw_info=draw_info,
            on_new_draw=self.show_main,
            on_archive=self.show_archive,
            non_winners=non_winners,
        )
        frame.pack(fill="both", expand=True)
        self._current_frame = frame
