"""PlacementOptionBoxes parameters and full offline signed HTTP boundary."""

from __future__ import annotations

from collections.abc import AsyncIterator
import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
import inspect
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from aiohttp import ClientSession
import pytest
from pydantic import ValidationError

from lingxingapi import API, errors
from lingxingapi.fba import param, route, schema
from lingxingapi.fba.api import FbaAPI
from placement_option_boxes_helpers import response

PLAN = "wf00000000-0000-0000-0000-000000000001"
URL = "/amzStaServer/openapi/inbound-packing/getInboundPackingBoxInfo"


@pytest.mark.parametrize("values", [
    {"sid": 10001, "inbound_plan_id": f"  {PLAN}  "},
    {"sid": 10001, "inboundPlanId": f"  {PLAN}  "},
])
def test_shared_identifier_name_and_alias_keep_existing_normalization(values: dict[str, int | str]) -> None:
    before = deepcopy(values)
    result = param.StaID.model_validate_params(values)
    assert result == {"sid": 10001, "inboundPlanId": PLAN}
    assert list(result) == ["inboundPlanId", "sid"] and values == before


@pytest.mark.parametrize("sid", [0, 10001, "10001", 10001.0])
@pytest.mark.parametrize("plan", [PLAN, "synthetic-only-nonempty-id", "  x  "])
def test_existing_valid_conversions_and_shop_zero_reach_one_exact_signed_post(
    monkeypatch: pytest.MonkeyPatch,
    sid: bool | float | int | str,
    plan: str,
) -> None:
    values = {"sid": sid, "inbound_plan_id": plan}
    before = deepcopy(values)
    payload, expected = response(), object()
    parser = Mock(return_value=expected)
    signed = AsyncMock(return_value=payload)
    monkeypatch.setattr(schema.PlacementOptionBoxes, "model_validate", parser)
    parsed = asyncio.run(FbaAPI.PlacementOptionBoxes(SimpleNamespace(_request_with_sign=signed), **values))
    assert parsed is expected and values == before
    signed.assert_awaited_once_with("POST", URL, body={"inboundPlanId": plan.strip(), "sid": int(sid)})
    parser.assert_called_once_with(payload)
    assert parser.call_args.args[0] is payload


def test_real_nested_schema_returns_separate_box_totals_product_quantities_and_cubic_units() -> None:
    raw = response()
    client = SimpleNamespace(_request_with_sign=AsyncMock(return_value=deepcopy(raw)))
    parsed = asyncio.run(FbaAPI.PlacementOptionBoxes(client, sid=0, inbound_plan_id=f"  {PLAN}  "))
    client._request_with_sign.assert_awaited_once_with("POST", URL, body={"inboundPlanId": PLAN, "sid": 0})
    assert route.PLACEMENT_OPTION_BOXES == URL
    assert type(parsed) is schema.PlacementOptionBoxes
    assert parsed.response_count == parsed.total_count == 1
    option = parsed.data[0]
    assert type(option) is schema.PlacementOptionWithBoxes
    shipment = option.shipments[0]
    assert type(shipment) is schema.PlacementOptionShipmentBoxes
    assert type(shipment.weight) is type(shipment.volume) is float
    assert shipment.weight == float(raw["data"]["placementOptionList"][0]["shipmentInformationList"][0]["weight"])
    assert shipment.volume_unit == "M³"
    assert len(shipment.boxes) == 5 and sum(box.box_qty for box in shipment.boxes) == 5
    assert all(type(box) is schema.PlacementOptionShipmentBox for box in shipment.boxes)
    assert all(type(item) is schema.PlacementOptionShipmentBoxItem for box in shipment.boxes for item in box.items)
    assert sum(item.item_qty for box in shipment.boxes for item in box.items) == 97


@pytest.mark.parametrize("changes", [
    {"sid": False}, {"sid": True}, {"sid": -1}, {"sid": None}, {"sid": 1.5}, {"sid": []}, {"sid": "synthetic-only-shop"},
    {"inbound_plan_id": None}, {"inbound_plan_id": ""}, {"inbound_plan_id": "  "},
    {"inbound_plan_id": 123}, {"inbound_plan_id": []},
])
def test_required_none_and_invalid_parameters_fail_before_any_transport(
    monkeypatch: pytest.MonkeyPatch,
    changes: dict[str, float | int | list[object] | str | None],
) -> None:
    values = {"sid": 10001, "inbound_plan_id": PLAN, **changes}
    before = deepcopy(values)
    signed, parser = AsyncMock(), Mock()
    monkeypatch.setattr(schema.PlacementOptionBoxes, "model_validate", parser)
    with pytest.raises(errors.InvalidParametersError) as caught:
        asyncio.run(FbaAPI.PlacementOptionBoxes(SimpleNamespace(_request_with_sign=signed), **values))
    assert isinstance(caught.value.__cause__, ValidationError)
    assert URL in str(caught.value) and "数据信息" in str(caught.value)
    assert values == before
    signed.assert_not_awaited()
    parser.assert_not_called()


