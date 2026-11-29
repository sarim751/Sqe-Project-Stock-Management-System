# Phase 3 — System Analysis and Test Scope

**Application Under Test (AUT)**: Simpler Stock Management (`v5.3.1-beta`)  
**Upstream URL**: https://github.com/ConsciousUniverse/simple-stock-management  
**License**: GPL-3.0 | **Baseline Commit**: `f22cf6beccf46cc110cac33a2b59a595ec23f037` (`sqe-upstream-baseline`)  
**Selected Module**: `stock_manager` (Warehouse & Shop Stock Transfer Management)  
**Test Basis**: Upstream `README.md` (lines 22–58, 100–106), `RELEASE_NOTES.md`, Django REST Framework API contract, and explicitly labeled engineering assumptions below.

---

## 1. Selected Related Workflows

### WF-01 — Request and Submit Stock Transfer (Shop User)

| Attribute | Details |
|---|---|
| **Workflow ID** | `WF-01` |
| **Name** | Request and Submit Stock Transfer |
| **Description** | An authenticated shop user selects an active warehouse item, enters a positive transfer quantity within available warehouse stock, optionally amends the pending quantity, and submits all pending transfer items as an official order to the warehouse manager. |
| **Actors** | Primary: Shop User (`shop_users` group). Secondary: Warehouse Manager (`managers` group, controls maintenance `edit_lock`). |
| **Starting Condition** | Warehouse maintenance mode is OFF (`Admin.edit_lock = False`), target `Item` exists with `is_active = True` and `quantity > 0`, and no `ordered = True` `TransferItem` exists for `(shop_user, item)`. |
| **Preconditions** | User is authenticated and belongs to `shop_users`. Warehouse has sufficient stock (`transfer_quantity <= item.quantity`). |
| **User Actions** | 1. Log in at `/accounts/login/`. 2. Locate target SKU in Warehouse Stock table (`GET /api/items/`). 3. Enter desired integer quantity and trigger transfer (`POST /api/transfer/`). 4. Optionally amend quantity while `ordered = False`. 5. Click **Send Transfer Request** (`POST /api/submit-transfer-request/`). |
| **Expected Outcome** | A `TransferItem` record is created/updated with `ordered = False`, then transitioned to `ordered = True`. Warehouse `Item.quantity` is NOT yet reduced until dispatch. The item is locked from further shop-user amendments and becomes visible on the Warehouse Manager's Transfers Pending panel. |
| **Postconditions** | `TransferItem(shop_user, item, quantity, ordered=True)` persisted in SQLite. Warehouse `Item.quantity` unchanged. `ShopItem.quantity` unchanged. |
| **Relevant API Endpoints** | `GET /api/items/`, `GET /api/transfer_items/`, `POST /api/transfer/`, `POST /api/submit-transfer-request/`, `GET /api/get_edit_lock_status/` |
| **Relevant UI Screens** | `/accounts/login/` (Login), `/` (Main Dashboard — Warehouse Stock panel & Transfers Pending panel) |
| **Relevant Source Functions** | `stock_manager/views.py`: `transfer_item`, `transfer_to_shop`, `submit_transfer_request`, `ItemViewSet`, `TransferItemViewSet`; `stock_manager/models.py`: `Admin.is_edit_locked`, `Item`, `TransferItem` |
| **Database Records Read** | `Admin` (`edit_lock`), `Item` (`sku`, `quantity`, `is_active`), `TransferItem` (`shop_user`, `item`, `ordered`), `auth_group` (`shop_users`) |
| **Database Records Modified** | `TransferItem` (created with `ordered=False`, quantity updated, then `ordered` set to `True`) |
| **Dependency on WF-02** | Produces the `ordered=True` `TransferItem` record that `WF-02` reads and either dispatches or cancels. |

### WF-02 — Dispatch or Cancel Pending Stock Transfer (Warehouse Manager / Shop User)

