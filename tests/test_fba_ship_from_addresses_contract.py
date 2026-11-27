"""Synthetic boundaries only; saved real-response coverage is reviewed separately."""

from __future__ import annotations

from pydantic import BaseModel
from copy import deepcopy
import json

import pytest

from lingxingapi.fba import schema
from fba_ship_from_addresses_contract import (
    IGNORED_WIRE_PATHS,
    validate_ship_from_addresses_response as validate,
)
from response_contract import ContractError, validate_response


WIRE_TO_PUBLIC = {
    "sid": "sid",
    "seller_name": "seller_name",
    "seller_country_name": "seller_country",
    "id": "address_id",
    "alias_name": "address_alias",
    "country_code": "country_code",
    "country_name": "country",
    "province": "state",
    "city": "city",
    "region": "district",
    "street_detail1": "address_line1",
    "street_detail2": "address_line2",
    "zip_code": "postcode",
    "sender_name": "shipper_name",
    "company_name": "company_name",
    "phone": "phone",
    "email": "email",
    "is_default": "is_default",
}


def synthetic_response() -> dict[str, object]:
    """Invented offline input, never a server response or fixture source."""
    first = {
        "sid": 71000001,
        "seller_name": "synthetic-seller-a",
        "seller_country_name": "synthetic-market-a",
        "id": 72000001,
        "alias_name": "synthetic-address-a",
        "country_code": "ZZ",
        "country_name": "synthetic-country-a",
        "province": "synthetic-state-a",
        "city": "synthetic-city-a",
        "region": "synthetic-district-a",
        "street_detail1": "synthetic-line-one-a",
        "street_detail2": "",
        "zip_code": "00000",
        "sender_name": "synthetic-sender-a",
        "company_name": "synthetic-company-a",
        "phone": "0000000000",
        "email": "synthetic-a@example.invalid",
        "is_default": 0,
        "type": 0,
    }
    second = deepcopy(first)
    second.update({
        "sid": 71000002,
        "id": 72000002,
        "seller_name": "synthetic-seller-b",
        "is_default": 1,
        "type": {"synthetic": [None, False, {"type": "nested-opaque-value"}]},
    })
    return {
        "code": 0,
        "message": "success",
        "error_details": [],
        "request_id": "synthetic-request",
        "response_time": "2026-10-21 00:00:00",
        "data": [first, second],
        "total": 2,
    }


def assert_same_json(
    before: bool | dict[str, object] | int | list[bool | dict[str, int | str] | None] | str | None,
    after: bool | dict[str, object] | int | list[bool | dict[str, int | str] | None] | str | None,
) -> None:
    """Equality alone conflates bool/int; retain precise JSON types too."""
    assert type(before) is type(after)
    if type(before) is dict:
        assert before.keys() == after.keys()
        for key in before:
            assert_same_json(before[key], after[key])
    elif type(before) is list:
        assert len(before) == len(after)
        for old, new in zip(before, after, strict=True):
            assert_same_json(old, new)
    else:
        assert before == after


def test_all_records_and_eighteen_public_fields_preserve_mapping_and_values() -> None:
    raw = synthetic_response()
    before = deepcopy(raw)
    parsed = validate(raw)
    assert IGNORED_WIRE_PATHS == (("data", "*", "type"),)
    assert set(schema.ShipFromAddress.model_fields) == set(WIRE_TO_PUBLIC.values())
    assert len(parsed.data) == parsed.response_count == parsed.total_count == 2
    for wire, row in zip(raw["data"], parsed.data, strict=True):
        expected = {public: wire[key] for key, public in WIRE_TO_PUBLIC.items()}
        assert_same_json(expected, row.model_dump())
        assert "type" not in row.model_dump()
        assert "address_type" not in row.model_dump()
    assert_same_json(before, raw)


@pytest.mark.parametrize("opaque", [
    None, False, True, 0, -1, 3.5, "", "synthetic-opaque-type", [],
    [0, None, {"type": False}], {}, {"type": {"nested": [1, "two"]}},
])
def test_ignored_input_type_accepts_any_json_value_without_mutating_it(opaque: object) -> None:
    raw = synthetic_response()
    for row in raw["data"]:
        row["type"] = deepcopy(opaque)
    before = deepcopy(raw)
    parsed = validate(raw)
    assert len(parsed.data) == 2
    assert_same_json(before, raw)


def test_ignored_input_type_is_optional_without_creating_a_public_field() -> None:
    raw = synthetic_response()
    for row in raw["data"]:
        del row["type"]
    before = deepcopy(raw)
    parsed = validate(raw)
    assert all(set(row.model_dump()) == set(WIRE_TO_PUBLIC.values()) for row in parsed.data)
    assert_same_json(before, raw)


@pytest.mark.parametrize("wire", WIRE_TO_PUBLIC)
@pytest.mark.parametrize("mutation", ["missing", "null"])
def test_all_existing_record_fields_remain_required_and_nonnullable(wire: str, mutation: str) -> None:
    raw = synthetic_response()
    if mutation == "missing":
        del raw["data"][-1][wire]
    else:
        raw["data"][-1][wire] = None
    before = deepcopy(raw)
    with pytest.raises(ContractError):
        validate(raw)
    assert_same_json(before, raw)


