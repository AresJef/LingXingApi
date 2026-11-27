"""Receivables public parameter matrix; synthetic transport, never remote requests."""

from __future__ import annotations

from datetime import date
from datetime import datetime
import asyncio
from copy import deepcopy
import datetime as dt
from types import SimpleNamespace

import pytest
from lingxingapi import errors
from lingxingapi.finance import param, route
from lingxingapi.finance.api import FinanceAPI
from test_finance_receivables_reconciliation import synthetic_response


@pytest.mark.parametrize(
    "changes, expected",
    [
        ({}, {}),
        ({"mids": 1, "sids": 10001}, {"mids": [1], "sids": [10001]}),
        (
            {"mids": [1, 2], "sids": [10001, 10002]},
            {"mids": [1, 2], "sids": [10001, 10002]},
        ),
        ({"mids": None, "sids": None, "offset": None, "length": None}, {}),
        ({"offset": 0, "length": 0}, {"offset": 0, "length": 0}),
        ({"offset": 999999, "length": 1000}, {"offset": 999999, "length": 1000}),
        (
            {"reconciliation_status": 0, "received_state": 0},
            {"archiveStatus": 0, "receivedState": 0},
        ),
        (
            {"reconciliation_status": 1, "received_state": 1},
            {"archiveStatus": 1, "receivedState": 1},
        ),
        (
            {"sort_field": "opening_balance", "sort_type": 0},
            {"sortField": "beginningBalanceCurrencyAmount", "sortType": "asc"},
        ),
        (
            {"sort_field": "income", "sort_type": 1},
            {"sortField": "incomeAmount", "sortType": "desc"},
        ),
        (
            {"sort_field": "refund", "sort_type": 0},
            {"sortField": "refundAmount", "sortType": "asc"},
        ),
        (
            {"sort_field": "spend", "sort_type": 1},
            {"sortField": "spendAmount", "sortType": "desc"},
        ),
        (
            {"sort_field": "other", "sort_type": 0},
            {"sortField": "other", "sortType": "asc"},
        ),
        ({"currency_code": "CNY"}, {"currencyCode": "CNY"}),
        ({"currency_code": "usd"}, {"currencyCode": "usd"}),
        ({"settlement_date": dt.date(2026, 10, 15)}, {}),
        (
            {
                "settlement_date": dt.datetime(
                    2026, 10, 31, 23, 30, tzinfo=dt.timezone(dt.timedelta(hours=-5))
                )
            },
            {},
        ),
        ({"settlement_date": "2026-10-31T23:30:00-05:00"}, {}),
    ],
)
def test_public_method_and_wire_body(
    changes: dict[str, date | datetime | int | list[int] | str | None],
    expected: dict[str, int | list[int] | str],
) -> None:
    args = {"settlement_date": "2026-10", **changes}
    wire = {"settleMonth": "2026-10", **expected}
    calls = []

    async def send(*pos: object, **kw: object) -> dict[str, object]:
        calls.append((pos, kw))
        return synthetic_response()

    result = asyncio.run(
        FinanceAPI.Receivables(SimpleNamespace(_request_with_sign=send), **args)
    )
    assert calls == [(("POST", route.RECEIVABLES), {"body": wire})]
    assert result.data[0].settlement_date == "2026-10-01"
    assert result.response_count == result.total_count == 1
    assert "countryCodes" not in wire


@pytest.mark.parametrize(
    "changes",
    [
        {"settlement_date": None},
        {"settlement_date": "bad-date"},
        {"mids": []},
        {"sids": []},
        {"mids": [-1]},
        {"sids": [-1]},
        {"mids": [None]},
        {"sids": [None]},
        {"mids": "1"},
        {"sids": "1"},
        {"mids": 1.5},
        {"sids": 1.5},
        {"offset": -1},
        {"length": -1},
        {"reconciliation_status": -1},
        {"received_state": -1},
        {"sort_type": 2},
        {"sort_type": "0"},
        {"sort_type": "asc"},
        {"sort_field": ""},
        {"currency_code": ""},
        {"currency_code": "US"},
    ],
)
def test_invalid_inputs_never_send(changes: dict[str, float | int | list[int | None] | str | None]) -> None:
    calls = []

    async def send(*pos: object, **kw: object) -> dict[str, object]:
        calls.append((pos, kw))
        return synthetic_response()

    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(
            FinanceAPI.Receivables(
                SimpleNamespace(_request_with_sign=send),
                **({"settlement_date": "2026-10"} | changes),
            )
        )
    assert calls == []


def test_required_month_and_endpoint_local_mids_override() -> None:
    with pytest.raises(TypeError):
        FinanceAPI.Receivables(SimpleNamespace())
    assert param.FinanceShare.model_fields["mids"].alias == "countryCodes"
    assert param.Receivables.model_fields["mids"].alias == "mids"
    assert param.Settlements.model_fields["mids"].alias == "countryCodes"
    assert param.ShipmentSettlement.model_fields["mids"].alias == "countryCodes"


def test_legacy_non_strict_numeric_rules_and_server_validated_values_not_silently_tightened() -> None:
    value = param.Receivables.model_validate_params(
        {
            "settlement_date": "2026-10",
            "reconciliation_status": "2",
            "received_state": True,
            "offset": "1",
            "sort_field": "future-field",
            "sort_type": False,
        }
    )
    assert value == {
        "settleMonth": "2026-10",
        "archiveStatus": 2,
        "receivedState": 1,
        "offset": 1,
        "sortField": "future-field",
        "sortType": "asc",
    }
    # Existing ID helper accepts Python bool as an int subclass. This is local
    # compatibility evidence only, not a promised or tested server query.
    assert param.Receivables.model_validate_params(
        {"settlement_date": "2026-10", "sids": False}
    )["sids"] == [False]


@pytest.mark.parametrize(
    "public, legacy, wire",
    [
        ("income_amt", "income", "incomeAmount"),
        ("refund_amt", "refund", "refundAmount"),
        ("expense_amt", "spend", "spendAmount"),
        ("other_amt", "other", "other"),
    ],
)
@pytest.mark.parametrize("direction", [0, 1])
@pytest.mark.parametrize("input_key", ["sort_field", "sortField"])
def test_new_sort_names_match_legacy_and_wire_inputs(
    public: str,
    legacy: str,
    wire: str,
    direction: int,
    input_key: str,
) -> None:
    from typing import get_args
    from lingxingapi.finance.api import RECEIVABLE_SORT_FIELD

    assert public in get_args(RECEIVABLE_SORT_FIELD)
    assert legacy in get_args(RECEIVABLE_SORT_FIELD)
    expected = {
        "settleMonth": "2026-10",
        "sortField": wire,
        "sortType": "asc" if direction == 0 else "desc",
    }
    for value in (public, legacy, wire):
        assert param.Receivables.model_validate_params(
            {"settlement_date": "2026-10", input_key: value, "sort_type": direction}
        ) == expected


@pytest.mark.parametrize(
    "value",
    ["credit_card_deduction_amt", "other_item_amt", "ending_balance",
     "transfer_success_amt", "transfer_failed_amt", "transfer_received_amt",
     "expense", "future-field"],
)
def test_unestablished_sort_fields_remain_passthrough_not_claimed_supported(value: str) -> None:
    from typing import get_args
    from lingxingapi.finance.api import RECEIVABLE_SORT_FIELD

    assert value not in get_args(RECEIVABLE_SORT_FIELD)
    assert param.Receivables.model_validate_params(
        {"settlement_date": "2026-10", "sort_field": value}
    )["sortField"] == value
