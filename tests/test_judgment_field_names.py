"""Public names and unchanged transport aliases for the approved judgment fields."""
from __future__ import annotations

import asyncio
import inspect
from types import SimpleNamespace

from pydantic import BaseModel
import pytest

from lingxingapi.basic.schema import Seller
from lingxingapi.fba.schema import Shipment
from lingxingapi.sales.api import SalesAPI
from lingxingapi.sales.route import LISTINGS
from lingxingapi.sales.schema import Listing, OrderDetailItem, PromotionActivity
from lingxingapi.warehourse.api import WarehouseAPI
from lingxingapi.warehourse.route import FBA_INVENTORY_DETAILS


@pytest.mark.parametrize(
    "model, old, new, alias",
    [
        (Seller, "ads_authorized", "is_ads_authorized", "has_ads_setting"),
        (Shipment, "shipment_closed", "is_shipment_closed", "is_closed"),
        (Listing, "deleted", "is_deleted", "is_delete"),
        (OrderDetailItem, "withheld_tax_amt_estimated", "is_withheld_tax_amt_estimated", "item_tax_amount_estimated"),
        (OrderDetailItem, "fulfillment_fee_estimated", "is_fulfillment_fee_estimated", "fba_shipment_amount_estimated"),
        (OrderDetailItem, "referral_fee_estimated", "is_referral_fee_estimated", "commission_amount_estimated"),
        (PromotionActivity, "limited", "is_redemption_limited", "exchange_limit"),
    ],
)
def test_judgment_response_alias(model: type[BaseModel], old: str, new: str, alias: str) -> None:
    assert old not in model.model_fields
    assert model.model_fields[new].validation_alias == alias
    assert model.model_fields[new].annotation is int
    field_validator = model.__pydantic_validator__.validate_assignment
    for value in (0, 1):
        item = model.model_construct()
        field_validator(item, new, value)
        assert item.model_dump(include={new}) == {new: value}
        assert item.model_dump(include={new}, by_alias=True) == {new: value}


class _CapturedRequest(Exception):
    """Stop immediately before the transport would send anything."""


@pytest.mark.parametrize("deleted, paired", [(None, None), (0, 1), (1, 2)])
def test_listing_judgment_args_preserve_payload(deleted: int | None, paired: int | None) -> None:
    async def capture(method: str, url: str, *, body: dict[str, object]) -> None:
        assert (method, url) == ("POST", LISTINGS)
        for key, expected in (("is_delete", deleted), ("is_pair", paired)):
            if expected is None:
                assert key not in body
            else:
                assert body[key] == expected and type(body[key]) is int
        assert not {"deleted", "paired", "is_deleted", "is_paired"} & body.keys()
        raise _CapturedRequest()

    args = inspect.signature(SalesAPI.Listings).parameters
    assert not {"deleted", "paired"} & args.keys()
    with pytest.raises(_CapturedRequest):
        asyncio.run(SalesAPI.Listings(SimpleNamespace(_request_with_sign=capture), 1, is_deleted=deleted, is_paired=paired))


@pytest.mark.parametrize("value", [None, 0, 1])
def test_include_deleted_uses_original_wire_value(value: int | None) -> None:
    async def capture(method: str, url: str, *, body: dict[str, object]) -> None:
        assert (method, url) == ("POST", FBA_INVENTORY_DETAILS)
        if value is None:
            assert "is_contain_del_ls" not in body
        else:
            assert body["is_contain_del_ls"] == value and type(body["is_contain_del_ls"]) is int
        assert not {"include_deleted", "exclude_deleted"} & body.keys()
        raise _CapturedRequest()

    assert "exclude_deleted" not in inspect.signature(WarehouseAPI.FbaInventoryDetails).parameters
    with pytest.raises(_CapturedRequest):
        asyncio.run(WarehouseAPI.FbaInventoryDetails(SimpleNamespace(_request_with_sign=capture), include_deleted=value))


@pytest.mark.parametrize("value", [1, 2])
def test_order_details_tax_inclusion_preserves_integer_encoding(value: int) -> None:
    from lingxingapi.sales.schema import OrderDetail

    field = OrderDetail.model_fields["is_order_tax_included"]
    assert "order_tax_inclusive" not in OrderDetail.model_fields
    assert field.validation_alias == "taxes_included" and field.annotation is int and field.is_required()
    item = OrderDetail.model_construct()
    OrderDetail.__pydantic_validator__.validate_assignment(item, "is_order_tax_included", value)
    assert item.model_dump(include={"is_order_tax_included"}) == {"is_order_tax_included": value}
    doc = SalesAPI.OrderDetails.__doc__
    assert doc is not None
    assert '"is_order_tax_included": 1' in doc and '"order_tax_inclusive":' not in doc
