# -*- coding: utf-8 -*-

from __future__ import annotations

from collections.abc import Iterable


class Route(str):
    """业务路由及其只读重试和响应策略。普通字符串不继承策略。"""

    __slots__ = ("readonly", "allow_code1", "business_error_codes")
    readonly: bool
    allow_code1: bool
    business_error_codes: frozenset[int]

    def __new__(
        cls,
        path: str,
        *,
        readonly: bool = False,
        allow_code1: bool = False,
        business_error_codes: Iterable[int] = frozenset(),
    ) -> Route:
        if type(readonly) is not bool or type(allow_code1) is not bool:
            raise TypeError("route flags must be bool")
        codes = tuple(business_error_codes)
        if any(type(code) is not int for code in codes):
            raise TypeError("business error codes must be integers")
        obj = super().__new__(cls, path)
        object.__setattr__(obj, "readonly", readonly)
        object.__setattr__(obj, "allow_code1", allow_code1)
        object.__setattr__(obj, "business_error_codes", frozenset(codes))
        return obj

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError("immutable route")

    def __delattr__(self, name: str) -> None:
        raise AttributeError("immutable route")

    def __deepcopy__(self, memo: dict[int, object]) -> Route:
        return self


# fmt: off
# API 域名 ----------------------------------------------------------------------------------------------------------------------
API_SERVER: str = "https://openapi.lingxing.com"

# Token 令牌 --------------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/Authorization/GetToken/
AUTH_GET_TOKEN: str = "/api/auth-server/oauth/access-token"
# https://apidoc.lingxing.com/new/api-docs/Authorization/RefreshToken/
AUTH_REFRESH_TOKEN: str = "/api/auth-server/oauth/refresh"
