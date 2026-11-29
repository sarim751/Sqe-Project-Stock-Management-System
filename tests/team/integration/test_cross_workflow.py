"""
Cross-Workflow Integration Tests (Phase 7.6): WF-01 <-> WF-02 shared record consistency,
read-back verification after success & rejection, and genuine upstream defect exposure.
"""
import pytest
from stock_manager.models import Item, ShopItem, TransferItem
from tests.team.api.conftest import _login_session  # noqa: F401

pytestmark = [pytest.mark.integration]


def test_cross_workflow_request_submit_dispatch_and_readback(live_server, shop1_http, manager_http, seeded_env):
    """WF-01 writes TransferItem -> WF-02 dispatches -> read back Item, ShopItem, TransferItem via API & DB."""
    # WF-01: Shop1 requests 12 keyboards and submits
    assert shop1_http.post(
        f"{live_server.url}/api/transfer/",
        json={"sku": "SKU-KB-001", "transfer_quantity": 12},
        timeout=10,
    ).status_code == 200
    assert shop1_http.post(f"{live_server.url}/api/submit-transfer-request/", timeout=10).status_code == 200

    # Manager reads pending transfers via API and sees SKU-KB-001 (ordered=True)
    pending = manager_http.get(f"{live_server.url}/api/transfer_items/", timeout=10).json()["results"]
    assert any(t["item"]["sku"] == "SKU-KB-001" and t["quantity"] == 12 and t["ordered"] is True for t in pending)

    # WF-02: Manager dispatches 12 keyboards
    assert manager_http.post(
        f"{live_server.url}/api/complete-transfer/",
        json={"sku": "SKU-KB-001", "quantity": 12, "shop_user_id": "sqe_shop1", "cancel": False},
        timeout=10,
    ).status_code == 200

    # Read back via API: warehouse stock == 38, shop stock == 12, pending transfers == 0
    wh_items = manager_http.get(f"{live_server.url}/api/items/?search=SKU-KB-001", timeout=10).json()["results"]
    assert wh_items[0]["quantity"] == 38
    shop_items = shop1_http.get(f"{live_server.url}/api/shop_items/", timeout=10).json()["results"]
    assert any(si["item_sku"] == "SKU-KB-001" and si["quantity"] == 12 for si in shop_items)
    assert len(manager_http.get(f"{live_server.url}/api/transfer_items/", timeout=10).json()["results"]) == 0

    # Subsequent WF-01 request validates against updated balance (38): 39 must fail, 38 must succeed
    assert shop1_http.post(
        f"{live_server.url}/api/transfer/",
        json={"sku": "SKU-KB-001", "transfer_quantity": 39},
        timeout=10,
    ).status_code == 400
    assert shop1_http.post(
        f"{live_server.url}/api/transfer/",
        json={"sku": "SKU-KB-001", "transfer_quantity": 38},
        timeout=10,
    ).status_code == 200


def test_rejected_operations_preserve_shared_record_state(live_server, shop1_http, shop2_http, manager_http, seeded_env):
    """Invalid dispatch, over-stock request, and IDOR cancel must leave all shared records intact."""
    shop1_http.post(
        f"{live_server.url}/api/transfer/",
        json={"sku": "SKU-MS-002", "transfer_quantity": 10},
        timeout=10,
    )
    shop1_http.post(f"{live_server.url}/api/submit-transfer-request/", timeout=10)

    # Shop2 tries IDOR cancel on Shop1's transfer -> 403
    assert shop2_http.post(
        f"{live_server.url}/api/complete-transfer/",
        json={"sku": "SKU-MS-002", "quantity": 10, "shop_user_id": "sqe_shop1", "cancel": True},
        timeout=10,
    ).status_code == 403

    # Manager tries over-stock dispatch (quantity=99 > 25) -> 400
    assert manager_http.post(
        f"{live_server.url}/api/complete-transfer/",
        json={"sku": "SKU-MS-002", "quantity": 99, "shop_user_id": "sqe_shop1", "cancel": False},
        timeout=10,
    ).status_code == 400

    # Read back: TransferItem still ordered=True with qty=10, Item still 25, ShopItem absent
    ti = TransferItem.objects.get(item__sku="SKU-MS-002", shop_user=seeded_env["shop1"])
    assert ti.quantity == 10 and ti.ordered is True
    assert Item.objects.get(sku="SKU-MS-002").quantity == 25
    assert not ShopItem.objects.filter(item__sku="SKU-MS-002", shop_user=seeded_env["shop1"]).exists()


@pytest.mark.xfail(
    strict=True,
    reason="Genuine Upstream Defect DEF-01: Repeated POST /api/complete-transfer/ dispatches stock twice without verifying TransferItem existence.",
)
def test_defect_def01_repeated_dispatch_must_not_double_deduct(live_server, shop1_http, manager_http, seeded_env):
    """FR-11 / BR-03: A repeated identical dispatch must be rejected without deducting warehouse stock twice."""
    shop1_http.post(
        f"{live_server.url}/api/transfer/",
        json={"sku": "SKU-KB-001", "transfer_quantity": 5},
        timeout=10,
    )
    shop1_http.post(f"{live_server.url}/api/submit-transfer-request/", timeout=10)

    payload = {"sku": "SKU-KB-001", "quantity": 5, "shop_user_id": "sqe_shop1", "cancel": False}
    r1 = manager_http.post(f"{live_server.url}/api/complete-transfer/", json=payload, timeout=10)
    assert r1.status_code == 200
    assert Item.objects.get(sku="SKU-KB-001").quantity == 45

    # Repeated identical dispatch request must fail (400/404) and NOT deduct another 5 units
    r2 = manager_http.post(f"{live_server.url}/api/complete-transfer/", json=payload, timeout=10)
    assert r2.status_code in (400, 404)
    assert Item.objects.get(sku="SKU-KB-001").quantity == 45
    assert ShopItem.objects.get(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).quantity == 5


@pytest.mark.xfail(
    strict=True,
    reason="Genuine Upstream Defect DEF-02: POST /api/transfer/ allows transferring a soft-deleted (is_active=False) item.",
)
def test_defect_def02_soft_deleted_item_must_not_be_transferable(live_server, shop1_http, seeded_env):
    """FR-06 / BR-05: Soft-deleted item (SKU-INACT-006, is_active=False) must be rejected."""
    resp = shop1_http.post(
        f"{live_server.url}/api/transfer/",
        json={"sku": "SKU-INACT-006", "transfer_quantity": 2},
        timeout=10,
    )
    assert resp.status_code in (400, 404)
    assert not TransferItem.objects.filter(item__sku="SKU-INACT-006").exists()


@pytest.mark.xfail(
    strict=True,
    reason="Genuine Upstream Defect DEF-03: Shop user can cancel an already-submitted (ordered=True) transfer, contradicting README.md.",
)
def test_defect_def03_shop_user_cannot_cancel_submitted_transfer(live_server, shop1_http, seeded_env):
    """FR-09 / BR-03: Per README.md, shop users may only cancel prior to sending the request."""
    shop1_http.post(
        f"{live_server.url}/api/transfer/",
        json={"sku": "SKU-KB-001", "transfer_quantity": 3},
        timeout=10,
    )
    shop1_http.post(f"{live_server.url}/api/submit-transfer-request/", timeout=10)

    resp = shop1_http.post(
        f"{live_server.url}/api/complete-transfer/",
        json={"sku": "SKU-KB-001", "quantity": 3, "shop_user_id": "sqe_shop1", "cancel": True},
        timeout=10,
    )
    assert resp.status_code in (400, 403)
    assert TransferItem.objects.filter(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"], ordered=True).exists()
