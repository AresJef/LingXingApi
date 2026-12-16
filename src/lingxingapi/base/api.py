from __future__ import annotations

import asyncio
import logging
import math
import random
import re
import sys
from copy import deepcopy
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Literal, Self, TypeAlias, TypeVar, cast
from urllib.parse import urlsplit

from aiohttp import ClientConnectionError, ClientPayloadError, ClientSession, ClientTimeout, FormData, TCPConnector
from aiohttp.payload import Payload
from aiohttp_socks import ProxyConnectionError, ProxyConnector, ProxyError, ProxyTimeoutError
from Crypto.Cipher._mode_ecb import EcbMode
from multidict import CIMultiDict
from orjson import loads as _orjson_loads
from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError, model_validator

from lingxingapi import errors, utils
from lingxingapi.base import route, schema
from lingxingapi.base.route import Route

if TYPE_CHECKING:
    from yarl import Query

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
        self._close_event: asyncio.Event | None = None

    def _bind_loop(self, closing: asyncio.Task[None] | None = None) -> None:
        loop = asyncio.get_running_loop()
        if (
            closing is not None and not closing.done() and closing.get_loop() is not loop
        ) or (
            self._token_loop is not None
            and self._token_loop is not loop
            and (
                self._token_loop.is_running()
                or (self._token_lock is not None and self._token_lock.locked())
                or (self.session is not None and not self.session.closed)
            )
        ):
            raise RuntimeError("API 客户端仍在其他事件循环中使用，请先关闭会话")
        if self._token_loop is not loop:
            self._token_lock = asyncio.Lock()
            self._token_loop = loop
            self._close_event = asyncio.Event()
            if self.closed:
                self._close_event.set()

    @property
    def token_lock(self) -> asyncio.Lock:
        self._bind_loop()
        assert self._token_lock is not None
        return self._token_lock

    @property
    def close_event(self) -> asyncio.Event:
        self._bind_loop()
        assert self._close_event is not None
        return self._close_event

    def mark_closed(self, closing: asyncio.Task[None] | None) -> None:
        self._bind_loop(closing)
        self.closed = True
        if self._close_event is not None:
            self._close_event.set()


class RetryRule(BaseModel):
    """单类故障的不可变重试规则，次数不含首次发送。

    max_retries 为 0 时关闭重试，-1 表示无限。首次等待 wait_seconds 秒，
    之后按 backoff_factor 倍增（None 或 1 表示固定），由 max_wait_seconds
    封顶。无限重试必须有正等待，指数退避还必须指定上限。有限次固定等待可为零。
    jitter 在每次等待上限的半值到全值间均匀取样，不改变下一轮的计算基数。
    超过 error_log_after 次后告警升级为错误，None 表示不升级。
    """

    model_config = ConfigDict(frozen=True, extra="forbid")
    max_retries: int = Field(default=0, strict=True, ge=-1)
    wait_seconds: float = Field(default=1.0, strict=True, ge=0, allow_inf_nan=False)
    backoff_factor: float | None = Field(
        default=None, strict=True, ge=1.0, allow_inf_nan=False
    )
    max_wait_seconds: float | None = Field(
        default=None, strict=True, ge=0, allow_inf_nan=False
    )
    jitter: bool = Field(default=False, strict=True)
    error_log_after: int | None = Field(default=20, strict=True, ge=1)

    @model_validator(mode="after")
    def _validate_wait(self) -> Self:
        if (
            self.max_wait_seconds is not None
            and self.max_wait_seconds < self.wait_seconds
        ):
            raise ValueError("等待上限不能小于初始等待")
        if self.max_retries == -1 and self.wait_seconds == 0:
            raise ValueError("无限重试需要正等待时间")
        if self.backoff_factor is None or self.backoff_factor == 1:
            return self
        if self.wait_seconds == 0:
            raise ValueError("指数退避需要正等待时间")
        if self.max_wait_seconds is None:
            if self.max_retries == -1:
                raise ValueError("无限指数退避必须设置等待上限")
            if self.max_retries > 1:
                try:
                    last = self.wait_seconds * self.backoff_factor ** (
                        self.max_retries - 1
                    )
                except OverflowError:
                    last = math.inf
                if not math.isfinite(last):
                    raise ValueError("指数退避溢出，请设置等待上限")
        return self

    def _cap(self, retry_index: int) -> float:
        """从零开始计算本轮未抖动的等待上限。"""
        if self.wait_seconds == 0:
            return 0.0
        if self.backoff_factor is None or self.backoff_factor == 1:
            return self.wait_seconds
        limit = (
            self.max_wait_seconds
            if self.max_wait_seconds is not None
            else sys.float_info.max
        )
        try:
            return min(limit, self.wait_seconds * self.backoff_factor**retry_index)
        except OverflowError:
            return limit

    def _wait(self, retry_index: int) -> float:
        cap = self._cap(retry_index)
        return random.uniform(cap / 2, cap) if self.jitter else cap


