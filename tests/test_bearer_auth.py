"""Bearer business authentication at the real SDK/HTTP boundary, using synthetic data."""

from __future__ import annotations

from aiohttp.payload import Payload
from collections.abc import AsyncIterator
from collections.abc import Awaitable
from collections.abc import Callable
from collections.abc import Mapping, Sequence
from lingxingapi.base.api import _JSONValue, _Transport, parse_response_data
from lingxingapi.base.schema import Token as TokenResponse
from typing import NoReturn
import asyncio
import logging
import traceback
import pickle
import threading
import orjson
from collections import UserList, defaultdict, deque
from enum import Enum
from contextlib import asynccontextmanager
from copy import deepcopy
from inspect import isawaitable
from itertools import count
from json import dumps
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from aiohttp import ClientConnectionError, ClientSession
from Crypto.Cipher import AES
from multidict import CIMultiDict

from lingxingapi import API, RetryConfig, RetryRule, errors, utils
from lingxingapi.ads import route as ads_route
from lingxingapi.base import route
from lingxingapi.base.api import BaseAPI, _parse_token
from lingxingapi.basic import route as basic_route
from lingxingapi.product import route as product_route

APP_ID = "0" * 16
TOKEN = "synthetic-bearer-token-0"
NEXT_TOKEN = "synthetic-bearer-token-1"
BUSINESS_URL = route.Route("/synthetic/business", readonly=True)
RULE = RetryRule(max_retries=3, wait_seconds=0)
RETRY = RetryConfig(timeout=RULE, connection=RULE, rate_limit=RULE, server_error=RULE)
SUCCESS = {"code": 0, "data": []}


def make_api(retry: RetryConfig | None = None) -> API:
    api = API(APP_ID, "synthetic-bearer-secret", retry=retry)
    api._state.access_token = TOKEN
    api._state.refresh_token = "synthetic-bearer-refresh"
    return api


def capture_transport(
    monkeypatch: pytest.MonkeyPatch,
    reply: Callable[[dict[str, object]], _JSONValue | BaseException | Awaitable[_JSONValue | BaseException]],
) -> list[dict[str, object]]:
    """Intercept only ClientSession.request; all SDK preparation remains real."""
    sends = []

    @asynccontextmanager
    async def request(
        session: ClientSession,
        method: str,
        url: str,
        *,
        params: dict[str, object] | None=None,
        json: dict[str, object] | None=None,
        headers: Mapping[str, str] | None=None,
        data: Payload | None=None,
        **options: object,
    ) -> AsyncIterator[SimpleNamespace]:
        assert options["allow_redirects"] is False
        send = {
            "method": method,
            "url": url,
            "query": deepcopy(params),
            "body": deepcopy(json),
            "headers": CIMultiDict(headers or {}),
            "header_object": headers,
            "session_headers": CIMultiDict(session.headers),
            "options": options,
        }
        if data is not None:
            from email.parser import BytesParser
            from email.policy import default

            chunks = []

            class Writer:
                async def write(self, chunk: bytes) -> None:
                    chunks.append(chunk)

            await data.write(Writer())
            wire = b"".join(chunks)
            message = BytesParser(policy=default).parsebytes(
                ("Content-Type: " + headers["Content-Type"] + "\r\n\r\n").encode() + wire
            )
            assert message.is_multipart()
            send["form"] = {
                part.get_param("name", header="content-disposition"): part.get_payload(decode=True).decode()
                for part in message.iter_parts()
            }
            send["multipart_payload"] = data
        sends.append(send)
        result = reply(send)
        if isawaitable(result):
            result = await result
        if isinstance(result, BaseException):
            raise result
        yield SimpleNamespace(
            status=result if isinstance(result, int) else 200,
            reason="synthetic",
            read=AsyncMock(return_value=result if isinstance(result, bytes) else dumps(result).encode()),
        )

    monkeypatch.setattr(ClientSession, "request", request)
    return sends


async def send_business(
    api: API,
    method: str="POST",
    *,
    params: dict[str, object] | None=None,
    body: dict[str, object] | None=None,
    headers: Mapping[str, str] | None=None,
) -> dict[str, object]:
    async with api:
        return await api.basic._request_with_sign(
            method,
            BUSINESS_URL,
            params=params,
            body=body,
            headers=headers,
        )


def token_response(token: str=NEXT_TOKEN) -> dict[str, object]:
    return {
        "code": 0,
        "data": {
            "access_token": token,
            "refresh_token": "synthetic-bearer-refresh-next",
            "expires_in": 3600,
        },
    }


def assert_signed_send(api: API, send: dict[str, object], token: str) -> None:
    assert "access_token" not in send["query"]
    assert send["headers"].getall("Authorization", []) == ["Bearer " + token]
    sign_input = {key: value for key, value in send["query"].items() if key != "sign"}
    if isinstance(send["body"], dict):
        sign_input.update(send["body"])
    sign_input["access_token"] = token
    assert send["query"]["sign"] == utils.generate_sign(sign_input, AES.new(APP_ID.encode(), AES.MODE_ECB))
    assert "Authorization" not in send["query"]
    assert "Authorization" not in send["session_headers"]


@pytest.mark.parametrize("method", ["GET", "POST"])
def test_business_token_moves_only_to_bearer_and_keeps_legacy_signature(
    monkeypatch: pytest.MonkeyPatch, method: str
) -> None:
    sends = capture_transport(monkeypatch, lambda send: SUCCESS)
    api = make_api()
    monkeypatch.setattr(utils, "_unix_time", lambda: 100)
    legacy_sign = utils.generate_sign
    sign = Mock(wraps=legacy_sign)
    monkeypatch.setattr(utils, "generate_sign", sign)
    params = {"filter": 0, "shared": "query", "omitted": None}
    body = (
        None
        if method == "GET"
        else {
            "shared": "body",
            "values": [0, False, 2],
            "nested": {"z": [1, None, True]},
        }
    )
    original_params, original_body = deepcopy(params), deepcopy(body)
    assert asyncio.run(send_business(api, method, params=params, body=body)) == SUCCESS

    legacy_input = {
        "app_key": APP_ID,
        "access_token": TOKEN,
        "timestamp": 100,
        **params,
    }
    if body is not None:
        legacy_input.update(body)
    expected_signature = legacy_sign(legacy_input, AES.new(APP_ID.encode(), AES.MODE_ECB))
    assert sign.call_count == 1
    assert sign.call_args.args[0] == legacy_input
    assert "Authorization" not in sign.call_args.args[0]
    assert list(sign.call_args.args[0].values()).count(TOKEN) == 1
    assert all("Bearer " not in str(value) for value in sign.call_args.args[0].values())
    assert sends[0]["query"] == {
        "app_key": APP_ID,
        "timestamp": 100,
        **params,
        "sign": expected_signature,
    }
    assert sends[0]["body"] == original_body
    assert params == original_params and body == original_body
    assert_signed_send(api, sends[0], TOKEN)


@pytest.mark.parametrize("multidict", [False, True])
def test_caller_headers_are_copied_and_authorization_is_unique_case_insensitively(
    monkeypatch: pytest.MonkeyPatch, multidict: bool
) -> None:
    sends = capture_transport(monkeypatch, lambda send: SUCCESS)
    api = make_api()
    pairs = [
        ("authorization", "synthetic-stale-authorization"),
        ("AUTHORIZATION", "synthetic-second-authorization"),
        ("X-API-VERSION", "2"),
        ("X-Trace", "synthetic-trace"),
    ]
    headers = CIMultiDict(pairs) if multidict else dict(pairs)
    before = list(headers.items())
    asyncio.run(send_business(api, headers=headers))

    assert list(headers.items()) == before
    assert sends[0]["header_object"] is not headers
    assert sends[0]["headers"]["X-API-VERSION"] == "2"
    assert sends[0]["headers"]["X-Trace"] == "synthetic-trace"
    assert sends[0]["session_headers"] == {"Content-Type": "application/json"}
    assert_signed_send(api, sends[0], TOKEN)


def test_public_ads_v2_request_keeps_version_body_and_bearer(monkeypatch: pytest.MonkeyPatch) -> None:
    response = {
        **SUCCESS,
        "message": "success",
        "error_details": [],
        "request_id": "synthetic-bearer-request",
        "response_time": "2001-05-07 12:35:00",
        "total": 0,
    }
    sends = capture_transport(monkeypatch, lambda send: response)

    async def run() -> None:
        async with API(APP_ID, "synthetic-bearer-secret") as client:
            client._state.access_token = TOKEN
            result = await client.ads.AdsOperationLogs(
                sid=10105,
                start_date="2026-10-01",
                end_date="2026-10-02",
                ad_type="SP",
                operation_target="campaigns",
                offset=0,
                length=0,
            )
            assert result.data == []
            assert_signed_send(client, sends[0], TOKEN)

    asyncio.run(run())
    assert (
        sends[0]["method"] == "POST" and sends[0]["url"] == ads_route.ADS_OPERATION_LOGS
    )
    assert sends[0]["headers"]["X-API-VERSION"] == "2"
    assert sends[0]["body"] == {
        "sid": 10105,
        "start_date": "2026-10-01",
        "end_date": "2026-10-02",
        "sponsored_type": "sp",
        "operate_type": "campaigns",
        "log_source": "all",
        "offset": 0,
        "length": 0,
    }


@pytest.mark.parametrize("retry", ["auth", "signature", "timeout", "limit", "internal"])
def test_retries_rebuild_bearer_query_and_signature_for_each_send(
    monkeypatch: pytest.MonkeyPatch,
    retry: str,
) -> None:
    attempts = 0

    def reply(send: dict[str, object]) -> dict[str, object]:
        nonlocal attempts
        if send["url"] == route.AUTH_REFRESH_TOKEN:
            return token_response()
        attempts += 1
        if attempts > 1:
            return SUCCESS
        return {
            "auth": {"code": 2001003},
            "signature": {"code": 2001007},
            "timeout": TimeoutError("synthetic timeout"),
            "limit": {"code": 103},
            "internal": {"code": 500},
        }[retry]

    sends = capture_transport(monkeypatch, reply)
    api = make_api(RETRY)
    times = count(100)
    monkeypatch.setattr(utils, "_unix_time", lambda: next(times))
    headers = {"X-API-VERSION": "2"}
    body, params = {"payload": [1]}, {"filter": 0}
    assert (
        asyncio.run(send_business(api, params=params, body=body, headers=headers))
        == SUCCESS
    )

    business = [send for send in sends if send["url"] == BUSINESS_URL]
    assert len(business) == 2
    assert [send["query"]["timestamp"] for send in business] == [100, 101]
    assert business[0]["query"]["sign"] != business[1]["query"]["sign"]
    assert business[0]["header_object"] is not business[1]["header_object"]
    assert_signed_send(api, business[0], TOKEN)
    assert_signed_send(
        api, business[1], NEXT_TOKEN if retry == "auth" else TOKEN
    )
    assert all(
        send["body"] == body and send["headers"]["X-API-VERSION"] == "2"
        for send in business
    )
    assert (
        body == {"payload": [1]}
        and params == {"filter": 0}
        and headers == {"X-API-VERSION": "2"}
    )


