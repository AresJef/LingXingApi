"""PlacementOptions synthetic counterexamples; no raw evidence or credentials read."""

from __future__ import annotations

from typing import NoReturn
from pydantic import BaseModel
from copy import deepcopy
import json
from typing import get_type_hints

import pytest
from pydantic import ValidationError
from pydantic_core import PydanticUndefined

from lingxingapi.fba import schema
from lingxingapi.fields import StrOrNone2Blank
from placement_options_helpers import response as synthetic_response
from response_contract import ContractError

EMPTY_SCENARIO = "empty-placement-options"
WIRE_KEYS = {
    "root": ("code", "message", "errorDetails", "requestId", "responseTime", "data"),
    "data": ("inboundPlanId", "placementOptionList"),
    "option": (
        "placementOptionId", "placementStatus", "expiration", "feeCount", "fees",
        "shipmentInformationList",
    ),
    "expiration": (
        "year", "monthValue", "dayOfMonth", "hour", "minute", "second", "nano",
        "dayOfYear", "month", "dayOfWeek", "offset",
    ),
    "offset": ("id", "totalSeconds", "rules"),
    "rules": ("transitions", "transitionRules", "fixedOffset"),
    "fee": ("target", "type", "amount", "code"),
    "shipment": (
        "shipmentId", "shipmentName", "wareHouseId", "postalCodeMark", "address",
        "itemCount", "quantity", "itemList",
    ),
    "address": (
        "countryCode", "stateOrProvinceCode", "city", "addressLine1", "addressLine2",
        "name", "postalCode", "companyName", "email", "phoneNumber",
    ),
    "item": (
        "asin", "parentAsin", "msku", "sku", "fnsku", "productName", "title", "url",
        "quantity",
    ),
}
PUBLIC_KEYS = {
    "option": (
        "placement_option_id", "placement_status", "expiration", "total_fee", "fees",
        "shipments",
    ),
    "expiration": (
        "year", "month", "day", "hour", "minute", "second", "nano", "day_of_year",
        "month_name", "weekday_name", "offset",
    ),
    "offset": ("timezone_id", "seconds", "rules"),
    "rules": ("transitions", "transition_rules", "is_fixed_offset"),
    "fee": ("charge", "type", "amount", "currency_code"),
    "shipment": (
        "shipment_id", "shipment_name", "fulfillment_center_id", "inbound_region",
        "ship_to_address", "item_count", "items_qty", "items",
    ),
    "address": (
        "country_code", "state", "city", "address_line1", "address_line2", "address_name",
        "postcode", "company_name", "email", "phone",
    ),
    "item": (
        "asin", "parent_asin", "msku", "lsku", "fnsku", "product_name", "title",
        "thumbnail_url", "item_qty",
    ),
}
WIRE_PATHS = {
    "root": (),
    "data": ("data",),
    "option": ("data", "placementOptionList", 0),
    "expiration": ("data", "placementOptionList", 0, "expiration"),
    "offset": ("data", "placementOptionList", 0, "expiration", "offset"),
    "rules": ("data", "placementOptionList", 0, "expiration", "offset", "rules"),
    "fee": ("data", "placementOptionList", 0, "fees", 0),
    "shipment": ("data", "placementOptionList", 0, "shipmentInformationList", 0),
    "address": ("data", "placementOptionList", 0, "shipmentInformationList", 0, "address"),
    "item": ("data", "placementOptionList", 0, "shipmentInformationList", 0, "itemList", 0),
}
PUBLIC_PATHS = {
    "root": (),
    "option": ("data", 0),
    "expiration": ("data", 0, "expiration"),
    "offset": ("data", 0, "expiration", "offset"),
    "rules": ("data", 0, "expiration", "offset", "rules"),
    "fee": ("data", 0, "fees", 0),
    "shipment": ("data", 0, "shipments", 0),
    "address": ("data", 0, "shipments", 0, "ship_to_address"),
    "item": ("data", 0, "shipments", 0, "items", 0),
}
ALIASES = [
    (location, wire_name, public_name)
    for location in PUBLIC_KEYS
    for wire_name, public_name in zip(WIRE_KEYS[location], PUBLIC_KEYS[location], strict=True)
    if wire_name != public_name
] + [("data", "inboundPlanId", "inbound_plan_id"), ("data", "placementOptionList", "data")]
NULLABLE_FIELDS = (
    [("address", key) for key in WIRE_KEYS["address"]]
    + [("item", key) for key in WIRE_KEYS["item"][:-1]]
    + [("shipment", "postalCodeMark"), ("shipment", "shipmentName")]
)
INTEGER_FIELDS = (
    [("expiration", key) for key in WIRE_KEYS["expiration"][:8]]
    + [("offset", "totalSeconds"), ("shipment", "itemCount"), ("shipment", "quantity"), ("item", "quantity")]
)
NUMBER_FIELDS = [("option", "feeCount"), ("fee", "amount")]
ARRAY_FIELDS = [
    ("data", "placementOptionList"), ("option", "fees"),
    ("option", "shipmentInformationList"), ("shipment", "itemList"),
    ("rules", "transitions"), ("rules", "transitionRules"),
]


