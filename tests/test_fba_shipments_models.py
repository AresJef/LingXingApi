"""Shipments compatibility; synthetic null cases and published real data are separate."""

from __future__ import annotations

from collections.abc import Callable
from pydantic import BaseModel
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from typing import get_type_hints

import pytest
from pydantic import TypeAdapter, ValidationError

from lingxingapi.basic.schema import Account
from lingxingapi.fba import schema
from lingxingapi.fields import IntOrNone2Zero, StrOrNone2Blank
from shipments_helpers import synthetic_item, synthetic_response, synthetic_shipment

FIELD_CASES = [
    (schema.Shipment, "is_awd", "is_awd", IntOrNone2Zero, synthetic_shipment),
    (schema.Shipment, "remark", "note", StrOrNone2Blank, synthetic_shipment),
    (schema.ShipmentItem, "asin", "asin", StrOrNone2Blank, synthetic_item),
]


@pytest.fixture(scope="module")
def published_responses() -> list[tuple[str, dict[str, object]]]:
    directory = Path(__file__).parent / "fixtures/fba/shipments"
    manifest_path = directory / "shipments-manifest.json"
    assert manifest_path.is_file() and not manifest_path.is_symlink()
    manifest = json.loads(manifest_path.read_bytes())
    assert manifest["format"] == "api-fixtures-v1" and manifest["source"] == "local_raw"
    assert manifest["endpoint"] == "fba.Shipments"
    assert len(manifest["samples"]) == 9
    result = []
    for record in manifest["samples"]:
        path = directory / record["fixture"]
        assert path.parent == directory and path.is_file() and not path.is_symlink()
        encoded = path.read_bytes()
        assert hashlib.sha256(encoded).hexdigest() == record["sha256"]
        fixture = json.loads(encoded)
        assert set(fixture) == {"source", "endpoint", "response"}
        assert (
            fixture["source"] == "local_raw" and fixture["endpoint"] == "fba.Shipments"
        )
        result.append((record["label"], fixture["response"]))
    return result


@pytest.mark.parametrize("sample_index", range(9))
def test_each_published_response_preserves_every_new_field_and_exact_helper_output(
    published_responses: list[tuple[str, dict[str, object]]], sample_index: int
) -> None:
    label, raw = published_responses[sample_index]
    before = deepcopy(raw)
    parsed = schema.Shipments.model_validate(deepcopy(raw))
    public = parsed.model_dump()
    serialized = json.loads(parsed.model_dump_json())
    assert raw == before
    assert type(parsed) is schema.Shipments
    assert parsed.response_count == len(raw["data"]["list"])
    assert parsed.total_count == TypeAdapter(int).validate_python(raw["total"])
    assert public == serialized == parsed.model_dump(by_alias=True)
    for wire, shipment, dump, json_dump in zip(
        raw["data"]["list"],
        parsed.data,
        public["data"],
        serialized["data"],
        strict=True,
    ):
        assert type(shipment) is schema.Shipment
        assert "zid" not in dump and "parent_id" not in dump
        for name, key, helper in (("is_awd", "is_awd", IntOrNone2Zero), ("note", "remark", StrOrNone2Blank)):
            adapter = TypeAdapter(helper)
            expected = adapter.validate_python(wire[key])
            assert getattr(shipment, name) == expected
            assert type(getattr(shipment, name)) is type(expected)
            assert dump[name] == adapter.dump_python(expected)
            assert type(dump[name]) is type(expected)
            assert json_dump[name] == json.loads(adapter.dump_json(expected))
        for wire_item, item, item_dump, item_json in zip(
            wire["item_list"],
            shipment.items,
            dump["items"],
            json_dump["items"],
            strict=True,
        ):
            assert type(item) is schema.ShipmentItem
            adapter = TypeAdapter(StrOrNone2Blank)
            expected = adapter.validate_python(wire_item["asin"])
            assert item.asin == expected and type(item.asin) is type(expected)
            assert item_dump["asin"] == adapter.dump_python(expected)
            assert type(item_dump["asin"]) is type(expected)
            assert item_json["asin"] == json.loads(adapter.dump_json(expected))


