"""
ReportLab tabanlı resmi PDF raporu.
A4 sayfa, Türkçe, kapak + tablolar + imza/kaşe alanı.
"""
import logging
import os
from pathlib import Path
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, Image, KeepTogether, Preformatted
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from app.models.participant import Participant

_logger = logging.getLogger(__name__)

# ── Türkçe font: Windows sistemde Calibri veya Arial kullan ─────────────────
def _register_fonts():
    font_dirs = [
        r"C:\Windows\Fonts",
        os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts"),
    ]
    candidates = [
        ("Calibri",     "calibri.ttf",   "calibrib.ttf"),
        ("Arial",       "arial.ttf",     "arialbd.ttf"),
        ("Segoe UI",    "segoeui.ttf",   "segoeuib.ttf"),
    ]
    for name, reg_file, bold_file in candidates:
        for font_dir in font_dirs:
            reg_path  = Path(font_dir) / reg_file
            bold_path = Path(font_dir) / bold_file
            if reg_path.exists() and bold_path.exists():
                try:
                    pdfmetrics.registerFont(TTFont(name, str(reg_path)))
                    pdfmetrics.registerFont(TTFont(f"{name}-Bold", str(bold_path)))
                    return name
                except Exception:
                    continue
    return "Helvetica"   # fallback

BASE_FONT = _register_fonts()
BOLD_FONT = f"{BASE_FONT}-Bold" if BASE_FONT != "Helvetica" else "Helvetica-Bold"

# ── Geliştirici ve sürüm bilgileri ───────────────────────────────────────────
APP_NAME_VERSION = "NoterKura — v2.0.0"

# ── Renk paleti ──────────────────────────────────────────────────────────────
DARK_BLUE  = colors.HexColor("#0D2B55")
MID_BLUE   = colors.HexColor("#1A4B8C")
LIGHT_BLUE = colors.HexColor("#E8F0FE")
GOLD       = colors.HexColor("#C9A000")
LIGHT_GRAY = colors.HexColor("#F5F5F5")
MID_GRAY   = colors.HexColor("#CCCCCC")
DARK_GRAY  = colors.HexColor("#333333")
GREEN      = colors.HexColor("#1A6B1A")
ORANGE     = colors.HexColor("#C05000")
# Geliştirici bilgisi için çok açık gri renk
DEV_GRAY   = colors.HexColor("#BBBBBB")


def _style(name="Normal", **kwargs) -> ParagraphStyle:
    base = getSampleStyleSheet()[name]
    kwargs.setdefault("fontName", BASE_FONT)
    return ParagraphStyle(name + "_custom", parent=base, **kwargs)


