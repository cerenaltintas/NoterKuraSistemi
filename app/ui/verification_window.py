"""
Çekiliş Doğrulama Penceresi (Offline / Provably Fair)

Mimari Notlar:
  - draw_provably_fair() fonksiyonu doğru imzayla çağrılır:
      (server_seed, client_seed, participants, num_winners, num_alternates)
  - Tam çekiliş akışı simüle edilir (HTML aracıyla birebir aynı algoritma).
  - Harici web motoru gömülmez; HTML aracı webbrowser modülü ile açılır.
  - Tüm hatalar kullanıcı dostu mesajlarla gösterilir, detaylar dosyaya loglanır.
"""
from __future__ import annotations

import copy
import logging
import sys
import webbrowser
from pathlib import Path
from tkinter import messagebox
from typing import List, Tuple

import customtkinter as ctk
import tkinter as tk

from app.core.archive import Archive
from app.core.provably_fair import draw_provably_fair
from app.models.participant import Participant
from app.ui.theme import COLORS, CORNER_RADIUS, FONTS, PAD

# ── Modül seviyesi logger (hata detayları dosyaya yazılır, UI'a yansımaz) ─────
logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────────────
# Yardımcı: PyInstaller/Nuitka derleme ortamına duyarlı path çözücü
# ──────────────────────────────────────────────────────────────────────────────
def _resolve_html_tool_path() -> Path:
    """
    dogrulama_araci.html dosyasının mutlak yolunu güvenli şekilde döner.

    Geliştirme ortamında:   <proje_koku>/dogrulama_araci.html
    Dondurulmuş (.exe):     sys._MEIPASS/dogrulama_araci.html

    Path Traversal Koruması: Çözümlenen yolun beklenen kök dizin içinde
    kaldığı kontrol edilir; dışarıya çıkış SecurityError fırlatır.
    """
    if getattr(sys, "frozen", False):
        # PyInstaller / Nuitka bundle — çalıştırılabilir (.exe) dosyasının bulunduğu dizin
        base_dir = Path(sys.executable).resolve().parent
    else:
        # Geliştirme: bu dosya app/ui/verification_window.py
        # Proje kökü: ../../.. → noter-kura/
        base_dir = Path(__file__).resolve().parent.parent.parent

    html_path = (base_dir / "dogrulama_araci.html").resolve()

    # Defansif kontrol: path traversal saldırısı veya sembolik link sapması
    try:
        html_path.relative_to(base_dir)
    except ValueError as exc:
        raise SecurityError(
            f"Güvenlik ihlali: HTML yolu beklenen dizin dışına çıkıyor. "
            f"base={base_dir!r}, path={html_path!r}"
        ) from exc

    return html_path


class SecurityError(Exception):
    """Path traversal veya dizin dışı erişim tespitinde fırlatılır."""