class _Unset:
    """区分省略预设参数和显式指定 None。"""


_UNSET = _Unset()
_LOG = logging.getLogger("lingxingapi")
_TRANSIENT: dict[type[errors.BaseApiError], str] = {
    errors.ApiLimitError: "rate_limit",
    errors.ApiTimeoutError: "timeout",
    errors.InternetConnectionError: "connection",
    errors.InternalServerError: "server_error",
}
_BUSINESS: dict[type[errors.BaseApiError], str] = {
    **_TRANSIENT,
    errors.ServerError: "http_error",
    errors.ResponseDataError: "response_error",
    errors.UnknownRequestError: "unknown_error",
}


class RetryConfig(BaseModel):
    """客户端共享的不可变重试配置，默认业务重试全部关闭。

    只读路由按限流、超时（含 HTTP 408）、连接、服务内部错误、其他 HTTP
    错误、传输循环内的响应解析错误和未知错误独立计次。外层模型校验、
    参数错误（含 3001022、3001025）、代理配置、权限和业务操作错误均不重试。
    令牌请求仅使用前四类，每类最多重试 3 次。推荐交互查询用 recommended，
    长期后台任务用 persistent。写路由和普通路径不做业务重试。

    auth 独立控制 2001003、2001005 的刷新和 2001007 的重签，三者共享
    0 到 10 次额度，默认 2 次。首次立即重发，第二次起退避。写接口若要求
    业务单发，请传 auth=RetryRule(max_retries=0)，冷启动仍可能请求令牌。
    """

    model_config = ConfigDict(frozen=True, extra="forbid")
    rate_limit: RetryRule | None = None
    timeout: RetryRule | None = None
    connection: RetryRule | None = None
    server_error: RetryRule | None = None
    http_error: RetryRule | None = None
    response_error: RetryRule | None = None
    unknown_error: RetryRule | None = None
    fallback: RetryRule = RetryRule()
    auth: RetryRule = RetryRule(max_retries=2, wait_seconds=1.0)

    @model_validator(mode="after")
    def _validate_auth(self) -> Self:
        if not 0 <= self.auth.max_retries <= 10:
            raise ValueError("鉴权重试次数必须在 0 到 10 之间")
        return self

    def resolve(self, category: str) -> RetryRule:
        """解析七个业务分类或 auth，未知分类抛出 ValueError。

        fallback 仅作用于值为 None 的业务分类，不覆盖显式关闭的规则或 auth。
        """
        if category == "auth":
            return self.auth
        if category not in _BUSINESS.values():
            raise ValueError("未知重试分类")
        rule: RetryRule | None = getattr(self, category)
        return self.fallback if rule is None else rule

    @classmethod
    def recommended(
        cls,
        *,
        rate_limit: RetryRule | None | _Unset = _UNSET,
        timeout: RetryRule | None | _Unset = _UNSET,
        connection: RetryRule | None | _Unset = _UNSET,
        server_error: RetryRule | None | _Unset = _UNSET,
        http_error: RetryRule | None | _Unset = _UNSET,
        response_error: RetryRule | None | _Unset = _UNSET,
        unknown_error: RetryRule | None | _Unset = _UNSET,
        auth: RetryRule | _Unset = _UNSET,
        fallback: RetryRule | _Unset = _UNSET,
    ) -> Self:
        """适合交互查询。限流最多重试 10 次，超时、连接和服务内部错误各 5 次。

        解析错误最多重试 3 次，鉴权共享 3 次额度。开启的规则使用封顶指数退避和抖动。
        其他 HTTP 错误及未知错误显式关闭。省略参数保留预设，业务分类传 None
        才继承 fallback。写请求仍只允许鉴权重发，令牌传输每类最多重试 3 次。
        """
        transient = RetryRule(
            max_retries=5,
            wait_seconds=1.0,
            backoff_factor=2.0,
            max_wait_seconds=30.0,
            jitter=True,
        )
        return cls(
            rate_limit=RetryRule(
                max_retries=10, backoff_factor=1.5, max_wait_seconds=10.0, jitter=True
            )
            if isinstance(rate_limit, _Unset)
            else rate_limit,
            timeout=transient if isinstance(timeout, _Unset) else timeout,
            connection=transient if isinstance(connection, _Unset) else connection,
            server_error=transient
            if isinstance(server_error, _Unset)
            else server_error,
            http_error=RetryRule() if isinstance(http_error, _Unset) else http_error,
            response_error=RetryRule(
                max_retries=3, backoff_factor=2.0, max_wait_seconds=10.0, jitter=True
            )
            if isinstance(response_error, _Unset)
            else response_error,
            unknown_error=RetryRule()
            if isinstance(unknown_error, _Unset)
            else unknown_error,
            auth=RetryRule(
                max_retries=3, backoff_factor=2.0, max_wait_seconds=5.0, jitter=True
            )
            if isinstance(auth, _Unset)
            else auth,
            fallback=RetryRule() if isinstance(fallback, _Unset) else fallback,
        )

    @classmethod
    def persistent(
        cls,
        *,
        rate_limit: RetryRule | None | _Unset = _UNSET,
        timeout: RetryRule | None | _Unset = _UNSET,
        connection: RetryRule | None | _Unset = _UNSET,
        server_error: RetryRule | None | _Unset = _UNSET,
        http_error: RetryRule | None | _Unset = _UNSET,
        response_error: RetryRule | None | _Unset = _UNSET,
        unknown_error: RetryRule | None | _Unset = _UNSET,
        auth: RetryRule | _Unset = _UNSET,
        fallback: RetryRule | _Unset = _UNSET,
    ) -> Self:
        """适合允许长期等待的后台只读任务。限流、超时、连接和服务内部错误无限重试。

        解析错误最多重试 5 次，鉴权共享 5 次额度。开启的规则使用封顶指数退避和抖动。
        其他 HTTP 错误及未知错误显式关闭。省略参数保留预设，业务分类传 None
        才继承 fallback。写请求仍只允许鉴权重发，令牌传输每类最多重试 3 次。
        """
        transient = RetryRule(
            max_retries=-1,
            wait_seconds=2.0,
            backoff_factor=2.0,
            max_wait_seconds=30.0,
            jitter=True,
        )
        return cls(
            rate_limit=RetryRule(
                max_retries=-1,
                backoff_factor=1.5,
                max_wait_seconds=10.0,
                jitter=True,
                error_log_after=30,
            )
            if isinstance(rate_limit, _Unset)
            else rate_limit,
            timeout=transient if isinstance(timeout, _Unset) else timeout,
            connection=RetryRule(
                max_retries=-1,
                wait_seconds=2.0,
                backoff_factor=2.0,
                max_wait_seconds=60.0,
                jitter=True,
            )
            if isinstance(connection, _Unset)
            else connection,
            server_error=transient
            if isinstance(server_error, _Unset)
            else server_error,
            http_error=RetryRule() if isinstance(http_error, _Unset) else http_error,
            response_error=RetryRule(
                max_retries=5,
                wait_seconds=2.0,
                backoff_factor=2.0,
                max_wait_seconds=30.0,
                jitter=True,
            )
            if isinstance(response_error, _Unset)
            else response_error,
            unknown_error=RetryRule()
            if isinstance(unknown_error, _Unset)
            else unknown_error,
            auth=RetryRule(
                max_retries=5, backoff_factor=2.0, max_wait_seconds=10.0, jitter=True
            )
            if isinstance(auth, _Unset)
            else auth,
            fallback=RetryRule() if isinstance(fallback, _Unset) else fallback,
        )


