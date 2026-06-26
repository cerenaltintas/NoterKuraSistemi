from pathlib import Path
from tkinter import filedialog, messagebox
from app.models.participant import Participant
import threading


class ExcelHandler:
    """Excel dosyası içe/dışa aktarma işlemleri."""

    @staticmethod
    def _sanitize_field(val: str) -> str:
        """CSV Enjeksiyonuna karşı koruma sağlar."""
        val = str(val).strip()
        if val.startswith(('=', '+', '-', '@')):
            val = "'" + val
        return val

    @staticmethod
    def import_participants(filepath: str | None = None) -> tuple[list[Participant], list[str], str]:
        """
        Excel dosyasından katılımcı listesi yükler.

        Args:
            filepath: Dosya yolu (None ise dosya seçim diyalogu açılır)

        Returns:
            (participants, column_names, filepath)
        """
        if filepath is None:
            filepath = filedialog.askopenfilename(
                title="Katılımcı Dosyasını Seçin",
                filetypes=[
                    ("Excel Dosyaları", "*.xlsx;*.xls"),
                ]
            )
        if not filepath:
            return [], [], ""

        try:
            import os
            import pandas as pd
            
            # 1. Dosya boyutu kontrolü (Maksimum 10 MB)
            MAX_FILE_SIZE = 10 * 1024 * 1024
            if os.path.getsize(filepath) > MAX_FILE_SIZE:
                raise ValueError("Excel dosya boyutu 10MB'tan büyük olamaz.")

            # Dosya uzantısına göre uygun motor (engine) seçimi
            ext = Path(filepath).suffix.lower()
            if ext == ".xls":
                # .xls formatı için xlrd kütüphanesi gereklidir
                try:
                    df = pd.read_excel(filepath, dtype=str, engine="xlrd")
                except ImportError:
                    messagebox.showerror(
                        "Eksik Kütüphane",
                        "Bu dosya formatı (.xls) için 'xlrd' kütüphanesi gereklidir. "
                        "Lütfen 'pip install xlrd' ile yükleyin veya dosyanızı .xlsx formatına dönüştürün."
                    )
                    return [], [], ""
            elif ext in (".xlsx", ".xlsm"):
                # .xlsx ve .xlsm formatları için openpyxl kullanılır
                try:
                    df = pd.read_excel(filepath, dtype=str, engine="openpyxl")
                except ImportError:
                    messagebox.showerror(
                        "Eksik Kütüphane",
                        "Bu dosya formatı için 'openpyxl' kütüphanesi gereklidir. "
                        "Lütfen 'pip install openpyxl' ile yükleyin."
                    )
                    return [], [], ""
            else:
                # Diğer uzantılar için pandas'ın varsayılan motor seçimine bırak
                df = pd.read_excel(filepath, dtype=str)

            # Tamamen boş satırları kaldır
            df = df.dropna(how="all")
            # Sütun adlarını string'e çevir, baştaki/sondaki boşlukları temizle
            df.columns = [str(c).strip() for c in df.columns]
            column_names = list(df.columns)

            # 2. Boş (Null) Değer Kontrolü
            if df.isnull().values.any():
                raise ValueError("NULL_VALUE")

            # 3. Akıllı Mükerrer Kayıt Kontrolü (Smart Duplicate Detection)
            # 'tc', 'kimlik', 'id', 'başvuru', 'no' içeren sütunları bul (case-insensitive)
            unique_columns = [
                col for col in column_names 
                if any(keyword in col.lower() for keyword in ["tc", "kimlik", "id", "başvuru", "no", "basvuru"])
            ]
            
            if unique_columns:
                if df.duplicated(subset=unique_columns).any():
                    raise ValueError("DUPLICATE")

            import hashlib
            participants = []
            for idx, row in df.iterrows():
                # CSV Enjeksiyon kontrolü
                fields = {col: (ExcelHandler._sanitize_field(val) if pd.notna(val) else "") 
                          for col, val in row.items()}
                p = Participant(row_index=int(idx) + 2, fields=fields)  # +2: başlık satırı
                participants.append(p)

            # NOT: Katılımcı listesi Excel'deki orijinal satır sırasıyla korunur.
            # Rastgelelik Provably Fair algoritmasının (HMAC-SHA512 + seed + nonce)
            # sorumluluğundadır; girdi listesinin sırası deterministik ve
            # her doğrulamada aynı olmalıdır. Hash tabanlı ön sıralama kaldırıldı.

            return participants, column_names, filepath
        except ValueError as ve:
            if str(ve) in ["DUPLICATE", "NULL_VALUE"]:
                raise
            messagebox.showerror("Hata", f"Dosya okunurken hata oluştu:\n{ve}")
            return [], [], ""
        except Exception as e:
            messagebox.showerror("Hata", f"Dosya okunurken hata oluştu:\n{e}")
            return [], [], ""



    @staticmethod
    def import_participants_threaded(callback, filepath: str | None = None):
        """
        Katılımcı yükleme işlemini arka plan iş parçacığında (thread) çalıştırır.
        Tamamlandığında callback fonksiyonunu ana iş parçacığında çağırır.

        Args:
            callback: (participants, columns, filepath) parametreli geri çağırma fonksiyonu
            filepath: Dosya yolu (None ise dosya seçim diyalogu açılır — bu ana thread'de yapılır)

        Returns:
            Thread nesnesi (çağıran taraf takip edebilir)
        """
        # Dosya seçim diyalogu ana thread'de açılmalı
        if filepath is None:
            filepath = filedialog.askopenfilename(
                title="Katılımcı Dosyasını Seçin",
                filetypes=[
                    ("Excel Dosyaları", "*.xlsx;*.xls"),
                ]
            )
        if not filepath:
            callback([], [], "")
            return None

        def _worker():
            """Arka plan iş parçacığında dosya okuma işlemi."""
            try:
                result = ExcelHandler.import_participants(filepath)
                # Tkinter thread güvenliği: callback'i ana thread'e gönder
                try:
                    import tkinter as tk
                    root = tk._default_root
                    if root:
                        root.after(0, lambda: callback(*result))
                    else:
                        callback(*result)
                except Exception:
                    callback(*result)
            except Exception as e:
                # Beklenmeyen hata durumunda boş sonuç döndür
                try:
                    import tkinter as tk
                    root = tk._default_root
                    if root:
                        root.after(0, lambda: callback([], [], ""))
                    else:
                        callback([], [], "")
                except Exception:
                    callback([], [], "")

        thread = threading.Thread(target=_worker, daemon=True)
        thread.start()
        return thread

    @staticmethod
    def export_results(
        winners: list[Participant],
        alternates: list[Participant],
        column_names: list[str],
        draw_info: dict,
        save_path: str | None = None,
        non_winners: list[Participant] = None
    ) -> str:
        """
        Kura sonuçlarını Excel dosyasına aktarır (Kurumsal PDF Şablonu ile uyumlu).
        """
        import re
        from app.core.logger import logger
        
        if save_path is None:
            title = draw_info.get("baslik", "").strip()
            safe_title = re.sub(r'[\\/*?:"<>|]', "", title).replace(" ", "_")
            date_val = draw_info.get("tarih", "")
            time_val = draw_info.get("saat", "").replace(":", ".")
            initial_name = f"{date_val}_{time_val}_{safe_title}" if safe_title else f"{date_val}_{time_val}_kura"

            save_path = filedialog.asksaveasfilename(
                title="Sonuçları Kaydet",
                defaultextension=".xlsx",
                filetypes=[("Excel Dosyası", "*.xlsx")],
                initialfile=f"{initial_name}.xlsx"
            )
        if not save_path:
            return ""

        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils import get_column_letter

            wb = openpyxl.Workbook()
            
            # Stiller
            header_fill = PatternFill(start_color="1A4B8C", end_color="1A4B8C", fill_type="solid")
            header_font = Font(bold=True, color="FFFFFF")
            info_header_fill = PatternFill(start_color="E8F0FE", end_color="E8F0FE", fill_type="solid")
            bold_font = Font(bold=True)
            center_align = Alignment(horizontal="center", vertical="center")
            left_align = Alignment(horizontal="left", vertical="center")
            wrap_align = Alignment(horizontal="left", vertical="top", wrap_text=True)
            border_thin = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))

            # ── 1. ÇEKİLİŞ BİLGİLERİ (Metadata & Security) ──
            ws_info = wb.active
            ws_info.title = "Çekiliş Bilgileri"
            
            info_data = [
                ("Yazılım", "NoterKura — v2.0.0"),
                ("Çekiliş ID", draw_info.get("cekilis_id", "")),
                ("Çekiliş Tarihi", draw_info.get("tarih", "")),
                ("Çekiliş Saati", draw_info.get("saat", "")),
                ("Toplam Katılımcı", str(draw_info.get("toplam_katilimci", ""))),
                ("Asil Kazanan Sayısı", str(draw_info.get("asil_sayisi", ""))),
                ("Yedek Kazanan Sayısı", str(draw_info.get("yedek_sayisi", ""))),
                ("Algoritma", draw_info.get("algoritma", "HMAC-SHA512 (Provably Fair)")),
                ("Server Seed (Taahhüt)", draw_info.get("server_seed_commitment", "LEGACY")),
                ("Server Seed (Tohum)", draw_info.get("server_seed", "LEGACY")),
                ("Güvenlik Kodu (Client Seed)", draw_info.get("client_seed", "LEGACY")),
                ("Öncesi Hash (Tam)", draw_info.get("pre_hash", "")),
                ("Sonrası Hash (Tam)", draw_info.get("result_hash", "")),
            ]
            
            # Başlık
            ws_info.merge_cells("A1:B1")
            cell = ws_info["A1"]
            cell.value = "TEKNİK BİLGİLER VE DOĞRULAMA"
            cell.font = Font(bold=True, size=14, color="0D2B55")
            cell.alignment = center_align
            
            row_idx = 3
            for k, v in info_data:
                ws_info.cell(row=row_idx, column=1, value=k).font = bold_font
                ws_info.cell(row=row_idx, column=1).fill = info_header_fill
                ws_info.cell(row=row_idx, column=1).border = border_thin
                
                ws_info.cell(row=row_idx, column=2, value=v).alignment = left_align
                ws_info.cell(row=row_idx, column=2).border = border_thin
                row_idx += 1
                
            ws_info.column_dimensions["A"].width = 30
            ws_info.column_dimensions["B"].width = 85
            
            # Sorumluluk Reddi (Legal Footer)
            row_idx += 2
            ws_info.merge_cells(f"A{row_idx}:B{row_idx}")
            pf_cell = ws_info[f"A{row_idx}"]
            pf_cell.value = "Kanıtlanabilir Adalet (Provably Fair) algoritmasıyla şifrelenmiş bu çekilişin matematiksel bütünlüğünü teyit etmek için; uygulamanın arşiv bölümündeki 'Çekiliş Doğrula' sekmesini veya bağımsız 'dogrulama_araci.html' dosyasını kullanabilirsiniz."
            pf_cell.alignment = wrap_align
            pf_cell.font = Font(italic=True, size=10)
            ws_info.row_dimensions[row_idx].height = 45
            
            row_idx += 2
            ws_info.merge_cells(f"A{row_idx}:B{row_idx}")
            legal_cell = ws_info[f"A{row_idx}"]
            legal_cell.value = "Yasal Uyarı: NoterKura, süreçleri kolaylaştırmak amacıyla geliştirilmiş bağımsız bir araçtır ve 'olduğu gibi' sunulmaktadır. Çıktıların resmi/hukuki bağlayıcılığı yoktur. Kullanımdan, sonuçlardan veya teknik aksaklıklardan doğabilecek zararlardan geliştirici sorumlu tutulamaz."
            legal_cell.alignment = wrap_align
            legal_cell.font = Font(italic=True, size=9, color="555555")
            ws_info.row_dimensions[row_idx].height = 45

            # ── 2. Helper Fonksiyon: Liste Sayfası Oluşturma ──
            def create_list_sheet(sheet_name: str, participants: list[Participant], status: str):
                if not participants:
                    return
                ws = wb.create_sheet(title=sheet_name)
                
                # Sütun Başlıkları
                headers = ["Sıra No", "Durum", "Ödül"] + column_names
                for col_idx, h in enumerate(headers, 1):
                    cell = ws.cell(row=1, column=col_idx, value=h)
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = center_align
                    cell.border = border_thin
                    
                    # Genişlik tahmini (Durum ve Ödül için 15, Sıra No için 10, diğerleri 25)
                    width = 10 if col_idx == 1 else (15 if col_idx == 2 else (15 if col_idx == 3 else 25))
                    ws.column_dimensions[get_column_letter(col_idx)].width = width

                # Veriler (Raw fields - Maskesiz)
                for r_idx, p in enumerate(participants, 2):
                    ws.cell(row=r_idx, column=1, value=r_idx - 1).alignment = center_align
                    ws.cell(row=r_idx, column=1).border = border_thin
                    
                    ws.cell(row=r_idx, column=2, value=status).alignment = center_align
                    ws.cell(row=r_idx, column=2).border = border_thin
                    
                    # Ödül Sütunu (Mantıksal Dağılım)
                    global_prize = draw_info.get("ödül_kategorisi", draw_info.get("odul_kategorisi", draw_info.get("prize_category", draw_info.get("prize", ""))))
                    global_prize = str(global_prize).strip() if global_prize else ""
                    
                    if global_prize:
                        if status in ["Asil", "Yedek"]:
                            prize_text = global_prize
                        else:
                            prize_text = "-"
                    else:
                        prize_text = p.odul if p.odul else "-"
                        
                    ws.cell(row=r_idx, column=3, value=prize_text).alignment = center_align
                    ws.cell(row=r_idx, column=3).border = border_thin
                    
                    for c_idx, col in enumerate(column_names, 4):
                        val = p.fields.get(col, "")
                        # Maskesiz, direkt string olarak aktar
                        ws.cell(row=r_idx, column=c_idx, value=str(val)).alignment = left_align
                        ws.cell(row=r_idx, column=c_idx).border = border_thin

            # Sayfaları oluştur
            create_list_sheet("Asil Kazananlar", winners, "Asil")
            create_list_sheet("Yedek Kazananlar", alternates, "Yedek")
            create_list_sheet("Kazanamayanlar", non_winners or [], "Kazanamayan")

            wb.save(save_path)
            return save_path

        except PermissionError as pe:
            logger.error(f"Excel oluşturma hatası (Erişim Engellendi/Açık dosya): {save_path}", exc_info=True)
            messagebox.showerror(
                "Erişim Engellendi",
                f"Excel dosyası '{Path(save_path).name}' şu anda başka bir program (muhtemelen Excel) tarafından kullanılıyor.\n\n"
                "Lütfen dosyayı kapatıp tekrar deneyin."
            )
            return ""
        except Exception as e:
            logger.error(f"Excel oluşturma hatası: {save_path}", exc_info=True)
            messagebox.showerror("Hata", f"Dosya kaydedilirken beklenmeyen bir hata oluştu:\n{e}")
            return ""