def validate(
    raw: dict[str, object],
    model: type[schema.PlacementOptions]=schema.PlacementOptions,
    *,
    scenario: str | None=None,
) -> schema.PlacementOptions:
    from fba_placement_options_contract import validate_placement_options_response

    return validate_placement_options_response(raw, model, scenario=scenario)


def at(
    value: dict[str, object] | schema.PlacementOptions,
    path: tuple[str | int, ...],
) -> dict[str, object] | schema.PlacementOptions:
    for key in path:
        value = value[key] if type(value) is dict or isinstance(key, int) else getattr(value, key)
    return value


def wire(raw: dict[str, object], location: str) -> dict[str, object]:
    return at(raw, WIRE_PATHS[location])


def response() -> dict[str, object]:
    """Multiple synthetic elements prove later-element checks and order preservation."""
    raw = synthetic_response()
    options = raw["data"]["placementOptionList"]
    options.append(deepcopy(options[0]))
    options[1]["placementOptionId"] += "-second"
    for option in options:
        option["fees"].append(deepcopy(option["fees"][0]))
        option["fees"][1]["target"] = "synthetic-only-second-fee"
        option["shipmentInformationList"].append(deepcopy(option["shipmentInformationList"][0]))
        option["shipmentInformationList"][1]["shipmentId"] += "-second"
    return raw


def assert_rejected_unchanged(
    raw: dict[str, object],
    *,
    scenario: str | None=None,
    status: str="difference",
) -> ContractError:
    before, encoded = deepcopy(raw), json.dumps(raw, ensure_ascii=False)
    with pytest.raises(ContractError) as caught:
        validate(raw, scenario=scenario)
    assert caught.value.status == status
    assert raw == before and json.dumps(raw, ensure_ascii=False) == encoded
    return caught.value


def test_complete_wire_uses_real_sdk_and_preserves_every_nested_value_and_type() -> None:
    raw = response()
    before, encoded = deepcopy(raw), json.dumps(raw, ensure_ascii=False)
    parsed = validate(raw)
    assert type(parsed) is schema.PlacementOptions
    assert type(parsed.response_count) is type(parsed.total_count) is int
    assert parsed.response_count == parsed.total_count == 2
    for wire_option, option in zip(raw["data"]["placementOptionList"], parsed.data, strict=True):
        assert type(option) is schema.PlacementOption
        assert type(option.total_fee) is float and option.total_fee == float(wire_option["feeCount"])
        assert type(option.expiration) is schema.PlacementOptionExpiration
        assert type(option.expiration.offset) is schema.PlacementOptionExpirationOffset
        assert type(option.expiration.offset.rules) is schema.PlacementOptionExpirationOffsetRules
        for wire_fee, fee in zip(wire_option["fees"], option.fees, strict=True):
            assert type(fee) is schema.PlacementOptionFee
            assert type(fee.amount) is float and fee.amount == float(wire_fee["amount"])
        for wire_shipment, shipment in zip(wire_option["shipmentInformationList"], option.shipments, strict=True):
            assert type(shipment) is schema.PlacementOptionShipment
            assert type(shipment.ship_to_address) is schema.PlacementOptionShipmentAddress
            assert shipment.inbound_region == shipment.ship_to_address.address_line2 == ""
            for wire_item, item in zip(wire_shipment["itemList"], shipment.items, strict=True):
                assert type(item) is schema.PlacementOptionItem
                assert item.msku == wire_item["msku"]
                assert type(item.item_qty) is int and item.item_qty == wire_item["quantity"]
    dumped = parsed.model_dump(mode="json")
    assert set(dumped) == {"code", "message", "errors", "request_id", "response_time", "response_count", "total_count", "data"}
    for location, keys in PUBLIC_KEYS.items():
        assert set(at(dumped, PUBLIC_PATHS[location])) == set(keys)
        for wire_name, public_name in zip(WIRE_KEYS[location], keys, strict=True):
            expected = wire(raw, location)[wire_name]
            if type(expected) in (dict, list):
                continue
            if (location, wire_name) in NUMBER_FIELDS:
                expected = float(expected)
            elif (location, wire_name) in NULLABLE_FIELDS and expected is None:
                expected = ""
            actual = at(dumped, PUBLIC_PATHS[location])[public_name]
            assert type(actual) is type(expected) and actual == expected
    assert dumped == parsed.model_dump(mode="json", by_alias=True)
    assert raw == before and json.dumps(raw, ensure_ascii=False) == encoded


@pytest.mark.parametrize("omit", [("request_id",), ("response_time",), ("request_id", "response_time")])
def test_matching_metadata_copies_are_optional(omit: tuple[str, ...]) -> None:
    raw = response()
    for key in omit:
        del raw[key]
    assert validate(raw).response_count == 2


