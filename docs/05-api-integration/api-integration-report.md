# Phase 7 — Black-Box API & Cross-Workflow Integration Testing Report

**Owned By**: Member 2 — Abdullah Mohzar (24I-3124)  
**Framework**: `pytest 9.2.0` + Python `requests 2.34.2` against Django `live_server` (real HTTP over TCP)  
**Team Test Directories**: `tests/team/api/` and `tests/team/integration/`  
**Execution Command**:
```powershell
.\.venv\Scripts\pytest.exe -c pytest.team.ini tests/team/api tests/team/integration --junitxml=evidence/api/junit-api-integration.xml
```

---

## 1. Endpoint Inventory (Both Workflows)

| Method | Route | Auth / Role | Inputs (Body / Query) | Expected Status Codes | Persistent State Change |
|---|---|---|---|---|---|
| `GET` | `/api/items/` | Authenticated (`managers` / `shop_users`) | Query: `search`, `ordering`, `page`, `page_size` | `200`, `403` | Read-only (`Item` where `is_active=True`) |
| `POST` | `/api/items/` | `managers` | JSON: `sku`, `description`, `retail_price`, `quantity` | `201`, `200` (reactivate), `400`, `403` | Creates/reactivates `Item` |
| `PUT` | `/api/items/{sku}/` | `managers` | JSON: `sku` + fields | `200`, `400`, `403`, `404` | Updates `Item` |
| `DELETE` | `/api/items/{sku}/` | `managers` | Path: `sku` | `204`, `403`, `404` | Soft-deletes `Item` (`is_active=False`) |
| `GET` | `/api/shop_items/` | Authenticated | Query: `search`, `ordering`, `page` | `200`, `403` | Read-only (caller's `ShopItem`s) |
| `GET` | `/api/transfer_items/` | Authenticated | Query: `search`, `ordering`, `page` | `200`, `403` | Read-only (managers: all `ordered=True`; shop: own) |
| `POST` | `/api/transfer/` | `shop_users` (`edit_lock=False`) | JSON: `sku`, `transfer_quantity` | `200`, `400`, `403`, `404` | Creates/amends `TransferItem(ordered=False)` |
| `POST` | `/api/submit-transfer-request/` | Authenticated (`edit_lock=False`) | None | `200`, `400`, `403` | Sets user's `TransferItem.ordered = True` |
| `POST` | `/api/complete-transfer/` | `managers` (dispatch/cancel) or owning `shop_users` (cancel only) | JSON: `sku`, `quantity`, `shop_user_id`, `cancel` | `200`, `400`, `403`, `404` | Dispatch: `Item.qty -= q`, `ShopItem.qty += q`, deletes `TransferItem`. Cancel: deletes `TransferItem`. |
| `POST` | `/api/set_edit_lock_status/` | `managers` | JSON: `edit_lock_status` | `200`, `403` | Updates `Admin.edit_lock` |
| `GET` | `/api/get_edit_lock_status/` | Authenticated | None | `200`, `403` | Read-only (`Admin.edit_lock`) |

---

## 2. Actual Execution Results (Distinct Executable Test Cases)

| Suite File | Technique(s) | Distinct Cases | Passed | XFailed (Real Defects) | Failed |
|---|---|---:|---:|---:|---:|
| `tests/team/api/test_openapi_generated_api.py` | OpenAPI-driven EP & 3-pt BVA | 110 | 110 | 0 | 0 |
| `tests/team/api/test_decision_and_state_api.py` | Decision Table (4) + State Transition (3) | 7 | 7 | 0 | 0 |
| `tests/team/integration/test_cross_workflow.py` | Cross-Workflow WF-01↔WF-02 & Defect Exposure | 5 | 2 | 3 (`DEF-01`, `DEF-02`, `DEF-03`) | 0 |
| **Total API & Integration** | | **122** | **119** | **3** | **0** |

*(Each executable test case is counted exactly once within its test level.)*

---

## 3. API Coverage Summary (Numerator / Denominator)

| Coverage Metric | Numerator / Denominator | Percentage | Evidence |
|---|---:|---:|---|
| **Endpoint Coverage** (in-scope workflow endpoints) | 11 / 11 | **100.0%** | `tests/team/api/` + `tests/team/unit/` |
| **HTTP Method Coverage** (`GET`, `POST`, `PUT`, `DELETE`) | 4 / 4 | **100.0%** | `openapi/openapi.yaml` |
| **Input Parameter Coverage** (body + query fields) | 13 / 13 | **100.0%** | `test-data/generated/generated_test_cases.json` |
| **Equivalence Class Coverage** (valid + invalid EP) | 56 valid + 54 invalid (110 / 110) | **100.0%** | `test_openapi_generated_api.py` |
| **3-Point Boundary Coverage** (min-1/min/min+1, max-1/max/max+1) | 42 / 42 | **100.0%** | `test_openapi_generated_api.py` |
| **Expected Status-Code Coverage** (`200, 201, 204, 400, 403, 404`) | 6 / 6 | **100.0%** | `test_openapi_generated_api.py`, `test_decision_and_state_api.py` |
| **Business-Rule Coverage** (`BR-01`..`BR-05`) | 5 / 5 | **100.0%** | All suites |
| **Decision-Table Coverage** (`DT-BR02`, `D2` auth matrix) | 12 / 12 | **100.0%** | `test_decision_and_state_api.py`, `test_mcc_mcdc.py` |
| **State-Transition Coverage** (all allowed + ≥1 disallowed/state) | 15 / 15 | **100.0%** | `test_decision_and_state_api.py`, `test_cross_workflow.py` |
| **Cross-Workflow Coverage** (WF-01 write -> WF-02 read/update -> read-back) | 5 / 5 | **100.0%** | `test_cross_workflow.py` |

---

## 4. Discovered Endpoint Weaknesses & Genuine Upstream Defects

| Finding / Defect ID | Endpoint | Description & Root Cause | Severity | Linked Risk | Recommended Fix |
|---|---|---|---|---|---|
| **DEF-01** | `POST /api/complete-transfer/` | Repeated dispatch (`cancel=false`) deducts warehouse stock a second time even when no `TransferItem` exists because `transfer_to_shop` calls `TransferItem.objects.filter(...).delete()` without asserting an `ordered=True` row exists first. | **Critical** | R-01, R-03, R-05 | Inside `transaction.atomic()`, verify `TransferItem.objects.select_for_update().filter(item=item, shop_user=shop_user, ordered=True).exists()` before decrementing `Item.quantity`. |
| **DEF-02** | `POST /api/transfer/` | `Item.objects.get(sku=sku)` does not filter `is_active=True`, allowing shop users to request transfers of soft-deleted items. | **High** | R-04 | Change lookup to `Item.objects.get(sku=sku, is_active=True)`. |
| **DEF-03** | `POST /api/complete-transfer/` | When `cancel=true`, non-managers are not checked for `ordered=False`, allowing a shop user to cancel an already-submitted transfer via API despite UI disabling the button and `README.md` forbidding post-submit cancellation. | **High** | R-03 | Reject non-manager cancellation when `TransferItem.ordered is True` with `403 Forbidden`. |
| **DEF-04** | `GET /api/items/?ordering=...` | Passing an invalid `ordering` query parameter (not in allowlist) passes directly to `Lower(ordering)` and raises an unhandled Django `FieldError` (HTTP `500`). | **Medium** | R-04 | Validate `ordering` against an explicit allowlist (`sku`, `description`, `quantity`, `retail_price`) and return `400 Bad Request` on invalid values. |
| **DEF-05** | `POST /api/complete-transfer/` & `POST /api/set_edit_lock_status/` | Boolean flags (`cancel`, `edit_lock_status`) are not strictly validated as JSON booleans (`str(None).lower() == "true"` silently coerces `null`/integers to `False`). | **Low** | R-04 | Validate boolean fields strictly via DRF `BooleanField` serializer. |
