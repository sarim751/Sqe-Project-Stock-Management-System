# Reproducible local setup script (Windows PowerShell)
$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $RepoRoot

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

.\.venv\Scripts\pip.exe install --upgrade pip
.\.venv\Scripts\pip.exe install -r requirements-sqe.txt

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example"
}

if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Path "logs" | Out-Null
}
if (-not (Test-Path "logs\ssm_v5.log")) {
    New-Item -ItemType File -Path "logs\ssm_v5.log" | Out-Null
}

.\.venv\Scripts\python.exe manage.py makemigrations stock_manager --noinput
.\.venv\Scripts\python.exe manage.py migrate --noinput
.\.venv\Scripts\python.exe scripts\seed\seed_data.py
Write-Host "Setup complete."
