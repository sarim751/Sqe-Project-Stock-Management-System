# Phase 5.1 — Manual Cyclomatic Complexity & Control Flow Graph

**Target Business-Rule Function**: `transfer_to_shop`  
**Source File**: `stock_manager/views.py`, lines 316–362 (baseline commit `f22cf6beccf46cc110cac33a2b59a595ec23f037`)

---

## 1. Source Code Excerpt (`stock_manager/views.py:316-362`)

```python
316: def transfer_to_shop(
317:     item, shop_user, transfer_quantity, complete=False, cancel=False, manager=False
318: ):
319:     if Admin.is_edit_locked() and not manager:           # P1 (compound: 2 atomic conditions)
320:         raise ValueError("Transfers are disabled...")    # N2 (Exit: ValueError)
323:     if cancel:                                           # P2
324:         transfer_item = TransferItem.objects.get(        # N4 (Cancel delete)
325:             item=item, shop_user=shop_user
326:         ).delete()
327:     else:
328:         transfer_quantity = int(transfer_quantity)       # N5
329:         if transfer_quantity <= 0:                       # P3
330:             raise ValueError("Transfer quantity...")     # N6 (Exit: ValueError)
331:         if item.quantity < transfer_quantity:            # P4
332:             raise ValueError("Not enough stock...")      # N8 (Exit: ValueError)
333:         if not complete:                                 # P5
334:             xfer_item, created = TransferItem.objects.get_or_create(...) # N10
337:             if xfer_item.ordered:                        # P6
338:                 raise LookupError("This item has...")    # N11 (Exit: LookupError)
341:             xfer_item.quantity = transfer_quantity       # N12
342:             xfer_item.save()
343:         else:
348:             shop_user = User.objects.get(id=shop_user)   # N13
349:             with transaction.atomic():
350:                 rows = Item.objects.filter(...).update(...)
353:                 if not rows:                             # P7
354:                     raise ValueError("Not enough...")    # N14 (Exit: ValueError)
355:                 shop_item, _ = ShopItem.objects.get_or_create(...) # N15
358:                 ShopItem.objects.filter(...).update(...)
361:                 TransferItem.objects.filter(...).delete()
362:             item.refresh_from_db()
```

---

## 2. Control Flow Graph (CFG)

```mermaid
flowchart TD
    N1["N1: Entry (L316)"] --> N2{"N2 (P1a): Admin.is_edit_locked()?"}
    N2 -- True --> N3{"N3 (P1b): not manager?"}
    N2 -- False --> N5{"N5 (P2): cancel?"}
    N3 -- True --> N4["N4: raise ValueError (L320)"]
    N3 -- False --> N5
    N5 -- True --> N6["N6: Delete TransferItem (L324)"]
    N5 -- False --> N7{"N7 (P3): qty <= 0?"}
    N7 -- True --> N8["N8: raise ValueError (L330)"]
    N7 -- False --> N9{"N9 (P4): item.qty < qty?"}
    N9 -- True --> N10["N10: raise ValueError (L332)"]
    N9 -- False --> N11{"N11 (P5): not complete?"}
    N11 -- True --> N12{"N12 (P6): xfer_item.ordered?"}
    N12 -- True --> N13["N13: raise LookupError (L338)"]
    N12 -- False --> N14["N14: Save pending TransferItem (L341)"]
    N11 -- False --> N15{"N15 (P7): not rows?"}
    N15 -- True --> N16["N16: raise ValueError (L354)"]
    N15 -- False --> N17["N17: Update ShopItem & delete TransferItem (L355-362)"]

    N4 --> N18["N18: Function Exit"]
    N6 --> N18
    N8 --> N18
    N10 --> N18
    N13 --> N18
    N14 --> N18
    N16 --> N18
    N17 --> N18
```

---

## 3. Manual Cyclomatic Complexity Calculation

### A. Graph Formula: $V(G) = E - N + 2P$

Counting every node and directed edge in the CFG above (with compound Boolean `and` decomposed into short-circuit nodes `N2` and `N3`, matching Python/SonarQube short-circuit complexity semantics):

