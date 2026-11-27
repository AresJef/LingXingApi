"""Synthetic offline contract tests; not evidence of real service coverage."""
from __future__ import annotations

from typing import NoReturn
from copy import deepcopy
import json
import socket

import pytest
from pydantic import ValidationError

from finance_ads_campaign_invoices_contract import (
    APPROVED_IGNORED_WIRE_FIELDS, ROOT_KEYS, WIRE_FIELDS,
    validate_ads_campaign_invoices_response,
)
from lingxingapi.finance.schema import AdsCampaignInvoice, AdsCampaignInvoices, AdsInvoices
from response_contract import ContractError


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def denied(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError("Offline contract must not use network")
    monkeypatch.setattr(socket, "create_connection", denied)
    monkeypatch.setattr(socket, "getaddrinfo", denied)
    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setattr(socket.socket, "connect_ex", denied)


def synthetic_response() -> dict[str, object]:
    return {
        "code": 0, "message": None, "error_details": None,
        "request_id": "SYNTHETIC", "response_time": "2026-11-11 00:00:00",
        "total": 2,
        "data": [{
            "invoice_id": "SYNTHETIC-INVOICE", "campaign_id": "SYNTHETIC-CAMPAIGN",
            "campaign_name": "Synthetic campaign", "ads_type": "SPONSORED PRODUCTS",
            "origin": "业务报告", "items": ["SECOND", "FIRST", "SECOND"],
            "currency_icon": "€", "price_type": "vCPM", "cost_event_count": -1,
            "cost_per_unit": "1.25", "cost_amount": "987.123456789",
            "other_allocation_fee": -4, "line_number": 0,
        }],
    }


def test_all_rows_mapping_counts_serialization_and_input_unchanged() -> None:
    raw = synthetic_response()
    raw["data"].append(deepcopy(raw["data"][0]) | {"invoice_id": "OTHER-INVOICE"})
    before = deepcopy(raw)
    parsed = validate_ads_campaign_invoices_response(raw)
    assert raw == before and APPROVED_IGNORED_WIRE_FIELDS == {"line_number"}
    assert parsed.response_count == parsed.total_count == 2
    assert parsed.data[0].event_count == -1
    assert parsed.data[0].cost_amt == 987.123456789
    assert parsed.data[0].items == ["SECOND", "FIRST", "SECOND"]
    assert [row.invoice_id for row in parsed.data] == ["SYNTHETIC-INVOICE", "OTHER-INVOICE"]
    for alias in (False, True):
        for mode in ("python", "json"):
            dump = parsed.model_dump(mode=mode, by_alias=alias)
            assert list(dump["data"][0]) == list(WIRE_FIELDS.values())
            assert "line_number" not in dump["data"][0]
            assert validate_ads_campaign_invoices_response(dump, direction="output").model_dump() == dump
        assert json.loads(parsed.model_dump_json(by_alias=alias)) == parsed.model_dump()


@pytest.mark.parametrize("key", list(WIRE_FIELDS))
@pytest.mark.parametrize("change", ["missing", "null", "invalid"])
def test_each_required_field_all_rows(key: str, change: str) -> None:
    raw = synthetic_response()
    raw["data"].append(deepcopy(raw["data"][0]))
    if change == "missing":
        del raw["data"][1][key]
    else:
        raw["data"][1][key] = None if change == "null" else {"secret-key": "secret-value"}
    with pytest.raises(ContractError) as error:
        validate_ads_campaign_invoices_response(raw)
    assert "secret-key" not in str(error.value) and "secret-value" not in str(error.value)


@pytest.mark.parametrize("key", sorted(ROOT_KEYS))
def test_root_missing(key: str) -> None:
    raw = synthetic_response()
    del raw[key]
    with pytest.raises(ContractError):
        validate_ads_campaign_invoices_response(raw)


@pytest.mark.parametrize("target", ["root", "first", "last"])
def test_unknown_keys_are_not_ignored(target: str) -> None:
    raw = synthetic_response()
    raw["data"].append(deepcopy(raw["data"][0]))
    obj = raw if target == "root" else raw["data"][0 if target == "first" else 1]
    obj["secret-key"] = "secret-value"
    with pytest.raises(ContractError) as error:
        validate_ads_campaign_invoices_response(raw)
    assert "secret-key" not in str(error.value) and "secret-value" not in str(error.value)


def test_ignored_line_number_still_required_in_complete_wire() -> None:
    raw = synthetic_response()
    del raw["data"][0]["line_number"]
    with pytest.raises(ContractError):
        validate_ads_campaign_invoices_response(raw)


@pytest.mark.parametrize("value", [None, 0, -1, 99, "future-value", [], {}])
def test_line_number_does_not_gain_model_or_value_constraints(
    value: dict[str, object] | int | list[object] | str | None,
) -> None:
    raw = synthetic_response()
    raw["data"][0]["line_number"] = value
    before = deepcopy(raw)
    result = validate_ads_campaign_invoices_response(raw)
    assert raw == before
    assert "line_number" not in result.data[0].model_dump()


@pytest.mark.parametrize("total", [0, 7, "7"])
def test_empty_data_is_valid_without_nonempty_coverage_claim(total: int | str) -> None:
    raw = synthetic_response() | {"data": [], "total": total}
    result = validate_ads_campaign_invoices_response(raw)
    assert result.data == [] and result.response_count == 0 and result.total_count == int(total)
    assert validate_ads_campaign_invoices_response(result.model_dump(), direction="output").data == []


@pytest.mark.parametrize("value", [None, {}, "", 0, [None], ["row"]])
def test_invalid_data_and_null_are_not_new_exceptions(
    value: dict[str, object] | int | list[str | None] | str | None,
) -> None:
    with pytest.raises(ContractError):
        validate_ads_campaign_invoices_response(synthetic_response() | {"data": value, "total": 0})


@pytest.mark.parametrize("value", [1, 100, -1, "1", None, {}, "failed"])
def test_business_error_not_success(value: dict[str, object] | int | str | None) -> None:
    with pytest.raises(ContractError):
        validate_ads_campaign_invoices_response(synthetic_response() | {"code": value})


@pytest.mark.parametrize("value", [-1, 0, "0", 0.5, None, {}])
def test_total_cannot_be_silently_repaired_by_base(
    value: dict[str, object] | float | int | str | None,
) -> None:
    with pytest.raises(ContractError):
        validate_ads_campaign_invoices_response(synthetic_response() | {"total": value})


@pytest.mark.parametrize("key", list(WIRE_FIELDS))
@pytest.mark.parametrize("value", ["42", 42, 42.0, True, "", "未知类型", [], ["B", "A"], [b"BYTE"], -1])
def test_conversions_follow_full_existing_schema(
    key: str,
    value: bool | float | int | list[bytes | str] | str,
) -> None:
    raw = synthetic_response()
    raw["data"][0][key] = value
    try:
        expected = AdsCampaignInvoice.model_validate(deepcopy(raw["data"][0])).model_dump()
    except ValidationError:
        with pytest.raises(ContractError):
            validate_ads_campaign_invoices_response(raw)
    else:
        result = validate_ads_campaign_invoices_response(raw).model_dump()["data"][0]
        assert result == expected
        assert type(result[WIRE_FIELDS[key]]) is type(expected[WIRE_FIELDS[key]])


def test_meta_nulls_conversion_and_generated_time() -> None:
    raw = synthetic_response() | {"code": "0", "total": "2", "request_id": None, "response_time": None}
    parsed = validate_ads_campaign_invoices_response(raw)
    assert parsed.message == "success" and parsed.errors == [] and parsed.request_id == ""
    assert parsed.code == 0 and parsed.total_count == 2
    parsed = validate_ads_campaign_invoices_response(raw | {"message": "", "response_time": "opaque"})
    assert parsed.message == "" and parsed.response_time == "opaque"


@pytest.mark.parametrize("key", list(AdsCampaignInvoices.model_fields))
@pytest.mark.parametrize("change", ["missing", "invalid"])
def test_output_root_exact_structure(key: str, change: str) -> None:
    dump = validate_ads_campaign_invoices_response(synthetic_response()).model_dump()
    if change == "missing":
        del dump[key]
    else:
        dump[key] = {"private": "private-value"}
    with pytest.raises(ContractError):
        validate_ads_campaign_invoices_response(dump, direction="output")


@pytest.mark.parametrize("key", list(WIRE_FIELDS.values()))
@pytest.mark.parametrize("change", ["missing", "null", "wrong-type"])
def test_output_all_rows_exact_types(key: str, change: str) -> None:
    dump = validate_ads_campaign_invoices_response(synthetic_response()).model_dump()
    dump["data"].append(deepcopy(dump["data"][0]))
    dump["response_count"] = 2
    row = dump["data"][1]
    if change == "missing":
        del row[key]
    elif change == "null":
        row[key] = None
    else:
        row[key] = "1" if not isinstance(row[key], str) else 1
    with pytest.raises(ContractError):
        validate_ads_campaign_invoices_response(dump, direction="output")


@pytest.mark.parametrize("key,value", [("event_count", True), ("cost_amt", 1), ("cost_amt", True), ("items", [1]), ("items", [b"BYTE"]), ("items", ("ONE",))])
def test_output_coercible_but_inexact_types_rejected(
    key: str,
    value: bool | int | list[bytes | int] | tuple[str],
) -> None:
    dump = validate_ads_campaign_invoices_response(synthetic_response()).model_dump()
    dump["data"][0][key] = value
    with pytest.raises(ContractError):
        validate_ads_campaign_invoices_response(dump, direction="output")


@pytest.mark.parametrize("key,value", [("code", True), ("response_count", True), ("response_count", 0), ("total_count", 0), ("total_count", -1), ("total_count", 2.0)])
def test_output_counts_and_metadata_not_coerced(key: str, value: bool | float | int) -> None:
    dump = validate_ads_campaign_invoices_response(synthetic_response()).model_dump()
    dump[key] = value
    with pytest.raises(ContractError):
        validate_ads_campaign_invoices_response(dump, direction="output")


@pytest.mark.parametrize("location", ["root", "row"])
def test_output_extra_keys(location: str) -> None:
    dump = validate_ads_campaign_invoices_response(synthetic_response()).model_dump()
    target = dump if location == "root" else dump["data"][0]
    target["line_number"] = 0
    with pytest.raises(ContractError):
        validate_ads_campaign_invoices_response(dump, direction="output")


def test_unknown_enums_zero_negative_amounts_and_no_formula_or_uniqueness() -> None:
    raw = synthetic_response()
    row = raw["data"][0]
    row.update(ads_type="FUTURE", price_type="UNKNOWN", cost_event_count=0,
               cost_per_unit=-1, cost_amount=333, items=[])
    raw["data"].append(deepcopy(row))
    result = validate_ads_campaign_invoices_response(raw)
    assert result.response_count == 2 and result.data[0].cost_amt == 333.0
    assert result.data[0].cost_per_event == -1.0 and result.data[0].items == []


def test_bad_model_or_direction_is_configuration_error() -> None:
    for kwargs in ({"model": AdsInvoices}, {"direction": "unknown"}):
        with pytest.raises(ContractError) as error:
            validate_ads_campaign_invoices_response(synthetic_response(), **kwargs)
        assert error.value.status == "input_error"


def test_error_details_list_elements_follow_existing_untyped_list() -> None:
    raw = synthetic_response() | {"error_details": [1, {"synthetic": "detail"}, None]}
    result = validate_ads_campaign_invoices_response(raw)
    assert result.errors == raw["error_details"]
    assert validate_ads_campaign_invoices_response(result.model_dump(), direction="output").errors == result.errors