def generate_pdf(
    save_path:    str,
    draw_info:    dict,
    winners:      list[Participant],
    alternates:   list[Participant],
    column_names: list[str],
    logo_path:    str | None = None,
    institution:  str = "",
    notes:        str = "",
    non_winners:  list[Participant] = None,
    award_category: str = "",
) -> str:
    """
    PDF raporu oluşturur.
    Returns: oluşturulan dosyanın yolu
    """
    try:
        doc = SimpleDocTemplate(
            save_path,
            pagesize=A4,
            rightMargin=2*cm, leftMargin=2*cm,
            topMargin=2*cm,   bottomMargin=2*cm,
            title="Kura Çekiliş Tutanağı",
            author=institution or "Noter Kura Sistemi",
        )

        story = []

        # ═══════════════════════════════════════════════════════
        # SAYFA 1 — KAPAK
        # ═══════════════════════════════════════════════════════
        story += _build_cover(draw_info, institution, logo_path, award_category=award_category)

        # ═══════════════════════════════════════════════════════
        # SAYFA 2 — KURA SONUÇLARI (TÜMÜ)
        # ═══════════════════════════════════════════════════════
        story.append(PageBreak())
        
        all_participants_data = []
        for w in winners:
            all_participants_data.append((w, "Asil Kazanan", GREEN))
        for a in alternates:
            all_participants_data.append((a, "Yedek Kazanan", ORANGE))
        if non_winners:
            for n in non_winners:
                all_participants_data.append((n, "Kazanamayan", DARK_GRAY))

        # Ödül kategorisi varsa başlığa ekle
        result_title = "KURA SONUÇLARI"
        if award_category:
            result_title = f"KURA SONUÇLARI — {award_category}"

        story += _build_combined_result_table(
            title=result_title,
            participants_data=all_participants_data,
            column_names=column_names,
            header_color=DARK_BLUE,
            award_category=award_category,
        )

        # ═══════════════════════════════════════════════════════
        # SAYFA 5 — TEKNİK BİLGİLER + İMZA ALANI
        # ═══════════════════════════════════════════════════════
        story.append(PageBreak())
        story += _build_technical_page(draw_info, notes)
        story += _build_provably_fair_snippet(draw_info)
        story += _build_signature_area(institution)

        doc.build(story, onFirstPage=_page_header_footer, onLaterPages=_page_header_footer)
        return save_path

    except PermissionError as exc:
        _logger.error("PDF oluşturma hatası (PermissionError): %s", save_path, exc_info=True)
        try:
            from tkinter import messagebox
            messagebox.showerror(
                "PDF Oluşturulamadı",
                "PDF dosyasına yazılamadı.\n"
                "Dosya başka bir program tarafından açık olabilir. "
                "Lütfen kapatıp tekrar deneyin."
            )
        except Exception:
            pass
        return ""
    except Exception as exc:
        _logger.error("PDF oluşturma hatası: %s", save_path, exc_info=True)
        try:
            from tkinter import messagebox
            messagebox.showerror("PDF Oluşturulamadı", "PDF raporu oluşturulamadı.\nAyrıntılar için uygulama loglarını inceleyin.")
        except Exception:
            pass
        return ""


def generate_separate_pdfs(
    save_dir: str,
    draw_info: dict,
    winners: list,
    alternates: list,
    column_names: list,
    logo_path: str | None = None,
    institution: str = "",
    notes: str = "",
    non_winners: list = None,
    award_category: str = "",
    include_winners: bool = True,
    include_alternates: bool = True,
    include_non_winners: bool = True,
) -> list[str]:
    """
    Asil kazananlar, yedek kazananlar ve kazanamayanlar için ayrı ayrı
    PDF dosyaları oluşturur.

    Args:
        save_dir: Dosyaların kaydedileceği klasör yolu
        draw_info: Çekiliş bilgileri sözlüğü
        winners: Asil kazanan katılımcılar
        alternates: Yedek kazanan katılımcılar
        column_names: Sütun adları
        logo_path: Logo dosya yolu
        institution: Kurum adı
        notes: Notlar
        non_winners: Kazanamayan katılımcılar
        award_category: Ödül kategorisi

    Returns:
        Oluşturulan dosya yollarının listesi
    """
    created_files = []

    # Tarih ve saat bilgilerinden dosya adı ön eki oluştur
    date_val = draw_info.get("tarih", datetime.now().strftime("%Y-%m-%d"))
    time_val = draw_info.get("saat", datetime.now().strftime("%H.%M")).replace(":", ".")
    prefix = f"{date_val}_{time_val}"

    # Ödül kategorisi başlık eki
    category_suffix = f" — {award_category}" if award_category else ""

    # Her grup için: (dosya_adı, başlık, katılımcılar, durum_metni, renk)
    groups = []
    if include_winners:
        groups.append((
            f"{prefix}_asil_kazananlar.pdf",
            f"ASİL KAZANANLAR{category_suffix}",
            winners,
            "Asil Kazanan",
            GREEN,
        ))
    if include_alternates:
        groups.append((
            f"{prefix}_yedek_kazananlar.pdf",
            f"YEDEK KAZANANLAR{category_suffix}",
            alternates,
            "Yedek Kazanan",
            ORANGE,
        ))
    if include_non_winners:
        groups.append((
            f"{prefix}_kazanamayanlar.pdf",
            f"KAZANAMAYANLAR{category_suffix}",
            non_winners or [],
            "Kazanamayan",
            DARK_GRAY,
        ))

    for filename, title, participants, status_text, color in groups:
        try:
            file_path = str(Path(save_dir) / filename)

            doc = SimpleDocTemplate(
                file_path,
                pagesize=A4,
                rightMargin=2*cm, leftMargin=2*cm,
                topMargin=2*cm,   bottomMargin=2*cm,
                title=f"Kura Çekiliş Tutanağı — {title}",
                author=institution or "Noter Kura Sistemi",
            )

            story = []

            # Kapak sayfası
            story += _build_cover(draw_info, institution, logo_path, award_category=award_category)

            # Sonuç tablosu
            story.append(PageBreak())
            participants_data = [(p, status_text, color) for p in participants]
            story += _build_combined_result_table(
                title=title,
                participants_data=participants_data,
                column_names=column_names,
                header_color=DARK_BLUE,
                award_category=award_category,
            )

            # Teknik bilgiler ve imza alanı
            story.append(PageBreak())
            story += _build_technical_page(draw_info, notes)
            story += _build_provably_fair_snippet(draw_info)
            story += _build_signature_area(institution)

            doc.build(story, onFirstPage=_page_header_footer, onLaterPages=_page_header_footer)
            created_files.append(file_path)

        except PermissionError:
            _logger.error(
                "PDF oluşturma hatası (PermissionError): '%s'", filename, exc_info=True
            )
            try:
                from tkinter import messagebox
                messagebox.showerror(
                    "PDF Oluşturulamadı",
                    f"'{filename}' dosyasına yazılamadı.\n"
                    "Dosya başka bir program tarafından açık olabilir."
                )
            except Exception:
                pass
        except Exception:
            _logger.error(
                "PDF oluşturma hatası: '%s'", filename, exc_info=True
            )
            try:
                from tkinter import messagebox
                messagebox.showerror(
                    "PDF Oluşturulamadı",
                    f"'{filename}' oluşturulurken bir hata oluştu.\n"
                    "Ayrıntılar için uygulama loglarını inceleyin."
                )
            except Exception:
                pass

    return created_files


