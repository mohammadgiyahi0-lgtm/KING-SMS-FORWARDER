@echo off
setlocal
REM ساخت KingSMS.exe و نصب‌کننده‌ی KingSMS-Setup-<نسخه>.exe (نیاز: Python 3.10+؛ برای نصب‌کننده: Inno Setup 6)
REM اگر ISCC.exe در PATH نبود، مسیر آن را در متغیر ISCC بدهید:  set ISCC="C:\Program Files (x86)\Inno Setup 6\ISCC.exe"

for /f "delims=" %%v in ('python -c "from version import VERSION; print(VERSION)"') do set APPVER=%%v
if "%APPVER%"=="" goto :err
echo نسخه: %APPVER%

python -m pip install -r requirements.txt pyinstaller || goto :err
python test_i18n.py || goto :err
python test_pdu.py || goto :err
python test_token_logic.py || goto :err
python test_rtl_logic.py || goto :err
python test_support_links.py || goto :err
python test_branding.py || goto :err
python test_activation_logic.py || goto :err
pyinstaller --noconsole --onefile --icon king.ico --add-data "king.ico;." --add-data "logo.png;." --add-data "watermark.png;." --name KingSMS king_sms_client.py || goto :err
echo.
echo OK: dist\KingSMS.exe

if "%ISCC%"=="" set ISCC=ISCC.exe
%ISCC% /DAppVersion=%APPVER% installer.iss
if errorlevel 1 (
  echo نصب‌کننده ساخته نشد ^(Inno Setup نصب نیست؟^). فقط KingSMS.exe آماده است.
  exit /b 0
)
echo.
echo OK: dist\KingSMS-Setup-%APPVER%.exe
echo برای به‌روزرسانی خودکار، این مقدار را در داشبورد ^(تنظیمات^) بگذارید:
echo   latest_windows_version = %APPVER%
echo   windows_update_url     = آدرس https فایل نصب‌کننده
echo   windows_update_sha256  =
certutil -hashfile "dist\KingSMS-Setup-%APPVER%.exe" SHA256 | findstr /v ":"
exit /b 0

:err
echo ساخت ناموفق بود.
exit /b 1
