"""Synthetic adversarial ShipmentBoxes cases; no networking or captured values."""

from __future__ import annotations

from typing import ClassVar
from typing import NoReturn
from pydantic import BaseModel
from copy import deepcopy
import datetime
import json

import pytest
from pydantic import TypeAdapter

from lingxingapi.fba import schema
from lingxingapi.fields import StrOrNone2Blank
from response_contract import ContractError, validate_response
from shipment_boxes_helpers import (
    DIAGNOSTIC_LABELS, expanded_response, synthetic_response,
)

ROOT_KEYS = ("code", "message", "errorDetails", "requestId", "responseTime", "data")
WIRE_PATHS = {
    "root": (), "data": ("data",), "shipment": ("data", "shipmentList", 0),
    "box": ("data", "shipmentList", 0, "shipmentPackingList", 0),
    "item": ("data", "shipmentList", 0, "shipmentPackingList", 0, "productList", 0),
    "pallet": ("data", "shipmentList", 0, "palletList", 0),
}
WIRE_KEYS = {
    "root": ROOT_KEYS, "data": ("inboundPlanId", "shipmentList"),
    "shipment": ("shipmentId", "shipmentPackingList", "palletList"),
    "box": (
        "packageId", "localBoxId", "boxId", "boxName", "total", "weight", "weightUnit",
        "length", "width", "height", "lengthUnit", "productList",
    ),
    "item": (
        "asin", "parentAsin", "msku", "sku", "fnsku", "productName", "title", "url",
        "prepOwner", "labelOwner", "expiration", "quantityInBox",
    ),
    "pallet": ("weight", "weightUnit", "length", "width", "height", "lengthUnit", "quantity", "stackability"),
}
PUBLIC_PATHS = {
    "root": (), "shipment": ("data", 0), "box": ("data", 0, "boxes", 0),
    "item": ("data", 0, "boxes", 0, "items", 0), "pallet": ("data", 0, "pallets", 0),
}
PUBLIC_KEYS = {
    "shipment": ("shipment_id", "boxes", "pallets"),
    "box": (
        "package_id", "box_seq", "box_id", "box_name", "box_item_qty", "weight", "weight_unit",
        "length", "width", "height", "dimension_unit", "items",
    ),
    "item": (
        "asin", "parent_asin", "msku", "lsku", "fnsku", "product_name", "title", "thumbnail_url",
        "prep_owner", "label_owner", "expiration_date", "item_qty",
    ),
    "pallet": ("weight", "weight_unit", "length", "width", "height", "dimension_unit", "pallet_qty", "stackability"),
}


def validate(
    raw: dict[str, object],
    model: type[schema.ShipmentBoxes]=schema.ShipmentBoxes,
    *,
    scenario: str | None=None,
) -> schema.ShipmentBoxes:
    from fba_shipment_boxes_contract import validate_shipment_boxes_response

    return validate_shipment_boxes_response(raw, model, scenario=scenario)


def diagnostic(raw: object) -> tuple[()]:
    from fba_shipment_boxes_contract import validate_diagnostic

    return validate_diagnostic(raw)


def at(value: dict[str, object], path: tuple[str | int, ...]) -> dict[str, str | None]:
    for key in path:
        value = value[key] if type(value) is dict or type(key) is int else getattr(value, key)
    return value


def assert_rejected(
    raw: dict[str, object],
    *,
    model: type[schema.ShipmentBoxes]=schema.ShipmentBoxes,
    scenario: str | None=None,
    status: str="difference",
) -> ContractError:
    before = deepcopy(raw)
    with pytest.raises(ContractError) as caught:
        validate(raw, model, scenario=scenario)
    assert caught.value.status == status
    assert raw == before
    return caught.value


def test_unknown_nested_field_ignored_by_sdk_is_rejected_by_independent_contract() -> None:
    raw = expanded_response()
    raw["data"]["shipmentList"][1]["shipmentPackingList"][1]["productList"][1]["private-key-sentinel"] = "private-value-sentinel"
    # The existing SDK intentionally ignores extras; the acceptance contract must detect them.
    assert schema.ShipmentBoxes.model_validate(deepcopy(raw)).response_count == 2
    error = assert_rejected(raw)
    assert "响应多字段" in str(error) and "private-" not in str(error)


