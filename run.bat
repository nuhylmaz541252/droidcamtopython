@echo off
echo ========================================
echo   Professional Person Counter
echo ========================================
echo.

echo Uygulama baslatiliyor...
echo.

python person_counter_super_fast.py

if %errorlevel% neq 0 (
    echo.
    echo HATA: Uygulama calistirilamadi!
    echo.
    echo Cozumler:
    echo 1. install.bat dosyasini calistirin
    echo 2. Python'un yuklu oldugundan emin olun
    echo 3. Gerekli paketlerin yuklu oldugundan emin olun
    echo.
    pause
    exit /b 1
)

echo.
echo Uygulama kapatildi.
pause

