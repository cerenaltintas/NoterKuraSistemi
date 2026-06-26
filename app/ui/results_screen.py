"""
Sonuç ekranı: Tek sütun liste — Asil Kazananlar → Yedek Kazananlar → Kazanamayan Adaylar.
Yan panel: Asil / Yedek / Kazanamayan sayıları özet.
PDF, Excel, Log, Arşiv dışa aktarma butonları.
"""
import subprocess
import customtkinter as ctk
from pathlib import Path
from tkinter import filedialog, messagebox
from app.ui.theme import COLORS, FONTS, CORNER_RADIUS, PAD
from app.models.participant import Participant
from app.core.excel_handler import ExcelHandler
from app.core.logger import DrawLogger
from app.core.archive import Archive
from app.core import settings as cfg


class ResultsScreen(ctk.CTkFrame):
    def __init__(self, master, winners, alternates, column_names,
                 draw_info, on_new_draw, on_archive=None, non_winners=None, **kwargs):
        super().__init__(master, fg_color=COLORS["bg_dark"], **kwargs)
        self.winners      = winners
        self.alternates   = alternates
        self.column_names = column_names
        self.draw_info    = draw_info
        self.on_new_draw  = on_new_draw
        self.on_archive   = on_archive
        self.non_winners  = non_winners if non_winners is not None else []
        self._pdf_path    = ""
        self._settings    = cfg.load()
        self._build_ui()
        self._auto_save()

    # ──────────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)   # başlık
        self.grid_rowconfigure(1, weight=1)   # içerik
        self.grid_rowconfigure(2, weight=0)   # butonlar

        # ── Başlık ──
        self._build_header()

        # ── İçerik: sol (liste) + sağ (özet) ──
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=1, column=0, sticky="nsew", padx=16, pady=12)
        content.grid_columnconfigure(0, weight=1)   # ana liste
        content.grid_columnconfigure(1, weight=0)   # özet panel
        content.grid_rowconfigure(0, weight=1)

        self._build_main_list(content)
        self._build_summary_panel(content)

        # ── Alt butonlar ──
        self._build_buttons()

    # ── Başlık ────────────────────────────────────────────────────────────────
    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color=COLORS["bg_card"], corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        baslik = self.draw_info.get("baslik", "")
        title_text = f"✅  {baslik}" if baslik else "✅  KURA SONUÇLARI"
        ctk.CTkLabel(header, text=title_text,
                     font=FONTS["title"], text_color=COLORS["text_primary"],
                     wraplength=600, justify="center",
                     ).grid(row=0, column=0, pady=(20, 4))

        # Ödül kategorisi varsa göster
        odül_kat = self.draw_info.get("odül_kategorisi", "")
        next_row = 1
        if odül_kat:
            ctk.CTkLabel(header, text=f"🏅  Ödül Kategorisi: {odül_kat}",
                         font=FONTS["body"], text_color=COLORS["accent_warn"],
                         wraplength=600, justify="center",
                         ).grid(row=next_row, column=0, pady=(0, 2))
            next_row += 1

        info_text = (
            f"📅  {self.draw_info.get('tarih_gosterim', self.draw_info.get('tarih',''))}  "
            f"🕐  {self.draw_info.get('saat_gosterim', self.draw_info.get('saat',''))}  "
            f"👥  {self.draw_info.get('toplam_katilimci','')} Katılımcı  "
            f"🏆  {self.draw_info.get('asil_sayisi','')} Asil  "
            f"⭐  {self.draw_info.get('yedek_sayisi','')} Yedek  "
            f"✖  {len(self.non_winners)} Kazanamayan"
        )
        ctk.CTkLabel(header, text=info_text,
                     font=FONTS["small"], text_color=COLORS["text_secondary"],
                     wraplength=700, justify="center",
                     ).grid(row=next_row, column=0, pady=(0, 6))
        next_row += 1

        rh = self.draw_info.get("result_hash", "")
        if rh:
            ctk.CTkLabel(header,
                         text=f"🔐  Sonrası Hash: {rh}",
                         font=("Consolas", 9), text_color=COLORS["text_muted"],
                         wraplength=700, justify="center",
                         ).grid(row=next_row, column=0, pady=(0, 2))
            next_row += 1

        seed = self.draw_info.get("server_seed", "")
        if seed:
            ctk.CTkLabel(header,
                         text=f"🔑  Server Seed: {seed}",
                         font=("Consolas", 9), text_color=COLORS["text_muted"],
                         wraplength=700, justify="center",
                         ).grid(row=next_row, column=0, pady=(0, 12))

    # ── Ana liste (sekmeli görünüm: Asil / Yedek / Kazanamayan) ────────────
    def _build_main_list(self, parent):
        outer = ctk.CTkFrame(parent, fg_color=COLORS["bg_card"],
                             corner_radius=CORNER_RADIUS, border_width=1,
                             border_color=COLORS["border"])
        outer.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        outer.grid_rowconfigure(0, weight=1)
        outer.grid_columnconfigure(0, weight=1)

        # Sekme (tab) sistemi
        tabview = ctk.CTkTabview(
            outer, fg_color="transparent", corner_radius=0,
            segmented_button_fg_color=COLORS["bg_input"],
            segmented_button_selected_color=COLORS["accent"],
            segmented_button_selected_hover_color=COLORS["accent_hover"],
            segmented_button_unselected_color=COLORS["bg_input"],
            segmented_button_unselected_hover_color=COLORS["bg_card2"],
            text_color=COLORS["text_primary"]
        )
        tabview.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)

        # Sekmeleri oluştur
        tab_asil = tabview.add("🏆 Asil Kazananlar")
        tab_yedek = tabview.add("⭐ Yedek Kazananlar")
        tab_kazanamayan = tabview.add("✖ Kazanamayanlar")

        # Varsayılan sekme
        tabview.set("🏆 Asil Kazananlar")

        # ── Asil Kazananlar sekmesi ──
        self._build_tab_content("asil", tab_asil, self.winners, COLORS["accent"],
                                "🏆  ASİL KAZANANLAR", empty_text="—  Asil kazanan yok")

        # ── Yedek Kazananlar sekmesi ──
        self._build_tab_content("yedek", tab_yedek, self.alternates, COLORS["accent_warn"],
                                "⭐  YEDEK KAZANANLAR", empty_text="—  Yedek kazanan yok")

        # ── Kazanamayanlar sekmesi ──
        self._build_tab_content("kazanamayan", tab_kazanamayan, self.non_winners, COLORS["accent_danger"],
                                "✖  KAZANAMAYANLAR", empty_text="—  Kazanamayan aday yok")

    def _build_tab_content(self, tab_id, tab_frame, participants, badge_color, title, empty_text):
        """Sekme içeriğini oluşturur: başlık + kaydırılabilir sonuç listesi + sayfalama."""
        if not hasattr(self, "_pages"):
            self._pages = {}
        self._pages[tab_id] = 0
        items_per_page = 100
        tab_frame.grid_columnconfigure(0, weight=1)
        tab_frame.grid_rowconfigure(1, weight=1)

        # Bölüm başlığı
        hdr = ctk.CTkFrame(tab_frame, fg_color=COLORS["bg_card2"], corner_radius=8)
        hdr.grid(row=0, column=0, sticky="ew", padx=8, pady=(10, 2))
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(hdr, text=title,
                     font=FONTS["heading"], text_color=badge_color, anchor="w",
                     ).grid(row=0, column=0, sticky="w", padx=PAD, pady=(10, 10))

        ctk.CTkLabel(hdr, text=f"{len(participants)} kişi",
                     font=FONTS["small"], text_color=COLORS["text_muted"], anchor="e",
                     ).grid(row=0, column=1, sticky="e", padx=PAD, pady=(10, 10))

        # Kaydırılabilir liste
        scroll = ctk.CTkScrollableFrame(tab_frame, fg_color="transparent", corner_radius=0)
        scroll.grid(row=1, column=0, sticky="nsew", padx=4, pady=4)
        scroll.grid_columnconfigure(0, weight=1)
        
        # Sayfalama kontrolleri (Alt kısım)
        nav_frame = ctk.CTkFrame(tab_frame, fg_color="transparent")
        nav_frame.grid(row=2, column=0, sticky="ew", pady=(4, 0))
        nav_frame.grid_columnconfigure((0, 1, 2), weight=1)
        
        lbl_page = ctk.CTkLabel(nav_frame, text="", font=FONTS["body"], text_color=COLORS["text_secondary"])
        lbl_page.grid(row=0, column=1)

        def _render_page():
            for widget in scroll.winfo_children():
                widget.destroy()
            
            p_idx = self._pages[tab_id]
            start = p_idx * items_per_page
            end = start + items_per_page
            page_items = participants[start:end]
            
            if not page_items:
                ctk.CTkLabel(scroll, text=empty_text, font=FONTS["body"], text_color=COLORS["text_muted"]).grid(row=0, column=0, pady=12)
            else:
                for i, p in enumerate(page_items):
                    self._result_row(scroll, i, column=0, list_idx=start + i, p=p, badge_color=badge_color)
                    
            total_pages = max(1, (len(participants) + items_per_page - 1) // items_per_page)
            lbl_page.configure(text=f"Sayfa {p_idx + 1} / {total_pages}")
            
            btn_prev.configure(state="normal" if p_idx > 0 else "disabled")
            btn_next.configure(state="normal" if p_idx < total_pages - 1 else "disabled")
            
            # Scroll barı en üste al
            scroll._parent_canvas.yview_moveto(0)

        def _prev():
            if self._pages[tab_id] > 0:
                self._pages[tab_id] -= 1
                _render_page()

        def _next():
            total_pages = (len(participants) + items_per_page - 1) // items_per_page
            if self._pages[tab_id] < total_pages - 1:
                self._pages[tab_id] += 1
                _render_page()

        btn_prev = ctk.CTkButton(nav_frame, text="◀ Önceki", width=100, font=FONTS["small"],
                                 fg_color=COLORS["bg_input"], text_color=COLORS["text_primary"], command=_prev)
        btn_prev.grid(row=0, column=0, sticky="e", padx=10)
        
        btn_next = ctk.CTkButton(nav_frame, text="Sonraki ▶", width=100, font=FONTS["small"],
                                 fg_color=COLORS["bg_input"], text_color=COLORS["text_primary"], command=_next)
        btn_next.grid(row=0, column=2, sticky="w", padx=10)
        
        if len(participants) <= items_per_page:
            nav_frame.grid_remove()
            
        _render_page()

    def _info_row(self, parent, row_idx, text):
        ctk.CTkLabel(parent, text=text,
                     font=FONTS["body"], text_color=COLORS["text_muted"],
                     ).grid(row=row_idx, column=0, pady=16)

    def _result_row(self, parent, row_idx, column, list_idx, p: Participant, badge_color):
        row = ctk.CTkFrame(parent,
                           fg_color=COLORS["bg_input"] if list_idx % 2 == 0 else COLORS["bg_card2"],
                           corner_radius=6)
        row.grid(row=row_idx, column=column, sticky="ew", padx=8, pady=2)
        row.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(row, text=f"{list_idx + 1}",
                     font=("Segoe UI", 10, "bold"), text_color="#fff",
                     fg_color=badge_color, corner_radius=10, width=28, height=28,
                     ).grid(row=0, column=0, padx=(8, 8), pady=8)

        raw_name = p.full_name
        masked_name = Participant.mask_value("Ad Soyad", raw_name)

        ctk.CTkLabel(row, text=masked_name, font=FONTS["body"],
                     text_color=COLORS["text_primary"], anchor="w",
                     ).grid(row=0, column=1, sticky="w", pady=8)

        extras = []
        for k, v in p.fields.items():
            k_clean = k.strip().lower()
            if k_clean in {"ad soyad", "ad soyadı", "adı soyadı", "isim", "ad", "name",
                           "soyad", "soyadı", "soyadi", "soyisim", "last name", "surname"}:
                continue
            v_str = str(v).strip()
            if not v_str:
                continue

            k_short = k.replace(" Kimlik No", "").replace(" Kimlik Numarası", "").strip()
            v_masked = Participant.mask_value(k, v)
            if len(v_masked) > 20:
                v_masked = v_masked[:18] + ".."

            extras.append(f"{k_short}: {v_masked}")

        if extras:
            ctk.CTkLabel(row, text="  ·  ".join(extras[:3]),
                         font=FONTS["small"], text_color=COLORS["text_muted"], anchor="w",
                         ).grid(row=1, column=1, sticky="w", pady=(0, 6))

    # ── Sağ özet panel ────────────────────────────────────────────────────────
    def _build_summary_panel(self, parent):
        # Scrollbar eklendiği için içerik daralmasın diye width 180 -> 250 yapıldı
        panel = ctk.CTkScrollableFrame(parent, fg_color=COLORS["bg_card"],
                                       corner_radius=CORNER_RADIUS, border_width=1,
                                       border_color=COLORS["border"], width=250)
        panel.grid(row=0, column=1, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(panel, text="ÖZET",
                     font=FONTS["heading"], text_color=COLORS["text_secondary"],
                     ).grid(row=0, column=0, pady=(PAD, 8), padx=PAD)

        # Asil
        self._summary_card(panel, row=1,
                           icon="🏆", label="Asil Kazanan",
                           count=len(self.winners),
                           color=COLORS["accent"])
        # Yedek
        self._summary_card(panel, row=2,
                           icon="⭐", label="Yedek Kazanan",
                           count=len(self.alternates),
                           color=COLORS["accent_warn"])
        # Kazanamayan
        self._summary_card(panel, row=3,
                           icon="✖", label="Kazanamayan",
                           count=len(self.non_winners),
                           color=COLORS["accent_danger"])

        # Toplam
        sep_frame = ctk.CTkFrame(panel, fg_color=COLORS["border"], height=1)
        sep_frame.grid(row=4, column=0, sticky="ew", padx=PAD, pady=8)

        total = len(self.winners) + len(self.alternates) + len(self.non_winners)
        self._summary_card(panel, row=5,
                           icon="👥", label="Toplam",
                           count=total,
                           color=COLORS["text_secondary"])

    def _summary_card(self, parent, row, icon, label, count, color):
        card = ctk.CTkFrame(parent, fg_color=COLORS["bg_input"], corner_radius=8)
        card.grid(row=row, column=0, sticky="ew", padx=PAD, pady=4)
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(card, text=f"{icon}  {label}",
                     font=FONTS["small"], text_color=COLORS["text_secondary"], anchor="w",
                     ).grid(row=0, column=0, sticky="w", padx=10, pady=(8, 2))

        ctk.CTkLabel(card, text=str(count),
                     font=("Segoe UI", 22, "bold"), text_color=color,
                     ).grid(row=1, column=0, pady=(0, 8))

    def _build_buttons(self):
        btn_frame = ctk.CTkFrame(self, fg_color=COLORS["bg_card"], corner_radius=0)
        btn_frame.grid(row=2, column=0, sticky="ew")
        btn_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        buttons = [
            ("📄  PDF Raporu",    COLORS["accent"],      "#FFFFFF",              self._export_pdf),
            ("📑  Ayrı PDF'ler",  COLORS["bg_input"],    COLORS["text_primary"], self._export_separate_pdfs),
            ("📥  Excel",         COLORS["bg_input"],    COLORS["text_primary"], self._export_excel),
            ("🔄  Yeni Çekiliş",  COLORS["accent_alt"],  "#FFFFFF",              self.on_new_draw),
        ]
        for col, (text, bg_color, txt_color, cmd) in enumerate(buttons):
            ctk.CTkButton(
                btn_frame, text=text, font=FONTS["body"],
                height=52, corner_radius=0,
                fg_color=bg_color,
                hover_color=self._hover(bg_color),
                text_color=txt_color,
                command=cmd,
            ).grid(row=0, column=col, sticky="ew", padx=1)

        if self.on_archive:
            ctk.CTkButton(
                btn_frame, text="📚  Arşivi Gör",
                font=FONTS["small"], height=24, corner_radius=0,
                fg_color=COLORS["bg_dark"], hover_color=COLORS["bg_card"],
                text_color=COLORS["text_muted"], command=self.on_archive,
            ).grid(row=1, column=0, columnspan=4, sticky="ew")

    def _hover(self, color: str) -> str:
        hovers = {
            COLORS["accent"]:     COLORS["accent_hover"],
            COLORS["accent_alt"]: "#4D9EFF",
            COLORS["bg_input"]:   COLORS["bg_card2"],
            COLORS["bg_card2"]:   COLORS["bg_dark"],
        }
        return hovers.get(color, color)

    # ── Otomatik kayıt ────────────────────────────────────────────────────────
    def _auto_save(self):
        if not self._settings.get("auto_save", True):
            return
        arch_dir = self._settings.get("archive_dir", "")
        if not arch_dir:
            arch_dir = str(cfg.get_data_dir())
        try:
            db = Archive(str(Path(arch_dir) / "kura_arsiv.db"))
            db.save_draw(
                self.draw_info, self.winners, self.alternates, self.column_names,
                title=self.draw_info.get("baslik", ""),
                non_winners=self.non_winners
            )
        except Exception:
            pass

    # ── Dışa aktarma ──────────────────────────────────────────────────────────
    def _export_pdf(self):
        import re
        title = self.draw_info.get("baslik", "").strip()
        safe_title = re.sub(r'[\\/*?:"<>|]', "", title).replace(" ", "_")
        date_val = self.draw_info.get("tarih", "")
        time_val = self.draw_info.get("saat", "").replace(":", ".")
        initial_name = f"{date_val}_{time_val}_{safe_title}" if safe_title else f"{date_val}_{time_val}_kura"

        save_path = filedialog.asksaveasfilename(
            title="PDF Kaydet", defaultextension=".pdf",
            filetypes=[("PDF", "*.pdf")],
            initialfile=f"{initial_name}.pdf",
        )
        if not save_path:
            return
            
        wait_dialog = ctk.CTkToplevel(self)
        wait_dialog.title("Lütfen Bekleyin")
        wait_dialog.geometry("300x120")
        wait_dialog.resizable(False, False)
        wait_dialog.grab_set()
        
        frame = ctk.CTkFrame(wait_dialog, fg_color="transparent")
        frame.pack(expand=True, fill="both", padx=20, pady=20)
        
        ctk.CTkLabel(frame, text="PDF dosyası oluşturuluyor...\nLütfen bekleyin.", font=FONTS["heading"]).pack(pady=(0, 15))
        
        pbar = ctk.CTkProgressBar(frame, mode="indeterminate", width=200, fg_color=COLORS["bg_input"], progress_color=COLORS["accent"])
        pbar.pack()
        pbar.start()
        
        def _run_export():
            try:
                from app.core.pdf_report import generate_pdf
                award_cat = self.draw_info.get("odül_kategorisi", "")
                generate_pdf(
                    save_path=save_path,
                    draw_info=self.draw_info,
                    winners=self.winners,
                    alternates=self.alternates,
                    column_names=self.column_names,
                    logo_path=self._settings.get("logo_path") or None,
                    institution=self._settings.get("institution", ""),
                    non_winners=self.non_winners,
                    award_category=award_cat,
                )
                self._pdf_path = save_path
                self.after(0, lambda: self._update_archive_pdf(save_path))

                def on_success():
                    if messagebox.askyesno("PDF Hazır",
                                           f"PDF oluşturuldu.\nAçmak ister misiniz?\n{save_path}"):
                        import os
                        os.startfile(save_path)
                self.after(0, on_success)
            except Exception as e:
                self.after(0, lambda e=e: messagebox.showerror("Hata", f"PDF oluşturulurken hata:\n{e}"))
            finally:
                self.after(0, wait_dialog.destroy)
                
        import threading
        threading.Thread(target=_run_export, daemon=True).start()

    def _export_excel(self):
        path = ExcelHandler.export_results(
            winners=self.winners, alternates=self.alternates,
            column_names=self.column_names, draw_info=self.draw_info,
            non_winners=self.non_winners,
        )
        if path:
            messagebox.showinfo("Başarılı", f"Excel kaydedildi:\n{path}")



    def _update_archive_pdf(self, pdf_path: str):
        arch_dir = self._settings.get("archive_dir", "")
        if not arch_dir:
            arch_dir = str(cfg.get_data_dir())
        db_file = Path(arch_dir) / "kura_arsiv.db"
        if db_file.exists():
            try:
                Archive(str(db_file)).update_pdf_path(
                    self.draw_info["cekilis_id"], pdf_path)
            except Exception:
                pass

    def _export_separate_pdfs(self):
        """Her kategori için ayrı PDF dosyası oluşturur."""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Hangi Dosyalar Kaydedilsin?")
        dialog.geometry("350x300")
        dialog.resizable(False, False)
        dialog.grab_set()

        ctk.CTkLabel(dialog, text="Lütfen kaydedilecek listeleri seçin:", font=FONTS["heading"]).pack(pady=(20, 10))

        var_asil = ctk.BooleanVar(value=True)
        var_yedek = ctk.BooleanVar(value=True)
        var_kazanamayan = ctk.BooleanVar(value=False)

        ctk.CTkCheckBox(dialog, text="🏆 Asil Kazananlar", variable=var_asil, font=FONTS["body"]).pack(pady=5, anchor="w", padx=50)
        ctk.CTkCheckBox(dialog, text="⭐ Yedek Kazananlar", variable=var_yedek, font=FONTS["body"]).pack(pady=5, anchor="w", padx=50)
        ctk.CTkCheckBox(dialog, text="✖ Kazanamayanlar", variable=var_kazanamayan, font=FONTS["body"]).pack(pady=5, anchor="w", padx=50)

        def proceed():
            if not any([var_asil.get(), var_yedek.get(), var_kazanamayan.get()]):
                messagebox.showwarning("Uyarı", "Lütfen en az bir liste seçin.")
                return
            dialog.destroy()
            
            save_dir = filedialog.askdirectory(title="Ayrı PDF'ler İçin Klasör Seçin")
            if not save_dir:
                return
            
            wait_dialog = ctk.CTkToplevel(self)
            wait_dialog.title("Lütfen Bekleyin")
            wait_dialog.geometry("300x120")
            wait_dialog.resizable(False, False)
            wait_dialog.grab_set()
            
            frame = ctk.CTkFrame(wait_dialog, fg_color="transparent")
            frame.pack(expand=True, fill="both", padx=20, pady=20)
            
            ctk.CTkLabel(frame, text="PDF dosyaları oluşturuluyor...\nLütfen bekleyin.", font=FONTS["heading"]).pack(pady=(0, 15))
            
            pbar = ctk.CTkProgressBar(frame, mode="indeterminate", width=200, fg_color=COLORS["bg_input"], progress_color=COLORS["accent"])
            pbar.pack()
            pbar.start()
            
            def _run_export():
                try:
                    from app.core.pdf_report import generate_separate_pdfs
                    award_cat = self.draw_info.get("odül_kategorisi", "")
                    paths = generate_separate_pdfs(
                        save_dir=save_dir,
                        draw_info=self.draw_info,
                        winners=self.winners,
                        alternates=self.alternates,
                        column_names=self.column_names,
                        logo_path=self._settings.get("logo_path") or None,
                        institution=self._settings.get("institution", ""),
                        non_winners=self.non_winners,
                        award_category=award_cat,
                        include_winners=var_asil.get(),
                        include_alternates=var_yedek.get(),
                        include_non_winners=var_kazanamayan.get(),
                    )
                    self.after(0, lambda: messagebox.showinfo("Başarılı", f"{len(paths)} adet PDF oluşturuldu:\n" + "\n".join(paths)))
                except Exception as e:
                    self.after(0, lambda e=e: messagebox.showerror("Hata", f"PDF'ler oluşturulurken hata:\n{e}"))
                finally:
                    self.after(0, wait_dialog.destroy)

            import threading
            threading.Thread(target=_run_export, daemon=True).start()

        ctk.CTkButton(dialog, text="Devam Et", command=proceed, fg_color=COLORS["accent"], hover_color=COLORS["accent_hover"]).pack(pady=(20, 10))
