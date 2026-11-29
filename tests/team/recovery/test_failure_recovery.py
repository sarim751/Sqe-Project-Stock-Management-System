"""
Phase 15 — Controlled Failure-and-Recovery Test.

Tests a state-changing operation (WF-02 stock dispatch via POST /api/complete-transfer/)
against a controlled dependency failure injected mid-transaction at the database boundary:
  1. Establish known persistent starting state (Item qty=50, TransferItem qty=10 ordered=True, ShopItem absent).
  2. Inject django.db.utils.OperationalError on ShopItem.objects.get_or_create inside transaction.atomic(),
     simulating database/storage failure AFTER Warehouse Item.quantity decrement executes.
  3. Execute POST /api/complete-transfer/ (cancel=false).
  4. Assert HTTP 400 failure response.
  5. Read back persistent SQLite state: verify atomic rollback (Item.quantity == 50, ShopItem absent, TransferItem still present).
  6. Restore dependency (exit patch context).
  7. Retry POST /api/complete-transfer/ (cancel=false).
  8. Assert HTTP 200 success and exact final state (Item.quantity == 40, ShopItem.quantity == 10, TransferItem deleted).
  9. Verify zero duplicate ShopItem or TransferItem records.
"""
from unittest.mock import patch
import pytest
from django.db.utils import OperationalError

from stock_manager.models import Item, ShopItem, TransferItem
from tests.team.api.conftest import (  # noqa: F401
    seeded_env,
    manager_http,
    shop1_http,
)

pytestmark = [pytest.mark.recovery]


def test_dispatch_controlled_db_failure_rollback_and_recovery(
    live_server, shop1_http, manager_http, seeded_env
):
    # 1. Establish known persistent starting state via WF-01
    assert shop1_http.post(
        f"{live_server.url}/api/transfer/",
        json={"sku": "SKU-KB-001", "transfer_quantity": 10},
        timeout=10,
    ).status_code == 200
    assert shop1_http.post(f"{live_server.url}/api/submit-transfer-request/", timeout=10).status_code == 200

    assert Item.objects.get(sku="SKU-KB-001").quantity == 50
    assert TransferItem.objects.filter(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"], ordered=True).count() == 1
    assert ShopItem.objects.filter(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).count() == 0

    payload = {
        "sku": "SKU-KB-001",
        "quantity": 10,
        "shop_user_id": "sqe_shop1",
        "cancel": False,
    }

    # 2 & 3. Inject controlled dependency failure mid-transaction (after Item UPDATE, before ShopItem write)
    with patch(
        "stock_manager.views.ShopItem.objects.get_or_create",
        side_effect=OperationalError("Simulated database I/O failure mid-dispatch"),
    ):
        r_fail = manager_http.post(f"{live_server.url}/api/complete-transfer/", json=payload, timeout=10)

    # 4. Verify expected failure response (non-leaking 400)
    assert r_fail.status_code == 400
    assert "unexpected error" in r_fail.json()["detail"].lower()

    # 5 & 6. Read back persistent state: verify ZERO partial writes (transaction rolled back cleanly)
    assert Item.objects.get(sku="SKU-KB-001").quantity == 50, "Warehouse stock must roll back on mid-dispatch failure!"
    assert ShopItem.objects.filter(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).count() == 0
    assert TransferItem.objects.filter(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"], ordered=True).count() == 1

    # 7 & 8. Dependency restored -> retry operation
    r_retry = manager_http.post(f"{live_server.url}/api/complete-transfer/", json=payload, timeout=10)
    assert r_retry.status_code == 200

    # 9 & 10. Verify exact final state and zero duplicate records
    assert Item.objects.get(sku="SKU-KB-001").quantity == 40
    shop_items = ShopItem.objects.filter(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"])
    assert shop_items.count() == 1
    assert shop_items.first().quantity == 10
    assert TransferItem.objects.filter(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).count() == 0
