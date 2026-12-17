"""LedgerSummary 参数与完整传输契约；全部请求均以离线替身捕获。"""

from __future__ import annotations

from typing import NoReturn
from datetime import date
from datetime import datetime
import asyncio
from copy import deepcopy
import datetime as dt
import inspect
from types import SimpleNamespace
from typing import get_type_hints

import pytest
from pydantic import ValidationError

from lingxingapi import errors
from lingxingapi.finance import param, route, schema
from lingxingapi.finance.api import FinanceAPI

BASE = {
    "seller_ids": "SYNTHETIC_SELLER", "query_dimension": 2,
    "start_date": "2026-10-01", "end_date": "2026-10-31",
}
WIRE = {
    "sellerIds": ["SYNTHETIC_SELLER"], "queryType": 2,
    "startDate": "2026-10-01", "endDate": "2026-10-31",
}
ROUTE = "/cost/center/ods/summary/query"
ALIASES = {
    "seller_ids": "sellerIds", "query_dimension": "queryType",
    "start_date": "startDate", "end_date": "endDate",
    "asins": "asins", "mskus": "mskus", "fnskus": "fnskus",
    "country_codes": "locations", "disposition": "disposition",
    "offset": "offset", "length": "length",
}
OPTIONAL = ("asins", "mskus", "fnskus", "country_codes", "disposition", "offset", "length")
ARRAYS = {"seller_ids": "sellerIds", "asins": "asins", "mskus": "mskus", "fnskus": "fnskus", "country_codes": "locations"}


def invoke(changes: dict[str, object]) -> tuple[list[dict[str, object]], schema.LedgerSummary]:
    calls = []
    response = {
        "code": 1, "msg": "synthetic", "success": True, "traceId": "synthetic",
        "data": {
            "total": 7, "records": [], "size": 20, "current": 2, "pages": 1,
            "orders": [], "optimizeCountSql": True, "hitCount": False,
            "countId": None, "maxLimit": None, "searchCount": True,
        },
    }

    async def send(*args: object, **kwargs: object) -> dict[str, object]:
        calls.append((args, kwargs))
        return deepcopy(response)

    result = asyncio.run(FinanceAPI.LedgerSummary(SimpleNamespace(_request_with_sign=send), **(BASE | changes)))
    return calls, result


def check_request(changes: dict[str, object], expected: dict[str, object]) -> schema.LedgerSummary:
    before = deepcopy(changes)
    calls, result = invoke(changes)
    assert route.LEDGER_SUMMARY == ROUTE
    assert calls == [(("POST", ROUTE), {"body": expected})]
    assert list(calls[0][1]["body"]) == sorted(expected)
    assert changes == before
    assert type(result) is schema.LedgerSummary
    assert result.response_count == 0 and result.total_count == 7
    assert result.data == [] and result.message == "synthetic"
    return result


def test_minimal_and_full_public_method_request_use_exact_method_route_and_body() -> None:
    check_request({}, WIRE)
    check_request({
        "seller_ids": [" SELLER_A ", "SELLER_B", "SELLER_A"], "query_dimension": 1,
        "start_date": dt.date(2026, 9, 2), "end_date": dt.datetime(2026, 10, 31, 23, 59),
        "asins": " ASIN ", "mskus": [" SKU1 ", "SKU2"], "fnskus": (" FNSKU ",),
        "country_codes": ["US", " FR "], "disposition": "UNSELLABLE", "offset": 0, "length": 1000,
    }, {
        "sellerIds": ["SELLER_A", "SELLER_B", "SELLER_A"], "queryType": 1,
        "startDate": "2026-09", "endDate": "2026-10",
        "asins": ["ASIN"], "mskus": ["SKU1", "SKU2"], "fnskus": ["FNSKU"],
        "locations": ["US", "FR"], "disposition": "02", "offset": 0, "length": 1000,
    })


@pytest.mark.parametrize("name", OPTIONAL)
def test_none_omitted_for_each_optional_parameter(name: str) -> None:
    check_request({name: None}, WIRE)


def test_all_none_are_omitted_and_zero_values_are_preserved() -> None:
    check_request(dict.fromkeys(OPTIONAL), WIRE)
    check_request({"query_dimension": 0, "offset": 0, "length": 0}, WIRE | {"queryType": 0, "offset": 0, "length": 0})


@pytest.mark.parametrize("key,alias", ARRAYS.items())
@pytest.mark.parametrize("value,expected", [
    (" A ", ["A"]), ([" A ", "B", " A "], ["A", "B", "A"]),
    ((" A ", "B"), ["A", "B"]), ([], []), ((), []),
])
def test_array_inputs_preserve_order_duplicates_empty_containers_and_trim(
    key: str,
    alias: str,
    value: list[str] | str | tuple[str, ...],
    expected: list[str],
) -> None:
    check_request({key: value}, WIRE | {alias: expected})


