/**
 * k6 baseline stub — Location Analyzer API
 *
 *   k6 run tests/load/k6_baseline.js
 *   k6 run -e BASE_URL=http://127.0.0.1:8000 -e ENABLE_PREDICT=0 tests/load/k6_baseline.js
 */
import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  vus: 5,
  duration: "30s",
  thresholds: {
    http_req_failed: ["rate<0.05"],
    http_req_duration: ["p(95)<2000"],
  },
};

const BASE_URL = __ENV.BASE_URL || "http://127.0.0.1:8000";
const ENABLE_PREDICT = (__ENV.ENABLE_PREDICT || "0") === "1";

export default function () {
  const health = http.get(`${BASE_URL}/health`);
  check(health, {
    "health status 200": (r) => r.status === 200,
    "health has status field": (r) => {
      try {
        return JSON.parse(r.body).status !== undefined;
      } catch (_) {
        return false;
      }
    },
  });

  if (ENABLE_PREDICT) {
    const payload = JSON.stringify({
      postcode: __ENV.POSTCODE || "SW1A 1AA",
      branch_name: "k6 baseline",
    });
    const pred = http.post(`${BASE_URL}/predict`, payload, {
      headers: { "Content-Type": "application/json" },
      timeout: "180s",
    });
    check(pred, {
      "predict status 200": (r) => r.status === 200,
    });
  }

  sleep(1);
}
