; نصب‌کننده‌ی KING SMS (Inno Setup 6). نسخه از بیرون می‌آید: ISCC /DAppVersion=2.3.0 installer.iss
; (build_exe.bat مقدار را از version.py می‌خواند.) خروجی: dist\KingSMS-Setup-<نسخه>.exe
; نام فایل خروجی باید با الگوی updater.py یکی باشد: KingSMS-Setup-{version}.exe
#ifndef AppVersion
  #error AppVersion تعریف نشده؛ از build_exe.bat استفاده کنید یا /DAppVersion=x.y.z بدهید.
#endif

[Setup]
; AppId را هرگز تغییر ندهید؛ به‌روزرسانی روی همین شناسه نصب قبلی را جایگزین می‌کند.
AppId={{6E1B0C52-4B7A-4E0F-9C1D-5A3F2B8D7C41}
AppName=KING SMS
AppVersion={#AppVersion}
AppPublisher=KING SMS
SetupIconFile=king.ico
UninstallDisplayIcon={app}\KingSMS.exe
DefaultDirName={autopf}\KingSMS
DefaultGroupName=KING SMS
OutputDir=dist
OutputBaseFilename=KingSMS-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
UninstallDisplayIcon={app}\KingSMS.exe
; هنگام به‌روزرسانی (/SILENT /CLOSEAPPLICATIONS) برنامه‌ی در حال اجرا بسته می‌شود
CloseApplications=yes
RestartApplications=no
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
Name: "autostart"; Description: "Start KING SMS when Windows starts"; Flags: unchecked

[Files]
Source: "dist\KingSMS.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\KING SMS"; Filename: "{app}\KingSMS.exe"
Name: "{group}\Uninstall KING SMS"; Filename: "{uninstallexe}"
Name: "{autodesktop}\KING SMS"; Filename: "{app}\KingSMS.exe"; Tasks: desktopicon

[Registry]
; اجرای خودکار (فقط کاربر جاری). برنامه خودش هم گزینه‌ی «اجرای خودکار» در تنظیمات دارد.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "KingSMS"; ValueData: """{app}\KingSMS.exe"""; Tasks: autostart; Flags: uninsdeletevalue

[Run]
; بعد از نصب (و بعد از به‌روزرسانی بی‌صدا) برنامه دوباره اجرا می‌شود. تنظیمات و صف در %APPDATA%\KingSMS می‌ماند.
Filename: "{app}\KingSMS.exe"; Description: "Launch KING SMS"; Flags: nowait postinstall

[UninstallDelete]
; عمداً چیزی از %APPDATA%\KingSMS پاک نمی‌شود: صف پیامک‌های ارسال‌نشده و توکن دستگاه آنجاست.