@pytest.mark.parametrize("retry", ["timeout", "limit"])
def test_inner_retry_uses_latest_shared_token_for_both_header_and_sign(
    monkeypatch: pytest.MonkeyPatch, retry: str
) -> None:
    api = make_api(RETRY)
    attempts = 0

    def reply(send: dict[str, object]) -> TimeoutError | dict[str, object]:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            api._state.access_token = NEXT_TOKEN
            api._state.token_version += 1
            return (
                TimeoutError("synthetic timeout")
                if retry == "timeout"
                else {"code": 103}
            )
        return SUCCESS

    sends = capture_transport(monkeypatch, reply)
    assert asyncio.run(send_business(api)) == SUCCESS
    assert len(sends) == 2
    assert_signed_send(api, sends[0], TOKEN)
    assert_signed_send(api, sends[1], NEXT_TOKEN)


def test_auth_refresh_uses_version_of_actual_send_after_inner_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    api = make_api(RETRY)
    attempts = 0
    final_token = "synthetic-bearer-token-2"

    def reply(send: dict[str, object]) -> dict[str, object]:
        nonlocal attempts
        if send["url"] == route.AUTH_REFRESH_TOKEN:
            return token_response(final_token)
        attempts += 1
        if attempts == 1:
            api._state.access_token = NEXT_TOKEN
            api._state.token_version += 1
            return {"code": 103}
        return {"code": 2001003} if attempts == 2 else SUCCESS

    sends = capture_transport(monkeypatch, reply)
    assert asyncio.run(send_business(api)) == SUCCESS
    business = [send for send in sends if send["url"] == BUSINESS_URL]
    assert len(business) == 3
    assert len([send for send in sends if send["url"] == route.AUTH_REFRESH_TOKEN]) == 1
    for send, token in zip(business, [TOKEN, NEXT_TOKEN, final_token], strict=True):
        assert_signed_send(api, send, token)