def test_complete_synthetic_response_keeps_records_aliases_and_serialization() -> None:
    payload = synthetic_response()
    result = schema.Shipments.model_validate(deepcopy(payload))
    dump = result.model_dump()
    assert type(result) is schema.Shipments
    assert result.response_count == len(result.data) == 2
    assert result.total_count == 3
    assert dump == json.loads(result.model_dump_json())
    assert dump == result.model_dump(by_alias=True)
    for wire, shipment, public in zip(
        payload["data"]["list"], result.data, dump["data"], strict=True
    ):
        assert type(shipment) is schema.Shipment
        assert shipment.is_awd == wire["is_awd"] == 0
        assert type(shipment.is_awd) is int
        assert shipment.note == wire["remark"] == ""
        assert type(shipment.note) is str
        assert public["is_awd"] == 0 and public["note"] == ""
        assert shipment.seller_name == wire["seller"]
        assert (
            shipment.tracking_numbers[0].box_id
            == wire["tracking_number_list"][0]["box_id"]
        )
        assert (
            shipment.ship_from_address.address_name == wire["ship_from_address"]["name"]
        )
        assert (
            shipment.ship_to_address.postcode == wire["ship_to_address"]["postal_code"]
        )
        assert len(shipment.items) == len(wire["item_list"])
        for wire_item, item, public_item in zip(
            wire["item_list"], shipment.items, public["items"], strict=True
        ):
            assert type(item) is schema.ShipmentItem
            assert item.asin == wire_item["asin"]
            assert type(item.asin) is str
            assert public_item["asin"] == wire_item["asin"]
            assert item.lsku == wire_item["sku"]
            assert item.curr_item_qty == wire_item["quantity_shipped"]


@pytest.mark.parametrize("model,key,field,helper,factory", FIELD_CASES)
def test_new_fields_are_required_without_defaults_and_use_existing_helpers(
    model: type[BaseModel], key: str, field: str, helper: type[object], factory: Callable[[], dict[str, object]]
) -> None:
    field_info = model.model_fields[field]
    assert field_info.is_required()
    assert get_type_hints(model, include_extras=True)[field] == helper
    assert field_info.validation_alias == (key if key != field else None)
    assert field_info.serialization_alias is None
    for mode, name in (("validation", key), ("serialization", field)):
        document = model.model_json_schema(mode=mode)
        assert name in document["required"]
        assert "default" not in document["properties"][name]
        assert "enum" not in document["properties"][name]


@pytest.mark.parametrize("model,key,field,helper,factory", FIELD_CASES)
def test_synthetic_null_uses_the_approved_helper_output(
    model: type[BaseModel],
    key: str,
    field: str,
    helper: type[object],
    factory: Callable[[], dict[str, object]],
) -> None:
    # Synthesized null is compatibility coverage; no live null was observed.
    payload = factory()
    payload[key] = None
    result = model.model_validate(payload)
    expected = TypeAdapter(helper).validate_python(None)
    assert getattr(result, field) == expected
    assert type(getattr(result, field)) is type(expected)
    assert result.model_dump()[field] == expected
    assert json.loads(result.model_dump_json())[field] == expected


def test_complete_synthetic_response_converts_nulls_at_their_nested_paths() -> None:
    # These nulls are deliberately synthesized, rather than observed live data.
    payload = synthetic_response()
    first = payload["data"]["list"][0]
    first.update(is_awd=None, remark=None)
    first["item_list"][0]["asin"] = None
    result = schema.Shipments.model_validate(payload)
    for by_alias in (False, True):
        public = result.model_dump(by_alias=by_alias)["data"][0]
        assert public["is_awd"] == 0 and type(public["is_awd"]) is int
        assert public["note"] == "" and type(public["note"]) is str
        assert public["items"][0]["asin"] == ""
        assert type(public["items"][0]["asin"]) is str


