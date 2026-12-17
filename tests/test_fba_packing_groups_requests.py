"""PackingGroups keeps basic normalization and delegates identity matching to the server."""

from __future__ import annotations

from collections.abc import AsyncIterator
import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from aiohttp import ClientSession
import pytest
from pydantic import ValidationError

from lingxingapi import API, errors
from lingxingapi.fba import param, route, schema
from lingxingapi.fba.api import FbaAPI

PLAN = "wf00000000-0000-0000-0000-000000000001"


@pytest.mark.parametrize("sid", [0, 10001, "10001", 10001.0])
@pytest.mark.parametrize("plan", [PLAN, "not-a-plan-id", "  x  "])
def test_basic_normalization_forwards_nonempty_ids_and_shop_zero(
    sid: bool | float | int | str,
    plan: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = {"sid": sid, "inbound_plan_id": plan}
    before = deepcopy(original)
    payload = {"code": 0, "data": {"marker": "synthetic"}}
    parsed = object()
    parser = Mock(return_value=parsed)
    monkeypatch.setattr(schema.PackingGroups, "model_validate", parser)
    signed = AsyncMock(return_value=payload)
    result = asyncio.run(FbaAPI.PackingGroups(SimpleNamespace(_request_with_sign=signed), **original))
    assert result is parsed and original == before
    signed.assert_awaited_once_with("POST", route.PACKING_GROUPS, body={"inboundPlanId": plan.strip(), "sid": int(sid)})
    parser.assert_called_once_with(payload)


@pytest.mark.parametrize("changes", [{"sid": False}, {"sid": True}, {"sid": -1}, {"sid": None}, {"sid": 1.5}, {"sid": []},
                                      {"inbound_plan_id": None}, {"inbound_plan_id": ""},
                                      {"inbound_plan_id": "  "}, {"inbound_plan_id": 123}, {"inbound_plan_id": []}])
def test_basic_format_errors_raise_before_the_http_request(
    changes: dict[str, float | int | list[object] | str | None],
) -> None:
    signed = AsyncMock()
    with pytest.raises(errors.InvalidParametersError) as caught:
        asyncio.run(FbaAPI.PackingGroups(SimpleNamespace(_request_with_sign=signed), **{"sid": 10001, "inbound_plan_id": PLAN, **changes}))
    assert isinstance(caught.value.__cause__, ValidationError)
    signed.assert_not_awaited()


@pytest.mark.parametrize("code,message,error_type", [(400, "STA任务编号不能为空", errors.InvalidApiUrlError)])
def test_server_business_errors_keep_existing_sdk_mapping_and_do_not_retry(
    monkeypatch: pytest.MonkeyPatch,
    code: int,
    message: str,
    error_type: type[BaseException],
) -> None:
    # Synthetic replay of real observed error envelopes, with invented request metadata.
    payload = json.dumps({"code": code, "message": message, "errorDetails": None, "data": None,
                          "requestId": "synthetic-request", "responseTime": "2001-01-01T00:00:00"}).encode()
    calls = []
    @asynccontextmanager
    async def request(
        session: ClientSession,
        method: str,
        url: str,
        **options: object,
    ) -> AsyncIterator[SimpleNamespace]:
        calls.append((method, url, options))
        yield SimpleNamespace(status=200, reason="synthetic", read=AsyncMock(return_value=payload))
    parser = Mock(side_effect=AssertionError("An error envelope cannot be a successful detail"))
    monkeypatch.setattr(ClientSession, "request", request)
    monkeypatch.setattr(schema.PackingGroups, "model_validate", parser)
    async def run() -> None:
        async with API("0"*16, "synthetic-secret") as client:
            client._state.access_token = "synthetic-token"
            with pytest.raises(error_type) as caught:
                await client.fba.PackingGroups(0, "not-a-plan-id")
            assert message in str(caught.value) and f"错误代码: {code}" in str(caught.value)
    asyncio.run(run())
    assert len(calls) == 1 and calls[0][:2] == ("POST", route.PACKING_GROUPS)
    assert calls[0][2]["json"] == {"inboundPlanId": "not-a-plan-id", "sid": 0}
    assert calls[0][2]["headers"] == {"Authorization": "Bearer synthetic-token"}
    assert "access_token" not in calls[0][2]["params"]
    parser.assert_not_called()


def test_shared_identifier_parameter_documentation_preserves_its_basic_contract() -> None:
    for field in param.StaID.model_fields.values():
        assert field.description and "\n" not in field.description
        assert type(field.examples) is list and len(field.examples) == 1
    value = {name: field.examples[0] for name, field in param.StaID.model_fields.items()}
    assert param.StaID.model_validate_params(value) == {"sid": value["sid"], "inboundPlanId": value["inbound_plan_id"]}
    properties = param.StaID.model_json_schema()["properties"]
    assert properties["sid"]["minimum"] == 0
    assert properties["inboundPlanId"]["minLength"] == 1
    assert "pattern" not in properties["inboundPlanId"] and "maxLength" not in properties["inboundPlanId"]


def test_server_success_empty_is_preserved_for_an_unproven_identity(monkeypatch: pytest.MonkeyPatch) -> None:
    payload=json.dumps({'code':0,'message':'操作成功','errorDetails':None,
                        'requestId':'synthetic-request','responseTime':'2001-01-01T00:00:00',
                        'data':{'inboundPlanId':'not-a-plan-id','packingGroupList':[]}}).encode()
    calls=[]
    @asynccontextmanager
    async def request(
        session: ClientSession,
        method: str,
        url: str,
        **options: object,
    ) -> AsyncIterator[SimpleNamespace]:
        calls.append(options['json'])
        yield SimpleNamespace(status=200,reason='synthetic',read=AsyncMock(return_value=payload))
    monkeypatch.setattr(ClientSession,'request',request)
    async def run() -> None:
        async with API('0'*16,'synthetic-secret') as client:
            client._state.access_token='synthetic-token'
            result=await client.fba.PackingGroups(0,'not-a-plan-id')
            assert result.data==[] and result.response_count==result.total_count==0
    asyncio.run(run())
    assert calls==[{'sid':0,'inboundPlanId':'not-a-plan-id'}]
