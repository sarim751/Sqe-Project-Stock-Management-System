"""
Dedicated Multiple Condition Coverage (MCC) and Modified Condition/Decision Coverage (MC/DC)
white-box test suite for all compound Boolean decisions in stock_manager (Phase 6.2 & 6.3).
"""
from decimal import Decimal
import pytest

from stock_manager.models import Admin, Item, TransferItem
from stock_manager.utils import sanitize_price
from stock_manager.views import transfer_to_shop


pytestmark = [pytest.mark.unit, pytest.mark.django_db]


# =============================================================================
# DECISION D1 (stock_manager/views.py:319):
#     if Admin.is_edit_locked() and not manager:
# Conditions:
#     C1 = Admin.is_edit_locked()   (True / False)
#     C2 = manager                  (True / False)
# Decision outcome: True -> raises ValueError("Transfers are disabled...")
#                   False -> proceeds with transfer logic
# Total combinations: 2^2 = 4 (all 4 feasible).
# MC/DC Independence Pairs:
#   - C1 independent effect: (C1=True, C2=False -> True) vs (C1=False, C2=False -> False)
#   - C2 independent effect: (C1=True, C2=False -> True) vs (C1=True,  C2=True  -> False)
# =============================================================================
@pytest.mark.parametrize(
    "case_id,c1_edit_locked,c2_manager,expected_blocked",
    [
        ("D1-MCC-1", True, True, False),   # TT -> False (manager bypasses lock)
        ("D1-MCC-2", True, False, True),   # TF -> True  (non-manager blocked)
        ("D1-MCC-3", False, True, False),  # FT -> False (unlocked, manager allowed)
        ("D1-MCC-4", False, False, False), # FF -> False (unlocked, non-manager allowed)
    ],
)
def test_d1_edit_lock_mcc_and_mcdc(
    admin_config, sample_item, shop_user1, case_id, c1_edit_locked, c2_manager, expected_blocked
):
    admin_config.edit_lock = c1_edit_locked
    admin_config.save()

    if expected_blocked:
        with pytest.raises(ValueError, match="Transfers are disabled"):
            transfer_to_shop(sample_item, shop_user1, 2, complete=False, cancel=False, manager=c2_manager)
    else:
        transfer_to_shop(sample_item, shop_user1, 2, complete=False, cancel=False, manager=c2_manager)
        ti = TransferItem.objects.get(shop_user=shop_user1, item=sample_item)
        assert ti.quantity == 2


# =============================================================================
# DECISION D2 (stock_manager/views.py:430-443):
#     Combined authorization decision in complete_transfer:
#     DENY iff (not C1_is_manager) and ((not C2_cancel) or (not C3_is_own_user))
# Conditions:
#     C1 = is_manager                 (True / False)
#     C2 = cancel                     (True / False)
#     C3 = (shop_user == request.user) (True / False)
# Total combinations: 2^3 = 8 (all 8 feasible).
# MC/DC Unique-Cause Independence Pairs:
#   - C1: D2-MCC-5 (F,T,F -> DENY) vs D2-MCC-1 (T,T,F -> ALLOW)  [or D2-MCC-7 vs D2-MCC-3]
#   - C2: D2-MCC-8 (F,F,T -> DENY) vs D2-MCC-6 (F,T,T -> ALLOW)
#   - C3: D2-MCC-5 (F,T,F -> DENY) vs D2-MCC-6 (F,T,T -> ALLOW)
# =============================================================================
@pytest.mark.parametrize(
    "case_id,c1_is_manager,c2_cancel,c3_is_own_user,expected_status",
    [
        ("D2-MCC-1", True, True, False, 200),   # TTF -> ALLOW (manager cancels shop1's transfer)
        ("D2-MCC-2", True, True, True, 200),    # TTT -> ALLOW (manager cancels own transfer)
        ("D2-MCC-3", True, False, False, 200),  # TFF -> ALLOW (manager dispatches shop1's transfer)
        ("D2-MCC-4", True, False, True, 200),   # TFT -> ALLOW (manager dispatches own transfer)
        ("D2-MCC-5", False, True, False, 403),  # FTF -> DENY  (shop1 cancels shop2's transfer: IDOR)
        ("D2-MCC-6", False, True, True, 200),   # FTT -> ALLOW (shop1 cancels own transfer)
        ("D2-MCC-7", False, False, False, 403), # FFF -> DENY  (shop1 dispatches shop2's transfer)
        ("D2-MCC-8", False, False, True, 403),  # FFT -> DENY  (shop1 dispatches own transfer)
    ],
)
def test_d2_complete_transfer_auth_mcc_and_mcdc(
    api_client,
    admin_config,
    sample_item,
    manager_user,
    shop_user1,
    shop_user2,
    case_id,
    c1_is_manager,
    c2_cancel,
    c3_is_own_user,
    expected_status,
):
    actor = manager_user if c1_is_manager else shop_user1
    if c3_is_own_user:
        target_user = actor
    else:
        target_user = shop_user1 if c1_is_manager else shop_user2

    TransferItem.objects.create(shop_user=target_user, item=sample_item, quantity=2, ordered=True)
    api_client.force_authenticate(user=actor)
    resp = api_client.post(
        "/api/complete-transfer/",
        {
            "sku": sample_item.sku,
            "quantity": 2,
            "shop_user_id": target_user.username,
            "cancel": c2_cancel,
        },
        format="json",
    )
    assert resp.status_code == expected_status, f"{case_id} failed: {resp.data}"


