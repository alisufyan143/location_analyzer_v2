# Production / staging smoke checks for Location Analyzer API (Windows).
# Usage:
#   .\scripts\smoke_prod.ps1
#   $env:BASE_URL="http://127.0.0.1:8000"; $env:PREDICT="1"; .\scripts\smoke_prod.ps1

param(
    [string]$BaseUrl = $(if ($env:BASE_URL) { $env:BASE_URL } else { "http://127.0.0.1:8000" }),
    [string]$Predict = $(if ($env:PREDICT) { $env:PREDICT } else { "0" }),
    [string]$Postcode = $(if ($env:POSTCODE) { $env:POSTCODE } else { "SW1A 1AA" }),
    [string]$BranchName = $(if ($env:BRANCH_NAME) { $env:BRANCH_NAME } else { "Smoke Test Branch" })
)

$ErrorActionPreference = "Stop"

Write-Host "==> Smoke: GET $BaseUrl/health"
$health = Invoke-RestMethod -Uri "$BaseUrl/health" -Method Get -TimeoutSec 15
$health | ConvertTo-Json -Compress | Write-Host

if (-not $health.status) {
    throw "/health missing status field"
}
if ($health.status -notin @("healthy", "degraded")) {
    throw "/health status is '$($health.status)' (expected healthy or degraded)"
}

if ($Predict -eq "1") {
    Write-Host "==> Smoke: POST $BaseUrl/predict (postcode=$Postcode)"
    $body = @{
        postcode    = $Postcode
        branch_name = $BranchName
    } | ConvertTo-Json
    $pred = Invoke-RestMethod -Uri "$BaseUrl/predict" -Method Post -Body $body `
        -ContentType "application/json" -TimeoutSec 180
    if (-not ($pred.PSObject.Properties.Name -contains "predicted_sales")) {
        throw "/predict missing predicted_sales"
    }
    Write-Host ("predicted_sales={0}" -f $pred.predicted_sales)
}

Write-Host "==> Smoke OK"
