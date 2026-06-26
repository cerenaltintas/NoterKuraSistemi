"""
Çekiliş animasyon ekranı.
Her kazanan slot-machine efektiyle tek tek açıklanır.
Asil → Yedek sırasıyla devam eder.
"""
import tkinter as tk
import random
import math
import time
import logging
import customtkinter as ctk
from app.ui.theme import COLORS, FONTS, CORNER_RADIUS, PAD, get_color
from app.models.participant import Participant
from app.core.lottery import LotteryEngine

_logger = logging.getLogger(__name__)


# Animasyon parametreleri
SLOT_ROWS      = 11      # Slotta görünen isim sayısı
SPIN_DURATION  = 3000   # ms — toplam dönme süresi
FAST_INTERVAL  = 40     # ms — hızlı dönme aralığı
SLOW_INTERVAL  = 160    # ms — yavaş dönme aralığı


def _ease_out(t: float) -> float:
    """0-1 arasında ease-out eğrisi (yavaşlama)."""
    return 1 - (1 - t) ** 2


class DrawScreen(ctk.CTkFrame):
    def __init__(self, master, participants, num_winners, num_alternates, on_finished, pre_winners, pre_alternates, pre_hash="", on_cancel=None, **kwargs):
        super().__init__(master, fg_color=COLORS["bg_dark"], **kwargs)
        self.all_participants: list[Participant] = list(participants)
        self.num_winners = num_winners
        self.num_alternates = num_alternates
        self.on_finished = on_finished   # callback(winners, alternates)
        self.on_cancel = on_cancel       # callback — iptal/ana menü dönüş
        self.pre_winners = list(pre_winners)
        self.pre_alternates = list(pre_alternates)
        self.pre_hash = pre_hash

        # Durum
        self._pool: list[Participant] = list(participants)
        self._winners: list[Participant] = []
        self._alternates: list[Participant] = []
        self._phase = "winners"   # "winners" | "alternates"
        self._spinning = False
        self._spin_job = None
        self._resize_job = None          # Canvas boyut değişikliği debounce işi
        self._current_winner: Participant | None = None
        
        # Çekiliş hızını ayarla
        self.update_settings()
        
        # En uzun display ismini bul (tüm isimlerin font boyutunun uniform/tek tip olması için)
        self._max_display_len = max((len(p.get_display_text()) for p in self.all_participants), default=20)

        self._build_ui()
        self._update_header()

    def update_settings(self):
        from app.core import settings as cfg
        settings_data = cfg.load()
        speed = settings_data.get("draw_speed", "normal")
        if speed == "slow":
            self._spin_duration = 5000  # 5 saniye
        elif speed == "fast":
            self._spin_duration = 1200  # 1.2 saniye
        else:
            self._spin_duration = 3000  # 3 saniye (normal)

    # ──────────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)  # header
        self.grid_rowconfigure(1, weight=1)  # slot area
        self.grid_rowconfigure(2, weight=0)  # sidebar + controls

        # ── Üst başlık ──
        self._header_frame = ctk.CTkFrame(self, fg_color=COLORS["bg_card"], corner_radius=0)
        self._header_frame.grid(row=0, column=0, sticky="ew")
        self._header_frame.grid_columnconfigure(0, weight=1)  # Tüm etiketler merkeze otursun

        # İptal / Ana Menü butonu (sol üst köşe) - place ile yerleştirerek merkezlemeyi bozmasını engelliyoruz
        self._cancel_btn = ctk.CTkButton(
            self._header_frame,
            text="⬅  İptal / Ana Menü",
            font=FONTS["small"],
            width=150, height=32,
            corner_radius=6,
            fg_color=COLORS["bg_input"],
            hover_color=COLORS["accent_danger"],
            text_color=COLORS["text_secondary"],
            command=self._cancel_draw,
        )
        self._cancel_btn.place(x=16, y=16)

        self._phase_lbl = ctk.CTkLabel(
            self._header_frame, text="", font=FONTS["heading"],
            text_color=COLORS["text_secondary"]
        )
        self._phase_lbl.grid(row=0, column=0, pady=(16, 4))

        self._progress_lbl = ctk.CTkLabel(
            self._header_frame, text="", font=FONTS["title"],
            text_color=COLORS["text_primary"]
        )
        self._progress_lbl.grid(row=1, column=0, pady=(0, 8))

        if self.pre_hash:
            ctk.CTkLabel(
                self._header_frame,
                text=f"🔐  Öncesi Hash: {self.pre_hash}",
                font=("Consolas", 8),
                text_color=COLORS["text_muted"],
            ).grid(row=2, column=0, pady=(0, 10))

        # ── Ana içerik alanı ──
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=1, column=0, sticky="nsew", padx=40, pady=20)
        content.grid_columnconfigure(0, weight=2)   # slot
        content.grid_columnconfigure(1, weight=1)   # seçilenler listesi
        content.grid_rowconfigure(0, weight=1)

        # Slot makinesi
        self._build_slot(content)

        # Seçilenler yan paneli
        self._build_side_panel(content)

        # ── Alt kontroller ──
        ctrl_frame = ctk.CTkFrame(self, fg_color=COLORS["bg_card"], corner_radius=0)
        ctrl_frame.grid(row=2, column=0, sticky="ew", pady=(2, 0))
        ctrl_frame.grid_columnconfigure((0, 1, 2), weight=1)

        self._spin_btn = ctk.CTkButton(
            ctrl_frame,
            text="▶  ÇEK",
            font=FONTS["heading"],
            height=52,
            corner_radius=0,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self._start_spin,
        )
        self._spin_btn.grid(row=0, column=0, columnspan=3, sticky="ew")

        self._finish_btn = ctk.CTkButton(
            ctrl_frame,
            text="✅  Sonuçları Göster",
            font=FONTS["heading"],
            height=52,
            corner_radius=0,
            fg_color=COLORS["accent_alt"],
            hover_color="#4D9EFF",
            state="disabled",
            command=self._finish,
        )
        self._finish_btn.grid(row=1, column=0, columnspan=3, sticky="ew")

    def _build_slot(self, parent):
        """Slot makinesi widget'ı."""
        slot_outer = ctk.CTkFrame(
            parent, fg_color=COLORS["bg_card"], corner_radius=CORNER_RADIUS,
            border_width=1, border_color=COLORS["border"]
        )
        slot_outer.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        slot_outer.grid_rowconfigure(0, weight=1)
        slot_outer.grid_columnconfigure(0, weight=1)

        # Slot Canvas
        self._slot_canvas = tk.Canvas(
            slot_outer,
            bg=get_color("bg_card"),
            highlightthickness=0,
        )
        self._slot_canvas.grid(row=0, column=0, sticky="nsew", padx=2, pady=2)
        
        self._canvas_w = 800
        self._canvas_h = 400
        self._slot_canvas.bind("<Configure>", self._on_canvas_resize)

        # Seçilen kazanan etiketi (slotun altında)
        self._winner_frame = ctk.CTkFrame(
            slot_outer, fg_color=COLORS["winner_bg"], corner_radius=0, height=80
        )
        self._winner_frame.grid(row=1, column=0, sticky="ew")
        self._winner_frame.grid_columnconfigure(0, weight=1)
        self._winner_frame.grid_propagate(False)

        self._winner_lbl = ctk.CTkLabel(
            self._winner_frame,
            text="🎰  Çekilişe hazır",
            font=("Segoe UI", 24, "bold"),
            text_color=COLORS["winner_gold"],
        )
        self._winner_lbl.grid(row=0, column=0, pady=16)

        # Canvas için isim listesi
        self._slot_names: list[str] = []
        self._slot_offset: int = 0   # piksel kaydırma
        self._row_height: int = 50

    def _build_side_panel(self, parent):
        """Seçilenler listesi paneli."""
        panel = ctk.CTkFrame(
            parent, fg_color=COLORS["bg_card"], corner_radius=CORNER_RADIUS,
            border_width=1, border_color=COLORS["border"]
        )
        panel.grid(row=0, column=1, sticky="nsew")
        panel.grid_rowconfigure(1, weight=1)
        panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            panel, text="Seçilenler", font=FONTS["heading"],
            text_color=COLORS["text_secondary"], anchor="w"
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(12, 4))

        self._side_scroll = ctk.CTkScrollableFrame(
            panel, fg_color="transparent", corner_radius=0
        )
        self._side_scroll.grid(row=1, column=0, sticky="nsew", padx=4, pady=(0, 4))
        self._side_scroll.grid_columnconfigure(0, weight=1)

        self._side_rows: list[ctk.CTkFrame] = []

    # ──────────────────────────────────────────────────────────────────────────
    def _update_header(self):
        total = self.num_winners if self._phase == "winners" else self.num_alternates
        done  = len(self._winners) if self._phase == "winners" else len(self._alternates)

        if self._phase == "winners":
            self._phase_lbl.configure(text="ASİL KAZANANLAR", text_color=COLORS["accent"])
            self._progress_lbl.configure(
                text=f"{done}  /  {total}",
                text_color=COLORS["accent"]
            )
        else:
            self._phase_lbl.configure(text="YEDEK KAZANANLAR", text_color=COLORS["accent_warn"])
            self._progress_lbl.configure(
                text=f"{done}  /  {total}",
                text_color=COLORS["accent_warn"]
            )

    # ──────────────────────────────────────────────────────────────────────────
    def _on_canvas_resize(self, event):
        self._canvas_w = event.width
        self._canvas_h = event.height
        # Debounce: Hızlı ardışık resize olaylarında performans kaybını önle
        if self._resize_job:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(50, self._debounced_resize)

    def _debounced_resize(self):
        """Debounce edilmiş canvas boyut değişikliği işleyicisi."""
        self._resize_job = None
        h = max(32, self._canvas_h // SLOT_ROWS)
        self._row_height = h
        self._redraw_slot()

    def _redraw_slot(self):
        """Canvas'ı temizleyip slot satırlarını çizer."""
        c = self._slot_canvas
        c.delete("all")
        w = self._canvas_w
        total_h = self._canvas_h
        h = self._row_height

        if not self._slot_names:
            c.create_text(
                w // 2, total_h // 2,
                text="▶  Çekilişe başlamak için butona basın",
                fill=get_color("text_muted"),
                font=FONTS["body"],
            )
            return
        center_y = total_h // 2

        # Tüm satırlar için uniform (tek tip) ölçek hesaplama:
        # En uzun isme ve canvas genişliğine göre tek bir font boyutu seçilir.
        base_size = 15  # Punto boyutu küçültüldü (22'den 15'e)
        max_len = max(15, self._max_display_len)
        # Karakter başına ortalama genişlik çarpanı (yaklaşık 0.58 * font_size)
        required_scale = (w - 60) / (max_len * base_size * 0.58)
        slot_scale = min(1.0, max(0.5, required_scale))

        # offset: kaydırma (animasyon için)
        for i, name in enumerate(self._slot_names):
            y = center_y + (i - len(self._slot_names) // 2) * h + self._slot_offset

            if abs(y - center_y) < h // 2:
                # Ortadaki satır — vurgulu
                color = get_color("anim_active")
                size  = int(base_size * 1.2 * slot_scale)
                weight = "bold"
                # Arka plan vurgusu
                c.create_rectangle(0, y - h // 2, w, y + h // 2,
                                   fill=get_color("bg_card2"), outline="")
                # Yan çizgiler
                c.create_line(0, y - h // 2, w, y - h // 2,
                              fill=get_color("accent"), width=1)
                c.create_line(0, y + h // 2, w, y + h // 2,
                              fill=get_color("accent"), width=1)
            else:
                # Uzaklığa göre soluklaştır
                dist_ratio = min(abs(y - center_y) / (total_h // 2), 1.0)
                alpha = int(255 * (1 - dist_ratio * 0.85))
                hex_alpha = f"#{alpha:02x}{alpha:02x}{alpha:02x}"
                # tkinter renk interpolasyonu — basit gri fade
                grey = int(0x8B + (0xE6 - 0x8B) * (1 - dist_ratio))
                color = f"#{grey:02x}{grey:02x}{grey:02x}"
                size   = int(base_size * slot_scale)
                weight = "normal"

            if 0 < y < total_h + h:
                c.create_text(
                    w // 2, y,
                    text=name,
                    fill=color,
                    font=("Segoe UI", size, weight),
                )

    # ──────────────────────────────────────────────────────────────────────────
    def _start_spin(self):
        if self._spinning:
            return
        try:
            # Faz bitişi kontrolü
            if self._phase == "winners" and len(self._winners) >= self.num_winners:
                if self.num_alternates > 0:
                    self._switch_phase()
                    return
                else:
                    self._finish()
                    return

            if self._phase == "alternates" and len(self._alternates) >= self.num_alternates:
                self._finish()
                return

            self._spinning = True
            self._spin_btn.configure(state="disabled", text="⏳  Çekiliyor...")

            # Provably Fair kura daha önce yapıldı, animasyon için sıradaki kazananı çekiyoruz
            if self._phase == "winners":
                self._current_winner = self.pre_winners.pop(0)
            else:
                self._current_winner = self.pre_alternates.pop(0)
            self._pool.remove(self._current_winner)

            # Fiziksel çark mantığı: Sabit bir dizi üzerinde kaydıracağız.
            names_pool = [p.get_display_text() for p in self.all_participants if p != self._current_winner]
            if not names_pool:
                names_pool = ["· · ·", "· · ·", "· · ·"]
            random.shuffle(names_pool)

            # Çekiliş hızına göre hedef kaydırma adım sayısını dinamik belirle
            if self._spin_duration == 5000:
                self._target_shifts = 250  # Yavaş hızda 250 isim geçer (saniyede 50 isim, zengin ve uzun akış)
            elif self._spin_duration == 1200:
                self._target_shifts = 150  # Hızlı hızda 150 isim geçer (saniyede 125 isim, çok hızlı blur akış)
            else:
                self._target_shifts = 200  # Normal hızda 200 isim geçer (saniyede 66.7 isim, dengeli hızlı akış)
            self._visible_count = SLOT_ROWS + 2  # Ekranda çizilecek satır sayısı (tek sayı: 9)
            center_idx = self._visible_count // 2  # 4

            # Çark listesini oluştur
            seq = (names_pool * (self._target_shifts // len(names_pool) + 2))[:self._target_shifts + center_idx]
            # Kazananı tam hedef indeksine koy
            seq.insert(self._target_shifts + center_idx, self._current_winner.get_display_text())
            # Sonuna dolgu ekle
            padding = (names_pool * (self._visible_count // len(names_pool) + 1))[:self._visible_count]
            seq.extend(padding)

            self._full_sequence = seq
            self._slot_offset = 0

            self._spin_start_time = time.perf_counter() * 1000
            self._animate_spin()
        except Exception as e:
            self._spinning = False
            from tkinter import messagebox
            messagebox.showerror("Hata", f"Çekiliş sırasında beklenmeyen hata:\n{e}")

    def _animate_spin(self):
        """Frame-by-frame slot animasyonu."""
        try:
            now = time.perf_counter() * 1000
            elapsed = now - self._spin_start_time
            t = min(elapsed / self._spin_duration, 1.0)
            eased = _ease_out(t)

            # Toplam gidilecek mesafe
            total_distance = self._target_shifts * self._row_height
            current_distance = total_distance * eased

            shift = int(current_distance // self._row_height)
            self._slot_offset = -(current_distance % self._row_height)

            # Görünür pencereyi ayarla
            self._slot_names = self._full_sequence[shift : shift + self._visible_count]

            self._redraw_slot()

            if t < 1.0:
                # 60 FPS hedefleniyor (16ms), ama tkinter için 25-30ms daha stabildir.
                self._spin_job = self.after(25, self._animate_spin)
            else:
                self._on_spin_done()
        except Exception as e:
            self._spinning = False
            from tkinter import messagebox
            messagebox.showerror("Hata", f"Çekiliş sırasında beklenmeyen hata:\n{e}")

    def _on_spin_done(self):
        """Animasyon bitti — kazananı göster."""
        try:
            self._spinning = False
            winner = self._current_winner

            # Zaten kazanan tam ortada durdu (t=1.0 olduğu için offset=0 ve winner center_idx'te)
            # Sadece son bir kez tam oturduğunu garantileyelim:
            self._slot_offset = 0
            shift = self._target_shifts
            self._slot_names = self._full_sequence[shift : shift + self._visible_count]
            self._redraw_slot()

            # Alt etiket (Kazanan)
            win_text = f"🏆  {winner.get_display_text()}"
            font_size = 18 if len(win_text) < 45 else 14  # Kazanan punto boyutu küçültüldü

            # Kazananı listeye ekle ve rengi belirle
            if self._phase == "winners":
                self._winners.append(winner)
                num = len(self._winners)
                badge_color = COLORS["accent"] # Yeşil (Asil)
                win_text_color = COLORS["accent"]
            else:
                self._alternates.append(winner)
                num = len(self._alternates)
                badge_color = COLORS["accent_warn"] # Sarı/Turuncu (Yedek)
                win_text_color = COLORS["accent_warn"]

            self._winner_lbl.configure(
                text=win_text,
                font=("Segoe UI", font_size, "bold"),
                text_color=win_text_color
            )
            self._winner_frame.configure(fg_color=COLORS["winner_bg"])

            self._add_side_row(winner, num, badge_color)
            self._update_header()

            # Sonraki adım
            total = self.num_winners if self._phase == "winners" else self.num_alternates
            done  = len(self._winners) if self._phase == "winners" else len(self._alternates)

            if done >= total:
                if self._phase == "winners" and self.num_alternates > 0:
                    self._spin_btn.configure(
                        state="normal",
                        text="▶  YEDEK KURASI BAŞLAT",
                        fg_color=COLORS["accent_warn"],
                        hover_color="#E0AA33",
                    )
                elif self._phase == "alternates" or self.num_alternates == 0:
                    self._spin_btn.configure(state="disabled", text="✓ Tüm çekiliş tamamlandı")
                    self._finish_btn.configure(state="normal")
            else:
                self._spin_btn.configure(
                    state="normal",
                    text=f"▶  ÇEK  ({total - done} kişi kaldı)",
                )
        except Exception as e:
            self._spinning = False
            from tkinter import messagebox
            messagebox.showerror("Hata", f"Çekiliş sırasında beklenmeyen hata:\n{e}")

    def _switch_phase(self):
        """Asil → Yedek fazına geç."""
        self._phase = "alternates"
        self._pool  = [p for p in self.all_participants
                       if p not in self._winners]
        self._update_header()
        self._winner_lbl.configure(text="⭐  Yedek kura başlıyor...", text_color=COLORS["accent_warn"])

        # Ayırıcı satır
        sep = ctk.CTkLabel(
            self._side_scroll,
            text="── YEDEK KAZANANLAR ──",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        )
        sep.grid(row=len(self._side_rows) + 1, column=0, pady=(8, 4), sticky="ew")

        self._spin_btn.configure(
            state="normal",
            text="▶  ÇEK",
            fg_color=COLORS["accent_warn"],
            hover_color="#E0AA33",
        )

    def _add_side_row(self, participant: Participant, num: int, color: str):
        """Yan panele kazanan satırı ekler."""
        row_frame = ctk.CTkFrame(
            self._side_scroll,
            fg_color=COLORS["bg_input"],
            corner_radius=6,
        )
        row_idx = len(self._side_rows)
        row_frame.grid(row=row_idx, column=0, sticky="ew", padx=4, pady=2)
        row_frame.grid_columnconfigure(1, weight=1)

        # Numara rozeti
        badge = ctk.CTkLabel(
            row_frame,
            text=f"{num}",
            font=("Segoe UI", 11, "bold"),
            text_color="#FFFFFF",
            fg_color=color,
            corner_radius=12,
            width=28,
            height=28,
        )
        badge.grid(row=0, column=0, padx=(8, 6), pady=6)

        # İsim
        ctk.CTkLabel(
            row_frame,
            text=participant.get_display_text(),
            font=FONTS["body"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).grid(row=0, column=1, sticky="w", pady=6)

        self._side_rows.append(row_frame)
        self._side_scroll._parent_canvas.yview_moveto(1.0)

    # ──────────────────────────────────────────────────────────────────────────
    def _cancel_draw(self) -> None:
        """
        UI Görevi — Sorumlulukların Ayrılığı (SoC) prensibi gereği bu metot
        yalnızca şu iki UI işlemini üstlenir:
          1. Animasyon devam ediyorsa işlemi engelle.
          2. Kullanıcıya onay diyaloğunu göster; onay gelirse iş mantığını
             public cancel() metoduna devret.
        İptal mantığı (state temizleme, zamanlayıcı iptali, loglama) buraya
        ait değildir; cancel() metodundadır.
        """
        from tkinter import messagebox
        if self._spinning:
            return  # Animasyon sırasında iptal işlemi engellenir
        if messagebox.askyesno(
            "Çekiliş İptali",
            "Çekilişi iptal edip ana menüye dönmek istediğinize emin misiniz?\n\n"
            "Dikkat: Çekiliş ilerlemesi kaybolacaktır.",
        ):
            self.cancel()  # İş mantığını core metoduna devret

    def cancel(self) -> None:
        """
        İş Mantığı / Core Metodu — UI bileşenlerinden bağımsız olarak
        çağrılabilir ve test edilebilir public API.

        Sorumlulukları:
          • Tüm tkinter zamanlayıcılarını (after() görevleri) güvenle iptal et.
          • Nesnenin iç durumunu (state) açıkça sıfırla; bellek kalıntısı bırakma.
          • İşlemi logla.
          • Olası hata durumunda dahi uygulamanın "zombi" state'e girmesini
            önlemek için on_cancel callback'ini kesinlikle finally bloğunda çağır.
        """
        try:
            # ── 1. Zamanlayıcı Temizliği ─────────────────────────────────────
            # Slot animasyonu zamanlayıcısı
            if self._spin_job is not None:
                self.after_cancel(self._spin_job)
                self._spin_job = None
                _logger.debug("DrawScreen.cancel: _spin_job zamanlayıcısı iptal edildi.")

            # Canvas boyut değişikliği debounce zamanlayıcısı
            if self._resize_job is not None:
                self.after_cancel(self._resize_job)
                self._resize_job = None
                _logger.debug("DrawScreen.cancel: _resize_job zamanlayıcısı iptal edildi.")

            # ── 2. İç Durum Sıfırlama (Bellek Güvenliği) ─────────────────────
            self._spinning = False
            self._slot_names.clear()
            self._current_winner = None

            _logger.info("DrawScreen.cancel: Çekiliş kullanıcı tarafından iptal edildi. "
                         "Tüm zamanlayıcılar ve iç durum temizlendi.")

        except Exception as exc:
            # Temizlik sırasında oluşan beklenmedik hata loglanır;
            # uygulama askıda (zombi state) kalmasın diye akış finally'e geçer.
            _logger.exception(
                "DrawScreen.cancel: Temizlik sırasında beklenmedik hata oluştu: %s", exc
            )
        finally:
            # ── 3. Callback — Her Koşulda Çalışır ───────────────────────────
            # finally bloğu, yukarıda exception olsa bile on_cancel'ın
            # çağrılmasını garantiler; böylece UI asla kilitlenmez.
            if callable(self.on_cancel):
                self.on_cancel()
            else:
                _logger.warning(
                    "DrawScreen.cancel: on_cancel callback tanımlı değil veya çağrılabilir "
                    "değil (tip: %s). Ana menüye dönüş gerçekleştirilemedi.",
                    type(self.on_cancel).__name__,
                )

    # ──────────────────────────────────────────────────────────────────────────
    def _finish(self):
        self.on_finished(self._winners, self._alternates)
