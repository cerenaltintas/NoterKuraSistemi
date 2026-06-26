from dataclasses import dataclass, field
from typing import Dict


@dataclass
class Participant:
    """Tek bir katılımcıyı temsil eder."""
    row_index: int
    fields: Dict[str, str] = field(default_factory=dict)

    @staticmethod
    def mask_value(col_name: str, value: str) -> str:
        """
        KVKK kurallarına göre hassas alanları (Ad, Soyad, TC, Telefon, E-posta, Adres, Doğum Tarihi) maskeler.
        """
        val = str(value).strip()
        if not val or val.lower() == "none" or val.lower() == "nan":
            return ""

        col_lower = col_name.strip().replace("İ", "i").replace("I", "ı").lower()

        # 1. İsim / Soyisim / Anne Adı / Baba Adı - Açıkça gösteriliyor (adres/address hariç)
        if any(x in col_lower for x in ["ad", "adı", "adi", "isim", "name", "soyad", "soyadı", "soyadi", "soyisim", "surname"]) and "adres" not in col_lower and "address" not in col_lower:
            return val

        # 2. TC Kimlik No / Pasaport No / Vatandaşlık No
        elif any(x in col_lower for x in ["tc", "t.c", "kimlik", "pasaport", "passport", "vatandas"]):
            if len(val) == 11 and val.isdigit():
                return f"{val[:4]}*******"
            elif len(val) > 4:
                return f"{val[:4]}*******"
            return val

        # 3. Telefon / Cep / Mobil / Tel
        elif any(x in col_lower for x in ["tel", "telefon", "cep", "mobil", "phone"]):
            # Telefon numaralarında ilk 5 karakteri açık bırakıp kalanını maskele
            if len(val) > 5:
                return val[:5] + "*" * (len(val) - 5)
            return val

        # 4. E-posta / Email / Mail
        elif any(x in col_lower for x in ["mail", "eposta", "e-posta", "email"]):
            if "@" in val:
                parts = val.split("@", 1)
                name_part = parts[0]
                domain_part = parts[1]
                if len(name_part) > 2:
                    masked_name = name_part[:2] + "***"
                else:
                    masked_name = name_part[0] + "*" if name_part else ""
                if "." in domain_part:
                    dom_parts = domain_part.split(".", 1)
                    dom_name = dom_parts[0]
                    dom_ext = dom_parts[1]
                    if len(dom_name) > 2:
                        masked_dom = dom_name[:2] + "***"
                    else:
                        masked_dom = dom_name[0] + "*" if dom_name else ""
                    return f"{masked_name}@{masked_dom}.{dom_ext}"
                return f"{masked_name}@{domain_part}"
            return val

        # 5. Adres / Ev Adresi / İş Adresi
        elif any(x in col_lower for x in ["adres", "address"]):
            if len(val) > 8:
                return val[:8] + " " + "*" * 12
            return val

        # 6. Doğum Tarihi / Date of Birth / Yaş (Eğer tarih formatındaysa gün/ay gizle)
        elif any(x in col_lower for x in ["doğum", "dogum", "birth", "dog_tar", "dtar"]):
            if "." in val and len(val) >= 10:
                parts = val.split(".")
                if len(parts) == 3 and len(parts[2]) == 4:
                    return f"**.**.{parts[2]}"
            elif "-" in val and len(val) >= 10:
                parts = val.split("-")
                if len(parts) == 3 and len(parts[0]) == 4:
                    return f"{parts[0]}-**-**"
            elif "/" in val and len(val) >= 10:
                parts = val.split("/")
                if len(parts) == 3 and len(parts[2]) == 4:
                    return f"**.**.{parts[2]}"
            if len(val) > 4:
                return "*" * (len(val) - 4) + val[-4:]
            return "****"

        return val

    @property
    def full_name(self) -> str:
        """
        Katılımcının tam ismini (Ad + Soyad) döndürür.
        Eğer 'Ad' ve 'Soyad' ayrı sütunlardaysa birleştirir.
        'None' / 'NaN' gibi hatalı formatları ve mükerrer soyisimleri temizler.
        """
        ad = ""
        soyad = ""
        
        name_keys = ["ad", "adı", "adi", "isim", "first name", "name"]
        surname_keys = ["soyad", "soyadı", "soyadi", "soyisim", "last name", "surname"]
        
        for k, v in self.fields.items():
            k_clean = k.strip().replace("İ", "i").replace("I", "ı").lower()
            if k_clean in name_keys and not ad:
                ad = str(v).strip()
            elif k_clean in surname_keys and not soyad:
                soyad = str(v).strip()
                
        # Eğer ayrı ayrı ad ve soyad bulamadıysak, tek bir "Ad Soyad" sütunu var mı diye bak
        if not ad and not soyad:
            full_name_keys = ["ad soyad", "ad soyadı", "adı soyadı", "ad soyad ",
                              "adi soyadi", "isim soyisim", "name surname", "müşteri ad soyad"]
            for key in full_name_keys:
                for k, v in self.fields.items():
                    k_clean = k.strip().replace("İ", "i").replace("I", "ı").lower()
                    if k_clean == key:
                        ad = str(v).strip()
                        break
                if ad:
                    break

        if ad.lower() in ["none", "nan"]: ad = ""
        if soyad.lower() in ["none", "nan"]: soyad = ""
        
        # Hançer Hançer gibi veya ad alanına ad+soyad yazılması durumlarında mükerreri engelle
        if soyad and ad.lower().endswith(soyad.lower()):
            return ad
            
        if ad and soyad:
            return f"{ad} {soyad}".strip()
        elif ad:
            return ad
        elif soyad:
            return soyad

        # Hiçbiri yoksa ilk dolu değeri döndür
        for k, v in self.fields.items():
            val = str(v).strip()
            if val and val.lower() not in ["none", "nan"] and not any(x in k.upper() for x in ["TC", "T.C", "ID", "NO", "NUMARA", "TELEFON", "TEL"]):
                return val

        # Son çare
        for v in self.fields.values():
            if v and str(v).strip() and str(v).strip().lower() not in ["none", "nan"]:
                return str(v).strip()

        return f"Katılımcı #{self.row_index}"

    @property
    def id(self) -> str:
        id_candidates = ["başvuru no", "başvuru numarası", "katılımcı id", "katılımcı no", "aday no", "üye no", "no", "id", "sıra no", "sıra"]
        for candidate in id_candidates:
            for k, v in self.fields.items():
                if k.strip().replace("İ", "i").replace("I", "ı").lower() == candidate and str(v).strip():
                    return str(v).strip()
        return str(self.row_index)

    @property
    def tc(self) -> str:
        for k, v in self.fields.items():
            if any(x in k.strip().replace("İ", "i").replace("I", "ı").lower() for x in ["tc", "t.c", "kimlik", "pasaport", "passport", "vatandas"]):
                if str(v).strip():
                    return self.mask_value(k, v)
        return ""

    @property
    def isim(self) -> str:
        name_keys = ["ad", "adı", "adi", "isim", "first name", "name"]
        for k in self.fields.keys():
            k_lower = k.strip().replace("İ", "i").replace("I", "ı").lower()
            if k_lower in name_keys:
                return str(self.fields[k]).strip()
        
        full_name = self.full_name
        if full_name:
            parts = full_name.split()
            if len(parts) > 1:
                return " ".join(parts[:-1])
            return full_name
        return ""

    @property
    def soyisim(self) -> str:
        surname_keys = ["soyad", "soyadı", "soyadi", "soyisim", "last name", "surname"]
        for k in self.fields.keys():
            k_lower = k.strip().replace("İ", "i").replace("I", "ı").lower()
            if k_lower in surname_keys:
                return str(self.fields[k]).strip()
                
        full_name = self.full_name
        if full_name:
            parts = full_name.split()
            if len(parts) > 1:
                return parts[-1]
        return ""

    @property
    def odul(self) -> str:
        odul_candidates = ["ödül", "odul", "kategori", "category", "prize", "award"]
        for candidate in odul_candidates:
            for k, v in self.fields.items():
                if k.strip().lower() == candidate.lower() and str(v).strip():
                    return str(v).strip()
        return ""

    def get_display_text(self) -> str:
        """
        Kura ekranı için İD - TC - Ad Soyad - Ödül formatı.
        Eğer ödül yoksa, metin sonuna eklenmez.
        """
        ad_soyad = self.full_name
        if not ad_soyad:
            ad_soyad = "N/A"
            
        tc_str = self.tc if self.tc else "TC Yok"
        final_prize = self.odul
        
        base_text = f"{self.id} - {tc_str} - {ad_soyad}"
        
        if final_prize and final_prize.strip():
            return f"{base_text} - {final_prize.strip()}"
        return base_text

    @property
    def display_text(self) -> str:
        return self.get_display_text()

    def display_full(self) -> str:
        """
        Ad Soyad ve yanında diğer ayırt edici bilgileri (ID/No ve maskelenmiş TC gibi) birleştirerek döndürür.
        Kura çekim ekranında katılımcıların puntosunu bozmayacak şekilde sınırlandırılmıştır.
        """
        raw_name = self.full_name
        name = Participant.mask_value("Ad Soyad", raw_name)

        name_keys = {
            "Ad Soyad", "Ad Soyadı", "Adı Soyadı", "Ad Soyad ", "ADI SOYADI", "İsim Soyisim", "Name Surname",
            "Ad", "Adı", "Adi", "İsim", "First Name", "Name",
            "Soyad", "Soyadı", "Soyadi", "Soyisim", "Last Name", "Surname"
        }
        yas_keys = {"Yaş", "Yas", "YAS", "YAŞ", "age", "AGE"}

        # 1. Katılımcı ID/No kolonunu belirle
        id_value = None
        id_key_used = None

        # Birebir eşleşen ID/No kolon isimlerini ara
        id_candidates = ["Başvuru No", "Başvuru Numarası", "Katılımcı ID", "Katılımcı No", "Aday No", "Üye No", "No", "ID", "Sıra No"]
        for candidate in id_candidates:
            for k in self.fields.keys():
                if k.strip().lower() == candidate.lower():
                    val = str(self.fields[k]).strip()
                    if val:
                        id_value = val
                        id_key_used = k
                        break
            if id_value:
                break

        # Bulamadıysak içinde ID/No/Numara/Başvuru geçen ama TC geçmeyen ilk alanı dene
        if not id_value:
            for k, v in self.fields.items():
                k_upper = k.replace("i", "İ").replace("ı", "I").upper()
                if any(x in k_upper for x in ["NO", "ID", "NUMARA", "BAŞVURU", "SIRA"]) and not any(x in k_upper for x in ["TC", "T.C"]):
                    val = str(v).strip()
                    if val:
                        id_value = val
                        id_key_used = k
                        break

        # Hiçbir ID kolonu yoksa extras'a sıra ekleme — temiz isim göster
        if not id_value:
            pass  # ID bilgisi olmadan devam et
        else:
            # ID başlığını kısalt
            id_label = id_key_used
            for rep in [" No", " Numarası", " ID", " Katılımcı", " Aday", " Üye"]:
                id_label = id_label.replace(rep, "").replace(rep.lower(), "")
            if id_label.upper() == "SIRA" or id_label.upper() == "SİRADEGERİ":
                id_label = "Sıra"
            else:
                id_label = "ID"

        extras = []
        if id_value:
            extras.append(f"{id_label}: {id_value}")

        # 2. TC Kimlik No alanını öncelikli olarak bul ve ikinci sıraya ekle
        tc_key_used = None
        for k, v in self.fields.items():
            k_lower = k.lower()
            if any(x in k_lower for x in ["tc", "t.c", "kimlik", "pasaport", "passport", "vatandas"]):
                v_str = str(v).strip()
                if v_str:
                    tc_key_used = k
                    tc_value_masked = Participant.mask_value(k, v)
                    extras.append(f"TC: {tc_value_masked}")
                    break

        # 3. Diğer alanları topla (Ad, Soyad, Yaş, ID ve TC hariç)
        for k, v in self.fields.items():
            if k in name_keys or k in yas_keys or k == id_key_used or k == tc_key_used:
                continue
            v_str = str(v).strip()
            if not v_str:
                continue

            k_short = str(k).replace(" Kimlik No", "").replace(" Kimlik Numarası", "").strip()
            v_masked = Participant.mask_value(k, v)
            if len(v_masked) > 15:
                v_masked = v_masked[:13] + ".."

            extras.append(f"{k_short}: {v_masked}")

        # En fazla 2 ek bilgi birleştirilir (Örn: ID: 5932 · TC: 1985*******)
        if extras:
            ext_str = " · ".join(extras[:2])
            return f"{name} ({ext_str})"
        return name

    def to_dict(self) -> dict:
        return {**self.fields}
