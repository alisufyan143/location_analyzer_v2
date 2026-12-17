# Snapshot the app PostgreSQL database into data/dumps/ for DVC.
# Usage:
#   conda activate location_analyzer_v3
#   $env:DATABASE_URL = "postgresql://user:pass@localhost:5432/location_analyzer"
#   .\scripts\db\dump_postgres.ps1
$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$Stamp = Get-Date -Format "yyyyMMdd"
$OutDir = Join-Path $Root "data\dumps"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$Out = Join-Path $OutDir "location_analyzer_$Stamp.dump"
if (-not $env:DATABASE_URL) { throw "DATABASE_URL is not set" }
pg_dump -Fc $env:DATABASE_URL -f $Out
Write-Host "Wrote $Out"
Write-Host "Next: dvc add data/dumps/location_analyzer_$Stamp.dump && dvc push"