def test_complete_wire_preserves_full_mro_all_records_exact_values_types_aliases_and_counts() -> None:
    raw = expanded_response()
    before = deepcopy(raw)
    parsed = validate(raw)
    assert type(parsed) is schema.ShipmentBoxes and raw == before
    assert type(parsed.response_count) is type(parsed.total_count) is int
    assert parsed.response_count == parsed.total_count == len(raw["data"]["shipmentList"]) == 2
    for wire, row in zip(raw["data"]["shipmentList"], parsed.data, strict=True):
        assert type(row) is schema.ShipmentPackings
        assert len(row.boxes) == len(wire["shipmentPackingList"]) == 2
        assert len(row.pallets) == len(wire["palletList"]) == 2
        for box, box_wire in zip(row.boxes, wire["shipmentPackingList"], strict=True):
            assert type(box) is schema.ShipmentBox
            assert type(box.box_seq) is int and box.box_seq == int(box_wire["localBoxId"])
            assert box.box_item_qty == box_wire["total"] == 7
            assert len(box.items) == len(box_wire["productList"]) == 2
            assert box.box_item_qty != sum(item.item_qty for item in box.items)
            assert all(type(item) is schema.ShipmentBoxItem for item in box.items)
        assert all(type(pallet) is schema.ShipmentPallet for pallet in row.pallets)
    for by_alias in (False, True):
        for mode in ("python", "json"):
            dumped = parsed.model_dump(mode=mode, by_alias=by_alias)
            assert set(dumped) == {"code", "message", "errors", "request_id", "response_time", "response_count", "total_count", "data"}
            for location, public_names in PUBLIC_KEYS.items():
                assert set(at(dumped, PUBLIC_PATHS[location])) == set(public_names)
            assert dumped == json.loads(parsed.model_dump_json(by_alias=by_alias))


@pytest.mark.parametrize("location,key", [(location, key) for location, keys in WIRE_KEYS.items() for key in keys])
def test_every_wire_key_is_required_including_context_nullable_helpers_and_pallets(
    location: str,
    key: str,
) -> None:
    raw = expanded_response()
    del at(raw, WIRE_PATHS[location])[key]
    assert key in str(assert_rejected(raw))


@pytest.mark.parametrize("location", WIRE_PATHS)
def test_unknown_fields_at_every_level_are_rejected_without_disclosing_keys_or_values(location: str) -> None:
    raw = expanded_response()
    at(raw, WIRE_PATHS[location])["private-key-sentinel"] = "private-value-sentinel"
    error = assert_rejected(raw)
    assert "响应多字段" in str(error) and "private-" not in str(error)


@pytest.mark.parametrize("path", [
    ("data", "shipmentList", 1), ("data", "shipmentList", 1, "shipmentPackingList", 1),
    ("data", "shipmentList", 1, "shipmentPackingList", 1, "productList", 1),
    ("data", "shipmentList", 1, "palletList", 1),
])
def test_every_later_record_and_nested_element_is_checked(path: tuple[int | str, ...]) -> None:
    raw = expanded_response()
    at(raw, path)["private-key-sentinel"] = "private-value-sentinel"
    assert "[1]" in str(assert_rejected(raw))


@pytest.mark.parametrize("location", WIRE_PATHS)
def test_shipments_zid_exception_does_not_apply_to_this_endpoint(location: str) -> None:
    raw = expanded_response()
    at(raw, WIRE_PATHS[location])["zid"] = 0
    assert_rejected(raw)


@pytest.mark.parametrize("location,wire,public", [
    (location, wire, public)
    for location, public_names in PUBLIC_KEYS.items()
    for wire, public in zip(WIRE_KEYS[location], public_names, strict=True) if wire != public
])
def test_public_field_names_cannot_replace_required_wire_aliases(
    location: str,
    wire: str,
    public: str,
) -> None:
    raw = expanded_response()
    node = at(raw, WIRE_PATHS[location])
    node[public] = node.pop(wire)
    assert_rejected(raw)


@pytest.mark.parametrize("omit", [("request_id",), ("response_time",), ("request_id", "response_time")])
def test_metadata_copies_are_optional_without_replacing_primary_fields(omit: tuple[str, ...]) -> None:
    raw = expanded_response()
    for key in omit:
        del raw[key]
    assert validate(raw).response_count == 2


