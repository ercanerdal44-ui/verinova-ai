@echo off
REM ============================================================
REM  NEBIM Patron Dashboard - Sync Agent Kurulum Scripti
REM  Yönetici olarak çalıştırın (Sağ tık > Yönetici olarak çalıştır)
REM ============================================================

echo.
echo  NEBIM Patron Dashboard Sync Agent Kurulumu
echo  ==========================================
echo.

REM Python kurulu mu kontrol et
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [HATA] Python bulunamadi!
    echo Python'u https://python.org adresinden indirip kurun.
    echo Kurulum sirasinda "Add Python to PATH" secenegini isaretleyin.
    pause
    exit /b 1
)

echo [OK] Python bulundu.

REM Gerekli paketleri kur
echo.
echo Gerekli paketler kuruluyor...
pip install pyodbc requests schedule --quiet
if %errorlevel% neq 0 (
    echo [HATA] Paket kurulumu basarisiz!
    pause
    exit /b 1
)
echo [OK] Paketler kuruldu.

REM Mevcut klasor yolunu al
set SCRIPT_DIR=%~dp0
set SCRIPT_PATH=%SCRIPT_DIR%sync.py

REM Windows Gorev Zamanlayici'ya ekle (her 15 dakikada bir)
echo.
echo Gorev Zamanlayici ayarlaniyor...
schtasks /create /tn "NEBIMPatronDashboardSync" ^
    /tr "python \"%SCRIPT_PATH%\"" ^
    /sc ONLOGON ^
    /ru SYSTEM ^
    /f >nul 2>&1

if %errorlevel% neq 0 (
    echo [UYARI] Gorev Zamanlayici eklenemedi, elle baslatin.
) else (
    echo [OK] Gorev Zamanlayici eklendi - Windows acilisinda otomatik baslar.
)

REM Hemen baslat
echo.
echo Sync agent baslatiliyor (test)...
cd /d "%SCRIPT_DIR%"
start /B python sync.py

echo.
echo ============================================================
echo  Kurulum tamamlandi!
echo.
echo  Sync agent artik her %SYNC_INTERVAL_DAKIKA% dakikada bir
echo  NEBIM verilerini buluta gonderiyor.
echo.
echo  Log dosyasi: %SCRIPT_DIR%sync.log
echo ============================================================
echo.
pause
