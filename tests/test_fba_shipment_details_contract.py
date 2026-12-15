"""ShipmentDetails synthetic adversarial cases; no business requests or private data."""

from __future__ import annotations

from typing import NoReturn
from pydantic import BaseModel
from copy import deepcopy
import json

import pytest
from pydantic import TypeAdapter

from lingxingapi.fba import schema
from lingxingapi.fields import StrOrNone2Blank
from response_contract import ContractError, validate_response
from shipment_details_helpers import (
    DIAGNOSTIC_LABELS, synthetic_response, synthetic_shipment,
)

ROOT_KEYS = ("code", "message", "errorDetails", "requestId", "responseTime", "data")
WIRE_PATHS = {
    "root": (), "data": ("data",), "shipment": ("data", "shipmentList", 0),
    "from_address": ("data", "shipmentList", 0, "sendAddress"),
    "to_address": ("data", "shipmentList", 0, "shippingAddress"),
    "contact": ("data", "shipmentList", 0, "shipperContact"),
    "tracking": ("data", "shipmentList", 0, "trackingNumberList", 0),
    "item": ("data", "shipmentList", 0, "itemList", 0),
}
WIRE_KEYS = {
    "root": ROOT_KEYS, "data": ("inboundPlanId", "shipmentList"),
    "shipment": (
        "sid", "shipmentId", "shipmentName", "shipmentConfirmationId", "status", "alphaCode",
        "shippingMode", "shippingSolution", "shipingTime", "startDate", "endDate", "pickUpId",
        "amazonReferenceId", "warehouseId", "inboundRegion", "sendAddress", "shippingAddress",
        "shipperContact", "trackingNumber", "trackingNumberList", "itemCount", "itemList",
    ),
    "from_address": (
        "countryCode", "country", "stateOrProvinceCode", "city", "addressLine1", "addressLine2",
        "addressName", "postalCode", "email", "phoneNumber",
    ),
    "to_address": (
        "countryCode", "country", "stateOrProvinceCode", "city", "addressLine1", "addressLine2",
        "addressName", "postalCode", "email", "phoneNumber",
    ),
    "contact": ("shipperName", "email", "phoneNumber"),
    "tracking": ("boxId", "trackingNumber"),
    "item": (
        "asin", "parentAsin", "msku", "sku", "fnsku", "productName", "title", "url",
        "prepOwner", "labelOwner", "expiration", "quantity",
    ),
}
PUBLIC_PATHS = {
    "root": (), "shipment": ("data", 0), "from_address": ("data", 0, "ship_from_address"),
    "to_address": ("data", 0, "ship_to_address"), "contact": ("data", 0, "shipper_contact"),
    "tracking": ("data", 0, "tracking_numbers", 0), "item": ("data", 0, "items", 0),
}
PUBLIC_KEYS = {
    "shipment": (
        "sid", "shipment_id", "shipment_name", "shipment_confirmation_id", "shipment_status",
        "transport_code", "shipping_mode", "shipping_solution", "shipping_date", "delivery_start_date",
        "delivery_end_date", "bill_of_lading_number", "amazon_reference_id", "fulfillment_center_id",
        "inbound_region", "ship_from_address", "ship_to_address", "shipper_contact", "tracking_number",
        "tracking_numbers", "item_count", "items",
    ),
    "from_address": (
        "country_code", "country", "state", "city", "address_line1", "address_line2",
        "address_name", "postcode", "email", "phone",
    ),
    "to_address": (
        "country_code", "country", "state", "city", "address_line1", "address_line2",
        "address_name", "postcode", "email", "phone",
    ),
    "contact": ("shipper_name", "shipper_email", "shipper_phone"),
    "tracking": ("box_id", "tracking_number"),
    "item": (
        "asin", "parent_asin", "msku", "lsku", "fnsku", "product_name", "title", "thumbnail_url",
        "prep_owner", "label_owner", "expiration_date", "item_qty",
    ),
}


def validate(
    raw: dict[str, object],
    model: type[schema.ShipmentDetails]=schema.ShipmentDetails,
    *,
    scenario: str | None=None,
) -> schema.ShipmentDetails:
    from fba_shipment_details_contract import validate_shipment_details_response

    return validate_shipment_details_response(raw, model, scenario=scenario)


def diagnostic(raw: object) -> tuple[()]:
    from fba_shipment_details_contract import validate_diagnostic

    return validate_diagnostic(raw)