| Attribute | Details |
|---|---|
| **Workflow ID** | `WF-02` |
| **Name** | Dispatch or Cancel Pending Stock Transfer |
| **Description** | A warehouse manager reviews ordered transfer requests on the Transfers Pending panel and either dispatches stock (atomically deducting Warehouse `Item.quantity`, incrementing `ShopItem.quantity`, and removing `TransferItem`) or cancels the transfer (removing `TransferItem` without altering stock). A shop user may cancel only their own pending transfer. |
| **Actors** | Primary: Warehouse Manager (`managers` group). Secondary: Shop User (`shop_users` group — self-cancellation only). |
| **Starting Condition** | A `TransferItem` exists for `(shop_user, item)` (typically `ordered = True` for manager dispatch, or `ordered = False` for shop-user pre-submission cancellation). |
| **Preconditions** | User is authenticated. For dispatch (`cancel=false`), caller must belong to `managers`, `quantity` must be a positive integer `<= Item.quantity`. For cancellation (`cancel=true`), caller must be a `manager` OR the owning `shop_user`. |
| **User Actions** | 1. Log in as Manager (or Shop User for self-cancel). 2. View Transfers Pending panel (`GET /api/transfer_items/`). 3. Click **Dispatch** (`POST /api/complete-transfer/` with `cancel=false`) or **Cancel** (`POST /api/complete-transfer/` with `cancel=true`). |
| **Expected Outcome** | On dispatch: `Item.quantity` decreases by `quantity`, `ShopItem.quantity` increases by `quantity`, and `TransferItem` is deleted. On cancel: `TransferItem` is deleted, while `Item.quantity` and `ShopItem.quantity` remain unchanged. |
| **Postconditions** | `TransferItem` removed. On dispatch: `Item.quantity_new = Item.quantity_old - quantity` and `ShopItem.quantity_new = ShopItem.quantity_old + quantity`. On cancel or rejection: `Item.quantity` and `ShopItem.quantity` unchanged. |
| **Relevant API Endpoints** | `GET /api/transfer_items/`, `POST /api/complete-transfer/`, `GET /api/items/`, `GET /api/shop_items/`, `POST /api/set_edit_lock_status/` |
| **Relevant UI Screens** | `/accounts/login/` (Login), `/` (Main Dashboard — Transfers Pending panel, Warehouse Stock panel, Shop Stock panel) |
| **Relevant Source Functions** | `stock_manager/views.py`: `complete_transfer`, `transfer_to_shop`, `set_edit_lock_status`, `ShopItemViewSet`, `TransferItemViewSet`; `stock_manager/models.py`: `Item`, `ShopItem`, `TransferItem`, `Admin` |
| **Database Records Read** | `User`, `auth_group` (`managers`), `Admin` (`edit_lock`), `Item` (`sku`, `quantity`), `TransferItem` (`item`, `shop_user`, `ordered`), `ShopItem` |
| **Database Records Modified** | `Item.quantity` (decremented atomically on dispatch), `ShopItem.quantity` (created/incremented on dispatch), `TransferItem` (deleted on dispatch or cancel) |
| **Dependency on WF-01** | Consumes the `TransferItem` created and submitted by `WF-01`, and updates the shared `Item` warehouse balance that subsequent `WF-01` requests validate against. |

### Workflow Relationship Diagram (Shared Persistent Records)

```mermaid
flowchart LR
    subgraph WF1["WF-01: Request & Submit Transfer (shop_users)"]
        A["POST /api/transfer/<br/>Create/Amend Pending Transfer"] --> B["POST /api/submit-transfer-request/<br/>Set ordered=True"]
    end

    subgraph DB["Shared Persistent SQLite Records"]
        ITEM[("Item<br/>(Warehouse quantity)")]
        XFER[("TransferItem<br/>(quantity, ordered)")]
        SHOP[("ShopItem<br/>(Shop quantity)")]
    end

    subgraph WF2["WF-02: Dispatch or Cancel Transfer (managers / shop_users)"]
        C["POST /api/complete-transfer/<br/>cancel=false (Manager Dispatch)"]
        D["POST /api/complete-transfer/<br/>cancel=true (Manager or Own Shop Cancel)"]
    end

    ITEM -- "Read & check qty >= requested" --> A
    A -- "Write ordered=False" --> XFER
    B -- "Update ordered=True" --> XFER
    XFER -- "Read pending/ordered" --> C
    XFER -- "Read pending" --> D
    C -- "Atomic decrement Item.quantity" --> ITEM
    C -- "Atomic increment ShopItem.quantity" --> SHOP
    C -- "Delete TransferItem" --> XFER
    D -- "Delete TransferItem (no stock change)" --> XFER
```

---

## 2. Functional Requirements & Test Basis

All 12 functional requirements below are derived from `README.md` (authoritative upstream documentation) plus explicitly labeled engineering assumptions (`[ASSUMPTION]`) where documentation is silent on edge-case contracts.

