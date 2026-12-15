from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from copy import deepcopy
from pydantic import BaseModel, ConfigDict, SecretStr, Field, ValidationError
from typing import Literal, TypeAlias, TypeVar
from orjson import loads as _orjson_loads
from Crypto.Cipher._mode_ecb import EcbMode
from aiohttp_socks import ProxyConnector
from aiohttp import TCPConnector, ClientTimeout, ClientSession, FormData
from multidict import CIMultiDict
from lingxingapi import utils, errors
from lingxingapi.base import route, schema
from lingxingapi.base.route import Route

# Type Aliases ---------------------------------------------------------------------------------------------------------
REQUEST_METHOD = Literal["GET", "POST", "PUT", "DELETE"]
_JSONValue: TypeAlias = (
    str | int | float | bool | None | list["_JSONValue"] | dict[str, "_JSONValue"]
)
_RequestError = TypeVar("_RequestError", bound=BaseException)


class _ClientState:
    """同一客户端及其业务模块共享的连接与令牌状态。"""

    def __init__(self) -> None:
        self.closed = False
        self.session: ClientSession | None = None
        self.access_token: str | None = None
        self.refresh_token: str | None = None
        self.token_version: int = 0
        self._token_lock: asyncio.Lock | None = None
        self._token_loop: asyncio.AbstractEventLoop | None = None

    @property
    def token_lock(self) -> asyncio.Lock:
        """令牌操作在当前事件循环内共用一把锁。"""
        loop = asyncio.get_running_loop()
        if self._token_loop is not loop:
            if self._token_loop is not None and (
                self._token_loop.is_running()
                or self._token_lock.locked()
                or (self.session is not None and not self.session.closed)
            ):
                raise RuntimeError("API 客户端仍在其他事件循环中使用，请先关闭会话")
            self._token_lock = asyncio.Lock()
            self._token_loop = loop
        return self._token_lock


