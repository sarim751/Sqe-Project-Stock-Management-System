# Stop local Django runserver process on port 8000 (Windows PowerShell)
param([int]$Port = 8000)
$conns = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
foreach ($c in $conns) {
    Stop-Process -Id $c.OwningProcess -Force -ErrorAction SilentlyContinue
    Write-Host "Stopped process $($c.OwningProcess) listening on port $Port"
}