@pytest.mark.parametrize("key,value", [
    *(("request_id", value) for value in (None, False, 0, [], {}, "private-copy-sentinel")),
    *(("response_time", value) for value in (False, 0, [], {})),
])
def test_present_metadata_copies_keep_types_and_request_id_equality(
    key: str,
    value: bool | dict[str, object] | int | list[object] | str | None,
) -> None:
    raw = expanded_response()
    raw[key] = value
    error = assert_rejected(raw)
    assert key in str(error) and "private-copy-sentinel" not in str(error)


@pytest.mark.parametrize("value", ["2001-05-07T12:35:00.001", "synthetic-only-distinct-time", ""])
def test_distinct_response_time_strings_preserve_primary_time_and_business_output(value: str) -> None:
    raw = expanded_response()
    expected = validate(raw).model_dump(mode="json")
    raw["response_time"] = value
    before, encoded = deepcopy(raw), json.dumps(raw, ensure_ascii=False)
    parsed = validate(raw)
    assert parsed.response_time == raw["responseTime"]
    for by_alias in (False, True):
        for mode in ("python", "json"):
            assert parsed.model_dump(mode=mode, by_alias=by_alias) == expected
        assert json.loads(parsed.model_dump_json(by_alias=by_alias)) == expected
    assert raw == before and json.dumps(raw, ensure_ascii=False) == encoded


@pytest.mark.parametrize("keys", [("responseTime",), ("response_time",), ("responseTime", "response_time")])
@pytest.mark.parametrize("value", [False, 0, 1.5, [], {}])
def test_each_time_field_rejects_values_invalid_for_the_existing_field_schema(
    keys: tuple[str, ...],
    value: bool | dict[str, object] | float | int | list[object],
) -> None:
    raw = expanded_response()
    for key in keys:
        raw[key] = value
    assert_rejected(raw)


@pytest.mark.parametrize("primary,copy", [
    ("synthetic-only-primary-time", None), (None, "synthetic-only-copy-time"),
    (None, None), ("", None), (None, ""),
])
def test_time_copies_preserve_the_existing_optional_string_domain(
    monkeypatch: pytest.MonkeyPatch,
    primary: str | None,
    copy: str | None,
) -> None:
    from lingxingapi import fields as response_fields
    class SyntheticDateTime(datetime.datetime):
        @classmethod
        def now(cls, tz: datetime.tzinfo | None=None) -> datetime.datetime:
            return cls(2001, 5, 7, 12, 35, 0, tzinfo=tz)

    monkeypatch.setattr(response_fields.datetime, "datetime", SyntheticDateTime)
    raw = expanded_response()
    raw["responseTime"], raw["response_time"] = primary, copy
    before = deepcopy(raw)
    expected = schema.ShipmentBoxes.model_validate(deepcopy(raw)).model_dump(mode="json")
    assert validate(raw).model_dump(mode="json") == expected
    assert raw == before


@pytest.mark.parametrize("difference", ["request_id", "errors", "business"])
def test_distinct_times_do_not_waive_other_metadata_or_business_differences(difference: str) -> None:
    raw = expanded_response()
    raw["response_time"] = "2001-05-07T12:35:00.001"
    if difference == "request_id":
        raw["request_id"] = "private-copy-sentinel"
    elif difference == "errors":
        raw["errors"] = raw["errorDetails"]
    else:
        del raw["data"]["shipmentList"][1]["shipmentPackingList"][1]["productList"][1]["msku"]
    error = assert_rejected(raw)
    assert not any(issue.startswith("$.response_time:") for issue in error.issues)


@pytest.mark.parametrize("wire,copy,public,expected", [
    ("message", None, "message", "success"),
    ("requestId", "request_id", "request_id", ""),
    ("responseTime", "response_time", "response_time", "2001-05-07 12:35:00"),
])
def test_nullable_metadata_keeps_the_existing_base_adjustments(
    monkeypatch: pytest.MonkeyPatch,
    wire: str,
    copy: str | None,
    public: str,
    expected: str,
) -> None:
    from lingxingapi import fields as response_fields
    class SyntheticDateTime(datetime.datetime):
        @classmethod
        def now(cls, tz: datetime.tzinfo | None=None) -> datetime.datetime:
            return cls(2001, 5, 7, 12, 35, 0, tzinfo=tz)

    monkeypatch.setattr(response_fields.datetime, "datetime", SyntheticDateTime)
    raw = expanded_response()
    raw[wire] = None
    if copy:
        raw[copy] = None
    parsed = validate(raw)
    assert type(getattr(parsed, public)) is str and getattr(parsed, public) == expected


