"""
Uygulama genelinde kullanılan renk paleti, sabitler ve yardımcı fonksiyonlar.
"""

# ── Renk Paleti ──────────────────────────────────────────────────────────────
COLORS = {
    # Arka planlar
    "bg_dark":       ("#F6F8FA", "#0D1117"),
    "bg_card":       ("#FFFFFF", "#161B22"),
    "bg_card2":      ("#F0F2F5", "#1C2333"),
    "bg_input":      ("#EBEFF9", "#21262D"),

    # Vurgu renkleri
    "accent":        ("#2DA44E", "#2EA043"),   # yeşil — başarı
    "accent_hover":  ("#2C974B", "#3FB950"),
    "accent_alt":    ("#0969DA", "#388BFD"),   # mavi — bilgi
    "accent_warn":   ("#9A6700", "#D29922"),   # sarı — yedek
    "accent_danger": ("#CF222E", "#DA3633"),   # kırmızı

    # Metin
    "text_primary":  ("#24292F", "#E6EDF3"),
    "text_secondary":("#57606A", "#8B949E"),
    "text_muted":    ("#8C95A0", "#484F58"),

    # Kenarlık
    "border":        ("#D0D7DE", "#30363D"),
    "border_focus":  ("#0969DA", "#388BFD"),

    # Animasyon
    "anim_active":   ("#24292F", "#F0F6FC"),
    "anim_glow":     ("#2DA44E", "#2EA043"),
    "winner_gold":   ("#D4AF37", "#FFD700"),
    "winner_bg":     ("#E6F4EA", "#1A2E1A"),
}


def get_color(color_name: str) -> str:
    """
    Standard Tkinter bileşenleri (Canvas, Frame vb.) renk demetlerini doğrudan
    desteklemediğinden, aktif görünüm moduna göre tekil renk dizesi döner.
    """
    import customtkinter as ctk
    val = COLORS.get(color_name)
    if isinstance(val, tuple):
        mode = ctk.get_appearance_mode().lower()
        return val[0] if mode == "light" else val[1]
    return val

# ── Font Boyutları ────────────────────────────────────────────────────────────
FONTS = {
    "title":    ("Segoe UI", 28, "bold"),
    "subtitle": ("Segoe UI", 14),
    "heading":  ("Segoe UI", 16, "bold"),
    "body":     ("Segoe UI", 12),
    "small":    ("Segoe UI", 10),
    "mono":     ("Consolas", 11),
    "slot":     ("Segoe UI", 22, "bold"),   # Slot animasyonu
    "winner":   ("Segoe UI", 32, "bold"),   # Kazanan ismi
    "counter":  ("Segoe UI", 48, "bold"),   # Büyük sayaç
}

# ── Boyutlar ─────────────────────────────────────────────────────────────────
WINDOW_WIDTH  = 1100
WINDOW_HEIGHT = 720
CORNER_RADIUS = 10
PAD           = 16
