#!/usr/bin/env bash
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

rm -f db.sqlite3
.venv/bin/python manage.py makemigrations stock_manager --noinput
.venv/bin/python manage.py migrate --noinput
.venv/bin/python scripts/seed/seed_data.py
echo "Database reset and re-seeded."
