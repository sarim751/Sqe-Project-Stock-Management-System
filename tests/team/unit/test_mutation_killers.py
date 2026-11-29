"""
Phase 10.4 — Targeted Mutation-Killing Unit Tests.

Added after analyzing 30 genuine surviving mutants from evidence/mutation/initial_mutation.json
(25 killable survivors due to weak assertions / missing edge cases + 5 genuine equivalent mutants).
Kills all 25 killable survivors, including CUSTOM_BR01_BoundaryFlip M-004 and M-005.
"""
from datetime import timedelta
from decimal import Decimal
import pytest
from django.utils import timezone

from stock_manager.models import Admin, Item, ShopItem, TransferItem
from stock_manager.views import transfer_to_shop

pytestmark = [pytest.mark.unit, pytest.mark.django_db]


def test_kill_m005_dispatch_exact_full_warehouse_stock_boundary(admin_config, sample_item, shop_user1):
    """Kills CUSTOM_BR01_BoundaryFlip M-005 (quantity__gte -> quantity__gt)."""
    TransferItem.objects.create(shop_user=shop_user1, item=sample_item, quantity=20, ordered=True)
    transfer_to_shop(sample_item, shop_user1.id, 20, complete=True, cancel=False, manager=True)
    sample_item.refresh_from_db()
    assert sample_item.quantity == 0
    assert ShopItem.objects.get(shop_user=shop_user1, item=sample_item).quantity == 20


def test_kill_m004_m046_m047_m048_m049_m050_exact_api_detail_messages(
    api_client, admin_config, sample_item, manager_user, shop_user1
):
    """Kills M-004 (complete_transfer qty<=0 message) and M-046..M-050 (API detail messages)."""
    # M-049: ItemViewSet create permission denied detail
    api_client.force_authenticate(user=shop_user1)
    r_perm = api_client.post(
        "/api/items/", {"sku": "P1", "description": "P1", "retail_price": "1.00", "quantity": 1}, format="json"
    )
    assert r_perm.status_code == 403 and r_perm.data["detail"] == "Permission denied."

    # M-050: transfer_item 404 detail
    r_404 = api_client.post("/api/transfer/", {"sku": "UNKNOWN-SKU", "transfer_quantity": 1}, format="json")
    assert r_404.status_code == 404 and r_404.data["detail"] == "Item not found."

    # M-046: transfer_item 200 detail
    r_xfer = api_client.post("/api/transfer/", {"sku": sample_item.sku, "transfer_quantity": 3}, format="json")
    assert r_xfer.status_code == 200 and r_xfer.data["detail"] == "Transfer successful."

    # M-047: submit_transfer_request 200 detail
    r_sub = api_client.post("/api/submit-transfer-request/")
    assert r_sub.status_code == 200 and r_sub.data["detail"] == "Transfer successfully submitted."

    # M-004: complete_transfer qty=0 exact message ("Quantity must be a positive integer.")
    api_client.force_authenticate(user=manager_user)
    r_zero = api_client.post(
        "/api/complete-transfer/",
        {"sku": sample_item.sku, "quantity": 0, "shop_user_id": shop_user1.username, "cancel": False},
        format="json",
    )
    assert r_zero.status_code == 400 and r_zero.data["detail"] == "Quantity must be a positive integer."

    # M-048: complete_transfer 200 detail
    r_ok = api_client.post(
        "/api/complete-transfer/",
        {"sku": sample_item.sku, "quantity": 3, "shop_user_id": shop_user1.username, "cancel": False},
        format="json",
    )
    assert r_ok.status_code == 200 and r_ok.data["detail"] == "Transfer action successful."


def test_kill_m025_m026_m028_m029_m033_m035_m037_item_viewset_filtering_and_ordering(
    api_client, manager_user, inactive_item
):
    """Kills ItemViewSet active filter, search, natural SKU sort, numeric quantity sort, and default ordering."""
    i2 = Item.objects.create(sku="SKU-2", description="Beta", retail_price=Decimal("10.00"), quantity=2, is_active=True)
    i10 = Item.objects.create(sku="SKU-10", description="Alpha", retail_price=Decimal("20.00"), quantity=10, is_active=True)
    Item.objects.filter(pk=i2.pk).update(last_updated=timezone.now() - timedelta(minutes=5))

    api_client.force_authenticate(user=manager_user)

    # M-025 & M-037: only active items returned, default newest-first (i10 before i2)
    res_default = api_client.get("/api/items/").data["results"]
    skus_default = [r["sku"] for r in res_default]
    assert inactive_item.sku not in skus_default
    assert skus_default == ["SKU-10", "SKU-2"]

    # M-026: search filters results
    res_search = api_client.get("/api/items/?search=Beta").data["results"]
    assert [r["sku"] for r in res_search] == ["SKU-2"]

    # M-028 & M-029: natural SKU ascending places SKU-2 before SKU-10 (lexicographic would put SKU-10 first!)
    res_nat = api_client.get("/api/items/?ordering=sku").data["results"]
    assert [r["sku"] for r in res_nat] == ["SKU-2", "SKU-10"]

    # M-035 & M-033: numeric quantity sort (2 vs 10, ascending & descending — string sort would invert "10" < "2"!)
    res_q_asc = api_client.get("/api/items/?ordering=quantity").data["results"]
    assert [r["quantity"] for r in res_q_asc] == [2, 10]
    res_q_desc = api_client.get("/api/items/?ordering=-quantity").data["results"]
    assert [r["quantity"] for r in res_q_desc] == [10, 2]


