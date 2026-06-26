import pandas as pd
import numpy as np
import os

def generate_happy_path():
    data = {
        "ID": range(1, 51),
        "İsim": [f"İsim{i}" for i in range(1, 51)],
        "Soyisim": [f"Soyisim{i}" for i in range(1, 51)],
        "TC": [f"123456789{i:02d}" for i in range(1, 51)],
        "Ödül": ["Konut"] * 50,
        "Durum": ["Aktif"] * 50
    }
    df = pd.DataFrame(data)
    df.to_excel("test_happy_path.xlsx", index=False)
    print("Created test_happy_path.xlsx")

def generate_messy_data():
    data = {
        "TC": [f"123456789{i:02d}" if i % 5 != 0 else np.nan for i in range(1, 21)],
        "Soyisim": [f"Soyisim{i}" for i in range(1, 21)],
        "ID": range(1, 21),
        "Durum": ["Aktif"] * 20,
        "İsim": [f"  İsim {i}  " if i % 2 == 0 else f"İsım{i}çşğöü" for i in range(1, 21)],
        "Ödül": ["Araç"] * 20
    }
    df = pd.DataFrame(data)
    # Tamamen boş satırlar ekle
    empty_row = pd.DataFrame([[np.nan]*6], columns=df.columns)
    df = pd.concat([df.iloc[:5], empty_row, df.iloc[5:15], empty_row, df.iloc[15:]], ignore_index=True)
    
    df.to_csv("test_messy_data.csv", index=False, encoding='utf-8-sig')
    print("Created test_messy_data.csv")

def generate_malicious_injection():
    data = {
        "ID": range(1, 11),
        "İsim": ["=CMD|' /C calc'!A0", "+1+1", "-1-1", "@SUM(1+1)", "=1+1", "Normal İsim", "Normal İsim", "Normal İsim", "Normal İsim", "Normal İsim"],
        "Soyisim": ["Normal Soyisim", "=CMD|' /C calc'!A0", "+1+1", "-1-1", "@SUM(1+1)", "Normal Soyisim", "Normal Soyisim", "Normal Soyisim", "Normal Soyisim", "Normal Soyisim"],
        "TC": [f"987654321{i:02d}" for i in range(1, 11)],
        "Ödül": ["Konut"] * 10,
        "Durum": ["Aktif"] * 10
    }
    df = pd.DataFrame(data)
    df.to_excel("test_malicious_injection.xlsx", index=False)
    print("Created test_malicious_injection.xlsx")

if __name__ == "__main__":
    # Test klasörüne git ve dosyaları oraya oluştur
    output_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(output_dir)
    
    generate_happy_path()
    generate_messy_data()
    generate_malicious_injection()
    print("Tüm test verileri başarıyla oluşturuldu.")