def test_null_response_time_allows_the_actual_schema_clock_to_advance_between_parses(monkeypatch: pytest.MonkeyPatch) -> None:
    from lingxingapi import fields as response_fields
    class AdvancingDateTime(datetime.datetime):
        calls: ClassVar[int] = 0

        @classmethod
        def now(cls, tz: datetime.tzinfo | None=None) -> datetime.datetime:
            result = cls(2001, 5, 7, 12, 35, cls.calls, tzinfo=tz)
            cls.calls += 1
            return result

    monkeypatch.setattr(response_fields.datetime, "datetime", AdvancingDateTime)
    raw = expanded_response()
    raw["responseTime"] = raw["response_time"] = None
    parsed = validate(raw)
    assert parsed.response_time == "2001-05-07 12:35:01"
    assert AdvancingDateTime.calls == 3


@pytest.mark.parametrize("value", [None, False, 123, "private-clock-sentinel", "2001-05-07T12:35:01", "2001-05-07 12:35:03"])
def test_generated_response_time_keeps_exact_type_format_and_the_schema_clock_window(
    monkeypatch: pytest.MonkeyPatch,
    value: bool | int | str | None,
) -> None:
    from lingxingapi import fields as response_fields
    class AdvancingDateTime(datetime.datetime):
        calls: ClassVar[int] = 0

        @classmethod
        def now(cls, tz: datetime.tzinfo | None=None) -> datetime.datetime:
            result = cls(2001, 5, 7, 12, 35, cls.calls, tzinfo=tz)
            cls.calls += 1
            return result

    monkeypatch.setattr(response_fields.datetime, "datetime", AdvancingDateTime)
    original = schema.ShipmentBoxes.model_validate

    def parse(cls, raw: object, **kwargs: object) -> schema.ShipmentBoxes:
        result = original(raw, **kwargs)
        result.response_time = value
        return result

    monkeypatch.setattr(schema.ShipmentBoxes, "model_validate", classmethod(parse))
    raw = expanded_response()
    raw["responseTime"] = raw["response_time"] = None
    error = assert_rejected(raw)
    assert "$.response_time" in str(error) and "private-clock" not in str(error)


@pytest.mark.parametrize("mutate_object", [False, True])
def test_generated_response_time_is_frozen_after_window_validation_in_every_dump(
    monkeypatch: pytest.MonkeyPatch,
    mutate_object: bool,
) -> None:
    from lingxingapi import fields as response_fields
    class AdvancingDateTime(datetime.datetime):
        calls: ClassVar[int] = 0

        @classmethod
        def now(cls, tz: datetime.tzinfo | None=None) -> datetime.datetime:
            result = cls(2001, 5, 7, 12, 35, cls.calls, tzinfo=tz)
            cls.calls += 1
            return result

    monkeypatch.setattr(response_fields.datetime, "datetime", AdvancingDateTime)
    original = schema.ShipmentBoxes.model_dump

    def dump(self, **kwargs: object) -> dict[str, object]:
        result = original(self, **kwargs)
        if mutate_object:
            self.response_time = "2001-05-07 12:35:02"
        result["response_time"] = "2001-05-07 12:35:02"
        return result

    monkeypatch.setattr(schema.ShipmentBoxes, "model_dump", dump)
    raw = expanded_response()
    raw["responseTime"] = raw["response_time"] = None
    assert "$.response_time" in str(assert_rejected(raw))


