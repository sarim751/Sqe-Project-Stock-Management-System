# Phase 16 — Defect Management, Root Cause Analysis & Pareto Analysis

**AUT**: Simpler Stock Management (`v5.3.1-beta`, baseline commit `f22cf6beccf46cc110cac33a2b59a595ec23f037`)  
**Policy**: Every defect below is a **genuine defect** discovered through actual execution of our test suites against the upstream application. Zero defects were fabricated or inflated.

---

## 1. Defect Register

| Defect ID | Title | Severity | Priority | Category | Assoc. FR / Risk | Discovered By | Status | Owner | Triage Decision |
|---|---|---|---|---|---|---|---|---|---|
| **DEF-01** | Repeated `POST /api/complete-transfer/` (`cancel=false`) double-deducts warehouse stock when no `TransferItem` exists | **Critical** | P1 (Immediate) | Business Logic / State Integrity | FR-11 / R-01, R-03, R-05 | Integration (`test_defect_def01_*`) | **Fixed (via Documented Fix)** | Member 1 & 2 | Fix in documented PR |
| **DEF-02** | `POST /api/transfer/` allows transferring a soft-deleted (`is_active=False`) warehouse item | **High** | P2 (High) | Data Validation / Soft-Delete | FR-06 / R-04 | Integration (`test_defect_def02_*`) | **Open** | Member 2 | Log & defer to next sprint |
| **DEF-03** | `POST /api/complete-transfer/` (`cancel=true`) allows shop user to cancel an already-submitted (`ordered=True`) transfer via API, contradicting `README.md` and disabled UI button | **High** | P2 (High) | Authorization / State Machine | FR-09 / R-02, R-03 | Integration (`test_defect_def03_*`) | **Open** | Member 2 & 3 | Log & defer to next sprint |
| **DEF-04** | `GET /api/items/?ordering=<invalid>` raises unhandled Django `FieldError` (HTTP 500) instead of `400 Bad Request` | **Medium** | P3 (Medium) | Input Validation / Error Handling | FR-12 / R-04 | OpenAPI API (`listItems__query_ordering__enum_invalid`) | **Open** | Member 2 | Log & defer |
| **DEF-05** | Boolean flags (`cancel`, `edit_lock_status`) silently coerce `null`/non-boolean values instead of returning `400` | **Low** | P4 (Low) | Input Validation | FR-12 / R-04 | OpenAPI API (`completeOrCancelTransfer__cancel__*`) | **Open** | Member 2 | Accept/defer |
| **DEF-06** | `/accounts/login/` form inputs lack `id` attributes matching `<label for>`, missing `<main>` landmark, missing `<h1>`, and missing `<meta name="description">` (WCAG 2.1 A `label` critical violation) | **High** | P2 (High) | Accessibility / Usability | FR-01..FR-12 / R-06 | axe-core & Lighthouse (Phase 12) | **Fixed & Verified** | Member 3 | Fixed in `login.html` (A11y 84→100, 0 axe violations) |
| **DEF-07** | Dashboard (`/`) lacks `<main>` landmark, `<h1>` heading, unique landmark labels, and has CSS typo `var (--secondary-color)` (`templates/index.html:71,187`) | **Medium** | P3 (Medium) | Accessibility / Usability | FR-01, FR-07 / R-06 | axe-core & Lighthouse (Phase 12) | **Open** | Member 3 | Log for follow-up UI sprint |
| **DEF-08** | Unreachable dead defensive branch in `get_user()` (`stock_manager/views.py:248-251`) shadowed by DRF `DEFAULT_PERMISSION_CLASSES = [IsAuthenticated]` | **Low** | P4 (Low) | Maintainability / Dead Code | FR-10 / R-09 | White-Box Coverage (Phase 6) | **Open** | Member 1 | Document & defer |

*(Detailed reproduction steps, expected vs. actual results, and GitHub Issue-ready templates are stored in `.github/ISSUE_TEMPLATE/bug_report.md` and `docs/12-defect-management/github-issues-ready.md`.)*

