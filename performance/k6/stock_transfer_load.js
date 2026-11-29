/**
 * Phase 14 — Reusable Grafana k6 OSS Performance Load Test Script.
 *
 * Target Operation (used by both WF-01 and WF-02):
 *   Authenticated Warehouse Stock Catalog Listing (GET /api/items/?page=1&page_size=25)
 *
 * Pre-Execution Targets (defined in docs/11-performance-recovery/performance-recovery.md):
 *   - p95 response time <= 500 ms
 *   - Unexpected failure rate < 1% (http_req_failed < 0.01)
 *
 * Usage:
 *   Workload A (1 VU, 60s steady-state):  k6 run -e VUS=1 -e DURATION=60s --summary-export=... performance/k6/stock_transfer_load.js
 *   Workload B (5 VUs, 60s steady-state): k6 run -e VUS=5 -e DURATION=60s --summary-export=... performance/k6/stock_transfer_load.js
 */
import http from 'k6/http';
import { check, sleep } from 'k6';

const BASE_URL = __ENV.BASE_URL || 'http://127.0.0.1:8000';
const VUS = parseInt(__ENV.VUS || '1', 10);
const DURATION = __ENV.DURATION || '60s';

export const options = {
  scenarios: {
    steady_state: {
      executor: 'constant-vus',
      vus: VUS,
      duration: DURATION,
    },
  },
  thresholds: {
    http_req_duration: ['p(95)<=500'],
    http_req_failed: ['rate<0.01'],
  },
};

export function setup() {
  const loginUrl = `${BASE_URL}/accounts/login/`;
  const rGet = http.get(loginUrl);
  const csrf = rGet.cookies.csrftoken ? rGet.cookies.csrftoken[0].value : '';
  const rPost = http.post(
    loginUrl,
    {
      username: 'sqe_shop1',
      password: 'SqeShop1#2026!',
      csrfmiddlewaretoken: csrf,
    },
    {
      headers: {
        Referer: loginUrl,
        Cookie: `csrftoken=${csrf}`,
      },
      redirects: 0,
    }
  );
  const sessionid = rPost.cookies.sessionid ? rPost.cookies.sessionid[0].value : '';
  const newCsrf = rPost.cookies.csrftoken ? rPost.cookies.csrftoken[0].value : csrf;
  return { cookieHeader: `sessionid=${sessionid}; csrftoken=${newCsrf}` };
}

export default function (data) {
  const res = http.get(`${BASE_URL}/api/items/?page=1&page_size=25`, {
    headers: { Cookie: data.cookieHeader },
  });
  check(res, {
    'status is 200': (r) => r.status === 200,
    'contains results array': (r) => r.body && r.body.includes('"results"'),
  });
  sleep(0.2);
}
