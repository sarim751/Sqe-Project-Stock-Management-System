# Phase 4.5 — Bidirectional Requirements Traceability Matrix (RTM)

**AUT**: Simpler Stock Management (`stock_manager` module)  
**Scope**: 12 Functional Requirements (`FR-01`..`FR-12`) across `WF-01` and `WF-02`

---

## 1. Bidirectional Traceability Matrix

| Req ID | Requirement Summary | Workflow | Business Rules | Risk IDs | Test Case IDs / Functions | Test Levels | Techniques | Exec Status | Defect IDs | Evidence Links |
|---|---|---|---|---|---|---|---|---|---|---|
| **FR-01** | Shop user requests stock transfer of active item with valid positive qty ≤ stock | WF-01 | BR-01, BR-02, BR-04 | R-01, R-02 | `test_create_and_amend_pending_transfer`, `createOrAmendTransfer__baseline_valid`, `test_uc01_main_request_valid_transfer`, `test_sec01_*` | Unit, API, E2E, Sec | White-Box, EP, 3-pt BVA, UC, RBAC | **PASS** | — | `evidence/unit/`, `evidence/api/`, `evidence/playwright/` |
| **FR-02** | Reject non-integer, ≤0, over-stock transfer quantities or nonexistent SKUs | WF-01 | BR-01 | R-01, R-04 | `test_non_positive_quantity_raises`, `test_exceeding_stock_raises`, `createOrAmendTransfer__transfer_quantity__*`, `test_uc01_exc1_*`, `test_usability_wf01_*` | Unit, API, E2E, Usability | White-Box, EP, 3-pt BVA, UC | **PASS** | — | `evidence/unit/`, `evidence/api/`, `evidence/accessibility/` |
| **FR-03** | Amend pending (`ordered=False`) transfer; reject amending submitted (`ordered=True`) transfer | WF-01 | BR-03 | R-03 | `test_amend_already_ordered_raises_lookup_error`, `test_st_full_happy_lifecycle_and_amend_rejection`, `test_uc01_alt1_*`, `test_uc02_exc2_*` | Unit, API, E2E | White-Box, State Transition, UC | **PASS** | — | `evidence/unit/`, `evidence/api/`, `evidence/playwright/` |
| **FR-04** | Submit all pending transfers (`ordered=False -> True`); reject empty submission | WF-01 | BR-02, BR-03 | R-03 | `test_submit_transfer_request_all_branches`, `test_st_no_transfer_disallowed_submit_and_cancel`, `test_uc02_main_*`, `test_uc02_alt1_*`, `test_uc02_exc1_*` | Unit, API, E2E | White-Box, State Transition, UC | **PASS** | — | `evidence/unit/`, `evidence/api/`, `evidence/playwright/` |
| **FR-05** | Warehouse maintenance mode (`edit_lock=True`) blocks shop transfers & submissions | WF-01 | BR-02 | R-02 | `test_d1_edit_lock_mcc_and_mcdc`, `test_dt_transfer_edit_lock_and_role`, `test_uc01_exc2_*`, `test_uc06_main_*` | Unit, API, E2E | MCC, MC/DC, Decision Table, UC | **PASS** | — | `evidence/unit/`, `evidence/api/`, `evidence/playwright/` |
| **FR-06** | Reject transfer requests for soft-deleted (`is_active=False`) warehouse items | WF-01 | BR-01, BR-05 | R-04 | `test_defect_def02_soft_deleted_item_must_not_be_transferable` | Integration | Black-Box, Cross-Workflow | **XFAIL (Defect Exposed)** | **DEF-02** | `evidence/integration/` |
| **FR-07** | Manager views ordered transfers & dispatches atomically (`Item.qty -= q`, `ShopItem.qty += q`, deletes `TransferItem`) | WF-02 | BR-01, BR-03, BR-04, BR-05 | R-01, R-05 | `test_edit_locked_allows_manager_dispatch`, `test_cross_workflow_request_submit_dispatch_and_readback`, `test_uc03_main_*`, `test_usability_wf02_*`, `test_dispatch_controlled_db_failure_rollback_and_recovery` | Unit, API, Int, E2E, Usability, Recovery | White-Box, State Transition, Cross-Workflow, Keyboard, Recovery | **PASS** | — | `evidence/unit/`, `evidence/integration/`, `evidence/playwright/`, `evidence/recovery/` |
| **FR-08** | Reject invalid/zero/negative/over-stock dispatch without altering warehouse or shop stock | WF-02 | BR-01, BR-05 | R-01, R-05 | `test_dispatch_concurrent_race_condition_zero_rows_updated`, `completeOrCancelTransfer__quantity__*`, `test_uc03_exc1_*`, `test_uc03_exc2_*` | Unit, API, Int, E2E | White-Box, EP, 3-pt BVA, UC | **PASS** | — | `evidence/unit/`, `evidence/api/`, `evidence/playwright/` |
| **FR-09** | Manager cancels any transfer; shop user cancels own pre-submit transfer; block cross-user IDOR & post-submit shop cancel | WF-02 | BR-03, BR-04 | R-02, R-03 | `test_d2_complete_transfer_auth_mcc_and_mcdc`, `test_st_pending_to_cancelled_and_repeated_cancel`, `test_uc04_*`, `test_sec05_*`, `test_defect_def03_*` | Unit, API, Int, E2E, Sec | MCC, MC/DC, State Transition, UC, RBAC | **PASS (IDOR/Cancel) / XFAIL (Post-submit API)** | **DEF-03** | `evidence/unit/`, `evidence/security/`, `evidence/integration/` |
| **FR-10** | Shop users prohibited from dispatching, toggling maintenance lock, or modifying warehouse items | WF-02 | BR-04 | R-02 | `test_d2_complete_transfer_auth_mcc_and_mcdc`, `test_sec01_*`, `test_sec03_*`, `test_sec06_*`, `test_uc06_alt2_*` | Unit, API, E2E, Sec | MCC, MC/DC, RBAC, UC | **PASS** | — | `evidence/unit/`, `evidence/security/`, `evidence/playwright/` |
| **FR-11** | Repeated/duplicate dispatch requests must be rejected without double-deducting warehouse stock | WF-02 | BR-03, BR-05 | R-01, R-03, R-05 | `test_defect_def01_repeated_dispatch_must_not_double_deduct` | Integration | State Transition, Idempotency | **XFAIL (Before Fix) / PASS (After Fix PR)** | **DEF-01** | `evidence/integration/` |
| **FR-12** | Manager item CRUD (create/update/soft-delete/reactivate, valid price/qty) & maintenance mode toggle | WF-01 & WF-02 | BR-01, BR-02, BR-04, BR-05 | R-02, R-04 | `test_item_shop_transfer_viewsets_and_excel_gates`, `createItem__*`, `setEditLockStatus__*`, `test_uc05_*`, `test_uc06_main_*` | Unit, API, E2E | White-Box, EP, 3-pt BVA, UC | **PASS** | **DEF-04**, **DEF-05** | `evidence/unit/`, `evidence/api/`, `evidence/playwright/` |

---

## 2. Requirements Coverage Summary

| Metric | Formula | Value |
|---|---|---|
| **Requirements with Designed Tests** | $12 / 12 \times 100$ | **100.0%** (12 of 12 FRs) |
| **Requirements with Executed Tests** | $12 / 12 \times 100$ | **100.0%** (12 of 12 FRs) |
| **Requirements Fully Passing on Upstream Baseline** | $9 / 12 \times 100$ | **75.0%** (9 of 12 FRs; FR-06, FR-09 API post-submit, FR-11 expose genuine upstream defects DEF-02, DEF-03, DEF-01) |
| **Requirements Passing After Documented Fix of DEF-01** | $10 / 12 \times 100$ | **83.3%** (FR-11 verified fixed; DEF-02 & DEF-03 logged as open upstream defects) |