@pytest.mark.parametrize("code", [False, True, "0", "200", None, -1, 400, 0.0])
def test_coerced_or_nonzero_business_codes_never_reach_success_schema(
    monkeypatch: pytest.MonkeyPatch,
    code: bool | float | int | str | None,
) -> None:
    raw, calls = expanded_response(), []
    raw.update(code=code, data=None)

    def parse(cls, value: object, **kwargs: object) -> NoReturn:
        calls.append(value)
        raise AssertionError("private-success-schema-sentinel")

    monkeypatch.setattr(schema.ShipmentBoxes, "model_validate", classmethod(parse))
    error = assert_rejected(raw)
    assert "$.code" in str(error) and "$.data" not in str(error) and calls == []


@pytest.mark.parametrize("location,key", [("data", "shipmentList"), ("shipment", "shipmentPackingList"), ("shipment", "palletList"), ("box", "productList")])
@pytest.mark.parametrize("value", [None, False, 0, "synthetic", {}])
def test_array_fields_keep_actual_schema_and_json_container_contract(
    location: str,
    key: str,
    value: bool | dict[str, object] | int | str | None,
) -> None:
    raw = expanded_response()
    at(raw, WIRE_PATHS[location])[key] = value
    assert_rejected(raw)


@pytest.mark.parametrize("location", ["shipment", "box", "item", "pallet"])
@pytest.mark.parametrize("value", [None, {}])
def test_nested_objects_cannot_be_null_or_empty(location: str, value: dict[str, object] | None) -> None:
    raw = expanded_response()
    path = WIRE_PATHS[location]
    at(raw, path[:-1])[path[-1]] = value
    assert_rejected(raw)


@pytest.mark.parametrize("location,key", [("data", "shipmentList"), ("shipment", "shipmentPackingList"), ("box", "productList")])
def test_unobserved_empty_shipments_boxes_and_items_remain_coverage_gaps(location: str, key: str) -> None:
    raw = expanded_response()
    at(raw, WIRE_PATHS[location])[key] = []
    assert_rejected(raw, status="coverage")


def test_exact_empty_pallet_lists_keep_the_required_field_and_only_prove_its_container() -> None:
    raw = expanded_response()
    for shipment in raw["data"]["shipmentList"]:
        shipment["palletList"] = []
    parsed = validate(raw)
    assert [row.pallets for row in parsed.data] == [[], []]
    assert all("pallets" in row for row in parsed.model_dump()["data"])


@pytest.mark.parametrize("location,key,public", [("box", "localBoxId", "box_seq"), ("box", "total", "box_item_qty"), ("item", "quantityInBox", "item_qty"), ("pallet", "quantity", "pallet_qty")])
@pytest.mark.parametrize("value", [0, False, True, "0", " 003 ", 2.0, -7])
def test_schema_legal_integer_conversions_are_not_replaced_by_raw_type_rules(
    location: str,
    key: str,
    public: str,
    value: bool | float | int | str,
) -> None:
    raw = expanded_response()
    at(raw, WIRE_PATHS[location])[key] = value
    parsed = validate(raw)
    actual = getattr(at(parsed, PUBLIC_PATHS[location]), public)
    assert type(actual) is int and actual == TypeAdapter(int).validate_python(value)


@pytest.mark.parametrize("location,key", [(location, key) for location in ("box", "pallet") for key in ("weight", "length", "width", "height")])
@pytest.mark.parametrize("value", [0, False, True, "0", " 3.25 ", 2, -7.5])
def test_schema_legal_float_conversions_are_preserved(
    location: str,
    key: str,
    value: bool | float | int | str,
) -> None:
    raw = expanded_response()
    at(raw, WIRE_PATHS[location])[key] = value
    parsed = validate(raw)
    actual = getattr(at(parsed, PUBLIC_PATHS[location]), key)
    assert type(actual) is float and actual == TypeAdapter(float).validate_python(value)


@pytest.mark.parametrize("location,wire,public", [
    ("box", "packageId", "package_id"), ("box", "boxId", "box_id"),
    *(("item", wire, public) for wire, public in zip(WIRE_KEYS["item"][:-1], PUBLIC_KEYS["item"][:-1], strict=True)),
])
@pytest.mark.parametrize("value", [None, "", "  synthetic-only  ", "synthetic@example.invalid"])
def test_synthetic_nullable_strings_follow_the_real_helper(
    location: str,
    wire: str,
    public: str,
    value: str | None,
) -> None:
    raw = expanded_response()
    at(raw, WIRE_PATHS[location])[wire] = value
    actual = getattr(at(validate(raw), PUBLIC_PATHS[location]), public)
    assert type(actual) is str and actual == TypeAdapter(StrOrNone2Blank).validate_python(value)


