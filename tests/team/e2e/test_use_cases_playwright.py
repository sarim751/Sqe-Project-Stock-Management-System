"""
Phase 9.2 — Automated Playwright (Chromium) End-to-End Use Case Tests.
Implements all 30 distinct flows across 6 Use Cases (2 per group member:
1 Main + 2 Alternative + 2 Exception per Use Case), with visible UI assertions
and persistent database read-back postconditions.
"""
from pathlib import Path
import pytest
from playwright.sync_api import expect

from stock_manager.models import Admin, Item, ShopItem, TransferItem
from tests.team.api.conftest import seeded_env  # noqa: F401

pytestmark = [pytest.mark.e2e]

SHOT_DIR = Path(__file__).resolve().parent.parent.parent.parent / "evidence" / "playwright" / "screenshots"


def _login(page, base_url: str, username: str, password: str):
    page.goto(f"{base_url}/accounts/login/")
    page.locator('input[name="username"]').fill(username)
    page.locator('input[name="password"]').fill(password)
    page.locator('button[type="submit"]').click()
    expect(page.locator("#userStatus")).to_contain_text(f"Hello {username}", timeout=10000)
    # Wait for initial dashboard AJAX fan-out (tailor_dashboard -> setEditLockStatus -> fetchItems)
    # to settle so subsequent form edits are never overwritten by a late table refresh.
    page.wait_for_load_state("networkidle")