# ── Kapak ────────────────────────────────────────────────────────────────────
def _build_cover(draw_info: dict, institution: str, logo_path: str | None,
                 award_category: str = "") -> list:
    elems = []

    # Logo
    if logo_path and Path(logo_path).exists():
        try:
            img = Image(logo_path, width=5*cm, height=3*cm)
            img.hAlign = "CENTER"
            elems.append(img)
            elems.append(Spacer(1, 0.5*cm))
        except Exception:
            pass

    # Kurum adı
    if institution:
        elems.append(Paragraph(institution.upper(),
                                _style(fontSize=16, fontName=BOLD_FONT,
                                       alignment=TA_CENTER, textColor=DARK_BLUE,
                                       spaceAfter=6)))

    elems.append(Spacer(1, 1*cm))

    # Ana başlık bandı
    title_data = [["KURA ÇEKİLİŞ TUTANAĞI"]]
    title_tbl = Table(title_data, colWidths=[17*cm])
    title_tbl.setStyle(TableStyle([
        ("BACKGROUND",  (0, 0), (-1, -1), DARK_BLUE),
        ("TEXTCOLOR",   (0, 0), (-1, -1), colors.white),
        ("FONTNAME",    (0, 0), (-1, -1), BOLD_FONT),
        ("FONTSIZE",    (0, 0), (-1, -1), 20),
        ("ALIGN",       (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING",  (0, 0), (-1, -1), 18),
        ("BOTTOMPADDING",(0,0), (-1, -1), 18),
        ("ROWBACKGROUNDS",(0,0),(-1,-1),[DARK_BLUE]),
    ]))
    elems.append(title_tbl)
    elems.append(Spacer(1, 0.8*cm))

    # Çekiliş başlığı
    baslik = draw_info.get("baslik", "")
    if baslik:
        elems.append(Paragraph(baslik,
                                _style(fontSize=14, fontName=BOLD_FONT,
                                       alignment=TA_CENTER, textColor=MID_BLUE,
                                       spaceAfter=12)))

    # Bilgi kutusu
    info_rows = [
        ["Çekiliş Tarihi",  draw_info.get("tarih_gosterim", draw_info.get("tarih", ""))],
        ["Çekiliş Saati",   draw_info.get("saat_gosterim",  draw_info.get("saat",  ""))],
        ["Toplam Katılımcı",str(draw_info.get("toplam_katilimci", ""))],
        ["Asil Kazanan",    str(draw_info.get("asil_sayisi", ""))],
        ["Yedek Kazanan",   str(draw_info.get("yedek_sayisi", ""))],
    ]
    # Ödül kategorisi varsa bilgi kutusuna ekle
    if award_category:
        info_rows.append(["Ödül Kategorisi", award_category])
    info_rows += [
        ["Kaynak Dosya",    draw_info.get("kaynak_dosya", "")],
        ["Çekiliş ID",      draw_info.get("cekilis_id", "")],
    ]

    info_tbl = Table(
        [[Paragraph(k, _style(fontSize=10, fontName=BOLD_FONT, textColor=DARK_GRAY)),
          Paragraph(v, _style(fontSize=10, textColor=DARK_GRAY))]
         for k, v in info_rows],
        colWidths=[5*cm, 12*cm],
    )
    info_tbl.setStyle(TableStyle([
        ("ROWBACKGROUNDS",  (0, 0), (-1, -1), [LIGHT_BLUE, colors.white]),
        ("GRID",            (0, 0), (-1, -1), 0.5, MID_GRAY),
        ("TOPPADDING",      (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING",   (0, 0), (-1, -1), 7),
        ("LEFTPADDING",     (0, 0), (-1, -1), 10),
    ]))
    elems.append(info_tbl)
    elems.append(Spacer(1, 1*cm))

    # Hash değerleri (tam)
    elems.append(Paragraph(
        "Bütünlük Doğrulaması (SHA-256)",
        _style(fontSize=9, fontName=BOLD_FONT, textColor=MID_BLUE, spaceBefore=8, spaceAfter=4)
    ))
    ph = draw_info.get("pre_hash", "")
    rh = draw_info.get("result_hash", "")
    elems.append(Paragraph(
        f"<font name='{BOLD_FONT}'>Çekiliş Öncesi:</font>  <font size='6.5'>{ph}</font>",
        _style(fontSize=8, textColor=DARK_GRAY, spaceAfter=2)
    ))
    elems.append(Paragraph(
        f"<font name='{BOLD_FONT}'>Çekiliş Sonrası:</font>  <font size='6.5'>{rh}</font>",
        _style(fontSize=8, textColor=DARK_GRAY)
    ))

    return elems


def _get_raw_tc(p: Participant) -> str:
    """PDF raporu için maskelenmemiş ham (raw) TC kimlik numarasını döndürür."""
    for k, v in p.fields.items():
        if any(x in k.lower() for x in ["tc", "t.c", "kimlik", "pasaport", "passport", "vatandas"]):
            if str(v).strip():
                return str(v).strip()
    return ""

# ── Sonuç tablosu ─────────────────────────────────────────────────────────────
def _build_combined_result_table(
    title: str,
    participants_data: list[tuple],
    column_names: list[str],
    header_color=None,
    award_category: str = "",
) -> list:
    if header_color is None:
        header_color = DARK_BLUE
    elems = []

    # Başlık bandı
    hdr_data = [[title]]
    hdr_tbl  = Table(hdr_data, colWidths=[17*cm])
    hdr_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), header_color),
        ("TEXTCOLOR",  (0, 0), (-1, -1), colors.white),
        ("FONTNAME",   (0, 0), (-1, -1), BOLD_FONT),
        ("FONTSIZE",   (0, 0), (-1, -1), 14),
        ("ALIGN",      (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING",(0,0),(-1, -1), 12),
    ]))
    elems.append(hdr_tbl)
    elems.append(Spacer(1, 0.4*cm))

    if not participants_data:
        elems.append(Paragraph("Bu listede kayıt bulunmamaktadır.",
                                _style(fontSize=10, textColor=MID_GRAY, alignment=TA_CENTER)))
        return elems

    # İstenen sütun sırası ve isimleri: ID, İsim, Soyisim, TC, Ödül
    ordered_cols = []
    
    # Sütun başlıkları ve genişlikleri (ALIGNS: CENTER)
    col_headers = ["ID", "İsim", "Soyisim", "TC", "Ödül", "Durum"]
    col_widths = [30, 60, 95, 95, 80, 60, 60] # Toplam: 480 (Sayfa genişliğiyle uyumlu)

    # Tablo başlık satırı
    header_row = [Paragraph("#", _style(fontSize=9, fontName=BOLD_FONT, alignment=TA_CENTER, textColor=colors.white))]
    for h_name in col_headers:
        header_row.append(Paragraph(h_name, _style(fontSize=9, fontName=BOLD_FONT, alignment=TA_CENTER, textColor=colors.white)))
    
    table_data = [header_row]
    for i, (p, status_text, color) in enumerate(participants_data):
        
        # --- VERİ EŞLEME / MANTIKSAL DAĞILIM ---
        global_prize = award_category.strip() if award_category else ""
        if global_prize:
            if status_text in ["Asil Kazanan", "Yedek Kazanan"]:
                prize_text = global_prize
            else:
                prize_text = "-"
        else:
            prize_text = p.odul if p.odul else "-"
            
        row = [
            Paragraph(str(i + 1), _style(fontSize=9, alignment=TA_CENTER, textColor=color, fontName=BOLD_FONT)),
            Paragraph(p.id, _style(fontSize=9, alignment=TA_CENTER)),
            Paragraph(p.isim, _style(fontSize=9, alignment=TA_CENTER)),
            Paragraph(p.soyisim, _style(fontSize=9, alignment=TA_CENTER)),
            Paragraph(_get_raw_tc(p), _style(fontSize=9, alignment=TA_CENTER)),
            Paragraph(prize_text, _style(fontSize=9, alignment=TA_CENTER)),
            Paragraph(status_text, _style(fontSize=8, alignment=TA_CENTER, textColor=color, fontName=BOLD_FONT))
        ]
        table_data.append(row)

    tbl = Table(table_data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1,  0), header_color),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [colors.white, LIGHT_GRAY]),
        ("GRID",          (0, 0), (-1, -1), 0.5, MID_GRAY),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 6),
        ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elems.append(tbl)
    elems.append(Paragraph(
        f"Toplam {len(participants_data)} kişi",
        _style(fontSize=8, textColor=MID_GRAY, alignment=TA_RIGHT, spaceBefore=4)
    ))
    return elems