@pytest.mark.parametrize("key,value", [
    *(("request_id", value) for value in (None, False, 0, [], {}, "private-copy-sentinel")),
    *(("response_time", value) for value in (None, False, 0, [], {})),
])
def test_metadata_copies_keep_types_and_request_id_equality(
    key: str,
    value: bool | dict[str, object] | int | list[object] | str | None,
) -> None:
    raw = response()
    raw[key] = value
    error = assert_rejected_unchanged(raw)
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
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("difference", ["request_id", "errors", "business"])
def test_distinct_times_do_not_waive_other_metadata_or_business_differences(difference: str) -> None:
    raw = response()
    raw["response_time"] = "2001-05-07T12:35:00.001"
    if difference == "request_id":
        raw["request_id"] = "private-copy-sentinel"
    elif difference == "errors":
        raw["errors"] = raw["errorDetails"]
    else:
        del raw["data"]["placementOptionList"][0]["placementOptionId"]
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("location,key", [(location, key) for location, keys in WIRE_KEYS.items() for key in keys])
def test_every_wire_field_is_required_including_nullable_fields_and_outer_context(
    location: str,
    key: str,
) -> None:
    raw = response()
    del wire(raw, location)[key]
    assert key in str(assert_rejected_unchanged(raw))


@pytest.mark.parametrize("location", WIRE_KEYS)
def test_unknown_fields_fail_at_every_wire_level_with_safe_paths(location: str) -> None:
    raw = response()
    wire(raw, location)["private-key-sentinel"] = "private-value-sentinel"
    error = assert_rejected_unchanged(raw)
    assert "响应多字段" in str(error) and "private-" not in str(error)


@pytest.mark.parametrize("location,wire_name,public_name", ALIASES)
@pytest.mark.parametrize("keep_wire", [False, True])
def test_public_names_cannot_replace_or_duplicate_wire_aliases(
    location: str,
    wire_name: str,
    public_name: str,
    keep_wire: bool,
) -> None:
    raw = response()
    owner = wire(raw, location)
    owner[public_name] = deepcopy(owner[wire_name])
    if not keep_wire:
        del owner[wire_name]
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("key", ["total", "response_count", "total_count", "errors", "error_details", "sid", "page", "length"])
def test_derived_counts_public_names_and_pagination_are_not_wire_fields(key: str) -> None:
    raw = response()
    raw[key] = 0
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("key,values", [
    ("message", [None, False, 0, [], {}]),
    ("errorDetails", [False, 0, "private-error-sentinel", {}]),
    ("requestId", [None, False, 0, [], {}]),
    ("responseTime", [None, False, 0, [], {}]),
    ("data", [None, False, 0, "private-data-sentinel", []]),
])
def test_root_fields_keep_exact_json_types(
    key: str,
    values: list[bool | dict[str, object] | int | list[object] | str | None],
) -> None:
    for value in values:
        raw = response()
        raw[key] = value
        if key in {"requestId", "responseTime"}:
            raw["request_id" if key == "requestId" else "response_time"] = value
        assert_rejected_unchanged(raw)


@pytest.mark.parametrize("location,key", [
    ("data", "inboundPlanId"), ("option", "placementOptionId"), ("option", "placementStatus"),
    ("expiration", "month"), ("expiration", "dayOfWeek"), ("offset", "id"),
    ("fee", "target"), ("fee", "type"), ("fee", "code"),
    ("shipment", "shipmentId"), ("shipment", "wareHouseId"),
])
@pytest.mark.parametrize("value", [None, False, 0, 1.0, [], {}])
def test_ordinary_strings_reject_null_and_other_json_types(
    location: str,
    key: str,
    value: bool | dict[str, object] | float | int | list[object] | None,
) -> None:
    raw = response()
    wire(raw, location)[key] = value
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("location,key", NULLABLE_FIELDS)
@pytest.mark.parametrize("value", [None, "", "synthetic-only-value"])
def test_existing_nullable_string_semantics_are_preserved(location: str, key: str, value: str | None) -> None:
    raw = response()
    wire(raw, location)[key] = value
    assert validate(raw).response_count == 2


@pytest.mark.parametrize("location,key", NULLABLE_FIELDS)
@pytest.mark.parametrize("value", [False, 0, 1.0, [], {}])
def test_nullable_strings_reject_other_scalar_and_container_types(
    location: str,
    key: str,
    value: bool | dict[str, object] | float | int | list[object],
) -> None:
    raw = response()
    wire(raw, location)[key] = value
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("location,key", INTEGER_FIELDS)
@pytest.mark.parametrize("value", [False, True, "7", 7.0, 7.5, None, [], {}])
def test_all_integer_fields_reject_boolean_string_and_float_coercion(
    location: str,
    key: str,
    value: bool | dict[str, object] | float | list[object] | str | None,
) -> None:
    raw = response()
    wire(raw, location)[key] = value
    assert key in str(assert_rejected_unchanged(raw))


