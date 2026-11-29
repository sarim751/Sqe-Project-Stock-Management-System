"""
Synthetic seed data script for Simpler Stock Management (SE3002 SQE Final Project).
Creates synthetic roles, test accounts, app configuration, and warehouse stock items.
All records are synthetic; no real user data or production secrets are used.
"""
import os
import sys
from decimal import Decimal
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ssm.settings")

import django

django.setup()

from django.contrib.auth.models import Group, User
from stock_manager.models import Admin, Item, ShopItem, TransferItem


SYNTHETIC_USERS = [
    {
        "username": "sqe_manager",
        "email": "manager@sqe-synthetic.local",
        "password": "SqeManager#2026!",
        "is_staff": True,
        "is_superuser": False,
        "groups": ["managers", "receive_mail"],
    },
    {
        "username": "sqe_shop1",
        "email": "shop1@sqe-synthetic.local",
        "password": "SqeShop1#2026!",
        "is_staff": False,
        "is_superuser": False,
        "groups": ["shop_users"],
    },
    {
        "username": "sqe_shop2",
        "email": "shop2@sqe-synthetic.local",
        "password": "SqeShop2#2026!",
        "is_staff": False,
        "is_superuser": False,
        "groups": ["shop_users"],
    },
]

SYNTHETIC_ITEMS = [
    {
        "sku": "SKU-KB-001",
        "description": "Mechanical Keyboard",
        "retail_price": Decimal("49.99"),
        "quantity": 50,
        "is_active": True,
    },
    {
        "sku": "SKU-MS-002",
        "description": "Wireless Optical Mouse",
        "retail_price": Decimal("19.50"),
        "quantity": 25,
        "is_active": True,
    },
    {
        "sku": "SKU-MN-003",
        "description": "27-inch IPS Monitor",
        "retail_price": Decimal("299.00"),
        "quantity": 10,
        "is_active": True,
    },
    {
        "sku": "SKU-CB-004",
        "description": "USB-C Braided Cable",
        "retail_price": Decimal("9.99"),
        "quantity": 1,
        "is_active": True,
    },
    {
        "sku": "SKU-ZERO-005",
        "description": "Out-of-Stock Studio Headset",
        "retail_price": Decimal("75.00"),
        "quantity": 0,
        "is_active": True,
    },
    {
        "sku": "SKU-INACT-006",
        "description": "Discontinued HD Webcam",
        "retail_price": Decimal("59.99"),
        "quantity": 15,
        "is_active": False,
    },
]


def seed(reset_transfers: bool = True):
    # Ensure groups exist
    groups = {}
    for gname in ("managers", "shop_users", "receive_mail"):
        grp, _ = Group.objects.get_or_create(name=gname)
        groups[gname] = grp

    # Ensure synthetic users exist
    for udata in SYNTHETIC_USERS:
        user, created = User.objects.get_or_create(
            username=udata["username"],
            defaults={
                "email": udata["email"],
                "is_staff": udata["is_staff"],
                "is_superuser": udata["is_superuser"],
            },
        )
        user.email = udata["email"]
        user.is_staff = udata["is_staff"]
        user.is_superuser = udata["is_superuser"]
        user.set_password(udata["password"])
        user.save()
        user.groups.set([groups[g] for g in udata["groups"]])

    # Ensure App Configuration (Admin) row exists in known default state
    config, _ = Admin.objects.get_or_create(id=1)
    config.edit_lock = False
    config.allow_uploads = True
    config.allow_upload_deletions = False
    config.allow_email_notifications = False
    config.records_per_page = 25
    config.save()

    if reset_transfers:
        TransferItem.objects.all().delete()
        ShopItem.objects.all().delete()

    # Reset synthetic items to deterministic quantities
    for idata in SYNTHETIC_ITEMS:
        Item.objects.update_or_create(
            sku=idata["sku"],
            defaults={
                "description": idata["description"],
                "retail_price": idata["retail_price"],
                "quantity": idata["quantity"],
                "is_active": idata["is_active"],
            },
        )

    print(
        f"Seeded {User.objects.count()} users, {Group.objects.count()} groups, "
        f"{Item.objects.count()} items, {TransferItem.objects.count()} transfers, "
        f"{ShopItem.objects.count()} shop items."
    )


if __name__ == "__main__":
    seed(reset_transfers=True)
