"""
White-box unit tests for stock_manager.views (business-rule functions and viewsets).
Targets 100% statement and branch coverage of stock_manager/views.py (Phase 6).
Covers BR-01 through BR-05, valid/invalid paths, boundaries, exceptions, and state transitions.
"""
from decimal import Decimal
from unittest.mock import patch
import pytest

from stock_manager.models import Admin, Item, ShopItem, TransferItem
from stock_manager.views import transfer_to_shop


pytestmark = [pytest.mark.unit, pytest.mark.django_db]


class TestTransferToShopBusinessLogic:
    """Direct white-box tests on core server-side function transfer_to_shop()."""

    def test_edit_locked_blocks_non_manager(self, admin_config, sample_item, shop_user1):
        admin_config.edit_lock = True
        admin_config.save()
        with pytest.raises(ValueError, match="Transfers are disabled"):
            transfer_to_shop(sample_item, shop_user1, 1, complete=False, cancel=False, manager=False)

    def test_edit_locked_allows_manager_dispatch(self, admin_config, sample_item, shop_user1):
        admin_config.edit_lock = True
        admin_config.save()
        TransferItem.objects.create(shop_user=shop_user1, item=sample_item, quantity=3, ordered=True)
        transfer_to_shop(sample_item, shop_user1.id, 3, complete=True, cancel=False, manager=True)
        sample_item.refresh_from_db()
        assert sample_item.quantity == 17
        assert ShopItem.objects.get(shop_user=shop_user1, item=sample_item).quantity == 3
        assert not TransferItem.objects.filter(shop_user=shop_user1, item=sample_item).exists()

    def test_cancel_deletes_transfer_without_stock_change(self, admin_config, sample_item, shop_user1):
        TransferItem.objects.create(shop_user=shop_user1, item=sample_item, quantity=5, ordered=False)
        transfer_to_shop(sample_item, shop_user1.id, 0, complete=True, cancel=True, manager=True)
        sample_item.refresh_from_db()
        assert sample_item.quantity == 20
        assert not TransferItem.objects.filter(shop_user=shop_user1, item=sample_item).exists()

    @pytest.mark.parametrize("bad_qty", [0, -1, -100])
    def test_non_positive_quantity_raises(self, admin_config, sample_item, shop_user1, bad_qty):
        with pytest.raises(ValueError, match="greater than zero"):
            transfer_to_shop(sample_item, shop_user1, bad_qty)

    def test_exceeding_stock_raises(self, admin_config, sample_item, shop_user1):
        with pytest.raises(ValueError, match="Not enough stock"):
            transfer_to_shop(sample_item, shop_user1, sample_item.quantity + 1)

    def test_create_and_amend_pending_transfer(self, admin_config, sample_item, shop_user1):
        transfer_to_shop(sample_item, shop_user1, 4, complete=False)
        ti = TransferItem.objects.get(shop_user=shop_user1, item=sample_item)
        assert ti.quantity == 4 and ti.ordered is False

        # Amend to exact upper boundary (item.quantity)
        transfer_to_shop(sample_item, shop_user1, sample_item.quantity, complete=False)
        ti.refresh_from_db()
        assert ti.quantity == sample_item.quantity

    def test_amend_already_ordered_raises_lookup_error(self, admin_config, sample_item, shop_user1):
        TransferItem.objects.create(shop_user=shop_user1, item=sample_item, quantity=2, ordered=True)
        with pytest.raises(LookupError, match="already been ordered"):
            transfer_to_shop(sample_item, shop_user1, 5, complete=False)

    def test_dispatch_without_submitted_transfer_raises_lookup_error(self, admin_config, sample_item, shop_user1):
        with pytest.raises(LookupError, match="No submitted transfer request"):
            transfer_to_shop(sample_item, shop_user1.id, 5, complete=True, manager=True)
        assert Item.objects.get(pk=sample_item.pk).quantity == 20

    def test_dispatch_concurrent_race_condition_zero_rows_updated(self, admin_config, sample_item, shop_user1):
        # Simulate another transaction depleting warehouse stock after item was loaded in memory
        TransferItem.objects.create(shop_user=shop_user1, item=sample_item, quantity=10, ordered=True)
        Item.objects.filter(pk=sample_item.pk).update(quantity=2)
        with pytest.raises(ValueError, match="Not enough stock to transfer"):
            transfer_to_shop(sample_item, shop_user1.id, 10, complete=True, manager=True)
        assert Item.objects.get(pk=sample_item.pk).quantity == 2
        assert not ShopItem.objects.filter(shop_user=shop_user1, item=sample_item).exists()