@pytest.mark.parametrize("value", [0, -1, 9])
def test_integer_quantity_values_keep_existing_sdk_semantics(value: int) -> None:
    raw = response()
    wire(raw, "shipment")["itemCount"] = wire(raw, "shipment")["quantity"] = value
    wire(raw, "item")["quantity"] = value
    shipment = validate(raw).data[0].shipments[0]
    assert type(shipment.item_count) is type(shipment.items_qty) is type(shipment.items[0].item_qty) is int
    assert shipment.item_count == shipment.items_qty == shipment.items[0].item_qty == value


@pytest.mark.parametrize("location,key", NUMBER_FIELDS)
@pytest.mark.parametrize("value", [0, -1, 12, 10.25])
def test_json_numbers_only_keep_confirmed_amount_to_float_conversion(
    location: str,
    key: str,
    value: float | int,
) -> None:
    raw = response()
    wire(raw, location)[key] = value
    parsed = at(validate(raw), PUBLIC_PATHS[location])
    amount = getattr(parsed, {"amount": "amount", "feeCount": "total_fee"}[key])
    assert type(amount) is float and amount == float(value)


@pytest.mark.parametrize("location,key", NUMBER_FIELDS)
@pytest.mark.parametrize("value", [False, True, "0", "10.25", None, [], {}])
def test_amounts_reject_bool_numeric_strings_null_and_containers(
    location: str,
    key: str,
    value: bool | dict[str, object] | list[object] | str | None,
) -> None:
    raw = response()
    wire(raw, location)[key] = value
    assert key in str(assert_rejected_unchanged(raw))


@pytest.mark.parametrize("value", [False, True])
def test_fixed_offset_keeps_existing_boolean_value_semantics(value: bool) -> None:
    raw = response()
    wire(raw, "rules")["fixedOffset"] = value
    assert validate(raw).data[0].expiration.offset.rules.is_fixed_offset is value


@pytest.mark.parametrize("value", [0, 1, "true", "false", None, [], {}])
def test_fixed_offset_is_a_strict_boolean(value: dict[str, object] | int | list[object] | str | None) -> None:
    raw = response()
    wire(raw, "rules")["fixedOffset"] = value
    assert "fixedOffset" in str(assert_rejected_unchanged(raw))


@pytest.mark.parametrize("location,key", ARRAY_FIELDS)
@pytest.mark.parametrize("value", [None, False, 0, "private-array-sentinel", {}, [None], [[]], [{}]])
@pytest.mark.parametrize("scenario", [None, EMPTY_SCENARIO])
def test_empty_rule_and_option_scenarios_never_waive_invalid_arrays_or_elements(
    location: str,
    key: str,
    value: object,
    scenario: str | None,
) -> None:
    raw = response()
    wire(raw, location)[key] = value
    # Untyped nonempty timezone arrays are an explicit coverage gap, unless the
    # requested empty option scenario itself is contradicted by nonempty options.
    status = "coverage" if location == "rules" and type(value) is list and scenario is None else "difference"
    assert_rejected_unchanged(raw, scenario=scenario, status=status)


@pytest.mark.parametrize("key", ["transitions", "transitionRules"])
@pytest.mark.parametrize("value", [[0], ["synthetic-only-rule"], [False], [{"synthetic-only": 1}]])
def test_nonempty_untyped_timezone_lists_remain_unverified_coverage(
    key: str,
    value: list[bool | dict[str, int] | int | str],
) -> None:
    raw = response()
    wire(raw, "rules")[key] = value
    error = assert_rejected_unchanged(raw, status="coverage")
    assert key in str(error) and "覆盖不足" in str(error)


@pytest.mark.parametrize("location,key", ARRAY_FIELDS[:4])
def test_other_empty_arrays_remain_exact_coverage_gaps(location: str, key: str) -> None:
    raw = response()
    wire(raw, location)[key] = []
    error = assert_rejected_unchanged(raw, status="coverage")
    assert key in str(error) and "覆盖不足" in str(error)


def test_explicit_empty_option_scenario_only_proves_empty_container_and_zero_counts() -> None:
    raw = response()
    raw["data"]["placementOptionList"] = []
    before = deepcopy(raw)
    parsed = validate(raw, scenario=EMPTY_SCENARIO)
    assert parsed.data == [] and raw == before
    assert type(parsed.response_count) is type(parsed.total_count) is int
    assert parsed.response_count == parsed.total_count == 0


def test_explicit_empty_option_scenario_requires_empty_options() -> None:
    assert_rejected_unchanged(response(), scenario=EMPTY_SCENARIO)


@pytest.mark.parametrize("location,key", [("root", "requestId"), ("data", "inboundPlanId")])
def test_empty_option_scenario_does_not_waive_missing_metadata_or_context(location: str, key: str) -> None:
    raw = response()
    raw["data"]["placementOptionList"] = []
    del wire(raw, location)[key]
    assert_rejected_unchanged(raw, scenario=EMPTY_SCENARIO)