@pytest.mark.parametrize("key,alias", ALIASES.items())
def test_direct_parameter_accepts_existing_public_names_and_wire_aliases(key: str, alias: str) -> None:
    values = {
        "seller_ids": [" SELLER "], "query_dimension": 1,
        "start_date": "2026-09-03", "end_date": "2026-10-30",
        "asins": " A ", "mskus": " M ", "fnskus": " F ",
        "country_codes": " US ", "disposition": "ALL", "offset": 0, "length": 1001,
    }
    expected = param.LedgerSummary.model_validate_params(BASE | {key: values[key]})
    alias_input = {name: value for name, value in BASE.items() if name != key} | {alias: values[key]}
    assert param.LedgerSummary.model_validate_params(alias_input) == expected
    assert alias in expected
    if key == "query_dimension":
        assert expected["startDate"] == "2026-10" and expected["endDate"] == "2026-10"


@pytest.mark.parametrize("value,expected", [(1, 1), (2, 2), (0, 0), (3, 3), ("1", 1), ("02", 2), (2.0, 2), (True, 1), (False, 0)])
def test_query_dimension_uses_existing_integer_domain_not_a_new_enum(
    value: bool | float | int | str,
    expected: int,
) -> None:
    dates = {"startDate": "2026-10", "endDate": "2026-10"} if expected == 1 else {}
    check_request({"query_dimension": value}, WIRE | {"queryType": expected} | dates)


@pytest.mark.parametrize("dimension", [1, 2, 0, 3])
@pytest.mark.parametrize("start,end,days", [
    ("2026-10", "2026-11", ("2026-10-01", "2026-11-01")),
    ("2026-10-31", "2026-10-01", ("2026-10-31", "2026-10-01")),
    (dt.date(2024, 2, 29), dt.datetime(2024, 3, 2, 12, 30), ("2024-02-29", "2024-03-02")),
    ("2026", "October 2026", ("2026-01-01", "2026-10-01")),
    ("2026-10-31T23:59:58+09:00", "2026-11-01T01:00:00Z", ("2026-10-31", "2026-11-01")),
])
def test_date_parsing_and_month_adjustment_do_not_add_range_or_format_limits(
    dimension: int,
    start: date | str,
    end: datetime | str,
    days: tuple[str, str],
) -> None:
    expected = tuple(day[:7] for day in days) if dimension == 1 else days
    check_request({"query_dimension": dimension, "start_date": start, "end_date": end},
                  WIRE | {"queryType": dimension, "startDate": expected[0], "endDate": expected[1]})


@pytest.mark.parametrize("name,code", [("SELLABLE", "01"), ("UNSELLABLE", "02"), ("ALL", "03")])
@pytest.mark.parametrize("form", ["name", "code", "whitespace"])
def test_disposition_preserves_exact_name_mapping_before_whitespace_trim(
    name: str,
    code: str,
    form: str,
) -> None:
    value = name if form == "name" else code if form == "code" else f" {name} "
    expected = name if form == "whitespace" else code
    check_request({"disposition": value}, WIRE | {"disposition": expected})


@pytest.mark.parametrize("value,expected", [("future", "future"), ("sellable", "sellable"), (" 01 ", "01"), (" FUTURE ", "FUTURE")])
def test_unknown_nonempty_disposition_is_sent_without_new_enum_validation(value: str, expected: str) -> None:
    check_request({"disposition": value}, WIRE | {"disposition": expected})


@pytest.mark.parametrize("offset,length,expected", [
    (0, 0, (0, 0)), (0, 20, (0, 20)), (20, 20, (20, 20)),
    (1, 20, (1, 20)), (19, 20, (19, 20)), (21, 20, (21, 20)),
    (20, 1000, (20, 1000)), (1000, 1000, (1000, 1000)),
    (1001, 1001, (1001, 1001)), ("1", "1001", (1, 1001)),
    (0, 20.0, (0, 20)),
])
def test_pagination_keeps_existing_integer_conversion_without_alignment_or_upper_limit(
    offset: bool | int | str,
    length: float | int | str,
    expected: tuple[int, int],
) -> None:
    check_request({"offset": offset, "length": length}, WIRE | {"offset": expected[0], "length": expected[1]})


INVALID = (
    [{key: value} for key in ARRAYS for value in ("", " \t ", [""], [1], 1, {}, {"A"})]
    + [{"seller_ids": None}]
    + [{key: value} for key in ("start_date", "end_date") for value in (None, "not-a-date", "2026-00-12", [], {})]
    + [{key: value} for key in ("query_dimension", "offset", "length") for value in (-1, 1.5, "bad", [], {})]
    + [{"query_dimension": None}, {"offset": False}, {"length": True}]
    + [{"disposition": value} for value in ("", " ", 1, [], {})]
)