# ── Teknik bilgiler sayfası ───────────────────────────────────────────────────
def _build_technical_page(draw_info: dict, notes: str) -> list:
    elems = []

    elems.append(Paragraph("TEKNİK BİLGİLER VE DOĞRULAMA",
                            _style(fontSize=13, fontName=BOLD_FONT,
                                   textColor=DARK_BLUE, spaceAfter=10)))

    tech_rows = [
        ["Yazılım",            APP_NAME_VERSION],
        ["Algoritma",          draw_info.get("algoritma", "HMAC-SHA512 (Provably Fair)")],
        ["Server Seed (Taahhüt)", draw_info.get("server_seed_commitment", "LEGACY")],
        ["Server Seed (Tohum)", draw_info.get("server_seed", "LEGACY")],
        ["Çekiliş Güvenlik Kodu", draw_info.get("client_seed", "LEGACY")],
        ["Öncesi Zaman Damgası",draw_info.get("pre_timestamp", "")],
        ["Hash Algoritması",   "SHA-256 (hashlib)"],
        ["Öncesi Hash (tam)",  draw_info.get("pre_hash", "")],
        ["Sonrası Hash (tam)", draw_info.get("result_hash", "")],
        ["Çekiliş ID",         draw_info.get("cekilis_id", "")],
        ["Oluşturulma",        draw_info.get("tarih_saat", "")],
    ]
    tbl = Table(
        [[Paragraph(k, _style(fontSize=9, fontName=BOLD_FONT, textColor=DARK_GRAY)),
          Paragraph(v, _style(fontSize=8, textColor=DARK_GRAY))]
         for k, v in tech_rows],
        colWidths=[5*cm, 12*cm],
    )
    tbl.setStyle(TableStyle([
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [LIGHT_GRAY, colors.white]),
        ("GRID",           (0, 0), (-1, -1), 0.5, MID_GRAY),
        ("TOPPADDING",     (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING",  (0, 0), (-1, -1), 6),
        ("LEFTPADDING",    (0, 0), (-1, -1), 8),
    ]))
    elems.append(tbl)

    if notes:
        elems.append(Spacer(1, 0.5*cm))
        elems.append(Paragraph("Notlar:", _style(fontSize=10, fontName=BOLD_FONT,
                                                  textColor=DARK_BLUE, spaceAfter=4)))
        elems.append(Paragraph(notes, _style(fontSize=9, textColor=DARK_GRAY)))

    return elems


def _build_provably_fair_snippet(draw_info: dict) -> list:
    """
    Doğrulama bölümü: kriptografik veriler + Provably Fair yönlendirme metni.

    Tasarım kararı: Boş placeholder kutusu kaldırıldı; yerine hiçbir görsel
    eklenmez. Yalnızca profesyonel, metin tabanlı bir açıklama sunulur.
    Kriptografik değerler (ID, Server Seed, Client Seed) doğrudan draw_info
    sözlüğünden okunur — mock/sabit değer kullanılmaz.
    """
    elems: list = [Spacer(1, 0.5 * cm)]

    # ── Bölüm başlığı ─────────────────────────────────────────────────────────
    elems.append(Paragraph(
        "Doğrulama (Provably Fair Verification)",
        _style(fontSize=11, fontName=BOLD_FONT, textColor=DARK_BLUE,
               spaceAfter=6, spaceBefore=4)
    ))

    # ── Kriptografik değerler tablosu (Single Source of Truth: draw_info) ─────
    c_id   = draw_info.get("cekilis_id",  "—")
    s_seed = draw_info.get("server_seed", "—")
    cl_seed = draw_info.get("client_seed", "—")

    verify_rows = [
        ["Çekiliş ID",                   c_id],
        ["Server Seed (Tohum)",           s_seed],
        ["Güvenlik Kodu (Client Seed)",   cl_seed],
    ]

    verify_tbl = Table(
        [
            [
                Paragraph(k, _style(fontSize=9, fontName=BOLD_FONT, textColor=DARK_GRAY)),
                Paragraph(v, _style(fontSize=8, textColor=DARK_GRAY)),
            ]
            for k, v in verify_rows
        ],
        colWidths=[5 * cm, 12 * cm],
    )
    verify_tbl.setStyle(TableStyle([
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [LIGHT_GRAY, colors.white]),
        ("GRID",          (0, 0), (-1, -1), 0.5, MID_GRAY),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
    ]))
    elems.append(verify_tbl)
    elems.append(Spacer(1, 0.4 * cm))

    # ── Provably Fair yönlendirme metni (görsel yok, sadece metin) ────────────
    elems.append(Paragraph(
        "Kanıtlanabilir Adalet (Provably Fair) algoritmasıyla şifrelenmiş bu çekilişin "
        "matematiksel bütünlüğünü teyit etmek için; uygulamanın arşiv bölümündeki "
        "<b>'Çekiliş Doğrula'</b> sekmesini veya bağımsız "
        "<b>'dogrulama_araci.html'</b> dosyasını kullanabilirsiniz.",
        _style(fontSize=9, textColor=DARK_GRAY, leading=14, spaceAfter=4)
    ))

    return elems


