#!/usr/bin/env bash
# Snapshot the app PostgreSQL database into data/dumps/ for DVC.
# Usage (Git Bash / WSL):
#   conda activate location_analyzer_v3
#   export DATABASE_URL=postgresql://user:pass@localhost:5432/location_analyzer
#   bash scripts/db/dump_postgres.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
STAMP="$(date +%Y%m%d)"
OUT="$ROOT/data/dumps/location_analyzer_${STAMP}.dump"
mkdir -p "$ROOT/data/dumps"
pg_dump -Fc "$DATABASE_URL" -f "$OUT"
echo "Wrote $OUT"
echo "Next: dvc add data/dumps/location_analyzer_${STAMP}.dump && dvc push"
