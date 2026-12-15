"""Synthetic offline checks only; these addresses are not observations from Lingxing."""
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
from response_contract import validate_response

URL = "/basicOpen/openapi/fbaShipment/shoppingAddress"
MAPPING = {"ship_to_country": "country", "ship_to_province_code": "state", "ship_to_city": "city",
           "ship_to_address": "address", "ship_to_postal_code": "postcode", "ship_to_name": "receiver_name"}
INVALID = (None, -1, "", 1.5, {}, [], "synthetic-invalid")


def response() -> dict[str, object]:
    return {"code": 0, "message": "synthetic", "error_details": [], "request_id": "synthetic",
            "response_time": "2001-01-01 00:00:00", "total": 0,
            "data": dict(zip(MAPPING, ("GB", "", "Synthetic Town", "1 Synthetic Way", "AA1 1AA", "Synthetic recipient")))}


@pytest.mark.parametrize("value,expected", [(0, 0), (42, 42), ("42", 42), (42.0, 42), (False, 0)])
def test_existing_parameter_conversions_synthetic(value: bool | float | int | str, expected: int) -> None:
    assert param.ShipmentDeliveryAddress.model_validate_params({"id": value}) == {"id": expected}


@pytest.mark.parametrize("value", INVALID)
def test_invalid_parameter_synthetic(
    value: dict[str, object] | float | int | list[object] | str | None,
) -> None:
    with pytest.raises(ValidationError):
        param.ShipmentDeliveryAddress.model_validate_params({"id": value})


def test_missing_id_rejected_synthetic() -> None:
    with pytest.raises(ValidationError):
        param.ShipmentDeliveryAddress.model_validate({})


@pytest.mark.parametrize("value", INVALID)
def test_invalid_sdk_call_does_not_send_synthetic(
    value: dict[str, object] | float | int | list[object] | str | None,
) -> None:
    send = AsyncMock()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(FbaAPI.ShipmentDeliveryAddress(SimpleNamespace(_request_with_sign=send), value))
    send.assert_not_awaited()


@pytest.mark.parametrize("field", MAPPING)
@pytest.mark.parametrize("boundary", ["missing", "null"])
def test_existing_six_strings_required_synthetic(field: str, boundary: str) -> None:
    raw = response()
    if boundary == "missing":
        raw["data"].pop(field)
    else:
        raw["data"][field] = None
    with pytest.raises(ValidationError):
        schema.ShipmentDeliveryAddressData.model_validate(raw)


def test_complete_mapping_and_strict_contract_synthetic() -> None:
    raw = response()
    original = deepcopy(raw)
    parsed = validate_response(raw, schema.ShipmentDeliveryAddressData)
    expected = {public: raw["data"][wire] for wire, public in MAPPING.items()}
    for mode in ("python", "json"):
        for alias in (False, True):
            assert parsed.model_dump(mode=mode, by_alias=alias)["data"] == expected
    assert raw == original and parsed.response_count == parsed.total_count == 1


def test_actual_signed_method_route_and_body_synthetic(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = []
    body = {"id": 42}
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
            parsed = await client.fba.ShipmentDeliveryAddress(42)
            assert len(captured) == 1 and parsed.response_count == parsed.total_count == 1
            method, url, kwargs = captured[0]
            assert (method, url, kwargs["json"]) == ("POST", URL, body)
            public = {"app_key": "0" * 16, "access_token": "synthetic-only-token", "timestamp": 987654321}
            assert kwargs["headers"] == {"Authorization": "Bearer synthetic-only-token"}
            assert "access_token" not in kwargs["params"]
            assert kwargs["params"] == {**{key: value for key, value in public.items() if key != "access_token"}, "sign": utils.generate_sign({**public, **body}, AES.new(b"0" * 16, AES.MODE_ECB))}
            assert route.SHIPMENT_DELIVERY_ADDRESS == URL

    asyncio.run(run())
