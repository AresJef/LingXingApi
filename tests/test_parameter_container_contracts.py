from __future__ import annotations

import asyncio
from array import array
from collections import UserDict, UserList
from decimal import Decimal
from enum import Enum, StrEnum
from types import MappingProxyType, SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from lingxingapi.base.param import PageOffsetAndLength, Parameter
from lingxingapi.fba.param import ShipmentBoxes, ShipmentDetails, ShipmentTransports, StaID
from lingxingapi.finance.param import LedgerSummary
from lingxingapi.errors import InvalidParametersError
from lingxingapi.product.api import ProductAPI
from lingxingapi.product.param import (
    EditAuxiliaryMaterial,
    EditBundleProduct,
    EditLocalProductSupplierQuote,
    EditProduct,
    EditProductGlobalAttribute,
    EditProductSupplierQuote,
    EditSpuProduct,
    EditSpuProductAuxiliaryRelation,
)
from lingxingapi.purchase.param import CreatePurchasePlanItem
from lingxingapi.sales.param import EditListingOperators
from lingxingapi.source.param import FbaRemovalOrders, FbaRemovalShipments


class InvalidNumber(Enum):
    FALSE = False
    TRUE = True
    NAN = float("nan")
    INF = float("inf")
    NEG_INF = float("-inf")
    TEXT_NAN = "nan"


@pytest.mark.parametrize("member", InvalidNumber)
def test_invalid_enums_stop_before_transport(member: InvalidNumber) -> None:
    send = AsyncMock(side_effect=AssertionError("invalid price reached transport"))
    api = SimpleNamespace(_request_with_sign=send)
    with pytest.raises(InvalidParametersError):
        asyncio.run(
            ProductAPI.EditProduct(api, lsku="L", product_name="N", customs_clearance={"unit_price": member})
        )
    assert send.await_count == 0
    with pytest.raises(ValidationError):
        PageOffsetAndLength.model_validate_params({"offset": member})
    with pytest.raises(ValidationError):
        CreatePurchasePlanItem.model_validate_params({"lsku": "L", "purchase_qty": member})


class StrCode(StrEnum):
    NAN = "\x1d-NaN"
    INF = " \x1c+Infinity "

    def __index__(self) -> int:
        return 1


def test_numeric_str_enum_wire() -> None:
    class PriceText(StrEnum):
        SIZE = "20"
        PRICE = "12.5"

    assert PageOffsetAndLength.model_validate_params({"length": PriceText.SIZE}) == {"length": 20}
    assert EditProduct.model_validate_params({
        "lsku": "L",
        "product_name": "N",
        "purchase_price": PriceText.PRICE,
        "customs_clearance": {"unit_price": PriceText.PRICE},
    }) == {
        "sku": "L",
        "product_name": "N",
        "cg_price": 12.5,
        "clearance": {"customs_clearance_price": 12.5},
    }


class Switch(Enum):
    OFF = False
    ON = True

    def __index__(self) -> int:
        return int(self.value)


class Code(Enum):
    NAN = "nan"
    INF = " \x1c+Infinity "

    def __index__(self) -> int:
        return list(type(self)).index(self)


@pytest.mark.parametrize("member", [*Switch, *Code, *StrCode])
def test_indexed_purchase_price_stops_before_transport(member: Switch | Code | StrCode) -> None:
    send = AsyncMock(side_effect=AssertionError("invalid price reached transport"))
    api = SimpleNamespace(_request_with_sign=send)
    with pytest.raises(InvalidParametersError):
        asyncio.run(ProductAPI.EditProduct(api, lsku="L", product_name="N", purchase_price=member))
    assert send.await_count == 0


@pytest.mark.parametrize("member", [*Switch, *Code, *StrCode])
def test_indexed_auxiliary_ratio_stops_before_transport(member: Switch | Code | StrCode) -> None:
    send = AsyncMock(side_effect=AssertionError("invalid ratio reached transport"))
    api = SimpleNamespace(_request_with_sign=send)
    with pytest.raises(InvalidParametersError):
        asyncio.run(
            ProductAPI.EditSpuProduct(
                api,
                spu="S",
                spu_name="N",
                items={
                    "lsku": "L",
                    "product_name": "N",
                    "spu_attributes": [{"attr_id": 1, "attr_value_id": 2}],
                },
                auxiliary_materials=[{"aux_sku": "A", "aux_ratio_qty": member, "sku_ratio_qty": 2}],
            )
        )
    assert send.await_count == 0


def test_clearance_decimal_preserves_signed_numeric_wire() -> None:
    assert EditProduct.model_validate_params(
        {"lsku": "L", "product_name": "N", "customs_clearance": {"unit_price": Decimal("-1.25")}}
    ) == {"sku": "L", "product_name": "N", "clearance": {"customs_clearance_price": -1.25}}


def test_purchase_quantity_preserves_signed_integer_contract() -> None:
    class Quantity(Enum):
        FRACTION = 1.5
        SIGNED = -5

    with pytest.raises(ValidationError):
        CreatePurchasePlanItem.model_validate_params({"lsku": "L", "purchase_qty": Quantity.FRACTION})
    assert CreatePurchasePlanItem.model_validate_params(
        {"lsku": "L", "purchase_qty": Quantity.SIGNED}
    ) == {"sku": "L", "quantity_plan": -5}


