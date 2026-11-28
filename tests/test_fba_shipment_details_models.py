"""Approved contact fields and existing shared model behavior, using synthetic values."""

from __future__ import annotations

from copy import deepcopy
import json
from typing import get_type_hints

import pytest
from pydantic import TypeAdapter, ValidationError
from pydantic_core import PydanticUndefined

from lingxingapi.fba import schema
from lingxingapi.fields import StrOrNone2Blank
from shipment_details_helpers import (
    SUCCESS_LABELS, load_published_collection, synthetic_item, synthetic_response,
    synthetic_shipper_contact, synthetic_shipment,
)

CONTACT_FIELDS = (
    ("shipper_name", "shipperName"), ("shipper_email", "email"),
    ("shipper_phone", "phoneNumber"),
)


def test_parent_contact_is_required_without_default_and_has_exact_alias() -> None:
    field = schema.ShipmentDetail.model_fields["shipper_contact"]
    assert field.is_required() and field.default is PydanticUndefined
    assert field.default_factory is None and field.validation_alias == "shipperContact"
    assert field.serialization_alias is None
    assert get_type_hints(schema.ShipmentDetail)["shipper_contact"] is schema.ShipmentDetailShipperContact
    for mode in ("validation", "serialization"):
        document = schema.ShipmentDetail.model_json_schema(mode=mode)
        name = "shipperContact" if mode == "validation" else "shipper_contact"
        assert name in document["required"]
        assert "default" not in document["properties"][name]


@pytest.mark.parametrize("public,wire", CONTACT_FIELDS)
def test_contact_children_are_required_helpers_with_exact_validation_aliases(public: str, wire: str) -> None:
    model = schema.ShipmentDetailShipperContact
    field = model.model_fields[public]
    assert field.is_required() and field.default is PydanticUndefined
    assert field.default_factory is None and field.validation_alias == wire
    assert field.serialization_alias is None
    assert get_type_hints(model, include_extras=True)[public] == StrOrNone2Blank
    for mode in ("validation", "serialization"):
        document = model.model_json_schema(mode=mode)
        name = wire if mode == "validation" else public
        assert name in document["required"]
        assert "default" not in document["properties"][name]


@pytest.mark.parametrize("public,wire", CONTACT_FIELDS)
@pytest.mark.parametrize("value", [
    None, "", "  synthetic-only text  ", "synthetic@example.invalid", "0000000000",
    b"synthetic-only", bytearray(b"synthetic-only"), 0, 1, False, True, 1.5, [], {}, b"\xff",
])
def test_each_contact_field_matches_real_string_helper_conversion_and_rejection(
    public: str,
    wire: str,
    value: object,
) -> None:
    payload = synthetic_shipper_contact()
    payload[wire] = value
    adapter = TypeAdapter(StrOrNone2Blank)
    try:
        expected = adapter.validate_python(value)
    except ValidationError:
        with pytest.raises(ValidationError) as caught:
            schema.ShipmentDetailShipperContact.model_validate(payload)
        assert [entry["loc"] for entry in caught.value.errors()] == [(wire,)]
    else:
        result = schema.ShipmentDetailShipperContact.model_validate(payload)
        assert getattr(result, public) == expected
        assert type(getattr(result, public)) is type(expected)
        for by_alias in (False, True):
            for mode in ("python", "json"):
                dumped = result.model_dump(mode=mode, by_alias=by_alias)
                assert set(dumped) == {name for name, _ in CONTACT_FIELDS}
                assert dumped[public] == adapter.dump_python(expected, mode=mode)
                assert type(dumped[public]) is type(expected)
            assert json.loads(result.model_dump_json(by_alias=by_alias))[public] == json.loads(adapter.dump_json(expected))


@pytest.mark.parametrize("public,wire", CONTACT_FIELDS)
def test_missing_contact_children_are_rejected_without_defaults(public: str, wire: str) -> None:
    payload = synthetic_shipper_contact()
    del payload[wire]
    with pytest.raises(ValidationError) as caught:
        schema.ShipmentDetailShipperContact.model_validate(payload)
    assert [(entry["loc"], entry["type"]) for entry in caught.value.errors()] == [((wire,), "missing")]


@pytest.mark.parametrize("missing", [True, False])
def test_missing_or_null_parent_is_rejected(missing: bool) -> None:
    payload = synthetic_shipment()
    if missing:
        del payload["shipperContact"]
    else:
        payload["shipperContact"] = None
    with pytest.raises(ValidationError) as caught:
        schema.ShipmentDetail.model_validate(payload)
    assert [entry["loc"] for entry in caught.value.errors()] == [("shipperContact",)]


