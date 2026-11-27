"""ShipmentDetails query modes; all request inputs and HTTP replies are synthetic."""
from __future__ import annotations

from collections.abc import AsyncIterator
from typing import NoReturn
import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
import inspect
import json
import socket
from types import SimpleNamespace
from unittest.mock import AsyncMock

from aiohttp import ClientSession
import pytest
from pydantic import ValidationError

from lingxingapi import API, errors
from lingxingapi.fba import param, schema
from lingxingapi.fba.api import FbaAPI

URL = "/amzStaServer/openapi/inbound-shipment/shipmentDetailList"
ORIGINAL = {"sid": 10001, "inbound_plan_id": "wf-synthetic", "shipment_ids": ["sh-synthetic"]}
BODY = {"sid": 10001, "inboundPlanId": "wf-synthetic", "shipmentIds": ["sh-synthetic"]}


@pytest.fixture(autouse=True)
def no_external_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def blocked(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError("Offline request test attempted an external connection")
    monkeypatch.setattr(socket, "getaddrinfo", blocked)
    monkeypatch.setattr(socket.socket, "connect", blocked)


@pytest.mark.parametrize("values,expected", [
    (ORIGINAL, BODY),
    ({**ORIGINAL, "shipment_confirmation_id": None}, BODY),
    ({"sid": 0, "inbound_plan_id": " wf-synthetic ", "shipment_ids": " sh-synthetic "},
     {**BODY, "sid": 0}),
    ({**ORIGINAL, "shipment_ids": (" sh-one ", "sh-two", "sh-one")},
     {**BODY, "shipmentIds": ["sh-one", "sh-two", "sh-one"]}),
    ({**ORIGINAL, "shipment_ids": []}, {**BODY, "shipmentIds": []}),
    ({**ORIGINAL, "shipment_ids": ()}, {**BODY, "shipmentIds": []}),
    ({"sid": 10001, "shipment_confirmation_id": "FBA-SYNTHETIC"},
     {"sid": 10001, "shipmentConfirmationId": "FBA-SYNTHETIC"}),
    ({"sid": "0", "inbound_plan_id": None, "shipment_ids": None,
      "shipment_confirmation_id": " FBA-SYNTHETIC "},
     {"sid": 0, "shipmentConfirmationId": "FBA-SYNTHETIC"}),
])
def test_public_api_exact_method_literal_route_body_and_no_input_mutation(
    values: dict[str, int | list[str] | str | tuple[str, ...] | None],
    expected: dict[str, int | list[str] | str],
) -> None:
    before = deepcopy(values)
    sent = []

    class Sent(Exception):
        pass

    async def send(method: str, url: str, **kwargs: object) -> NoReturn:
        sent.append((method, url, kwargs))
        raise Sent

    with pytest.raises(Sent):
        asyncio.run(FbaAPI.ShipmentDetails(SimpleNamespace(_request_with_sign=send), **values))
    assert sent == [("POST", URL, {"body": expected})]
    assert param.ShipmentDetails.model_validate_params(values) == expected
    assert values == before


@pytest.mark.parametrize("arguments", [
    {"sid": 10001},
    {"sid": 10001, "inbound_plan_id": "wf-synthetic"},
    {"sid": 10001, "shipment_ids": ["sh-synthetic"]},
    {"sid": 10001, "inbound_plan_id": None, "shipment_ids": None},
    {"sid": 10001, "shipment_confirmation_id": None},
    {**ORIGINAL, "inbound_plan_id": None},
    {**ORIGINAL, "shipment_ids": None},
    {**ORIGINAL, "inbound_plan_id": ""},
    {**ORIGINAL, "inbound_plan_id": " "},
    {**ORIGINAL, "shipment_ids": ""},
    {**ORIGINAL, "shipment_ids": [""]},
    {**ORIGINAL, "shipment_ids": [1]},
    {**ORIGINAL, "shipment_ids": {"sh-synthetic"}},
    {**ORIGINAL, "sid": -1},
    {**ORIGINAL, "sid": None},
    {"sid": 10001, "shipment_confirmation_id": ""},
    {"sid": 10001, "shipment_confirmation_id": " "},
    {"sid": 10001, "shipment_confirmation_id": ["FBA-SYNTHETIC"]},
    {"sid": 10001, "shipment_confirmation_id": 123},
    {"sid": -1, "shipment_confirmation_id": "FBA-SYNTHETIC"},
    {**ORIGINAL, "shipment_confirmation_id": "FBA-SYNTHETIC"},
    {"sid": 10001, "inbound_plan_id": "wf-synthetic", "shipment_confirmation_id": "FBA-SYNTHETIC"},
    {"sid": 10001, "shipment_ids": ["sh-synthetic"], "shipment_confirmation_id": "FBA-SYNTHETIC"},
    {"sid": 10001, "shipment_ids": [], "shipment_confirmation_id": "FBA-SYNTHETIC"},
])
def test_invalid_or_mixed_identifiers_rejected_before_transport(
    arguments: dict[str, int | list[int | str] | set[str] | str | None],
) -> None:
    send = AsyncMock(side_effect=AssertionError("Invalid query must not be sent"))
    before = deepcopy(arguments)
    with pytest.raises(ValidationError):
        param.ShipmentDetails.model_validate_params(arguments)
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(FbaAPI.ShipmentDetails(SimpleNamespace(_request_with_sign=send), **arguments))
    send.assert_not_awaited()
    assert arguments == before


@pytest.mark.parametrize("values,expected", [
    ({"sid": 0, "inboundPlanId": " wf-synthetic ", "shipmentIds": [" sh-synthetic "]},
     {**BODY, "sid": 0}),
    ({"sid": 0, "shipmentConfirmationId": " FBA-SYNTHETIC ", "inboundPlanId": None, "shipmentIds": None},
     {"sid": 0, "shipmentConfirmationId": "FBA-SYNTHETIC"}),
])
def test_wire_aliases_retain_none_omission_and_zero(
    values: dict[str, int | list[str] | str | None],
    expected: dict[str, int | list[str] | str],
) -> None:
    assert param.ShipmentDetails.model_validate_params(values) == expected


def test_old_positional_call_and_shared_sta_id_remain_compatible() -> None:
    send = AsyncMock(return_value={"code": 0, "message": "synthetic", "errorDetails": None,
                                  "requestId": "synthetic-request", "responseTime": "2026-10-20T12:00:00",
                                  "data": {"inboundPlanId": "wf-synthetic", "shipmentList": []}})
    result = asyncio.run(FbaAPI.ShipmentDetails(SimpleNamespace(_request_with_sign=send), 10001, "wf-synthetic", "sh-synthetic"))
    send.assert_awaited_once_with("POST", URL, body=BODY)
    assert type(result) is schema.ShipmentDetails and result.data == []
    assert param.StaID.model_fields["inbound_plan_id"].is_required()
    assert inspect.signature(FbaAPI.ShipmentDetails).parameters["sid"].default is inspect.Parameter.empty


@pytest.mark.parametrize("mode", ["original", "confirmation"])
def test_actual_sdk_signed_post_uses_expected_body_and_parses_reply(
    monkeypatch: pytest.MonkeyPatch,
    mode: str,
) -> None:
    captured = []
    payload = json.dumps({"code": 0, "message": "synthetic", "errorDetails": None,
                          "requestId": "synthetic-request", "responseTime": "2026-10-20T12:00:00",
                          "data": {"inboundPlanId": "wf-synthetic", "shipmentList": []}}).encode()

    @asynccontextmanager
    async def request(
        session: ClientSession,
        method: str,
        url: str,
        **kwargs: object,
    ) -> AsyncIterator[SimpleNamespace]:
        captured.append((method, url, kwargs))
        yield SimpleNamespace(status=200, reason="synthetic", read=AsyncMock(return_value=payload))

    monkeypatch.setattr(ClientSession, "request", request)
    values = ORIGINAL if mode == "original" else {"sid": 10001, "shipment_confirmation_id": "FBA-SYNTHETIC"}
    expected = BODY if mode == "original" else {"sid": 10001, "shipmentConfirmationId": "FBA-SYNTHETIC"}

    async def run() -> None:
        async with API("0" * 16, "synthetic-shipment-details-secret") as client:
            client._state.access_token = "synthetic-token"
            result = await client.fba.ShipmentDetails(**values)
            assert type(result) is schema.ShipmentDetails and result.data == []

    asyncio.run(run())
    assert len(captured) == 1
    method, url, kwargs = captured[0]
    assert (method, url) == ("POST", URL)
    assert kwargs["json"] == expected
    assert {"app_key", "timestamp", "sign"} <= kwargs["params"].keys()
    assert "access_token" not in kwargs["params"]
    assert kwargs["headers"].getall("Authorization") == ["Bearer synthetic-token"]
