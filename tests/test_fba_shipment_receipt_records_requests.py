"""Receipt query compatibility; all inputs and HTTP responses are synthetic."""

from __future__ import annotations
from Crypto.Cipher import AES


from collections.abc import AsyncIterator
from typing import NoReturn
import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
import datetime
import inspect
import json
import socket
from types import SimpleNamespace
from unittest.mock import AsyncMock

from aiohttp import ClientSession
import pytest
from pydantic import ValidationError

from lingxingapi import API, errors, utils
from lingxingapi.fba import param, schema
from lingxingapi.fba.api import FbaAPI

URL = "/erp/sc/data/fba_report/receivedInventory"
SHIPMENT = "FBA-SYNTHETIC"
DATE = "2026-09-03"


def synthetic_response() -> dict[str, object]:
    return {
        "code": 0,
        "message": "synthetic",
        "error_details": [],
        "request_id": "synthetic-request",
        "response_time": "2026-10-21 00:00:00",
        "total": 0,
        "data": [],
    }


@pytest.fixture(autouse=True)
def no_external_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def blocked(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError("Offline query test attempted an external connection")

    monkeypatch.setattr(socket, "getaddrinfo", blocked)
    monkeypatch.setattr(socket.socket, "connect", blocked)


def test_shipment_only_query_omits_date_and_optional_pagination() -> None:
    send = AsyncMock(return_value=synthetic_response())
    result = asyncio.run(
        FbaAPI.ShipmentReceiptRecords(
            SimpleNamespace(_request_with_sign=send), 101, shipment_ids=SHIPMENT,
        )
    )
    expected = {"sid": 101, "fba_shipment_id": [SHIPMENT]}
    send.assert_awaited_once_with("POST", URL, body=expected)
    assert param.ShipmentReceiptRecords.model_validate_params(
        {"sid": 101, "shipment_ids": SHIPMENT}
    ) == expected
    assert type(result) is schema.ShipmentReceiptRecords
    assert result.data == [] and result.response_count == result.total_count == 0


@pytest.mark.parametrize("values,expected", [
    ({"sid": 101, "date": DATE}, {"sid": 101, "event_date": DATE}),
    ({"sid": 101, "date": DATE, "shipment_ids": None, "offset": None, "length": None},
     {"sid": 101, "event_date": DATE}),
    ({"sid": 101, "date": None, "shipment_ids": " FBA-SYNTHETIC "},
     {"sid": 101, "fba_shipment_id": [SHIPMENT]}),
    ({"sid": 101, "date": DATE, "shipment_ids": SHIPMENT},
     {"sid": 101, "event_date": DATE, "fba_shipment_id": [SHIPMENT]}),
    ({"sid": 101, "shipment_ids": (" FBA-SYNTHETIC ", "FBA-SYNTHETIC-2", SHIPMENT)},
     {"sid": 101, "fba_shipment_id": [SHIPMENT, "FBA-SYNTHETIC-2", SHIPMENT]}),
    ({"sid": 0, "shipment_ids": [SHIPMENT], "offset": 0, "length": 0},
     {"sid": 0, "fba_shipment_id": [SHIPMENT], "offset": 0, "length": 0}),
    ({"sid": 101, "date": DATE, "shipment_ids": []},
     {"sid": 101, "event_date": DATE, "fba_shipment_id": []}),
    ({"sid": 101, "date": DATE, "shipment_ids": ()},
     {"sid": 101, "event_date": DATE, "fba_shipment_id": []}),
])
def test_exact_method_route_body_aliases_and_input_preservation(
    values: dict[str, int | list[str] | str | tuple[str, ...] | None],
    expected: dict[str, int | list[str] | str],
) -> None:
    before = deepcopy(values)
    send = AsyncMock(return_value=synthetic_response())
    asyncio.run(FbaAPI.ShipmentReceiptRecords(SimpleNamespace(_request_with_sign=send), **values))
    send.assert_awaited_once_with("POST", URL, body=expected)
    assert param.ShipmentReceiptRecords.model_validate_params(values) == expected
    assert values == before


@pytest.mark.parametrize("date", [
    DATE,
    datetime.date(2026, 9, 3),
    datetime.datetime(2026, 9, 3, 23, 45),
    "2026-09-03T23:45:00+08:00",
])
@pytest.mark.parametrize("shipment_ids", [None, SHIPMENT])
def test_existing_date_conversion_with_or_without_shipments(
    date: datetime.date | datetime.datetime | str,
    shipment_ids: str | None,
) -> None:
    values = {"sid": 101, "date": date, "shipment_ids": shipment_ids}
    expected = {"sid": 101, "event_date": DATE}
    if shipment_ids is not None:
        expected["fba_shipment_id"] = [SHIPMENT]
    send = AsyncMock(return_value=synthetic_response())
    asyncio.run(FbaAPI.ShipmentReceiptRecords(SimpleNamespace(_request_with_sign=send), **values))
    send.assert_awaited_once_with("POST", URL, body=expected)
    assert param.ShipmentReceiptRecords.model_validate_params(values) == expected


def test_existing_date_helper_keeps_partial_date_parsing() -> None:
    assert param.ShipmentReceiptRecords.model_validate_params(
        {"sid": 101, "date": "2026-09"}
    ) == {"sid": 101, "event_date": "2026-09-01"}


@pytest.mark.parametrize("value,expected", [(0, 0), ("0", 0), (2.0, 2)])
def test_existing_nonnegative_integer_conversions_keep_zero(
    value: bool | float | int | str,
    expected: int,
) -> None:
    values = {"sid": value, "date": DATE, "offset": value, "length": value}
    body = {"sid": expected, "event_date": DATE, "offset": expected, "length": expected}
    send = AsyncMock(return_value=synthetic_response())
    asyncio.run(FbaAPI.ShipmentReceiptRecords(SimpleNamespace(_request_with_sign=send), **values))
    send.assert_awaited_once_with("POST", URL, body=body)
    actual = param.ShipmentReceiptRecords.model_validate_params(values)
    assert actual == body
    assert all(type(actual[key]) is int for key in ("sid", "offset", "length"))


@pytest.mark.parametrize("values,expected", [
    ({"sid": "0", "event_date": datetime.date(2026, 9, 3), "fba_shipment_id": None},
     {"sid": 0, "event_date": DATE}),
    ({"sid": 0, "event_date": None, "fba_shipment_id": " FBA-SYNTHETIC ", "offset": 0},
     {"sid": 0, "fba_shipment_id": [SHIPMENT], "offset": 0}),
])
def test_wire_alias_inputs_use_the_same_query_rules(
    values: dict[str, datetime.date | int | str | None],
    expected: dict[str, int | list[str] | str],
) -> None:
    assert param.ShipmentReceiptRecords.model_validate_params(values) == expected


@pytest.mark.parametrize("values", [
    {"sid": 101},
    {"sid": 101, "date": None, "shipment_ids": None},
    *({"sid": value, "date": DATE} for value in (None, True, False, -1, 1.5, "synthetic", {}, [])),
    *({"sid": 101, "date": value, "shipment_ids": SHIPMENT}
      for value in ("synthetic-invalid-date", "", [], {})),
    *({"sid": 101, "date": DATE, "shipment_ids": value}
      for value in ("", " ", [""], [1], [None], b"FBA-SYNTHETIC", {}, {SHIPMENT})),
    *({"sid": 101, "date": DATE, key: value}
      for key in ("offset", "length") for value in (True, False, -1, 1.5, "synthetic")),
])
def test_invalid_queries_do_not_reach_transport(values: dict[str, object]) -> None:
    before = deepcopy(values)
    send = AsyncMock(side_effect=AssertionError("Invalid query reached transport"))
    with pytest.raises(ValidationError):
        param.ShipmentReceiptRecords.model_validate_params(values)
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(FbaAPI.ShipmentReceiptRecords(SimpleNamespace(_request_with_sign=send), **values))
    send.assert_not_awaited()
    assert values == before


@pytest.mark.parametrize("shipment_ids", [[], ()])
@pytest.mark.parametrize("date_argument", [{}, {"date": None}])
def test_empty_shipments_without_date_are_rejected_before_transport(
    shipment_ids: list[object] | tuple[()],
    date_argument: dict[str, None],
) -> None:
    values = {"sid": 101, "shipment_ids": shipment_ids, **date_argument}
    before = deepcopy(values)
    send = AsyncMock(side_effect=AssertionError("Empty query reached transport"))
    with pytest.raises(ValidationError):
        param.ShipmentReceiptRecords.model_validate_params(values)
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(FbaAPI.ShipmentReceiptRecords(SimpleNamespace(_request_with_sign=send), **values))
    send.assert_not_awaited()
    assert values == before


def test_public_signature_keeps_date_position_optional_and_shipments_keyword_only() -> None:
    parameters = inspect.signature(FbaAPI.ShipmentReceiptRecords).parameters
    assert list(parameters) == ["self", "sid", "date", "shipment_ids", "offset", "length"]
    assert parameters["sid"].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
    assert parameters["sid"].default is inspect.Parameter.empty
    assert parameters["date"].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
    assert parameters["date"].default is None
    assert parameters["shipment_ids"].kind is inspect.Parameter.KEYWORD_ONLY
    assert parameters["shipment_ids"].default is None
    assert param.ShipmentReceiptRecords.model_fields["sid"].is_required()
    for name in ("date", "shipment_ids"):
        field = param.ShipmentReceiptRecords.model_fields[name]
        assert not field.is_required() and field.default is None


def test_original_second_positional_date_call_is_compatible() -> None:
    send = AsyncMock(return_value=synthetic_response())
    asyncio.run(FbaAPI.ShipmentReceiptRecords(SimpleNamespace(_request_with_sign=send), 101, DATE))
    send.assert_awaited_once_with("POST", URL, body={"sid": 101, "event_date": DATE})


def test_missing_sid_and_positional_shipment_list_are_rejected_before_transport() -> None:
    send = AsyncMock()
    receiver = SimpleNamespace(_request_with_sign=send)
    with pytest.raises(ValidationError):
        param.ShipmentReceiptRecords.model_validate_params({"shipment_ids": SHIPMENT})
    with pytest.raises(TypeError):
        asyncio.run(FbaAPI.ShipmentReceiptRecords(receiver, shipment_ids=SHIPMENT))
    with pytest.raises(TypeError):
        asyncio.run(FbaAPI.ShipmentReceiptRecords(receiver, 101, DATE, SHIPMENT))
    send.assert_not_awaited()


@pytest.mark.parametrize("values,expected", [
    ({"sid": 101, "date": DATE}, {"sid": 101, "event_date": DATE}),
    ({"sid": 101, "shipment_ids": SHIPMENT}, {"sid": 101, "fba_shipment_id": [SHIPMENT]}),
    ({"sid": 0, "date": DATE, "shipment_ids": SHIPMENT, "offset": 0, "length": 0},
     {"sid": 0, "event_date": DATE, "fba_shipment_id": [SHIPMENT], "offset": 0, "length": 0}),
])
def test_signed_sdk_post_uses_complete_expected_request_without_network(
    monkeypatch: pytest.MonkeyPatch,
    values: dict[str, int | str],
    expected: dict[str, int | list[str] | str],
) -> None:
    captured = []
    payload = json.dumps(synthetic_response()).encode()
    monkeypatch.setattr(utils, "now_ts", lambda: 987654321)

    @asynccontextmanager
    async def request(
        session: ClientSession,
        method: str,
        url: str,
        **kwargs: object,
    ) -> AsyncIterator[SimpleNamespace]:
        captured.append((method, url, deepcopy(kwargs)))
        yield SimpleNamespace(status=200, reason="synthetic", read=AsyncMock(return_value=payload))

    monkeypatch.setattr(ClientSession, "request", request)

    async def run() -> None:
        async with API("0" * 16, "synthetic-receipt-query-secret") as client:
            client._state.access_token = "synthetic-only-token"
            result = await client.fba.ShipmentReceiptRecords(**values)
            assert type(result) is schema.ShipmentReceiptRecords
            assert result.data == [] and result.response_count == result.total_count == 0
            assert len(captured) == 1
            method, url, kwargs = captured[0]
            assert (method, url, kwargs["json"]) == ("POST", URL, expected)
            public = {"app_key": "0" * 16, "access_token": "synthetic-only-token", "timestamp": 987654321}
            signature = utils.generate_sign({**public, **expected}, AES.new(b"0" * 16, AES.MODE_ECB))
            assert kwargs["headers"] == {"Authorization": "Bearer synthetic-only-token"}
            assert "access_token" not in kwargs["params"]
            assert kwargs["params"] == {**{key: value for key, value in public.items() if key != "access_token"}, "sign": signature}

    asyncio.run(run())