@pytest.mark.parametrize("code", [False, True, "0", "200", None, -1, 400, 0.0])
def test_non_success_or_coerced_codes_never_enter_success_schema(
    monkeypatch: pytest.MonkeyPatch,
    code: bool | float | int | str | None,
) -> None:
    raw, calls = response(), []
    raw.update(code=code, data=None)

    def unexpected_parse(cls, value: object, **kwargs: object) -> NoReturn:
        calls.append(value)
        raise AssertionError("private-success-schema-sentinel")

    monkeypatch.setattr(schema.PlacementOptions, "model_validate", classmethod(unexpected_parse))
    error = assert_rejected_unchanged(raw)
    assert "$.code" in str(error) and "$.data" not in str(error) and calls == []


@pytest.mark.parametrize("errors", [None, [], ["synthetic-only-error"], [{"synthetic-only-key": [False, 0, None, "synthetic-only-value"]}]])
def test_error_details_only_prove_opaque_json_preservation(
    errors: list[dict[str, list[bool | int | str | None]] | str] | None,
) -> None:
    raw = response()
    raw["errorDetails"] = errors
    assert validate(raw).errors == ([] if errors is None else errors)


@pytest.mark.parametrize("extra", [False, True])
def test_sdk_always_receives_complete_deepcopy_including_original_amount_types(
    monkeypatch: pytest.MonkeyPatch,
    extra: bool,
) -> None:
    raw = response()
    if extra:
        raw["private-key-sentinel"] = "private-value-sentinel"
    before = deepcopy(raw)
    original_validate = schema.PlacementOptions.model_validate
    seen = []

    def inspect_copy(cls, value: dict[str, object], **kwargs: object) -> schema.PlacementOptions:
        assert value == before and value is not raw
        assert value["data"] is not raw["data"]
        assert value["data"]["placementOptionList"] is not raw["data"]["placementOptionList"]
        assert wire(value, "address") is not wire(raw, "address")
        assert type(wire(value, "option")["feeCount"]) is int
        assert type(wire(value, "fee")["amount"]) is int
        seen.append(deepcopy(value))
        parsed = original_validate(value, **kwargs)
        assert value == before
        value["data"]["placementOptionList"][0]["shipmentInformationList"][0]["itemList"][0]["quantity"] = 99
        return parsed

    monkeypatch.setattr(schema.PlacementOptions, "model_validate", classmethod(inspect_copy))
    if extra:
        assert_rejected_unchanged(raw)
    else:
        validate(raw)
    assert seen == [before] and raw == before


def test_missing_wire_fields_are_not_fabricated_for_sdk(monkeypatch: pytest.MonkeyPatch) -> None:
    raw, seen = response(), []
    del wire(raw, "shipment")["shipmentName"]
    original_validate = schema.PlacementOptions.model_validate

    def inspect_missing(cls, value: dict[str, object], **kwargs: object) -> schema.PlacementOptions:
        seen.append("shipmentName" in wire(value, "shipment"))
        return original_validate(value, **kwargs)

    monkeypatch.setattr(schema.PlacementOptions, "model_validate", classmethod(inspect_missing))
    assert_rejected_unchanged(raw)
    assert seen == [False]


@pytest.mark.parametrize("path", [
    ("data", "placementOptionList", 1),
    ("data", "placementOptionList", 1, "fees", 1),
    ("data", "placementOptionList", 1, "expiration", "offset", "rules"),
    ("data", "placementOptionList", 1, "shipmentInformationList", 1),
    ("data", "placementOptionList", 1, "shipmentInformationList", 1, "address"),
    ("data", "placementOptionList", 1, "shipmentInformationList", 1, "itemList", 2),
])
def test_later_nested_elements_do_not_escape_unknown_field_checks(path: tuple[int | str, ...]) -> None:
    raw = response()
    at(raw, path)["private-later-key-sentinel"] = "private-later-value-sentinel"
    error = assert_rejected_unchanged(raw)
    assert "响应多字段" in str(error) and "[1]" in str(error)
    assert "private-later" not in str(error)


def test_scalar_differences_are_not_hidden_by_an_unrelated_empty_list_coverage_gap() -> None:
    raw = response()
    wire(raw, "option")["fees"] = []
    wire(raw, "item")["quantity"] = True
    error = assert_rejected_unchanged(raw)
    assert "覆盖不足" in str(error) and ".quantity" in str(error)


@pytest.mark.parametrize("location", ["option", "fee", "shipment", "item"])
def test_lists_preserve_order_duplicates_and_multiplicity(location: str) -> None:
    raw = response()
    paths = {"option": ("data", "placementOptionList"), "fee": WIRE_PATHS["option"] + ("fees",),
             "shipment": WIRE_PATHS["option"] + ("shipmentInformationList",), "item": WIRE_PATHS["shipment"] + ("itemList",)}
    values = at(raw, paths[location])
    values.append(deepcopy(values[0]))
    parsed = validate(raw)
    output_paths = {"option": ("data",), "fee": ("data", 0, "fees"),
                    "shipment": ("data", 0, "shipments"), "item": ("data", 0, "shipments", 0, "items")}
    output = at(parsed, output_paths[location])
    assert len(output) == len(values) and output[0] == output[-1]