# ──────────────────────────────────────────────────────────────────────────────
# Ana Pencere
# ──────────────────────────────────────────────────────────────────────────────
class VerificationWindow(ctk.CTkToplevel):
    """
    Arşivden seçilen bir çekilişi offline olarak doğrular.

    Doğrulama Algoritması (HTML aracıyla birebir aynı):
        pool = [tüm katılımcılar, orijinal girdi sırası]
        nonce = 1
        for i in range(num_winners):
            idx = HMAC-SHA512(server_seed, f"{client_seed}:{nonce}") % len(pool)
            winner = pool.pop(idx); nonce += 1
        for i in range(num_alternates):
            idx = HMAC-SHA512(server_seed, f"{client_seed}:{nonce}") % len(pool)
            alternate = pool.pop(idx); nonce += 1
    """

    def __init__(
        self,
        master,
        draw_id: str,
        server_seed: str,
        client_seed: str,
        num_winners: int,
        num_alternates: int,
        total_count: int,
        db_path: str = "",
    ) -> None:
        super().__init__(master)
        self.title("Çekiliş Doğrulama (Offline)")
        self.geometry("660x680")
        self.configure(fg_color=COLORS["bg_dark"])
        self.attributes("-topmost", True)
        self.resizable(False, False)

        # ── State ────────────────────────────────────────────────────────────
        self.draw_id: str = draw_id
        self.server_seed: str = server_seed
        self.client_seed: str = client_seed
        self.num_winners: int = num_winners
        self.num_alternates: int = num_alternates
        self.total_count: int = total_count
        self.db_path: str = db_path

        # Katılımcı havuzu — _load_data ile doldurulur
        self._pool: List[Participant] = []
        # DB'den gelen gerçek sonuçlar — _load_data ile doldurulur
        self._db_winners: List[Participant] = []
        self._db_alternates: List[Participant] = []

        self._build_ui()
        self._load_data()

    # ── UI İnşası ─────────────────────────────────────────────────────────────
    def _build_ui(self) -> None:
        main_frame = ctk.CTkFrame(
            self, fg_color=COLORS["bg_card"], corner_radius=CORNER_RADIUS
        )
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            main_frame,
            text="🛡️  Çekiliş Doğrula (Offline)",
            font=FONTS["heading"],
            text_color=COLORS["text_primary"],
        ).pack(pady=(14, 16))

        # ── Bilgi Alanları ────────────────────────────────────────────────────
        info_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        info_frame.pack(fill="x", padx=14, pady=4)

        self._add_readonly_field(info_frame, "Çekiliş ID", self.draw_id)
        self._add_readonly_field(info_frame, "Server Seed", self.server_seed)
        self._add_readonly_field(info_frame, "Client Seed", self.client_seed or "(kayıtsız)")
        self._add_readonly_field(info_frame, "Toplam Katılımcı", str(self.total_count))
        self._add_readonly_field(
            info_frame,
            "Asil / Yedek",
            f"{self.num_winners} asil  —  {self.num_alternates} yedek",
        )

        # ── Butonlar ──────────────────────────────────────────────────────────
        btn_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        btn_frame.pack(fill="x", padx=14, pady=16)

        ctk.CTkButton(
            btn_frame,
            text="🔍  Matematiksel Doğrula",
            font=FONTS["body"],
            height=42,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            command=self.on_verify,
        ).pack(side="left", expand=True, fill="x", padx=(0, 6))

        ctk.CTkButton(
            btn_frame,
            text="🌐  Bağımsız Araç ile Doğrula (HTML)",
            font=FONTS["body"],
            height=42,
            fg_color=COLORS["bg_input"],
            hover_color=COLORS["bg_card2"],
            text_color=COLORS["text_secondary"],
            command=self._open_html_tool,
        ).pack(side="left", expand=True, fill="x", padx=(6, 0))

        # ── Sonuç Alanı ───────────────────────────────────────────────────────
        self.result_frame = ctk.CTkFrame(
            main_frame, fg_color=COLORS["bg_input"], corner_radius=CORNER_RADIUS
        )
        self.result_frame.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        self.result_label = ctk.CTkLabel(
            self.result_frame,
            text="Doğrulama başlatılmadı.\n\n"
                 "\"Matematiksel Doğrula\" butonu ile Python tarafında tam\n"
                 "çekiliş simülasyonu çalıştırabilirsiniz.\n\n"
                 "\"Bağımsız Araç ile Doğrula (HTML)\" butonu ise tarayıcınızda\n"
                 "bağımsız doğrulama aracını açar.",
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
            justify="left",
            wraplength=560,
        )
        self.result_label.pack(expand=True, padx=20, pady=20)

    def _add_readonly_field(self, parent: ctk.CTkFrame, label: str, value: str) -> None:
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.pack(fill="x", pady=3)
        ctk.CTkLabel(
            f,
            text=label + ":",
            font=FONTS["body"],
            text_color=COLORS["text_secondary"],
            width=130,
            anchor="w",
        ).pack(side="left", padx=(0, 8))
        entry = ctk.CTkEntry(f, font=FONTS["body"], fg_color=COLORS["bg_input"])
        entry.pack(side="left", fill="x", expand=True)
        entry.insert(0, value)
        entry.configure(state="readonly")

    # ── Veri Yükleme ──────────────────────────────────────────────────────────
    def _load_data(self) -> None:
        """
        Arşivden katılımcı havuzunu ve DB sonuçlarını yükler.

        Saf havuz reconstruct kuralı:
          DB'ye kaydedilen __row_index__ değeri orijinal çekiliş havuzunun
          pozisyonunu gösterir. Bu değere göre sıralanan liste, çekiliş
          anındaki pool ile birebir aynı sırada başlar.
        """
        try:
            db = Archive(self.db_path)
            draw = db.get_draw(self.draw_id)
            if not draw:
                logger.warning("_load_data: draw_id=%r arşivde bulunamadı.", self.draw_id)
                return

            winners, alternates, non_winners = db.get_results(
                self.draw_id, include_non_winners=True
            )
            self._db_winners = winners
            self._db_alternates = alternates

            all_parts: List[Participant] = winners + alternates + non_winners

            # __row_index__ ile sıralama: save_draw'da gömülen orijinal sıra
            # değeri her katılımcıda benzersiz olmalıdır.
            row_indices = [p.row_index for p in all_parts]
            has_unique_indices = len(set(row_indices)) == len(all_parts)

            if has_unique_indices:
                # Yeni kayıtlar: __row_index__ gömülü — orijinal sırayı %100 restore et
                all_parts.sort(key=lambda p: p.row_index)
                logger.debug(
                    "_load_data: Havuz __row_index__ ile sıralandı. "
                    "draw_id=%r, havuz_boyutu=%d",
                    self.draw_id, len(all_parts),
                )
            else:
                # Eski kayıtlar (fallback): row_index çakışıyor.
                # En iyi tahmin: (row_index, id) ASC
                all_parts.sort(key=lambda p: (p.row_index, p.id))
                logger.warning(
                    "_load_data: __row_index__ çakışması tespit edildi — "
                    "eski arşiv kaydı, fallback sıralama kullanıldı. "
                    "draw_id=%r",
                    self.draw_id,
                )

            self._pool = all_parts

            # Defansif izleme: havuzun ilk 3 elemanını logla
            for i, p in enumerate(all_parts[:3]):
                logger.debug(
                    "_load_data pool[%d]: row_index=%r  id=%r  display=%r",
                    i, p.row_index, p.id, p.display_text[:40],
                )

        except Exception as exc:
            logger.error(
                "_load_data başarısız. draw_id=%r db_path=%r",
                self.draw_id,
                self.db_path,
                exc_info=exc,
            )
            messagebox.showerror(
                "Arşiv Hatası",
                "Çekiliş verisi yüklenirken bir hata oluştu.\n"
                "Lütfen arşiv dosyasının bütünlüğünü kontrol edin.",
            )

    # ── Matematiksel Doğrulama (Tam Akış) ────────────────────────────────────
    def on_verify(self) -> None:
        """
        HTML aracıyla birebir aynı algoritmayla tüm çekiliş akışını simüle eder
        ve hesaplanan sonuçları arşivdeki gerçek sonuçlarla karşılaştırır.

        Hata Politikası:
          - Kullanıcıya: kısa, teknik detay içermeyen mesaj
          - Dosyaya:     logger.error ile tam stack trace
        """
        try:
            self._run_full_verification()
        except Exception as exc:
            logger.error(
                "on_verify beklenmeyen hata. draw_id=%r",
                self.draw_id,
                exc_info=exc,
            )
            self.result_label.configure(
                text="⚠️  Doğrulama işlemi sırasında beklenmeyen bir hata oluştu.\n"
                     "Lütfen sistem yöneticinize başvurun.",
                text_color=COLORS["accent_danger"],
            )

    def _run_full_verification(self) -> None:
        """İç doğrulama mantığı — on_verify tarafından try-except içinde çağrılır."""
        # ── Ön Kontroller ─────────────────────────────────────────────────────
        if not self._pool:
            self.result_label.configure(
                text="⚠️  Katılımcı havuzu yüklenemedi.\n"
                     "Arşiv verisi eksik veya bozuk olabilir.",
                text_color=COLORS["accent_danger"],
            )
            return

        if not self.server_seed:
            self.result_label.configure(
                text="⚠️  Bu çekiliş için Server Seed kaydı bulunamadı.\n"
                     "Provably Fair doğrulaması yapılamıyor.",
                text_color=COLORS["accent_danger"],
            )
            return

        if not self.client_seed:
            self.result_label.configure(
                text="⚠️  Bu çekiliş için Client Seed (Güvenlik Kodu) kaydı bulunamadı.\n"
                     "Provably Fair doğrulaması yapılamıyor.",
                text_color=COLORS["accent_danger"],
            )
            return

        total_needed = self.num_winners + self.num_alternates
        if total_needed > len(self._pool):
            self.result_label.configure(
                text=f"⚠️  Havuzdaki katılımcı sayısı ({len(self._pool)}) "
                     f"seçilecek toplam kişi sayısından ({total_needed}) az.\n"
                     "Arşiv verisi tutarsız olabilir.",
                text_color=COLORS["accent_danger"],
            )
            return

        # Defansif izleme: havuzdaki ilk 3 elemana debug log
        # (Çekiliş ve doğrulama havuzlarının aynı sırayla başladığını doğrular)
        for i, p in enumerate(self._pool[:3]):
            logger.debug(
                "_run_full_verification pool[%d]: row_index=%r  id=%r  display=%r",
                i, p.row_index, p.id, p.display_text[:40],
            )
        logger.debug(
            "_run_full_verification: pool_size=%d  num_winners=%d  num_alternates=%d",
            len(self._pool), self.num_winners, self.num_alternates,
        )

        # ── Provably Fair Tam Akış Simülasyonu ───────────────────────────────
        # draw_provably_fair() HTML'deki algoritmayla birebir aynı:
        #   pool üzerinde sırayla HMAC-SHA512 mod işlemi + pop, nonce 1'den artar.
        # copy.deepcopy: pool'u mutasyon'dan korur — saf fonksiyon garantisi.
        safe_pool = copy.deepcopy(self._pool)
        calc_winners, calc_alternates = draw_provably_fair(
            server_seed=self.server_seed,
            client_seed=self.client_seed,
            participants=safe_pool,
            num_winners=self.num_winners,
            num_alternates=self.num_alternates,
        )

        # ── DB Karşılaştırması ────────────────────────────────────────────────
        lines: List[str] = []
        all_match = True

        # Asil kazananlar
        lines.append("━━  ASİL KAZANANLAR  ━━")
        for i, (calc, real) in enumerate(
            zip(calc_winners, self._db_winners), start=1
        ):
            match = calc.id == real.id
            if not match:
                all_match = False
            icon = "✅" if match else "❌"
            lines.append(f"  {icon}  #{i}  {calc.display_text}")
            if not match:
                lines.append(
                    f"      ⚠ Hesaplanan ID: {calc.id!r}  |  DB'deki ID: {real.id!r}"
                )

        # Yedek kazananlar
        if self.num_alternates > 0:
            lines.append("")
            lines.append("━━  YEDEK KAZANANLAR  ━━")
            for i, (calc, real) in enumerate(
                zip(calc_alternates, self._db_alternates), start=1
            ):
                match = calc.id == real.id
                if not match:
                    all_match = False
                icon = "✅" if match else "❌"
                lines.append(f"  {icon}  #{i}  {calc.display_text}")
                if not match:
                    lines.append(
                        f"      ⚠ Hesaplanan ID: {calc.id!r}  |  DB'deki ID: {real.id!r}"
                    )

        # Özet başlık
        if all_match:
            header = (
                "✅  DOĞRULAMA BAŞARILI\n"
                "Tüm sonuçlar arşiv kayıtlarıyla matematiksel olarak uyuşuyor.\n"
            )
            result_color = "#4BB543"
        else:
            header = (
                "❌  DOĞRULAMA BAŞARISIZ\n"
                "Hesaplanan sonuçlar arşiv kayıtlarıyla uyuşmuyor!\n"
                "(Ayrıntılar aşağıda görünüyor)\n"
            )
            result_color = COLORS["accent_danger"]

        full_text = header + "\n" + "\n".join(lines)
        self.result_label.configure(text=full_text, text_color=result_color)

    # ── Güvenli HTML Araç Başlatıcı ───────────────────────────────────────────
    def _open_html_tool(self) -> None:
        """
        dogrulama_araci.html dosyasını kullanıcının varsayılan, izole işletim
        sistemi tarayıcısında açar. Ağır web motoru gömülmez.

        Güvenlik:
          - pathlib ile mutlak yol çözümlemesi
          - PyInstaller (sys.frozen) desteği
          - Path traversal kontrolü
          - Tüm hatalar logger'a yazılır, UI'a sadece özet mesaj gösterilir
        """
        try:
            html_path = _resolve_html_tool_path()

            if not html_path.exists():
                raise FileNotFoundError(
                    f"HTML doğrulama aracı beklenen konumda bulunamadı: {html_path}"
                )

            # file:// URI ile yerel dosyayı güvenli aç
            webbrowser.open(html_path.as_uri())

        except FileNotFoundError as exc:
            logger.error(
                "_open_html_tool: Dosya bulunamadı. %s",
                exc,
                exc_info=True,
            )
            messagebox.showerror(
                "HTML Aracı Bulunamadı",
                "Bağımsız doğrulama aracı (dogrulama_araci.html) bulunamadı.\n"
                "Dosyanın uygulama klasöründe mevcut olduğundan emin olun.",
            )
        except SecurityError as exc:
            logger.error(
                "_open_html_tool: Güvenlik ihlali tespit edildi. %s",
                exc,
                exc_info=True,
            )
            messagebox.showerror(
                "Güvenlik Hatası",
                "HTML aracı açılırken güvenlik ihlali tespit edildi.\n"
                "İşlem iptal edildi.",
            )
        except Exception as exc:
            logger.error(
                "_open_html_tool: Beklenmeyen hata.",
                exc_info=exc,
            )
            messagebox.showerror(
                "Hata",
                "HTML doğrulama aracı açılırken bir hata oluştu.\n"
                "Lütfen sistem yöneticinize başvurun.",
            )