def at(value: dict[str, object], path: tuple[str | int, ...]) -> dict[str, int | str | None]:
    for key in path:
        value = value[key] if type(value) is dict or type(key) is int else getattr(value, key)
    return value


def response() -> dict[str, object]:
    raw = synthetic_response()
    raw["data"]["shipmentList"].append(synthetic_shipment("second"))
    raw["data"]["shipmentList"][1]["itemList"][1]["quantity"] = 11
    return raw


def assert_rejected(
    raw: dict[str, object],
    *,
    model: type[schema.ShipmentDetails]=schema.ShipmentDetails,
    scenario: str | None=None,
    status: str="difference",
) -> ContractError:
    before = deepcopy(raw)
    with pytest.raises(ContractError) as caught:
        validate(raw, model, scenario=scenario)
    assert caught.value.status == status
    assert raw == before
    return caught.value


def test_complete_wire_uses_actual_mro_and_preserves_all_aliases_values_types_and_counts() -> None:
    raw = response()
    before = deepcopy(raw)
    parsed = validate(raw)
    assert type(parsed) is schema.ShipmentDetails and raw == before
    assert type(parsed.response_count) is type(parsed.total_count) is int
    assert parsed.response_count == parsed.total_count == len(raw["data"]["shipmentList"]) == 2
    for wire_row, row in zip(raw["data"]["shipmentList"], parsed.data, strict=True):
        assert type(row) is schema.ShipmentDetail
        assert type(row.shipper_contact) is schema.ShipmentDetailShipperContact
        assert type(row.ship_from_address) is type(row.ship_to_address) is schema.ShipmentDetailAddress
        assert row.item_count == wire_row["itemCount"] == 7
        assert len(row.items) == len(wire_row["itemList"]) == 2
        assert row.item_count != sum(item.item_qty for item in row.items)
        assert all(type(item) is schema.StaPlanItem for item in row.items)
        assert all(type(tracking) is schema.ShipmentDetailTrackingNumber for tracking in row.tracking_numbers)
    for by_alias in (False, True):
        for mode in ("python", "json"):
            dumped = parsed.model_dump(mode=mode, by_alias=by_alias)
            assert set(dumped) == {"code", "message", "errors", "request_id", "response_time", "response_count", "total_count", "data"}
            for location, public_names in PUBLIC_KEYS.items():
                public = at(dumped, PUBLIC_PATHS[location])
                assert set(public) == set(public_names)
                for wire_name, public_name in zip(WIRE_KEYS[location], public_names, strict=True):
                    original = at(raw, WIRE_PATHS[location])[wire_name]
                    if type(original) not in (dict, list):
                        expected = "" if original is None else original
                        assert type(public[public_name]) is type(expected)
                        assert public[public_name] == expected
            assert dumped == json.loads(parsed.model_dump_json(by_alias=by_alias))


@pytest.mark.parametrize("location,key", [(location, key) for location, keys in WIRE_KEYS.items() for key in keys])
def test_every_wire_field_is_required_including_context_and_nullable_fields(location: str, key: str) -> None:
    raw = response()
    del at(raw, WIRE_PATHS[location])[key]
    assert key in str(assert_rejected(raw))


@pytest.mark.parametrize("location", WIRE_PATHS)
def test_unknown_fields_at_every_level_are_rejected_without_disclosing_keys_or_values(location: str) -> None:
    raw = response()
    at(raw, WIRE_PATHS[location])["private-key-sentinel"] = "private-value-sentinel"
    error = assert_rejected(raw)
    assert "响应多字段" in str(error) and "private-" not in str(error)


@pytest.mark.parametrize("path", [
    ("data", "shipmentList", 1), ("data", "shipmentList", 1, "sendAddress"),
    ("data", "shipmentList", 1, "shippingAddress"), ("data", "shipmentList", 1, "shipperContact"),
    ("data", "shipmentList", 1, "itemList", 1), ("data", "shipmentList", 1, "trackingNumberList", 1),
])
def test_later_records_and_nested_elements_are_not_ignored(path: tuple[int | str, ...]) -> None:
    raw = response()
    at(raw, path)["private-key-sentinel"] = "private-value-sentinel"
    error = assert_rejected(raw)
    assert "[1]" in str(error) and "private-" not in str(error)