@pytest.mark.parametrize("location,key,value", [
    ("option", "placementStatus", "OFFERED"), ("fee", "type", "DISCOUNT"),
    ("shipment", "shipmentName", ""), ("expiration", "month", "SYNTHETIC-MONTH"),
])
def test_synthetic_unobserved_string_values_do_not_add_sdk_enumeration_constraints(
    location: str,
    key: str,
    value: str,
) -> None:
    raw = response()
    wire(raw, location)[key] = value
    assert validate(raw).response_count == 2


@pytest.mark.parametrize("corruption", [
    "code", "metadata", "errors", "count", "total", "count_bool", "total_bool", "data_type",
    "option_value", "fee_value", "fee_type", "date_value", "date_type", "offset_type",
    "rule_value", "rule_type", "address_value", "nullable_default", "shipment_value",
    "quantity_value", "quantity_type", "options_empty", "fees_empty", "shipments_empty",
    "items_empty", "option_order", "fee_order", "shipment_order", "item_order", "item_tuple",
])
def test_parse_corruption_to_any_public_level_is_detected_safely(
    monkeypatch: pytest.MonkeyPatch,
    corruption: str,
) -> None:
    raw = response()
    original_validate = schema.PlacementOptions.model_validate

    def corrupt_parse(cls, value: object, **kwargs: object) -> schema.PlacementOptions:
        parsed = original_validate(value, **kwargs)
        option = parsed.data[0]
        shipment = option.shipments[0]
        if corruption == "code":
            parsed.code = False
        elif corruption == "metadata":
            parsed.request_id = "private-parse-sentinel"
        elif corruption == "errors":
            parsed.errors = ["private-parse-sentinel"]
        elif corruption in {"count", "total", "count_bool", "total_bool"}:
            setattr(parsed, "total_count" if corruption.startswith("total") else "response_count", True if corruption.endswith("bool") else 3)
        elif corruption == "data_type":
            parsed.data = {}
        elif corruption == "option_value":
            option.placement_status = "private-parse-sentinel"
        elif corruption == "fee_value":
            option.fees[0].amount = 1.0
        elif corruption == "fee_type":
            option.total_fee = 0
        elif corruption == "date_value":
            option.expiration.minute = 36
        elif corruption == "date_type":
            option.expiration.month = "5"
        elif corruption == "offset_type":
            option.expiration.offset.seconds = False
        elif corruption == "rule_value":
            option.expiration.offset.rules.transitions = ["private-parse-sentinel"]
        elif corruption == "rule_type":
            option.expiration.offset.rules.is_fixed_offset = 1
        elif corruption == "address_value":
            shipment.ship_to_address.city = "private-parse-sentinel"
        elif corruption == "nullable_default":
            shipment.inbound_region = None
        elif corruption == "shipment_value":
            shipment.shipment_name = "private-parse-sentinel"
        elif corruption == "quantity_value":
            shipment.items[0].item_qty = 99
        elif corruption == "quantity_type":
            shipment.items[0].item_qty = "1"
        elif corruption == "options_empty":
            parsed.data = []
        elif corruption == "fees_empty":
            option.fees = []
        elif corruption == "shipments_empty":
            option.shipments = []
        elif corruption == "items_empty":
            shipment.items = []
        elif corruption == "option_order":
            parsed.data.reverse()
        elif corruption == "fee_order":
            option.fees.reverse()
        elif corruption == "shipment_order":
            option.shipments.reverse()
        elif corruption == "item_order":
            shipment.items.reverse()
        elif corruption == "item_tuple":
            shipment.items = tuple(shipment.items)
        return parsed

    monkeypatch.setattr(schema.PlacementOptions, "model_validate", classmethod(corrupt_parse))
    error = assert_rejected_unchanged(raw)
    assert "private-parse-sentinel" not in str(error)


