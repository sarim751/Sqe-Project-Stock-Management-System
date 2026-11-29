# Phase 9.1 — Use Case Specifications (6 Use Cases, 30 Flows)

**AUT**: Simpler Stock Management (`stock_manager` module)  
**Group Size**: 3 Members (2 Use Cases per member = 6 Use Cases; each with 1 Main + 2 Alternative + 2 Exception flows = 30 automated Playwright flows)

---

## Summary Ownership Table

| UC ID | Name | Workflow | Owner | Flows Automated | Playwright Test Class |
|---|---|---|---|---:|---|
| **UC-01** | Request & Amend Stock Transfer | WF-01 | Muhammad Sarim Saeed (24I-3069) | 5 | `TestUC01RequestAndAmendTransfer` |
| **UC-02** | Submit Pending Stock Transfer Request | WF-01 | Muhammad Sarim Saeed (24I-3069) | 5 | `TestUC02SubmitTransferRequest` |
| **UC-03** | Dispatch Submitted Stock Transfer | WF-02 | Abdullah Mohzar (24I-3124) | 5 | `TestUC03DispatchTransfer` |
| **UC-04** | Cancel Stock Transfer | WF-02 | Abdullah Mohzar (24I-3124) | 5 | `TestUC04CancelTransfer` |
| **UC-05** | Manage Warehouse Stock Catalog | WF-01/WF-02 | Taaha Urfan (24I-3083) | 5 | `TestUC05ManageWarehouseCatalog` |
| **UC-06** | Toggle Maintenance Mode & Verify Role Isolation | WF-01/WF-02 | Taaha Urfan (24I-3083) | 5 | `TestUC06MaintenanceModeAndRoleIsolation` |
| **Total** | | | | **30** | `tests/team/e2e/test_use_cases_playwright.py` |

---

## UC-01 — Request & Amend Stock Transfer
- **Description**: A shop user requests units of a warehouse item for transfer into their pending transfer basket and may amend the quantity prior to submission.
- **Primary Actor**: Shop User (`shop_users`) | **Secondary Actors**: Warehouse Manager (`managers`, maintenance lock)
- **Trigger**: Shop user enters a transfer quantity in the Warehouse Stock table and blurs the input.
- **Preconditions**: User authenticated in `shop_users`; `Admin.edit_lock = False`; target SKU active with `quantity > 0`.
- **Main Success Flow**: 1. Log in as `sqe_shop1`. 2. Locate `SKU-KB-001` (qty=50). 3. Enter `8` in Transfer Qnt and blur. 4. System calls `POST /api/transfer/` -> `200 OK` and displays `SKU-KB-001` (qty=8, `ordered=false`) in Transfers Pending.
- **Alternative Flow 1 (Amend Quantity)**: While `ordered=false`, enter `12` in Transfer Qnt and blur; Transfers Pending updates to qty=12.
- **Alternative Flow 2 (Search Then Request)**: Filter Warehouse Stock via `#searchBox1` ("Wireless Mouse"), then enter `4` for `SKU-MS-002`.
- **Exception Flow 1 (Over-Stock Quantity)**: Enter `51` (>50) -> alert displays `"Not enough stock to transfer"`; no `TransferItem` created.
- **Exception Flow 2 (Maintenance Mode Active)**: With `edit_lock=True`, maintenance banner is displayed and transfer input fields are disabled.
- **Success Postconditions**: `TransferItem(shop_user, item, quantity, ordered=False)` persisted; `Item.quantity` unchanged.
- **Failure Postconditions**: No `TransferItem` created or corrupted; `Item.quantity` unchanged.
- **Associated FRs / BRs / Risks**: FR-01, FR-02, FR-03, FR-05 | BR-01, BR-02, BR-03, BR-04 | R-01, R-02, R-03.