def _log_retry(
    url: str,
    exc: errors.BaseApiError,
    category: str,
    rule: RetryRule,
    count: int,
    limit: int,
    wait: float,
) -> None:
    code = exc.err_code
    if (
        code is not None
        and type(code) is not int
        and not (type(code) is str and re.fullmatch(r"[+-]?[0-9]+", code))
    ):
        code = "<invalid>"
    level = logging.WARNING
    if category == "auth" and count == 1:
        level = logging.DEBUG
    elif rule.error_log_after is not None and count > rule.error_log_after:
        level = logging.ERROR
    progress = f"第 {count} 次/无限" if limit == -1 else f"第 {count}/{limit} 次"
    _LOG.log(
        level,
        "请求重试 %s %s %s err_code=%s %s 等待 %g 秒",
        category,
        urlsplit(url).path,
        type(exc).__name__,
        code,
        progress,
        wait,
    )


@dataclass(frozen=True, slots=True)
class _Credentials:
    app_id: str = field(repr=False)
    app_cipher: EcbMode = field(repr=False)
    app_secret: SecretStr = field(repr=False)


_ERROR_CODE_MAP: dict[int, tuple[type[errors.BaseApiError], str]] = {
    100: (errors.InternalServerError, "领星 API 服务器发生内部错误"),
    102: (errors.InvalidParametersError, "参数不合法"),
    103: (errors.ApiLimitError, "请求速率过高导致被限流拦截"),
    104: (errors.InternalServerError, "领星 API 服务器发生内部错误: 非法请求"),
    400: (errors.InvalidApiUrlError, "请求 url 或 params 不正确"),
    401: (errors.UnauthorizedApiError, "api 授权被禁用, 请检查授权状态"),
    403: (errors.UnauthorizedApiError, "api 授权失效, 请检查授权状态"),
    405: (errors.InvalidApiUrlError, "请求 url 或 params 不正确"),
    500: (errors.InternalServerError, "领星 API 服务器发生内部错误"),
    1001: (errors.AppIdOrSecretError, "appSecret 中可能有特殊字符"),
    2001001: (errors.AppIdOrSecretError, "appId 不存在, 请检查值有效性"),
    2001002: (errors.AppIdOrSecretError, "appSecret 不正确, 请检查值有效性"),
    2001003: (errors.AccessTokenExpiredError, "access token 过期, 请重新获取"),
    2001004: (errors.UnauthorizedApiError, "请求的 api 被未授权, 请联系领星确认"),
    2001005: (errors.InvalidAccessTokenError, "access token 不正确, 请检查有效性"),
    2001006: (errors.InvalidSignatureError, "接口签名不正确, 请检查生成签名的正确性"),
    2001007: (errors.SignatureExpiredError, "签名过期, 请重新发起请求"),
    2001008: (errors.RefreshTokenExpiredError, "refresh token过期, 请重新获取"),
    2001009: (errors.InvalidRefreshTokenError, "refresh token 不正确, 请检查有效性"),
    2001013: (
        errors.AppIdOrSecretError,
        "领星应用认证失败，请检查 App ID 和 App Secret 是否有效或已过期。",
    ),
    3001001: (
        errors.InvalidParametersError,
        "必传鉴权参数缺失；URL Query 需包含 app_key、timestamp、sign，请求头需为 Authorization: Bearer <access_token>",
    ),
    3001002: (errors.UnauthorizedRequestIpError, "发起请求的 ip 未加入领星 api 白名单"),
    3001004: (errors.InternalServerError, "领星 API 服务器发生内部错误: app 不存在"),
    3001008: (errors.TooManyRequestsError, "接口请求太频繁触发限流"),
    3001022: (
        errors.InvalidParametersError,
        "鉴权请求头与 Query token 不一致，请仅通过 Authorization: Bearer 传递 token",
    ),
    3001025: (
        errors.InvalidParametersError,
        "Authorization 必须为单个有效的 Bearer 凭据",
    ),
}


