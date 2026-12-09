@echo off
chcp 65001 >nul
title TourPromo - mo trang nhan vien
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Lan dau chay: dang tao moi truong Python...
    python -m venv .venv || (echo Khong tim thay Python. Hay cai Python 3.12. & pause & exit /b 1)
)
set "DATABASE_URL=sqlite:///./dev.db"
echo Dang cap nhat thu vien, database va du lieu mau...
".venv\Scripts\python" -m pip install -q -r requirements-dev.txt
".venv\Scripts\alembic" upgrade head || (echo Loi khi cap nhat database. & pause & exit /b 1)
".venv\Scripts\python" -m app.seed

curl -s -o nul http://localhost:8100/health || start "TourPromo API (dong cua so nay de tat)" cmd /k ".venv\Scripts\python -m uvicorn app.main:app --reload --port 8100"

where npm >nul 2>nul || (echo Can cai Node.js de mo giao dien. Dang mo trang API... & start "" "http://localhost:8100/docs" & exit /b 0)
cd /d "%~dp0web"
if not exist "node_modules" call npm install --no-fund --no-audit
curl -s -o nul http://localhost:5174 || start "TourPromo Web (dong cua so nay de tat)" cmd /k "npm run dev"
for /l %%i in (1,1,30) do (
    curl -s -o nul http://localhost:5174 && goto open
    "%SystemRoot%\System32\timeout.exe" /t 1 /nobreak >nul
)
:open
start "" "http://localhost:5174"
