# pip install faker pandas openpyxl
"""
Noter Kura Sistemi - QA/Stres Testi Mock Veri Üretim Betiği

Bu betik, Excel veri alma (Ingestion) katmanının performansını, hata toleransını
ve esnekliğini test etmek amacıyla farklı özelliklerde 3 ayrı Excel (.xlsx) dosyası oluşturur:
1. test_1_ideal.xlsx: Hatasız formatta en az 2.000 satırlık ideal kura katılım verisi.
2. test_2_eksik.xlsx: Kritik sütunların (TC / Başvuru No) eksik veya yanlış adlandırıldığı en az 500 satırlık veri.
3. test_3_kirli.xlsx: Bozuk sütun başlıkları, boş/NaN hücreler ve geçersiz veri formatları içeren en az 1.500 satırlık veri.

Kullanım:
    python create_mock_data.py
"""

import os
import sys
import random
import time
from pathlib import Path
from typing import Tuple

# Proje kök dizinini belirle
ROOT_DIR = Path(__file__).resolve().parent

# Gerekli kütüphaneleri kontrol et ve import et
try:
    import pandas as pd
except ImportError:
    print("Hata: 'pandas' kütüphanesi yüklü değil. Lütfen 'pip install pandas openpyxl' komutu ile yükleyin.")
    sys.exit(1)

# Faker kütüphanesi kontrolü
try:
    from faker import Faker
    has_faker = True
    fake = Faker('tr_TR')
except ImportError:
    has_faker = False
    print("Bilgi: 'faker' kütüphanesi bulunamadı. Yerel statik listeler üzerinden veri üretilecek.")
    print("Faker ile daha zengin ve gerçekçi veri üretmek için: pip install faker")

# Statik veri listeleri (Faker kurulu olmadığında veya yedek olarak kullanılmak üzere)
TURKISH_NAMES = [
    "Ahmet", "Mehmet", "Ali", "Mustafa", "Hüseyin", "Hasan", "İbrahim", "Halil", "Yusuf", "Ömer",
    "Murat", "Hakan", "Gökhan", "Serkan", "Volkan", "Bülent", "Can", "Burak", "Emre", "Kadir",
    "Ayşe", "Fatma", "Emine", "Hatice", "Zeynep", "Selin", "Merve", "Büşra", "Elif", "Gamze",
    "Yasemin", "Tuğba", "Demet", "Pınar", "Aslı", "Ece", "Gizem", "Dilek", "Esra", "Sude"
]

TURKISH_SURNAMES = [
    "Yılmaz", "Kaya", "Demir", "Çelik", "Şahin", "Yıldız", "Yıldırım", "Öztürk", "Aydın", "Özdemir",
    "Arslan", "Doğan", "Kılıç", "Aslan", "Çetin", "Kara", "Koç", "Kurt", "Şen", "Güler",
    "Ateş", "Eser", "Bulut", "Özkan", "Sarı", "Tekin", "Uçar", "Avcı", "Polat", "Güneş"
]

CITIES = [
    "İstanbul", "Ankara", "İzmir", "Bursa", "Antalya", "Adana", "Konya", "Şanlıurfa", "Gaziantep",
    "Kocaeli", "Mersin", "Diyarbakır", "Hatay", "Manisa", "Kayseri", "Samsun", "Balıkesir", "Kahramanmaraş",
    "Van", "Aydın", "Denizli", "Tekirdağ", "Sakarya", "Muğla", "Eskişehir", "Mardin", "Trabzon", "Ordu"
]

JOBS = [
    "Yazılım Mühendisi", "Öğretmen", "Doktor", "Avukat", "Mimar", "Grafik Tasarımcı", "İnşaat Mühendisi",
    "Hemşire", "Muhasebeci", "Eczacı", "Pazarlama Uzmanı", "Teknisyen", "Akademisyen", "Proje Yöneticisi"
]

def generate_tc_no() -> str:
    """
    Excel'in bilimsel gösterime (örn: 1.23E+10) çevirmesini önlemek amacıyla,
    ve 11 haneli standart TC kurallarına uygun formatta string üretir.
    İlk hane 0 olamaz.
    """
    first_digit = str(random.randint(1, 9))
    other_digits = "".join(str(random.randint(0, 9)) for _ in range(10))
    return first_digit + other_digits

def get_random_name() -> Tuple[str, str]:
    """İsim ve soyisim çifti üretir."""
    if has_faker:
        # Faker ünvanları (Dr., Prof. vb.) üretebilir, bunları temizleyelim
        full_name = fake.name()
        for prefix in ["Dr.", "Prof.", "Av.", "Ecz.", "Müh."]:
            full_name = full_name.replace(prefix, "")
        parts = full_name.strip().split()
        if len(parts) >= 2:
            return " ".join(parts[:-1]), parts[-1]
    return random.choice(TURKISH_NAMES), random.choice(TURKISH_SURNAMES)

def get_random_city() -> str:
    """Şehir ismi üretir."""
    return fake.city() if has_faker else random.choice(CITIES)

def get_random_job() -> str:
    """Meslek ismi üretir."""
    return fake.job() if has_faker else random.choice(JOBS)


