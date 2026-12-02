#!/usr/bin/env bash
# GigWork – macOS / Linux başlatıcı: web arayüzü + API → http://localhost:8000
set -e
cd "$(dirname "$0")/backend"
if [ ! -d .venv ]; then
  python3 -m venv .venv
  . .venv/bin/activate
  pip install -r requirements-dev.txt
else
  . .venv/bin/activate
fi
export GIGWORK_DEMO=1 GIGWORK_SEED=1
exec uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
