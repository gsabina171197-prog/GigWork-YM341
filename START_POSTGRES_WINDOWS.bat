@echo off
setlocal
set PY_PYTHON=3.12
cd /d "%~dp0"
where docker >nul 2>nul
if errorlevel 1 goto fail
where py >nul 2>nul
if errorlevel 1 goto fail
docker compose up -d --wait
if errorlevel 1 goto fail
docker compose exec -T postgres psql -U gigwork -d gigwork -v ON_ERROR_STOP=1 < db\runtime_schema.sql
if errorlevel 1 goto fail
if not defined GIGWORK_DATABASE_URL set "GIGWORK_DATABASE_URL=postgresql://gigwork:gigwork_local_demo@127.0.0.1:15432/gigwork"
set GIGWORK_SEED=1
set GIGWORK_DEMO=1
pushd backend
py -m pip install -r requirements.txt
if errorlevel 1 (popd & goto fail)
start "" cmd /c "timeout /t 4 /nobreak >nul & start http://localhost:8000/api/health"
py -m uvicorn app.main:app --host 127.0.0.1 --port 8000
popd
pause
exit /b 0
:fail
echo PostgreSQL baslatilamadi. Docker Desktop, Python ve 5432 portunu kontrol edin.
pause
exit /b 1
