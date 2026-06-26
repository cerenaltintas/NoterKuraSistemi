"""
Korumalı dosyaları app/core/ klasörüne uygular.
Orijinaller app/core/_originals/ klasörüne yedeklenir.
"""
import shutil, os
from pathlib import Path

ROOT = Path(__file__).parent
CORE = ROOT / "app" / "core"
DIST = ROOT / "dist_obf"
BACKUP = CORE / "_originals"
RUNTIME_SRC = DIST / "pyarmor_runtime_000000"
RUNTIME_DST = ROOT / "pyarmor_runtime_000000"

FILES = ["lottery.py", "filter_engine.py", "logger.py", "archive.py"]

# 1. Yedek klasörü oluştur
BACKUP.mkdir(exist_ok=True)

# 2. Orijinalleri yedekle
for f in FILES:
    src = CORE / f
    if src.exists():
        shutil.copy2(src, BACKUP / f)
        print(f"Yedeklendi: {f}")

# 3. Korumalı dosyaları app/core/ içine kopyala
for f in FILES:
    src = DIST / f
    dst = CORE / f
    if src.exists():
        shutil.copy2(src, dst)
        print(f"Güncellendi: {f}")

# 4. Runtime klasörünü kopyala (uygulamanın yanında olmalı)
if RUNTIME_SRC.exists():
    if RUNTIME_DST.exists():
        shutil.rmtree(RUNTIME_DST)
    shutil.copytree(RUNTIME_SRC, RUNTIME_DST)
    print(f"Runtime kopyalandı: pyarmor_runtime_000000/")

print("\nKoruma uygulandı.")
print("NOT: Uygulamayı dağıtırken 'pyarmor_runtime_000000/' klasörünü exe ile birlikte gönder.")
print("Geri almak için: app/core/_originals/ klasöründeki dosyaları geri kopyala.")