def test_nested_nulls_become_blanks_in_every_complete_dump_without_mutating_input() -> None:
    raw = synthetic_response()
    raw["data"]["shipmentList"][0]["shipperContact"] = dict.fromkeys(wire for _, wire in CONTACT_FIELDS)
    before = deepcopy(raw)
    parsed = schema.ShipmentDetails.model_validate(deepcopy(raw))
    assert raw == before and type(parsed.data[0].shipper_contact) is schema.ShipmentDetailShipperContact
    for by_alias in (False, True):
        for mode in ("python", "json"):
            dumped = parsed.model_dump(mode=mode, by_alias=by_alias)
            assert dumped["data"][0]["shipper_contact"] == {public: "" for public, _ in CONTACT_FIELDS}
            assert all(type(value) is str for value in dumped["data"][0]["shipper_contact"].values())
        assert json.loads(parsed.model_dump_json(by_alias=by_alias)) == parsed.model_dump(mode="json", by_alias=by_alias)


def test_shared_product_mro_and_inherited_aliases_keep_existing_semantics() -> None:
    assert schema.StaPlanItem.__mro__[:3] == (schema.StaPlanItem, schema.StaItem, schema.BaseItem)
    expected_aliases = {
        "asin": None, "parent_asin": "parentAsin", "msku": None, "lsku": "sku",
        "fnsku": None, "product_name": "productName", "title": None,
        "thumbnail_url": "url", "prep_owner": "prepOwner", "label_owner": "labelOwner",
        "expiration_date": "expiration", "item_qty": "quantity",
    }
    assert set(schema.StaPlanItem.model_fields) == set(expected_aliases)
    for name, alias in expected_aliases.items():
        field = schema.StaPlanItem.model_fields[name]
        assert field.validation_alias == alias and field.serialization_alias is None
        assert field.is_required() and field.default is PydanticUndefined
    raw = synthetic_item()
    raw.update(quantity=False, prepOwner=None, productName=None)
    model = schema.StaPlanItem.model_validate(raw)
    assert type(model.item_qty) is int and model.item_qty == 0
    assert model.prep_owner == model.product_name == ""
    assert type(model.prep_owner) is type(model.product_name) is str
    assert model.model_dump() == json.loads(model.model_dump_json())


@pytest.mark.parametrize("label", SUCCESS_LABELS)
def test_real_full_fixtures_keep_observed_null_contact_leaves_and_exact_helper_output(label: str) -> None:
    _, raws = load_published_collection()
    raw = raws[label]
    before = deepcopy(raw)
    parsed = schema.ShipmentDetails.model_validate(deepcopy(raw))
    assert raw == before and type(parsed) is schema.ShipmentDetails
    assert parsed.response_count == parsed.total_count == len(raw["data"]["shipmentList"])
    adapter = TypeAdapter(StrOrNone2Blank)
    for by_alias in (False, True):
        for mode in ("python", "json"):
            public = parsed.model_dump(mode=mode, by_alias=by_alias)
            for wire, row, output in zip(raw["data"]["shipmentList"], parsed.data, public["data"], strict=True):
                assert type(row.shipper_contact) is schema.ShipmentDetailShipperContact
                assert set(wire["shipperContact"]) == {wire_name for _, wire_name in CONTACT_FIELDS}
                for name, wire_name in CONTACT_FIELDS:
                    assert wire["shipperContact"][wire_name] is None
                    expected = adapter.validate_python(wire["shipperContact"][wire_name])
                    actual = getattr(row.shipper_contact, name)
                    assert type(actual) is str and actual == expected == ""
                    assert type(output["shipper_contact"][name]) is str
                    assert output["shipper_contact"][name] == adapter.dump_python(expected, mode=mode)
        assert json.loads(parsed.model_dump_json(by_alias=by_alias)) == parsed.model_dump(mode="json", by_alias=by_alias)


@pytest.mark.parametrize("wire", list(synthetic_item())[:-1])
def test_every_shared_product_text_field_retains_existing_null_to_blank_semantics(wire: str) -> None:
    payload = synthetic_item()
    payload[wire] = None
    aliases = {field.validation_alias or name: name for name, field in schema.StaPlanItem.model_fields.items()}
    parsed = schema.StaPlanItem.model_validate(payload)
    actual = getattr(parsed, aliases[wire])
    assert type(actual) is str and actual == ""
    assert parsed.model_dump()[aliases[wire]] == json.loads(parsed.model_dump_json())[aliases[wire]] == ""