## UC-02 — Submit Pending Stock Transfer Request
- **Description**: A shop user submits all unsubmitted pending transfers to the warehouse manager for dispatch.
- **Primary Actor**: Shop User (`shop_users`) | **Secondary Actors**: Email notification service / Warehouse Manager
- **Trigger**: Shop user clicks **Send Transfer Request** (`#submitTransferRequest`).
- **Preconditions**: Authenticated `shop_users`; `edit_lock=False`; at least one `TransferItem(ordered=False)` exists for the user.
- **Main Success Flow**: 1. Log in as `sqe_shop1` with 1 pending item. 2. Click `#submitTransferRequest`. 3. Row transitions to `data-ordered="true"`, grey highlight applied, Cancel button disabled.
- **Alternative Flow 1 (Batch Submission)**: Submit 2 pending items simultaneously; both transition to `ordered=True`.
- **Alternative Flow 2 (Refresh Preserves State)**: Click `#refreshTransfersPending`; submitted item remains `data-ordered="true"`.
- **Exception Flow 1 (Empty Basket)**: Click `#submitTransferRequest` with 0 pending items -> alert `"There were no outstanding items to request!"`.
- **Exception Flow 2 (Amend After Submit)**: Attempt to enter a new transfer quantity for an already-submitted SKU -> alert `"This item has already been ordered..."`; quantity preserved.
- **Success Postconditions**: All user's pending `TransferItem` rows have `ordered=True`.
- **Failure Postconditions**: No state transition occurs; existing submitted quantities preserved.
- **Associated FRs / BRs / Risks**: FR-03, FR-04, FR-05 | BR-02, BR-03 | R-03.

## UC-03 — Dispatch Submitted Stock Transfer
- **Description**: A warehouse manager reviews ordered transfers and dispatches stock from warehouse to shop inventory.
- **Primary Actor**: Warehouse Manager (`managers`) | **Secondary Actors**: Shop User (`shop_users`, recipient of `ShopItem`)
- **Trigger**: Manager clicks **Dispatch** (`#dispatchButton-<SKU>`) on Transfers Pending.
- **Preconditions**: Authenticated `managers`; `TransferItem(ordered=True)` exists; `Item.quantity >= dispatch_qty`.
- **Main Success Flow**: 1. Log in as `sqe_manager`. 2. Click `#dispatchButton-SKU-KB-001` (qty=10). 3. Row removed from Transfers Pending; `Item.quantity` drops 50 -> 40; `ShopItem.quantity` becomes 10.
- **Alternative Flow 1 (Manager Adjusts Quantity)**: Manager edits `#quantity3-SKU-KB-001` to `7`, blurs, then clicks Dispatch -> warehouse becomes 43, shop becomes 7.
- **Alternative Flow 2 (Dispatch During Maintenance Mode)**: Manager enables maintenance lock (`edit_lock=True`) and still dispatches successfully (`BR-02` manager bypass).
- **Exception Flow 1 (Over-Stock Dispatch)**: Manager sets `#quantity3-SKU-KB-001` to `99` (>50) and clicks Dispatch -> alert `"Not enough stock to transfer"`; stock unchanged.
- **Exception Flow 2 (Zero Quantity Dispatch)**: Manager sets `#quantity3-SKU-KB-001` to `0` and clicks Dispatch -> alert `"Quantity must be a positive integer."`; stock unchanged.
- **Success Postconditions**: `TransferItem` deleted; `Item.quantity` decremented atomically; `ShopItem.quantity` incremented atomically.
- **Failure Postconditions**: `Item.quantity` and `ShopItem.quantity` unchanged.
- **Associated FRs / BRs / Risks**: FR-07, FR-08, FR-10, FR-11 | BR-01, BR-02, BR-03, BR-04, BR-05 | R-01, R-02, R-05.