def parse_response_data(
    url: str,
    res_data: bytes,
    extract_data: bool = False,
) -> _JSONValue:
    """解析并验证响应，按需提取 `data` 字段。

    Args:
        url: 请求路径，路由对象还提供响应分类策略。
        res_data: 原始 JSON 响应字节。
        extract_data: 是否仅返回 `data` 字段。

    Returns:
        默认返回完整响应封套。指定 `extract_data=True` 时返回 `data`，
        其值可以是任意 JSON 值。
    """
    # 解析响应数据
    try:
        data = _orjson_loads(res_data)
    except ValueError:
        data = ...
    if data is ...:
        raise errors.ResponseDataError(
            "响应数据解析错误, 可能不是有效的JSON格式", url=url
        )

    # 验证响应数据
    if not isinstance(data, dict):
        raise errors.ResponseDataError("响应根必须为对象", url=url)
    code = data.get("code")
    if isinstance(code, bool) or not isinstance(code, (int, str)):
        raise errors.ResponseDataError("响应数据错误, code 字段不是整数", url=url, data=data)

    try:
        errno = int(code)
    except ValueError:
        errno = None
    if errno is None:
        raise errors.ResponseDataError(
            "响应数据错误, code 字段不是整数", url=url, data=data, err_code=code
        )

    failure = _response_error(url, data, code, errno)
    if failure is not None:
        error_type, message = failure
        raise error_type(message, url=url, data=data, err_code=code)

    # 返回响应数据
    return data if not extract_data else _extract_data(data, url, code)


