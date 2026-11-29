# Phase 14 — Execute all 4 required Grafana k6 OSS performance runs (2x1 VU, 2x5 VUs, >=60s each)
$ErrorActionPreference = "Stop"
$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $RepoRoot

$K6Exe = "D:\sqe-tools\k6\k6-v0.54.0-windows-amd64\k6.exe"
if (-not (Test-Path $K6Exe)) {
    $K6Exe = "k6"
}

$OutDir = Join-Path $RepoRoot "evidence\performance"
New-Item -ItemType Directory -Path $OutDir -Force | Out-Null

$Runs = @(
    @{ Name = "workload_A_1vu_run1"; Vus = 1; Duration = "60s" },
    @{ Name = "workload_A_1vu_run2"; Vus = 1; Duration = "60s" },
    @{ Name = "workload_B_5vu_run1"; Vus = 5; Duration = "60s" },
    @{ Name = "workload_B_5vu_run2"; Vus = 5; Duration = "60s" }
)

foreach ($r in $Runs) {
    Write-Host "=== Resetting synthetic DB before $($r.Name) ==="
    .\.venv\Scripts\python.exe scripts\seed\seed_data.py
    $summaryPath = Join-Path $OutDir "$($r.Name)_summary.json"
    $logPath = Join-Path $OutDir "$($r.Name)_raw.txt"
    Write-Host "=== Running $($r.Name) (VUS=$($r.Vus), DURATION=$($r.Duration)) ==="
    & $K6Exe run `
        -e "BASE_URL=http://127.0.0.1:8000" `
        -e "VUS=$($r.Vus)" `
        -e "DURATION=$($r.Duration)" `
        --summary-export="$summaryPath" `
        performance\k6\stock_transfer_load.js 2>&1 | Tee-Object -FilePath $logPath
}
Write-Host "All 4 k6 performance runs completed."