@pytest.mark.parametrize("location", ["root", "data", "shipment", "item", "contact"])
def test_shipments_zid_exception_does_not_apply_to_shipment_details(location: str) -> None:
    raw = response()
    at(raw, WIRE_PATHS[location])["zid"] = 0
    assert_rejected(raw)


@pytest.mark.parametrize("location,wire,public", [
    (location, wire, public)
    for location, public_names in PUBLIC_KEYS.items()
    for wire, public in zip(WIRE_KEYS[location], public_names, strict=True) if wire != public
])
def test_wire_aliases_cannot_be_replaced_by_public_output_names(location: str, wire: str, public: str) -> None:
    raw = response()
    node = at(raw, WIRE_PATHS[location])
    node[public] = node.pop(wire)
    assert_rejected(raw)


@pytest.mark.parametrize("omit", [("request_id",), ("response_time",), ("request_id", "response_time")])
def test_metadata_copies_are_optional_but_never_replace_primary_fields(omit: tuple[str, ...]) -> None:
    raw = response()
    for key in omit:
        del raw[key]
    assert validate(raw).response_count == 2


@pytest.mark.parametrize("key,value", [
    *(("request_id", value) for value in (None, False, 0, [], {}, "private-copy-sentinel")),
    *(("response_time", value) for value in (None, False, 0, [], {})),
])
def test_present_metadata_copies_keep_types_and_request_id_equality(
    key: str,
    value: bool | dict[str, object] | int | list[object] | str | None,
) -> None:
    raw = response()
    raw[key] = value
    error = assert_rejected(raw)
    assert key in str(error) and "private-copy-sentinel" not in str(error)


@pytest.mark.parametrize("value", ["2001-05-07T12:35:00.001", "synthetic-only-distinct-time", ""])
def test_distinct_response_time_strings_preserve_primary_time_and_business_output(value: str) -> None:
    raw = response()
    expected = validate(raw).model_dump(mode="json")
    raw["response_time"] = value
    before = deepcopy(raw)
    parsed = validate(raw)
    assert parsed.response_time == raw["responseTime"]
    for by_alias in (False, True):
        assert parsed.model_dump(mode="json", by_alias=by_alias) == expected
    assert raw == before


@pytest.mark.parametrize("keys", [("responseTime",), ("response_time",), ("responseTime", "response_time")])
@pytest.mark.parametrize("value", [None, 0, False])
def test_each_time_field_rejects_nonstring_values_even_when_both_copies_match(
    keys: tuple[str, ...],
    value: bool | int | None,
) -> None:
    raw = response()
    for key in keys:
        raw[key] = value
    assert_rejected(raw)


@pytest.mark.parametrize("difference", ["request_id", "errors", "business"])
def test_distinct_times_do_not_waive_other_metadata_or_business_differences(difference: str) -> None:
    raw = response()
    raw["response_time"] = "2001-05-07T12:35:00.001"
    if difference == "request_id":
        raw["request_id"] = "private-copy-sentinel"
    elif difference == "errors":
        raw["errors"] = raw["errorDetails"]
    else:
        del raw["data"]["shipmentList"][0]["shipmentId"]
    assert_rejected(raw)


@pytest.mark.parametrize("code", [False, True, "0", "200", None, -1, 400, 0.0])
def test_nonzero_or_coerced_code_never_reaches_success_schema(
    monkeypatch: pytest.MonkeyPatch,
    code: bool | float | int | str | None,
) -> None:
    raw, calls = response(), []
    raw.update(code=code, data=None)

    def parse(cls, value: object, **kwargs: object) -> NoReturn:
        calls.append(value)
        raise AssertionError("private-success-schema-sentinel")

    monkeypatch.setattr(schema.ShipmentDetails, "model_validate", classmethod(parse))
    error = assert_rejected(raw)
    assert "$.code" in str(error) and "$.data" not in str(error) and calls == []


@pytest.mark.parametrize("value", [None, False, 0, "synthetic", {}])
@pytest.mark.parametrize("key", ["shipmentList", "itemList", "trackingNumberList"])
def test_array_fields_keep_their_schema_and_json_container_contract(
    key: str,
    value: bool | dict[str, object] | int | str | None,
) -> None:
    raw = response()
    node = raw["data"] if key == "shipmentList" else at(raw, WIRE_PATHS["shipment"])
    node[key] = value
    assert_rejected(raw)