# =============================================================================
# UC-01 (Member 1 — 24I-3069): Request & Amend Stock Transfer (WF-01)
# =============================================================================
class TestUC01RequestAndAmendTransfer:
    def test_uc01_main_request_valid_transfer(self, page, live_server, seeded_env):
        SHOT_DIR.mkdir(parents=True, exist_ok=True)
        _login(page, live_server.url, "sqe_shop1", "SqeShop1#2026!")
        inp = page.locator('input.xferQntField[data-sku="SKU-KB-001"]')
        expect(inp).to_be_visible(timeout=10000)
        inp.fill("8")
        inp.blur()
        row = page.locator('#itemTable3 tr[data-sku="SKU-KB-001"]')
        expect(row).to_be_visible(timeout=10000)
        expect(row).to_have_attribute("data-quantity", "8")
        page.screenshot(path=str(SHOT_DIR / "uc01_main_pending.png"))
        ti = TransferItem.objects.get(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"])
        assert ti.quantity == 8 and ti.ordered is False
        assert Item.objects.get(sku="SKU-KB-001").quantity == 50

    def test_uc01_alt1_amend_pending_quantity_before_submit(self, page, live_server, seeded_env):
        _login(page, live_server.url, "sqe_shop1", "SqeShop1#2026!")
        inp = page.locator('input.xferQntField[data-sku="SKU-KB-001"]')
        expect(inp).to_be_visible(timeout=10000)
        inp.fill("5")
        inp.blur()
        expect(page.locator('#itemTable3 tr[data-sku="SKU-KB-001"][data-quantity="5"]')).to_be_visible(timeout=10000)
        inp.fill("12")
        inp.blur()
        expect(page.locator('#itemTable3 tr[data-sku="SKU-KB-001"][data-quantity="12"]')).to_be_visible(timeout=10000)
        assert TransferItem.objects.get(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).quantity == 12

    def test_uc01_alt2_search_warehouse_then_request(self, page, live_server, seeded_env):
        _login(page, live_server.url, "sqe_shop1", "SqeShop1#2026!")
        expect(page.locator('#itemTable1 tr')).not_to_have_count(0, timeout=10000)
        page.locator("#searchBox1").fill("Wireless Mouse")
        page.locator("#searchBox1").dispatch_event("keyup")
        inp = page.locator('input.xferQntField[data-sku="SKU-MS-002"]')
        expect(inp).to_be_visible(timeout=10000)
        inp.fill("4")
        inp.blur()
        expect(page.locator('#itemTable3 tr[data-sku="SKU-MS-002"]')).to_be_visible(timeout=10000)
        assert TransferItem.objects.get(item__sku="SKU-MS-002", shop_user=seeded_env["shop1"]).quantity == 4

    def test_uc01_exc1_over_stock_quantity_rejected_with_alert(self, page, live_server, seeded_env):
        _login(page, live_server.url, "sqe_shop1", "SqeShop1#2026!")
        inp = page.locator('input.xferQntField[data-sku="SKU-KB-001"]')
        expect(inp).to_be_visible(timeout=10000)
        with page.expect_event("dialog", timeout=10000) as ev:
            inp.fill("51")
            inp.blur()
        assert "not enough stock" in ev.value.message.lower()
        ev.value.accept()
        assert not TransferItem.objects.filter(item__sku="SKU-KB-001").exists()

    def test_uc01_exc2_transfer_blocked_when_maintenance_mode_on(self, page, live_server, seeded_env):
        Admin.objects.filter(id=1).update(edit_lock=True)
        _login(page, live_server.url, "sqe_shop1", "SqeShop1#2026!")
        expect(page.locator(".maintenanceMode")).to_be_visible(timeout=10000)
        inp = page.locator('input.xferQntField[data-sku="SKU-KB-001"]')
        expect(inp).to_be_disabled(timeout=10000)
        assert TransferItem.objects.count() == 0


# =============================================================================
# UC-02 (Member 1 — 24I-3069): Submit Pending Stock Transfer Request (WF-01)
# =============================================================================
class TestUC02SubmitTransferRequest:
    def test_uc02_main_submit_single_pending_transfer(self, page, live_server, seeded_env):
        TransferItem.objects.create(shop_user=seeded_env["shop1"], item=seeded_env["items"]["SKU-KB-001"], quantity=6, ordered=False)
        _login(page, live_server.url, "sqe_shop1", "SqeShop1#2026!")
        expect(page.locator('#itemTable3 tr[data-sku="SKU-KB-001"][data-ordered="false"]')).to_be_visible(timeout=10000)
        page.locator("#submitTransferRequest").click()
        ordered_row = page.locator('#itemTable3 tr[data-sku="SKU-KB-001"][data-ordered="true"]')
        expect(ordered_row).to_be_visible(timeout=10000)
        expect(page.locator("#deleteButton-SKU-KB-001")).to_be_disabled()
        assert TransferItem.objects.get(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).ordered is True

    def test_uc02_alt1_submit_multiple_pending_transfers_batch(self, page, live_server, seeded_env):
        TransferItem.objects.create(shop_user=seeded_env["shop1"], item=seeded_env["items"]["SKU-KB-001"], quantity=3, ordered=False)
        TransferItem.objects.create(shop_user=seeded_env["shop1"], item=seeded_env["items"]["SKU-MS-002"], quantity=2, ordered=False)
        _login(page, live_server.url, "sqe_shop1", "SqeShop1#2026!")
        expect(page.locator("#itemTable3 tr")).to_have_count(2, timeout=10000)
        page.locator("#submitTransferRequest").click()
        expect(page.locator('#itemTable3 tr[data-ordered="true"]')).to_have_count(2, timeout=10000)
        assert TransferItem.objects.filter(shop_user=seeded_env["shop1"], ordered=True).count() == 2

    def test_uc02_alt2_refresh_transfers_pending_preserves_submitted_state(self, page, live_server, seeded_env):
        TransferItem.objects.create(shop_user=seeded_env["shop1"], item=seeded_env["items"]["SKU-KB-001"], quantity=4, ordered=True)
        _login(page, live_server.url, "sqe_shop1", "SqeShop1#2026!")
        page.locator("#refreshTransfersPending").click()
        expect(page.locator('#itemTable3 tr[data-sku="SKU-KB-001"][data-ordered="true"]')).to_be_visible(timeout=10000)
        assert TransferItem.objects.get(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).ordered is True

    def test_uc02_exc1_submit_with_no_pending_items_shows_alert(self, page, live_server, seeded_env):
        _login(page, live_server.url, "sqe_shop1", "SqeShop1#2026!")
        expect(page.locator("#submitTransferRequest")).to_be_visible(timeout=10000)
        with page.expect_event("dialog", timeout=10000) as ev:
            page.locator("#submitTransferRequest").click()
        assert "no outstanding items" in ev.value.message.lower()
        ev.value.accept()

    def test_uc02_exc2_amend_already_submitted_transfer_rejected(self, page, live_server, seeded_env):
        TransferItem.objects.create(shop_user=seeded_env["shop1"], item=seeded_env["items"]["SKU-KB-001"], quantity=5, ordered=True)
        _login(page, live_server.url, "sqe_shop1", "SqeShop1#2026!")
        inp = page.locator('input.xferQntField[data-sku="SKU-KB-001"]')
        expect(inp).to_be_visible(timeout=10000)
        with page.expect_event("dialog", timeout=10000) as ev:
            inp.fill("9")
            inp.blur()
        assert "already been ordered" in ev.value.message.lower()
        ev.value.accept()
        assert TransferItem.objects.get(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).quantity == 5


# =============================================================================
# UC-03 (Member 2 — 24I-3124): Dispatch Submitted Stock Transfer (WF-02)
# =============================================================================
class TestUC03DispatchTransfer:
    def test_uc03_main_manager_dispatches_ordered_transfer(self, page, live_server, seeded_env):
        SHOT_DIR.mkdir(parents=True, exist_ok=True)
        TransferItem.objects.create(shop_user=seeded_env["shop1"], item=seeded_env["items"]["SKU-KB-001"], quantity=10, ordered=True)
        _login(page, live_server.url, "sqe_manager", "SqeManager#2026!")
        btn = page.locator("#dispatchButton-SKU-KB-001")
        expect(btn).to_be_visible(timeout=10000)
        with page.expect_response(lambda r: "/api/complete-transfer/" in r.url and r.status == 200, timeout=10000):
            btn.click()
        expect(page.locator('#itemTable3 tr[data-sku="SKU-KB-001"]')).to_have_count(0, timeout=10000)
        page.screenshot(path=str(SHOT_DIR / "uc03_main_dispatched.png"))
        assert Item.objects.get(sku="SKU-KB-001").quantity == 40
        assert ShopItem.objects.get(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).quantity == 10
        assert not TransferItem.objects.filter(item__sku="SKU-KB-001").exists()

    def test_uc03_alt1_manager_adjusts_quantity_before_dispatch(self, page, live_server, seeded_env):
        TransferItem.objects.create(shop_user=seeded_env["shop1"], item=seeded_env["items"]["SKU-KB-001"], quantity=10, ordered=True)
        _login(page, live_server.url, "sqe_manager", "SqeManager#2026!")
        qty_field = page.locator("#quantity3-SKU-KB-001")
        expect(qty_field).to_be_visible(timeout=10000)
        qty_field.fill("7")
        qty_field.blur()
        with page.expect_response(lambda r: "/api/complete-transfer/" in r.url and r.status == 200, timeout=10000):
            page.locator("#dispatchButton-SKU-KB-001").click()
        expect(page.locator('#itemTable3 tr[data-sku="SKU-KB-001"]')).to_have_count(0, timeout=10000)
        assert Item.objects.get(sku="SKU-KB-001").quantity == 43
        assert ShopItem.objects.get(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).quantity == 7

    def test_uc03_alt2_manager_dispatches_while_maintenance_mode_on(self, page, live_server, seeded_env):
        TransferItem.objects.create(shop_user=seeded_env["shop1"], item=seeded_env["items"]["SKU-MS-002"], quantity=5, ordered=True)
        _login(page, live_server.url, "sqe_manager", "SqeManager#2026!")
        expect(page.locator("#dispatchButton-SKU-MS-002")).to_be_visible(timeout=10000)
        with page.expect_response(lambda r: "/api/set_edit_lock_status/" in r.url and r.status == 200, timeout=10000):
            page.locator("#updateModeSwitch").click()
        expect(page.locator(".maintenanceMode")).to_be_visible(timeout=10000)
        with page.expect_response(lambda r: "/api/complete-transfer/" in r.url and r.status == 200, timeout=10000):
            page.locator("#dispatchButton-SKU-MS-002").click()
        expect(page.locator('#itemTable3 tr[data-sku="SKU-MS-002"]')).to_have_count(0, timeout=10000)
        assert Item.objects.get(sku="SKU-MS-002").quantity == 20

    def test_uc03_exc1_manager_over_stock_dispatch_rejected(self, page, live_server, seeded_env):
        dialogs = []
        page.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))
        TransferItem.objects.create(shop_user=seeded_env["shop1"], item=seeded_env["items"]["SKU-KB-001"], quantity=5, ordered=True)
        _login(page, live_server.url, "sqe_manager", "SqeManager#2026!")
        qty_field = page.locator("#quantity3-SKU-KB-001")
        expect(qty_field).to_be_visible(timeout=10000)
        qty_field.fill("99")
        qty_field.blur()
        with page.expect_response(lambda r: "/api/complete-transfer/" in r.url, timeout=10000):
            page.locator("#dispatchButton-SKU-KB-001").click()
        page.wait_for_timeout(200)
        assert any("not enough stock" in m.lower() for m in dialogs)
        assert Item.objects.get(sku="SKU-KB-001").quantity == 50

    def test_uc03_exc2_manager_zero_quantity_dispatch_rejected(self, page, live_server, seeded_env):
        dialogs = []
        page.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))
        TransferItem.objects.create(shop_user=seeded_env["shop1"], item=seeded_env["items"]["SKU-KB-001"], quantity=5, ordered=True)
        _login(page, live_server.url, "sqe_manager", "SqeManager#2026!")
        qty_field = page.locator("#quantity3-SKU-KB-001")
        expect(qty_field).to_be_visible(timeout=10000)
        qty_field.fill("0")
        qty_field.blur()
        with page.expect_response(lambda r: "/api/complete-transfer/" in r.url, timeout=10000):
            page.locator("#dispatchButton-SKU-KB-001").click()
        page.wait_for_timeout(200)
        assert any("positive integer" in m.lower() for m in dialogs)
        assert Item.objects.get(sku="SKU-KB-001").quantity == 50