## UC-04 — Cancel Stock Transfer
- **Description**: A shop user cancels an unsubmitted pending transfer, or a warehouse manager cancels any submitted transfer, without affecting warehouse or shop stock.
- **Primary Actor**: Shop User (`shop_users`) or Warehouse Manager (`managers`) | **Secondary Actors**: None
- **Trigger**: Actor clicks **Cancel** (`#deleteButton-<SKU>`).
- **Preconditions**: Authenticated actor; `TransferItem` exists.
- **Main Success Flow**: Shop user clicks Cancel on own unsubmitted transfer -> row removed; `TransferItem` deleted; `Item.quantity` remains 50.
- **Alternative Flow 1 (Manager Cancels Submitted Transfer)**: Manager clicks Cancel on shop1's `ordered=True` transfer -> row removed; stock unchanged.
- **Alternative Flow 2 (Re-Request After Cancel)**: After cancelling, shop user enters a new quantity (7) for the same SKU -> new `TransferItem(qty=7, ordered=False)` created.
- **Exception Flow 1 (Shop User Post-Submit Cancel Disabled)**: After submission (`ordered=True`), shop user's Cancel button is disabled in UI.
- **Exception Flow 2 (Cross-Shop Isolation)**: `sqe_shop2` logs in and cannot view or cancel `sqe_shop1`'s pending transfer.
- **Success Postconditions**: `TransferItem` deleted; warehouse & shop stock balances unchanged.
- **Failure Postconditions**: Protected `TransferItem` remains intact.
- **Associated FRs / BRs / Risks**: FR-09, FR-10 | BR-03, BR-04 | R-02, R-03.

## UC-05 — Manage Warehouse Stock Catalog
- **Description**: A warehouse manager adds, edits inline, or soft-deletes warehouse stock items that feed `WF-01` and `WF-02`.
- **Primary Actor**: Warehouse Manager (`managers`) | **Secondary Actors**: Shop Users (consume catalog)
- **Trigger**: Manager submits Add Item form, edits inline cell, or clicks Delete.
- **Preconditions**: Authenticated `managers`.
- **Main Success Flow**: Manager fills `#sku`, `#description`, `#retail_price`, `#quantity` and clicks `#addItem` -> item appears in `#itemTable1` and persists with `is_active=True`.
- **Alternative Flow 1 (Inline Quantity Update)**: Manager changes `SKU-KB-001` quantity to `65` and blurs -> persisted in DB.
- **Alternative Flow 2 (Soft Delete Item)**: Manager clicks Delete on `SKU-MS-002` -> removed from table; `is_active=False` in DB.
- **Exception Flow 1 (Invalid Retail Price)**: Manager enters `12.999` (3 decimal places) -> client/server validation alert; item not created.
- **Exception Flow 2 (Duplicate Active SKU)**: Manager submits existing active SKU `SKU-KB-001` -> alert `"Item with this SKU already exists."`.
- **Success Postconditions**: Catalog reflects create/update/soft-delete accurately.
- **Failure Postconditions**: Invalid or duplicate records rejected cleanly.
- **Associated FRs / BRs / Risks**: FR-06, FR-12 | BR-01, BR-04, BR-05 | R-02, R-04.

## UC-06 — Toggle Maintenance Mode & Verify Role Isolation
- **Description**: A warehouse manager toggles warehouse maintenance mode (`edit_lock`) to pause shop transfers, and the system enforces strict authentication and role-based UI isolation.
- **Primary Actor**: Warehouse Manager (`managers`) | **Secondary Actors**: Shop User (`shop_users`), Unauthenticated Visitor
- **Trigger**: Manager clicks `#updateModeSwitch`, or users authenticate/log out.
- **Preconditions**: Seeded accounts exist.
- **Main Success Flow**: Manager toggles `#updateModeSwitch` ON -> `.maintenanceMode` alert visible and `Admin.is_edit_locked() == True`; toggles OFF -> banner hidden and `edit_lock == False`.
- **Alternative Flow 1 (Shop User Observes Maintenance Mode)**: With `edit_lock=True`, shop user logs in and sees `.maintenanceMode` banner.
- **Alternative Flow 2 (Logout & Role Switch)**: Manager logs out via `#authLink`; shop user logs in -> `#addItemSection` hidden, `#submitTransferRequest` visible.
- **Exception Flow 1 (Invalid Login Credentials)**: Wrong password on `/accounts/login/` keeps user on login page.
- **Exception Flow 2 (Unauthenticated Access to `/`)**: Visiting `/` unauthenticated redirects to `/accounts/login/?next=/`.
- **Success Postconditions**: `Admin.edit_lock` matches toggle state; UI strictly matches active role.
- **Failure Postconditions**: Unauthenticated users never access dashboard or API data.
- **Associated FRs / BRs / Risks**: FR-05, FR-10, FR-12 | BR-02, BR-04 | R-02.