def test_actual_http_boundary_keeps_method_route_complete_body_and_shop_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = json.dumps(response()).encode("utf-8")
    calls = []

    @asynccontextmanager
    async def request(
        session: ClientSession,
        method: str,
        url: str,
        **options: object,
    ) -> AsyncIterator[SimpleNamespace]:
        calls.append((method, url, options))
        yield SimpleNamespace(status=200, reason="synthetic-only", read=AsyncMock(return_value=payload))

    monkeypatch.setattr(ClientSession, "request", request)

    async def run() -> schema.PlacementOptionBoxes:
        async with API("0" * 16, "synthetic-only-secret") as client:
            client._state.access_token = "synthetic-only-token"
            return await client.fba.PlacementOptionBoxes(0, f"  {PLAN}  ")

    result = asyncio.run(run())
    assert type(result) is schema.PlacementOptionBoxes
    assert len(calls) == 1 and calls[0][:2] == ("POST", URL)
    assert calls[0][2]["json"] == {"inboundPlanId": PLAN, "sid": 0}
    assert calls[0][2]["headers"] == {"Authorization": "Bearer synthetic-only-token"}
    assert "access_token" not in calls[0][2]["params"]
    assert all(value is not None for value in calls[0][2]["json"].values())


@pytest.mark.parametrize("code,error_type", [(-1, errors.UnknownRequestError), (400, errors.InvalidApiUrlError), (100, errors.InternalServerError)])
def test_business_error_envelopes_keep_context_use_one_post_and_never_enter_success_schema(
    monkeypatch: pytest.MonkeyPatch,
    code: int,
    error_type: type[BaseException],
) -> None:
    message = "synthetic-only-business-rejection"
    payload = json.dumps({
        "code": code, "message": message, "errorDetails": None, "data": None,
        "requestId": "synthetic-only-request", "responseTime": "2001-05-07T12:35:00",
    }).encode("utf-8")
    calls = []

    @asynccontextmanager
    async def request(
        session: ClientSession,
        method: str,
        url: str,
        **options: object,
    ) -> AsyncIterator[SimpleNamespace]:
        calls.append((method, url, options))
        yield SimpleNamespace(status=200, reason="synthetic-only", read=AsyncMock(return_value=payload))

    parser = Mock(side_effect=AssertionError("Error responses cannot use the success schema"))
    monkeypatch.setattr(ClientSession, "request", request)
    monkeypatch.setattr(schema.PlacementOptionBoxes, "model_validate", parser)

    async def run() -> None:
        async with API("0" * 16, "synthetic-only-secret") as client:
            client._state.access_token = "synthetic-only-token"
            with pytest.raises(error_type) as caught:
                await client.fba.PlacementOptionBoxes(0, "synthetic-only-nonempty-id")
            detail = str(caught.value)
            assert URL in detail and message in detail and f"错误代码: {code}" in detail
            assert "synthetic-only-request" in detail and "2001-05-07T12:35:00" in detail

    asyncio.run(run())
    assert len(calls) == 1 and calls[0][:2] == ("POST", URL)
    assert calls[0][2]["json"] == {"inboundPlanId": "synthetic-only-nonempty-id", "sid": 0}
    parser.assert_not_called()


def test_transport_errors_propagate_unchanged_without_retry_or_success_parse(monkeypatch: pytest.MonkeyPatch) -> None:
    failure = errors.InternetConnectionError("synthetic-only-transport-error", url=URL)
    signed, parser = AsyncMock(side_effect=failure), Mock()
    monkeypatch.setattr(schema.PlacementOptionBoxes, "model_validate", parser)
    with pytest.raises(errors.InternetConnectionError) as caught:
        asyncio.run(FbaAPI.PlacementOptionBoxes(SimpleNamespace(_request_with_sign=signed), sid=10001, inbound_plan_id=PLAN))
    assert caught.value is failure
    signed.assert_awaited_once_with("POST", URL, body={"inboundPlanId": PLAN, "sid": 10001})
    parser.assert_not_called()


def test_shared_constraints_and_required_signature_keep_no_optional_none_or_pagination() -> None:
    properties = param.StaID.model_json_schema()["properties"]
    assert properties["sid"]["minimum"] == 0
    assert properties["inboundPlanId"]["minLength"] == 1
    assert "pattern" not in properties["inboundPlanId"] and "maxLength" not in properties["inboundPlanId"]
    signature = inspect.signature(FbaAPI.PlacementOptionBoxes)
    assert list(signature.parameters) == ["self", "sid", "inbound_plan_id"]
    assert all(signature.parameters[key].default is inspect.Parameter.empty for key in ("sid", "inbound_plan_id"))
    assert param.StaID.model_json_schema()["required"] == ["sid", "inboundPlanId"]
