#!/usr/bin/env bash
# Production / staging smoke checks for Location Analyzer API.
# Usage:
#   BASE_URL=https://api.example.com ./scripts/smoke_prod.sh
#   PREDICT=1 POSTCODE="SW1A 1AA" ./scripts/smoke_prod.sh
set -euo pipefail

BASE_URL="${BASE_URL:-http://127.0.0.1:8000}"
PREDICT="${PREDICT:-0}"
POSTCODE="${POSTCODE:-SW1A 1AA}"
BRANCH_NAME="${BRANCH_NAME:-Smoke Test Branch}"

echo "==> Smoke: GET ${BASE_URL}/health"
HEALTH_JSON="$(curl -fsS --max-time 15 "${BASE_URL}/health")"
echo "${HEALTH_JSON}"

echo "${HEALTH_JSON}" | grep -q '"status"' || {
  echo "ERROR: /health missing status field" >&2
  exit 1
}
echo "${HEALTH_JSON}" | grep -Eq '"status"[[:space:]]*:[[:space:]]*"(healthy|degraded)"' || {
  echo "ERROR: /health status is not healthy/degraded (refusing unhealthy)" >&2
  exit 1
}

if [[ "${PREDICT}" == "1" ]]; then
  echo "==> Smoke: POST ${BASE_URL}/predict (postcode=${POSTCODE})"
  PREDICT_JSON="$(curl -fsS --max-time 180 \
    -H "Content-Type: application/json" \
    -d "{\"postcode\":\"${POSTCODE}\",\"branch_name\":\"${BRANCH_NAME}\"}" \
    "${BASE_URL}/predict")"
  echo "${PREDICT_JSON}" | head -c 500
  echo
  echo "${PREDICT_JSON}" | grep -q '"predicted_sales"' || {
    echo "ERROR: /predict missing predicted_sales" >&2
    exit 1
  }
fi

echo "==> Smoke OK"
