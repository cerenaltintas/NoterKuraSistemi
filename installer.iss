; ============================================================
;  Noter Kura Sistemi — Inno Setup Kurulum Script'i
;  Derlemek için: ISCC.exe installer.iss
; ============================================================

#define AppName      "Noter Kura Sistemi"
#define AppVersion   "2.0.0"
#define AppPublisher "Kura Yazılım"
#define AppExeName   "KuraUygulamasi.exe"
#define AppDir       "dist"

[Setup]
; Uygulama kimliği — her yeni sürümde değişmemeli
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
; URL ayarları (varsa eklenebilir)
; AppPublisherURL=https://www.example.com
; AppSupportURL=https://www.example.com
; AppUpdatesURL=https://www.example.com

; Kurulum dizini — varsayılan: C:\Program Files\Noter Kura Sistemi
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes

; Çıktı
OutputDir=installer_output
OutputBaseFilename=NoterKuraSistemiKurulum
SetupIconFile=assets\icon.ico

; Sıkıştırma
Compression=lzma2/ultra64
SolidCompression=yes
LZMAUseSeparateProcess=yes

; Windows gereksinimleri
MinVersion=10.0
ArchitecturesInstallIn64BitMode=x64compatible
ArchitecturesAllowed=x64compatible

; Yönetici yetkisi (Program Files'a kurmak için)
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog

; Kurulum sihirbazı görünümü
WizardStyle=modern
WizardResizable=no
ShowLanguageDialog=no

; Kaldırma
Uninstallable=yes
UninstallDisplayName={#AppName}
UninstallDisplayIcon={app}\{#AppExeName}
CreateUninstallRegKey=yes

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon";    Description: "Masaüstüne kısayol oluştur";    GroupDescription: "Ek görevler:"
Name: "startmenuicon";  Description: "Başlat menüsüne ekle";           GroupDescription: "Ek görevler:"

[Files]
; Ana çalıştırılabilir dosya
Source: "{#AppDir}\{#AppExeName}"; DestDir: "{app}"; Flags: ignoreversion
; HTML Doğrulama Aracı
Source: "dogrulama_araci.html"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
; Başlat menüsü
Name: "{group}\{#AppName}";           Filename: "{app}\{#AppExeName}"; Tasks: startmenuicon
Name: "{group}\Kura Doğrulama Aracı"; Filename: "{app}\dogrulama_araci.html"; Tasks: startmenuicon
Name: "{group}\{#AppName}'ı Kaldır"; Filename: "{uninstallexe}";       Tasks: startmenuicon

; Masaüstü kısayolu
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon
Name: "{autodesktop}\Kura Doğrulama Aracı"; Filename: "{app}\dogrulama_araci.html"; Tasks: desktopicon

[Run]
; Kurulum bittikten sonra uygulamayı başlat (opsiyonel)
Filename: "{app}\{#AppExeName}"; \
  Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; \
  Flags: nowait postinstall skipifsilent

[Dirs]
; data/ klasörünü önceden oluştur — uygulama veritabanı ve logları buraya yazar
Name: "{app}\data"; Permissions: users-full

[Messages]
; Türkçe özelleştirme
BeveledLabel=Noter Kura Sistemi v{#AppVersion}
