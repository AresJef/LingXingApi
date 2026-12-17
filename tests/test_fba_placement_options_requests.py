"""PlacementOptions signed request boundary and unchanged shared StaID semantics."""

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
from placement_options_helpers import response

PLAN = "wf00000000-0000-0000-0000-000000000001"


@pytest.mark.parametrize("values", [
    {"sid": 10001, "inbound_plan_id": f"  {PLAN}  "},
    {"sid": 10001, "inboundPlanId": f"  {PLAN}  "},
])
def test_shared_identifier_field_name_and_alias_keep_existing_normalization(values: dict[str, int | str]) -> None:
    before = deepcopy(values)
    actual = param.StaID.model_validate_params(values)
    assert actual == {"sid": 10001, "inboundPlanId": PLAN}
    assert list(actual) == ["inboundPlanId", "sid"]
    assert values == before


@pytest.mark.parametrize("sid", [0, 10001, "10001", 10001.0])
@pytest.mark.parametrize("plan", [PLAN, "not-a-plan-id", "  x  "])
def test_nonempty_identifiers_and_shop_zero_only_normalize_before_the_signed_post(
    monkeypatch: pytest.MonkeyPatch,
    sid: bool | float | int | str,
    plan: str,
) -> None:
    original = {"sid": sid, "inbound_plan_id": plan}
    before = deepcopy(original)
    payload = response()
    parsed = object()
    parser = Mock(return_value=parsed)
    monkeypatch.setattr(schema.PlacementOptions, "model_validate", parser)
    signed = AsyncMock(return_value=payload)
    result = asyncio.run(FbaAPI.PlacementOptions(SimpleNamespace(_request_with_sign=signed), **original))
    assert result is parsed and original == before
    signed.assert_awaited_once_with(
        "POST", route.PLACEMENT_OPTIONS,
        body={"inboundPlanId": plan.strip(), "sid": int(sid)},
    )
    parser.assert_called_once_with(payload)
    assert parser.call_args.args[0] is payload


def test_real_nested_schema_and_float_amounts_are_returned_by_the_existing_api() -> None:
    signed = AsyncMock(return_value=response())
    result = asyncio.run(FbaAPI.PlacementOptions(
        SimpleNamespace(_request_with_sign=signed), sid=10001, inbound_plan_id=f"  {PLAN}  ",
    ))
    signed.assert_awaited_once_with(
        "POST", "/amzStaServer/openapi/inbound-shipment/shipmentPreView",
        body={"inboundPlanId": PLAN, "sid": 10001},
    )
    assert route.PLACEMENT_OPTIONS == "/amzStaServer/openapi/inbound-shipment/shipmentPreView"
    assert type(result) is schema.PlacementOptions
    assert result.response_count == result.total_count == 1
    option = result.data[0]
    assert type(option) is schema.PlacementOption
    assert type(option.total_fee) is type(option.fees[0].amount) is float
    assert option.total_fee == option.fees[0].amount == 0.0
    assert type(option.expiration.offset.rules) is schema.PlacementOptionExpirationOffsetRules
    assert option.expiration.offset.rules.transitions == option.expiration.offset.rules.transition_rules == []
    shipment = option.shipments[0]
    assert type(shipment) is schema.PlacementOptionShipment
    assert type(shipment.ship_to_address) is schema.PlacementOptionShipmentAddress
    assert shipment.ship_to_address.address_line2 == shipment.inbound_region == ""
    assert all(type(item) is schema.PlacementOptionItem for item in shipment.items)
    assert [item.item_qty for item in shipment.items] == [1, 2, 3]


@pytest.mark.parametrize("changes", [
    {"sid": False}, {"sid": True}, {"sid": -1}, {"sid": None}, {"sid": 1.5}, {"sid": []}, {"sid": "synthetic-only-shop"},
    {"inbound_plan_id": None}, {"inbound_plan_id": ""}, {"inbound_plan_id": "  "},
    {"inbound_plan_id": 123}, {"inbound_plan_id": []},
])
def test_invalid_basic_parameters_fail_before_transport_with_original_context(
    changes: dict[str, float | int | list[object] | str | None],
) -> None:
    original = {"sid": 10001, "inbound_plan_id": PLAN, **changes}
    before = deepcopy(original)
    signed = AsyncMock()
    with pytest.raises(errors.InvalidParametersError) as caught:
        asyncio.run(FbaAPI.PlacementOptions(SimpleNamespace(_request_with_sign=signed), **original))
    assert isinstance(caught.value.__cause__, ValidationError)
    assert route.PLACEMENT_OPTIONS in str(caught.value)
    assert "数据信息" in str(caught.value)
    issue = caught.value.__cause__.errors()[0]
    assert issue["loc"] == tuple(changes)
    assert repr(issue["loc"]) in str(caught.value)
    assert issue["type"] in str(caught.value)
    assert PLAN not in str(caught.value)
    assert "synthetic-only-shop" not in str(caught.value)
    assert original == before
    signed.assert_not_awaited()


