"""Offline synthetic checks; no values here are real address observations."""
from __future__ import annotations
from Crypto.Cipher import AES


from collections.abc import AsyncIterator
import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiohttp import ClientSession
from pydantic import ValidationError

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / part) for part in ("src", "tests")]
from lingxingapi import API, errors, utils
from lingxingapi.fba import param, route, schema
from lingxingapi.fba.api import FbaAPI
from response_contract import ContractError, validate_response

URL = "/erp/sc/routing/fba/shipment/shipFromAddressList"
MAPPING = {name: field.validation_alias or field.alias or name for name, field in schema.ShipFromAddress.model_fields.items()}
INVALID = [({"sids": v}) for v in (True, False, [False, 42, 42], -1, [], {}, "42", ["42"], [None], [1, -2])]
INVALID += [{key: value} for key in ("search_field", "search_value") for value in ("", "  ")]
INVALID += [{key: value} for key in ("offset", "length") for value in (-1, 1.5, "invalid")]


def response() -> dict[str, object]:
    row = {wire: 42 if name in {"sid", "address_id"} else 0 if name == "is_default" else "synthetic" for name, wire in MAPPING.items()}
    return {"code": 0, "message": "synthetic", "error_details": [], "request_id": "synthetic",
            "response_time": "2001-01-01 00:00:00", "total": 1, "data": [row]}


@pytest.mark.parametrize("arguments,expected", [
    ({}, {}), ({"sids": None, "offset": None, "length": None}, {}),
    ({"sids": 0}, {"sid": [0]}), ({"sids": (42, 43)}, {"sid": [42, 43]}),
    ({"sids": [0, 42, 42]}, {"sid": [0, 42, 42]}),
    ({"offset": "0", "length": 2.0}, {"length": 2, "offset": 0}),
    ({"offset": 0, "length": 0}, {"length": 0, "offset": 0}),
    ({"search_field": " alias_name ", "search_value": " Synthetic "}, {"search_field": "alias_name", "search_value": "Synthetic"}),
    ({"search_field": "sender_name"}, {"search_field": "sender_name"}),
    ({"search_field": "synthetic-unrestricted"}, {"search_field": "synthetic-unrestricted"}),
])
def test_existing_parameter_behavior_synthetic(
    arguments: dict[str, float | int | list[bool | int] | str | tuple[int, int] | None],
    expected: dict[str, int | list[bool | int] | str],
) -> None:
    assert param.ShipFromAddresses.model_validate_params(arguments) == expected


@pytest.mark.parametrize("arguments", INVALID)
def test_invalid_call_never_sends_synthetic(
    arguments: dict[str, dict[str, object] | float | int | list[int | str | None] | str],
) -> None:
    with pytest.raises(ValidationError):
        param.ShipFromAddresses.model_validate_params(arguments)
    send = AsyncMock()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(FbaAPI.ShipFromAddresses(SimpleNamespace(_request_with_sign=send), **arguments))
    send.assert_not_awaited()


@pytest.mark.parametrize("field", MAPPING)
@pytest.mark.parametrize("boundary", ["missing", "null"])
def test_existing_fields_required_synthetic(field: str, boundary: str) -> None:
    raw = response()
    if boundary == "missing":
        raw["data"][0].pop(MAPPING[field])
    else:
        raw["data"][0][MAPPING[field]] = None
    with pytest.raises(ValidationError):
        schema.ShipFromAddresses.model_validate(raw)


def test_full_mapping_and_unknown_field_guard_synthetic() -> None:
    raw = response()
    result = validate_response(raw, schema.ShipFromAddresses)
    assert result.model_dump()["data"] == [{name: raw["data"][0][wire] for name, wire in MAPPING.items()}]
    assert result.response_count == result.total_count == 1
    raw["data"][0]["synthetic_unknown"] = "synthetic"
    with pytest.raises(ContractError):
        validate_response(raw, schema.ShipFromAddresses)


def test_actual_signed_method_route_body_synthetic(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = []
    body = {"sid": [42], "search_field": "sender_name", "search_value": "Synthetic", "offset": 0, "length": 2}
    payload = json.dumps(response()).encode()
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
        async with API("0" * 16, "synthetic-only-secret") as client:
            client._state.access_token = "synthetic-only-token"
            result = await client.fba.ShipFromAddresses(sids=42, search_field="sender_name", search_value="Synthetic", offset=0, length=2)
            assert len(captured) == 1 and result.response_count == 1
            method, url, kwargs = captured[0]
            assert (method, url, kwargs["json"]) == ("POST", URL, body)
            public = {"app_key": "0" * 16, "access_token": "synthetic-only-token", "timestamp": 987654321}
            assert kwargs["params"] == {
                "app_key": public["app_key"],
                "timestamp": public["timestamp"],
                "sign": utils.generate_sign({**public, **body}, AES.new(b"0" * 16, AES.MODE_ECB)),
            }
            assert "access_token" not in kwargs["params"]
            assert [
                value for key, value in kwargs["headers"].items()
                if key.lower() == "authorization"
            ] == ["Bearer synthetic-only-token"]
            assert route.SHIP_FROM_ADDRESSES == URL

    asyncio.run(run())