@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize("corruption", [
    "missing", "unknown", "wire_alias", "count", "total_bool", "metadata", "errors",
    "amount_type", "amount_value", "date_type", "date_value", "offset", "rule",
    "address", "shipment", "item_type", "item_value", "options_empty", "fees_empty",
    "shipments_empty", "items_empty", "option_order", "item_order", "nan",
    "root_null", "root_array", "option_null", "expiration_null", "rules_null", "fee_null",
    "shipment_null", "address_null", "item_null",
])
def test_both_json_dumps_are_checked_for_shapes_fields_types_values_and_json(
    monkeypatch: pytest.MonkeyPatch,
    by_alias: bool,
    corruption: str,
) -> None:
    original_dump = schema.PlacementOptions.model_dump

    def corrupt_dump(self, **kwargs: object) -> object:
        value = original_dump(self, **kwargs)
        if kwargs.get("by_alias", False) != by_alias:
            return value
        option = value["data"][0]
        shipment = option["shipments"][0]
        if corruption == "missing":
            del shipment["items"][0]["asin"]
        elif corruption == "unknown":
            value["private-output-key-sentinel"] = "private-output-value-sentinel"
        elif corruption == "wire_alias":
            option["placementOptionId"] = option.pop("placement_option_id")
        elif corruption == "count":
            value["response_count"] = 3
        elif corruption == "total_bool":
            value["total_count"] = True
        elif corruption == "metadata":
            value["request_id"] = "private-output-value-sentinel"
        elif corruption == "errors":
            value["errors"] = ["private-output-value-sentinel"]
        elif corruption == "amount_type":
            option["total_fee"] = 0
        elif corruption == "amount_value":
            option["fees"][0]["amount"] = 1.0
        elif corruption == "date_type":
            option["expiration"]["month"] = "5"
        elif corruption == "date_value":
            option["expiration"]["minute"] = 36
        elif corruption == "offset":
            option["expiration"]["offset"]["seconds"] = False
        elif corruption == "rule":
            option["expiration"]["offset"]["rules"]["is_fixed_offset"] = 1
        elif corruption == "address":
            shipment["ship_to_address"]["city"] = "private-output-value-sentinel"
        elif corruption == "shipment":
            shipment["shipment_name"] = "private-output-value-sentinel"
        elif corruption == "item_type":
            shipment["items"][0]["item_qty"] = "1"
        elif corruption == "item_value":
            shipment["items"][0]["item_qty"] = 99
        elif corruption == "options_empty":
            value["data"] = []
        elif corruption == "fees_empty":
            option["fees"] = []
        elif corruption == "shipments_empty":
            option["shipments"] = []
        elif corruption == "items_empty":
            shipment["items"] = []
        elif corruption == "option_order":
            value["data"].reverse()
        elif corruption == "item_order":
            shipment["items"].reverse()
        elif corruption == "nan":
            value["errors"] = [float("nan")]
        elif corruption == "root_null":
            return None
        elif corruption == "root_array":
            return []
        elif corruption == "option_null":
            value["data"] = [None]
        elif corruption == "expiration_null":
            option["expiration"] = None
        elif corruption == "rules_null":
            option["expiration"]["offset"]["rules"] = None
        elif corruption == "fee_null":
            option["fees"] = [None]
        elif corruption == "shipment_null":
            option["shipments"] = [None]
        elif corruption == "address_null":
            shipment["ship_to_address"] = None
        elif corruption == "item_null":
            shipment["items"] = [None]
        return value

    monkeypatch.setattr(schema.PlacementOptions, "model_dump", corrupt_dump)
    error = assert_rejected_unchanged(response())
    assert "private-output" not in str(error)


@pytest.mark.parametrize("location,name", [("root", "request_id"), ("root", "data"), ("rules", "is_fixed_offset"), ("fee", "amount"), ("address", "address_line2"), ("item", "item_qty")])
def test_missing_parsed_attributes_raise_safe_contract_errors(
    monkeypatch: pytest.MonkeyPatch,
    location: str,
    name: str,
) -> None:
    original_validate = schema.PlacementOptions.model_validate

    def remove_field(cls, value: dict[str, object], **kwargs: object) -> schema.PlacementOptions:
        parsed = original_validate(value, **kwargs)
        delattr(at(parsed, PUBLIC_PATHS[location]), name)
        return parsed

    monkeypatch.setattr(schema.PlacementOptions, "model_validate", classmethod(remove_field))
    assert_rejected_unchanged(response())


@pytest.mark.parametrize("operation", ["parse", "dump"])
def test_unexpected_sdk_exceptions_never_disclose_inputs(
    monkeypatch: pytest.MonkeyPatch,
    operation: str,
) -> None:
    def fail(*args: object, **kwargs: object) -> NoReturn:
        raise RuntimeError("private-sdk-exception-sentinel")

    monkeypatch.setattr(schema.PlacementOptions, "model_validate" if operation == "parse" else "model_dump", fail)
    error = assert_rejected_unchanged(response())
    assert "RuntimeError" in str(error) and "private-sdk-exception-sentinel" not in str(error)


@pytest.mark.parametrize("location,key", [("root", "errorDetails"), ("option", "feeCount"), ("fee", "amount")])
@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_nonstandard_json_numbers_are_rejected_even_inside_opaque_errors(
    location: str,
    key: str,
    value: float,
) -> None:
    raw = response()
    wire(raw, location)[key] = [value] if location == "root" else value
    with pytest.raises(ContractError) as caught:
        validate(raw)
    assert caught.value.status == "difference"


def test_invalid_value_and_unknown_key_diagnostics_only_show_safe_schema_paths() -> None:
    raw = response()
    wire(raw, "item")["quantity"] = "private-invalid-number-sentinel"
    error = assert_rejected_unchanged(raw)
    assert "$.data.placementOptionList[0].shipmentInformationList[0].itemList[0].quantity" in str(error)
    assert "private-invalid-number-sentinel" not in str(error)