| FR ID | Workflow | Description | Test Basis Reference | Acceptance Criteria | Priority | Business Rules | Risks |
|---|---|---|---|---|---|---|---|
| **FR-01** | WF-01 | Authenticated `shop_users` can request a stock transfer of an active warehouse item by specifying SKU and a positive integer quantity within available warehouse stock. | `README.md` L55 ("Transfer Items") | `POST /api/transfer/` returns `200 OK` and persists `TransferItem(ordered=False, quantity=q)`; warehouse `Item.quantity` remains unchanged. | High | BR-01, BR-02, BR-04 | R-01, R-02 |
| **FR-02** | WF-01 | Reject transfer requests with non-integer, zero, negative, or exceeding-stock quantities, or for non-existent SKUs. | `README.md` L55 + `[ASSUMPTION-01]` (cannot transfer ≤0 or > available warehouse stock) | Returns `400 Bad Request` (invalid/excess qty) or `404 Not Found` (missing SKU); no `TransferItem` created/modified. | High | BR-01 | R-01, R-04 |
| **FR-03** | WF-01 | Shop users can amend the quantity of an unsubmitted (`ordered=False`) pending transfer before submitting, but cannot amend an already submitted (`ordered=True`) transfer. | `README.md` L55 ("Quantities may be amended... prior to sending... after which it can no longer be amended") | Amending `ordered=False` returns `200 OK` and updates quantity; amending `ordered=True` returns `400 Bad Request` and preserves original quantity. | High | BR-03 | R-03 |
| **FR-04** | WF-01 | Shop users can submit all their unsubmitted (`ordered=False`) pending transfers via `POST /api/submit-transfer-request/`; empty submissions are rejected. | `README.md` L55 ("Clicking the 'Send Transfer Request' button submits the request") | With ≥1 `ordered=False` item: returns `200 OK` and sets `ordered=True`. With 0 items: returns `400 Bad Request`. | High | BR-02, BR-03 | R-03 |
| **FR-05** | WF-01 | Warehouse maintenance mode (`edit_lock=True`) blocks shop users from creating, amending, or submitting transfer requests. | `README.md` L50 ("during which transfers by shop users are paused") | `POST /api/transfer/` and `POST /api/submit-transfer-request/` return `403 Forbidden` when `edit_lock=True`; database unchanged. | High | BR-02 | R-02 |
| **FR-06** | WF-01 | Reject transfer requests for soft-deleted (`is_active=False`) warehouse items. | `README.md` L51 & `[ASSUMPTION-02]` (deleted items must not be transferable) | `POST /api/transfer/` for an inactive SKU should be rejected (`400`/`404`) and not create a `TransferItem`. *(Test reveals genuine upstream defect DEF-02.)* | Medium | BR-01, BR-05 | R-04 |
| **FR-07** | WF-02 | Authenticated `managers` can view all submitted (`ordered=True`) transfers and dispatch them via `POST /api/complete-transfer/` (`cancel=false`), atomically decrementing `Item.quantity`, incrementing `ShopItem.quantity`, and deleting `TransferItem`. | `README.md` L57 ("Warehouse inventory is only reduced - and shop inventory increased - after managers have clicked the 'Dispatch' button") | Returns `200 OK`; `Item.quantity` decreases by `q`; `ShopItem.quantity` increases by `q`; `TransferItem` deleted. | Critical | BR-01, BR-03, BR-04, BR-05 | R-01, R-05 |
| **FR-08** | WF-02 | Dispatch must reject non-integer, zero, negative, or exceeding-stock quantities without altering warehouse or shop balances. | `README.md` L57 + `[ASSUMPTION-03]` (warehouse stock must never become negative) | Returns `400 Bad Request`; `Item.quantity`, `ShopItem.quantity`, and `TransferItem` remain unchanged. | Critical | BR-01, BR-05 | R-01, R-05 |
| **FR-09** | WF-02 | Managers can cancel any pending/ordered transfer (`cancel=true`), and shop users can cancel only their own pre-submission pending transfers; cancellation deletes `TransferItem` without modifying stock balances. | `README.md` L55, L57 ("or the transfer cancelled prior to sending... Dispatched (or Cancelled) items are then removed") | Returns `200 OK`, deletes `TransferItem`, preserves `Item.quantity` and `ShopItem.quantity`. Cross-user cancel returns `403 Forbidden`. *(Post-submission shop cancel reveals genuine upstream defect DEF-03.)* | High | BR-03, BR-04 | R-02, R-03 |
| **FR-10** | WF-02 | Non-managers (shop users) are strictly prohibited from dispatching transfers (`cancel=false`), toggling maintenance mode, or modifying warehouse `Item` records. | `README.md` L50–51, L57 ("Managers can modify, dispatch, and cancel...") | Returns `403 Forbidden`; persistent records remain unchanged. | Critical | BR-04 | R-02 |
| **FR-11** | WF-02 | Repeated or duplicate dispatch requests for an already-dispatched or non-existent `TransferItem` must be rejected without double-deducting warehouse stock. | `[ASSUMPTION-04]` (Idempotency & state integrity: dispatch requires an existing `ordered=True` `TransferItem`) | Second identical `POST /api/complete-transfer/` should return `400`/`404` and NOT decrement `Item.quantity` again. *(Test reveals genuine major upstream defect DEF-01.)* | Critical | BR-03, BR-05 | R-01, R-03, R-05 |
| **FR-12** | WF-01 & WF-02 | Managers can create, update, soft-delete, and reactivate warehouse `Item` records (with non-negative integer quantity and valid 2-decimal-place `retail_price`), and toggle warehouse maintenance mode (`edit_lock`). | `README.md` L50–51 ("Add, Update & Delete Stock", "Toggle Warehouse Maintenance Mode") | Manager CRUD returns `200`/`201`/`204`; invalid price/quantity returns `400`; non-manager returns `403`. | Medium | BR-01, BR-02, BR-04, BR-05 | R-02, R-04 |

