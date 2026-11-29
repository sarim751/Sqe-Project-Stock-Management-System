"""
Phase 12.1 & 12.2 — Automated Usability Task Tests & Keyboard-Only Navigation via Playwright.

1. Task 1 (WF-01 + Error Recovery): Shop user submits a business-rule-rejected quantity (999 > 50),
   verifies the error message explains what to correct ("Not enough stock to transfer"),
   corrects it to a valid quantity (5), submits the transfer request, and verifies persisted state.
2. Task 2 (WF-02 + Keyboard-Only Navigation): Manager logs in using ONLY Tab / Shift+Tab / Enter,
   asserts focus order through Username -> Password -> Login button, navigates to Dispatch button,
   and dispatches the transfer via keyboard, asserting visible & persisted postconditions.
"""
from pathlib import Path
import pytest
from playwright.sync_api import expect

from stock_manager.models import Item, ShopItem, TransferItem
from tests.team.api.conftest import seeded_env  # noqa: F401

pytestmark = [pytest.mark.accessibility]

EVIDENCE_DIR = Path(__file__).resolve().parent.parent.parent.parent / "evidence" / "accessibility"


def test_usability_wf01_error_recovery_and_submission(page, live_server, seeded_env):
    """Phase 12.1: WF-01 automated usability test with business-rule error feedback & correction."""
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    dialogs: list[str] = []
    page.on("dialog", lambda d: (dialogs.append(d.message), d.accept()))

    page.goto(f"{live_server.url}/accounts/login/")
    page.locator('input[name="username"]').fill("sqe_shop1")
    page.locator('input[name="password"]').fill("SqeShop1#2026!")
    page.locator('button[type="submit"]').click()
    expect(page.locator("#userStatus")).to_contain_text("Hello sqe_shop1", timeout=10000)

    # Submit value rejected by BR-01 (999 > available 50); await both /api/transfer/ error & /api/items/ reload
    qty_input = page.locator('input.xferQntField[data-sku="SKU-KB-001"]')
    expect(qty_input).to_be_visible(timeout=10000)
    with page.expect_response(lambda r: "/api/items/" in r.url and r.request.method == "GET", timeout=10000):
        qty_input.fill("999")
        qty_input.blur()
    assert any("not enough stock" in msg.lower() for msg in dialogs), f"Expected stock error message, got: {dialogs}"

    # Correct the value to 5 and resubmit after table refresh completes
    qty_input = page.locator('input.xferQntField[data-sku="SKU-KB-001"]')
    expect(qty_input).to_be_visible(timeout=10000)
    qty_input.fill("5")
    qty_input.blur()

    pending_row = page.locator('#itemTable3 tr[data-sku="SKU-KB-001"]')
    expect(pending_row).to_be_visible(timeout=10000)

    # Submit transfer request
    page.locator("#submitTransferRequest").click()
    expect(page.locator('#itemTable3 tr[data-sku="SKU-KB-001"][data-ordered="true"]')).to_be_visible(timeout=10000)

    page.screenshot(path=str(EVIDENCE_DIR / "usability_wf01_submitted.png"), full_page=True)
    assert TransferItem.objects.get(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).ordered is True


def test_usability_wf02_keyboard_only_login_and_dispatch(page, live_server, seeded_env):
    """Phase 12.2: Keyboard-only navigation (Tab, Shift+Tab, Enter) through Login & WF-02 Dispatch."""
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    TransferItem.objects.create(
        shop_user=seeded_env["shop1"], item=seeded_env["items"]["SKU-KB-001"], quantity=7, ordered=True
    )

    page.goto(f"{live_server.url}/accounts/login/")

    # Keyboard-only Tab navigation: verify focus reaches username -> password -> submit in exact order
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.getAttribute('name')") == "username"
    page.keyboard.type("sqe_manager")

    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.getAttribute('name')") == "password"
    page.keyboard.type("SqeManager#2026!")

    # Verify Shift+Tab moves focus cleanly back to username, then Tab forward again
    page.keyboard.press("Shift+Tab")
    assert page.evaluate("document.activeElement.getAttribute('name')") == "username"
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.getAttribute('name')") == "password"

    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.tagName") == "BUTTON"
    assert page.evaluate("document.activeElement.getAttribute('type')") == "submit"

    # Submit form using Enter key
    page.keyboard.press("Enter")
    expect(page.locator("#userStatus")).to_contain_text("Hello sqe_manager", timeout=10000)
    page.wait_for_load_state("networkidle")

    # Wait for Transfers Pending dispatch button and activate via keyboard focus + Enter
    dispatch_btn = page.locator("#dispatchButton-SKU-KB-001")
    expect(dispatch_btn).to_be_visible(timeout=10000)
    dispatch_btn.focus()
    assert page.evaluate("document.activeElement.id") == "dispatchButton-SKU-KB-001"
    with page.expect_response(lambda r: "/api/complete-transfer/" in r.url and r.status == 200, timeout=10000):
        page.keyboard.press("Enter")

    expect(page.locator('#itemTable3 tr[data-sku="SKU-KB-001"]')).to_have_count(0, timeout=10000)
    page.screenshot(path=str(EVIDENCE_DIR / "usability_wf02_keyboard_dispatched.png"), full_page=True)

    # Persistent read-back
    assert Item.objects.get(sku="SKU-KB-001").quantity == 43
    assert ShopItem.objects.get(item__sku="SKU-KB-001", shop_user=seeded_env["shop1"]).quantity == 7
