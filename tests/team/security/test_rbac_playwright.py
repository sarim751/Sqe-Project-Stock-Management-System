"""
Phase 13.2 — Automated Defensive Security Authorization Verification via Playwright.

Verifies 6 access-control decisions across both roles (managers and shop_users),
including allowed actions, denied actions, IDOR prevention, and persistent read-back
confirming denied actions do NOT modify protected records.
"""
from pathlib import Path
import pytest
from playwright.sync_api import expect

from stock_manager.models import Admin, Item, ShopItem, TransferItem
from tests.team.api.conftest import seeded_env  # noqa: F401

pytestmark = [pytest.mark.security]

EVIDENCE_DIR = Path(__file__).resolve().parent.parent.parent.parent / "evidence" / "security"


def _ui_login(page, base_url: str, username: str, password: str):
    page.goto(f"{base_url}/accounts/login/")
    page.locator('input[name="username"]').fill(username)
    page.locator('input[name="password"]').fill(password)
    page.locator('button[type="submit"]').click()
    expect(page.locator("#userStatus")).to_contain_text(f"Hello {username}", timeout=10000)


def _browser_post(page, url: str, payload: dict) -> int:
    return page.evaluate(
        """async ({ url, payload }) => {
            const csrf = document.cookie.split('; ').find(r => r.startsWith('csrftoken='))?.split('=')[1] || '';
            const res = await fetch(url, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf },
                body: JSON.stringify(payload)
            });
            return res.status;
        }""",
        {"url": url, "payload": payload},
    )


def test_sec01_shop_user_allowed_transfer_and_denied_dispatch(page, live_server, seeded_env):
    """SEC-01 (Allowed: shop_user transfer) & SEC-02 (Denied: shop_user dispatch -> 403, stock unchanged)."""
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    _ui_login(page, live_server.url, "sqe_shop1", "SqeShop1#2026!")

    # Allowed: Shop user requests transfer (200)
    status_allow = _browser_post(
        page, f"{live_server.url}/api/transfer/", {"sku": "SKU-KB-001", "transfer_quantity": 4}
    )
    assert status_allow == 200
    assert TransferItem.objects.filter(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).exists()

    # Denied: Shop user attempts to dispatch transfer (403)
    status_deny = _browser_post(
        page,
        f"{live_server.url}/api/complete-transfer/",
        {"sku": "SKU-KB-001", "quantity": 4, "shop_user_id": "sqe_shop1", "cancel": False},
    )
    assert status_deny == 403
    assert Item.objects.get(sku="SKU-KB-001").quantity == 50
    assert not ShopItem.objects.filter(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).exists()


def test_sec03_shop_user_denied_item_creation_and_edit_lock(page, live_server, seeded_env):
    """SEC-03 (Denied: shop_user create item -> 403) & SEC-04 (Denied: shop_user toggle edit_lock -> 403)."""
    _ui_login(page, live_server.url, "sqe_shop1", "SqeShop1#2026!")

    # UI hides Add Item section and maintenance switch for shop users
    expect(page.locator("#addItemSection")).to_be_hidden()
    expect(page.locator("#updateModeSwitch")).to_be_hidden()

    # Direct API call to create item -> 403
    st_item = _browser_post(
        page,
        f"{live_server.url}/api/items/",
        {"sku": "HACK-999", "description": "Unauthorized", "retail_price": "1.00", "quantity": 99},
    )
    assert st_item == 403
    assert not Item.objects.filter(sku="HACK-999").exists()

    # Direct API call to toggle maintenance lock -> 403
    st_lock = _browser_post(
        page, f"{live_server.url}/api/set_edit_lock_status/", {"edit_lock_status": True}
    )
    assert st_lock == 403
    assert Admin.is_edit_locked() is False


def test_sec05_shop_user_denied_idor_cancel_other_shop_transfer(page, live_server, seeded_env):
    """SEC-05 (Denied: shop2 tries IDOR cancel of shop1's transfer -> 403, transfer preserved)."""
    TransferItem.objects.create(
        shop_user=seeded_env["shop1"], item=seeded_env["items"]["SKU-KB-001"], quantity=5, ordered=False
    )
    _ui_login(page, live_server.url, "sqe_shop2", "SqeShop2#2026!")

    st_idor = _browser_post(
        page,
        f"{live_server.url}/api/complete-transfer/",
        {"sku": "SKU-KB-001", "quantity": 5, "shop_user_id": "sqe_shop1", "cancel": True},
    )
    assert st_idor == 403
    assert TransferItem.objects.filter(
        shop_user=seeded_env["shop1"], item__sku="SKU-KB-001", quantity=5
    ).exists()


def test_sec06_manager_allowed_dispatch_and_denied_shop_transfer(page, live_server, seeded_env):
    """SEC-06 (Allowed: manager dispatch -> 200; Denied: manager initiating shop transfer -> 403)."""
    TransferItem.objects.create(
        shop_user=seeded_env["shop1"], item=seeded_env["items"]["SKU-KB-001"], quantity=6, ordered=True
    )
    _ui_login(page, live_server.url, "sqe_manager", "SqeManager#2026!")

    # Denied: Manager cannot invoke /api/transfer/ (requires shop_users group)
    st_xfer = _browser_post(
        page, f"{live_server.url}/api/transfer/", {"sku": "SKU-KB-001", "transfer_quantity": 2}
    )
    assert st_xfer == 403

    # Allowed: Manager dispatches shop1's ordered transfer -> 200
    st_disp = _browser_post(
        page,
        f"{live_server.url}/api/complete-transfer/",
        {"sku": "SKU-KB-001", "quantity": 6, "shop_user_id": "sqe_shop1", "cancel": False},
    )
    assert st_disp == 200
    assert Item.objects.get(sku="SKU-KB-001").quantity == 44
    assert ShopItem.objects.get(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).quantity == 6