@pytest.mark.parametrize("direction", ["input", "output"])
@pytest.mark.parametrize("location", ["root", "last-row"])
@pytest.mark.parametrize("key", ["unapproved", "address_type"])
def test_other_unknown_keys_stay_strict_in_all_records_and_directions(
    direction: str,
    location: str,
    key: str,
) -> None:
    raw = synthetic_response()
    if direction == "output":
        raw = schema.ShipFromAddresses.model_validate(raw).model_dump()
    node = raw if location == "root" else raw["data"][-1]
    node[key] = "synthetic-private-value"
    before = deepcopy(raw)
    with pytest.raises(ContractError) as caught:
        validate(raw, direction=direction)
    assert "synthetic-private-value" not in str(caught.value)
    assert_same_json(before, raw)


@pytest.mark.parametrize("direction", ["input", "output"])
def test_type_at_root_is_never_ignored(direction: str) -> None:
    raw = synthetic_response()
    if direction == "output":
        raw = schema.ShipFromAddresses.model_validate(raw).model_dump()
    raw["type"] = 0
    with pytest.raises(ContractError):
        validate(raw, direction=direction)


def test_output_record_type_is_not_an_approved_exception() -> None:
    raw = schema.ShipFromAddresses.model_validate(synthetic_response()).model_dump()
    raw["data"][-1]["type"] = 0
    with pytest.raises(ContractError):
        validate(raw, direction="output")


def test_nested_type_inside_a_known_scalar_field_is_not_ignored() -> None:
    raw = synthetic_response()
    raw["data"][-1]["street_detail1"] = {"type": 0}
    with pytest.raises(ContractError):
        validate(raw)


@pytest.mark.parametrize("wire,public", [(wire, public) for wire, public in WIRE_TO_PUBLIC.items() if wire != public])
@pytest.mark.parametrize("direction", ["input", "output"])
def test_alias_names_cannot_duplicate_or_hide_an_existing_record_field(
    wire: str,
    public: str,
    direction: str,
) -> None:
    raw = synthetic_response()
    if direction == "output":
        raw = schema.ShipFromAddresses.model_validate(raw).model_dump()
    row = raw["data"][-1]
    row[public if direction == "input" else wire] = row[wire if direction == "input" else public]
    with pytest.raises(ContractError):
        validate(raw, direction=direction)


@pytest.mark.parametrize("alias", [False, True])
@pytest.mark.parametrize("mode", ["python", "json"])
def test_complete_output_serialization_and_json_text_keep_every_public_field(alias: bool, mode: str) -> None:
    parsed = validate(synthetic_response())
    dumped = parsed.model_dump(mode=mode, by_alias=alias, warnings="error")
    before = deepcopy(dumped)
    rechecked = validate(dumped, direction="output")
    assert_same_json(dumped, rechecked.model_dump(mode=mode, by_alias=alias))
    assert_same_json(dumped, json.loads(parsed.model_dump_json(by_alias=alias)))
    assert_same_json(before, dumped)


def test_legal_schema_integer_conversions_remain_legal() -> None:
    raw = synthetic_response()
    raw["data"][-1].update({"sid": "71000002", "id": 72000002.0, "is_default": True})
    before = deepcopy(raw)
    reference = schema.ShipFromAddresses.model_validate(deepcopy(raw))
    parsed = validate(raw)
    assert_same_json(reference.model_dump(), parsed.model_dump())
    assert_same_json(before, raw)


@pytest.mark.parametrize("total", [0, "2", 2.0, True])
def test_existing_total_conversion_and_derived_count_behavior_are_preserved(total: bool | float | int | str) -> None:
    raw = synthetic_response()
    raw["total"] = total
    before = deepcopy(raw)
    expected = schema.ShipFromAddresses.model_validate(deepcopy(raw))
    parsed = validate(raw)
    assert_same_json(expected.model_dump(), parsed.model_dump())
    assert parsed.response_count == 2
    assert_same_json(before, raw)


def test_shared_checker_remains_strict_about_ignored_input_type() -> None:
    raw = synthetic_response()
    with pytest.raises(ContractError):
        validate_response(raw, schema.ShipFromAddresses)
    for row in raw["data"]:
        del row["type"]
    validate_response(raw, schema.ShipFromAddresses)


@pytest.mark.parametrize("key", ["type", "unapproved"])
def test_other_endpoint_does_not_inherit_this_input_exception(key: str) -> None:
    from fba_shipment_transports_contract import validate_shipment_transports_response
    from shipment_transports_helpers import synthetic_response as transport_response

    raw = transport_response()
    validate_shipment_transports_response(raw)
    raw["data"]["transportVOList"][-1][key] = 0
    with pytest.raises(ContractError):
        validate_shipment_transports_response(raw)


@pytest.mark.parametrize("options", [
    {"model": schema.ShipmentReceiptRecords},
    {"model": schema.ShipFromAddress},
    {"direction": "unknown"},
    {"scenario": "empty_expected"},
])
def test_contract_rejects_other_models_directions_or_unapproved_scenarios(options: dict[str, str | type[BaseModel]]) -> None:
    with pytest.raises(ContractError):
        validate(synthetic_response(), **options)


@pytest.mark.parametrize("mutation", ["empty", "null", "object", "error"])
def test_empty_or_invalid_business_response_does_not_claim_record_coverage(mutation: str) -> None:
    raw = synthetic_response()
    if mutation == "empty":
        raw["data"] = []
        raw["total"] = 0
    elif mutation == "null":
        raw["data"] = None
    elif mutation == "object":
        raw["data"] = {"type": 0}
    else:
        raw["code"] = 100
    with pytest.raises(ContractError):
        validate(raw)