---

## 2. Root Cause Analysis #1 — DEF-01 (Critical: Repeated Dispatch Double-Deducts Warehouse Stock)

### Problem Statement
When a Warehouse Manager invokes `POST /api/complete-transfer/` with `cancel=false` twice with the same payload (e.g., network retry, double-click, or stale browser tab), the second request returns `200 OK` and deducts `Item.quantity` a second time (50 → 45 → 40) while incrementing `ShopItem.quantity` twice (0 → 5 → 10), even though the `TransferItem` was already deleted by the first dispatch.

### Supporting Evidence
- Source: `stock_manager/views.py:348-362` (`transfer_to_shop`, `complete=True` branch).
- Automated Test: `tests/team/integration/test_cross_workflow.py::test_defect_def01_repeated_dispatch_must_not_double_deduct` (verified failing on baseline commit `f22cf6beccf46cc110cac33a2b59a595ec23f037`).

### Five Whys Analysis
1. **Why did warehouse stock drop from 45 to 40 on the second dispatch?**  
   Because `transfer_to_shop(..., complete=True)` executed the unconditional `Item.objects.filter(pk=item.pk, quantity__gte=transfer_quantity).update(...)` on the second request.
2. **Why did `transfer_to_shop` execute the update when no pending transfer existed?**  
   Because line 361 calls `TransferItem.objects.filter(item=item, shop_user=shop_user).delete()` *after* updating stock, and `.filter(...).delete()` silently deletes 0 rows without raising an error when no `TransferItem` exists.
3. **Why was there no precondition check verifying an `ordered=True` `TransferItem` exists before stock mutation?**  
   Because the function focused solely on guarding against negative stock (`quantity__gte=transfer_quantity`) rather than enforcing the `TransferItem` state machine (`Submitted -> Dispatched`).
4. **Why wasn't this caught by upstream development?**  
   Because upstream tests verified single happy-path dispatch and over-stock rejection, but lacked idempotency / repeated-request and state-transition negative tests (`NoTransfer -> Dispatched`).
5. **Why were idempotency and state-transition checks absent from the development workflow?**  
   Because no formal state transition model or cross-workflow integration test gate was required prior to merging changes.

### Fishbone (Ishikawa) Diagram — DEF-01

```mermaid
flowchart LR
    M1["Code / Design<br/>• filter().delete() ignores 0-row count<br/>• No TransferItem.ordered=True precondition"] --> DEF["DEF-01 (Critical)<br/>Duplicate Dispatch<br/>Double-Deducts Stock"]
    M2["Requirements / Spec<br/>• No explicit idempotency contract<br/>• State machine undocumented formally"] --> DEF
    M3["Testing Gap<br/>• No repeated-request API test<br/>• No NoTransfer->Dispatched negative test"] --> DEF
    M4["Process / CI<br/>• No state-transition test gate<br/>• No mutation operator for dispatch state"] --> DEF
```

### Corrective & Preventive Actions + Retest Plan
- **Corrective Action**: Inside `transaction.atomic()` in `transfer_to_shop(..., complete=True)`, verify and delete an existing `TransferItem(item=item, shop_user=shop_user, ordered=True)` (`deleted_count, _ = TransferItem.objects.filter(...).delete()`); if `deleted_count == 0`, raise `LookupError("No submitted transfer request found for this item and shop user.")` BEFORE modifying `Item` or `ShopItem`.
- **Preventive Action**: Enforce state-transition negative tests and repeated-request idempotency checks in `.github/workflows/sqe-ci.yml` on every pull request.
- **Retest Plan**: Remove `@pytest.mark.xfail` on `test_defect_def01_repeated_dispatch_must_not_double_deduct` and rerun full unit, API, integration, and Playwright suites.

---

## 3. Root Cause Analysis #2 — DEF-02 (High: Soft-Deleted Item Allowed in Stock Transfers)

