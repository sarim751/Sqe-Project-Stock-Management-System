# Phase 10 — Mutation Testing & Surviving-Mutant Analysis Report

**Owned By**: Member 1 — Muhammad Sarim Saeed (24I-3069)  
**Runner**: `mutation/custom-operators/mutation_runner.py` (reproducible source-transformation mutation runner supporting both standard operators and 3 custom business-rule operators; `mutmut 3.9.0` also installed for Linux CI compatibility)  
**Raw Evidence**:
- Initial baseline campaign: `evidence/mutation/initial_mutation.json`
- Final strengthened campaign: `evidence/mutation/final_mutation.json`

---

## 1. Mutation Score Formula & Treatment of Categories

$$\text{Raw Mutation Score} = \frac{\text{Killed} + \text{Timeout}}{\text{Total Mutants}} \times 100\%$$

$$\text{Effective (Non-Equivalent) Mutation Score} = \frac{\text{Killed} + \text{Timeout}}{\text{Total Mutants} - \text{Equivalent Mutants}} \times 100\%$$

- **Killed**: Test suite exits non-zero (`pytest` fails on mutated source).
- **Timeout**: Mutant triggers infinite loop / hang exceeding 35s per-mutant timeout (counted as detected).
- **Equivalent**: Syntactically distinct mutant that preserves identical observable program semantics (documented & defended individually; never artificially excluded without proof).

---

## 2. Custom Business-Rule Mutation Operators (Phase 10.2)

| Operator Name | Derived From | Transformation Pattern | Mutants Generated | Initial Killed | Final Killed |
|---|---|---|---:|---:|---:|
| **`CUSTOM_BR01_BoundaryFlip`** | **BR-01** (Numeric Boundaries) | Flips inclusive/exclusive bounds: `<= 0` → `< 0`, `item.quantity < transfer_quantity` → `<=`, `quantity__gte` → `quantity__gt` | 5 (`M-001`..`M-005`) | 2 / 5 | **4 / 5** (`M-001` equivalent) |
| **`CUSTOM_BR02_AuthGateInversion`** | **BR-02 & BR-04** (Edit-Lock & RBAC/IDOR) | Inverts `Admin.is_edit_locked() and not manager`, `if not is_manager:`, `if shop_user != request.user:`, `shop_users` group guard | 4 (`M-006`..`M-009`) | 4 / 4 | **4 / 4 (100%)** |
| **`CUSTOM_BR03_StateGuardRemoval`** | **BR-03** (`TransferItem.ordered` State Machine) | Disables `if xfer_item.ordered:` (`if False:`) and flips `ordered=True`/`False` | 3 (`M-010`..`M-012`) | 3 / 3 | **3 / 3 (100%)** |
| **Total Custom Business-Rule Mutants** | | | **12** | **9 / 12 (75.0%)** | **11 / 12 (91.7%; 100% non-equiv)** |

---

## 3. Detailed Analysis of 30 Genuine Surviving Mutants (Exceeds ≥15 Minimum)

All 30 surviving mutants below come directly from the initial baseline run (`evidence/mutation/initial_mutation.json`: Total=57, Killed=27, Survived=30, Initial Score=47.37%).