# ── İmza / Kaşe alanı ────────────────────────────────────────────────────────
def _build_signature_area(institution: str) -> list:
    elems = [Spacer(1, 1.5*cm)]
    elems.append(HRFlowable(width="100%", thickness=1, color=MID_GRAY))
    elems.append(Spacer(1, 0.5*cm))

    sig_data = [
        [
            Paragraph("ONAYLAYAN NOTER<br/><br/><br/><br/><br/>____________________<br/>İmza / Kaşe",
                       _style(fontSize=8, alignment=TA_CENTER, textColor=DARK_GRAY)),
            Paragraph("KOMİSYON ÜYESİ<br/><br/><br/><br/><br/>____________________<br/>Ad Soyad / İmza",
                       _style(fontSize=8, alignment=TA_CENTER, textColor=DARK_GRAY)),
            Paragraph("KOMİSYON ÜYESİ<br/><br/><br/><br/><br/>____________________<br/>Ad Soyad / İmza",
                       _style(fontSize=8, alignment=TA_CENTER, textColor=DARK_GRAY)),
            Paragraph("KOMİSYON ÜYESİ<br/><br/><br/><br/><br/>____________________<br/>Ad Soyad / İmza",
                       _style(fontSize=8, alignment=TA_CENTER, textColor=DARK_GRAY)),
        ]
    ]
    sig_tbl = Table(sig_data, colWidths=[4.25*cm, 4.25*cm, 4.25*cm, 4.25*cm])
    sig_tbl.setStyle(TableStyle([
        ("GRID",          (0, 0), (-1, -1), 0.5, MID_GRAY),
        ("TOPPADDING",    (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 40),
        ("BACKGROUND",    (0, 0), (-1, -1), LIGHT_GRAY),
        ("ALIGN",         (0, 0), (-1, -1), "CENTER"),
    ]))
    elems.append(sig_tbl)
    elems.append(Spacer(1, 0.3*cm))
    elems.append(Paragraph(
        "Bu tutanak, noter kura sistemi tarafından otomatik olarak oluşturulmuştur. "
        "SHA-256 hash değerleri ile bütünlüğü doğrulanabilir.",
        _style(fontSize=7, textColor=MID_GRAY, alignment=TA_CENTER, spaceAfter=4),
    ))
    elems.append(Paragraph(
        "Yasal Uyarı: NoterKura, süreçleri kolaylaştırmak amacıyla geliştirilmiş bağımsız bir araçtır ve 'olduğu gibi' sunulmaktadır. "
        "Çıktıların resmi/hukuki bağlayıcılığı yoktur. Kullanımdan, sonuçlardan veya teknik aksaklıklardan doğabilecek zararlardan geliştirici sorumlu tutulamaz.",
        _style(fontSize=7, textColor=MID_GRAY, alignment=TA_CENTER, leading=9),
    ))
    return elems


# ── Sayfa üstbilgisi/altbilgisi (her sayfa) ──────────────────────────────────
def _page_header_footer(canvas, doc):
    canvas.saveState()
    w, h = A4

    # Üst çizgi
    canvas.setStrokeColor(DARK_BLUE)
    canvas.setLineWidth(2)
    canvas.line(2*cm, h - 1.4*cm, w - 2*cm, h - 1.4*cm)

    # Sayfa numarası
    canvas.setFont(BASE_FONT, 8)
    canvas.setFillColor(MID_GRAY)
    canvas.drawRightString(w - 2*cm, 1.2*cm, f"Sayfa {doc.page}")

    # Alt çizgi
    canvas.setStrokeColor(MID_GRAY)
    canvas.setLineWidth(0.5)
    canvas.line(2*cm, 1.5*cm, w - 2*cm, 1.5*cm)

    # Geliştirici bilgisi — her sayfanın sol alt köşesinde küçük yazı
    canvas.setFont(BASE_FONT, 6)
    canvas.setFillColor(DEV_GRAY)
    canvas.drawString(2*cm, 0.7*cm, APP_NAME_VERSION)

    canvas.restoreState()