@pytest.mark.parametrize("errors", [None, [], ["synthetic-only-error"], [{"synthetic-only-key": [False, 0, None, "synthetic-only-value"]}]])
def test_error_details_preserve_complete_opaque_standard_json(
    errors: list[dict[str, list[bool | int | str | None]] | str] | None,
) -> None:
    raw = expanded_response()
    raw["errorDetails"] = errors
    assert validate(raw).errors == ([] if errors is None else errors)


@pytest.mark.parametrize("extra", [False, True])
def test_sdk_receives_the_complete_deepcopy_including_unknown_fields(
    monkeypatch: pytest.MonkeyPatch,
    extra: bool,
) -> None:
    raw, seen = expanded_response(), []
    if extra:
        at(raw, WIRE_PATHS["item"])["private-key-sentinel"] = "private-value-sentinel"
    before = deepcopy(raw)
    original = schema.ShipmentBoxes.model_validate

    def parse(cls, value: object, **kwargs: object) -> schema.ShipmentBoxes:
        assert value == before and value is not raw
        assert value["data"] is not raw["data"]
        assert at(value, WIRE_PATHS["item"]) is not at(raw, WIRE_PATHS["item"])
        seen.append(deepcopy(value))
        return original(value, **kwargs)

    monkeypatch.setattr(schema.ShipmentBoxes, "model_validate", classmethod(parse))
    if extra:
        assert_rejected(raw)
    else:
        validate(raw)
    assert seen == [before] and raw == before


@pytest.mark.parametrize("location", ["shipment", "box", "item", "pallet"])
def test_order_duplicate_records_and_multiplicity_are_preserved(location: str) -> None:
    raw = expanded_response()
    values = at(raw, WIRE_PATHS[location][:-1])
    values.append(deepcopy(values[0]))
    output = at(validate(raw), PUBLIC_PATHS[location][:-1])
    assert len(output) == len(values) and output[0] == output[-1]


@pytest.mark.parametrize("corruption", [
    "code", "message", "errors", "request_id", "response_time", "response_count", "total_count",
    "count_bool", "total_bool", "data_type", "shipment_value", "shipment_type", "box_value", "box_type",
    "item_value", "item_type", "pallet_value", "pallet_type", "shipment_empty", "box_empty", "item_empty",
    "pallet_empty", "shipment_order", "box_order", "item_order", "pallet_order", "item_tuple", "missing_pallets", "missing_item_field",
])
def test_corrupted_parsed_fields_shapes_types_order_and_counts_fail_safely(
    monkeypatch: pytest.MonkeyPatch,
    corruption: str,
) -> None:
    original = schema.ShipmentBoxes.model_validate

    def parse(cls, value: object, **kwargs: object) -> schema.ShipmentBoxes:
        parsed = original(value, **kwargs)
        row, box = parsed.data[0], parsed.data[0].boxes[0]
        if corruption in {"code", "response_count", "total_count"}:
            setattr(parsed, corruption, 99)
        elif corruption in {"message", "request_id", "response_time"}:
            setattr(parsed, corruption, "private-parse-sentinel")
        elif corruption == "errors":
            parsed.errors = ["private-parse-sentinel"]
        elif corruption == "count_bool":
            parsed.response_count = True
        elif corruption == "total_bool":
            parsed.total_count = True
        elif corruption == "data_type":
            parsed.data = {}
        elif corruption == "shipment_value":
            row.shipment_id = "private-parse-sentinel"
        elif corruption == "shipment_type":
            parsed.data[0] = row.model_dump()
        elif corruption == "box_value":
            box.box_item_qty = 99
        elif corruption == "box_type":
            row.boxes[0] = box.model_dump()
        elif corruption == "item_value":
            box.items[0].item_qty = 99
        elif corruption == "item_type":
            box.items[0].item_qty = False
        elif corruption == "pallet_value":
            row.pallets[0].pallet_qty = 99
        elif corruption == "pallet_type":
            row.pallets[0] = None
        elif corruption == "shipment_empty":
            parsed.data = []
        elif corruption == "box_empty":
            row.boxes = []
        elif corruption == "item_empty":
            box.items = []
        elif corruption == "pallet_empty":
            row.pallets = []
        elif corruption == "shipment_order":
            parsed.data.reverse()
        elif corruption == "box_order":
            row.boxes.reverse()
        elif corruption == "item_order":
            box.items.reverse()
        elif corruption == "pallet_order":
            row.pallets.reverse()
        elif corruption == "item_tuple":
            box.items = tuple(box.items)
        elif corruption == "missing_pallets":
            delattr(row, "pallets")
        elif corruption == "missing_item_field":
            delattr(box.items[0], "asin")
        return parsed

    monkeypatch.setattr(schema.ShipmentBoxes, "model_validate", classmethod(parse))
    assert "private-parse-sentinel" not in str(assert_rejected(expanded_response()))


