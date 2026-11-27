# -*- coding: utf-8 -*-c
from __future__ import annotations

import asyncio, logging
from types import TracebackType
from typing import Callable, Literal, TypeAlias, TypeVar
from typing_extensions import Self
from orjson import loads as _orjson_loads
from Crypto.Cipher._mode_ecb import EcbMode
from aiohttp_socks import ProxyConnector
from aiohttp import TCPConnector, ClientTimeout, ClientSession, FormData
from multidict import CIMultiDict
from lingxingapi import utils, errors
from lingxingapi.base import route, schema
from lingxingapi.finance import route as finance_route
from lingxingapi.product import route as product_route

logger = logging.getLogger(__name__)

# Type Aliases ---------------------------------------------------------------------------------------------------------
REQUEST_METHOD = Literal["GET", "POST", "PUT", "DELETE"]
_JSONValue: TypeAlias = (
    str | int | float | bool | None | list["_JSONValue"] | dict[str, "_JSONValue"]
)
_RequestError = TypeVar("_RequestError", bound=BaseException)


class _ClientState:
    """同一客户端及其业务模块共享的连接与令牌状态。"""

    def __init__(self) -> None:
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


# API ------------------------------------------------------------------------------------------------------------------
class BaseAPI:
    """领星 API 基础类, 提供公共方法和属性, 用于子类继承

    ## Notice
    请勿直接实例化此类
    """

    def __init__(
        self,
        app_id: str,
        app_secret: str,
        app_cipher: EcbMode,
        timeout: ClientTimeout,
        ignore_timeout: bool,
        ignore_timeout_wait: int | float,
        ignore_timeout_retry: int,
        ignore_api_limit: bool,
        ignore_api_limit_wait: int | float,
        ignore_api_limit_retry: int,
        ignore_internal_server_error: bool,
        ignore_internal_server_error_wait: int | float,
        ignore_internal_server_error_retry: int,
        ignore_internet_connection: bool,
        ignore_internet_connection_wait: int | float,
        ignore_internet_connection_retry: int,
        max_tcp_connections: int,
        proxy_connector: ProxyConnector | None,
    ) -> None:
        """领星 API 基础类, 提供公共方法和属性供子类继承使用

        ## Notice
        请勿直接实例化此类

        :param app_id `<'str'>`: 应用ID, 用于鉴权

        :param app_secret `<'str'>`: 应用密钥, 用于鉴权

        :param app_cipher `<'EcbMode'>`: 基于 appId 创建的 AES-ECB 加密器

        :param timeout `<'int/float'>`: 请求超时 (单位: 秒)

        :param ignore_timeout `<'bool'>`: 是否忽略请求超时错误

            - 如果设置为 `True`, 则在遇到请求超时错误时不会抛出异常, 而是会等待
              `ignore_timeout_wait` 秒后重试请求, 重试次数不超过 `ignore_timeout_retry`
            - 如果设置为 `False`, 则在遇到请求超时错误时直接抛出 `ApiTimeoutError` 异常

        :param ignore_timeout_wait `<'int/float'>`: 忽略请求超时错误时的等待时间 (单位: 秒),
            仅在 `ignore_timeout` 为 `True` 时生效

        :param ignore_timeout_retry `<'int'>`: 忽略请求超时错误时的最大重试次数,
            仅在 `ignore_timeout` 为 `True` 时生效, 若设置为 `-1` 则表示无限重试

        :param ignore_api_limit `<'bool'>`: 是否忽略 API 限流错误

            - 如果设置为 `True`, 则在遇到限流错误时不会抛出异常, 而是会等待
              `ignore_api_limit_wait` 秒后重试请求, 重试次数不超过 `ignore_api_limit_retry`
            - 如果设置为 `False`, 则在遇到限流错误时直接抛出 `ApiLimitError` 异常

        :param ignore_api_limit_wait `<'int/float'>`: 忽略 API 限流错误时的等待时间 (单位: 秒),
            仅在 `ignore_api_limit` 为 `True` 时生效

        :param ignore_api_limit_retry `<'int'>`: 忽略 API 限流错误时的最大重试次数,
            仅在 `ignore_api_limit` 为 `True` 时生效, 若设置为 `-1` 则表示无限重试

        :param ignore_internal_server_error `<'bool'>`: 是否忽略服务器内部错误 (500错误码, 仅限 Internal Server Error 类型)

            - 如果设置为 `True`, 则在遇到服务器内部错误时不会抛出异常, 而是会等待
              `ignore_internal_server_error_wait` 秒后重试请求, 重试次数不超过 `ignore_internal_server_error_retry`
            - 如果设置为 `False`, 则在遇到服务器内部错误时直接抛出 `InternalServerError` 异常

        :param ignore_internal_server_error_wait `<'int/float'>`: 忽略服务器内部错误时的等待时间 (单位: 秒),
            仅在 `ignore_internal_server_error` 为 `True` 时生效

        :param ignore_internal_server_error_retry `<'int'>`: 忽略服务器内部错误时的最大重试次数,
            仅在 `ignore_internal_server_error` 为 `True` 时生效, 若设置为 `-1` 则表示无限重试

        :param ignore_internet_connection `<'bool'>`: 是否忽略无法链接互联网错误

            - 如果设置为 `True`, 则在遇到无法链接互联网错误时不会抛出异常, 而是会等待
              `ignore_internet_connection_wait` 秒后重试请求, 重试次数不超过 `ignore_internet_connection_retry`
            - 如果设置为 `False`, 则在遇到无法链接互联网错误时直接抛出 `InternetConnectionError` 异常

        :param ignore_internet_connection_wait `<'int/float'>`: 忽略无法链接互联网错误时的等待时间 (单位: 秒),
            仅在 `ignore_internet_connection` 为 `True` 时生效

        :param ignore_internet_connection_retry `<'int'>`: 忽略无法链接互联网错误时的最大重试次数,
            仅在 `ignore_internet_connection` 为 `True` 时生效, 若设置为 `-1` 则表示无限重试

        :param max_tcp_connections `<'int'>`: HTTP 会话的最大 TCP 连接数, 用于控制并发请求的数量

        :param proxy_connector `<'ProxyConnector/None'>`: 可选的 SOCKS 代理连接器, 用于通过 SOCKS 代理发送请求
        """
        self._state: _ClientState = _ClientState()

        # API 凭证
        self._app_id: str = app_id
        self._app_secret: str = app_secret
        self._app_cipher: EcbMode = app_cipher

        # HTTP 会话
        self._timeout: ClientTimeout = timeout
        self._max_tcp_connections: int = max_tcp_connections

        # 错误处理
        # . 请求超时
        self._ignore_timeout: bool = ignore_timeout
        self._ignore_timeout_wait: float = ignore_timeout_wait
        self._ignore_timeout_retry: int = ignore_timeout_retry
        self._infinite_timeout_retry: bool = ignore_timeout_retry == -1

        # . API 限流
        self._ignore_api_limit: bool = ignore_api_limit
        self._ignore_api_limit_wait: float = ignore_api_limit_wait
        self._ignore_api_limit_retry: int = ignore_api_limit_retry
        self._infinite_retry: bool = ignore_api_limit_retry == -1

        # . 服务器内部错误 (500错误码, 仅限 Internal Server Error 类型)
        self._ignore_internal_server_error: bool = ignore_internal_server_error
        self._ignore_internal_server_error_wait: float = (
            ignore_internal_server_error_wait
        )
        self._ignore_internal_server_error_retry: int = (
            ignore_internal_server_error_retry
        )
        self._infinite_internal_server_error_retry: bool = (
            ignore_internal_server_error_retry == -1
        )

        # . 无法连接互联网
        self._ignore_internet_connection: bool = ignore_internet_connection
        self._ignore_internet_connection_wait: float = ignore_internet_connection_wait
        self._ignore_internet_connection_retry: int = ignore_internet_connection_retry
        self._infinite_internet_connection_retry: bool = (
            ignore_internet_connection_retry == -1
        )

        # . SOCKS 代理连接器
        self._proxy_connector: ProxyConnector | None = proxy_connector

        # . 特殊route (返回code=1)
        self._code1_routes: set[str] = {
            finance_route.LEDGER_DETAIL,
            finance_route.LEDGER_SUMMARY,
            finance_route.SHIPMENT_SETTLEMENT,
        }

    async def __aenter__(self) -> Self:
        """进入 API 客户端异步上下文管理器

        :returns `<'API'>`: 返回 API 客户端实例
        """
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """退出 API 客户端异步上下文管理器, 并关闭 HTTP 会话"""
        await self.close()

    async def close(self) -> None:
        """关闭 API 客户端的 HTTP 会话"""
        session = self._state.session
        self._state.session = None
        if session is not None:
            await session.close()

    # 公共 API --------------------------------------------------------------------------------------
    # . Token 令牌
    async def _AccessToken(self) -> schema.Token:
        """(Internal) 获取领星 API 的访问令牌

        ## Docs
        - 授权: [获取 access-token和refresh-token](https://apidoc.lingxing.com/new/api-docs/Authorization/GetToken/)

        :returns `<'Token'>`: 返回接口的访问令牌
        ```python
        {
            # 接口的访问令牌
            "access_token": "your_access_token",
            # 用于续约 access_token 的更新令牌
            "refresh_token": "your_refresh_token",
            # 访问令牌的有效时间 (单位: 秒)
            "expires_in": 3600
        }
        ```
        """
        return await self._request_token(
            route.AUTH_GET_TOKEN,
            {"appId": self._app_id, "appSecret": self._app_secret},
        )

    async def _RefreshToken(self, refresh_token: str) -> schema.Token:
        """(Internal) 基于 refresh_token 刷新领星 API 的访问令牌

        ## Docs
        - 授权: [续约接口令牌](https://apidoc.lingxing.com/new/api-docs/Authorization/RefreshToken/)

        :param refresh_token `<'str'>`: 用于续约 refresh_token 的令牌
        :returns `<'Token'>`: 返回接口的访问令牌
        ```python
        {
            # 接口的访问令牌
            "access_token": "your_access_token",
            # 用于续约 access_token 的更新令牌
            "refresh_token": "your_refresh_token",
            # 访问令牌的有效时间 (单位: 秒)
            "expires_in": 3600
        }
        ```
        """
        return await self._request_token(
            route.AUTH_REFRESH_TOKEN,
            {"appId": self._app_id, "refreshToken": str(refresh_token)},
        )

    async def _request_token(self, url: str, params: dict[str, str]) -> schema.Token:
        data = await self._request(
            "POST", url, {}, extract_data=True,
            include_params_in_notes=False, _multipart_fields=params,
        )
        res = schema.Token.model_validate(data)
        self._state.access_token = res.access_token
        self._state.refresh_token = res.refresh_token
        self._state.token_version += 1
        return res

    async def _UpdateToken(
        self,
        *,
        expected_version: int | None = None,
        only_if_missing: bool = False,
    ) -> None:
        """获取或刷新令牌；锁内检查首次获取及其他请求已更新的版本。"""
        async with self._state.token_lock:
            if only_if_missing and self._state.access_token is not None:
                return None
            if (
                expected_version is not None
                and self._state.token_version != expected_version
            ):
                return None
            if self._state.refresh_token is not None:
                try:
                    await self._RefreshToken(self._state.refresh_token)
                    return None
                except errors.TokenError:
                    pass
            await self._AccessToken()

    # 核心 HTTP 逻辑 ---------------------------------------------------------------------------------
    async def _request(
        self,
        method: REQUEST_METHOD,
        url: str,
        params: dict[str, object],
        body: dict[str, object] | None = None,
        headers: dict[str, str] | CIMultiDict[str] | None = None,
        extract_data: bool = False,
        *,
        _prepare_signed_request: (
            Callable[[], tuple[dict[str, object], dict[str, object] | None, CIMultiDict[str]]]
            | None
        ) = None,
        include_params_in_notes: bool = True,
        _multipart_fields: dict[str, str] | None = None,
    ) -> _JSONValue:
        """(internal) 发送基础 HTTP 请求, 并对状态码与业务响应数据进行校验

        :param method `<'str'>`: HTTP 请求方法, 如: `"GET"`, `"POST"`, `"PUT"`, `"DELETE"`
        :param url `<'str'>`: 请求路径
        :param params `<'dict'>`: URL Query 参数；业务鉴权参数为 app_key、timestamp 和 sign，token 通过 Authorization 请求头传递
        :param body `<'dict/None'>`: 可选业务请求参数, 用于 POST/PUT 请求, 默认 `None`
        :param headers `<'dict/None'>`: 可选请求头, 如: `{"X-API-VERSION": "2"}`, 默认 `None`
        :param extract_data `<'bool'>`: 是否提取响应数据中的 `data` 字段并直接返回, 默认为 `False`
        :returns `<'list/dict'>`: 返回解析并验证后响应数据
        """
        api_limit_retry_count = 0
        internal_server_error_retry_count = 0
        internet_connection_retry_count = 0
        timeout_retry_count = 0

        while True:
            # 确保 HTTP 会话可用
            if self._state.session is None or self._state.session.closed:
                # 建立会话前检查事件循环归属，不获取令牌锁。
                self._state.token_lock
                if self._proxy_connector is None:
                    connector = TCPConnector(limit=self._max_tcp_connections)
                else:
                    connector = self._proxy_connector
                self._state.session = ClientSession(
                    route.API_SERVER,
                    headers={"Content-Type": "application/json"},
                    timeout=self._timeout,
                    connector=connector,
                )

            # 发送请求
            if _prepare_signed_request is not None:
                params, body, headers = _prepare_signed_request()
            try:
                if _multipart_fields is None:
                    request_options = {"params": params, "json": body, "headers": headers}
                else:
                    # 每次尝试重新生成表单与 boundary；凭据不进入 body/params 诊断。
                    form = FormData()
                    for name, value in _multipart_fields.items():
                        form.add_field(name, value, content_type="text/plain")
                    payload = form()
                    request_headers = CIMultiDict(headers or {})
                    request_headers["Content-Type"] = payload.content_type
                    request_options = {"data": payload, "headers": request_headers}
                async with self._state.session.request(
                    method, url, **request_options
                ) as res:
                    # . 检查响应状态码
                    if res.status != 200:
                        if res.status == 429:
                            raise errors.ApiLimitError(
                                "领星API请求被限流", url, res.reason, res.status
                            )
                        if res.status in (500, 501, 502, 503, 504):
                            raise errors.InternalServerError(
                                "领星API服务器内部错误", url, res.reason, res.status
                            )
                        raise errors.ServerError(
                            "领星API服务器响应错误", url, res.reason, res.status
                        )
                    # . 解析并验证响应数据
                    return self._handle_response_data(
                        url, await res.read(), extract_data
                    )
            # 请求限流错误处理
            except errors.ApiLimitError as err:
                if self._ignore_api_limit and (
                    self._infinite_retry
                    or api_limit_retry_count < self._ignore_api_limit_retry
                ):
                    api_limit_retry_count += 1
                    logger.warning(
                        "领星API请求被限流, 等待 %.1f 秒后重试(%d)",
                        self._ignore_api_limit_wait,
                        api_limit_retry_count,
                        stacklevel=3,
                    )
                    await asyncio.sleep(self._ignore_api_limit_wait)
                    continue

                err = self._add_request_notes(
                    err, params, body, api_limit_retry_count,
                    include_params_in_notes=include_params_in_notes,
                )
                raise err

            # 服务器内部错误处理
            except errors.InternalServerError as err:
                if self._ignore_internal_server_error and (
                    self._infinite_internal_server_error_retry
                    or internal_server_error_retry_count
                    < self._ignore_internal_server_error_retry
                ):
                    internal_server_error_retry_count += 1
                    if (
                        self._infinite_internal_server_error_retry
                        and internal_server_error_retry_count > 60
                    ):
                        log_level = logging.ERROR
                    else:
                        log_level = logging.WARNING
                    logger.log(
                        log_level,
                        "领星API服务器内部错误, 等待 %.1f 秒后重试(%d) | %s.",
                        self._ignore_internal_server_error_wait,
                        internal_server_error_retry_count,
                        err,
                        stacklevel=3,
                    )
                    await asyncio.sleep(self._ignore_internal_server_error_wait)
                    continue

                err = self._add_request_notes(
                    err, params, body, internal_server_error_retry_count,
                    include_params_in_notes=include_params_in_notes,
                )
                raise err

            # 网络 / 超时 / 协议错误处理
            except (
                TimeoutError,
                errors.ClientConnectionError,
                errors.ClientPayloadError,
                errors.ProxyConnectionError,
                errors.ProxyTimeoutError,
            ) as err:
                # . 无法连接互联网
                if not await utils.check_internet_tcp():
                    if self._ignore_internet_connection and (
                        self._infinite_internet_connection_retry
                        or internet_connection_retry_count
                        < self._ignore_internet_connection_retry
                    ):
                        internet_connection_retry_count += 1
                        logger.warning(
                            "无法连接互联网, 等待 %.1f 秒后重试(%d)",
                            self._ignore_internet_connection_wait,
                            internet_connection_retry_count,
                            stacklevel=3,
                        )
                        await asyncio.sleep(self._ignore_internet_connection_wait)
                        continue

                    exc = errors.InternetConnectionError(
                        "无法连接互联网, 请检查网络连接", url, str(err)
                    )
                    exc = self._add_request_notes(
                        exc, params, body, internet_connection_retry_count,
                        include_params_in_notes=include_params_in_notes,
                    )
                    raise exc from err

                # . 请求超时 / 网络连接 / 协议异常
                if self._ignore_timeout and (
                    self._infinite_timeout_retry
                    or timeout_retry_count < self._ignore_timeout_retry
                ):
                    timeout_retry_count += 1
                    if self._infinite_timeout_retry and timeout_retry_count > 60:
                        log_level = logging.ERROR
                    else:
                        log_level = logging.WARNING
                    logger.log(
                        log_level,
                        "领星API请求超时或网络错误, 若无网络问题, 请检查IP白名单设置, "
                        "等待 %.1f 秒后重试(%d) | %s",
                        self._ignore_timeout_wait,
                        timeout_retry_count,
                        err,
                        stacklevel=3,
                    )
                    await asyncio.sleep(self._ignore_timeout_wait)
                    continue

                exc = errors.ApiTimeoutError(
                    "领星API请求超时或网络错误, 若无网络问题, 请检查IP白名单设置",
                    url,
                    str(err),
                )
                exc = self._add_request_notes(
                    exc, params, body, timeout_retry_count,
                    include_params_in_notes=include_params_in_notes,
                )
                raise exc from err

            # 其他异常处理
            except Exception as err:
                err = self._add_request_notes(
                    err, params, body, 0,
                    include_params_in_notes=include_params_in_notes,
                )
                raise err

    async def _request_with_sign(
        self,
        method: REQUEST_METHOD,
        url: str,
        params: dict[str, object] | None = None,
        body: dict[str, object] | None = None,
        headers: dict[str, str] | CIMultiDict[str] | None = None,
        extract_data: bool = False,
    ) -> _JSONValue:
        """(internal) 基于 params 和 body 生成签名, 并发送带签名的 HTTP 请求，自动处理过期 Access Token 的获取与刷新

        业务 token 仅通过单个 Authorization: Bearer 请求头发送，原始 token 以
        access_token 加入签名参数一次。每次实际发送前更新请求头、时间戳和签名。
        认证失败首次立即处理，后续每次等待 1 秒，
        无次数上限；等待不占用单次 HTTP 超时。

        :param method `<'str'>`: HTTP 请求方法, 如: `"GET"`, `"POST"`, `"PUT"`, `"DELETE"`
        :param url `<'str'>`: 业务请求路径
        :param params `<'dict/None'>`: 可选请求参数, 默认 `None`
        :param body `<'dict/None'>`: 可选业务请参数, 默认 `None`
        :param headers `<'dict/None'>`: 可选请求头, 如: `{"X-API-VERSION": "2"}`, 默认 `None`
        :param extract_data `<'bool'>`: 是否提取响应数据中的 `data` 字段并直接返回, 默认为 `False`
        :returns `<'list/dict'>`: 返回解析并验证后响应数据
        """
        token_version = self._state.token_version

        def prepare_signed_request() -> tuple[
            dict[str, object], dict[str, object] | None, CIMultiDict[str]
        ]:
            nonlocal token_version
            token_version = self._state.token_version
            token = self._state.access_token
            request_body = body.copy() if isinstance(body, dict) else body
            reqs_params = {
                "app_key": self._app_id,
                "timestamp": utils.now_ts(),
            }
            if isinstance(params, dict):
                reqs_params.update(params)
            sign_params = dict(reqs_params)
            if isinstance(request_body, dict):
                sign_params.update(request_body)
            sign_params["access_token"] = token
            reqs_params["sign"] = utils.generate_sign(sign_params, self._app_cipher)
            request_headers = CIMultiDict(headers or {})
            request_headers["Authorization"] = "Bearer %s" % token
            return reqs_params, request_body, request_headers

        auth_retried = False
        while True:
            # 确保 access token 可用
            if self._state.access_token is None:
                await self._UpdateToken(only_if_missing=True)

            # 发送请求
            try:
                return await self._request(
                    method,
                    url,
                    params if isinstance(params, dict) else {},
                    body=body,
                    headers=headers,
                    extract_data=extract_data,
                    _prepare_signed_request=prepare_signed_request,
                )

            # 处理过期 Token 或 Signature
            except (errors.TokenError, errors.SignatureExpiredError):
                if auth_retried and self._state.token_version == token_version:
                    await asyncio.sleep(1)
                await self._UpdateToken(expected_version=token_version)
                auth_retried = True
                continue

    def _handle_response_data(
        self,
        url: str,
        res_data: bytes,
        extract_data: bool,
    ) -> _JSONValue:
        """解析并验证响应数据, 并数据中的 `data` 字段

        :param url `<'str'>`: 对应业务请求路径, 用于构建错误信息
        :param res_data `<'bytes'>`: 原始响应数据
        :param extract_data `<'bool'>`: 是否提取响应数据中的 `data` 字段
        :returns `<'dict/list'>`: 返回解析并验证后的响应数据中的 `data` 字段
        """
        # 解析响应数据
        try:
            data: dict = _orjson_loads(res_data)
        except Exception as err:
            raise errors.ResponseDataError(
                "响应数据解析错误, 可能不是有效的JSON格式", url, res_data
            ) from err

        # 验证响应数据
        code = data.get("code")
        if code is None:
            raise errors.ResponseDataError("响应数据错误, 缺少 code 字段", url, data)

        if code == 1:
            if data.get("msg") == "服务内部错误":
                raise errors.InternalServerError(
                    "领星 API 服务器发生内部错误", url, data, code
                )
            # 特定route放回code=1, 但success=True的情况, 视为成功
            if url in self._code1_routes and data.get("success") is True:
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
                )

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
                raise errors.TooManyRequestsError(
                    "接口请求太频繁触发限流", url, data, code
                )
            if errno == 103:
                raise errors.ApiLimitError(
                    "请求速率过高导致被限流拦截", url, data, code
                )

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
                    "领星应用认证失败，请检查 App ID 和 App Secret 是否有效或已过期。", url, data, code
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
                # fmt: off
                raise errors.InvalidParametersError(
                    "必传鉴权参数缺失；URL Query 需包含 app_key、timestamp、sign，请求头需为 Authorization: Bearer <access_token>",
                    url, data, code,
                )
                # fmt: on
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
            if errno == 1000 and url in (product_route.EDIT_PRODUCT_CATEGORIES,):
                raise errors.BusinessOperationError("业务处理失败", url, data, code)
            # 未知错误码
            raise errors.UnknownRequestError("未知的 api 错误", url, data, code)

        # 是否成功 (特殊返回检查情况)
        if not data.get("success", True):
            raise errors.InvalidParametersError("参数不合法", url, data, code)

        # 返回响应数据
        return data if not extract_data else self._extract_data(data, url, code)

    def _extract_data(
        self, res_data: dict[str, _JSONValue], url: str, code: object = None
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
            )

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
            err.add_note("请求参数: %r" % params)
        if body is not None:
            err.add_note("请求实体: %r" % body)
        if retry_count > 0:
            err.add_note("重试次数: %d" % retry_count)
        return err