- **Number of Nodes ($N$)**: `18` (`N1` through `N18`)
- **Number of Edges ($E$)**: `25`
  1. `N1 -> N2`
  2. `N2 -> N3` (True), `N2 -> N5` (False)
  3. `N3 -> N4` (True), `N3 -> N5` (False)
  4. `N4 -> N18`
  5. `N5 -> N6` (True), `N5 -> N7` (False)
  6. `N6 -> N18`
  7. `N7 -> N8` (True), `N7 -> N9` (False)
  8. `N8 -> N18`
  9. `N9 -> N10` (True), `N9 -> N11` (False)
  10. `N10 -> N18`
  11. `N11 -> N12` (True), `N11 -> N15` (False)
  12. `N12 -> N13` (True), `N12 -> N14` (False)
  13. `N13 -> N18`, `N14 -> N18`
  14. `N15 -> N16` (True), `N15 -> N17` (False)
  15. `N16 -> N18`, `N17 -> N18`
- **Connected Components ($P$)**: `1`

$$V(G) = E - N + 2P = 25 - 18 + 2(1) = 9$$

### B. Predicate-Node Verification: $V(G) = \pi + 1$

- **Binary Decision / Predicate Nodes ($\pi$)**: `8` (`N2`, `N3`, `N5`, `N7`, `N9`, `N11`, `N12`, `N15` — 7 `if` statements + 1 short-circuit `and` operator).
- $$V(G) = 8 + 1 = 9$$

*(Note: Without decomposing the compound `and` on line 319 into two short-circuit predicates, the un-decomposed decision count is $7 + 1 = 8$. SonarQube's Python analyzer counts `+1` for the function entry, `+1` per `if` (7), and `+1` per Boolean operator `and` (1), giving **9** — an exact match with our decomposed CFG calculation!)*

---

## 4. Basis Set of 9 Linearly Independent Paths

| Path ID | Node Sequence | Triggering Scenario | Covered By Unit Test |
|---|---|---|---|
| **Path 1** | `N1->N2->N3->N4->N18` | `edit_lock=True`, `manager=False` -> `ValueError` | `test_edit_locked_blocks_non_manager` |
| **Path 2** | `N1->N2->N3->N5->N6->N18` | `edit_lock=True`, `manager=True`, `cancel=True` -> Delete | `test_d1_edit_lock_mcc_and_mcdc` / `test_cancel_deletes_transfer_without_stock_change` |
| **Path 3** | `N1->N2->N5->N6->N18` | `edit_lock=False`, `cancel=True` -> Delete | `test_cancel_deletes_transfer_without_stock_change` |
| **Path 4** | `N1->N2->N5->N7->N8->N18` | `edit_lock=False`, `cancel=False`, `qty<=0` -> `ValueError` | `test_non_positive_quantity_raises` |
| **Path 5** | `N1->N2->N5->N7->N9->N10->N18` | `qty>0`, `item.qty < qty` -> `ValueError` | `test_exceeding_stock_raises` |
| **Path 6** | `N1->N2->N5->N7->N9->N11->N12->N13->N18` | `complete=False`, `ordered=True` -> `LookupError` | `test_amend_already_ordered_raises_lookup_error` |
| **Path 7** | `N1->N2->N5->N7->N9->N11->N12->N14->N18` | `complete=False`, `ordered=False` -> Save pending | `test_create_and_amend_pending_transfer` |
| **Path 8** | `N1->N2->N5->N7->N9->N11->N15->N16->N18` | `complete=True`, `rows==0` (race) -> `ValueError` | `test_dispatch_concurrent_race_condition_zero_rows_updated` |
| **Path 9** | `N1->N2->N5->N7->N9->N11->N15->N17->N18` | `complete=True`, `rows==1` -> Atomic dispatch | `test_edit_locked_allows_manager_dispatch` |

---

## 5. Comparison with SonarQube Result

*(Updated once SonarQube scan completes in Phase 5; expected SonarQube cyclomatic complexity for `transfer_to_shop` = **9**, matching $V(G) = 9$.)*
