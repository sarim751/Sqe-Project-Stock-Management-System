"""
Shared fixtures for Black-Box API & Integration tests using real HTTP (requests + live_server).
"""
from decimal import Decimal
import pytest
import requests
from django.contrib.auth.models import Group, User
from stock_manager.models import Admin, Item, ShopItem, TransferItem


def _login_session(base_url: str, username: str, password: str) -> requests.Session:
    session = requests.Session()
    login_url = f"{base_url}/accounts/login/"
    r_get = session.get(login_url, timeout=10)
    assert r_get.status_code == 200
    csrftoken = session.cookies.get("csrftoken", "")
    r_post = session.post(
        login_url,
        data={
            "username": username,
            "password": password,
            "csrfmiddlewaretoken": csrftoken,
        },
        headers={"Referer": login_url},
        allow_redirects=True,
        timeout=10,
    )
    assert r_post.status_code == 200
    # Refresh CSRF token after login rotation
    session.headers.update(
        {
            "X-CSRFToken": session.cookies.get("csrftoken", ""),
            "Referer": f"{base_url}/",
        }
    )
    return session


@pytest.fixture
def seeded_env(transactional_db):
    """Seed deterministic synthetic users, groups, Admin config, and items for live HTTP tests."""
    managers, _ = Group.objects.get_or_create(name="managers")
    shop_users, _ = Group.objects.get_or_create(name="shop_users")
    receive_mail, _ = Group.objects.get_or_create(name="receive_mail")

    mgr = User.objects.create_user("sqe_manager", "mgr@sqe.local", "SqeManager#2026!", is_staff=True)
    mgr.groups.set([managers, receive_mail])

    shop1 = User.objects.create_user("sqe_shop1", "shop1@sqe.local", "SqeShop1#2026!")
    shop1.groups.set([shop_users])

    shop2 = User.objects.create_user("sqe_shop2", "shop2@sqe.local", "SqeShop2#2026!")
    shop2.groups.set([shop_users])

    Admin.objects.update_or_create(
        id=1,
        defaults={
            "edit_lock": False,
            "allow_uploads": True,
            "allow_upload_deletions": False,
            "allow_email_notifications": False,
            "records_per_page": 25,
        },
    )

    items = {
        "SKU-KB-001": Item.objects.create(
            sku="SKU-KB-001", description="Mechanical Keyboard", retail_price=Decimal("49.99"), quantity=50, is_active=True
        ),
        "SKU-MS-002": Item.objects.create(
            sku="SKU-MS-002", description="Wireless Mouse", retail_price=Decimal("19.50"), quantity=25, is_active=True
        ),
        "SKU-ZERO-005": Item.objects.create(
            sku="SKU-ZERO-005", description="Out of Stock Headset", retail_price=Decimal("75.00"), quantity=0, is_active=True
        ),
        "SKU-INACT-006": Item.objects.create(
            sku="SKU-INACT-006", description="Discontinued Webcam", retail_price=Decimal("59.99"), quantity=15, is_active=False
        ),
    }

    return {"manager": mgr, "shop1": shop1, "shop2": shop2, "items": items}


@pytest.fixture
def manager_http(live_server, seeded_env):
    s = _login_session(live_server.url, "sqe_manager", "SqeManager#2026!")
    yield s
    s.close()


@pytest.fixture
def shop1_http(live_server, seeded_env):
    s = _login_session(live_server.url, "sqe_shop1", "SqeShop1#2026!")
    yield s
    s.close()


@pytest.fixture
def shop2_http(live_server, seeded_env):
    s = _login_session(live_server.url, "sqe_shop2", "SqeShop2#2026!")
    yield s
    s.close()
