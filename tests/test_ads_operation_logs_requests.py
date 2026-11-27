"""操作日志公开请求参数与SDK行为；不加载工具凭据或连接网络。"""

from __future__ import annotations

from collections.abc import AsyncIterator
import asyncio
from contextlib import asynccontextmanager
from datetime import date, datetime
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiohttp import ClientSession

from lingxingapi import API
from lingxingapi.ads import param, route, schema
from lingxingapi.ads.api import AdsAPI
from test_ads_operation_logs_contract import response


@pytest.mark.parametrize("kind", ["SP", "SB", "SD"])
@pytest.mark.parametrize(
    "target",
    [
        "campaigns",
        "adGroups",
        "productAds",
        "keywords",
        "negativeKeywords",
        "targets",
        "negativeTargets",
        "profiles",
    ],
)
def test_supported_aliases_and_date_types_are_serialized(kind: str, target: str) -> None:
    actual = param.AdsOperationLogs.model_validate_params(
        {
            "sid": 10105,
            "start_date": date(2026, 10, 1),
            "end_date": datetime(2026, 10, 16, 12, 34),
            "ad_type": kind,
            "operation_target": target,
            "log_source": "all",
        }
    )
    assert actual == {
        "sid": 10105,
        "start_date": "2026-10-01",
        "end_date": "2026-10-16",
        "sponsored_type": kind.lower(),
        "operate_type": target,
        "log_source": "all",
    }


@pytest.mark.parametrize("offset,length", [(None, None), (0, 0), (2, 4)])
def test_public_sdk_sends_v2_and_preserves_none_and_zero(offset: int | None, length: int | None) -> None:
    signed = AsyncMock(return_value=response())
    actual = asyncio.run(
        AdsAPI.AdsOperationLogs(
            SimpleNamespace(_request_with_sign=signed),
            sid=10105,
            start_date="2026-10-01",
            end_date="2026-10-16",
            ad_type="SP",
            operation_target="campaigns",
            offset=offset,
            length=length,
        )
    )
    body = {
        "sid": 10105,
        "start_date": "2026-10-01",
        "end_date": "2026-10-16",
        "sponsored_type": "sp",
        "operate_type": "campaigns",
        "log_source": "all",
    }
    if offset is not None:
        body["offset"] = offset
    if length is not None:
        body["length"] = length
    signed.assert_awaited_once_with(
        "POST", route.ADS_OPERATION_LOGS, body=body, headers={"X-API-VERSION": "2"}
    )
    assert type(actual) is schema.AdsOperationLogs


@pytest.mark.parametrize("offset", [None, 0, 2])
def test_explicit_cursor_and_offset_are_sent_together_and_response_is_preserved(offset: int | None) -> None:
    raw = response() | {"next_token": "synthetic-only-response-token"}
    signed = AsyncMock(return_value=raw)
    result = asyncio.run(AdsAPI.AdsOperationLogs(
        SimpleNamespace(_request_with_sign=signed), 10105, "2026-10-01", "2026-10-16",
        "SP", "campaigns", next_token="synthetic-only-request-token", offset=offset, length=4,
    ))
    sent = signed.await_args.kwargs["body"]
    assert sent["next_token"] == "synthetic-only-request-token"
    assert sent["length"] == 4
    assert ("offset" in sent) == (offset is not None)
    assert sent.get("offset") == offset
    assert signed.await_args.kwargs["headers"] == {"X-API-VERSION": "2"}
    assert result.next_token == "synthetic-only-response-token"


@pytest.mark.parametrize("cursor", ["", " ", 0, False, {}])
def test_invalid_cursor_is_rejected_before_request(cursor: object) -> None:
    from lingxingapi.errors import InvalidParametersError

    signed = AsyncMock()
    with pytest.raises(InvalidParametersError):
        asyncio.run(AdsAPI.AdsOperationLogs(
            SimpleNamespace(_request_with_sign=signed), 10105, "2026-10-01", "2026-10-16",
            "SP", "campaigns", next_token=cursor,
        ))
    signed.assert_not_awaited()


def test_public_method_passes_v2_to_http_transport_without_observer_injection(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []
    payload = json.dumps(response()).encode()

    @asynccontextmanager
    async def request(
        session: ClientSession,
        method: str,
        url: str,
        **kwargs: object,
    ) -> AsyncIterator[SimpleNamespace]:
        calls.append((method, url, kwargs))
        yield SimpleNamespace(
            status=200, reason="synthetic", read=AsyncMock(return_value=payload)
        )

    monkeypatch.setattr(ClientSession, "request", request)

    async def run() -> None:
        async with API("0" * 16, "fake-operation-log-secret") as client:
            client._state.access_token = "synthetic-token"
            result = await client.ads.AdsOperationLogs(
                sid=10105,
                start_date="2026-10-01",
                end_date="2026-10-16",
                ad_type="SP",
                operation_target="campaigns",
                offset=0,
                length=4,
            )
            assert type(result) is schema.AdsOperationLogs
            assert result.response_count == len(result.data) == len(response()["data"])

    asyncio.run(run())
    assert len(calls) == 1
    method, url, options = calls[0]
    assert (method, url) == ("POST", route.ADS_OPERATION_LOGS)
    assert options["headers"] == {
        "X-API-VERSION": "2", "Authorization": "Bearer synthetic-token"
    }
    assert options["json"]["offset"] == 0 and options["json"]["length"] == 4


def test_existing_calendar_month_and_parameter_acceptance_are_not_narrowed_to_thirty_days() -> None:
    body = param.AdsOperationLogs.model_validate_params(
        {
            "sid": "10105",
            "start_date": "2026-10-01",
            "end_date": "2026-11-01",
            "ad_type": "SP",
            "operation_target": "campaigns",
            "log_source": "all",
        }
    )
    assert body["start_date"] == "2026-10-01" and body["end_date"] == "2026-11-01"
    assert body["sid"] == 10105
