from __future__ import annotations

from collections import UserDict, UserList
from types import MappingProxyType

import pytest
from pydantic import ValidationError

from lingxingapi.base.param import Parameter
from lingxingapi.fba.param import ShipmentBoxes, ShipmentDetails, ShipmentTransports, StaID
from lingxingapi.finance.param import LedgerSummary
from lingxingapi.product.param import EditLocalProductSupplierQuote, EditProduct
from lingxingapi.sales.param import EditListingOperators
from lingxingapi.source.param import FbaRemovalOrders, FbaRemovalShipments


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
