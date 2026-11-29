# Start Simpler Stock Management locally (Windows PowerShell)
param([int]$Port = 8000)
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $RepoRoot
.\.venv\Scripts\python.exe manage.py runserver "127.0.0.1:$Port" --noreload