class RetryRule(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    max_retries: int = Field(default=0, strict=True, ge=0)
    wait_seconds: float = Field(default=1.0, strict=True, ge=0, allow_inf_nan=False)


class RetryConfig(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    rate_limit: RetryRule = RetryRule()
    server_error: RetryRule = RetryRule()
    network: RetryRule = RetryRule()
    auth_max_retries: int = Field(default=2, strict=True, ge=0, le=10)


@dataclass(frozen=True, slots=True)
class _Credentials:
    app_id: str = field(repr=False)
    app_cipher: EcbMode = field(repr=False)
    app_secret: SecretStr = field(repr=False)


def parse_response_data(
    url: str,
    res_data: bytes,
    extract_data: bool = False,
) -> _JSONValue:
    """解析并验证响应，按需提取 `data` 字段。

    :param url `<'str'>`: 对应业务请求路径, 用于构建错误信息
    :param res_data `<'bytes'>`: 原始响应数据
    :param extract_data `<'bool'>`: 是否提取响应数据中的 `data` 字段
    :returns `<'dict/list'>`: 返回解析并验证后的响应数据中的 `data` 字段
    """
    # 解析响应数据
    try:
        data: dict = _orjson_loads(res_data)
    except ValueError:
        raise errors.ResponseDataError(
            "响应数据解析错误, 可能不是有效的JSON格式", url
        ) from None

    # 验证响应数据
    if not isinstance(data, dict):
        raise errors.ResponseDataError("响应根必须为对象", url)
    code = data.get("code")
    if type(code) not in (int, str):
        raise errors.ResponseDataError("响应数据错误, code 字段不是整数", url, data)

    if code == 1:
        if data.get("msg") == "服务内部错误":
            raise errors.InternalServerError(
                "领星 API 服务器发生内部错误", url, data, code
            )
        # 特定路由返回code=1, 但success=True的情况, 视为成功
        if isinstance(url, Route) and url.allow_code1 and data.get("success") is True:
            pass
        # 未知错误码
        else:
            raise errors.UnknownRequestError("未知的 api 错误", url, data, code)

    elif code not in (0, "200"):
        try:
            errno: int = int(code)
        except ValueError:
            raise errors.ResponseDataError(
                "响应数据错误, code 字段不是整数", url, data, code
            ) from None

        # 常见错误码
        if errno == 2001003:
            raise errors.AccessTokenExpiredError(
                "access token 过期, 请重新获取", url, data, code
            )
        if errno == 2001008:
            raise errors.RefreshTokenExpiredError(
                "refresh token过期, 请重新获取", url, data, code
            )
        if errno == 2001007:
            raise errors.SignatureExpiredError(
                "签名过期, 请重新发起请求", url, data, code
            )
        if errno == 3001008:
            raise errors.TooManyRequestsError("接口请求太频繁触发限流", url, data, code)
        if errno == 103:
            raise errors.ApiLimitError("请求速率过高导致被限流拦截", url, data, code)

        # 其他错误码
        if errno in (400, 405):
            raise errors.InvalidApiUrlError(
                "请求 url 或 params 不正确", url, data, code
            )
        if errno in (100, 500):
            raise errors.InternalServerError(
                "领星 API 服务器发生内部错误", url, data, code
            )
        if errno == 2001001:
            raise errors.AppIdOrSecretError(
                "appId 不存在, 请检查值有效性", url, data, code
            )
        if errno == 1001:
            raise errors.AppIdOrSecretError(
                "appSecret 中可能有特殊字符", url, data, code
            )
        if errno == 2001002:
            raise errors.AppIdOrSecretError(
                "appSecret 不正确, 请检查值有效性", url, data, code
            )
        if errno == 2001013:
            raise errors.AppIdOrSecretError(
                "领星应用认证失败，请检查 App ID 和 App Secret 是否有效或已过期。",
                url,
                data,
                code,
            )
        if errno == 2001004:
            raise errors.UnauthorizedApiError(
                "请求的 api 被未授权, 请联系领星确认", url, data, code
            )
        if errno == 401:
            raise errors.UnauthorizedApiError(
                "api 授权被禁用, 请检查授权状态", url, data, code
            )
        if errno == 403:
            raise errors.UnauthorizedApiError(
                "api 授权失效, 请检查授权状态", url, data, code
            )
        if errno == 2001005:
            raise errors.InvalidAccessTokenError(
                "access token 不正确, 请检查有效性", url, data, code
            )
        if errno == 2001009:
            raise errors.InvalidRefreshTokenError(
                "refresh token 不正确, 请检查有效性", url, data, code
            )
        if errno == 2001006:
            raise errors.InvalidSignatureError(
                "接口签名不正确, 请检查生成签名的正确性", url, data, code
            )
        if errno == 102:
            raise errors.InvalidParametersError("参数不合法", url, data, code)
        if errno == 3001001:
            raise errors.InvalidParametersError(
                "必传鉴权参数缺失；URL Query 需包含 app_key、timestamp、sign，请求头需为 Authorization: Bearer <access_token>",
                url, data, code,
            )
        if errno == 3001022:
            raise errors.InvalidParametersError(
                "鉴权请求头与 Query token 不一致，请仅通过 Authorization: Bearer 传递 token",
                url,
                data,
                code,
            )
        if errno == 3001025:
            raise errors.InvalidParametersError(
                "Authorization 必须为单个有效的 Bearer 凭据",
                url,
                data,
                code,
            )
        if errno == 3001002:
            raise errors.UnauthorizedRequestIpError(
                "发起请求的 ip 未加入领星 api 白名单", url, data, code
            )
        # 非法请求?
        if errno == 104:
            raise errors.InternalServerError(
                "领星 API 服务器发生内部错误: 非法请求", url, data, code
            )
        # app not exist?
        if errno == 3001004:
            raise errors.InternalServerError(
                "领星 API 服务器发生内部错误: app 不存在", url, data, code
            )
        # listing 服务相关错误码
        if isinstance(msg := data.get("message"), str) and msg.startswith(
            "请求listing服务失败"
        ):
            raise errors.InternalServerError(
                "领星 API 服务器发生内部错误: 请求listing服务失败", url, data, code
            )
        # 业务处理失败
        if isinstance(url, Route) and errno in url.business_error_codes:
            raise errors.BusinessOperationError("业务处理失败", url, data, code)
        # 未知错误码
        raise errors.UnknownRequestError("未知的 api 错误", url, data, code)

    # 是否成功 (特殊返回检查情况)
    if not data.get("success", True):
        raise errors.InvalidParametersError("参数不合法", url, data, code)

    # 返回响应数据
    return data if not extract_data else _extract_data(data, url, code)


def _extract_data(
    res_data: dict[str, _JSONValue], url: str, code: object = None
) -> _JSONValue:
    """(internal) 提取响应数据中的 `data` 字段

    :param res_data `<'dict'>`: 原始响应数据
    :param url `<'str'>`: 对应业务请求路径, 用于构建错误信息
    :param code `<'int'>`: 可选的状态码, 用于构建错误信息
    :returns `<'dict'>`: 返回解析并验证后的响应数据中的 `data` 字段
    """
    try:
        return res_data["data"]
    except KeyError:
        raise errors.ResponseDataError(
            "响应数据错误, 缺少 data 字段", url, res_data, code
        ) from None


def _parse_token(url: str, raw: bytes) -> schema.Token:
    # 令牌端点不回显任何服务端文本，包括错误消息和校验器的 input。
    try:
        payload = _orjson_loads(raw)
    except ValueError:
        raise errors.ResponseDataError("token decode HTTP 200", url) from None
    if not isinstance(payload, dict):
        raise errors.ResponseDataError("token extract HTTP 200", url)
    code = payload.get("code")
    try:
        if type(code) not in (int, str):
            raise ValueError
        number = int(code)
    except ValueError:
        raise errors.ResponseDataError("token extract HTTP 200 code", url) from None
    if code not in (0, "200") or not payload.get("success", True):
        try:
            parse_response_data(url, raw)
        except errors.BaseApiError as exc:
            raise type(exc)("token extract HTTP 200", url, err_code=number) from None
    if "data" not in payload:
        raise errors.ResponseDataError(
            "token extract HTTP 200 data", url, err_code=number
        )
    try:
        return schema.Token.model_validate(payload["data"])
    except ValidationError as exc:
        locations = [item["loc"] for item in exc.errors(include_input=False)]
        raise errors.ResponseDataError(
            "token validate HTTP 200", url, locations, number
        ) from None


class _Transport:
    def __init__(
        self,
        credentials: _Credentials,
        retry: RetryConfig,
        timeout: ClientTimeout,
        max_tcp_connections: int,
        proxy_connector: ProxyConnector | None,
    ) -> None:
        self.state = _ClientState()
        self.credentials = credentials
        self.retry = retry
        self._timeout = timeout
        self._max_tcp_connections = max_tcp_connections
        self._proxy_connector = proxy_connector
        self._closing: asyncio.Task[None] | None = None

    def ensure_open(self) -> None:
        if self.state.closed:
            raise RuntimeError("API client is closed")

    async def close(self) -> None:
        self.state.closed = True
        session = self.state.session
        if session is not None:
            self.state.session = None
            self._closing = asyncio.create_task(session.close())
        if self._closing is not None:
            await asyncio.shield(self._closing)

    def _session(self) -> ClientSession:
        self.ensure_open()
        _ = self.state.token_lock  # 检查事件循环归属
        if self.state.session is None or self.state.session.closed:
            connector = self._proxy_connector or TCPConnector(
                limit=self._max_tcp_connections
            )
            self.state.session = ClientSession(
                route.API_SERVER,
                headers={"Content-Type": "application/json"},
                timeout=self._timeout,
                connector=connector,
            )
        return self.state.session

    async def _send(self, method: REQUEST_METHOD, url: str, **options: object) -> bytes:
        try:
            async with self._session().request(
                method, url, allow_redirects=False, **options
            ) as response:
                status = response.status
                if status == 429:
                    raise errors.ApiLimitError(
                        "领星API请求被限流", url, err_code=status
                    )
                if 500 <= status < 600:
                    raise errors.InternalServerError(
                        "领星API服务器内部错误", url, err_code=status
                    )
                if status != 200:
                    raise errors.ServerError(
                        "领星API服务器响应错误", url, err_code=status
                    )
                return await response.read()
        except (TimeoutError, errors.ProxyTimeoutError):
            raise errors.ApiTimeoutError("请求超时", url) from None
        except (
            errors.ClientConnectionError,
            errors.ProxyConnectionError,
            errors.ClientPayloadError,
        ):
            raise errors.InternetConnectionError("网络连接错误", url) from None

    async def _AccessToken(self) -> schema.Token:
        return await self._request_token(
            route.AUTH_GET_TOKEN,
            "appSecret",
            self.credentials.app_secret.get_secret_value(),
        )

    async def _RefreshToken(self, refresh_token: str) -> schema.Token:
        return await self._request_token(
            route.AUTH_REFRESH_TOKEN, "refreshToken", refresh_token
        )

    async def _request_token(self, url: str, key: str, value: str) -> schema.Token:
        form = FormData()
        form.add_field("appId", self.credentials.app_id, content_type="text/plain")
        form.add_field(key, value, content_type="text/plain")
        payload = form()
        raw = await self._send(
            "POST", url, data=payload, headers={"Content-Type": payload.content_type}
        )
        token = _parse_token(url, raw)
        self.ensure_open()
        self.state.access_token = token.access_token
        self.state.refresh_token = token.refresh_token
        self.state.token_version += 1
        return token

    async def _UpdateToken(self, *, expected_version: int) -> None:
        self.ensure_open()
        async with self.state.token_lock:
            self.ensure_open()
            if self.state.token_version != expected_version:
                return
            if self.state.refresh_token is not None:
                try:
                    await self._RefreshToken(self.state.refresh_token)
                    return
                except errors.TokenError:
                    pass
            await self._AccessToken()

    @staticmethod
    def _add_request_notes(
        err: _RequestError,
        params: dict[str, object] | None,
        body: dict[str, object] | None,
        retry_count: int,
        *,
        include_params_in_notes: bool = True,
    ) -> _RequestError:
        """向异常对象添加请求上下文信息。"""

        if include_params_in_notes and params is not None:
            err.add_note("请求参数: %r" % (errors._redact_diagnostic(params),))
        if body is not None:
            err.add_note("请求实体: %r" % (errors._redact_diagnostic(body),))
        if retry_count > 0:
            err.add_note("重试次数: %d" % retry_count)
        return err

    async def _request_with_sign(
        self,
        method: REQUEST_METHOD,
        url: str,
        params: dict[str, object] | None = None,
        body: dict[str, object] | None = None,
        headers: dict[str, str] | CIMultiDict[str] | None = None,
        extract_data: bool = False,
    ) -> _JSONValue:
        self.ensure_open()
        params = deepcopy(params or {})
        body = deepcopy(body)
        headers = CIMultiDict(headers or {})
        for values in (params, body or {}):
            if any(
                str(key).casefold() in {"access_token", "refresh_token", "sign"}
                for key in values
            ):
                raise errors.InvalidParametersError("业务参数包含鉴权字段", url)
        if self.state.access_token is None:
            await self._UpdateToken(expected_version=self.state.token_version)

        readonly = isinstance(url, Route) and url.readonly
        counts = {"network": 0, "server_error": 0, "rate_limit": 0}
        auth_count = 0
        budget = self.retry.auth_max_retries
        if readonly:
            budget += sum(getattr(self.retry, key).max_retries for key in counts)
        for attempt in range(budget + 1):
            self.ensure_open()
            version = self.state.token_version
            token = self.state.access_token
            query = {
                **deepcopy(params),
                "app_key": self.credentials.app_id,
                "timestamp": utils.now_ts(),
            }
            request_body = deepcopy(body)
            sign_input = {**query, **(request_body or {}), "access_token": token}
            query["sign"] = utils.generate_sign(sign_input, self.credentials.app_cipher)
            request_headers = headers.copy()
            request_headers["Authorization"] = f"Bearer {token}"
            try:
                raw = await self._send(
                    method,
                    url,
                    params=query,
                    json=request_body,
                    headers=request_headers,
                )
                return parse_response_data(url, raw, extract_data)
            except (
                errors.AccessTokenExpiredError,
                errors.SignatureExpiredError,
            ) as exc:
                if auth_count >= self.retry.auth_max_retries:
                    raise self._add_request_notes(exc, params, body, attempt) from None
                auth_count += 1
                if isinstance(exc, errors.AccessTokenExpiredError):
                    await self._UpdateToken(expected_version=version)
            except errors.BaseApiError as exc:
                if isinstance(exc, errors.ApiLimitError):
                    key = "rate_limit"
                elif isinstance(exc, errors.InternalServerError):
                    key = "server_error"
                elif isinstance(
                    exc, (errors.InternetConnectionError, errors.ApiTimeoutError)
                ):
                    key = "network"
                else:
                    raise self._add_request_notes(exc, params, body, attempt) from None
                rule = getattr(self.retry, key)
                if not readonly or counts[key] >= rule.max_retries:
                    raise self._add_request_notes(exc, params, body, attempt) from None
                counts[key] += 1
                await asyncio.sleep(rule.wait_seconds)
        raise AssertionError("retry budget exhausted")


_Model = TypeVar("_Model", bound=BaseModel)


class BaseAPI:
    """业务板块共享传输，生命周期由 API 管理。"""

    def __init__(self, transport: _Transport) -> None:
        self._transport = transport

    @property
    def _state(self) -> _ClientState:
        return self._transport.state

    async def _request_with_sign(
        self,
        method: REQUEST_METHOD,
        url: str,
        params: dict[str, object] | None = None,
        body: dict[str, object] | None = None,
        headers: dict[str, str] | CIMultiDict[str] | None = None,
        extract_data: bool = False,
    ) -> _JSONValue:
        return await self._transport._request_with_sign(
            method, url, params, body, headers, extract_data
        )

    @staticmethod
    def _validate_params(param_cls: type[_Model], args: object, url: str) -> _Model:
        try:
            return param_cls.model_validate(args)
        except ValidationError as exc:
            details = [
                (item["loc"], item["type"]) for item in exc.errors(include_input=False)
            ]
            try:
                sensitive = errors._has_sensitive_key(args) or any(
                    str(part).casefold() in errors._SENSITIVE
                    for loc, _ in details
                    for part in loc
                )
            except Exception:
                sensitive = True
            if sensitive:
                raise errors.InvalidParametersError("参数校验失败", url) from None
            raise errors.InvalidParametersError("参数校验失败", url, details) from exc
        except Exception:
            raise errors.InvalidParametersError("参数校验失败", url) from None