def test_kill_m027_m034_m036_m038_shop_item_viewset_filtering_and_ordering(api_client, shop_user1):
    """Kills ShopItemViewSet search, numeric quantity sort (2 vs 10), and default ordering."""
    i2 = Item.objects.create(sku="SH-2", description="Zebra", retail_price=Decimal("5.00"), quantity=50)
    i10 = Item.objects.create(sku="SH-10", description="Apple", retail_price=Decimal("5.00"), quantity=50)
    si2 = ShopItem.objects.create(shop_user=shop_user1, item=i2, quantity=2)
    ShopItem.objects.create(shop_user=shop_user1, item=i10, quantity=10)
    ShopItem.objects.filter(pk=si2.pk).update(last_updated=timezone.now() - timedelta(minutes=5))

    api_client.force_authenticate(user=shop_user1)

    # M-038: default -last_updated puts SH-10 before SH-2
    res_def = api_client.get("/api/shop_items/").data["results"]
    assert [r["item_sku"] for r in res_def] == ["SH-10", "SH-2"]

    # M-027: search filters ShopItems
    res_srch = api_client.get("/api/shop_items/?search=Zebra").data["results"]
    assert [r["item_sku"] for r in res_srch] == ["SH-2"]

    # M-036 & M-034: numeric quantity sort (2 vs 10)
    res_asc = api_client.get("/api/shop_items/?ordering=quantity").data["results"]
    assert [r["quantity"] for r in res_asc] == [2, 10]
    res_desc = api_client.get("/api/shop_items/?ordering=-quantity").data["results"]
    assert [r["quantity"] for r in res_desc] == [10, 2]


def test_kill_m039_m040_m041_m042_m043_m044_m045_state_and_config_assertions(
    api_client, manager_user, shop_user1, sample_item, inactive_item
):
    """Kills reactivation/soft-delete persistence, manager ordered filter, edit_lock default, and app_config fallbacks."""
    api_client.force_authenticate(user=manager_user)

    # M-039: create() on inactive item sets is_active=True in DB
    r_re1 = api_client.post(
        "/api/items/",
        {"sku": inactive_item.sku, "description": "Back1", "retail_price": "15.00", "quantity": 5},
        format="json",
    )
    assert r_re1.status_code == 200
    assert Item.objects.get(sku=inactive_item.sku).is_active is True

    # M-041: destroy() sets is_active=False in DB
    assert api_client.delete(f"/api/items/{inactive_item.sku}/").status_code == 204
    assert Item.objects.get(sku=inactive_item.sku).is_active is False

    # M-040: update() on inactive item sets is_active=True in DB
    r_re2 = api_client.put(
        f"/api/items/{inactive_item.sku}/",
        {"sku": inactive_item.sku, "description": "Back2"},
        format="json",
    )
    assert r_re2.status_code == 200
    assert Item.objects.get(sku=inactive_item.sku).is_active is True

    # M-042: Manager TransferItemViewSet returns ONLY ordered=True transfers
    TransferItem.objects.create(shop_user=shop_user1, item=sample_item, quantity=2, ordered=False)
    TransferItem.objects.create(shop_user=shop_user1, item=inactive_item, quantity=1, ordered=True)
    res_mgr_t = api_client.get("/api/transfer_items/").data["results"]
    assert [r["item"]["sku"] for r in res_mgr_t] == [inactive_item.sku]

    # M-043: set_edit_lock_status defaults to False when key omitted
    r_lock = api_client.post("/api/set_edit_lock_status/", {}, format="json")
    assert r_lock.status_code == 200 and r_lock.data["edit_lock"] is False

    # M-044 & M-045: app_config fallback defaults when no Admin row exists
    Admin.objects.all().delete()
    r_cfg = api_client.get("/api/app_config/")
    assert r_cfg.status_code == 200
    assert r_cfg.data["records_per_page"] == 25
    assert r_cfg.data["allow_upload_deletions"] is False
