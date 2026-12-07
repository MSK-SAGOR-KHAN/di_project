#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

echo "============================================================"
echo " AI-Based Halal Product Verification System - Auto Installer"
echo "============================================================"

if command -v apt-get >/dev/null 2>&1; then
  echo "[1/5] Checking system dependencies (libzbar0)..."
  if ! dpkg -s libzbar0 >/dev/null 2>&1; then
    sudo apt-get update -y && sudo apt-get install -y libzbar0
  fi
elif command -v brew >/dev/null 2>&1; then
  echo "[1/5] Checking system dependencies via Homebrew (zbar)..."
  brew list zbar >/dev/null 2>&1 || brew install zbar
fi

echo "[2/5] Setting up Python virtual environment and installing requirements..."
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt

echo "[3/5] Initializing data directories and building Halal Knowledge Base..."
python -c "from knowledge_base.build_knowledge_base import build_knowledge_base; build_knowledge_base()"

if command -v npm >/dev/null 2>&1; then
  echo "[4/5] Installing Admin Dashboard dependencies..."
  (cd admin_dashboard && npm install)

  echo "[4/5] Installing Mobile App dependencies..."
  (cd mobile_app && npm install)
else
  echo "WARNING: npm not found. Install Node.js 18+ to run the React Admin Dashboard and Mobile App."
fi

echo "[5/5] Starting FastAPI Backend (port 8000) and Admin Dashboard (port 5173)..."
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

if command -v npm >/dev/null 2>&1; then
  (cd admin_dashboard && npm run dev) &
  DASHBOARD_PID=$!
fi

trap 'kill $BACKEND_PID ${DASHBOARD_PID:-} 2>/dev/null || true' EXIT

echo "============================================================"
echo " Backend API & Swagger UI : http://localhost:8000/docs"
echo " Admin Control Center     : http://localhost:5173"
echo " Default Admin Login      : admin@halalverify.com / Admin@1234"
echo " Default User Login       : user@halalverify.com / User@1234"
echo " Press Ctrl+C to stop all services."
echo "============================================================"

wait