---

## 3. Business Rules

| BR ID | Category | Natural-Language Description | Source Location | Preconditions | Inputs | Expected Result / Boundaries / Boolean Conditions | Associated FRs |
|---|---|---|---|---|---|---|---|
| **BR-01** | **Numeric Boundary & Stock Limit** | Transfer and dispatch quantities must be strictly positive integers (`quantity >= 1`) and must not exceed current warehouse `Item.quantity` (`quantity <= item.quantity`). `Item.quantity` must be `>= 0` and `Item.retail_price` must be a non-negative decimal with at most 2 decimal places (`^\d+(\.\d{1,2})?$`). | `stock_manager/views.py` L282–295, L328–332, L447–458; `stock_manager/models.py` L57–83; `stock_manager/serializers.py` L16–25 | Valid authenticated user & existing `Item` | `transfer_quantity` / `quantity`, `item.quantity`, `retail_price` | **Boundaries**: `qty = 0` (reject), `qty = 1` (min valid), `qty = item.quantity` (max valid), `qty = item.quantity + 1` (reject); `retail_price = -0.01` (reject), `0.00` (min valid), `99999999.99` (max 10 digits, 2 dp). | FR-01, FR-02, FR-07, FR-08, FR-12 |
| **BR-02** | **Compound Boolean Decision (≥2 Conditions)** | Warehouse maintenance lock enforcement and role/action authorization decisions combine multiple Boolean conditions:<br>1. `transfer_to_shop`: `Admin.is_edit_locked() and not manager` (2 conditions: `C1 = edit_locked`, `C2 = manager`).<br>2. `complete_transfer`: `not is_manager` combined with `not cancel` and `shop_user != request.user` (3 conditions: `C1 = is_manager`, `C2 = cancel`, `C3 = is_own_user`).<br>3. `export_data_excel`: `not (is_manager or is_shop_user)` (2 conditions). | `stock_manager/views.py` L319–322, L429–443, L505–512 | Authenticated user | `edit_lock` (bool), `manager` (bool), `cancel` (bool), `shop_user == request.user` (bool) | Blocked when `edit_lock=True AND manager=False`; managers bypass `edit_lock` to complete/cancel transfers. Non-managers blocked on dispatch (`is_manager=False AND cancel=False`) and on cancelling another user's transfer (`is_manager=False AND cancel=True AND shop_user != request.user`). | FR-01, FR-04, FR-05, FR-09, FR-10, FR-12 |
| **BR-03** | **State Transition Rule** | A `TransferItem` follows a strict lifecycle: `None -> Pending (ordered=False) -> Submitted (ordered=True) -> Dispatched (deleted)` or `Cancelled (deleted)`. Amending quantity is allowed only in `Pending` (`ordered=False`); attempting to amend an `ordered=True` item raises `LookupError`. Submitting requires at least one `ordered=False` item. | `stock_manager/views.py` L333–342, L370–394, L323–326, L343–362 | Existing `Item` and `shop_user` | Current `TransferItem.ordered` state & action (`transfer`, `submit`, `dispatch`, `cancel`) | Allowed: `None->Pending`, `Pending->Pending` (amend), `Pending->Submitted`, `Pending->Cancelled`, `Submitted->Dispatched`, `Submitted->Cancelled`. Disallowed: `Submitted->Pending` (amend raises `LookupError`), `None->Submitted` (400), `Dispatched/None->Dispatched` (duplicate dispatch — DEF-01). | FR-03, FR-04, FR-07, FR-09, FR-11 |
| **BR-04** | **Role-Based Authorization & IDOR Control** | Operations are segregated between `managers` and `shop_users`: only `shop_users` can invoke `/api/transfer/`; only `managers` can create/update/soft-delete `Item`, set `edit_lock`, or dispatch transfers; non-managers cancelling via `/api/complete-transfer/` may only target `shop_user == request.user`. | `stock_manager/views.py` L91–133, L216–220, L275–279, L429–443 | Authenticated user with group membership | `request.user.groups`, `shop_user_id`, `cancel` | Unauthorized role or cross-user target returns `403 Forbidden` with zero database mutations. | FR-01, FR-07, FR-09, FR-10, FR-12 |
| **BR-05** | **Atomic Stock Conservation & Soft-Delete Integrity** | Dispatch executes inside `transaction.atomic()` using a conditional `UPDATE` (`Item.objects.filter(pk=item.pk, quantity__gte=transfer_quantity).update(quantity=F('quantity') - transfer_quantity)`), ensuring total stock conservation (`warehouse_before + shop_before == warehouse_after + shop_after`) and preventing negative stock or partial writes on failure. Deleting an `Item` sets `is_active=False` (soft delete). | `stock_manager/views.py` L125–133, L348–362 | Valid dispatch call | `item`, `shop_user`, `transfer_quantity` | If `rows == 0`, raises `ValueError("Not enough stock to transfer")` and rolls back transaction; if any DB failure occurs mid-dispatch, entire transaction rolls back cleanly. | FR-06, FR-07, FR-08, FR-11, FR-12 |

