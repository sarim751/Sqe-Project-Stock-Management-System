# Health check script for local Simpler Stock Management instance (Windows PowerShell)
param(
    [string]$BaseUrl = "http://127.0.0.1:8000"
)
$ErrorActionPreference = "Stop"

$loginResp = Invoke-WebRequest -Uri "$BaseUrl/accounts/login/" -UseBasicParsing -TimeoutSec 10
if ($loginResp.StatusCode -ne 200) {
    Write-Error "Login page health check failed with status $($loginResp.StatusCode)"
    exit 1
}

try {
    $apiResp = Invoke-WebRequest -Uri "$BaseUrl/auth/user/" -UseBasicParsing -TimeoutSec 10
    $apiStatus = $apiResp.StatusCode
} catch {
    $apiStatus = $_.Exception.Response.StatusCode.value__
}

if ($apiStatus -ne 401 -and $apiStatus -ne 403) {
    Write-Error "Expected unauthenticated /auth/user/ to return 401/403, got $apiStatus"
    exit 1
}

Write-Host "HEALTH OK: Login=200, /auth/user/ unauthenticated=$apiStatus"
exit 0