# =============================================================================
# UC-04 (Member 2 — 24I-3124): Cancel Stock Transfer (WF-02)
# =============================================================================
class TestUC04CancelTransfer:
    def test_uc04_main_shop_user_cancels_own_unsubmitted_transfer(self, page, live_server, seeded_env):
        TransferItem.objects.create(shop_user=seeded_env["shop1"], item=seeded_env["items"]["SKU-KB-001"], quantity=4, ordered=False)
        _login(page, live_server.url, "sqe_shop1", "SqeShop1#2026!")
        btn = page.locator("#deleteButton-SKU-KB-001")
        expect(btn).to_be_enabled(timeout=10000)
        btn.click()
        expect(page.locator('#itemTable3 tr[data-sku="SKU-KB-001"]')).to_have_count(0, timeout=10000)
        assert not TransferItem.objects.filter(item__sku="SKU-KB-001").exists()
        assert Item.objects.get(sku="SKU-KB-001").quantity == 50

    def test_uc04_alt1_manager_cancels_submitted_transfer(self, page, live_server, seeded_env):
        TransferItem.objects.create(shop_user=seeded_env["shop1"], item=seeded_env["items"]["SKU-MS-002"], quantity=6, ordered=True)
        _login(page, live_server.url, "sqe_manager", "SqeManager#2026!")
        btn = page.locator("#deleteButton-SKU-MS-002")
        expect(btn).to_be_visible(timeout=10000)
        btn.click()
        expect(page.locator('#itemTable3 tr[data-sku="SKU-MS-002"]')).to_have_count(0, timeout=10000)
        assert not TransferItem.objects.filter(item__sku="SKU-MS-002").exists()
        assert Item.objects.get(sku="SKU-MS-002").quantity == 25

    def test_uc04_alt2_shop_user_re_requests_after_cancel(self, page, live_server, seeded_env):
        TransferItem.objects.create(shop_user=seeded_env["shop1"], item=seeded_env["items"]["SKU-KB-001"], quantity=3, ordered=False)
        _login(page, live_server.url, "sqe_shop1", "SqeShop1#2026!")
        page.locator("#deleteButton-SKU-KB-001").click()
        expect(page.locator('#itemTable3 tr[data-sku="SKU-KB-001"]')).to_have_count(0, timeout=10000)
        inp = page.locator('input.xferQntField[data-sku="SKU-KB-001"]')
        inp.fill("7")
        inp.blur()
        expect(page.locator('#itemTable3 tr[data-sku="SKU-KB-001"][data-quantity="7"]')).to_be_visible(timeout=10000)
        assert TransferItem.objects.get(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).quantity == 7

    def test_uc04_exc1_shop_user_cancel_button_disabled_after_submit(self, page, live_server, seeded_env):
        TransferItem.objects.create(shop_user=seeded_env["shop1"], item=seeded_env["items"]["SKU-KB-001"], quantity=4, ordered=True)
        _login(page, live_server.url, "sqe_shop1", "SqeShop1#2026!")
        btn = page.locator("#deleteButton-SKU-KB-001")
        expect(btn).to_be_visible(timeout=10000)
        expect(btn).to_be_disabled()
        assert TransferItem.objects.filter(item__sku="SKU-KB-001", ordered=True).exists()

    def test_uc04_exc2_shop2_cannot_see_shop1_pending_transfer(self, page, live_server, seeded_env):
        TransferItem.objects.create(shop_user=seeded_env["shop1"], item=seeded_env["items"]["SKU-KB-001"], quantity=5, ordered=False)
        _login(page, live_server.url, "sqe_shop2", "SqeShop2#2026!")
        expect(page.locator("#itemTable1 tr")).not_to_have_count(0, timeout=10000)
        expect(page.locator('#itemTable3 tr[data-sku="SKU-KB-001"]')).to_have_count(0)
        assert TransferItem.objects.filter(shop_user=seeded_env["shop1"], item__sku="SKU-KB-001").exists()