---

## 4. User Roles and Permission Matrix

| Operation / Endpoint | Unauthenticated | Shop User (`shop_users`) | Warehouse Manager (`managers`) |
|---|:---:|:---:|:---:|
| View Login Page (`GET /accounts/login/`) | Allowed (200) | Allowed (200) | Allowed (200) |
| View Dashboard (`GET /`) | Denied (302 -> Login) | Allowed (200) | Allowed (200) |
| Read Active Warehouse Items (`GET /api/items/`) | Denied (403) | Allowed (200) | Allowed (200) |
| Create / Update / Soft-Delete Item (`POST/PUT/DELETE /api/items/`) | Denied (403) | **Denied (403)** | **Allowed (201/200/204)** |
| Read Own Shop Stock (`GET /api/shop_items/`) | Denied (403) | Allowed (own only) | Allowed (own only) |
| Read Transfers Pending (`GET /api/transfer_items/`) | Denied (403) | Allowed (own only) | Allowed (all `ordered=True`) |
| Request / Amend Transfer (`POST /api/transfer/`) | Denied (403) | **Allowed (200)** *(if not edit-locked)* | **Denied (403)** *(unless also in `shop_users`)* |
| Submit Transfer Request (`POST /api/submit-transfer-request/`) | Denied (403) | **Allowed (200)** *(if not edit-locked & ≥1 pending)* | Allowed only if own pending exist *(DEF-04: no group check)* |
| Dispatch Transfer (`POST /api/complete-transfer/`, `cancel=false`) | Denied (403) | **Denied (403)** | **Allowed (200)** |
| Cancel Own Transfer (`POST /api/complete-transfer/`, `cancel=true`) | Denied (403) | **Allowed (200)** *(own only)* | **Allowed (200)** |
| Cancel Another Shop User's Transfer (`cancel=true`) | Denied (403) | **Denied (403 — IDOR guard)** | **Allowed (200)** |
| Toggle Maintenance Mode (`POST /api/set_edit_lock_status/`) | Denied (403) | **Denied (403)** | **Allowed (200)** |
| Read Maintenance Mode (`GET /api/get_edit_lock_status/`) | Denied (403) | Allowed (200) | Allowed (200) |

---

## 5. State Model for Shared Entity (`TransferItem`)

### State Transition Diagram

