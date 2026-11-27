"""Transactions parameter normalization and exact offline public requests."""

from __future__ import annotations

import asyncio
from copy import deepcopy
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from lingxingapi import errors
from lingxingapi.finance.api import FinanceAPI
from lingxingapi.finance.param import Transactions
from lingxingapi.finance.route import TRANSACTIONS
from finance_transactions_helpers import synthetic_response


@pytest.mark.parametrize(
    "value,expected",
    [
        ("ShipmentEventList", "ShipmentEventList"),
        ("ShipmentEventList,RefundEventList", "ShipmentEventList,RefundEventList"),
        (
            [" ShipmentEventList ", "RefundEventList"],
            "ShipmentEventList,RefundEventList",
        ),
        (("ShipmentEventList",), "ShipmentEventList"),
    ],
)
def test_event_types_keep_whole_names_instead_of_character_join(
    value: list[str] | str | tuple[str],
    expected: str,
) -> None:
    assert Transactions.model_validate_params({"event_types": value}) == {
        "eventType": expected
    }


@pytest.mark.parametrize(
    "value,expected",
    [
        ("100-0000000-0000001", ["100-0000000-0000001"]),
        ([" A1 ", "B2"], ["A1", "B2"]),
        (("A1",), ["A1"]),
        ("0", ["0"]),
    ],
)
def test_search_values_preserve_scalar_calls_and_send_an_array(
    value: list[str] | str | tuple[str],
    expected: list[str],
) -> None:
    assert Transactions.model_validate_params({"search_value": value}) == {
        "searchValue": expected
    }


@pytest.mark.parametrize("name", ["event_types", "search_value"])
@pytest.mark.parametrize("value", ["", "   ", [], [""], [None], [1], 1, True, {}])
def test_invalid_values_are_rejected_locally(
    name: str,
    value: bool | dict[str, object] | int | list[int | str | None] | str,
) -> None:
    with pytest.raises(ValidationError):
        Transactions.model_validate({name: value})


@pytest.mark.parametrize(
    "value,expected",
    [
        ("transaction_id", "primary_id"),
        ("transaction_number", "id"),
        ("amazon_order_id", "amazon_order_id"),
        ("settlement_id", "settlement_id"),
    ],
)
def test_original_search_field_mapping_remains(value: str, expected: str) -> None:
    assert Transactions.model_validate_params({"search_field": value}) == {
        "searchField": expected
    }


def test_none_omission_zero_and_existing_shop_normalization() -> None:
    assert Transactions.model_validate_params(
        {
            "event_types": None,
            "search_value": None,
            "sids": 10001,
            "mids": 1,
            "offset": 0,
            "length": 0,
        }
    ) == {"countryCodes": [1], "sids": [10001], "offset": 0, "length": 0}


def test_public_sdk_exact_route_body_and_original_two_layer_response() -> None:
    calls = []
    raw = synthetic_response()

    async def send(*args: object, **kwargs: object) -> dict[str, object]:
        calls.append((args, kwargs))
        return deepcopy(raw)

    parsed = asyncio.run(
        FinanceAPI.Transactions(
            SimpleNamespace(_request_with_sign=send),
            "2026-10-07",
            "2026-10-07",
            sids=10001,
            event_types=["ShipmentEventList", "RefundEventList"],
            search_field="amazon_order_id",
            search_value="100-0000000-0000001",
            offset=0,
            length=20,
        )
    )
    assert calls == [
        (
            ("POST", TRANSACTIONS),
            {
                "body": {
                    "startDate": "2026-10-07",
                    "endDate": "2026-10-07",
                    "sids": [10001],
                    "eventType": "ShipmentEventList,RefundEventList",
                    "searchField": "amazon_order_id",
                    "searchValue": ["100-0000000-0000001"],
                    "offset": 0,
                    "length": 20,
                }
            },
        )
    ]
    assert isinstance(parsed.data, list) and len(parsed.data) == 1
    assert len(parsed.data[0].model_dump()) == 64
    assert parsed.response_count == parsed.total_count == 1
    assert parsed.message == "success"


@pytest.mark.parametrize(
    "args",
    [
        {"event_types": []},
        {"search_value": []},
        {"search_value": [None]},
        {"sids": "invalid"},
        {"offset": -1},
        {"length": -1},
        {"transaction_start_date": "invalid-date"},
    ],
)
def test_invalid_public_calls_do_not_reach_transport(args: dict[str, int | list[None] | str]) -> None:
    calls = []

    async def send(*values: object, **kwargs: object) -> dict[str, object]:
        calls.append((values, kwargs))
        return synthetic_response()

    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(
            FinanceAPI.Transactions(SimpleNamespace(_request_with_sign=send), **args)
        )
    assert calls == []
