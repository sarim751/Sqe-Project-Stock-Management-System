"""
Black-Box API Decision Table & State Transition Tests (Phase 7.4 & 7.5).
Asserts both HTTP responses and persisted SQLite state after every allowed and disallowed operation.
"""
import pytest
from stock_manager.models import Admin, Item, ShopItem, TransferItem

pytestmark = [pytest.mark.api]


class TestDecisionTableAPI:
    """Decision table testing for BR-02 (edit_lock x role) and BR-04 (role x cancel x owner)."""

    @pytest.mark.parametrize(
        "rule_id,edit_lock,role,expected_status",
        [
            ("DT-BR02-R1", False, "shop1", 200),
            ("DT-BR02-R2", True, "shop1", 403),
            ("DT-BR02-R3", False, "manager", 403),
            ("DT-BR02-R4", True, "manager", 403),
        ],
    )
    def test_dt_transfer_edit_lock_and_role(
        self, live_server, shop1_http, manager_http, seeded_env, rule_id, edit_lock, role, expected_status
    ):
        Admin.objects.filter(id=1).update(edit_lock=edit_lock)
        client = shop1_http if role == "shop1" else manager_http
        resp = client.post(
            f"{live_server.url}/api/transfer/",
            json={"sku": "SKU-KB-001", "transfer_quantity": 3},
            timeout=10,
        )
        assert resp.status_code == expected_status, f"{rule_id}: {resp.text}"
        if expected_status == 200:
            assert TransferItem.objects.filter(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).exists()
        else:
            assert not TransferItem.objects.filter(item__sku="SKU-KB-001").exists()


class TestStateTransitionAPI:
    """State transition tests covering every allowed and >=1 disallowed transition per state."""

    def test_st_no_transfer_disallowed_submit_and_cancel(self, live_server, shop1_http, manager_http, seeded_env):
        # NoTransfer -> Submit (Disallowed)
        r_sub = shop1_http.post(f"{live_server.url}/api/submit-transfer-request/", timeout=10)
        assert r_sub.status_code == 400
        assert TransferItem.objects.count() == 0

        # NoTransfer -> Cancel (Disallowed)
        r_can = manager_http.post(
            f"{live_server.url}/api/complete-transfer/",
            json={"sku": "SKU-KB-001", "quantity": 1, "shop_user_id": "sqe_shop1", "cancel": True},
            timeout=10,
        )
        assert r_can.status_code == 400
        assert Item.objects.get(sku="SKU-KB-001").quantity == 50

    def test_st_full_happy_lifecycle_and_amend_rejection(self, live_server, shop1_http, manager_http, seeded_env):
        # 1. NoTransfer -> Pending (Allowed)
        r1 = shop1_http.post(
            f"{live_server.url}/api/transfer/",
            json={"sku": "SKU-KB-001", "transfer_quantity": 4},
            timeout=10,
        )
        assert r1.status_code == 200
        ti = TransferItem.objects.get(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"])
        assert ti.quantity == 4 and ti.ordered is False

        # 2. Pending -> Pending (Amend quantity — Allowed)
        r2 = shop1_http.post(
            f"{live_server.url}/api/transfer/",
            json={"sku": "SKU-KB-001", "transfer_quantity": 6},
            timeout=10,
        )
        assert r2.status_code == 200
        ti.refresh_from_db()
        assert ti.quantity == 6 and ti.ordered is False

        # 3. Pending -> Dispatched by shop_user (Disallowed — 403)
        r_bad_disp = shop1_http.post(
            f"{live_server.url}/api/complete-transfer/",
            json={"sku": "SKU-KB-001", "quantity": 6, "shop_user_id": "sqe_shop1", "cancel": False},
            timeout=10,
        )
        assert r_bad_disp.status_code == 403
        assert Item.objects.get(sku="SKU-KB-001").quantity == 50

        # 4. Pending -> Submitted (Allowed)
        r3 = shop1_http.post(f"{live_server.url}/api/submit-transfer-request/", timeout=10)
        assert r3.status_code == 200
        ti.refresh_from_db()
        assert ti.ordered is True

        # 5. Submitted -> Amend (Disallowed — 400)
        r_amend = shop1_http.post(
            f"{live_server.url}/api/transfer/",
            json={"sku": "SKU-KB-001", "transfer_quantity": 9},
            timeout=10,
        )
        assert r_amend.status_code == 400
        ti.refresh_from_db()
        assert ti.quantity == 6  # Original quantity preserved

        # 6. Submitted -> Repeated Submit (Disallowed — 400)
        r_resub = shop1_http.post(f"{live_server.url}/api/submit-transfer-request/", timeout=10)
        assert r_resub.status_code == 400

        # 7. Submitted -> Dispatched by Manager (Allowed)
        r4 = manager_http.post(
            f"{live_server.url}/api/complete-transfer/",
            json={"sku": "SKU-KB-001", "quantity": 6, "shop_user_id": "sqe_shop1", "cancel": False},
            timeout=10,
        )
        assert r4.status_code == 200
        assert not TransferItem.objects.filter(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).exists()
        assert Item.objects.get(sku="SKU-KB-001").quantity == 44
        assert ShopItem.objects.get(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).quantity == 6

    def test_st_pending_to_cancelled_and_repeated_cancel(self, live_server, shop1_http, seeded_env):
        shop1_http.post(
            f"{live_server.url}/api/transfer/",
            json={"sku": "SKU-MS-002", "transfer_quantity": 5},
            timeout=10,
        )
        # Pending -> Cancelled (Allowed for owning shop user)
        r1 = shop1_http.post(
            f"{live_server.url}/api/complete-transfer/",
            json={"sku": "SKU-MS-002", "quantity": 5, "shop_user_id": "sqe_shop1", "cancel": True},
            timeout=10,
        )
        assert r1.status_code == 200
        assert not TransferItem.objects.filter(item__sku="SKU-MS-002").exists()
        assert Item.objects.get(sku="SKU-MS-002").quantity == 25

        # Cancelled -> Repeated Cancel (Disallowed — 400)
        r2 = shop1_http.post(
            f"{live_server.url}/api/complete-transfer/",
            json={"sku": "SKU-MS-002", "quantity": 5, "shop_user_id": "sqe_shop1", "cancel": True},
            timeout=10,
        )
        assert r2.status_code == 400
        assert Item.objects.get(sku="SKU-MS-002").quantity == 25
