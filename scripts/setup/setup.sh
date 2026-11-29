#!/usr/bin/env bash
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements-sqe.txt

[ -f .env ] || cp .env.example .env
mkdir -p logs
touch logs/ssm_v5.log

.venv/bin/python manage.py makemigrations stock_manager --noinput
.venv/bin/python manage.py migrate --noinput
.venv/bin/python scripts/seed/seed_data.py
echo "Setup complete."