@pytest.mark.parametrize("location", ["from_address", "to_address", "contact", "item", "tracking"])
def test_nested_objects_cannot_be_null_or_replaced_by_empty_objects(location: str) -> None:
    for value in (None, {}):
        raw = response()
        path = WIRE_PATHS[location]
        at(raw, path[:-1])[path[-1]] = value
        assert_rejected(raw)


@pytest.mark.parametrize("key", ["shipmentList", "itemList"])
def test_unobserved_empty_shipments_and_items_remain_coverage_gaps(key: str) -> None:
    raw = response()
    node = raw["data"] if key == "shipmentList" else at(raw, WIRE_PATHS["shipment"])
    node[key] = []
    assert_rejected(raw, status="coverage")


def test_exact_empty_tracking_lists_keep_the_field_and_only_prove_the_container() -> None:
    raw = response()
    for row in raw["data"]["shipmentList"]:
        row["trackingNumberList"] = []
    parsed = validate(raw)
    assert [row.tracking_numbers for row in parsed.data] == [[], []]
    assert all("tracking_numbers" in row for row in parsed.model_dump()["data"])


@pytest.mark.parametrize("location,key", [("shipment", "sid"), ("shipment", "itemCount"), ("item", "quantity")])
@pytest.mark.parametrize("value", [0, False, True, "0", " 003 ", 2.0, -7])
def test_schema_legal_integer_conversions_are_not_rewritten_by_preflight(
    location: str,
    key: str,
    value: bool | float | int | str,
) -> None:
    raw = response()
    at(raw, WIRE_PATHS[location])[key] = value
    parsed = validate(raw)
    output = at(parsed, PUBLIC_PATHS[location])
    name = {"sid": "sid", "itemCount": "item_count", "quantity": "item_qty"}[key]
    expected = TypeAdapter(int).validate_python(value)
    assert getattr(output, name) == expected and type(getattr(output, name)) is int


@pytest.mark.parametrize("public,wire", list(zip(PUBLIC_KEYS["contact"], WIRE_KEYS["contact"], strict=True)))
@pytest.mark.parametrize("value", [None, "", "  synthetic-only  ", "synthetic@example.invalid"])
def test_synthetic_contact_strings_follow_the_existing_helper(
    public: str,
    wire: str,
    value: str | None,
) -> None:
    raw = response()
    at(raw, WIRE_PATHS["contact"])[wire] = value
    parsed = validate(raw)
    expected = TypeAdapter(StrOrNone2Blank).validate_python(value)
    assert getattr(parsed.data[0].shipper_contact, public) == expected
    assert type(getattr(parsed.data[0].shipper_contact, public)) is str


@pytest.mark.parametrize("errors", [None, [], ["synthetic-only-error"], [{"synthetic-only-key": [False, 0, None, "synthetic-only-value"]}]])
def test_error_details_preserve_opaque_standard_json(
    errors: list[dict[str, list[bool | int | str | None]] | str] | None,
) -> None:
    raw = response()
    raw["errorDetails"] = errors
    assert validate(raw).errors == ([] if errors is None else errors)


@pytest.mark.parametrize("extra", [False, True])
def test_actual_sdk_receives_complete_deepcopy_without_removing_contact_or_unknown_fields(
    monkeypatch: pytest.MonkeyPatch,
    extra: bool,
) -> None:
    raw, seen = response(), []
    if extra:
        raw["private-key-sentinel"] = "private-value-sentinel"
    before = deepcopy(raw)
    original = schema.ShipmentDetails.model_validate

    def parse(cls, value: object, **kwargs: object) -> schema.ShipmentDetails:
        assert value == before and value is not raw
        assert value["data"] is not raw["data"]
        assert at(value, WIRE_PATHS["contact"]) is not at(raw, WIRE_PATHS["contact"])
        seen.append(deepcopy(value))
        return original(value, **kwargs)

    monkeypatch.setattr(schema.ShipmentDetails, "model_validate", classmethod(parse))
    if extra:
        assert_rejected(raw)
    else:
        validate(raw)
    assert seen == [before] and raw == before


@pytest.mark.parametrize("location", ["shipment", "item", "tracking"])
def test_order_duplicates_and_multiplicity_are_preserved(location: str) -> None:
    raw = response()
    path = WIRE_PATHS[location][:-1]
    values = at(raw, path)
    values.append(deepcopy(values[0]))
    parsed = validate(raw)
    output = at(parsed, PUBLIC_PATHS[location][:-1])
    assert len(output) == len(values) and output[0] == output[-1]