def _response_error(
    url: str, data: dict[str, _JSONValue], code: int | str, errno: int
) -> tuple[type[errors.BaseApiError], str] | None:
    """共享错误分类，令牌端点只取异常类型，不传递响应原文。"""
    if code == 1:
        if data.get("msg") == "服务内部错误":
            return errors.InternalServerError, "领星 API 服务器发生内部错误"
        # 特定路由返回code=1, 但success=True的情况, 视为成功
        if isinstance(url, Route) and url.allow_code1 and data.get("success") is True:
            return None
        return errors.UnknownRequestError, "未知的 api 错误"

    if code not in (0, "200"):
        failure = _ERROR_CODE_MAP.get(errno)
        if failure is not None:
            return failure
        # listing 服务相关错误码
        if isinstance(msg := data.get("message"), str) and msg.startswith(
            "请求listing服务失败"
        ):
            return (
                errors.InternalServerError,
                "领星 API 服务器发生内部错误: 请求listing服务失败",
            )
        # 业务处理失败
        if isinstance(url, Route) and errno in url.business_error_codes:
            return errors.BusinessOperationError, "业务处理失败"
        # 未知错误码
        return errors.UnknownRequestError, "未知的 api 错误"

    # 是否成功 (特殊返回检查情况)
    if not data.get("success", True):
        return errors.InvalidParametersError, "参数不合法"
    return None


def _extract_data(
    res_data: dict[str, _JSONValue], url: str, code: int | str | None = None
) -> _JSONValue:
    """从响应封套提取 `data` 字段。

    Args:
        res_data: 已解析的响应封套。
        url: 用于错误诊断的请求路径。
        code: 用于错误诊断的原始响应码。

    Returns:
        `data` 字段的值，可以是任意 JSON 值。

    Raises:
        errors.ResponseDataError: 响应缺少 `data` 字段。
    """
    if "data" in res_data:
        return res_data["data"]
    raise errors.ResponseDataError(
        "响应数据错误, 缺少 data 字段", url=url, data=res_data, err_code=code
    )


def _decode_token(url: str, raw: bytes) -> _JSONValue:
    try:
        return _orjson_loads(raw)
    except ValueError:
        pass
    # 离开异常处理块再抛出，避免 __context__ 留下原始响应。
    raise errors.ResponseDataError("token decode HTTP 200", url=url)


def _parse_token(url: str, raw: bytes) -> schema.Token:
    # 令牌端点不回显任何服务端文本，包括错误消息和校验器的 input。
    payload = _decode_token(url, raw)
    if not isinstance(payload, dict):
        raise errors.ResponseDataError("token extract HTTP 200", url=url)
    code = payload.get("code")
    if isinstance(code, bool) or not isinstance(code, (int, str)):
        raise errors.ResponseDataError("token extract HTTP 200 code", url=url)
    try:
        number = int(code)
    except ValueError:
        number = None
    if number is None:
        raise errors.ResponseDataError("token extract HTTP 200 code", url=url)
    failure = _response_error(url, payload, code, number)
    if failure is not None:
        error_type, _ = failure
        raise error_type("token extract HTTP 200", url=url, err_code=number)
    if "data" not in payload:
        raise errors.ResponseDataError(
            "token extract HTTP 200 data", url=url, err_code=number
        )
    try:
        return schema.Token.model_validate(payload["data"])
    except ValidationError as exc:
        locations = [item["loc"] for item in exc.errors(include_input=False)]
    raise errors.ResponseDataError("token validate HTTP 200", url=url, data=locations, err_code=number)


