"""
White-box unit tests for stock_manager.models and stock_manager.serializers.
Targets 100% statement and branch coverage on both modules (Phase 6).
"""
from decimal import Decimal
import pytest
from rest_framework import serializers as drf_serializers

from stock_manager.models import Admin, Item, ShopItem, TransferItem
from stock_manager.serializers import (
    ItemSerializer,
    ShopItemSerializer,
    TransferItemSerializer,
    UserSerializer,
)


pytestmark = [pytest.mark.unit, pytest.mark.django_db]


class TestAdminModel:
    def test_defaults_when_no_admin_row_exists(self):
        Admin.objects.all().delete()
        assert Admin.is_edit_locked() is False
        assert Admin.is_allow_updoads() is False
        assert Admin.is_allow_upload_deletions() is False
        assert Admin.is_allow_email_notifications() is False
        assert Admin.get_records_per_page() == 25

    def test_values_when_admin_row_exists(self):
        Admin.objects.all().delete()
        cfg = Admin.objects.create(
            edit_lock=True,
            allow_uploads=True,
            allow_upload_deletions=True,
            allow_email_notifications=True,
            records_per_page=50,
        )
        assert Admin.is_edit_locked() is True
        assert Admin.is_allow_updoads() is True
        assert Admin.is_allow_upload_deletions() is True
        assert Admin.is_allow_email_notifications() is True
        assert Admin.get_records_per_page() == 50
        assert str(cfg) == "Configuration Options"


class TestItemModel:
    def test_item_save_valid_decimal_and_str(self):
        item = Item.objects.create(
            sku="MOD-001",
            description="Decimal Test",
            retail_price=Decimal("0E-2"),
            quantity=0,
            is_active=True,
        )
        assert item.retail_price == Decimal("0.00")
        assert str(item) == "MOD-001 (Active)"

        item.is_active = False
        item.save()
        assert str(item) == "MOD-001 (Inactive)"

    def test_item_save_rounds_half_up(self):
        item = Item.objects.create(
            sku="MOD-002",
            description="Rounding Test",
            retail_price=Decimal("12.345"),
            quantity=1,
        )
        assert item.retail_price == Decimal("12.35")

    @pytest.mark.parametrize("bad_price", ["not-a-number", None, object()])
    def test_item_save_invalid_price_type_raises(self, bad_price):
        item = Item(
            sku="MOD-BAD-1",
            description="Bad Price",
            retail_price=bad_price,
            quantity=1,
        )
        with pytest.raises(ValueError, match="Retail price must be a valid number"):
            item.save()

    def test_item_save_negative_price_raises(self):
        item = Item(
            sku="MOD-BAD-2",
            description="Negative Price",
            retail_price=Decimal("-0.01"),
            quantity=1,
        )
        with pytest.raises(ValueError, match="up to 2 decimal places"):
            item.save()


class TestShopItemAndTransferItemModels:
    def test_shop_item_str_with_and_without_item(self, shop_user1, sample_item):
        assert str(shop_user1) == shop_user1.username
        si = ShopItem.objects.create(shop_user=shop_user1, item=sample_item, quantity=3)
        assert str(si) == f"{shop_user1.username} - {sample_item.sku}"

        si_orphan = ShopItem.objects.create(shop_user=shop_user1, item=None, quantity=1)
        assert str(si_orphan) == f"{shop_user1.username} - Item Deleted"

    def test_transfer_item_str(self, shop_user1, sample_item):
        ti = TransferItem.objects.create(
            shop_user=shop_user1, item=sample_item, quantity=4, ordered=False
        )
        assert str(ti) == f"{shop_user1.username} - {sample_item.sku}"


class TestSerializers:
    def test_item_serializer_valid_and_invalid_quantity(self):
        s = ItemSerializer()
        assert s.validate_quantity(0) == 0
        assert s.validate_quantity(42) == 42
        with pytest.raises(drf_serializers.ValidationError):
            s.validate_quantity(-1)

    def test_item_serializer_valid_and_invalid_retail_price(self):
        s = ItemSerializer()
        assert s.validate_retail_price(Decimal("0.00")) == 0.0
        assert s.validate_retail_price(Decimal("19.99")) == 19.99
        with pytest.raises(drf_serializers.ValidationError):
            s.validate_retail_price(Decimal("-1.00"))
        with pytest.raises(drf_serializers.ValidationError):
            s.validate_retail_price(Decimal("10.999"))

    def test_shop_item_serializer_with_and_without_item(self, shop_user1, sample_item):
        si = ShopItem.objects.create(shop_user=shop_user1, item=sample_item, quantity=7)
        data = ShopItemSerializer(si).data
        assert data["item_is_active"] is True
        assert data["item_description"] == sample_item.description
        assert data["item_sku"] == sample_item.sku

        si_none = ShopItem.objects.create(shop_user=shop_user1, item=None, quantity=2)
        data_none = ShopItemSerializer(si_none).data
        assert data_none["item_is_active"] is False
        assert data_none["item_description"] is None
        assert data_none["item_sku"] is None

    def test_transfer_and_user_serializers(self, shop_user1, sample_item):
        ti = TransferItem.objects.create(
            shop_user=shop_user1, item=sample_item, quantity=2, ordered=True
        )
        data = TransferItemSerializer(ti).data
        assert data["ordered"] is True
        assert data["quantity"] == 2
        assert UserSerializer(shop_user1).data["username"] == shop_user1.username