@pytest.mark.parametrize("corruption", [
    "code", "message", "errors", "request_id", "response_time", "response_count", "total_count",
    "count_bool", "total_bool", "data_type", "shipment_value", "shipment_type", "contact_value",
    "contact_type", "address_value", "item_value", "item_type", "tracking_value", "tracking_type",
    "shipment_empty", "item_empty", "tracking_empty", "shipment_order", "item_order", "tracking_order",
    "item_tuple", "missing_contact", "missing_item_field",
])
def test_corrupted_parsed_values_shapes_selected_types_and_counts_fail_safely(
    monkeypatch: pytest.MonkeyPatch,
    corruption: str,
) -> None:
    original = schema.ShipmentDetails.model_validate

    def parse(cls, value: object, **kwargs: object) -> schema.ShipmentDetails:
        parsed = original(value, **kwargs)
        row = parsed.data[0]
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
            row.shipment_name = "private-parse-sentinel"
        elif corruption == "shipment_type":
            parsed.data[0] = row.model_dump()
        elif corruption == "contact_value":
            row.shipper_contact.shipper_name = "private-parse-sentinel"
        elif corruption == "contact_type":
            row.shipper_contact = {}
        elif corruption == "address_value":
            row.ship_to_address.city = "private-parse-sentinel"
        elif corruption == "item_value":
            row.items[0].item_qty = 99
        elif corruption == "item_type":
            row.items[0].item_qty = False
        elif corruption == "tracking_value":
            row.tracking_numbers[0].box_id = "private-parse-sentinel"
        elif corruption == "tracking_type":
            row.tracking_numbers[0] = None
        elif corruption == "shipment_empty":
            parsed.data = []
        elif corruption == "item_empty":
            row.items = []
        elif corruption == "tracking_empty":
            row.tracking_numbers = []
        elif corruption == "shipment_order":
            parsed.data.reverse()
        elif corruption == "item_order":
            row.items.reverse()
        elif corruption == "tracking_order":
            row.tracking_numbers.reverse()
        elif corruption == "item_tuple":
            row.items = tuple(row.items)
        elif corruption == "missing_contact":
            delattr(row, "shipper_contact")
        elif corruption == "missing_item_field":
            delattr(row.items[0], "asin")
        return parsed

    monkeypatch.setattr(schema.ShipmentDetails, "model_validate", classmethod(parse))
    assert "private-parse-sentinel" not in str(assert_rejected(response()))


@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize("mode", ["python", "json"])
@pytest.mark.parametrize("corruption", [
    "missing", "unknown", "wire_alias", "count_bool", "metadata", "errors_null", "contact_value", "contact_type",
    "address_value", "item_value", "item_type", "tracking_value", "data_empty", "items_empty",
    "tracking_empty", "shipment_order", "item_order", "tracking_order", "nan", "root_null",
])
def test_all_dump_modes_check_exact_fields_values_types_order_and_counts(
    monkeypatch: pytest.MonkeyPatch,
    by_alias: bool,
    mode: str,
    corruption: str,
) -> None:
    original = schema.ShipmentDetails.model_dump

    def dump(self, **kwargs: object) -> dict[str, object] | None:
        value = original(self, **kwargs)
        if kwargs.get("by_alias", False) != by_alias or kwargs.get("mode", "python") != mode:
            return value
        row = value["data"][0]
        if corruption == "missing":
            del row["shipper_contact"]["shipper_name"]
        elif corruption == "unknown":
            row["private-output-key-sentinel"] = "private-output-value-sentinel"
        elif corruption == "wire_alias":
            row["shipperContact"] = row.pop("shipper_contact")
        elif corruption == "count_bool":
            value["response_count"] = True
        elif corruption == "metadata":
            value["request_id"] = "private-output-value-sentinel"
        elif corruption == "errors_null":
            value["errors"] = None
        elif corruption == "contact_value":
            row["shipper_contact"]["shipper_name"] = "private-output-value-sentinel"
        elif corruption == "contact_type":
            row["shipper_contact"] = None
        elif corruption == "address_value":
            row["ship_to_address"]["city"] = "private-output-value-sentinel"
        elif corruption == "item_value":
            row["items"][0]["item_qty"] = 99
        elif corruption == "item_type":
            row["items"][0]["item_qty"] = False
        elif corruption == "tracking_value":
            row["tracking_numbers"][0]["box_id"] = "private-output-value-sentinel"
        elif corruption == "data_empty":
            value["data"] = []
        elif corruption == "items_empty":
            row["items"] = []
        elif corruption == "tracking_empty":
            row["tracking_numbers"] = []
        elif corruption == "shipment_order":
            value["data"].reverse()
        elif corruption == "item_order":
            row["items"].reverse()
        elif corruption == "tracking_order":
            row["tracking_numbers"].reverse()
        elif corruption == "nan":
            value["errors"] = [float("nan")]
        elif corruption == "root_null":
            return None
        return value

    monkeypatch.setattr(schema.ShipmentDetails, "model_dump", dump)
    assert "private-output" not in str(assert_rejected(response()))