def test_spu_relation_decimal_wire_and_schema() -> None:
    model = EditSpuProductAuxiliaryRelation
    inputs = model.model_json_schema(mode="validation", by_alias=False)["properties"]
    outputs = model.model_json_schema(mode="serialization", by_alias=False)["properties"]
    for key in ("aux_ratio_qty", "sku_ratio_qty"):
        assert inputs[key]["anyOf"] == [{"type": "string"}, {"type": "integer"}, {"type": "number"}]
        assert outputs[key]["type"] == "string"
        assert "anyOf" not in outputs[key]
    assert model.model_validate_params(
        {"aux_sku": "A", "aux_ratio_qty": Decimal("1E-7"), "sku_ratio_qty": Decimal("-1.25")}
    ) == {"aux_sku": "A", "aux_qty": "0.0000001", "sku_qty": "-1.25"}


def test_product_mappings_and_sequences_preserve_wire_values() -> None:
    items: list[dict[str, object]] = [{"lsku": "C", "product_qty": 1}]
    countries: dict[str, dict[str, float]] = {"US": {"purchase_transport_costs": 3.5}}
    base = {"lsku": "A", "product_name": "B"}
    expected = {
        "sku": "A",
        "product_name": "B",
        "group_list": [{"sku": "C", "quantity": 1}],
        "product_logistics_list": {"US_cg_transport_costs": 3.5},
    }
    assert EditProduct.model_validate_params(
        dict(base, combo_items=items, logistics_by_country=countries)
    ) == expected
    item = MappingProxyType(items[0])
    regions = MappingProxyType({"US": UserDict(countries["US"])})
    for value in (item, (item,), UserList([item])):
        assert EditProduct.model_validate_params(
            dict(base, combo_items=value, logistics_by_country=regions)
        ) == expected
    assert EditProduct.model_validate_params(
        dict(base, additional_box_specs=UserList([MappingProxyType({"spec_name": "box"})]))
    )["spec_pack_list"] == [{"spec_title": "box"}]


def test_listing_operator_mappings_preserve_order() -> None:
    operators = UserList([MappingProxyType({"sid": 3, "asin": "A"}), UserDict(sid=4, asin="B")])
    assert EditListingOperators.model_validate_params({"operators": operators}) == {
        "sid_asin_list": [{"sid": 3, "asin": "A"}, {"sid": 4, "asin": "B"}]
    }


@pytest.mark.parametrize("value", ["", "x", b"", b"x", bytearray(), bytearray(b"x")])
@pytest.mark.parametrize(
    "field",
    ["combo_items", "product_images", "supplier_quotes", "additional_box_specs", "auxiliary_materials", "custom_fields"],
)
def test_text_and_binary_values_are_not_product_batches(field: str, value: object) -> None:
    with pytest.raises(ValidationError) as error:
        EditProduct.model_validate({"lsku": "A", "product_name": "B", field: value})
    assert error.value.errors()[0]["loc"][0] == field


PRODUCT = {"lsku": "L", "product_name": "N"}
BUNDLE = {"bundle_sku": "B", "bundle_name": "N"}
IMAGE = {"image_url": "https://example.test/image.jpg", "is_primary": 1}
SUPPLIER = {"supplier_id": 1, "is_primary": 1, "quotes": []}
SPU_ITEM = {"lsku": "L", "product_name": "N", "spu_attributes": [{"attr_id": 1, "attr_value_id": 2}]}


@pytest.mark.parametrize(
    "model, base, field, item",
    [
        (EditProduct, PRODUCT, "product_images", IMAGE),
        (EditProduct, PRODUCT, "combo_items", {"lsku": "C", "product_qty": 1}),
        (EditProduct, PRODUCT, "supplier_quotes", SUPPLIER),
        (EditSpuProduct, {"spu": "S", "spu_name": "N"}, "items", SPU_ITEM),
        (EditBundleProduct, BUNDLE, "items", {"lsku": "C", "bundle_qty": 1}),
        (EditBundleProduct, BUNDLE, "product_images", IMAGE),
        (EditAuxiliaryMaterial, {"aux_sku": "A", "aux_name": "N"}, "supplier_quotes", SUPPLIER),
        (EditProductGlobalAttribute, {"attr_name": "A"}, "attr_values", {"attr_value": "V"}),
    ],
)
def test_product_batch_boundaries(
    model: type[Parameter], base: dict[str, str], field: str, item: dict[str, object]
) -> None:
    key = model.model_fields[field].alias or field
    for empty in ([], ()):
        assert model.model_validate_params({**base, field: empty})[key] == []
    expected = model.model_validate_params({**base, field: [item]})
    for valid in (MappingProxyType(item), UserDict(item), (item,), UserList([item])):
        assert model.model_validate_params({**base, field: valid}) == expected

    send = AsyncMock(side_effect=AssertionError("invalid batch reached transport"))
    api = SimpleNamespace(_request_with_sign=send)
    edit = getattr(ProductAPI, model.__name__)
    for invalid in (memoryview(b""), memoryview(b"ab"), range(0), range(2), array("B"), array("i", [1])):
        with pytest.raises(InvalidParametersError):
            asyncio.run(edit(api, **base, **{field: invalid}))
    send.assert_not_called()