def _add_retry_note(exc: BaseException, sent_retries: int) -> None:
    if sent_retries > 0:
        exc.add_note(f"重试次数: {sent_retries:d}")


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
        self.state.mark_closed(self._closing)
        session = self.state.session
        if session is not None:
            self.state.session = None
            self._closing = asyncio.create_task(session.close())
        if self._closing is not None:
            if self._closing.done():
                self._closing.result()
            else:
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

    async def _send(
        self,
        method: REQUEST_METHOD,
        url: str,
        *,
        headers: dict[str, str] | CIMultiDict[str],
        params: Query = None,
        json: dict[str, object] | None = None,
        data: Payload | None = None,
    ) -> bytes:
        error_type: type[errors.RequestError]
        try:
            session = self._session()
            if data is not None:
                request = session.request(
                    method, url, allow_redirects=False, headers=headers, data=data
                )
            else:
                request = session.request(
                    method, url, allow_redirects=False, headers=headers, params=params, json=json
                )
            async with request as response:
                status = response.status
                if status == 408:
                    raise errors.ApiTimeoutError("领星API请求超时", url=url, err_code=status)
                if status == 429:
                    raise errors.ApiLimitError(
                        "领星API请求被限流", url=url, err_code=status
                    )
                if 500 <= status < 600:
                    raise errors.InternalServerError(
                        "领星API服务器内部错误", url=url, err_code=status
                    )
                if status != 200:
                    raise errors.ServerError(
                        "领星API服务器响应错误", url=url, err_code=status
                    )
                return await response.read()
        except errors.ApiTimeoutError:
            # HTTP 408 已有状态码，不能被下方 TimeoutError 分支重新包装。
            raise
        except (TimeoutError, ProxyTimeoutError) as exc:
            exc_name = type(exc).__name__
            error_type, message = errors.ApiTimeoutError, "请求超时"
        except (ClientConnectionError, ProxyConnectionError, ClientPayloadError) as exc:
            exc_name = type(exc).__name__
            error_type, message = errors.InternetConnectionError, "网络连接错误"
        except ProxyError as exc:
            exc_name = type(exc).__name__
            error_type, message = errors.ApiProxyError, "代理请求失败"
        # 离开异常处理块，避免通过 __context__ 保留底层诊断。
        raise error_type(f"{message} ({exc_name})", url=url)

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

    def _plan_retry(
        self,
        url: str,
        exc: errors.BaseApiError,
        counts: dict[str, int],
        *,
        token: bool = False,
    ) -> float | None:
        categories = _TRANSIENT if token else _BUSINESS
        for error_type, category in categories.items():
            if isinstance(exc, error_type):
                rule = self.retry.resolve(category)
                limit = rule.max_retries
                if token and (limit == -1 or limit > 3):
                    limit = 3
                index = counts.get(category, 0)
                if limit != -1 and index >= limit:
                    return None
                counts[category] = index + 1
                wait = rule._wait(index)
                _log_retry(url, exc, category, rule, index + 1, limit, wait)
                return wait
        return None

    async def _sleep_or_closed(self, wait: float) -> None:
        self.ensure_open()
        if wait <= 0:
            await asyncio.sleep(0)
        else:
            try:
                await asyncio.wait_for(self.state.close_event.wait(), timeout=wait)
            except TimeoutError:
                pass
        self.ensure_open()

    async def _backoff(self, wait: float, sent_retries: int) -> None:
        try:
            await self._sleep_or_closed(wait)
        except (RuntimeError, asyncio.CancelledError) as exc:
            _add_retry_note(exc, sent_retries)
            raise

    async def _request_token(self, url: str, key: str, value: str) -> schema.Token:
        counts: dict[str, int] = {}
        retries = 0
        while True:
            self.ensure_open()
            form = FormData()
            form.add_field("appId", self.credentials.app_id, content_type="text/plain")
            form.add_field(key, value, content_type="text/plain")
            payload = form()
            if counts:
                retries += 1
            try:
                raw = await self._send(
                    "POST",
                    url,
                    data=payload,
                    headers={"Content-Type": payload.content_type},
                )
                token = _parse_token(url, raw)
            except asyncio.CancelledError as exc:
                _add_retry_note(exc, retries)
                raise
            except errors.BaseApiError as exc:
                wait = self._plan_retry(url, exc, counts, token=True)
                if wait is None:
                    _add_retry_note(exc, retries)
                    raise
            else:
                break
            await self._backoff(wait, retries)
        self.ensure_open()
        self.state.access_token = token.access_token
        self.state.refresh_token = token.refresh_token
        self.state.token_version += 1
        if retries:
            _LOG.info("令牌请求恢复成功 %s 重试次数 %d", urlsplit(url).path, retries)
        return token

    async def _UpdateToken(self, *, expected_version: int) -> None:
        self.ensure_open()
        async with self.state.token_lock:
            self.ensure_open()
            if self.state.token_version != expected_version:
                return
            refresh_token = self.state.refresh_token
            if refresh_token:
                try:
                    await self._RefreshToken(refresh_token)
                    return
                except errors.TokenError as exc:
                    if (
                        isinstance(
                            exc,
                            (
                                errors.RefreshTokenExpiredError,
                                errors.InvalidRefreshTokenError,
                            ),
                        )
                        and self.state.refresh_token == refresh_token
                    ):
                        self.state.refresh_token = None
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
            err.add_note(f"请求参数: {errors._redact_diagnostic(params)!r}")
        if body is not None:
            err.add_note(f"请求实体: {errors._redact_diagnostic(body)!r}")
        _add_retry_note(err, retry_count)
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
                errors._normalize_key(key) in {"access_token", "refresh_token", "sign"}
                for key in values
            ):
                raise errors.InvalidParametersError("业务参数包含鉴权字段", url=url)
        if self.state.access_token is None:
            await self._UpdateToken(expected_version=self.state.token_version)

        readonly = isinstance(url, Route) and url.readonly
        counts: dict[str, int] = {}
        auth_count = 0
        sent_retries = 0
        while True:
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
            if counts or auth_count:
                sent_retries += 1
            wait: float | None
            refresh = False
            try:
                raw = await self._send(
                    method,
                    url,
                    # 保留原始签名参数，由 yarl 在编码时校验查询值。
                    params=cast("Query", query),
                    json=request_body,
                    headers=request_headers,
                )
                result = parse_response_data(url, raw, extract_data)
            except asyncio.CancelledError as exc:
                _add_retry_note(exc, sent_retries)
                raise
            except (
                errors.AccessTokenExpiredError,
                errors.InvalidAccessTokenError,
                errors.SignatureExpiredError,
            ) as exc:
                rule = self.retry.auth
                if auth_count >= rule.max_retries:
                    raise self._add_request_notes(
                        exc, params, body, sent_retries
                    ) from None
                auth_count += 1
                refresh = not isinstance(exc, errors.SignatureExpiredError)
                wait = 0.0 if auth_count == 1 else rule._wait(auth_count - 2)
                _log_retry(url, exc, "auth", rule, auth_count, rule.max_retries, wait)
                if auth_count == 1:
                    wait = None
            except errors.BaseApiError as exc:
                wait = self._plan_retry(url, exc, counts) if readonly else None
                if wait is None:
                    raise self._add_request_notes(
                        exc, params, body, sent_retries
                    ) from None
            else:
                if counts or auth_count >= 2:
                    _LOG.info(
                        "业务请求恢复成功 %s 重试次数 %d",
                        urlsplit(url).path,
                        sent_retries,
                    )
                return result
            if wait is not None:
                await self._backoff(wait, sent_retries)
            # 刷新失败时不关联触发刷新的业务响应。
            if refresh:
                await self._UpdateToken(expected_version=version)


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
                    errors._is_sensitive_key(part) for loc, _ in details for part in loc
                )
            except Exception:
                sensitive = True
            if not sensitive:
                raise errors.InvalidParametersError(
                    "参数校验失败", url=url, data=details
                ) from exc
        except Exception:
            pass
        raise errors.InvalidParametersError("参数校验失败", url=url)
