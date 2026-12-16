from __future__ import annotations

import math
import sys
from collections.abc import Mapping
from types import MappingProxyType, TracebackType
from typing import Self

from aiohttp import ClientTimeout
from aiohttp_socks import ProxyConnector
from Crypto.Cipher import AES
from pydantic import SecretStr

from lingxingapi import errors
from lingxingapi.ads.api import AdsAPI
from lingxingapi.base import schema
from lingxingapi.base.api import (
    BaseAPI,
    RetryConfig,
    _ClientState,
    _Credentials,
    _Transport,
)
from lingxingapi.basic.api import BasicAPI
from lingxingapi.fba.api import FbaAPI
from lingxingapi.finance.api import FinanceAPI
from lingxingapi.product.api import ProductAPI
from lingxingapi.purchase.api import PurchaseAPI
from lingxingapi.sales.api import SalesAPI
from lingxingapi.source.api import SourceAPI
from lingxingapi.tools.api import ToolsAPI
from lingxingapi.warehouse.api import WarehouseAPI

API_MODULES: Mapping[str, type[BaseAPI]] = MappingProxyType(
    {
        "basic": BasicAPI,
        "sales": SalesAPI,
        "fba": FbaAPI,
        "product": ProductAPI,
        "purchase": PurchaseAPI,
        "warehouse": WarehouseAPI,
        "ads": AdsAPI,
        "finance": FinanceAPI,
        "tools": ToolsAPI,
        "source": SourceAPI,
    }
)


class API:
    """领星客户端，统一管理各业务板块的连接和令牌。关闭后不可复用。"""

    def __init__(
        self,
        app_id: str,
        app_secret: str,
        *,
        timeout: float | int = 60.0,
        retry: RetryConfig | None = None,
        max_tcp_connections: int = 100,
        proxy_connector: ProxyConnector | None = None,
    ) -> None:
        """创建共享会话和令牌的异步客户端，首次请求时按需获取令牌。

        Args:
            app_id: 领星应用 ID，编码后须满足 AES 密钥长度要求。
            app_secret: 非空应用密钥。
            timeout: 每次请求的总超时秒数，默认 60 秒，不含后续退避。
            retry: 默认 RetryConfig() 关闭业务重试。交互查询可选
                RetryConfig.recommended()，后台任务可选 RetryConfig.persistent()。
                fallback 仅补齐为 None 的业务分类，参数、权限等硬错不重试。
            max_tcp_connections: 最大并发 TCP 连接数，默认 100。
            proxy_connector: 可选代理连接器，提供后由它管理连接限制。

        写接口和普通路径不做业务重试，但默认仍可能因 2001003、2001005
        刷新令牌或因 2001007 重签，三者共享 2 次鉴权重试。若要求业务单发，
        请指定 retry=RetryConfig(auth=RetryRule(max_retries=0))。冷启动
        OAuth 请求独立计次，每类瞬时故障最多重试 3 次。关闭客户端可中止退避。
        """
        if (
            not isinstance(app_id, str)
            or not isinstance(app_secret, str)
            or not app_secret
        ):
            raise errors.ApiSettingsError("无效的应用凭据")
        try:
            cipher = AES.new(app_id.encode(), AES.MODE_ECB)
        except ValueError:
            raise errors.ApiSettingsError("app_id 必须是有效的 AES 密钥长度") from None
        if (
            type(timeout) not in (int, float)
            or timeout <= 0
            or timeout > sys.float_info.max
            or not math.isfinite(timeout)
        ):
            raise errors.ApiSettingsError("timeout 必须为有限正数")
        if type(max_tcp_connections) is not int or max_tcp_connections <= 0:
            raise errors.ApiSettingsError("max_tcp_connections 必须为正整数")
        if retry is not None and not isinstance(retry, RetryConfig):
            raise errors.ApiSettingsError("retry 必须为 RetryConfig")
        self._transport = _Transport(
            _Credentials(app_id, cipher, SecretStr(app_secret)),
            retry or RetryConfig(),
            ClientTimeout(total=timeout),
            max_tcp_connections,
            proxy_connector,
        )
        self._basic = BasicAPI(self._transport)
        self._sales = SalesAPI(self._transport)
        self._fba = FbaAPI(self._transport)
        self._product = ProductAPI(self._transport)
        self._purchase = PurchaseAPI(self._transport)
        self._warehouse = WarehouseAPI(self._transport)
        self._ads = AdsAPI(self._transport)
        self._finance = FinanceAPI(self._transport)
        self._tools = ToolsAPI(self._transport)
        self._source = SourceAPI(self._transport)

    @property
    def _state(self) -> _ClientState:
        return self._transport.state

    async def __aenter__(self) -> Self:
        self._transport.ensure_open()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.close()

    async def close(self) -> None:
        await self._transport.close()

    async def AccessToken(self) -> schema.Token:
        """获取访问令牌并更新共享状态。"""
        self._transport.ensure_open()
        async with self._state.token_lock:
            return await self._transport._AccessToken()

    async def RefreshToken(self, refresh_token: str) -> schema.Token:
        """续约访问令牌并更新共享状态。"""
        self._transport.ensure_open()
        async with self._state.token_lock:
            return await self._transport._RefreshToken(refresh_token)

    @property
    def basic(self) -> BasicAPI:
        return self._basic

    @property
    def sales(self) -> SalesAPI:
        return self._sales

    @property
    def fba(self) -> FbaAPI:
        return self._fba

    @property
    def product(self) -> ProductAPI:
        return self._product

    @property
    def purchase(self) -> PurchaseAPI:
        return self._purchase

    @property
    def warehouse(self) -> WarehouseAPI:
        return self._warehouse

    @property
    def ads(self) -> AdsAPI:
        return self._ads

    @property
    def finance(self) -> FinanceAPI:
        return self._finance

    @property
    def tools(self) -> ToolsAPI:
        return self._tools

    @property
    def source(self) -> SourceAPI:
        return self._source
