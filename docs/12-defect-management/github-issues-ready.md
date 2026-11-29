# Phase 16.2 — GitHub Issues Ready for Team Repository

> [!NOTE]
> Per Rule 17 and Phase 16.2, issues must **NEVER** be posted to the public upstream repository without permission. These issue-ready records are prepared for creation in the authorized team repository (`https://github.com/sarim751/...`) once remote repository authorization is confirmed.

## Issue #1 — [DEF-01] Repeated `POST /api/complete-transfer/` Double-Deducts Warehouse Stock
- **Labels**: `severity:critical`, `priority:P1`, `category:state-integrity`, `status:fixed`
- **Owner**: Muhammad Sarim Saeed (24I-3069) & Abdullah Mohzar (24I-3124)
- **Associated**: FR-11, BR-03, BR-05, R-01, R-03, R-05
- **Repro**: 1) Shop1 requests 5 of `SKU-KB-001` (qty=50) and submits. 2) Manager sends `POST /api/complete-transfer/` (`cancel=false`, qty=5) -> `200 OK`, qty=45. 3) Manager sends identical `POST /api/complete-transfer/` again.
- **Expected**: `400`/`404`, `Item.quantity` remains 45, `ShopItem.quantity` remains 5.
- **Actual (Baseline)**: `200 OK`, `Item.quantity` drops to 40, `ShopItem.quantity` jumps to 10.
- **Evidence**: `tests/team/integration/test_cross_workflow.py::test_defect_def01_repeated_dispatch_must_not_double_deduct`

## Issue #2 — [DEF-02] Soft-Deleted Warehouse Item (`is_active=False`) Accepted by `POST /api/transfer/`
- **Labels**: `severity:high`, `priority:P2`, `category:data-validation`, `status:open`
- **Owner**: Abdullah Mohzar (24I-3124)
- **Associated**: FR-06, BR-01, BR-05, R-04
- **Repro**: Authenticated `sqe_shop1` sends `POST /api/transfer/` with `{"sku": "SKU-INACT-006", "transfer_quantity": 2}`.
- **Expected**: `400`/`404`; no `TransferItem` created.
- **Actual**: `200 OK`; `TransferItem` created for discontinued item.
- **Evidence**: `tests/team/integration/test_cross_workflow.py::test_defect_def02_soft_deleted_item_must_not_be_transferable`

## Issue #3 — [DEF-03] Shop User Can Cancel Already-Submitted (`ordered=True`) Transfer via API
- **Labels**: `severity:high`, `priority:P2`, `category:authorization`, `status:open`
- **Owner**: Abdullah Mohzar (24I-3124) & Taaha Urfan (24I-3083)
- **Associated**: FR-09, BR-03, BR-04, R-02, R-03
- **Repro**: Shop1 requests & submits `SKU-KB-001` (`ordered=True`), then calls `POST /api/complete-transfer/` with `{"sku": "SKU-KB-001", "quantity": 3, "shop_user_id": "sqe_shop1", "cancel": true}`.
- **Expected**: `400`/`403` (per `README.md` L55 and disabled UI button).
- **Actual**: `200 OK`; submitted `TransferItem` deleted.
- **Evidence**: `tests/team/integration/test_cross_workflow.py::test_defect_def03_shop_user_cannot_cancel_submitted_transfer`

## Issue #4 — [DEF-04] Invalid `ordering` Query Parameter Causes HTTP 500 `FieldError`
- **Labels**: `severity:medium`, `priority:P3`, `category:input-validation`, `status:open`
- **Owner**: Abdullah Mohzar (24I-3124)
- **Associated**: FR-12, R-04
- **Repro**: `GET /api/items/?ordering=__INVALID_ENUM_VALUE__`
- **Expected**: `400 Bad Request` with validation message.
- **Actual**: Unhandled Django `FieldError` (`500 Internal Server Error`).

## Issue #5 — [DEF-06] Login Screen Missing Input IDs for Labels, `<main>` Landmark, `<h1>`, and Meta Description
- **Labels**: `severity:high`, `priority:P2`, `category:accessibility`, `status:closed`
- **Owner**: Taaha Urfan (24I-3083)
- **Associated**: R-06
- **Resolution**: Fixed in `templates/registration/login.html`; Lighthouse Accessibility improved `84 -> 100`, SEO `90 -> 100`, axe-core violations `4 (7 nodes) -> 0 (0 nodes)`.
