@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo HATA: Python 3.11+ bulunamadi. Once KURULUM_WINDOWS.bat calistirin.
  pause
  exit /b 1
)
echo GigWork baslatiliyor: web arayuzu ve API ayni sunucuda (http://localhost:8000)
start "" cmd /c "timeout /t 4 /nobreak >nul & start http://localhost:8000"
set GIGWORK_DEMO=1
set GIGWORK_SEED=1
pushd backend
py -m uvicorn app.main:app --host 127.0.0.1 --port 8000
popd
pause
