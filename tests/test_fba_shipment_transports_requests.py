"""Public method and actual signed HTTP boundary, with entirely synthetic inputs."""

from __future__ import annotations

from collections.abc import AsyncIterator
import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
import inspect
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

from aiohttp import ClientSession
import pytest
from pydantic import ValidationError

from lingxingapi import API, errors, utils
from lingxingapi.fba import param, schema
from lingxingapi.fba.api import FbaAPI
from shipment_transports_helpers import synthetic_response

URL = "/amzStaServer/openapi/inbound-shipment/getTransportList"
VALUES = {"sid": 10001, "inbound_plan_id": "wf-synthetic", "shipment_id": "sh-synthetic"}
BODY = {"sid": 10001, "inboundPlanId": "wf-synthetic", "shipmentId": "sh-synthetic"}


@pytest.mark.parametrize("sid", [0, "0", False, True, 2.0])
def test_public_method_preserves_zero_and_existing_legal_parameter_conversions(sid: bool | float | int | str) -> None:
    values = {"sid": sid, "inbound_plan_id": " wf-synthetic ", "shipment_id": b" sh-synthetic "}
    before = deepcopy(values)
    expected = {**BODY, "sid": int(sid)}
    send = AsyncMock(return_value=synthetic_response())
    parsed = asyncio.run(FbaAPI.ShipmentTransports(SimpleNamespace(_request_with_sign=send), **values))
    send.assert_awaited_once_with("POST", URL, body=expected)
    assert type(parsed) is schema.ShipmentTransports and len(parsed.data) == 2
    assert param.ShipmentTransports.model_validate_params(values) == expected
    assert type(param.ShipmentTransports.model_validate_params(values)["sid"]) is int
    assert values == before


@pytest.mark.parametrize("key,value", [
    ("sid", None), ("sid", -1), ("sid", 1.5), ("sid", "synthetic"),
    *((name, value) for name in ("inbound_plan_id", "shipment_id")
      for value in (None, "", " ", 0, False, ["synthetic"], {"synthetic": "value"})),
])
def test_invalid_required_values_are_rejected_before_any_transport(key: str, value: object) -> None:
    values = {**VALUES, key: value}
    before = deepcopy(values)
    send = AsyncMock(side_effect=AssertionError("Invalid parameters reached transport"))
    with pytest.raises(ValidationError):
        param.ShipmentTransports.model_validate_params(values)
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(FbaAPI.ShipmentTransports(SimpleNamespace(_request_with_sign=send), **values))
    send.assert_not_awaited()
    assert values == before


@pytest.mark.parametrize("key", VALUES)
def test_missing_parameters_are_required_in_both_model_and_public_signature(key: str) -> None:
    values = {name: value for name, value in VALUES.items() if name != key}
    send = AsyncMock()
    with pytest.raises(ValidationError):
        param.ShipmentTransports.model_validate_params(values)
    with pytest.raises(TypeError):
        asyncio.run(FbaAPI.ShipmentTransports(SimpleNamespace(_request_with_sign=send), **values))
    send.assert_not_awaited()


def test_exact_three_positional_parameters_aliases_and_shared_sta_id_stay_compatible() -> None:
    signature = inspect.signature(FbaAPI.ShipmentTransports)
    assert list(signature.parameters) == ["self", *VALUES]
    for name in VALUES:
        parameter = signature.parameters[name]
        assert parameter.kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
        assert parameter.default is inspect.Parameter.empty
        assert param.ShipmentTransports.model_fields[name].is_required()
    assert param.ShipmentTransports.__mro__[:2] == (param.ShipmentTransports, param.StaID)
    assert param.ShipmentTransports.model_validate_params(BODY) == BODY
    send = AsyncMock(return_value=synthetic_response())
    result = asyncio.run(FbaAPI.ShipmentTransports(SimpleNamespace(_request_with_sign=send), *VALUES.values()))
    send.assert_awaited_once_with("POST", URL, body=BODY)
    assert type(result) is schema.ShipmentTransports


def test_actual_sdk_signed_post_preserves_body_signature_and_complete_response(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = []
    raw = synthetic_response()
    payload = json.dumps(raw).encode()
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
            result = await client.fba.ShipmentTransports(*VALUES.values())
            assert type(result) is schema.ShipmentTransports
            assert result.response_count == result.total_count == len(result.data) == 2
            assert [row.transport_alias for row in result.data] == ["synthetic-only-alias-1", "synthetic-only-alias-2"]
            assert len(captured) == 1
            method, url, kwargs = captured[0]
            assert (method, url, kwargs["json"]) == ("POST", URL, BODY)
            public = {"app_key": "0" * 16, "access_token": "synthetic-only-token", "timestamp": 987654321}
            expected_sign = utils.generate_sign({**public, **BODY}, client._app_cipher)
            assert kwargs["headers"] == {"Authorization": "Bearer synthetic-only-token"}
            assert "access_token" not in kwargs["params"]
            assert kwargs["params"] == {**{key: value for key, value in public.items() if key != "access_token"}, "sign": expected_sign}

    asyncio.run(run())


@pytest.mark.parametrize("failure,expected", [
    (asyncio.TimeoutError, errors.ApiTimeoutError),
    (asyncio.CancelledError, asyncio.CancelledError),
    (None, errors.InternalServerError),
])
def test_actual_sdk_timeout_cancellation_and_business_failure_make_one_attempt_without_retry(
    monkeypatch: pytest.MonkeyPatch,
    failure: type[BaseException] | None,
    expected: type[BaseException],
) -> None:
    captured = []
    connectivity = AsyncMock(return_value=True)
    monkeypatch.setattr(utils, "check_internet_tcp", connectivity)

    @asynccontextmanager
    async def request(
        session: ClientSession,
        method: str,
        url: str,
        **kwargs: object,
    ) -> AsyncIterator[SimpleNamespace]:
        captured.append((method, url, kwargs["json"]))
        if failure is not None:
            raise failure()
        payload = json.dumps({"code": 100, "message": "synthetic-only-refusal", "data": None}).encode()
        yield SimpleNamespace(status=200, reason="synthetic", read=AsyncMock(return_value=payload))

    monkeypatch.setattr(ClientSession, "request", request)

    async def run() -> None:
        async with API("0" * 16, "synthetic-only-secret") as client:
            client._state.access_token = "synthetic-only-token"
            with pytest.raises(expected):
                await client.fba.ShipmentTransports(*VALUES.values())

    asyncio.run(run())
    assert captured == [("POST", URL, BODY)]
    assert connectivity.await_count == (1 if failure is asyncio.TimeoutError else 0)
