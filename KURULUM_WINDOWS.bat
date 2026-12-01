@echo off
setlocal
cd /d "%~dp0"
echo GigWork - Python bagimliliklari yukleniyor...
where py >nul 2>nul
if errorlevel 1 (
  echo HATA: Python 3.11+ bulunamadi. https://www.python.org/downloads/ adresinden yukleyin.
  pause
  exit /b 1
)
pushd backend
py -m pip install -r requirements-dev.txt
if errorlevel 1 (
  popd
  echo KURULUM BASARISIZ: Internet baglantisini ve Python surumunu kontrol edin.
  pause
  exit /b 1
)
echo.
echo Testler calistiriliyor...
py -m pytest -q
popd
echo.
echo Kurulum tamamlandi. START_GIGWORK_WINDOWS.bat dosyasini calistirin.
pause