class TestWorkflowViewEndpointsWhiteBox:
    """White-box unit tests covering every branch in stock_manager/views.py endpoints."""

    def test_index_and_get_user_and_app_config(self, api_client, shop_user1, admin_config):
        # Unauthenticated /auth/user/ is blocked by DRF global IsAuthenticated (403)
        resp_unauth = api_client.get("/auth/user/")
        assert resp_unauth.status_code == 403

        api_client.force_authenticate(user=shop_user1)
        resp_user = api_client.get("/auth/user/")
        assert resp_user.status_code == 200
        assert resp_user.data["username"] == shop_user1.username

        resp_cfg = api_client.get("/api/app_config/")
        assert resp_cfg.status_code == 200
        assert resp_cfg.data["records_per_page"] == 25

        # Dashboard HTML requires Django session login
        api_client.force_login(shop_user1)
        resp_idx = api_client.get("/")
        assert resp_idx.status_code == 200

    def test_edit_lock_endpoints(self, api_client, manager_user, shop_user1, admin_config):
        api_client.force_authenticate(user=shop_user1)
        assert api_client.get("/api/get_edit_lock_status/").data == {"edit_lock": False}
        assert api_client.post("/api/set_edit_lock_status/", {"edit_lock_status": True}, format="json").status_code == 403

        api_client.force_authenticate(user=manager_user)
        resp = api_client.post("/api/set_edit_lock_status/", {"edit_lock_status": True}, format="json")
        assert resp.status_code == 200 and resp.data == {"edit_lock": True}
        assert api_client.get("/api/get_edit_lock_status/").data == {"edit_lock": True}

    def test_transfer_item_all_branches(self, api_client, manager_user, shop_user1, sample_item, admin_config):
        # 1. Edit locked -> 403
        admin_config.edit_lock = True
        admin_config.save()
        api_client.force_authenticate(user=shop_user1)
        assert api_client.post("/api/transfer/", {"sku": sample_item.sku, "transfer_quantity": 1}, format="json").status_code == 403
        admin_config.edit_lock = False
        admin_config.save()

        # 2. Non-shop user (manager) -> 403
        api_client.force_authenticate(user=manager_user)
        assert api_client.post("/api/transfer/", {"sku": sample_item.sku, "transfer_quantity": 1}, format="json").status_code == 403

        # 3. Invalid non-int quantity -> 400
        api_client.force_authenticate(user=shop_user1)
        assert api_client.post("/api/transfer/", {"sku": sample_item.sku, "transfer_quantity": "abc"}, format="json").status_code == 400

        # 4. Zero/negative quantity -> 400
        assert api_client.post("/api/transfer/", {"sku": sample_item.sku, "transfer_quantity": 0}, format="json").status_code == 400

        # 5. Nonexistent SKU -> 404
        assert api_client.post("/api/transfer/", {"sku": "NO-SUCH-SKU", "transfer_quantity": 1}, format="json").status_code == 404

        # 6. Business-rule ValueError (exceeds stock) -> 400
        assert api_client.post("/api/transfer/", {"sku": sample_item.sku, "transfer_quantity": 999}, format="json").status_code == 400

        # 7. Unexpected exception -> 400 (non-leaking)
        with patch("stock_manager.views.transfer_to_shop", side_effect=RuntimeError("boom")):
            resp_err = api_client.post("/api/transfer/", {"sku": sample_item.sku, "transfer_quantity": 1}, format="json")
            assert resp_err.status_code == 400
            assert "unexpected error" in resp_err.data["detail"].lower()

        # 8. Happy path -> 200
        resp_ok = api_client.post("/api/transfer/", {"sku": sample_item.sku, "transfer_quantity": 3}, format="json")
        assert resp_ok.status_code == 200

    def test_submit_transfer_request_all_branches(self, api_client, shop_user1, sample_item, admin_config):
        api_client.force_authenticate(user=shop_user1)

        # 1. Edit locked -> 403
        admin_config.edit_lock = True
        admin_config.save()
        assert api_client.post("/api/submit-transfer-request/").status_code == 403
        admin_config.edit_lock = False
        admin_config.save()

        # 2. No pending items -> 400
        assert api_client.post("/api/submit-transfer-request/").status_code == 400

        # 3. Unexpected exception -> 400
        TransferItem.objects.create(shop_user=shop_user1, item=sample_item, quantity=2, ordered=False)
        with patch("stock_manager.views.SendEmail.compose", side_effect=RuntimeError("mail fail")):
            assert api_client.post("/api/submit-transfer-request/").status_code == 400

        # 4. Happy path -> 200
        resp_ok = api_client.post("/api/submit-transfer-request/")
        assert resp_ok.status_code == 200
        assert TransferItem.objects.get(shop_user=shop_user1, item=sample_item).ordered is True

    def test_complete_transfer_all_branches(self, api_client, manager_user, shop_user1, shop_user2, sample_item, admin_config):
        # 1. Unknown shop_user_id -> 400
        api_client.force_authenticate(user=manager_user)
        assert api_client.post(
            "/api/complete-transfer/",
            {"sku": sample_item.sku, "quantity": 1, "shop_user_id": "ghost_user", "cancel": False},
            format="json",
        ).status_code == 400

        # 2. Non-manager dispatch -> 403
        api_client.force_authenticate(user=shop_user1)
        assert api_client.post(
            "/api/complete-transfer/",
            {"sku": sample_item.sku, "quantity": 1, "shop_user_id": shop_user1.username, "cancel": False},
            format="json",
        ).status_code == 403

        # 3. Non-manager cancel another user's transfer -> 403
        assert api_client.post(
            "/api/complete-transfer/",
            {"sku": sample_item.sku, "quantity": 1, "shop_user_id": shop_user2.username, "cancel": True},
            format="json",
        ).status_code == 403

        # 4. Non-manager cancel own transfer -> 200
        TransferItem.objects.create(shop_user=shop_user1, item=sample_item, quantity=2, ordered=False)
        assert api_client.post(
            "/api/complete-transfer/",
            {"sku": sample_item.sku, "quantity": 0, "shop_user_id": shop_user1.username, "cancel": True},
            format="json",
        ).status_code == 200

        # 5. Manager invalid non-int & non-positive quantity -> 400
        api_client.force_authenticate(user=manager_user)
        assert api_client.post(
            "/api/complete-transfer/",
            {"sku": sample_item.sku, "quantity": "bad", "shop_user_id": shop_user1.username, "cancel": False},
            format="json",
        ).status_code == 400
        assert api_client.post(
            "/api/complete-transfer/",
            {"sku": sample_item.sku, "quantity": 0, "shop_user_id": shop_user1.username, "cancel": False},
            format="json",
        ).status_code == 400

        # 6. Nonexistent SKU -> 404
        assert api_client.post(
            "/api/complete-transfer/",
            {"sku": "MISSING-SKU", "quantity": 1, "shop_user_id": shop_user1.username, "cancel": False},
            format="json",
        ).status_code == 404

        # 7. ValueError (exceeds stock) -> 400
        assert api_client.post(
            "/api/complete-transfer/",
            {"sku": sample_item.sku, "quantity": 999, "shop_user_id": shop_user1.username, "cancel": False},
            format="json",
        ).status_code == 400

        # 8. Unexpected exception (cancelling non-existent TransferItem) -> 400
        assert api_client.post(
            "/api/complete-transfer/",
            {"sku": sample_item.sku, "quantity": 1, "shop_user_id": shop_user1.username, "cancel": True},
            format="json",
        ).status_code == 400

        # 9. Happy path dispatch -> 200
        TransferItem.objects.create(shop_user=shop_user1, item=sample_item, quantity=4, ordered=True)
        resp = api_client.post(
            "/api/complete-transfer/",
            {"sku": sample_item.sku, "quantity": 4, "shop_user_id": shop_user1.username, "cancel": False},
            format="json",
        )
        assert resp.status_code == 200
        sample_item.refresh_from_db()
        assert sample_item.quantity == 16

    def test_item_shop_transfer_viewsets_and_excel_gates(
        self, api_client, manager_user, shop_user1, plain_user, sample_item, inactive_item, admin_config
    ):
        # ItemViewSet CRUD + reactivation + search + ordering
        api_client.force_authenticate(user=shop_user1)
        assert api_client.post("/api/items/", {"sku": "X", "description": "X", "retail_price": "1.00", "quantity": 1}, format="json").status_code == 403
        assert api_client.put(f"/api/items/{sample_item.sku}/", {"sku": sample_item.sku, "description": "New"}, format="json").status_code == 403
        assert api_client.delete(f"/api/items/{sample_item.sku}/").status_code == 403

        api_client.force_authenticate(user=manager_user)
        # Search & ordering branches for ItemViewSet
        for params in [
            "", "?search=Keyboard", "?ordering=sku", "?ordering=-sku",
            "?ordering=quantity", "?ordering=-quantity", "?ordering=description", "?ordering=-description",
        ]:
            assert api_client.get(f"/api/items/{params}").status_code == 200

        # Create new item, missing SKU branch (69->84), duplicate active SKU, reactivate inactive SKU
        assert api_client.post(
            "/api/items/", {"description": "Missing SKU", "retail_price": "10.00", "quantity": 5}, format="json"
        ).status_code == 400
        assert api_client.post(
            "/api/items/", {"sku": "NEW-1", "description": "New", "retail_price": "10.00", "quantity": 5}, format="json"
        ).status_code == 201
        assert api_client.post(
            "/api/items/", {"sku": sample_item.sku, "description": "Dup", "retail_price": "10.00", "quantity": 5}, format="json"
        ).status_code == 400
        assert api_client.post(
            "/api/items/", {"sku": inactive_item.sku, "description": "Bad", "retail_price": "-5", "quantity": 1}, format="json"
        ).status_code == 400
        assert api_client.post(
            "/api/items/", {"sku": inactive_item.sku, "description": "Reactivated", "retail_price": "15.00", "quantity": 5}, format="json"
        ).status_code == 200

        # Destroy existing & missing SKU
        assert api_client.delete(f"/api/items/{inactive_item.sku}/").status_code == 204
        assert api_client.delete("/api/items/DOES-NOT-EXIST/").status_code == 404

        # Update missing, inactive (invalid + valid), active (invalid + valid)
        assert api_client.put(f"/api/items/{sample_item.sku}/", {"sku": "NOPE", "description": "X"}, format="json").status_code == 404
        assert api_client.put(f"/api/items/{inactive_item.sku}/", {"sku": inactive_item.sku, "quantity": -1}, format="json").status_code == 400
        assert api_client.put(f"/api/items/{inactive_item.sku}/", {"sku": inactive_item.sku, "description": "Back"}, format="json").status_code == 200
        assert api_client.put(f"/api/items/{sample_item.sku}/", {"sku": sample_item.sku, "quantity": -5}, format="json").status_code == 400
        assert api_client.put(f"/api/items/{sample_item.sku}/", {"sku": sample_item.sku, "description": "Updated KB"}, format="json").status_code == 200

        # ShopItemViewSet search & ordering branches
        ShopItem.objects.create(shop_user=shop_user1, item=sample_item, quantity=3)
        api_client.force_authenticate(user=shop_user1)
        for params in [
            "", "?search=KB", "?ordering=sku", "?ordering=-sku",
            "?ordering=quantity", "?ordering=-quantity", "?ordering=item__description", "?ordering=-item__description",
        ]:
            assert api_client.get(f"/api/shop_items/{params}").status_code == 200

        # TransferItemViewSet search & ordering branches (shop_user + manager)
        TransferItem.objects.create(shop_user=shop_user1, item=sample_item, quantity=2, ordered=True)
        for params in [
            "", "?search=KB", "?ordering=sku", "?ordering=-sku",
            "?ordering=quantity", "?ordering=-quantity", "?ordering=item__description", "?ordering=-item__description",
        ]:
            assert api_client.get(f"/api/transfer_items/{params}").status_code == 200
        api_client.force_authenticate(user=manager_user)
        assert api_client.get("/api/transfer_items/").status_code == 200

        # Excel export & import permission/config gates
        api_client.force_authenticate(user=plain_user)
        assert api_client.get("/api/export_data/").status_code == 403
        assert api_client.post("/api/import_data/").status_code == 403

        api_client.force_authenticate(user=manager_user)
        assert api_client.get("/api/export_data/").status_code == 200
        admin_config.allow_uploads = False
        admin_config.save()
        assert api_client.post("/api/import_data/").status_code == 400
        admin_config.allow_uploads = True
        admin_config.save()
        with patch("stock_manager.views.SpreadsheetTools.handle_excel_upload") as mock_up:
            from rest_framework.response import Response
            mock_up.return_value = Response({"detail": "ok"}, status=200)
            assert api_client.post("/api/import_data/").status_code == 200
