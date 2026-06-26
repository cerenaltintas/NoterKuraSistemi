"""
SHA-256 hash zinciri + resmi tutanak log sistemi.
"""
import json
import uuid
import hashlib
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox
from app.models.participant import Participant


import logging

logger = logging.getLogger("noter_kura_app")

def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class DrawLogger:

    @staticmethod
    def create_draw_info(
        participants: list[Participant],
        winners:      list[Participant],
        alternates:   list[Participant],
        source_file:  str = "",
        title:        str = "",
        pre_hash:     str = "",
        pre_timestamp:str = "",
        server_seed:  str = "",
        server_seed_commitment: str = "",
        client_seed:  str = "",
    ) -> dict:
        now = datetime.now()

        if not pre_hash:
            pre_data = json.dumps(
                [p.fields for p in participants],
                ensure_ascii=False, sort_keys=True
            ) + now.isoformat()
            pre_hash = _sha256(pre_data)

        # ── Result-hash: pre_hash + kazananlar ──
        result_data = pre_hash + json.dumps(
            [p.fields for p in winners + alternates],
            ensure_ascii=False, sort_keys=True
        )
        result_hash = _sha256(result_data)

        return {
            "cekilis_id":        str(uuid.uuid4()),
            "baslik":            title,
            "tarih":             now.strftime("%d.%m.%Y"),
            "saat":              now.strftime("%H:%M:%S"),
            "tarih_saat":        now.strftime("%d.%m.%Y %H:%M:%S"),
            "tarih_gosterim":    now.strftime("%d.%m.%Y"),
            "saat_gosterim":     now.strftime("%H:%M"),
            "toplam_katilimci":  len(participants),
            "asil_sayisi":       len(winners),
            "yedek_sayisi":      len(alternates),
            "kaynak_dosya":      Path(source_file).name if source_file else "(Manuel Giriş)",
            "algoritma":         "HMAC-SHA512 (Provably Fair)",
            "pre_hash":          pre_hash,
            "pre_timestamp":     pre_timestamp,
            "server_seed":       server_seed,
            "server_seed_commitment": server_seed_commitment,
            "client_seed":       client_seed,
            "result_hash":       result_hash,
        }

    @staticmethod
    def verify_hash(draw_info: dict, winners: list[Participant], alternates: list[Participant]) -> bool:
        """Kaydedilen hash'in sonuçlarla tutarlı olduğunu doğrular."""
        result_data = draw_info["pre_hash"] + json.dumps(
            [p.fields for p in winners + alternates],
            ensure_ascii=False, sort_keys=True
        )
        return _sha256(result_data) == draw_info["result_hash"]

    @staticmethod
    def save_log(
        draw_info:  dict,
        winners:    list[Participant],
        alternates: list[Participant],
        save_path:  str | None = None,
        non_winners: list[Participant] = None,
    ) -> str:
        if save_path is None:
            import re
            title = draw_info.get("baslik", "").strip()
            safe_title = re.sub(r'[\\/*?:"<>|]', "", title).replace(" ", "_")
            date_val = draw_info.get("tarih", "")
            time_val = draw_info.get("saat", "").replace(":", ".")
            initial_name = f"{date_val}_{time_val}_{safe_title}" if safe_title else f"{date_val}_{time_val}_kura"

            save_path = filedialog.asksaveasfilename(
                title="Log Dosyasını Kaydet",
                defaultextension=".json",
                filetypes=[("JSON", "*.json"), ("Metin", "*.txt")],
                initialfile=f"{initial_name}.json",
            )
        if not save_path:
            return ""

        path = Path(save_path)
        try:
            if path.suffix.lower() == ".txt":
                DrawLogger._save_txt(path, draw_info, winners, alternates, non_winners)
            else:
                DrawLogger._save_json(path, draw_info, winners, alternates, non_winners)
            return str(path)
        except Exception as e:
            messagebox.showerror("Hata", f"Log kaydedilemedi:\n{e}")
            return ""

    @staticmethod
    def _save_json(path: Path, info: dict, winners: list, alternates: list, non_winners: list = None):
        data = {
            **info,
            "asil_kazananlar":  [{"sira": i + 1, **p.fields} for i, p in enumerate(winners)],
            "yedek_kazananlar": [{"sira": i + 1, **p.fields} for i, p in enumerate(alternates)],
        }
        if non_winners is not None:
            data["kazanamayanlar"] = [{"sira": i + 1, **p.fields} for i, p in enumerate(non_winners)]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @staticmethod
    def _save_txt(path: Path, info: dict, winners: list, alternates: list, non_winners: list = None):
        W = 62
        lines = [
            "=" * W,
            "     NOTER KURA SİSTEMİ — RESMİ TUTANAK".center(W),
            "=" * W,
        ]
        if info.get("baslik"):
            lines.append(f"  Çekiliş Adı    : {info['baslik']}")
        lines += [
            f"  Çekiliş ID     : {info['cekilis_id']}",
            f"  Tarih          : {info.get('tarih_gosterim', info.get('tarih',''))}",
            f"  Saat           : {info.get('saat_gosterim', info.get('saat',''))}",
            f"  Kaynak Dosya   : {info.get('kaynak_dosya', '')}",
            "",
            f"  Yazılım        : Noter Kura Sistemi",
            f"  Algoritma      : {info.get('algoritma', '')}",
            "",
            f"  Toplam Katılımcı: {info.get('toplam_katilimci', '')}",
            f"  Asil Sayısı    : {info.get('asil_sayisi', '')}",
            f"  Yedek Sayısı   : {info.get('yedek_sayisi', '')}",
            "",
            f"  Öncesi Hash    : {info.get('pre_hash', '')[:32]}...",
            f"  Sonrası Hash   : {info.get('result_hash', '')[:32]}...",
            "─" * W,
            "  ASİL KAZANANLAR",
            "─" * W,
        ]
        for i, p in enumerate(winners, 1):
            lines.append(f"  {i:3}. {p.display_name()}")
            for k, v in p.fields.items():
                if v:
                    lines.append(f"        {k}: {v}")
            lines.append("")

        lines += ["─" * W, "  YEDEK KAZANANLAR", "─" * W]
        for i, p in enumerate(alternates, 1):
            lines.append(f"  {i:3}. {p.display_name()}")
            for k, v in p.fields.items():
                if v:
                    lines.append(f"        {k}: {v}")
            lines.append("")

        if non_winners:
            lines += ["─" * W, "  KAZANAMAYAN ADAYLAR", "─" * W]
            for i, p in enumerate(non_winners, 1):
                lines.append(f"  {i:3}. {p.display_name()}")
                for k, v in p.fields.items():
                    if v:
                        lines.append(f"        {k}: {v}")
                lines.append("")

        lines.append("=" * W)

        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