@pytest.mark.parametrize("by_alias", [False, True])
def test_json_text_dump_is_also_compared_without_trusting_python_dump(
    monkeypatch: pytest.MonkeyPatch,
    by_alias: bool,
) -> None:
    original = schema.ShipmentDetails.model_dump_json

    def dump(self, **kwargs: object) -> str:
        value = json.loads(original(self, **kwargs))
        if kwargs.get("by_alias", False) == by_alias:
            value["data"][0]["shipper_contact"]["shipper_email"] = "private-json-sentinel"
        return json.dumps(value)

    monkeypatch.setattr(schema.ShipmentDetails, "model_dump_json", dump)
    assert "private-json-sentinel" not in str(assert_rejected(response()))


@pytest.mark.parametrize("operation", ["model_validate", "model_dump", "model_dump_json"])
def test_unexpected_sdk_exceptions_are_reported_without_input_values(
    monkeypatch: pytest.MonkeyPatch,
    operation: str,
) -> None:
    def fail(*args: object, **kwargs: object) -> NoReturn:
        raise RuntimeError("private-exception-sentinel")

    monkeypatch.setattr(schema.ShipmentDetails, operation, fail)
    error = assert_rejected(response())
    assert "RuntimeError" in str(error) and "private-exception-sentinel" not in str(error)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf"), {0: "synthetic"}, b"synthetic"])
def test_nonstandard_json_is_rejected_even_inside_opaque_errors(value: bytes | dict[int, str] | float) -> None:
    raw = response()
    raw["errorDetails"] = [value]
    with pytest.raises(ContractError):
        validate(raw)


@pytest.mark.parametrize("label", DIAGNOSTIC_LABELS)
def test_exact_mixed_parameter_refusals_only_pass_the_separate_diagnostic_checker(label: str) -> None:
    raw = synthetic_response(label)
    before = deepcopy(raw)
    assert diagnostic(raw) == () and raw == before
    assert_rejected(raw)
    with pytest.raises(ContractError):
        validate_response(raw, schema.ShipmentDetails)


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
def test_diagnostic_checker_never_broadens_the_exact_refusal_shape(
    key: str,
    value: bool | dict[str, object] | float | int | list[object] | str,
) -> None:
    raw = synthetic_response(DIAGNOSTIC_LABELS[0])
    raw[key] = value
    with pytest.raises(ContractError):
        diagnostic(raw)


@pytest.mark.parametrize("key", ROOT_KEYS)
def test_diagnostic_requires_all_wire_envelope_fields(key: str) -> None:
    raw = synthetic_response(DIAGNOSTIC_LABELS[0])
    del raw[key]
    with pytest.raises(ContractError):
        diagnostic(raw)


@pytest.mark.parametrize("model", [schema.StaPlans, schema.ShipmentDetail, None])
def test_entrypoint_only_accepts_exact_response_model(model: type[BaseModel] | None) -> None:
    assert_rejected(response(), model=model, status="input_error")


def test_response_subclasses_cannot_expand_the_approved_contract() -> None:
    class SyntheticOnlyDetails(schema.ShipmentDetails):
        pass

    assert_rejected(response(), model=SyntheticOnlyDetails, status="input_error")


@pytest.mark.parametrize("scenario", ["empty_expected", "synthetic-only-unknown", "", False, 0, []])
def test_unknown_scenarios_never_grant_exceptions(scenario: bool | int | list[object] | str) -> None:
    assert_rejected(response(), scenario=scenario, status="input_error")


@pytest.mark.parametrize("raw", [None, [], "synthetic-only", False, 0])
def test_nonobject_inputs_have_safe_contract_errors(raw: bool | int | list[object] | str | None) -> None:
    assert_rejected(raw)