@pytest.mark.parametrize("changes", INVALID)
def test_invalid_parameters_fail_before_any_request(changes: dict[str, object]) -> None:
    calls = []

    async def send(*args: object, **kwargs: object) -> NoReturn:
        calls.append((args, kwargs))
        raise AssertionError("Invalid inputs must not reach transport")

    with pytest.raises(ValidationError):
        param.LedgerSummary.model_validate(BASE | changes)
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(FinanceAPI.LedgerSummary(SimpleNamespace(_request_with_sign=send), **(BASE | changes)))
    assert calls == []


@pytest.mark.parametrize("dimension", [1, 2])
@pytest.mark.parametrize("name,wire_name", [("start_date", "startDate"), ("end_date", "endDate")])
def test_rs_times_native_month_overflow_request(dimension: int, name: str, wire_name: str) -> None:
    expected_wire = WIRE | {"queryType": dimension}
    if dimension == 1:
        expected_wire |= {"startDate": "2026-10", "endDate": "2026-10"}
    expected_wire[wire_name] = "2026-12" if dimension == 1 else "2026-12-31"
    check_request({"query_dimension": dimension, name: "2026-13-40"}, expected_wire)


@pytest.mark.parametrize("name", BASE)
def test_required_parameter_omissions_fail_without_a_request(name: str) -> None:
    arguments = {key: value for key, value in BASE.items() if key != name}
    calls = []

    async def send(*args: object, **kwargs: object) -> None:
        calls.append((args, kwargs))

    with pytest.raises(ValidationError):
        param.LedgerSummary.model_validate(arguments)
    with pytest.raises(TypeError):
        asyncio.run(FinanceAPI.LedgerSummary(SimpleNamespace(_request_with_sign=send), **arguments))
    assert calls == []


@pytest.mark.parametrize("key,value", [("event_types", "Shipments"), ("eventTypes", ["01"]), ("reference_id", 123), ("referenceId", 123)])
def test_inherited_nonpublic_filters_cannot_be_sent_through_public_summary_method(
    key: str,
    value: int | list[str] | str,
) -> None:
    calls = []

    async def send(*args: object, **kwargs: object) -> None:
        calls.append((args, kwargs))

    with pytest.raises(TypeError):
        asyncio.run(FinanceAPI.LedgerSummary(SimpleNamespace(_request_with_sign=send), **(BASE | {key: value})))
    assert calls == []
    assert key not in inspect.signature(FinanceAPI.LedgerSummary).parameters
    actual, _ = invoke({})
    assert "eventTypes" not in actual[0][1]["body"] and "referenceId" not in actual[0][1]["body"]


@pytest.mark.parametrize("value,expected", [(123, 123), ("00123", 123), (0, 0), (None, None)])
def test_direct_summary_parameter_keeps_preexisting_hidden_reference_type(
    value: bool | int | str | None,
    expected: int | None,
) -> None:
    parsed = param.LedgerSummary.model_validate(BASE | {"reference_id": value})
    assert parsed.reference_id == expected and type(parsed.reference_id) is type(expected)
    body = parsed.model_dump_params()
    assert ("referenceId" in body) == (expected is not None)
    if expected is not None:
        assert body["referenceId"] == expected


@pytest.mark.parametrize("value", ["FBA000ABC123", "", -1, False, True])
def test_hidden_reference_does_not_inherit_detail_string_compatibility(value: int | str) -> None:
    with pytest.raises(ValidationError):
        param.LedgerSummary.model_validate(BASE | {"reference_id": value})


def test_hidden_event_model_inheritance_is_preserved_without_public_api_expansion() -> None:
    assert param.LedgerSummary.__bases__ == (param.LedgerDetail,)
    body = param.LedgerSummary.model_validate_params(BASE | {"event_types": [" Shipments ", "06", "future"]})
    assert body == WIRE | {"eventTypes": ["01", "06", "future"]}
    names = list(inspect.signature(FinanceAPI.LedgerSummary).parameters)
    assert names == ["self", *ALIASES]
    for name in OPTIONAL:
        parameter = inspect.signature(FinanceAPI.LedgerSummary).parameters[name]
        assert parameter.default is None and parameter.kind is inspect.Parameter.KEYWORD_ONLY
    assert get_type_hints(FinanceAPI.LedgerSummary)["return"] is schema.LedgerSummary
    assert param.LedgerSummary.model_fields["query_dimension"].is_required()


@pytest.mark.parametrize("reverse", [False, True])
def test_keyword_order_does_not_change_wire_body(reverse: bool) -> None:
    entries = [("asins", "A"), ("disposition", "SELLABLE"), ("offset", 0), ("length", 20)]
    changes = dict(reversed(entries) if reverse else entries)
    check_request(changes, WIRE | {"asins": ["A"], "disposition": "01", "offset": 0, "length": 20})
