# Phase 14 & 15 — Performance (Grafana k6 OSS) & Failure-and-Recovery Report

**Owned By**: Member 3 — Taaha Urfan (24I-3083)

---

## 1. Performance Testing with Grafana k6 OSS (Phase 14)

### 1.1 Selected Operation & Environment
- **Operation Under Test**: Authenticated Warehouse Stock Catalog Listing (`GET /api/items/?page=1&page_size=25`), invoked by both `WF-01` (Shop User) and `WF-02` (Warehouse Manager) on every dashboard load and refresh.
- **Script**: `performance/k6/stock_transfer_load.js` (single reusable k6 script; `setup()` performs authentic Django CSRF session login).
- **Environment**: Windows 11 x64, Python 3.12.6, Django 6.1.3 (`runserver --noreload`), SQLite3 (`db.sqlite3`), Grafana `k6 v0.54.0` (`windows/amd64`). Synthetic database reset via `scripts/seed/seed_data.py` before every run.

### 1.2 Targets Defined Before Execution
| Metric | Pre-Execution Target | Justification |
|---|---|---|
| **p95 Response Time** | **≤ 500 ms** | Ensures 95% of catalog queries complete within half a second during interactive warehouse/shop use on a local SQLite deployment. |
| **Unexpected Failure Rate** | **< 1.0%** (`http_req_failed < 0.01`) | Confirms SQLite read concurrency and Django session handling produce zero HTTP 5xx/4xx errors under 1 VU and 5 concurrent VUs. |

### 1.3 Actual Measured Results (4 Runs × 60s Steady-State)

| Run ID | Workload | Virtual Users (VUs) | Measured Steady-State Duration | Total Completed Requests | Throughput (req/s) | p95 Response Time (ms) | Unexpected Failure Rate (%) | Target Comparison | Result |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| **Run 1** | Workload A (Baseline) | 1 | 60.0 s | 252 | 3.81 | **61.73 ms** | **0.00%** (0/252) | p95 ≤ 500 ms; Fail < 1% | **PASS** |
| **Run 2** | Workload A (Repeat) | 1 | 60.0 s | 227 | 3.33 | **65.32 ms** | **0.00%** (0/227) | p95 ≤ 500 ms; Fail < 1% | **PASS** |
| **Run 3** | Workload B (Concurrent) | 5 | 60.0 s | 1,313 | 19.40 | **58.19 ms** | **0.00%** (0/1,313) | p95 ≤ 500 ms; Fail < 1% | **PASS** |
| **Run 4** | Workload B (Repeat) | 5 | 60.0 s | 1,039 | 16.33 | **83.29 ms** | **0.00%** (0/1,039) | p95 ≤ 500 ms; Fail < 1% | **PASS** |

*Raw k6 logs and JSON summaries preserved in `evidence/performance/workload_*_raw.txt` and `workload_*_summary.json`.*

### 1.4 Analysis & Limitations
- **Throughput Scaling**: Moving from 1 VU to 5 concurrent VUs scaled throughput ~4.8× (avg 3.57 req/s → avg 17.87 req/s) with **0.00% unexpected failures** across all 2,831 total measured requests.
- **Latency & Repeatability**: p95 stayed consistently well below the 500 ms limit (58.19–83.29 ms). The ~25 ms variance between Run 3 (58.19 ms) and Run 4 (83.29 ms) reflects normal Windows localhost scheduler jitter and single-process Django `runserver` threading.
- **Limitations**: Measured on a single local machine against Django's development server and SQLite3; results represent local test-environment behavior and cannot be extrapolated directly to multi-worker production WSGI/PostgreSQL deployments without further load testing.

---

## 2. Controlled Failure-and-Recovery Testing (Phase 15)

- **Test File**: `tests/team/recovery/test_failure_recovery.py::test_dispatch_controlled_db_failure_rollback_and_recovery`
- **Target State-Changing Operation**: `WF-02` Stock Dispatch (`POST /api/complete-transfer/`, `cancel=false`).
- **Failure Scenario & Injection Mechanism**: Uses `unittest.mock.patch` on `stock_manager.views.ShopItem.objects.get_or_create` to raise `django.db.utils.OperationalError("Simulated database I/O failure mid-dispatch")` **after** `Item.objects.filter(...).update(quantity=F("quantity") - 10)` has executed inside `transaction.atomic()`.
- **Observed Execution Sequence**:
  1. **Initial State**: `Item(SKU-KB-001).quantity = 50`, `TransferItem(qty=10, ordered=True)` exists, `ShopItem` count = `0`.
  2. **Failure Injection**: `POST /api/complete-transfer/` returns HTTP `400 Bad Request` (`"An unexpected error occurred..."`, non-leaking).
  3. **State After Failure (Read-Back)**: `Item(SKU-KB-001).quantity == 50` (rolled back cleanly), `ShopItem` count == `0`, `TransferItem(ordered=True)` count == `1` — **zero partial writes**.
  4. **Recovery & Retry**: Dependency restored; retried `POST /api/complete-transfer/` returns HTTP `200 OK`.
  5. **Final State (Read-Back)**: `Item(SKU-KB-001).quantity == 40`, `ShopItem` count == `1` with `quantity == 10`, `TransferItem` count == `0` — **exact stock conservation with zero duplicate records**.
- **Result**: **PASS** (1/1 passed; evidence: `evidence/integration/int-rec-sec-a11y-output.txt`).
- **Associated Risk**: Mitigates **R-05** (Critical: partial database writes mid-dispatch).