### Problem Statement
A shop user calling `POST /api/transfer/` with the SKU of a soft-deleted warehouse item (`is_active=False`, e.g., `SKU-INACT-006`) receives `200 OK` and creates a `TransferItem`, even though the item is hidden from the active Warehouse Stock catalog (`Item.objects.filter(is_active=True)`).

### Supporting Evidence
- Source: `stock_manager/views.py:297` (`item = Item.objects.get(sku=sku)` without `is_active=True`).
- Automated Test: `tests/team/integration/test_cross_workflow.py::test_defect_def02_soft_deleted_item_must_not_be_transferable`.

### Five Whys Analysis
1. **Why was a discontinued item added to Transfers Pending?**  
   Because `transfer_item()` retrieved the `Item` using `Item.objects.get(sku=sku)` without filtering `is_active=True`.
2. **Why did `Item.objects.get()` return a deleted item?**  
   Because `ItemViewSet.destroy()` performs a soft delete (`item.is_active = False`) rather than removing the database row, while `Item.objects` uses Django's default manager (which returns both active and inactive rows).
3. **Why did `ItemViewSet.get_queryset()` hide inactive items while `transfer_item()` did not?**  
   Because `is_active=True` filtering was applied ad-hoc inside `ItemViewSet` instead of centrally via a custom model manager (`ActiveItemManager`) or shared lookup helper.
4. **Why wasn't this detected in UI manual testing?**  
   Because the browser UI only renders rows returned by `GET /api/items/` (which excludes inactive SKUs), hiding the bug from UI-only workflows until tested directly via API.
5. **Why did the codebase lack API-level soft-delete boundary tests?**  
   Because soft-delete invariants were not codified in a centralized data-integrity test checklist.

### Fishbone (Ishikawa) Diagram — DEF-02

```mermaid
flowchart LR
    C1["Architecture / ORM<br/>• Default Item.objects includes inactive rows<br/>• No shared ActiveItemManager"] --> DEF2["DEF-02 (High)<br/>Soft-Deleted Item<br/>Accepted in Transfer"]
    C2["Endpoint Implementation<br/>• views.py:297 omits is_active=True<br/>• Relies on UI hiding inactive rows"] --> DEF2
    C3["Testing Gap<br/>• UI-only testing hides inactive SKUs<br/>• Missing API negative test for is_active=False"] --> DEF2
    C4["Specification<br/>• Soft-delete lifecycle rule not stated in API docs"] --> DEF2
```

### Corrective & Preventive Actions + Retest Plan
- **Corrective Action**: Update `stock_manager/views.py:297` to `Item.objects.get(sku=sku, is_active=True)` so inactive items return `404 Not Found`.
- **Preventive Action**: Introduce `Item.active_objects` manager and add API negative checks for soft-deleted entities across all mutating endpoints.
- **Retest Plan**: Execute `test_defect_def02_soft_deleted_item_must_not_be_transferable` and confirm `404` + zero `TransferItem` rows created.

---

## 4. Pareto Analysis of Actual Defects (8 Genuine Defects)

| Rank | Defect Category | Count | % of Total | Cumulative % | Defect IDs |
|---:|---|---:|---:|---:|---|
| 1 | **Input & Data Validation** | 3 | 37.5% | **37.5%** | DEF-02, DEF-04, DEF-05 |
| 2 | **State Machine & Authorization Integrity** | 2 | 25.0% | **62.5%** | DEF-01, DEF-03 |
| 3 | **Accessibility & Usability (WCAG / HTML)** | 2 | 25.0% | **87.5%** | DEF-06, DEF-07 |
| 4 | **Maintainability / Dead Code** | 1 | 12.5% | **100.0%** | DEF-08 |
| **Total** | | **8** | **100.0%** | | |

**Interpretation**: **62.5%** (5 of 8) of all observed defects — and **100%** of Critical/High backend defects — stem from **Input/Data Validation** and **State Machine/Authorization Integrity** gaps where server-side API endpoints relied on UI restrictions rather than enforcing invariants directly on the backend. Including **Accessibility & Usability** accounts for **87.5%** (7 of 8) of all defects (classic Pareto 80/20 concentration).