@pytest.mark.parametrize("code,message,error_type", [
    (-1, "查询不到sta任务，请检查一下inboundPlanId和sid信息", errors.UnknownRequestError),
    (-1, "找不到对应授权的亚马逊店铺", errors.UnknownRequestError),
    (400, "synthetic-only-invalid-parameter-response", errors.InvalidApiUrlError),
])
def test_business_errors_keep_sdk_mapping_route_body_and_code_without_retry(
    monkeypatch: pytest.MonkeyPatch,
    code: int,
    message: str,
    error_type: type[BaseException],
) -> None:
    # Messages for code -1 reflect observed shapes; every identity is invented.
    payload = json.dumps({
        "code": code, "message": message, "errorDetails": None, "data": None,
        "requestId": "synthetic-only-request", "responseTime": "2001-05-07T12:35:00",
    }).encode()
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

    parser = Mock(side_effect=AssertionError("Error envelopes cannot enter the success schema"))
    monkeypatch.setattr(ClientSession, "request", request)
    monkeypatch.setattr(schema.PlacementOptions, "model_validate", parser)

    async def run() -> None:
        async with API("0" * 16, "synthetic-only-secret") as client:
            client._state.access_token = "synthetic-only-token"
            with pytest.raises(error_type) as caught:
                await client.fba.PlacementOptions(0, "not-a-plan-id")
            text = str(caught.value)
            assert message in text and f"错误代码: {code}" in text
            assert route.PLACEMENT_OPTIONS in text
            assert "requestId" in text and "synthetic-only-request" in text
            assert "responseTime" in text and "2001-05-07T12:35:00" in text

    asyncio.run(run())
    assert len(calls) == 1 and calls[0][:2] == ("POST", route.PLACEMENT_OPTIONS)
    assert calls[0][2]["json"] == {"inboundPlanId": "not-a-plan-id", "sid": 0}
    assert calls[0][2]["headers"] == {"Authorization": "Bearer synthetic-only-token"}
    assert "access_token" not in calls[0][2]["params"]
    parser.assert_not_called()


def test_transport_exceptions_propagate_with_the_same_context_and_no_success_parse(monkeypatch: pytest.MonkeyPatch) -> None:
    failure = errors.InternetConnectionError("synthetic-only-transport-error", url=route.PLACEMENT_OPTIONS)
    signed = AsyncMock(side_effect=failure)
    parser = Mock()
    monkeypatch.setattr(schema.PlacementOptions, "model_validate", parser)
    with pytest.raises(errors.InternetConnectionError) as caught:
        asyncio.run(FbaAPI.PlacementOptions(
            SimpleNamespace(_request_with_sign=signed), sid=10001, inbound_plan_id=PLAN,
        ))
    assert caught.value is failure
    signed.assert_awaited_once_with(
        "POST", route.PLACEMENT_OPTIONS, body={"inboundPlanId": PLAN, "sid": 10001},
    )
    parser.assert_not_called()


def test_shared_identifiers_keep_basic_constraints_and_the_api_has_no_pagination() -> None:
    properties = param.StaID.model_json_schema()["properties"]
    assert properties["sid"]["minimum"] == 0
    assert properties["inboundPlanId"]["minLength"] == 1
    assert "pattern" not in properties["inboundPlanId"]
    assert "maxLength" not in properties["inboundPlanId"]
    assert list(inspect.signature(FbaAPI.PlacementOptions).parameters) == ["self", "sid", "inbound_plan_id"]
    for field in param.StaID.model_fields.values():
        assert field.description and "\n" not in field.description
        assert type(field.examples) is list and len(field.examples) == 1