@pytest.mark.parametrize("model", [EditLocalProductSupplierQuote, EditProductSupplierQuote])
@pytest.mark.parametrize("field", ["quotes", "price_tiers"])
def test_nested_quote_batches_require_list_or_tuple(model: type[Parameter], field: str) -> None:
    tier = {"moq": 1, "price_with_tax": 1.23}
    pricing = {"currency_code": "CNY", "is_tax_inclusive": 1, "price_tiers": [tier]}

    def payload(value: object) -> dict[str, object]:
        quotes = value if field == "quotes" else [dict(pricing, price_tiers=value)]
        return dict(SUPPLIER, quotes=quotes)

    item = pricing if field == "quotes" else tier
    expected = model.model_validate_params(payload([item]))
    for valid in (item, (item,)):
        assert model.model_validate_params(payload(valid)) == expected
    send = AsyncMock(side_effect=AssertionError("invalid quote reached transport"))
    api = SimpleNamespace(_request_with_sign=send)
    edit = ProductAPI.EditProduct if model is EditLocalProductSupplierQuote else ProductAPI.EditAuxiliaryMaterial
    base = PRODUCT if model is EditLocalProductSupplierQuote else {"aux_sku": "A", "aux_name": "N"}
    for invalid in (UserList([item]), UserList(), memoryview(b""), range(0)):
        with pytest.raises(ValidationError):
            model.model_validate(payload(invalid))
        with pytest.raises(InvalidParametersError):
            asyncio.run(edit(api, **base, supplier_quotes=[payload(invalid)]))
    send.assert_not_called()


DATES = {"start_date": "2026-01-01", "end_date": "2026-01-02"}
REMOVAL_FIELDS = ("offset", "length", "sid", "start_date", "end_date", "date_type")
SHIPMENT_FIELDS = ("sid", "inbound_plan_id", "shipment_ids", "shipment_confirmation_id")


@pytest.mark.parametrize(
    "model, fields, required, data, expected, invalid",
    [
        (
            FbaRemovalOrders,
            REMOVAL_FIELDS,
            {"sid", "start_date", "end_date", "date_type"},
            dict(DATES, sid=3, date_type="update_date"),
            dict(DATES, sid=3, search_field_time="last_updated_date"),
            {"date_type": 1},
        ),
        (
            FbaRemovalShipments,
            (*REMOVAL_FIELDS, "seller_id"),
            {"start_date", "end_date"},
            dict(DATES, date_type=2),
            dict(DATES, date_type=2),
            {"date_type": -1},
        ),
        (
            EditLocalProductSupplierQuote,
            ("supplier_id", "is_primary", "product_urls", "quote_note", "quotes", "external_supplier_id", "quote_lead_time"),
            {"is_primary", "quotes"},
            {"supplier_id": 7, "external_supplier_id": 12, "is_primary": 1, "quotes": []},
            {"erp_supplier_id": 7, "supplier_id": 12, "is_primary": 1, "quotes": []},
            {"quotes": [{}]},
        ),
        (
            LedgerSummary,
            (
                "offset", "length", "seller_ids", "start_date", "end_date", "asins", "mskus",
                "fnskus", "country_codes", "event_types", "disposition", "reference_id", "query_dimension",
            ),
            {"seller_ids", "start_date", "end_date", "query_dimension"},
            dict(DATES, seller_ids=["S"], query_dimension=1, reference_id=5, event_types=["Shipments"]),
            {
                "sellerIds": ["S"], "queryType": 1, "referenceId": 5, "eventTypes": ["01"],
                "startDate": "2026-01", "endDate": "2026-01",
            },
            {"reference_id": "ref"},
        ),
        *[
            (
                model,
                SHIPMENT_FIELDS,
                {"sid"},
                {"sid": 3, "inbound_plan_id": "P", "shipment_ids": ["S"]},
                {"sid": 3, "inboundPlanId": "P", key: ["S"]},
                {"shipment_confirmation_id": "C"},
            )
            for model, key in [(ShipmentDetails, "shipmentIds"), (ShipmentBoxes, "shipmentIdList")]
        ],
    ],
)
def test_parameter_field_order_required_keys_and_wire_values(
    model: type[Parameter],
    fields: tuple[str, ...],
    required: set[str],
    data: dict[str, object],
    expected: dict[str, object],
    invalid: dict[str, object],
) -> None:
    assert tuple(model.model_fields) == fields
    assert {name for name, field in model.model_fields.items() if field.is_required()} == required
    assert model.model_validate_params(data) == expected
    with pytest.raises(ValidationError):
        model.model_validate(data | invalid)


def test_transport_still_requires_a_plan() -> None:
    assert ShipmentTransports.__bases__ == (StaID,)
    assert ShipmentTransports.model_fields["inbound_plan_id"].is_required()