# =============================================================================
# UC-05 (Member 3 — 24I-3083): Manage Warehouse Stock Catalog
# =============================================================================
class TestUC05ManageWarehouseCatalog:
    def test_uc05_main_manager_adds_new_item(self, page, live_server, seeded_env):
        _login(page, live_server.url, "sqe_manager", "SqeManager#2026!")
        expect(page.locator("#addItemSection")).to_be_visible(timeout=10000)
        page.locator("#sku").fill("E2E-NEW-77")
        page.locator("#description").fill("Playwright Dock")
        page.locator("#retail_price").fill("89.95")
        page.locator("#quantity").fill("15")
        page.locator("#addItem").click()
        expect(page.locator('#itemTable1 td', has_text="E2E-NEW-77")).to_be_visible(timeout=10000)
        item = Item.objects.get(sku="E2E-NEW-77")
        assert item.quantity == 15 and item.is_active is True

    def test_uc05_alt1_manager_updates_item_quantity_inline(self, page, live_server, seeded_env):
        _login(page, live_server.url, "sqe_manager", "SqeManager#2026!")
        qty_inp = page.locator('input.wh_editable-field[data-sku="SKU-KB-001"][data-field="quantity"]')
        expect(qty_inp).to_be_visible(timeout=10000)
        with page.expect_response(lambda r: "/api/items/SKU-KB-001/" in r.url and r.request.method == "PUT", timeout=10000):
            qty_inp.fill("65")
            qty_inp.blur()
        assert Item.objects.get(sku="SKU-KB-001").quantity == 65

    def test_uc05_alt2_manager_soft_deletes_item(self, page, live_server, seeded_env):
        _login(page, live_server.url, "sqe_manager", "SqeManager#2026!")
        del_btn = page.locator('button.delete-item-btn[data-sku="SKU-MS-002"]')
        expect(del_btn).to_be_visible(timeout=10000)
        del_btn.click()
        expect(page.locator('button.delete-item-btn[data-sku="SKU-MS-002"]')).to_have_count(0, timeout=10000)
        assert Item.objects.get(sku="SKU-MS-002").is_active is False

    def test_uc05_exc1_invalid_retail_price_rejected_with_alert(self, page, live_server, seeded_env):
        dialogs = []
        page.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))
        _login(page, live_server.url, "sqe_manager", "SqeManager#2026!")
        page.locator("#sku").fill("E2E-BAD-PRC")
        page.locator("#description").fill("Bad Price Item")
        page.locator("#retail_price").fill("12.999")
        page.locator("#quantity").fill("5")
        page.locator("#addItem").click()
        assert any("2 decimal places" in m.lower() for m in dialogs)
        assert not Item.objects.filter(sku="E2E-BAD-PRC").exists()

    def test_uc05_exc2_duplicate_active_sku_rejected_with_alert(self, page, live_server, seeded_env):
        _login(page, live_server.url, "sqe_manager", "SqeManager#2026!")
        page.locator("#sku").fill("SKU-KB-001")
        page.locator("#description").fill("Duplicate")
        page.locator("#retail_price").fill("10.00")
        page.locator("#quantity").fill("5")
        with page.expect_event("dialog", timeout=10000) as ev:
            page.locator("#addItem").click()
        assert "already exists" in ev.value.message.lower()
        ev.value.accept()


