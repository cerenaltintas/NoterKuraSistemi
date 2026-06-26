"""
Test için örnek katılımcı Excel dosyası oluşturur.
Kullanım: python create_sample_excel.py
"""
import pandas as pd
import random

iller = ["İstanbul", "Ankara", "İzmir", "Bursa", "Antalya", "Adana", "Konya", "Mersin"]
isimler = ["Ali", "Ayşe", "Mehmet", "Fatma", "Ahmet", "Zeynep", "Mustafa", "Emine",
           "Hasan", "Hatice", "Hüseyin", "Meryem", "İbrahim", "Büşra", "Ömer", "Esra"]
soyisimler = ["Yılmaz", "Kaya", "Demir", "Çelik", "Şahin", "Doğan", "Arslan", "Öztürk",
              "Aydın", "Özdemir", "Aslan", "Çetin", "Koç", "Yıldız", "Güneş", "Polat"]

rows = []
for i in range(1, 101):
    ad = random.choice(isimler)
    soyad = random.choice(soyisimler)
    yas = random.randint(18, 65)
    il = random.choice(iller)
    tc = f"{random.randint(10000000000, 99999999999)}"
    rows.append({
        "TC Kimlik No": tc,
        "Ad Soyad": f"{ad} {soyad}",
        "Yaş": yas,
        "İl": il,
        "Başvuru No": f"BAS-{i:04d}",
    })

df = pd.DataFrame(rows)
df.to_excel("ornek_katilimcilar.xlsx", index=False)
print(f"OK: ornek_katilimcilar.xlsx olusturuldu ({len(rows)} katilimci)")