def test_concurrent_module_requests_share_one_refresh_and_matching_bearer_sign(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    attempts = defaultdict(int)
    both_started = None

    async def reply(send: dict[str, object]) -> dict[str, object]:
        if send["url"] == route.AUTH_REFRESH_TOKEN:
            return token_response()
        attempts[send["url"]] += 1
        if attempts[send["url"]] == 1:
            if sum(attempts.values()) == 2:
                both_started.set()
            await both_started.wait()
            return {"code": 2001003}
        return SUCCESS

    sends = capture_transport(monkeypatch, reply)

    async def run() -> None:
        nonlocal both_started
        both_started = asyncio.Event()
        async with API(APP_ID, "synthetic-bearer-secret") as client:
            client._state.access_token = TOKEN
            client._state.refresh_token = "synthetic-bearer-refresh"
            results = await asyncio.wait_for(
                asyncio.gather(
                    client.basic._request_with_sign("GET", "/synthetic/basic"),
                    client.ads._request_with_sign(
                        "POST", "/synthetic/ads", body={"filter": 0}
                    ),
                ),
                timeout=2,
            )
            assert results == [SUCCESS, SUCCESS]
            assert client._state.token_version == 1
            for url in ["/synthetic/basic", "/synthetic/ads"]:
                business = [send for send in sends if send["url"] == url]
                assert len(business) == 2
                assert_signed_send(client, business[0], TOKEN)
                assert_signed_send(client, business[1], NEXT_TOKEN)

    asyncio.run(run())
    assert len([send for send in sends if send["url"] == route.AUTH_REFRESH_TOKEN]) == 1


@pytest.mark.parametrize("initial", [True, False])
def test_token_acquisition_and_refresh_keep_independent_unsigned_transport(
    monkeypatch: pytest.MonkeyPatch, initial: bool
) -> None:
    attempts = 0

    def reply(send: dict[str, object]) -> dict[str, object]:
        nonlocal attempts
        if send["url"] in {route.AUTH_GET_TOKEN, route.AUTH_REFRESH_TOKEN}:
            return token_response()
        attempts += 1
        return {"code": 2001003} if not initial and attempts == 1 else SUCCESS

    sends = capture_transport(monkeypatch, reply)
    api = make_api()
    if initial:
        api._state.access_token = None
        api._state.refresh_token = None
    assert asyncio.run(send_business(api)) == SUCCESS
    auth = [send for send in sends if send["url"] != BUSINESS_URL]
    assert len(auth) == 1
    expected_url = route.AUTH_GET_TOKEN if initial else route.AUTH_REFRESH_TOKEN
    expected_query = (
        {"appId": APP_ID, "appSecret": "synthetic-bearer-secret"}
        if initial
        else {
            "appId": APP_ID,
            "refreshToken": "synthetic-bearer-refresh",
        }
    )
    assert auth[0]["url"] == expected_url and auth[0]["method"] == "POST"
    assert auth[0]["body"] is None
    assert auth[0]["query"] is None
    assert auth[0]["form"] == expected_query
    assert auth[0]["headers"]["Content-Type"].startswith("multipart/form-data; boundary=")
    assert "Authorization" not in auth[0]["headers"]
    assert "Authorization" not in auth[0]["session_headers"]
    assert_signed_send(api, sends[-1], NEXT_TOKEN)


@pytest.mark.parametrize("code", [3001022, "3001022", 3001025, "3001025"])
def test_bearer_request_errors_never_refresh_retry_fallback_or_expose_token(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, code: int | str
) -> None:
    sends = capture_transport(
        monkeypatch, lambda send: {"code": code, "message": "synthetic rejection"}
    )
    api = make_api(RetryConfig(fallback=RULE))
    update = AsyncMock(side_effect=AssertionError("request rejection must not refresh"))
    monkeypatch.setattr(api._transport, "_UpdateToken", update)
    with pytest.raises(errors.RequestError) as caught:
        asyncio.run(send_business(api))

    assert isinstance(caught.value, errors.InvalidParametersError)
    assert not isinstance(caught.value, errors.TokenError)
    update.assert_not_awaited()
    assert len(sends) == 1
    assert_signed_send(api, sends[0], TOKEN)
    diagnostics = (
        str(caught.value) + repr(getattr(caught.value, "__notes__", [])) + caplog.text
    )
    assert TOKEN not in diagnostics
    assert "synthetic-bearer-refresh" not in diagnostics


@pytest.mark.parametrize("code", [3001001, "3001001"])
def test_missing_common_parameter_description_does_not_require_query_token(
    monkeypatch: pytest.MonkeyPatch, code: int | str
) -> None:
    sends = capture_transport(monkeypatch, lambda send: {"code": code})
    api = make_api()
    with pytest.raises(errors.InvalidParametersError) as caught:
        asyncio.run(send_business(api))
    message = str(caught.value).splitlines()[0]
    assert all(key in message for key in ["app_key", "timestamp", "sign"])
    assert "(access_token, app_key, timestamp, sign)" not in message
    assert_signed_send(api, sends[0], TOKEN)


@pytest.mark.parametrize("fetch", ["fetch_marketplaces", "fetch_states"])
def test_formal_basic_collection_passes_through_sdk_bearer(
    monkeypatch: pytest.MonkeyPatch,
    fetch: str,
) -> None:
    from pathlib import Path

    from response_contract import load_json_bytes

    name = fetch.removeprefix("fetch_")
    fixture = Path(__file__).parent / "fixtures/basic" / f"{name}.json"
    response = load_json_bytes(fixture.read_bytes())["response"]
    sends = capture_transport(monkeypatch, lambda send: response)

    async def run() -> None:
        async with API(APP_ID, "synthetic-bearer-secret") as client:
            client._state.access_token = TOKEN
            result = await client.basic.Marketplaces() if name == "marketplaces" else await client.basic.States("US")
            assert result.response_count == len(response["data"])
            assert_signed_send(client, sends[0], TOKEN)

    asyncio.run(run())
    expected = (
        ("GET", basic_route.MARKETPLACES, None)
        if fetch == "fetch_marketplaces"
        else (
            "POST",
            basic_route.STATES,
            {"country_code": "US"},
        )
    )
    assert (sends[0]["method"], sends[0]["url"], sends[0]["body"]) == expected


@pytest.mark.parametrize("method", ["RenameSellers", "EditExchangeRate"])
def test_accepted_write_methods_prepare_bearer_packets_without_real_writes(
    monkeypatch: pytest.MonkeyPatch, method: str
) -> None:
    class PacketObserved(Exception):
        pass

    sends = capture_transport(monkeypatch, lambda send: PacketObserved())

    async def run() -> None:
        async with API(APP_ID, "synthetic-bearer-secret") as client:
            client._state.access_token = TOKEN
            with pytest.raises(PacketObserved):
                if method == "RenameSellers":
                    await client.basic.RenameSellers(
                        {"sid": 12345, "name": "synthetic-store"}
                    )
                else:
                    await client.basic.EditExchangeRate("2026-09", "USD", "7.25")
            assert_signed_send(client, sends[0], TOKEN)

    asyncio.run(run())
    target = (
        basic_route.RENAME_SELLERS
        if method == "RenameSellers"
        else basic_route.EDIT_EXCHANGE_RATE
    )
    assert len(sends) == 1
    assert (sends[0]["method"], sends[0]["url"]) == ("POST", target)
    assert isinstance(sends[0]["body"], dict) and sends[0]["body"]


@pytest.mark.parametrize("refresh", [False, True])
@pytest.mark.parametrize("branch", ["limit", "internal", "offline", "timeout", "generic"])
def test_token_failures_omit_params_notes_on_every_exit(
    monkeypatch: pytest.MonkeyPatch,
    refresh: bool,
    branch: str,
) -> None:

    reply = {
        "limit": {"code": 103},
        "internal": {"code": 500},
        "offline": TimeoutError("synthetic network failure"),
        "timeout": TimeoutError("synthetic network failure"),
        "generic": {"code": 2001013 if not refresh else 2001009},
    }[branch]
    sends = capture_transport(monkeypatch, lambda send: reply)
    api = make_api()
    async def run() -> TokenResponse:
        async with api:
            return await api.RefreshToken(api._state.refresh_token) if refresh else await api.AccessToken()

    with pytest.raises(errors.BaseApiError) as caught:
        asyncio.run(run())
    assert len(sends) == 1
    expected = {"appId": APP_ID, "refreshToken": "synthetic-bearer-refresh"} if refresh else {"appId": APP_ID, "appSecret": "synthetic-bearer-secret"}
    assert sends[0]["body"] is None
    assert sends[0]["form"] == expected
    assert sends[0]["query"] is None
    rendered = "".join(traceback.format_exception(caught.value))
    for value in expected.values():
        assert value not in rendered + repr(getattr(caught.value, "__notes__", []))
    assert not any("请求参数:" in note for note in getattr(caught.value, "__notes__", []))


def test_ordinary_business_failure_keeps_params_notes(monkeypatch: pytest.MonkeyPatch) -> None:
    capture_transport(monkeypatch, lambda send: {"code": 3001022})
    api = make_api()
    with pytest.raises(errors.RequestError) as caught:
        asyncio.run(send_business(api, params={"ordinary": "visible-value"}))
    assert any("visible-value" in note for note in caught.value.__notes__)


def test_params_note_opt_out_skips_repr_and_preserves_other_notes() -> None:
    class ExplosiveRepr:
        def __repr__(self) -> NoReturn:
            raise AssertionError("params must not be formatted")

    exc = RuntimeError("synthetic")
    result = _Transport._add_request_notes(exc, ExplosiveRepr(), {"body": "unchanged"}, 2, include_params_in_notes=False)
    assert result is exc
    assert exc.__notes__ == ["请求实体: {'body': 'unchanged'}", "重试次数: 2"]
    default = _Transport._add_request_notes(RuntimeError("synthetic"), {"x": 1}, None, 0)
    assert default.__notes__ == ["请求参数: {'x': 1}"]


@pytest.mark.parametrize("refresh", [False, True])
def test_successful_token_request_does_not_build_error_notes(
    monkeypatch: pytest.MonkeyPatch,
    refresh: bool,
) -> None:
    capture_transport(monkeypatch, lambda send: token_response())
    api = make_api()
    monkeypatch.setattr(api._transport, "_add_request_notes", Mock(side_effect=AssertionError("success must not build notes")))

    async def run() -> TokenResponse:
        async with api:
            return await api.RefreshToken(api._state.refresh_token) if refresh else await api.AccessToken()

    assert asyncio.run(run()).access_token == NEXT_TOKEN


@pytest.mark.parametrize("refresh", [False, True])
@pytest.mark.parametrize("branch", ["limit", "internal", "offline", "timeout"])
@pytest.mark.parametrize("enabled", [False, True])
def test_token_transient_retries_rebuild_form(
    enabled: bool,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
    branch: str,
    refresh: bool,
) -> None:
    caplog.set_level(logging.INFO, logger="lingxingapi")
    count = 0

    def reply(send: dict[str, object]) -> dict[str, object] | Exception:
        nonlocal count
        count += 1
        if count == 1 and branch == "offline":
            return ClientConnectionError()
        if count == 1:
            return {"code": 103 if branch == "limit" else 500} if branch in {"limit", "internal"} else TimeoutError("synthetic")
        return token_response()

    sends = capture_transport(monkeypatch, reply)
    api = make_api(RETRY if enabled else None)

    async def run() -> TokenResponse:
        async with api:
            return await api.RefreshToken(api._state.refresh_token) if refresh else await api.AccessToken()

    if enabled:
        assert asyncio.run(run()).access_token == NEXT_TOKEN
        assert len(sends) == 2
        assert sends[0]["multipart_payload"] is not sends[1]["multipart_payload"]
        assert sends[0]["form"] == sends[1]["form"]
        assert sends[0]["headers"]["Content-Type"] != sends[1]["headers"]["Content-Type"]
        assert "令牌请求恢复成功" in caplog.text
        assert "synthetic-bearer" not in caplog.text
    else:
        with pytest.raises(errors.RequestError):
            asyncio.run(run())
        assert len(sends) == 1
    assert sends[0]["query"] is None and sends[0]["body"] is None
    assert sends[0]["form"]["appId"] == APP_ID
    assert sends[0]["url"] == (route.AUTH_REFRESH_TOKEN if refresh else route.AUTH_GET_TOKEN)


def test_gettoken_aiohttp_request_headers_override_session_json(monkeypatch: pytest.MonkeyPatch) -> None:
    from aiohttp import ClientRequest
    from yarl import URL

    sends = capture_transport(monkeypatch, lambda send: token_response())
    api = make_api()

    async def run() -> None:
        async with api:
            await api.AccessToken()
            send = sends[0]
            headers = CIMultiDict(send["session_headers"])
            headers.update(send["headers"])
            request = ClientRequest(
                "POST", URL("https://example.invalid" + route.AUTH_GET_TOKEN),
                headers=headers, data=send["multipart_payload"],
            )
            assert not request.url.query_string
            assert request.headers["Content-Type"] == send["headers"]["Content-Type"]
            assert request.headers["Content-Type"].startswith("multipart/form-data; boundary=")
            assert "Authorization" not in request.headers
            assert send["form"] == {"appId": APP_ID, "appSecret": "synthetic-bearer-secret"}

    asyncio.run(run())


@pytest.mark.parametrize("code", [2001013, "2001013", 2001002, "2001002"])
@pytest.mark.parametrize("url", [route.AUTH_GET_TOKEN, BUSINESS_URL])
def test_app_credential_error_mapping_preserves_original_arguments(
    monkeypatch: pytest.MonkeyPatch,
    code: int | str,
    url: str,
) -> None:
    payload = {"code": code, "msg": "synthetic app rejection", "data": {"safe": "dummy"}}
    observed = []
    original = errors.AppIdOrSecretError.__init__

    def capture(self, message: object, **kwargs: object) -> None:
        observed.append((message, kwargs))
        original(self, message, **kwargs)

    monkeypatch.setattr(errors.AppIdOrSecretError, "__init__", capture)
    with pytest.raises(errors.AppIdOrSecretError) as caught:
        parse_response_data(url, dumps(payload).encode(), False)
    message = (
        "领星应用认证失败，请检查 App ID 和 App Secret 是否有效或已过期。"
        if int(code) == 2001013 else "appSecret 不正确, 请检查值有效性"
    )
    assert observed == [(message, {"url": url, "data": payload, "err_code": code})]
    assert type(observed[0][1]["err_code"]) is type(code)
    error = caught.value
    assert (error.message, error.url, error.data, error.err_code) == (message, url, payload, code)
    assert type(error.err_code) is type(code)


@pytest.mark.parametrize("code", [2001013, "2001013"])
def test_app_credential_failure_on_business_route_does_not_refresh(
    monkeypatch: pytest.MonkeyPatch,
    code: int | str,
) -> None:
    sends = capture_transport(monkeypatch, lambda send: {"code": code})
    api = make_api()
    update = AsyncMock(side_effect=AssertionError("app rejection must not refresh"))
    monkeypatch.setattr(api._transport, "_UpdateToken", update)
    with pytest.raises(errors.AppIdOrSecretError):
        asyncio.run(send_business(api))
    update.assert_not_awaited()
    assert len(sends) == 1
    assert_signed_send(api, sends[0], TOKEN)


@pytest.mark.parametrize("code", [1000, "1000"])
def test_business_operation_error_from_public_category_request(
    monkeypatch: pytest.MonkeyPatch, code: int | str,
) -> None:
    raw = {
        "code": code,
        "message": "领星的原始业务错误提示",
        "error_details": [
            {"params": {"id": "77777"}, "message": "错误：未找到对应的分类"},
            "分类简码无效",
            {"params": {"id": "77778"}},
        ],
        "request_id": "synthetic-business-request",
        "data": [],
        "total": 0,
    }
    sends = capture_transport(monkeypatch, lambda _: raw)
    client = API(APP_ID, "synthetic-bearer-secret")
    client._state.access_token = TOKEN

    async def call() -> None:
        async with client:
            await client.product.EditProductCategories(
                {"category_id": 77777, "category_name": "示例分类"},
            )

    with pytest.raises(errors.BusinessOperationError) as caught:
        asyncio.run(call())
    error = caught.value
    assert isinstance(error, errors.RequestError)
    assert type(error).__init__ is errors.RequestError.__init__
    assert set(vars(error)) == {"__notes__", "_message", "_url", "_err_code", "_data"}
    assert error.data == raw
    assert error.err_code == code
    assert type(error.url) is str
    for name in ("message", "url", "err_code", "data"):
        with pytest.raises(AttributeError):
            setattr(error, name, None)
        with pytest.raises(AttributeError):
            delattr(error, name)
    for secret in (TOKEN, "synthetic-bearer-secret"):
        assert secret not in repr(vars(error))
        assert secret not in repr(error)
    assert str(error).splitlines() == [
        "业务处理失败",
        f"请求路径: {sends[0]['url']}",
        f"数据信息: {raw!r}",
        f"错误代码: {code!r}",
    ]
    assert len(sends) == 1


@pytest.mark.parametrize(
    "extra",
    [
        {"msg": "UPC 错误示例"},
        {"message": "", "error_details": []},
        {"message": "", "error_details": {"unexpected": "keep raw"}},
    ],
)
def test_business_operation_error_preserves_original_response(
    extra: dict[str, object],
) -> None:
    raw = {"code": 1000, "request_id": 17, **extra}
    with pytest.raises(errors.BusinessOperationError) as caught:
        parse_response_data(
            product_route.EDIT_PRODUCT_CATEGORIES, dumps(raw).encode(), False,
        )
    error = caught.value
    assert str(error).splitlines() == [
        "业务处理失败",
        f"请求路径: {product_route.EDIT_PRODUCT_CATEGORIES}",
        f"数据信息: {raw!r}",
        "错误代码: 1000",
    ]


@pytest.mark.parametrize(
    ("code", "message", "error_class"),
    [
        (1000, "请求listing服务失败：示例", errors.InternalServerError),
        (102, "参数不合法", errors.InvalidParametersError),
        (654321, "其他错误", errors.UnknownRequestError),
    ],
)
def test_business_operation_mapping_preserves_other_error_types(
    code: int, message: str, error_class: type[errors.RequestError],
) -> None:
    raw = {"code": code, "message": message}
    with pytest.raises(error_class) as caught:
        parse_response_data(BUSINESS_URL, dumps(raw).encode(), False)
    assert type(caught.value) is error_class


@pytest.mark.parametrize(
    "url", [product_route.PRODUCT_CATEGORIES, product_route.PRODUCT_CODES, BUSINESS_URL],
)
def test_business_code_1000_remains_unknown_on_other_routes(url: str) -> None:
    raw = {"code": 1000, "message": "业务处理失败", "error_details": ["上游原始详情"]}
    with pytest.raises(errors.UnknownRequestError) as caught:
        parse_response_data(url, dumps(raw).encode(), False)
    assert type(caught.value) is errors.UnknownRequestError
    assert str(caught.value).splitlines() == [
        "未知的 api 错误",
        f"请求路径: {url}",
        f"数据信息: {raw!r}",
        "错误代码: 1000",
    ]


def all_routes() -> list[route.Route]:
    from importlib import import_module

    expected = dict(ads=56, basic=6, fba=13, finance=16, product=11,
                    purchase=3, sales=22, source=13, tools=4, warehouse=11)
    routes = []
    for name, count_readonly in expected.items():
        module = import_module(f"lingxingapi.{name}.route")
        values = [value for key, value in vars(module).items() if key.isupper()]
        assert all(isinstance(value, route.Route) for value in values)
        assert sum(value.readonly for value in values) == count_readonly
        routes.extend(values)
    assert len(routes) == 185
    return routes


def test_route_policies() -> None:
    from lingxingapi.finance import route as finance

    routes = all_routes()
    assert {r for r in routes if r.allow_code1} == {
        finance.LEDGER_DETAIL, finance.LEDGER_SUMMARY, finance.SHIPMENT_SETTLEMENT,
    }
    assert [(r, r.business_error_codes) for r in routes if r.business_error_codes] == [
        (product_route.EDIT_PRODUCT_CATEGORIES, frozenset({1000}))
    ]
    assert not route.Route("/plain").readonly
    for name in route.Route.__slots__:
        with pytest.raises(AttributeError):
            setattr(BUSINESS_URL, name, None)
        with pytest.raises(AttributeError):
            delattr(BUSINESS_URL, name)
    for kwargs in ({"readonly": 1}, {"allow_code1": 0}, {"business_error_codes": [True]}):
        with pytest.raises(TypeError):
            route.Route("/bad", **kwargs)
    raw = b'{"code":1,"success":true}'
    assert parse_response_data(finance.LEDGER_DETAIL, raw)["code"] == 1
    with pytest.raises(errors.UnknownRequestError):
        parse_response_data(str(finance.LEDGER_DETAIL), raw)


@pytest.mark.parametrize("url", [r for r in all_routes() if not r.readonly] + [BUSINESS_URL + ""])
@pytest.mark.parametrize("failure", [103, 3001008, 429, 503, 500, TimeoutError, ClientConnectionError])
def test_writes_send_once(monkeypatch: pytest.MonkeyPatch, url: str, failure: int | type[Exception]) -> None:
    def reply(send: dict[str, object]) -> int | dict[str, int] | Exception:
        assert len(sends) == 1, "写请求发生重发"
        if failure in (429, 503):
            return failure
        return {"code": failure} if isinstance(failure, int) else failure()

    sends = capture_transport(monkeypatch, reply)

    async def run() -> None:
        async with make_api(RetryConfig.persistent()) as api:
            monkeypatch.setattr(
                api._transport, "_backoff", AsyncMock(side_effect=AssertionError("写请求进入退避"))
            )
            with pytest.raises(errors.RequestError):
                await api.sales._request_with_sign("POST", url)

    asyncio.run(run())
    assert [item["url"] for item in sends] == [url]


@pytest.mark.parametrize("code", [2001003, 2001005, 2001007])
@pytest.mark.parametrize("limit", [0, 1, 2])
@pytest.mark.parametrize("peer_refresh", [True, False])
def test_auth_budget(monkeypatch: pytest.MonkeyPatch, code: int, limit: int, peer_refresh: bool) -> None:
    api = make_api(RetryConfig(auth=RetryRule(max_retries=limit, wait_seconds=0), timeout=RULE, connection=RULE))
    url = product_route.EDIT_PRODUCT

    def reply(send: dict[str, object]) -> dict[str, object]:
        if send["url"] == route.AUTH_REFRESH_TOKEN:
            return token_response()
        if peer_refresh:
            api._state.token_version += 1
        return {"code": code}

    sends = capture_transport(monkeypatch, reply)

    async def run() -> None:
        async with api:
            expected = {
                2001003: errors.AccessTokenExpiredError,
                2001005: errors.InvalidAccessTokenError,
                2001007: errors.SignatureExpiredError,
            }
            with pytest.raises(expected[code]):
                await api.product._request_with_sign("POST", url)

    asyncio.run(run())
    assert sum(item["url"] == url for item in sends) == limit + 1
    assert sum(item["url"] != url for item in sends) == (limit if code != 2001007 and not peer_refresh else 0)


@pytest.mark.parametrize("data", [None, [], 1, "x", *[{"code": value} for value in
    [None, True, False, 0.0, 1.0, 1.5, {}, [], "invalid"]]])
def test_malformed_envelope(data: object) -> None:
    with pytest.raises(errors.ResponseDataError) as caught:
        parse_response_data(BUSINESS_URL, dumps(data).encode())
    assert isinstance(caught.value, errors.ResponseError)


def assert_detached(error: BaseException) -> None:
    assert error.__context__ is None
    assert error.__cause__ is None
    assert traceback.TracebackException.from_exception(error).__context__ is None


@pytest.mark.parametrize("entry", ["access", "refresh", "parse", "automatic"])
@pytest.mark.parametrize("response", [
    b'{"code":0,"data":{"access_token":"synthetic-sensitive-sentinel"',
    {"code": 0, "data": {"access_token": "synthetic-sensitive-sentinel"}},
    {"code": 0, "message": "synthetic-sensitive-sentinel"},
    {"code": 2001002, "msg": "synthetic-sensitive-sentinel"},
    {"code": "synthetic-sensitive-sentinel"},
    {"code": ["synthetic-sensitive-sentinel"]},
    {"code": 0, "success": False, "message": "synthetic-sensitive-sentinel"},
])
def test_token_diagnostics(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture,
                           entry: str, response: object) -> None:

    def reply(send: dict[str, object]) -> object:
        if send["url"] == BUSINESS_URL:
            return {"code": 2001003}
        return response

    capture_transport(monkeypatch, reply)
    token = TokenResponse(access_token=TOKEN, refresh_token=NEXT_TOKEN, expires_in=10)
    assert TOKEN not in str(token) + repr(token)
    assert NEXT_TOKEN not in str(token) + repr(token)

    async def run() -> None:
        async with make_api() as api:
            if entry == "parse":
                raw = response if isinstance(response, bytes) else dumps(response).encode()
                _parse_token(route.AUTH_GET_TOKEN, raw)
            elif entry == "automatic":
                await api.ads._request_with_sign("GET", BUSINESS_URL)
            elif entry == "refresh":
                await api.RefreshToken(NEXT_TOKEN)
            else:
                await api.AccessToken()

    with pytest.raises(errors.BaseApiError) as caught:
        asyncio.run(run())
    error = caught.value
    assert_detached(error)
    if isinstance(response, dict) and response.get("code") == 2001002:
        assert isinstance(error, errors.AppIdOrSecretError)
        assert "2001002" in str(error)
    elif isinstance(response, dict) and response.get("success") is False:
        assert isinstance(error, errors.InvalidParametersError)
    else:
        assert isinstance(error, errors.ResponseDataError)
    rendered = str(error) + repr(error) + "".join(traceback.format_exception(error))
    rendered += repr(getattr(error, "__notes__", [])) + caplog.text
    assert "synthetic-sensitive-sentinel" not in rendered
    assert NEXT_TOKEN not in rendered


def test_client_contract_and_static_validation(monkeypatch: pytest.MonkeyPatch) -> None:
    import inspect
    from lingxingapi.base.param import PageOffsetAndLength

    assert list(inspect.signature(API).parameters) == [
        "app_id", "app_secret", "timeout", "retry", "max_tcp_connections", "proxy_connector"
    ]
    api = make_api()
    assert not isinstance(api, BaseAPI)
    assert api._state is api.ads._state
    assert "synthetic-bearer-secret" not in repr(api._transport.credentials)
    for name in ("close", "__aenter__", "__aexit__", "_AccessToken", "_RefreshToken", "_app_secret"):
        assert not hasattr(api.ads, name)
    with pytest.raises(AttributeError):
        api.ads._state = make_api()._state
    sends = capture_transport(monkeypatch, lambda _: SUCCESS)
    assert isinstance(BaseAPI._validate_params(PageOffsetAndLength, {"offset": 1, "length": 1}, BUSINESS_URL), PageOffsetAndLength)
    with pytest.raises(errors.InvalidParametersError) as caught:
        BaseAPI._validate_params(PageOffsetAndLength, {"offset": {"token": "hidden"}}, BUSINESS_URL)
    assert "hidden" not in str(caught.value)
    assert caught.value.__cause__ is None
    assert sends == []
    data = {"nested": [({"AppSecret": "hidden", "SIGN": "hidden"},)], "visible": 3}
    rendered = str(errors.ResponseDataError("failure", data=data))
    assert "hidden" not in rendered and "visible" in rendered and "***" in rendered
    assert len(errors._redact_diagnostic(data, max_chars=10)) <= 10


@pytest.mark.parametrize("value", [False, -1, float("nan"), float("inf"), "1"])
def test_reject_invalid_settings(value: object) -> None:
    for name in ("timeout", "max_tcp_connections", "retry"):
        with pytest.raises(errors.ApiSettingsError):
            API(APP_ID, "synthetic", **{name: value})
    for name in ("wait_seconds", "max_retries"):
        with pytest.raises(ValueError):
            RetryRule(**{name: -2 if name == "max_retries" and value == -1 else value})
    with pytest.raises(ValueError):
        RetryConfig(auth=RetryRule(max_retries=value))


def test_immutable_retry_and_constructor_limits() -> None:
    with pytest.raises(ValueError):
        RETRY.connection.max_retries = 10
    with pytest.raises(ValueError):
        RETRY.connection = RetryRule()
    with pytest.raises(ValueError):
        RetryConfig(auth=RetryRule(max_retries=11))
    for app_id in (None, "short"):
        with pytest.raises(errors.ApiSettingsError):
            API(app_id, "synthetic")
    with pytest.raises(TypeError):
        API(APP_ID, "synthetic", 1)


def test_lock_and_terminal_close(monkeypatch: pytest.MonkeyPatch) -> None:
    api = make_api()
    sends = capture_transport(monkeypatch, lambda _: SUCCESS)

    async def lock() -> asyncio.Lock:
        return api._state.token_lock

    assert asyncio.run(lock()) is not asyncio.run(lock())

    async def run() -> None:
        api._state.access_token = None
        async with api._state.token_lock:
            pending = asyncio.create_task(api.ads._request_with_sign("GET", BUSINESS_URL))
            await asyncio.sleep(0)
            await api.close()
        with pytest.raises(RuntimeError, match="closed"):
            await pending
        await api.close()
        with pytest.raises(RuntimeError, match="closed"):
            await api.AccessToken()
        assert api._state.session is None

    asyncio.run(run())
    assert sends == []


@pytest.mark.parametrize("cancel", [True, False])
def test_close_during_backoff(monkeypatch: pytest.MonkeyPatch, cancel: bool) -> None:
    api = make_api(RETRY)
    sends = capture_transport(monkeypatch, lambda _: {"code": 103})

    async def run() -> None:
        waiting = asyncio.Event()
        release = asyncio.Event()

        async def delay(seconds: float) -> None:
            assert not api._state.token_lock.locked()
            waiting.set()
            await release.wait()

        monkeypatch.setattr(asyncio, "sleep", delay)
        task = asyncio.create_task(api.ads._request_with_sign("GET", BUSINESS_URL))
        await waiting.wait()
        if cancel:
            task.cancel()
        await api.close()
        release.set()
        with pytest.raises(asyncio.CancelledError if cancel else RuntimeError):
            await task
        assert api._state.session is None

    asyncio.run(run())
    assert len(sends) == 1

@pytest.mark.parametrize("failure", [429, 503, TimeoutError])
def test_read_retry_budget_and_snapshot(monkeypatch: pytest.MonkeyPatch, failure: int | type[Exception]) -> None:
    params = {"ids": [1]}
    body = {"nested": {"name": "first"}}

    def reply(send: dict[str, object]) -> int | Exception:
        params["ids"].append(2)
        body["nested"]["name"] = "changed"
        return failure if isinstance(failure, int) else failure()

    sends = capture_transport(monkeypatch, reply)
    with pytest.raises(errors.RequestError):
        asyncio.run(send_business(make_api(RETRY), params=params, body=body))
    assert len(sends) == RULE.max_retries + 1
    assert all(send["query"]["ids"] == [1] for send in sends)
    assert all(send["body"]["nested"]["name"] == "first" for send in sends)


def test_cancelled_close_is_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    api = make_api()
    sends = capture_transport(monkeypatch, lambda _: SUCCESS)
    original = ClientSession.close

    async def run() -> None:
        started = asyncio.Event()
        release = asyncio.Event()

        async def delayed_close(session: ClientSession) -> None:
            started.set()
            await release.wait()
            await original(session)

        monkeypatch.setattr(ClientSession, "close", delayed_close)
        await api.ads._request_with_sign("GET", BUSINESS_URL)
        session = api._state.session
        closing = asyncio.create_task(api.close())
        await started.wait()
        concurrent = asyncio.create_task(api.close())
        await asyncio.sleep(0)
        closing.cancel()
        with pytest.raises(asyncio.CancelledError):
            await closing
        with pytest.raises(RuntimeError, match="closed"):
            await api.basic._request_with_sign("GET", BUSINESS_URL)
        assert not concurrent.done()
        release.set()
        await asyncio.wait_for(concurrent, timeout=1)
        await api.close()
        assert session.closed and api._state.session is None

    asyncio.run(run())
    asyncio.run(api.close())
    assert len(sends) == 1


LOOP_ERROR = "^API 客户端仍在其他事件循环中使用，请先关闭会话$"


@pytest.mark.parametrize("token", [False, True])
def test_foreign_close_during_backoff(monkeypatch: pytest.MonkeyPatch, token: bool) -> None:
    api = make_api(RetryConfig(rate_limit=RetryRule(max_retries=-1, wait_seconds=3600)))
    waiting = asyncio.Event()

    def reply(send: dict[str, object]) -> int:
        waiting.set()
        return 429

    sends = capture_transport(monkeypatch, reply)

    async def run() -> None:
        async with api:
            request = asyncio.create_task(
                api.AccessToken() if token else api.basic.Marketplaces()
            )
            await asyncio.wait_for(waiting.wait(), timeout=1)
            state = api._state
            event = state.close_event
            lock = state.token_lock
            session = state.session
            assert lock.locked() is token
            with pytest.raises(RuntimeError, match=LOOP_ERROR):
                await asyncio.wait_for(asyncio.to_thread(asyncio.run, api.close()), timeout=1)
            assert not state.closed and state._close_event is event and not event.is_set()
            assert state.session is session and session is not None and not session.closed
            assert api._transport._closing is None and not request.done()
            assert state._token_lock is lock and lock.locked() is token
            await asyncio.wait_for(api.close(), timeout=1)
            with pytest.raises(RuntimeError, match="^API client is closed$"):
                await asyncio.wait_for(request, timeout=1)
            assert event.is_set() and session.closed and not lock.locked()

    asyncio.run(run())
    assert len(sends) == 1


def test_stopped_loop_with_pending_close(monkeypatch: pytest.MonkeyPatch) -> None:
    api = make_api()
    capture_transport(monkeypatch, lambda _: SUCCESS)
    original = ClientSession.close
    started = asyncio.Event()
    release = asyncio.Event()

    async def delayed_close(session: ClientSession) -> None:
        started.set()
        await release.wait()
        await original(session)

    async def start_close() -> asyncio.Task[None]:
        await api.basic.Marketplaces()
        closing = asyncio.create_task(api.close())
        await started.wait()
        return closing

    async def finish_close(closing: asyncio.Task[None]) -> None:
        release.set()
        await asyncio.wait_for(closing, timeout=1)

    monkeypatch.setattr(ClientSession, "close", delayed_close)
    with asyncio.Runner() as owner:
        closing = owner.run(start_close())
        pending = api._transport._closing
        event = api._state._close_event
        assert pending is not None and not pending.done()
        with pytest.raises(RuntimeError, match=LOOP_ERROR):
            asyncio.run(api.close())
        assert api._transport._closing is pending and api._state._close_event is event
        assert api._state._token_loop is owner.get_loop()
        owner.run(finish_close(closing))
    asyncio.run(api.close())


@pytest.mark.parametrize("key", ["token", "Secret", "password", "Authorization", "sign", "AppSecret"])
def test_sensitive_validation_error_does_not_expose_inputs(key: str) -> None:
    from pydantic import Field, create_model
    from lingxingapi.base.param import Parameter

    model = create_model("Synthetic", __base__=Parameter, value=(int, Field(alias=key)))
    for args in ({"value": [{"nested": {key: "private-marker"}}]}, {key: "private-marker"}, {"other": "private-marker"}):
        with pytest.raises(errors.InvalidParametersError) as caught:
            BaseAPI._validate_params(model, args, BUSINESS_URL)
        error = caught.value
        assert_detached(error)
        assert "private-marker" not in str(error) + repr(error) + "".join(traceback.format_exception(error))


def test_ordinary_validation_error_preserves_cause() -> None:
    from pydantic import ValidationError
    from lingxingapi.base.param import PageOffsetAndLength

    with pytest.raises(errors.InvalidParametersError) as caught:
        BaseAPI._validate_params(PageOffsetAndLength, {"offset": -1}, BUSINESS_URL)
    cause = caught.value.__cause__
    assert isinstance(cause, ValidationError)
    assert cause.errors()[0]["loc"] == ("offset",)
    assert cause.errors()[0]["type"] == "greater_than_equal"
    assert repr([(("offset",), "greater_than_equal")]) in str(caught.value)


def test_unexpected_validation_error_is_detached(monkeypatch: pytest.MonkeyPatch) -> None:
    from lingxingapi.base.param import PageOffsetAndLength

    monkeypatch.setattr(
        PageOffsetAndLength, "model_validate", Mock(side_effect=TypeError("private-marker"))
    )
    with pytest.raises(errors.InvalidParametersError) as caught:
        BaseAPI._validate_params(PageOffsetAndLength, {}, BUSINESS_URL)
    assert_detached(caught.value)
    assert "private-marker" not in "".join(traceback.format_exception(caught.value))


def test_close_before_network_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    api = make_api(RetryConfig(connection=RetryRule(max_retries=1, wait_seconds=0.2)))
    sleep = AsyncMock()

    async def run() -> None:
        started = asyncio.Event()
        release = asyncio.Event()

        async def reply(send: dict[str, object]) -> Exception:
            started.set()
            await release.wait()
            return errors.InternetConnectionError("offline", url=BUSINESS_URL)

        sends = capture_transport(monkeypatch, reply)
        task = asyncio.create_task(api.ads._request_with_sign("GET", BUSINESS_URL))
        await started.wait()
        await api.close()
        monkeypatch.setattr(asyncio, "sleep", sleep)
        release.set()
        with pytest.raises(RuntimeError, match="^API client is closed$"):
            await task
        sleep.assert_not_called()
        assert len(sends) == 1

    asyncio.run(run())


_FIXED_ERRORS = [
    (2001003, errors.AccessTokenExpiredError, "access token 过期, 请重新获取"),
    (2001008, errors.RefreshTokenExpiredError, "refresh token过期, 请重新获取"),
    (2001007, errors.SignatureExpiredError, "签名过期, 请重新发起请求"),
    (3001008, errors.TooManyRequestsError, "接口请求太频繁触发限流"),
    (103, errors.ApiLimitError, "请求速率过高导致被限流拦截"),
    (400, errors.InvalidApiUrlError, "请求 url 或 params 不正确"),
    (405, errors.InvalidApiUrlError, "请求 url 或 params 不正确"),
    (100, errors.InternalServerError, "领星 API 服务器发生内部错误"),
    (500, errors.InternalServerError, "领星 API 服务器发生内部错误"),
    (2001001, errors.AppIdOrSecretError, "appId 不存在, 请检查值有效性"),
    (1001, errors.AppIdOrSecretError, "appSecret 中可能有特殊字符"),
    (2001002, errors.AppIdOrSecretError, "appSecret 不正确, 请检查值有效性"),
    (
        2001013,
        errors.AppIdOrSecretError,
        "领星应用认证失败，请检查 App ID 和 App Secret 是否有效或已过期。",
    ),
    (2001004, errors.UnauthorizedApiError, "请求的 api 被未授权, 请联系领星确认"),
    (401, errors.UnauthorizedApiError, "api 授权被禁用, 请检查授权状态"),
    (403, errors.UnauthorizedApiError, "api 授权失效, 请检查授权状态"),
    (2001005, errors.InvalidAccessTokenError, "access token 不正确, 请检查有效性"),
    (2001009, errors.InvalidRefreshTokenError, "refresh token 不正确, 请检查有效性"),
    (2001006, errors.InvalidSignatureError, "接口签名不正确, 请检查生成签名的正确性"),
    (102, errors.InvalidParametersError, "参数不合法"),
    (
        3001001,
        errors.InvalidParametersError,
        "必传鉴权参数缺失；URL Query 需包含 app_key、timestamp、sign，请求头需为 Authorization: Bearer <access_token>",
    ),
    (
        3001022,
        errors.InvalidParametersError,
        "鉴权请求头与 Query token 不一致，请仅通过 Authorization: Bearer 传递 token",
    ),
    (
        3001025,
        errors.InvalidParametersError,
        "Authorization 必须为单个有效的 Bearer 凭据",
    ),
    (3001002, errors.UnauthorizedRequestIpError, "发起请求的 ip 未加入领星 api 白名单"),
    (104, errors.InternalServerError, "领星 API 服务器发生内部错误: 非法请求"),
    (3001004, errors.InternalServerError, "领星 API 服务器发生内部错误: app 不存在"),
]


@pytest.mark.parametrize("number,error_type,message", _FIXED_ERRORS)
@pytest.mark.parametrize("as_string", [False, True])
def test_fixed_response_errors(
    number: int, error_type: type[errors.BaseApiError], message: str, as_string: bool
) -> None:
    code = str(number) if as_string else number
    url = route.Route("/synthetic/conflict", business_error_codes=[number])
    payload = {"code": code, "message": "请求listing服务失败 synthetic"}
    raw = dumps(payload).encode()
    with pytest.raises(error_type) as business:
        parse_response_data(url, raw)
    assert type(business.value) is error_type
    assert str(business.value) == (
        f"{message}\n请求路径: {url}\n数据信息: {payload!r}\n错误代码: {code!r}"
    )

    with pytest.raises(error_type) as token:
        _parse_token(route.AUTH_GET_TOKEN, raw)
    assert type(token.value) is error_type
    assert str(token.value) == (
        f"token extract HTTP 200\n请求路径: {route.AUTH_GET_TOKEN}\n错误代码: {number}"
    )


@pytest.mark.parametrize(
    "payload,error_type",
    [
        (
            {"code": 1, "success": True, "msg": "服务内部错误"},
            errors.InternalServerError,
        ),
        ({"code": 1, "success": 1}, errors.UnknownRequestError),
        (
            {"code": 1000, "message": "请求listing服务失败: x"},
            errors.InternalServerError,
        ),
        ({"code": 1000}, errors.BusinessOperationError),
        ({"code": "0", "success": True}, errors.UnknownRequestError),
        ({"code": "1", "success": True}, errors.UnknownRequestError),
        ({"code": 200, "success": True}, errors.UnknownRequestError),
    ],
)
def test_response_policy_priority(
    payload: dict[str, object], error_type: type[errors.BaseApiError]
) -> None:
    url = route.Route(
        "/synthetic/policy", allow_code1=True, business_error_codes=[1000]
    )
    with pytest.raises(error_type) as caught:
        parse_response_data(url, dumps(payload).encode())
    assert type(caught.value) is error_type


@pytest.mark.parametrize("code", [0, "200"])
@pytest.mark.parametrize(
    "success", [{}, *[{"success": v} for v in (False, None, 0, 0.0, "", [], {})]]
)
def test_success_flag_and_token_state(
    monkeypatch: pytest.MonkeyPatch, code: int | str, success: dict[str, object]
) -> None:
    data = {
        "access_token": NEXT_TOKEN,
        "refresh_token": "synthetic-new",
        "expires_in": 10,
    }
    payload = {"code": code, "data": data, **success}
    raw = dumps(payload).encode()
    api = make_api()
    monkeypatch.setattr(api._transport, "_send", AsyncMock(return_value=raw))
    state = api._state
    state.token_version = 7
    before = vars(state).copy()
    if "success" not in payload:
        assert parse_response_data(BUSINESS_URL, raw) == payload
        assert asyncio.run(api._transport._AccessToken()) == TokenResponse(**data)
        assert state.token_version == 8
        return

    with pytest.raises(errors.InvalidParametersError, match="^参数不合法"):
        parse_response_data(BUSINESS_URL, raw)
    with pytest.raises(errors.InvalidParametersError) as caught:
        asyncio.run(api._transport._AccessToken())
    assert str(caught.value) == (
        f"token extract HTTP 200\n请求路径: {route.AUTH_GET_TOKEN}\n错误代码: {int(code)}"
    )
    assert api._state is api.basic._state is state
    assert vars(state) == before


def test_module_registry_matches_client() -> None:
    from importlib import import_module
    from types import MappingProxyType

    from lingxingapi.api import API_MODULES

    assert isinstance(API_MODULES, MappingProxyType)
    assert len(API_MODULES) == 10
    assert set(API_MODULES) == {
        name
        for name, prop in vars(API).items()
        if isinstance(prop, property) and not name.startswith("_")
    }
    client = make_api()
    for name, cls in API_MODULES.items():
        module = import_module(f"lingxingapi.{name}.api")
        assert cls is getattr(module, cls.__name__)
        section = getattr(client, name)
        assert type(section) is cls
        assert section is getattr(client, name)
        assert section._transport is client._transport


def test_error_exports_are_local_sdk_exceptions() -> None:
    local = {
        name for name, value in vars(errors).items()
        if isinstance(value, type) and value.__module__ == errors.__name__
        and issubclass(value, errors.BaseApiError)
    }
    assert len(errors.__all__) == len(local) == 31
    assert set(errors.__all__) == local
    assert errors.ApiProxyError.__bases__ == (errors.RequestError,)
    for name in ("ClientPayloadError", "ClientConnectionError", "ProxyConnectionError", "ProxyTimeoutError"):
        assert not hasattr(errors, name)


def test_error_constructor_and_repr() -> None:
    with pytest.raises(TypeError):
        errors.BaseApiError("summary", "/path")
    with pytest.raises(TypeError):
        errors.BaseApiError(msg="summary")
    assert repr(errors.BaseApiError(42)) == "BaseApiError(message='42')"
    error = errors.ApiLimitError(
        "领星API请求被限流", url=route.Route("/erp/path"), err_code=429,
        data={"password": TOKEN, "message": "large diagnostic"},
    )
    assert type(error.url) is str
    assert repr(error) == "ApiLimitError(message='领星API请求被限流', url='/erp/path', err_code=429)"
    invalid = (1, 2)
    assert errors.BaseApiError("summary", err_code=invalid).err_code is invalid


@pytest.mark.parametrize("code", ["2001002", 2001002])
def test_token_endpoint_normalizes_error_code(code: str | int) -> None:
    with pytest.raises(errors.AppIdOrSecretError) as caught:
        _parse_token(route.AUTH_GET_TOKEN, dumps({"code": code}).encode())
    assert caught.value.err_code == 2001002
    assert type(caught.value.err_code) is int
    assert caught.value.data is None


def test_error_snapshot_is_independent_and_json_safe() -> None:
    shared = {"AppSecret": TOKEN, "message": "detail", "optional": None}
    raw = {
        "error_details": [shared, shared], "request_id": "id", "next_token": "cursor",
        "authorization": TOKEN, "optional": None,
    }
    error = errors.ResponseDataError("summary", data=raw)
    shared["message"] = "changed input"
    first = error.data
    first["error_details"][0]["message"] = "changed copy"
    safe = {"AppSecret": "***", "message": "detail", "optional": None}
    expected = {
        "error_details": [safe, safe], "request_id": "id", "next_token": "cursor",
        "authorization": "***", "optional": None,
    }
    assert error.data == expected
    assert orjson.loads(dumps(error.data)) == expected
    assert orjson.loads(orjson.dumps(error.data)) == expected
    assert TOKEN not in repr(vars(error))
    assert TOKEN not in str(error)
    assert TOKEN not in repr(error)


def test_error_display_filters_original_none_and_limits_only_text() -> None:
    error = errors.BaseApiError("summary", data={"access_token": None, "code": 100})
    assert error.data == {"access_token": "***", "code": 100}
    assert str(error) == "summary\n数据信息: {'code': 100}"
    data = {"message": "x" * 1500}
    error = errors.BaseApiError("summary", data=data)
    assert error.data == data
    assert str(error) == f"summary\n数据信息: {repr(data)[:1000]!r}"


def test_error_snapshot_cycles_and_uncopyable_leaf() -> None:
    items = []
    items.append(items)
    data = {"items": items, "lock": threading.Lock()}
    data["self"] = data
    error = errors.BaseApiError("summary", data=data)
    assert error.data == {"items": ["..."], "lock": "***", "self": "..."}
    assert str(error) == f"summary\n数据信息: {error.data!r}"


def test_error_diagnostics_fail_closed() -> None:
    class BadKey:
        def __str__(self):
            raise ValueError(TOKEN)

    class ExplosiveRepr:
        def __repr__(self):
            raise ValueError(TOKEN)

    assert errors._has_sensitive_key({BadKey(): TOKEN})
    error = errors.BaseApiError("summary", data={BadKey(): TOKEN})
    assert error.data == "***"
    assert str(error) == "summary\n数据信息: '***'"
    error = errors.BaseApiError("summary", data=[ExplosiveRepr()], err_code=ExplosiveRepr())
    assert str(error) == "summary\n数据信息: '***'\n错误代码: '***'"
    assert repr(error) == "BaseApiError(message='summary', err_code='***')"


@pytest.mark.parametrize("error_type", [errors.ApiLimitError, errors.ApiTimeoutError])
def test_structured_error_pickle_round_trip(error_type: type[errors.BaseApiError]) -> None:
    error = error_type(
        "summary", url=route.Route("/erp/path"), err_code="429",
        data={"token": TOKEN, "detail": [None, 1]},
    )
    error.add_note("diagnostic note")
    encoded = pickle.dumps(error)
    assert TOKEN.encode() not in encoded
    restored = pickle.loads(encoded)
    assert type(restored) is error_type
    assert isinstance(restored, TimeoutError) == (error_type is errors.ApiTimeoutError)
    assert restored.message == error.message
    assert restored.url == error.url
    assert restored.err_code == error.err_code
    assert restored.data == error.data
    assert restored.args == error.args
    assert str(restored) == str(error)
    assert restored.__notes__ == error.__notes__


@pytest.mark.parametrize("raw", [
    b'{"access_token":"synthetic-sensitive-sentinel"',
    b'{"code":"bad-code","access_token":"synthetic-sensitive-sentinel"}',
])
def test_business_response_parse_failure_is_detached(raw: bytes) -> None:
    with pytest.raises(errors.ResponseDataError) as caught:
        parse_response_data(BUSINESS_URL, raw)
    assert_detached(caught.value)
    assert "synthetic-sensitive-sentinel" not in repr(vars(caught.value))
    assert "synthetic-sensitive-sentinel" not in str(caught.value)


class CredentialKey(str, Enum):
    LOWER = "token"
    UPPER = "TOKEN"


class DisguisedKey(str):
    def __str__(self):
        return "visible"

    def casefold(self):
        return "visible"


class ReservedKey(str, Enum):
    ACCESS = "access_token"
    REFRESH = "refresh_token"
    SIGN = "sign"


@pytest.mark.parametrize(
    "key", [key for field in ReservedKey for key in (field.value, field, DisguisedKey(field.value))]
)
@pytest.mark.parametrize("location", ["params", "body"])
def test_reserved_fields_never_send(monkeypatch: pytest.MonkeyPatch, location: str, key: str) -> None:
    sends = capture_transport(monkeypatch, lambda _: SUCCESS)
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(send_business(make_api(), **{location: {key: "hidden"}}))
    assert not sends


class EventSequence(Sequence):
    def __len__(self):
        return 1

    def __getitem__(self, index):
        return ({"token": TOKEN},)[index]


class HashableMapping(dict):
    __hash__ = object.__hash__


def invalid_offset(monkeypatch: pytest.MonkeyPatch, raw: object) -> errors.InvalidParametersError:
    api = make_api()
    send = AsyncMock(side_effect=AssertionError("unexpected request"))
    monkeypatch.setattr(api._transport, "_send", send)
    with pytest.raises(errors.InvalidParametersError) as caught:
        asyncio.run(api.product.Products(offset=raw))
    send.assert_not_called()
    return caught.value


@pytest.mark.parametrize(("events", "safe"), [
    ({CredentialKey.LOWER: TOKEN}, {"token": "***"}),
    ({CredentialKey.UPPER: TOKEN}, {"TOKEN": "***"}),
    ({DisguisedKey("Token"): TOKEN}, {"Token": "***"}),
    (EventSequence(), [{"token": "***"}]),
    (deque([{"token": TOKEN}], maxlen=8), [{"token": "***"}]),
    (UserList([{"token": TOKEN}]), [{"token": "***"}]),
    ({HashableMapping(token=TOKEN)}, [{"token": "***"}]),
    (frozenset([HashableMapping(token=TOKEN)]), [{"token": "***"}]),
])
def test_sensitive_diagnostic_containers(monkeypatch, events, safe) -> None:
    raw = {"events": events, "next_token": "cursor", "code": 100}
    expected = {**raw, "events": safe}
    error = errors.BaseApiError("summary", data=raw)
    assert error.data == expected
    assert orjson.loads(dumps(error.data)) == expected
    assert orjson.loads(orjson.dumps(error.data)) == expected
    assert TOKEN not in str(error) + repr(error)
    assert TOKEN.encode() not in pickle.dumps(error)
    _Transport._add_request_notes(error, raw, raw, 0)
    assert len(error.__notes__) == 2
    for note in error.__notes__:
        assert TOKEN not in note
        assert "***" in note and "cursor" in note
    validation = invalid_offset(monkeypatch, events)
    assert_detached(validation)
    assert TOKEN not in "".join(traceback.format_exception(validation))


def test_enum_key_display_uses_original_none() -> None:
    error = errors.BaseApiError("summary", data={CredentialKey.LOWER: None, "code": 100})
    assert error.data == {"token": "***", "code": 100}
    assert str(error) == "summary\n数据信息: {'code': 100}"


@pytest.mark.parametrize("factory", [deque, UserList])
def test_diagnostic_cycle_and_large_range(monkeypatch, factory) -> None:
    from pydantic import ValidationError

    events = factory([range(10**9), {"next_token": "cursor"}])
    events.append([events])
    assert isinstance(invalid_offset(monkeypatch, events).__cause__, ValidationError)
    events.append({"token": TOKEN})
    error = errors.BaseApiError("summary", data=events)
    assert error.data == [range(10**9), {"next_token": "cursor"}, ["..."], {"token": "***"}]
    assert TOKEN not in str(error)
    assert TOKEN.encode() not in pickle.dumps(error)
    _Transport._add_request_notes(error, {"events": events}, None, 0)
    assert TOKEN not in error.__notes__[0]
    validation = invalid_offset(monkeypatch, events)
    assert_detached(validation)
    assert TOKEN not in "".join(traceback.format_exception(validation))


def test_snapshot_preserves_ordinary_containers() -> None:
    raw = {None: ([1], {2}, frozenset({3}))}
    snapshot = errors.BaseApiError("summary", data=raw).data
    assert snapshot == raw
    assert type(snapshot[None]) is tuple
    assert tuple(map(type, snapshot[None])) == (list, set, frozenset)


@pytest.mark.parametrize(
    ("category", "failure", "expected"),
    [
        ("timeout", 408, errors.ApiTimeoutError),
        ("rate_limit", 429, errors.ApiLimitError),
        ("rate_limit", {"code": 3001008}, errors.TooManyRequestsError),
        ("connection", ClientConnectionError(), errors.InternetConnectionError),
        ("server_error", 503, errors.InternalServerError),
        ("http_error", 404, errors.ServerError),
        ("response_error", b"invalid", errors.ResponseDataError),
        ("unknown_error", {"code": -1}, errors.UnknownRequestError),
    ],
)
def test_exact_retry_bucket(
    monkeypatch: pytest.MonkeyPatch,
    category: str,
    failure: object,
    expected: type[errors.BaseApiError],
) -> None:
    sends = capture_transport(monkeypatch, lambda _: failure)
    api = make_api(RetryConfig(**{category: RULE}))
    with pytest.raises(expected) as caught:
        asyncio.run(send_business(api))
    assert type(caught.value) is expected
    if isinstance(failure, int):
        assert caught.value.err_code == failure
    assert len(sends) == 4
    assert caught.value.__notes__[-1] == "重试次数: 3"


@pytest.mark.parametrize(
    "hard",
    [
        errors.ApiProxyError,
        errors.ApiSettingsError,
        errors.InvalidParametersError,
        errors.AppIdOrSecretError,
        errors.UnauthorizedApiError,
        errors.UnauthorizedRequestIpError,
        errors.InvalidApiUrlError,
        errors.BusinessOperationError,
        errors.InvalidSignatureError,
    ],
)
def test_no_fallback_for_hard_errors(
    monkeypatch: pytest.MonkeyPatch, hard: type[errors.BaseApiError]
) -> None:
    sends = capture_transport(monkeypatch, lambda _: hard("synthetic"))
    with pytest.raises(hard):
        asyncio.run(send_business(make_api(RetryConfig(fallback=RULE))))
    assert len(sends) == 1


def test_outer_validation_never_retries(monkeypatch: pytest.MonkeyPatch) -> None:
    from pydantic import ValidationError

    sends = capture_transport(monkeypatch, lambda _: {"code": 0, "data": [{}]})

    async def run() -> None:
        async with make_api(RetryConfig(response_error=RULE)) as api:
            await api.basic.Marketplaces()

    with pytest.raises(ValidationError):
        asyncio.run(run())
    assert len(sends) == 1


def test_independent_buckets(monkeypatch: pytest.MonkeyPatch) -> None:
    shared = RetryRule(max_retries=2, backoff_factor=2)
    api = make_api(RetryConfig(timeout=shared, server_error=shared))
    responses = iter([408, 503, 408, 503, SUCCESS])
    capture_transport(monkeypatch, lambda _: next(responses))
    sleep = AsyncMock()
    monkeypatch.setattr(api._transport, "_sleep_or_closed", sleep)
    assert asyncio.run(send_business(api)) == SUCCESS
    assert [call.args for call in sleep.await_args_list] == [(1,), (1,), (2,), (2,)]


@pytest.mark.parametrize("first_only", [True, False])
def test_shared_auth_progress(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, first_only: bool
) -> None:
    caplog.set_level(logging.DEBUG, logger="lingxingapi")
    api = make_api(
        RetryConfig(auth=RetryRule(max_retries=3, backoff_factor=2, error_log_after=2))
    )
    responses = iter([2001005, 0] if first_only else [2001005, 2001007, 2001003, 0])
    sends = capture_transport(
        monkeypatch,
        lambda send: (
            token_response()
            if send["url"] == route.AUTH_REFRESH_TOKEN
            else {"code": next(responses)}
        ),
    )
    sleep = AsyncMock()
    monkeypatch.setattr(api._transport, "_sleep_or_closed", sleep)
    assert asyncio.run(send_business(api)) == {"code": 0}
    assert [call.args for call in sleep.await_args_list] == (
        [] if first_only else [(1,), (2,)]
    )
    assert_signed_send(api, sends[2], NEXT_TOKEN)
    levels = [
        record.levelname for record in caplog.records if record.name == "lingxingapi"
    ]
    assert levels == (
        ["DEBUG"] if first_only else ["DEBUG", "WARNING", "ERROR", "INFO"]
    )


def test_auth_budget_survives_business_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    responses = iter([{"code": 2001007}, 408, {"code": 2001005}, {"code": 2001003}])
    sends = capture_transport(
        monkeypatch,
        lambda send: (
            token_response()
            if send["url"] == route.AUTH_REFRESH_TOKEN
            else next(responses)
        ),
    )
    api = make_api(
        RetryConfig(timeout=RULE, auth=RetryRule(max_retries=2, wait_seconds=0))
    )
    with pytest.raises(errors.AccessTokenExpiredError) as caught:
        asyncio.run(send_business(api))
    assert len(sends) == 5
    assert caught.value.__notes__[-1] == "重试次数: 3"


@pytest.mark.parametrize("threshold", [2, None])
def test_safe_retry_logs(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    threshold: int | None,
) -> None:
    caplog.set_level(logging.INFO, logger="lingxingapi")
    rule = RetryRule(max_retries=-1, error_log_after=threshold)
    api = make_api(RetryConfig(fallback=rule))
    monkeypatch.setattr(api._transport, "_sleep_or_closed", AsyncMock())
    responses = iter(
        [
            {"code": "private-code", "message": "private-message"},
            {"code": "１２x"},
            {"code": "oops"},
            *([429] * 40),
            SUCCESS,
        ]
    )
    sends = capture_transport(monkeypatch, lambda _: next(responses))
    url = route.Route("/safe?private-query#private-fragment", readonly=True)

    async def run() -> None:
        async with api:
            await api.basic._request_with_sign(
                "POST", url, {"id": "private-param"}, {"name": "private-body"}
            )

    asyncio.run(run())
    assert len(sends) == 44
    records = [record for record in caplog.records if record.name == "lingxingapi"]
    assert len(records) == 44
    assert all(not record.exc_info for record in records)
    assert all("/safe " in record.message for record in records)
    assert all(
        secret not in caplog.text
        for secret in ("private", TOKEN, "１２", "oops", APP_ID)
    )
    assert caplog.text.count("err_code=<invalid>") == 3
    assert "第 40 次/无限" in caplog.text
    assert "ApiLimitError err_code=429" in caplog.text
    assert records[1].levelno == logging.WARNING
    assert records[2].levelno == (logging.ERROR if threshold else logging.WARNING)
    assert records[-2].levelno == records[2].levelno
    assert records[-1].levelno == logging.INFO


@pytest.mark.parametrize("failure", [408, 429, 503, ClientConnectionError()])
@pytest.mark.parametrize("limit", [-1, 8, 1])
def test_token_retry_bound(
    monkeypatch: pytest.MonkeyPatch, failure: object, limit: int
) -> None:
    api = make_api(RetryConfig(fallback=RetryRule(max_retries=limit)))
    monkeypatch.setattr(api._transport, "_sleep_or_closed", AsyncMock())
    sends = capture_transport(
        monkeypatch,
        lambda send: {"code": 2001005} if send["url"] == BUSINESS_URL else failure,
    )
    with pytest.raises(errors.RequestError) as caught:
        asyncio.run(
            send_business(api, params={"id": "private"}, body={"name": "private"})
        )
    retries = 1 if limit == 1 else 3
    assert len(sends) == retries + 2
    assert caught.value.__notes__ == [f"重试次数: {retries}"]
    assert len({id(send["multipart_payload"]) for send in sends[1:]}) == retries + 1


@pytest.mark.parametrize(
    "failure",
    [
        404,
        {"code": -1},
        {"code": 0, "data": {}},
        b"invalid",
        errors.ApiProxyError("proxy"),
        {"code": 3001025},
    ],
)
def test_token_exclusions(monkeypatch: pytest.MonkeyPatch, failure: object) -> None:
    sends = capture_transport(monkeypatch, lambda _: failure)

    async def run() -> None:
        async with make_api(RetryConfig(fallback=RULE)) as api:
            await api.AccessToken()

    with pytest.raises(errors.BaseApiError):
        asyncio.run(run())
    assert len(sends) == 1


@pytest.mark.parametrize("code", [2001008, 2001009, 2001003])
@pytest.mark.parametrize("changed", [True, False])
def test_refresh_cleanup_and_context(
    monkeypatch: pytest.MonkeyPatch, changed: bool, code: int
) -> None:
    api = make_api()
    original = api._state.refresh_token

    def reply(send: dict[str, object]) -> dict[str, int]:
        if send["url"] == route.AUTH_REFRESH_TOKEN:
            if changed:
                api._state.refresh_token = "synthetic-new-cache"
            return {"code": code}
        return {"code": 2001002}

    sends = capture_transport(monkeypatch, reply)

    async def run() -> None:
        async with api:
            await api._transport._UpdateToken(expected_version=0)

    with pytest.raises(errors.AppIdOrSecretError) as caught:
        asyncio.run(run())
    assert len(sends) == 2
    assert caught.value.__context__ is None
    assert api._state.refresh_token == (
        "synthetic-new-cache" if changed else original if code == 2001003 else None
    )


@pytest.mark.parametrize("token", [False, True])
@pytest.mark.parametrize("cancel", [False, True])
@pytest.mark.parametrize("already_sent", [0, 1])
def test_interrupt_long_wait(
    monkeypatch: pytest.MonkeyPatch, token: bool, cancel: bool, already_sent: int
) -> None:
    api = make_api(
        RetryConfig(
            timeout=RULE, rate_limit=RetryRule(max_retries=-1, wait_seconds=3600)
        )
    )
    waiting = asyncio.Event()

    def reply(send: dict[str, object]) -> int:
        if len(sends) <= already_sent:
            return 408
        waiting.set()
        return 429

    sends = capture_transport(monkeypatch, reply)

    async def run() -> None:
        async with api:
            task = asyncio.create_task(
                api.AccessToken()
                if token
                else api.basic._request_with_sign("GET", BUSINESS_URL)
            )
            await asyncio.wait_for(waiting.wait(), timeout=1)
            assert api._state.token_lock.locked() is token
            if cancel:
                task.cancel()
            else:
                await api.close()
            with pytest.raises(
                asyncio.CancelledError if cancel else RuntimeError
            ) as caught:
                await asyncio.wait_for(task, timeout=1)
            if not cancel:
                assert str(caught.value) == "API client is closed"
            assert getattr(caught.value, "__notes__", []) == (
                ["重试次数: 1"] if already_sent else []
            )
            assert not api._state.token_lock.locked()

    asyncio.run(run())
    assert len(sends) == already_sent + 1


def test_persistent_token_buckets_are_independently_bounded(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    api = make_api(RetryConfig.persistent())
    sleep = AsyncMock()
    monkeypatch.setattr(api._transport, "_sleep_or_closed", sleep)
    responses = iter([408, 429, 500, ClientConnectionError()] * 3 + [408])
    sends = capture_transport(monkeypatch, lambda _: next(responses))

    async def run() -> None:
        async with api:
            await api.AccessToken()

    with pytest.raises(errors.ApiTimeoutError) as caught:
        asyncio.run(run())
    assert caught.value.__notes__ == ["重试次数: 12"]
    assert len(sends) == 13
    assert sleep.await_count == 12


def test_positive_backoff_expires_normally(monkeypatch: pytest.MonkeyPatch) -> None:
    responses = iter([408, SUCCESS])
    sends = capture_transport(monkeypatch, lambda _: next(responses))
    api = make_api(RetryConfig(timeout=RetryRule(max_retries=1, wait_seconds=0.001)))
    assert asyncio.run(send_business(api)) == SUCCESS
    assert len(sends) == 2


@pytest.mark.parametrize("url", [product_route.EDIT_PRODUCT, str(BUSINESS_URL)])
@pytest.mark.parametrize(
    "failure,expected",
    [
        (408, errors.ApiTimeoutError),
        (404, errors.ServerError),
        (b"invalid", errors.ResponseDataError),
        ({"code": -1}, errors.UnknownRequestError),
    ],
)
def test_write_fallback_sends_once(
    monkeypatch: pytest.MonkeyPatch, url: str, failure: object, expected: type[errors.BaseApiError]
) -> None:
    sends = capture_transport(monkeypatch, lambda _: failure)

    async def run() -> None:
        async with make_api(RetryConfig(fallback=RULE)) as api:
            await api.product._request_with_sign("POST", url)

    with pytest.raises(expected) as caught:
        asyncio.run(run())
    assert type(caught.value) is expected
    assert len(sends) == 1


def test_extract_data_missing_distinct_from_falsey_values() -> None:
    with pytest.raises(errors.ResponseDataError) as caught:
        parse_response_data(BUSINESS_URL, b'{"code":0}', extract_data=True)
    assert caught.value.__context__ is caught.value.__cause__ is None
    for value in (None, 0, []):
        raw = dumps({"code": 0, "data": value}).encode()
        result = parse_response_data(BUSINESS_URL, raw, extract_data=True)
        assert type(result) is type(value) and result == value


def test_public_flatten_success(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {"code": 0, "data": {"list": [], "total": 4}, "total": 1}
    sends = capture_transport(monkeypatch, lambda _: payload)

    async def run() -> None:
        async with make_api(RetryConfig(response_error=RULE)) as api:
            page = await api.product.ProductGlobalTags()
            assert page.data == [] and page.total_count == 4

    asyncio.run(run())
    assert len(sends) == 1


@pytest.mark.parametrize("inner", [None, [{"token": "synthetic"}], {"total": "bad", "token": "synthetic"}])
def test_public_flatten_failure_never_retries(monkeypatch: pytest.MonkeyPatch, inner: object) -> None:
    payload = {"code": 0, "data": inner, "total": 1}
    sends = capture_transport(monkeypatch, lambda _: payload)

    async def run() -> None:
        async with make_api(RetryConfig(response_error=RULE)) as api:
            await api.product.ProductGlobalTags()

    with pytest.raises(errors.ResponseDataError) as caught:
        asyncio.run(run())
    assert len(sends) == 1
    assert caught.value.__context__ is caught.value.__cause__ is None
    assert "synthetic" not in repr(caught.value.data)
    if inner is not None:
        assert "***" in repr(caught.value.data)


@pytest.mark.parametrize("token", [False, True])
@pytest.mark.parametrize("already_sent", [0, 1])
def test_cancel_in_flight(
    monkeypatch: pytest.MonkeyPatch, token: bool, already_sent: int
) -> None:
    api = make_api(RetryConfig(timeout=RULE))
    sending = asyncio.Event()

    async def reply(send: dict[str, object]) -> int:
        if len(sends) <= already_sent:
            return 408
        sending.set()
        await asyncio.Event().wait()
        raise AssertionError("在途请求应被取消")

    sends = capture_transport(monkeypatch, reply)

    async def run() -> None:
        async with api:
            task = asyncio.create_task(api.AccessToken() if token else api.basic.Marketplaces())
            await asyncio.wait_for(sending.wait(), timeout=1)
            assert api._state.token_lock.locked() is token
            task.cancel("external")
            with pytest.raises(asyncio.CancelledError) as caught:
                await task
            assert caught.value.args == ("external",)
            assert getattr(caught.value, "__notes__", []) == (
                ["重试次数: 1"] if already_sent else []
            )
            assert not api._state.token_lock.locked()

    asyncio.run(run())
    assert len(sends) == already_sent + 1