@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize("mode", ["python", "json"])
@pytest.mark.parametrize("corruption", [
    "missing", "unknown", "wire_alias", "count_bool", "metadata", "errors_null", "box_value", "box_type",
    "item_value", "item_type", "pallet_value", "pallet_type", "shipment_empty", "box_empty", "item_empty",
    "pallet_empty", "shipment_order", "box_order", "item_order", "pallet_order", "nan", "root_null",
])
def test_all_dump_modes_check_every_field_value_type_order_and_count(
    monkeypatch: pytest.MonkeyPatch,
    by_alias: bool,
    mode: str,
    corruption: str,
) -> None:
    original = schema.ShipmentBoxes.model_dump

    def dump(self, **kwargs: object) -> dict[str, object]:
        value = original(self, **kwargs)
        if kwargs.get("by_alias", False) != by_alias or kwargs.get("mode", "python") != mode:
            return value
        row, box = value["data"][0], value["data"][0]["boxes"][0]
        if corruption == "missing":
            del box["items"][0]["asin"]
        elif corruption == "unknown":
            box["private-output-key-sentinel"] = "private-output-value-sentinel"
        elif corruption == "wire_alias":
            box["productList"] = box.pop("items")
        elif corruption == "count_bool":
            value["response_count"] = True
        elif corruption == "metadata":
            value["request_id"] = "private-output-value-sentinel"
        elif corruption == "errors_null":
            value["errors"] = None
        elif corruption == "box_value":
            box["box_item_qty"] = 99
        elif corruption == "box_type":
            row["boxes"][0] = None
        elif corruption == "item_value":
            box["items"][0]["item_qty"] = 99
        elif corruption == "item_type":
            box["items"][0]["item_qty"] = False
        elif corruption == "pallet_value":
            row["pallets"][0]["pallet_qty"] = 99
        elif corruption == "pallet_type":
            row["pallets"][0] = None
        elif corruption == "shipment_empty":
            value["data"] = []
        elif corruption == "box_empty":
            row["boxes"] = []
        elif corruption == "item_empty":
            box["items"] = []
        elif corruption == "pallet_empty":
            row["pallets"] = []
        elif corruption == "shipment_order":
            value["data"].reverse()
        elif corruption == "box_order":
            row["boxes"].reverse()
        elif corruption == "item_order":
            box["items"].reverse()
        elif corruption == "pallet_order":
            row["pallets"].reverse()
        elif corruption == "nan":
            value["errors"] = [float("nan")]
        elif corruption == "root_null":
            return None
        return value

    monkeypatch.setattr(schema.ShipmentBoxes, "model_dump", dump)
    assert "private-output" not in str(assert_rejected(expanded_response()))


@pytest.mark.parametrize("by_alias", [False, True])
def test_json_text_dump_is_compared_independently_of_python_dump(
    monkeypatch: pytest.MonkeyPatch,
    by_alias: bool,
) -> None:
    original = schema.ShipmentBoxes.model_dump_json

    def dump(self, **kwargs: object) -> str:
        value = json.loads(original(self, **kwargs))
        if kwargs.get("by_alias", False) == by_alias:
            value["data"][0]["boxes"][0]["items"][0]["asin"] = "private-json-sentinel"
        return json.dumps(value)

    monkeypatch.setattr(schema.ShipmentBoxes, "model_dump_json", dump)
    assert "private-json-sentinel" not in str(assert_rejected(expanded_response()))