| Mutant ID | File : Line | Operator | Original → Mutated | Assoc. Rule | Classification | Reason for Survival | Corrective Action / Test Added | Final Status |
|---|---|---|---|---|---|---|---|---|
| **M-001** | `views.py:290` | `CUSTOM_BR01` | `transfer_quantity <= 0` → `< 0` | BR-01 | **Equivalent** | Redundant guard: `transfer_to_shop` line 329 checks `transfer_quantity <= 0` and raises identical `ValueError("Transfer quantity must be greater than zero.")` caught as HTTP 400. | Documented as equivalent redundant guard | Equivalent |
| **M-004** | `views.py:454` | `CUSTOM_BR01` | `quantity <= 0` → `< 0` | BR-01 | **Weak Assertion** | Line 329 still raised 400, but with different message; initial test only checked `status_code == 400`. | Assert exact `"Quantity must be a positive integer."` in `test_kill_m004_*` | **KILLED** |
| **M-005** | `views.py:351` | `CUSTOM_BR01` | `quantity__gte` → `quantity__gt` | BR-01, BR-05 | **Missing Test** | No initial unit test dispatched exact full warehouse stock (`qty == item.quantity`). | Added `test_kill_m005_dispatch_exact_full_warehouse_stock_boundary` | **KILLED** |
| **M-024** | `views.py:28` | `STD_CONST` | `ItemViewSet.queryset` `is_active=True` → `False` | FR-12 | **Equivalent** | `ItemViewSet.get_queryset()` completely overrides class-level `queryset`. | Documented as equivalent | Equivalent |
| **M-025** | `views.py:35` | `STD_CONST` | `Item.objects.filter(is_active=True)` → `False` | FR-12 | **Weak Assertion** | Initial test only checked `GET /api/items/` returned `200`, not returned SKUs. | Assert active SKUs returned & inactive excluded in `test_kill_m025_*` | **KILLED** |
| **M-026** | `views.py:37` | `STD_CONST` | `if search_query:` → `if False:` (Item) | FR-12 | **Weak Assertion** | Checked 200 without verifying filtered result set. | Assert `?search=Beta` returns only `SKU-2` | **KILLED** |
| **M-027** | `views.py:139` | `STD_CONST` | `if search_query:` → `if False:` (ShopItem) | FR-07 | **Weak Assertion** | Checked 200 without verifying filtered ShopItems. | Assert `?search=Zebra` returns only `SH-2` | **KILLED** |
| **M-028** | `views.py:42` | `STD_CONST` | `if ordering:` → `if False:` (Item) | FR-12 | **Weak Assertion** | Checked 200 without asserting sort order. | Assert natural SKU & numeric quantity order | **KILLED** |
| **M-029** | `views.py:43` | `STD_CONST` | `ordering == "sku"` → `"NONE"` | FR-12 | **Weak Assertion** | Did not test `SKU-2` vs `SKU-10` natural sort difference. | Assert `SKU-2` precedes `SKU-10` | **KILLED** |
| **M-033** | `views.py:50` | `STD_CONST` | `field == "quantity"` → `"NONE"` (Item desc) | FR-12 | **Weak Assertion** | Single item in test could not distinguish numeric vs string sort. | Added qty `2` & `10`; assert `[10, 2]` | **KILLED** |
| **M-034** | `views.py:153` | `STD_CONST` | `field == "quantity"` → `"NONE"` (Shop desc) | FR-07 | **Weak Assertion** | Same — single ShopItem in initial test. | Added qty `2` & `10`; assert `[10, 2]` | **KILLED** |
| **M-035** | `views.py:55` | `STD_CONST` | `ordering == "quantity"` → `"NONE"` (Item asc) | FR-12 | **Weak Assertion** | Same — single item in initial test. | Added qty `2` & `10`; assert `[2, 10]` | **KILLED** |
| **M-036** | `views.py:158` | `STD_CONST` | `ordering == "quantity"` → `"NONE"` (Shop asc) | FR-07 | **Weak Assertion** | Same — single ShopItem in initial test. | Added qty `2` & `10`; assert `[2, 10]` | **KILLED** |
| **M-037** | `views.py:60` | `STD_CONST` | `.order_by("last_updated").reverse()` → asc | FR-12 | **Weak Assertion** | Did not assert newest-first default ordering. | Assert `["SKU-10", "SKU-2"]` | **KILLED** |
| **M-038** | `views.py:164` | `STD_CONST` | `.order_by("-last_updated")` → asc | FR-07 | **Weak Assertion** | Did not assert newest-first default ordering. | Assert `["SH-10", "SH-2"]` | **KILLED** |
| **M-039** | `views.py:76` | `STD_CONST` | `serializer.save(is_active=True)` → `False` | FR-12 | **Weak Assertion** | Did not read back `item.is_active` after create-reactivation. | Assert `Item.objects.get(...).is_active is True` | **KILLED** |
| **M-040** | `views.py:97` | `STD_CONST` | `serializer.save(is_active=True)` → `False` | FR-12 | **Weak Assertion** | Did not read back `item.is_active` after update-reactivation. | Assert `Item.objects.get(...).is_active is True` | **KILLED** |
| **M-041** | `views.py:120` | `STD_CONST` | `item.is_active = False` → `True` | FR-12 | **Weak Assertion** | Did not read back `item.is_active` after DELETE. | Assert `Item.objects.get(...).is_active is False` | **KILLED** |
| **M-042** | `views.py:181` | `STD_CONST` | `TransferItem.objects.filter(ordered=True)` → `False` | FR-07 | **Weak Assertion** | Manager list test only checked 200 without verifying only `ordered=True` rows returned. | Seeded both `ordered=False` & `True`; assert only `True` returned | **KILLED** |
| **M-043** | `views.py:222` | `STD_CONST` | `edit_lock_status` default `False` → `True` | FR-12 | **Missing Test** | Never called `POST /api/set_edit_lock_status/` with empty `{}`. | Added empty `{}` call asserting `edit_lock is False` | **KILLED** |
| **M-044** | `views.py:493` | `STD_CONST` | `records_per_page` fallback `25` → `10` | FR-12 | **Missing Test** | `Admin` row existed in initial `app_config` test. | Deleted `Admin` row; assert `records_per_page == 25` | **KILLED** |
| **M-045** | `views.py:494` | `STD_CONST` | `allow_upload_deletions` fallback `False` → `True` | FR-12 | **Missing Test** | `Admin` row existed in initial `app_config` test. | Deleted `Admin` row; assert `allow_upload_deletions is False` | **KILLED** |
| **M-046..M-050** | `views.py:313,410,484,66,301` | `STD_STR` | API `detail` strings → `"MUTATED_MSG"` (5 mutants) | BR-01..05 | **Weak Assertion** | Initial tests asserted HTTP status codes without checking JSON `detail` contract strings. | Added exact `detail` assertions in `test_kill_m004_m046_*` | **KILLED (5/5)** |
| **M-051..M-053** | `views.py:268,276,425` | `STD_LOG` | `logger.debug("...")` → `"MUTATED_LOG"` (3 mutants) | N/A | **Equivalent** | Internal debug log text does not affect HTTP response or persistent state. | Documented as equivalent | Equivalent (3/3) |

---

## 4. Before-and-After Mutation Comparison (Verified from Raw JSON Artifacts)

- **Initial Baseline (`evidence/mutation/initial_mutation.json`)**: **27 / 57 killed (47.37% raw; 51.92% non-equivalent)**, 30 survived (25 killable + 5 equivalent).
- **Final Strengthened (`evidence/mutation/final_mutation.json`)**: **52 / 57 killed (91.23% raw; 100.00% of all 52 non-equivalent mutants!)**, 5 equivalent survivors (`M-001`, `M-024`, `M-051`, `M-052`, `M-053`), **0 killable survivors remaining**, passing the `--min-score 85.0` CI gate (`+43.86%` gain).
