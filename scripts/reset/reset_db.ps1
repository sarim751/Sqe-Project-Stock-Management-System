# Reset SQLite database to clean deterministic synthetic state (Windows PowerShell)
$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $RepoRoot

if (Test-Path "db.sqlite3") {
    Remove-Item "db.sqlite3" -Force
}

.\.venv\Scripts\python.exe manage.py makemigrations stock_manager --noinput
.\.venv\Scripts\python.exe manage.py migrate --noinput
.\.venv\Scripts\python.exe scripts\seed\seed_data.py
Write-Host "Database reset and re-seeded."