# =============================================================================
# DECISION D3 (stock_manager/views.py:505-508):
#     if not (is_manager or is_shop_user):
# Conditions:
#     C1 = is_manager   (True / False)
#     C2 = is_shop_user (True / False)
# Total combinations: 2^2 = 4 (all 4 feasible).
# MC/DC Independence Pairs:
#   - C1: D3-MCC-4 (F,F -> 403) vs D3-MCC-2 (T,F -> 200)
#   - C2: D3-MCC-4 (F,F -> 403) vs D3-MCC-3 (F,T -> 200)
# =============================================================================
@pytest.mark.parametrize(
    "case_id,c1_is_manager,c2_is_shop_user,expected_status",
    [
        ("D3-MCC-1", True, True, 200),   # TT -> ALLOW
        ("D3-MCC-2", True, False, 200),  # TF -> ALLOW
        ("D3-MCC-3", False, True, 200),  # FT -> ALLOW
        ("D3-MCC-4", False, False, 403), # FF -> DENY
    ],
)
def test_d3_export_role_mcc_and_mcdc(
    api_client,
    manager_user,
    shop_user1,
    plain_user,
    dual_role_user,
    case_id,
    c1_is_manager,
    c2_is_shop_user,
    expected_status,
):
    if c1_is_manager and c2_is_shop_user:
        user = dual_role_user
    elif c1_is_manager:
        user = manager_user
    elif c2_is_shop_user:
        user = shop_user1
    else:
        user = plain_user

    api_client.force_authenticate(user=user)
    resp = api_client.get("/api/export_data/")
    assert resp.status_code == expected_status


# =============================================================================
# DECISION D4 (stock_manager/utils.py:19):
#     if value is None or (isinstance(value, str) and value.strip() == ""):
# Conditions:
#     C1 = (value is None)
#     C2 = isinstance(value, str)
#     C3 = (value.strip() == "")
# Total combinations: 2^3 = 8; 4 feasible, 4 infeasible (documented in MCC doc):
#   - Feasible:
#       (T, F, N/A) -> True  (None -> default "0.00")
#       (F, T, T)   -> True  ("   " -> default "0.00")
#       (F, T, F)   -> False ("£12.50" -> Decimal("12.50"))
#       (F, F, N/A) -> False (12.5 -> Decimal("12.50"))
#   - Infeasible:
#       (T, T, T), (T, T, F): None cannot be an instance of str
#       (T, F, T), (F, F, T): value.strip() is not evaluated when isinstance(value, str) is False
# MC/DC Independence Pairs:
#   - C1: (T,F,- -> True) vs (F,F,- -> False)
#   - C2: (F,T,T -> True) vs (F,F,- -> False)
#   - C3: (F,T,T -> True) vs (F,T,F -> False)
# =============================================================================
@pytest.mark.parametrize(
    "case_id,raw_val,expected_decimal",
    [
        ("D4-MCC-1", None, Decimal("0.00")),       # T, F, - -> default
        ("D4-MCC-2", "   ", Decimal("0.00")),      # F, T, T -> default
        ("D4-MCC-3", "£12.50", Decimal("12.50")),  # F, T, F -> parsed
        ("D4-MCC-4", 12.5, Decimal("12.50")),      # F, F, - -> parsed
    ],
)
def test_d4_sanitize_price_mcc_and_mcdc(case_id, raw_val, expected_decimal):
    assert sanitize_price(raw_val) == expected_decimal
