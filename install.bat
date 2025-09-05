@echo off
echo ========================================
echo   Professional Person Counter Kurulum
echo ========================================
echo.

echo Python versiyonu kontrol ediliyor...
python --version
if %errorlevel% neq 0 (
    echo HATA: Python yuklu degil! Lutfen Python 3.8+ yukleyin.
    echo https://www.python.org/downloads/ adresinden indirin
    pause
    exit /b 1
)

echo.
echo Gerekli kutuphaneler yukleniyor...
echo.

echo [1/4] OpenCV yukleniyor...
pip install opencv-python>=4.8.0
if %errorlevel% neq 0 (
    echo HATA: OpenCV yuklenemedi!
    pause
    exit /b 1
)

echo [2/4] Pillow yukleniyor...
pip install Pillow>=10.0.0
if %errorlevel% neq 0 (
    echo HATA: Pillow yuklenemedi!
    pause
    exit /b 1
)

echo [3/4] NumPy yukleniyor...
pip install numpy>=1.24.0
if %errorlevel% neq 0 (
    echo HATA: NumPy yuklenemedi!
    pause
    exit /b 1
)

echo [4/4] Tkinter kontrol ediliyor...
python -c "import tkinter; print('Tkinter OK')"
if %errorlevel% neq 0 (
    echo UYARI: Tkinter bulunamadi! GUI calismayabilir.
)

echo.
echo ========================================
echo   Kurulum Basarili!
echo ========================================
echo.
echo Uygulamayi baslatmak icin:
echo   python person_counter_super_fast.py
echo.
echo Ozellikler:
echo   - 50-70 FPS hiz
echo   - Hizli gecis algilama
echo   - Professional arayuz
echo   - Hafizada tutma sistemi
echo.
pause
