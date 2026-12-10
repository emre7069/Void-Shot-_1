@echo off
title Void Shot - EXE olusturucu
cd /d "%~dp0"

echo [1/2] Gerekli araclar hazirlaniyor...
py -3.12 -m pip install -q pygame==2.6.1 numpy==2.1.3 pyinstaller==6.11.1
if errorlevel 1 goto hata

echo [2/2] EXE olusturuluyor (birkac dakika surebilir)...
py -3.12 -m PyInstaller --noconfirm --clean --onefile --windowed --name VoidShot ^
  --icon tasarim\icon.ico ^
  --add-data "tasarim\fonts;tasarim\fonts" ^
  --add-data "tasarim\icon.png;tasarim" ^
  --add-data "LISANS.txt;." ^
  main.py
if errorlevel 1 goto hata
copy /Y LISANS.txt dist\LISANS.txt >nul

echo.
echo Tamam! Oyun dosyasi: dist\VoidShot.exe
pause
exit /b 0

:hata
echo.
echo HATA: Yukaridaki mesaji okuyun, sonra tekrar deneyin.
pause
exit /b 1
