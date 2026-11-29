import pytest
from decimal import Decimal
from django.contrib.auth.models import Group, User
from rest_framework.test import APIClient
from stock_manager.models import Admin, Item


@pytest.fixture
def groups(db):
    managers, _ = Group.objects.get_or_create(name="managers")
    shop_users, _ = Group.objects.get_or_create(name="shop_users")
    receive_mail, _ = Group.objects.get_or_create(name="receive_mail")
    return {"managers": managers, "shop_users": shop_users, "receive_mail": receive_mail}


@pytest.fixture
def manager_user(db, groups):
    user = User.objects.create_user(
        username="unit_manager", email="mgr@sqe.local", password="MgrPass#2026!", is_staff=True
    )
    user.groups.add(groups["managers"], groups["receive_mail"])
    return user


@pytest.fixture
def shop_user1(db, groups):
    user = User.objects.create_user(
        username="unit_shop1", email="shop1@sqe.local", password="Shop1Pass#2026!"
    )
    user.groups.add(groups["shop_users"])
    return user


@pytest.fixture
def shop_user2(db, groups):
    user = User.objects.create_user(
        username="unit_shop2", email="shop2@sqe.local", password="Shop2Pass#2026!"
    )
    user.groups.add(groups["shop_users"])
    return user


@pytest.fixture
def plain_user(db):
    return User.objects.create_user(
        username="unit_plain", email="plain@sqe.local", password="PlainPass#2026!"
    )


@pytest.fixture
def dual_role_user(db, groups):
    user = User.objects.create_user(
        username="unit_dual", email="dual@sqe.local", password="DualPass#2026!"
    )
    user.groups.add(groups["managers"], groups["shop_users"])
    return user


@pytest.fixture
def admin_config(db):
    cfg, _ = Admin.objects.get_or_create(id=1)
    cfg.edit_lock = False
    cfg.allow_uploads = True
    cfg.allow_upload_deletions = False
    cfg.allow_email_notifications = False
    cfg.records_per_page = 25
    cfg.save()
    return cfg


@pytest.fixture
def sample_item(db):
    return Item.objects.create(
        sku="UNIT-KB-10",
        description="Unit Test Keyboard",
        retail_price=Decimal("49.99"),
        quantity=20,
        is_active=True,
    )


@pytest.fixture
def inactive_item(db):
    return Item.objects.create(
        sku="UNIT-OLD-99",
        description="Discontinued Unit Item",
        retail_price=Decimal("15.00"),
        quantity=5,
        is_active=False,
    )


@pytest.fixture
def api_client():
    return APIClient()