@pytest.mark.parametrize("model", [schema.StaPlans, schema.PlacementOption, None])
def test_entrypoint_accepts_only_exact_placement_options_response_model(model: type[BaseModel] | None) -> None:
    with pytest.raises(ContractError) as caught:
        validate(response(), model)
    assert caught.value.status == "input_error"


def test_model_subclasses_cannot_extend_the_approved_contract() -> None:
    class SyntheticOnlyOptions(schema.PlacementOptions):
        pass

    with pytest.raises(ContractError) as caught:
        validate(response(), SyntheticOnlyOptions)
    assert caught.value.status == "input_error"


@pytest.mark.parametrize("scenario", ["empty_expected", "synthetic-only-unknown", "", False, 0, []])
def test_unknown_scenarios_cannot_grant_contract_exceptions(scenario: bool | int | list[object] | str) -> None:
    assert_rejected_unchanged(response(), scenario=scenario, status="input_error")


@pytest.mark.parametrize("raw", [None, [], "synthetic-only-nonobject", False, 0])
def test_nonobject_inputs_raise_safe_contract_errors(raw: bool | int | list[object] | str | None) -> None:
    assert_rejected_unchanged(raw)


def test_shipment_name_uses_existing_helper_without_default_or_alias_changes() -> None:
    model = schema.PlacementOptionShipment
    assert model.model_rebuild(force=True) is True
    field = model.model_fields["shipment_name"]
    assert get_type_hints(model)["shipment_name"] is field.annotation is str
    assert get_type_hints(model, include_extras=True)["shipment_name"] == field.rebuild_annotation() == StrOrNone2Blank
    assert field.is_required() and field.default is PydanticUndefined
    assert field.default_factory is None and field.validation_alias == "shipmentName"
    assert field.serialization_alias is None
    for mode in ("validation", "serialization"):
        for by_alias in (False, True):
            document = model.model_json_schema(mode=mode, by_alias=by_alias)
            key = "shipmentName" if mode == "validation" and by_alias else "shipment_name"
            assert key in document["required"]
            assert document["properties"][key]["type"] == "string"
            assert "default" not in document["properties"][key]


@pytest.mark.parametrize("option_index,shipment_index", [(0, 0), (0, 1), (1, 0), (1, 1)])
def test_null_shipment_name_preserves_every_other_value_count_and_raw_position(
    option_index: int,
    shipment_index: int,
) -> None:
    raw = response()
    expected = validate(raw).model_dump(mode="json")
    raw["data"]["placementOptionList"][option_index]["shipmentInformationList"][shipment_index]["shipmentName"] = None
    expected["data"][option_index]["shipments"][shipment_index]["shipment_name"] = ""
    before, encoded = deepcopy(raw), json.dumps(raw, ensure_ascii=False)
    parsed = validate(raw)
    assert type(parsed.data[option_index].shipments[shipment_index].shipment_name) is str
    assert parsed.data[option_index].shipments[shipment_index].shipment_name == ""
    assert parsed.response_count == parsed.total_count == 2
    assert all(len(option.shipments) == 2 for option in parsed.data)
    for by_alias in (False, True):
        for mode in ("python", "json"):
            assert parsed.model_dump(mode=mode, by_alias=by_alias) == expected
        assert json.loads(parsed.model_dump_json(by_alias=by_alias)) == expected
    assert raw == before and json.dumps(raw, ensure_ascii=False) == encoded


@pytest.mark.parametrize("difference", ["missing_name", "missing_id", "extra_field", "item_quantity_type"])
def test_null_shipment_name_does_not_waive_other_nested_contract_checks(difference: str) -> None:
    raw = response()
    shipment = raw["data"]["placementOptionList"][1]["shipmentInformationList"][1]
    shipment["shipmentName"] = None
    if difference == "missing_name":
        del shipment["shipmentName"]
    elif difference == "missing_id":
        del shipment["shipmentId"]
    elif difference == "extra_field":
        shipment["synthetic-only-unknown"] = "synthetic-only-value"
    else:
        shipment["itemList"][1]["quantity"] = "7"
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("model,helper_name,key", [
    (schema.Shipment, "shipments_helpers", "shipment_name"),
    (schema.ShipmentDetail, "shipment_details_helpers", "shipmentName"),
])
def test_null_shipment_name_change_does_not_apply_to_other_same_named_fields(
    model: type[BaseModel],
    helper_name: str,
    key: str,
) -> None:
    from importlib import import_module

    raw = import_module(helper_name).synthetic_shipment()
    assert type(model.model_validate(deepcopy(raw)).shipment_name) is str
    assert model.model_fields["shipment_name"].annotation is str
    raw[key] = None
    with pytest.raises(ValidationError):
        model.model_validate(deepcopy(raw))
