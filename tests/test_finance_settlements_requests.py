"""Public SDK parameter matrix: local validation and exact offline transport, no network."""

from __future__ import annotations
from datetime import date
from datetime import datetime
import asyncio
from copy import deepcopy
import datetime as dt
from types import SimpleNamespace
import pytest
from pydantic import ValidationError
from lingxingapi.finance import param, route
from lingxingapi.finance.api import FinanceAPI
from lingxingapi import errors
from finance_settlements_helpers import synthetic_response

BASE = {"start_date": "2026-11-01", "end_date": "2026-11-05", "date_type": 0}


@pytest.mark.parametrize(
    "changes,expected",
    [
        ({}, {"startDate": "2026-11-01", "endDate": "2026-11-05", "dateType": 0}),
        (
            {"sids": 10001, "mids": 1, "offset": 0, "length": 0},
            {"sids": [10001], "countryCodes": [1], "offset": 0, "length": 0},
        ),
        (
            {
                "sids": [10001, 10002],
                "mids": [1, 3],
                "date_type": 2,
                "length": 200,
                "offset": 200,
            },
            {
                "sids": [10001, 10002],
                "countryCodes": [1, 3],
                "dateType": 2,
                "length": 200,
                "offset": 200,
            },
        ),
        (
            {"search_field": "settlement_number", "search_value": "SYNTHETIC1"},
            {"searchField": "id", "searchValue": ["SYNTHETIC1"]},
        ),
        (
            {
                "search_field": "settlement_id",
                "search_value": ["10000000001", "10000000002"],
            },
            {
                "searchField": "settlement_id",
                "searchValue": ["10000000001", "10000000002"],
            },
        ),
        ({"currency_code": "usd"}, {"currencyCode": "usd"}),
        (
            {
                "start_date": dt.date(2026, 11, 1),
                "end_date": dt.datetime(
                    2026, 11, 5, 23, 59, tzinfo=dt.timezone(dt.timedelta(hours=-5))
                ),
            },
            {"startDate": "2026-11-01", "endDate": "2026-11-05"},
        ),
        (
            {"start_date": "2026-08-07", "end_date": "2026-11-05", "date_type": 1},
            {"startDate": "2026-08-07", "endDate": "2026-11-05", "dateType": 1},
        ),
        # Existing SDK intentionally delegates interval/order/dateType bounds to the server.
        (
            {"start_date": "2026-08-06", "date_type": 3},
            {"startDate": "2026-08-06", "dateType": 3},
        ),
        (
            {
                "sids": None,
                "mids": None,
                "search_value": None,
                "offset": None,
                "length": None,
            },
            {},
        ),
    ],
)
def test_parameter_matrix_and_public_sdk_exact_method_route_body(
    changes: dict[str, date | datetime | int | list[int | str] | str | None],
    expected: dict[str, int | list[int | str] | str],
) -> None:
    args = BASE | changes
    body = param.Settlements.model_validate_params(args)
    assert all(body[k] == v for k, v in expected.items())
    calls = []

    async def send(*pos: object, **kw: object) -> dict[str, object]:
        calls.append((pos, kw))
        return synthetic_response()

    result = asyncio.run(
        FinanceAPI.Settlements(SimpleNamespace(_request_with_sign=send), **args)
    )
    assert calls == [(("POST", route.SETTLEMENTS), {"body": body})]
    assert len(result.data) == result.response_count == result.total_count == 1
    assert isinstance(result.data, list) and len(result.data[0].model_dump()) == 35
    assert result.data[0].settlement_id == 10000000001


@pytest.mark.parametrize(
    "changes",
    [
        {"start_date": None},
        {"end_date": None},
        {"date_type": None},
        {"start_date": "bad-date"},
        {"date_type": -1},
        {"offset": -1},
        {"length": -1},
        {"sids": "bad"},
        {"mids": "bad"},
        {"search_value": ""},
        {"search_value": []},
        {"search_value": [None]},
        {"search_value": [1]},
        {"currency_code": "not-a-code"},
    ],
)
def test_invalid_values_never_reach_public_transport(
    changes: dict[str, int | list[int | None] | str | None],
) -> None:
    calls = []

    async def send(*pos: object, **kw: object) -> dict[str, object]:
        calls.append((pos, kw))
        return synthetic_response()

    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(
            FinanceAPI.Settlements(
                SimpleNamespace(_request_with_sign=send), **(BASE | changes)
            )
        )
    assert calls == []


@pytest.mark.parametrize("key", ["start_date", "end_date", "date_type"])
def test_missing_required_and_single_sided_dates_are_rejected_without_request(key: str) -> None:
    args = BASE.copy()
    del args[key]
    with pytest.raises(ValidationError):
        param.Settlements.model_validate(args)
    with pytest.raises(TypeError):
        FinanceAPI.Settlements(SimpleNamespace(), **args)


@pytest.mark.parametrize(
    "value,expected", [(" A ", ["A"]), (["A", "B"], ["A", "B"]), (("A",), ["A"])]
)
def test_scalar_and_multi_search_values(value: list[str] | str | tuple[str], expected: list[str]) -> None:
    assert (
        param.Settlements.model_validate_params(BASE | {"search_value": value})[
            "searchValue"
        ]
        == expected
    )


@pytest.mark.parametrize("name", ["mids", "sids"])
@pytest.mark.parametrize("value", [-1, [-1], [None], ["bad"]])
def test_shop_identifiers_reject_negative_or_invalid_entries(
    name: str,
    value: int | list[int | str | None],
) -> None:
    with pytest.raises(ValidationError):
        param.Settlements.model_validate(BASE | {name: value})


def test_empty_and_unknown_search_fields_do_not_become_an_enum_contract() -> None:
    with pytest.raises(ValidationError):
        param.Settlements.model_validate(BASE | {"search_field": ""})
    # Existing nonempty unknown names remain server-validated, not a new local enum.
    assert (
        param.Settlements.model_validate_params(BASE | {"search_field": "not-a-field"})[
            "searchField"
        ]
        == "not-a-field"
    )