@pytest.mark.parametrize("model,key,field,helper,factory", FIELD_CASES)
def test_each_new_field_remains_required_when_its_wire_key_is_missing(
    model: type[BaseModel], key: str, field: str, helper: type[object], factory: Callable[[], dict[str, object]]
) -> None:
    payload = factory()
    del payload[key]
    with pytest.raises(ValidationError) as caught:
        model.model_validate(payload)
    assert [(entry["loc"], entry["type"]) for entry in caught.value.errors()] == [
        ((key,), "missing")
    ]


@pytest.mark.parametrize(
    "value",
    [
        None,
        "",
        0,
        1,
        -7,
        42,
        "2",
        " 003 ",
        2.0,
        True,
        False,
        b"7",
        1.5,
        "invalid",
        [],
        {},
    ],
)
def test_is_awd_matches_existing_integer_helper_conversion_and_rejection(value: object) -> None:
    payload = synthetic_shipment()
    payload["is_awd"] = value
    adapter = TypeAdapter(IntOrNone2Zero)
    try:
        expected = adapter.validate_python(value)
    except ValidationError:
        with pytest.raises(ValidationError) as caught:
            schema.Shipment.model_validate(payload)
        assert [entry["loc"] for entry in caught.value.errors()] == [("is_awd",)]
    else:
        result = schema.Shipment.model_validate(payload)
        assert result.is_awd == expected
        assert type(result.is_awd) is type(expected)
        assert result.model_dump()["is_awd"] == adapter.dump_python(expected)
        assert json.loads(result.model_dump_json())["is_awd"] == json.loads(
            adapter.dump_json(expected)
        )


@pytest.mark.parametrize(
    "model,key,field,factory",
    [
        (schema.Shipment, "remark", "note", synthetic_shipment),
        (schema.ShipmentItem, "asin", "asin", synthetic_item),
    ],
)
@pytest.mark.parametrize(
    "value",
    [
        None,
        "",
        "  Synthetic text  ",
        "B000000001",
        b"synthetic",
        bytearray(b"synthetic"),
        0,
        1,
        False,
        1.5,
        [],
        {},
        b"\xff",
    ],
)
def test_text_fields_match_existing_string_helper_conversion_and_rejection(
    model: type[BaseModel], key: str, field: str, factory: Callable[[], dict[str, object]], value: object
) -> None:
    payload = factory()
    payload[key] = value
    adapter = TypeAdapter(StrOrNone2Blank)
    try:
        expected = adapter.validate_python(value)
    except ValidationError:
        with pytest.raises(ValidationError) as caught:
            model.model_validate(payload)
        assert [entry["loc"] for entry in caught.value.errors()] == [(key,)]
    else:
        result = model.model_validate(payload)
        assert getattr(result, field) == expected
        assert type(getattr(result, field)) is type(expected)
        assert result.model_dump()[field] == adapter.dump_python(expected)
        assert json.loads(result.model_dump_json())[field] == json.loads(
            adapter.dump_json(expected)
        )


def test_zid_is_ignored_without_adding_a_shipment_parent_id() -> None:
    payload = synthetic_shipment()
    payload["parent_id"] = 50000002
    result = schema.Shipment.model_validate(payload)
    for by_alias in (False, True):
        dump = result.model_dump(by_alias=by_alias)
        assert "zid" not in dump and "parent_id" not in dump
    assert "zid" not in schema.Shipment.model_fields
    assert "parent_id" not in schema.Shipment.model_fields


def test_account_parent_id_keeps_its_existing_zid_mapping() -> None:
    field = Account.model_fields["parent_id"]
    assert get_type_hints(Account)["parent_id"] is int
    assert field.is_required()
    assert field.validation_alias == "zid"
    assert field.serialization_alias is None
