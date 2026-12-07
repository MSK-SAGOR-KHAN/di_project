@echo off
setlocal enabledelayedexpansion

cd /d "%~dp0"

echo ============================================================
echo  AI-Based Halal Product Verification System - Auto Installer
echo ============================================================

echo [1/4] Creating Python virtual environment and installing packages...
if not exist ".venv" (
    python -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt

echo [2/4] Building Verified Halal Knowledge Base...
python -c "from knowledge_base.build_knowledge_base import build_knowledge_base; build_knowledge_base()"

where npm >nul 2>nul
if %errorlevel%==0 (
    echo [3/4] Installing Admin Dashboard and Mobile App dependencies...
    pushd admin_dashboard
    call npm install
    popd

    pushd mobile_app
    call npm install
    popd
) else (
    echo WARNING: npm was not found on PATH. Install Node.js 18+ for frontend apps.
)

echo [4/4] Starting FastAPI Backend and Admin Dashboard...
start "HalalVerify FastAPI Backend" cmd /k "call .venv\Scripts\activate.bat && uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload"

where npm >nul 2>nul
if %errorlevel%==0 (
    start "HalalVerify Admin Dashboard" cmd /k "cd /d admin_dashboard && npm run dev"
)

echo ============================================================
echo  Backend API ^& Swagger UI : http://localhost:8000/docs
echo  Admin Control Center     : http://localhost:5173
echo  Default Admin Login      : admin@halalverify.com / Admin@1234
echo  Default User Login       : user@halalverify.com / User@1234
echo ============================================================
pause