# =============================================================================
# UC-06 (Member 3 — 24I-3083): Toggle Maintenance Mode & Role Isolation
# =============================================================================
class TestUC06MaintenanceModeAndRoleIsolation:
    def test_uc06_main_manager_toggles_maintenance_mode_on_and_off(self, page, live_server, seeded_env):
        _login(page, live_server.url, "sqe_manager", "SqeManager#2026!")
        expect(page.locator("#updateModeSwitch")).to_be_visible(timeout=10000)
        page.locator("#updateModeSwitch").click()
        expect(page.locator(".maintenanceMode")).to_be_visible(timeout=10000)
        assert Admin.is_edit_locked() is True
        page.locator("#updateModeSwitch").click()
        expect(page.locator(".maintenanceMode")).to_be_hidden(timeout=10000)
        assert Admin.is_edit_locked() is False

    def test_uc06_alt1_shop_user_sees_maintenance_banner_when_locked(self, page, live_server, seeded_env):
        Admin.objects.filter(id=1).update(edit_lock=True)
        _login(page, live_server.url, "sqe_shop1", "SqeShop1#2026!")
        expect(page.locator(".maintenanceMode")).to_be_visible(timeout=10000)
        expect(page.locator(".maintenanceMode")).to_contain_text("Warehouse maintenance is in progress")

    def test_uc06_alt2_logout_and_role_switch_tailors_dashboard(self, page, live_server, seeded_env):
        _login(page, live_server.url, "sqe_manager", "SqeManager#2026!")
        expect(page.locator("#addItemSection")).to_be_visible(timeout=10000)
        page.locator("#authLink").click()
        expect(page.locator('button[type="submit"]')).to_be_visible(timeout=10000)
        _login(page, live_server.url, "sqe_shop1", "SqeShop1#2026!")
        expect(page.locator("#addItemSection")).to_be_hidden()
        expect(page.locator("#submitTransferRequest")).to_be_visible(timeout=10000)

    def test_uc06_exc1_invalid_credentials_rejected_on_login(self, page, live_server, seeded_env):
        page.goto(f"{live_server.url}/accounts/login/")
        page.locator('input[name="username"]').fill("sqe_shop1")
        page.locator('input[name="password"]').fill("WrongPassword123!")
        page.locator('button[type="submit"]').click()
        expect(page).to_have_url(f"{live_server.url}/accounts/login/")

    def test_uc06_exc2_unauthenticated_dashboard_redirects_to_login(self, page, live_server, seeded_env):
        page.goto(f"{live_server.url}/")
        expect(page).to_have_url(f"{live_server.url}/accounts/login/?next=/")