@pytest.mark.parametrize("operation", ["model_validate", "model_dump", "model_dump_json"])
def test_unexpected_sdk_exceptions_have_safe_error_types_without_private_values(
    monkeypatch: pytest.MonkeyPatch,
    operation: str,
) -> None:
    def fail(*args: object, **kwargs: object) -> NoReturn:
        raise RuntimeError("private-exception-sentinel")

    monkeypatch.setattr(schema.ShipmentBoxes, operation, fail)
    error = assert_rejected(expanded_response())
    assert "RuntimeError" in str(error) and "private-exception-sentinel" not in str(error)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf"), {0: "synthetic"}, b"synthetic"])
def test_nonstandard_json_is_rejected_inside_opaque_errors(value: bytes | dict[int, str] | float) -> None:
    raw = expanded_response()
    raw["errorDetails"] = [value]
    assert_rejected(raw)


def test_exact_mixed_identifier_refusal_only_passes_the_separate_diagnostic_contract() -> None:
    raw = synthetic_response(DIAGNOSTIC_LABELS[0])
    before = deepcopy(raw)
    assert diagnostic(raw) == () and raw == before
    assert_rejected(raw)
    with pytest.raises(ContractError):
        validate_response(raw, schema.ShipmentBoxes)


def test_distinct_diagnostic_time_strings_preserve_the_exact_refusal_contract() -> None:
    raw = synthetic_response(DIAGNOSTIC_LABELS[0])
    raw["response_time"] = raw["responseTime"] + ".001"
    before = deepcopy(raw)
    assert diagnostic(raw) == ()
    assert raw == before


@pytest.mark.parametrize("key,value", [("code", 0), ("code", False), ("message", "synthetic-only-other-refusal"), ("errorDetails", []), ("data", {})])
def test_distinct_diagnostic_times_do_not_waive_business_code_or_refusal_structure(
    key: str,
    value: bool | dict[str, object] | int | list[object] | str,
) -> None:
    raw = synthetic_response(DIAGNOSTIC_LABELS[0])
    raw["response_time"] = raw["responseTime"] + ".001"
    raw[key] = value
    before = deepcopy(raw)
    with pytest.raises(ContractError):
        diagnostic(raw)
    assert raw == before


@pytest.mark.parametrize("key,value", [
    ("code", "-1"), ("code", -1.0), ("code", False), ("code", 1), ("message", "synthetic-different-refusal"),
    ("errorDetails", []), ("data", {}), ("request_id", "private-mismatched-copy"),
])
def test_diagnostic_never_broadens_the_exact_refusal_shape(
    key: str,
    value: bool | dict[str, object] | float | int | list[object] | str,
) -> None:
    raw = synthetic_response(DIAGNOSTIC_LABELS[0])
    raw[key] = value
    with pytest.raises(ContractError):
        diagnostic(raw)


@pytest.mark.parametrize("key", ROOT_KEYS)
def test_diagnostic_requires_every_wire_envelope_field(key: str) -> None:
    raw = synthetic_response(DIAGNOSTIC_LABELS[0])
    del raw[key]
    with pytest.raises(ContractError):
        diagnostic(raw)


@pytest.mark.parametrize("model", [schema.StaPlans, schema.ShipmentPackings, None])
def test_entrypoint_requires_the_exact_registered_response_model(model: type[BaseModel] | None) -> None:
    assert_rejected(expanded_response(), model=model, status="input_error")


def test_response_subclasses_cannot_expand_the_contract() -> None:
    class SyntheticOnlyBoxes(schema.ShipmentBoxes):
        pass

    assert_rejected(expanded_response(), model=SyntheticOnlyBoxes, status="input_error")


@pytest.mark.parametrize("scenario", ["empty_expected", "empty-pallets", "synthetic-only-unknown", "", False, 0, []])
def test_unknown_scenarios_do_not_grant_exceptions(scenario: bool | int | list[object] | str) -> None:
    assert_rejected(expanded_response(), scenario=scenario, status="input_error")


@pytest.mark.parametrize("raw", [None, [], "synthetic-only", False, 0])
def test_nonobject_inputs_raise_safe_contract_errors(raw: bool | int | list[object] | str | None) -> None:
    assert_rejected(raw)