```mermaid
stateDiagram-v2
    [*] --> NoTransfer : Initial State (no row for shop_user + item)
    NoTransfer --> Pending : POST /api/transfer/ (valid qty, edit_lock=False, shop_user)
    Pending --> Pending : POST /api/transfer/ (amend qty, edit_lock=False)
    Pending --> Submitted : POST /api/submit-transfer-request/ (ordered=False -> True)
    Pending --> Cancelled : POST /api/complete-transfer/ (cancel=true, owner or manager)
    Submitted --> Dispatched : POST /api/complete-transfer/ (cancel=false, manager, qty<=stock)
    Submitted --> Cancelled : POST /api/complete-transfer/ (cancel=true, manager)
    Dispatched --> [*] : Terminal (TransferItem deleted; Item.qty -= q; ShopItem.qty += q)
    Cancelled --> [*] : Terminal (TransferItem deleted; stock balances unchanged)
```

### State Transition Table

| Current State | Event / Trigger | Guard Conditions | Next State | Allowed? | Expected Result & Persistent Effect |
|---|---|---|---|---|---|
| `NoTransfer` | `POST /api/transfer/` | `shop_user`, `edit_lock=False`, `1 <= qty <= item.qty`, `item.is_active=True` | `Pending (ordered=False)` | **Allowed** | `200 OK`; `TransferItem` created (`ordered=False`). |
| `NoTransfer` | `POST /api/submit-transfer-request/` | No `ordered=False` rows for user | `NoTransfer` | **Disallowed** | `400 Bad Request` ("no outstanding items"). |
| `NoTransfer` | `POST /api/complete-transfer/` (`cancel=true`) | No `TransferItem` exists | `NoTransfer` | **Disallowed** | `400 Bad Request`; no DB change. |
| `NoTransfer` | `POST /api/complete-transfer/` (`cancel=false`) | No `TransferItem` exists | `NoTransfer` | **Disallowed** *(DEF-01)* | Expected `400`/`404` & no stock change; upstream currently dispatches anyway (logged as DEF-01). |
| `Pending (ordered=False)` | `POST /api/transfer/` | `shop_user`, `edit_lock=False`, `1 <= qty <= item.qty` | `Pending (ordered=False)` | **Allowed** | `200 OK`; `TransferItem.quantity` updated. |
| `Pending (ordered=False)` | `POST /api/submit-transfer-request/` | `edit_lock=False`, ≥1 pending row | `Submitted (ordered=True)` | **Allowed** | `200 OK`; `TransferItem.ordered` set to `True`. |
| `Pending (ordered=False)` | `POST /api/complete-transfer/` (`cancel=true`) | `manager` OR `shop_user == owner` | `Cancelled` (deleted) | **Allowed** | `200 OK`; `TransferItem` deleted; stock unchanged. |
| `Pending (ordered=False)` | `POST /api/complete-transfer/` (`cancel=false`) | Caller is `shop_user` (not manager) | `Pending (ordered=False)` | **Disallowed** | `403 Forbidden`; `TransferItem` & stock unchanged. |
| `Submitted (ordered=True)` | `POST /api/transfer/` | Attempt to amend already-ordered item | `Submitted (ordered=True)` | **Disallowed** | `400 Bad Request` (`LookupError`); quantity unchanged. |
| `Submitted (ordered=True)` | `POST /api/submit-transfer-request/` | No `ordered=False` rows remain | `Submitted (ordered=True)` | **Disallowed** | `400 Bad Request` ("no outstanding items"). |
| `Submitted (ordered=True)` | `POST /api/complete-transfer/` (`cancel=false`) | `manager`, `1 <= qty <= item.qty` | `Dispatched` (deleted) | **Allowed** | `200 OK`; `Item.qty -= qty`, `ShopItem.qty += qty`, `TransferItem` deleted. |
| `Submitted (ordered=True)` | `POST /api/complete-transfer/` (`cancel=true`) | `manager` | `Cancelled` (deleted) | **Allowed** | `200 OK`; `TransferItem` deleted; stock unchanged. |
| `Submitted (ordered=True)` | `POST /api/complete-transfer/` (`cancel=true`) | `shop_user` (after submission) | `Submitted (ordered=True)` | **Disallowed** *(DEF-03)* | Per `README.md`, shop user may only cancel prior to submission; upstream currently allows it (logged as DEF-03). |
| `Dispatched` (Terminal) | `POST /api/complete-transfer/` (`cancel=false`) | Repeated dispatch request | `Dispatched` | **Disallowed** *(DEF-01)* | Expected rejection without duplicate stock deduction (logged as DEF-01). |
| `Cancelled` (Terminal) | `POST /api/complete-transfer/` (`cancel=true`) | Repeated cancel request | `Cancelled` | **Disallowed** | `400 Bad Request`; no stock change. |