def create_ideal_dataset(count: int) -> pd.DataFrame:
    """
    Senaryo 1: Kusursuz formatta, uygulamanın tam beklediği standart sütunlara sahip ideal veri seti.
    Sütunlar: Başvuru No, TC Kimlik No, Ad, Soyad, Şehir
    """
    rows = []
    for i in range(1, count + 1):
        ad, soyad = get_random_name()
        rows.append({
            "Başvuru No": f"BAS-{i:05d}",
            "TC Kimlik No": generate_tc_no(),
            "Ad": ad,
            "Soyad": soyad,
            "Şehir": get_random_city()
        })
    return pd.DataFrame(rows)


def create_missing_columns_dataset(count: int) -> pd.DataFrame:
    """
    Senaryo 2: Kritik sütunların (TC Kimlik No, Başvuru No) eksik veya farklı adlandırıldığı veri seti.
    Sütunlar: Sıra No, İsim, Meslek
    """
    rows = []
    for i in range(1, count + 1):
        ad, soyad = get_random_name()
        rows.append({
            "Sıra No": i,
            "İsim": f"{ad} {soyad}",
            "Meslek": get_random_job()
        })
    return pd.DataFrame(rows)


def create_dirty_dataset(count: int) -> pd.DataFrame:
    """
    Senaryo 3: Sütun isimlerinin bozuk olduğu (T.C., Adı_Soyadı, Tel), bolca NaN, Null, anlamsız veri
    ve ek gereksiz sütun barındıran kirli veri seti.
    """
    rows = []
    for i in range(1, count + 1):
        ad, soyad = get_random_name()
        tc = generate_tc_no()
        tel = f"05{random.randint(10, 99)}{random.randint(100, 999)}{random.randint(10, 99)}{random.randint(10, 99)}"
        
        # Kirli veri simülasyon oranları
        rand_val = random.random()
        
        # 1. T.C. sütunu kirletme (%15 bozuk veya boş)
        if rand_val < 0.05:
            tc_val = None        # Boş / NaN
        elif rand_val < 0.10:
            tc_val = ""          # Boş metin
        elif rand_val < 0.13:
            tc_val = "12345"     # Kısa/Geçersiz TC
        elif rand_val < 0.15:
            tc_val = "TC123456789" # Alfasayısal geçersiz TC
        else:
            tc_val = tc

        # 2. Adı_Soyadı sütunu kirletme (%10 bozuk veya boş)
        rand_val = random.random()
        if rand_val < 0.04:
            name_val = None
        elif rand_val < 0.08:
            name_val = ""
        elif rand_val < 0.10:
            name_val = "N/A"
        else:
            name_val = f"{ad} {soyad}"

        # 3. Tel sütunu kirletme (%15 bozuk veya boş)
        rand_val = random.random()
        if rand_val < 0.05:
            tel_val = None
        elif rand_val < 0.10:
            tel_val = ""
        elif rand_val < 0.15:
            tel_val = "--"
        else:
            tel_val = tel

        # 4. Gereksiz veya anlamsız sütun değerleri
        garbage_val = random.choice([
            "Gereksiz Veri", "Test", "123", "", None, "Silinecek", "N/A"
        ])

        rows.append({
            "T.C.": tc_val,
            "Adı_Soyadı": name_val,
            "Tel": tel_val,
            "Gereksiz_Sutun_1": garbage_val
        })
    return pd.DataFrame(rows)


def main():
    print("=" * 70)
    print("Noter Kura Sistemi - QA Stres/Hata/Esneklik Test Verisi Üretici")
    print("=" * 70)
    
    start_time = time.time()
    
    # Dosya yolları
    file_1_path = ROOT_DIR / "test_1_ideal.xlsx"
    file_2_path = ROOT_DIR / "test_2_eksik.xlsx"
    file_3_path = ROOT_DIR / "test_3_kirli.xlsx"

    # Senaryo 1: İdeal Veri
    print("Senaryo 1: İdeal veri seti üretiliyor (Hedef: en az 2000 satır)...")
    df_ideal = create_ideal_dataset(2200)
    
    # Excel'e yazdır
    df_ideal.to_excel(file_1_path, index=False)
    print(f"-> [OK] '{file_1_path.name}' başarıyla oluşturuldu. Satır sayısı: {len(df_ideal)}")

    # Senaryo 2: Eksik Sütunlu Veri
    print("\nSenaryo 2: Eksik/Farklı sütunlu hata test veri seti üretiliyor (Hedef: en az 500 satır)...")
    df_eksik = create_missing_columns_dataset(600)
    df_eksik.to_excel(file_2_path, index=False)
    print(f"-> [OK] '{file_2_path.name}' başarıyla oluşturuldu. Satır sayısı: {len(df_eksik)}")

    # Senaryo 3: Kirli/Karmaşık Veri
    print("\nSenaryo 3: Kirli ve karmaşık esneklik test veri seti üretiliyor (Hedef: en az 1500 satır)...")
    df_kirli = create_dirty_dataset(1700)
    df_kirli.to_excel(file_3_path, index=False)
    print(f"-> [OK] '{file_3_path.name}' başarıyla oluşturuldu. Satır sayısı: {len(df_kirli)}")

    elapsed_time = time.time() - start_time
    print("\n" + "=" * 70)
    print("Mock Veri Üretim İşlemi Tamamlandı!")
    print(f"Toplam Geçen Süre: {elapsed_time:.2f} saniye")
    print(f"Oluşturulan Dosyalar:")
    print(f"  1. {file_1_path} ({len(df_ideal)} satır)")
    print(f"  2. {file_2_path} ({len(df_eksik)} satır)")
    print(f"  3. {file_3_path} ({len(df_kirli)} satır)")
    print("=" * 70)


if __name__ == "__main__":
    main()
