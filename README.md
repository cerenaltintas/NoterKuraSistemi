# Noter Kura Sistemi

Noter Kura Sistemi, çekilişleri ve kuraları **Provably Fair (Kanıtlanabilir Adalet)** altyapısıyla güvenli, şeffaf ve çevrimdışı olarak gerçekleştirmek için geliştirilmiş masaüstü bir Python uygulamasıdır. Özellikle yüksek katılımcılı kuralarda noter onayı gereken durumlar için idealdir.

## Özellikler
*   **Provably Fair Algoritması:** Tüm kuralar `HMAC-SHA512` şifrelemesiyle çekilir. Çekiliş başlamadan önce kura sonucunun değiştirilemeyeceği matematiksel olarak kanıtlanır.
*   **Gelişmiş Excel Entegrasyonu:** Katılımcıları `.xlsx` veya `.xls` formatında toplu içeri aktarır. Boş satırları, yanlış formatları ve mükerrer kayıtları (TC, Kimlik, ID vb.) otomatik süzer.
*   **Bağımsız Doğrulama Aracı:** Sistemin içindeki `dogrulama_araci.html` dosyası ile, kura sonrasında oluşturulan PDF raporundaki gizli şifreler (Server Seed & Client Seed) girilerek kuraların adilliği internet olmadan test edilebilir.
*   **Otomatik PDF Raporlama:** Çekiliş sonrasında Asil, Yedek ve Kazanamayan katılımcıları listeler ve detaylı kura özetini saniyeler içinde PDF'ye dönüştürür.
*   **Threaded Mimari:** Yüksek katılımcı sayılarında (100.000+ satır) dahi UI kitlenmeden çalışır.

## Kurulum ve Derleme
Bu projeyi geliştirmek veya sıfırdan derlemek isterseniz aşağıdaki adımları takip edin:

### Gereksinimler
- Python 3.10 veya üzeri
- Gerekli bağımlılıkları yüklemek için:
```bash
pip install -r requirements.txt
```

### PyInstaller ile Derleme
Proje `build.spec` dosyası kullanılarak tek bir çalıştırılabilir `.exe` haline getirilir.
```bash
pyinstaller build.spec
```
Bu komut, `dist/` klasörü içerisine `KuraUygulamasi.exe` dosyasını oluşturacaktır.

### Inno Setup (Kurulum Dosyası) Oluşturma
Başkalarının bilgisayarına yüklemek için bir kurulum dosyası hazırlamak isterseniz, [Inno Setup](https://jrsoftware.org/isinfo.php) kullanabilirsiniz:
1. `installer.iss` dosyasını Inno Setup programı ile açın.
2. Üst menüden `Compile` seçeneğine tıklayın.
3. Çıktı `installer_output/` klasörüne `NoterKuraSistemiKurulum.exe` olarak kaydedilecektir.

---

> [!CAUTION]
> ## YASAL SORUMLULUK REDDİ (DISCLAIMER OF LIABILITY)
> Bu yazılım tamamen **"olduğu gibi"** (as-is) ücretsiz bir açık kaynak araç olarak sunulmaktadır.
> 
> Geliştirici veya yazılımcı; uygulamanın kullanımından, üretilen çekiliş sonuçlarından, veri kayıplarından, teknik arızalardan, kuraya yönelik yapılabilecek itirazlardan veya bunlardan doğabilecek **doğrudan ya da dolaylı hiçbir maddi, manevi zarardan veya yasal süreçten kesinlikle sorumlu tutulamaz.**
>
> Yazılım şeffaflık sağlamak adına Provably Fair algoritmasını kullansa da, sürecin doğru, etik ve yasal kurallara uygun şekilde işletilmesi sorumluluğu tamamen kurayı düzenleyen şahıs veya kuruma aittir. **Bu yazılımı kullanan veya kaynak kodunu kopyalayan herkes bu şartları peşinen kabul etmiş sayılır.** Daha detaylı bilgi için [LICENSE](LICENSE) dosyasına bakabilirsiniz.
