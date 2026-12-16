from __future__ import annotations

from collections.abc import Mapping

from aiohttp import ClientConnectionError, ClientPayloadError
from aiohttp_socks import ProxyConnectionError, ProxyTimeoutError

__all__ = [
    "ClientPayloadError",
    "ClientConnectionError",
    "ProxyConnectionError",
    "ProxyTimeoutError",
    "BaseApiError",
    "ApiSettingsError",
    "RequestError",
    "InternetConnectionError",
    "ApiTimeoutError",
    "ServerError",
    "InternalServerError",
    "AuthorizationError",
    "UnauthorizedApiError",
    "UnauthorizedRequestIpError",
    "TokenError",
    "TokenExpiredError",
    "AccessTokenExpiredError",
    "RefreshTokenExpiredError",
    "InvalidTokenError",
    "InvalidAccessTokenError",
    "InvalidRefreshTokenError",
    "AppIdOrSecretError",
    "SignatureError",
    "SignatureExpiredError",
    "InvalidSignatureError",
    "ParametersError",
    "InvalidApiUrlError",
    "InvalidParametersError",
    "ApiLimitError",
    "TooManyRequestsError",
    "BusinessOperationError",
    "UnknownRequestError",
    "ResponseError",
    "ResponseDataError",
]

_SENSITIVE = frozenset(
    {
        "app_secret",
        "appsecret",
        "access_token",
        "accesstoken",
        "refresh_token",
        "refreshtoken",
        "authorization",
        "sign",
        "password",
        "secret",
        "token",
    }
)


def _has_sensitive_key(value: object) -> bool:
    if isinstance(value, Mapping):
        return any(
            str(key).casefold() in _SENSITIVE or _has_sensitive_key(item)
            for key, item in value.items()
        )
    if isinstance(value, (list, tuple)):
        return any(_has_sensitive_key(item) for item in value)
    return False


def _redact_diagnostic(obj: object, *, max_chars: int = 1000) -> object:
    def clean(value: object) -> object:
        if isinstance(value, Mapping):
            return {
                key: "***" if str(key).casefold() in _SENSITIVE else clean(item)
                for key, item in value.items()
            }
        if isinstance(value, list):
            return [clean(item) for item in value]
        if isinstance(value, tuple):
            return tuple(clean(item) for item in value)
        return value

    try:
        safe = clean(obj)
        rendered = repr(safe)
    except Exception:
        return "***"
    return safe if len(rendered) <= max_chars else rendered[:max_chars]


# 异常基类
class BaseApiError(Exception):
    """领星 SDK 自定义异常的基类。"""

    def __init__(
        self,
        msg: object,
        url: str | None = None,
        data: object = None,
        err_code: object = None,
    ) -> None:
        if not isinstance(msg, str):
            msg = str(msg)
        if url is not None:
            msg += "\n请求路径: %s" % url
        if data is not None:
            if isinstance(data, dict):
                data = {k: v for k, v in data.items() if v is not None}
            msg += "\n数据信息: %r" % (_redact_diagnostic(data),)
        if err_code is not None:
            msg += "\n错误代码: %r" % err_code
        super().__init__(msg)


# 客户端配置
class ApiSettingsError(BaseApiError):
    """客户端配置无效。"""


# 请求失败
class RequestError(BaseApiError):
    """请求失败。"""


# 网络连接
class InternetConnectionError(RequestError):
    """连接、代理连接或响应载荷传输失败。"""


# 超时
class ApiTimeoutError(RequestError, TimeoutError):
    """请求或代理连接超时。"""


# 服务端错误
class ServerError(RequestError):
    """服务端返回异常 HTTP 状态或平台报告服务错误。"""


class InternalServerError(ServerError):
    """HTTP 5xx 或平台响应表明服务内部错误。"""


# 访问授权
class AuthorizationError(RequestError):
    """平台拒绝授权访问。"""


class UnauthorizedApiError(AuthorizationError):
    """应用未获接口授权，或授权已禁用或失效。"""


class UnauthorizedRequestIpError(AuthorizationError):
    """请求来源 IP 未加入白名单。"""


# 令牌
class TokenError(RequestError):
    """令牌过期或无效。"""


class TokenExpiredError(TokenError):
    """访问令牌或刷新令牌已过期。"""


class AccessTokenExpiredError(TokenExpiredError):
    """访问令牌已过期。"""


class RefreshTokenExpiredError(TokenExpiredError):
    """刷新令牌已过期。"""


class InvalidTokenError(TokenError):
    """访问令牌或刷新令牌无效。"""


class InvalidAccessTokenError(InvalidTokenError):
    """访问令牌无效。"""


class InvalidRefreshTokenError(InvalidTokenError):
    """刷新令牌无效。"""


# 应用凭据
class AppIdOrSecretError(RequestError):
    """应用标识或密钥有误，或应用认证失败。"""


# 请求签名
class SignatureError(RequestError):
    """请求签名校验失败。"""


class SignatureExpiredError(SignatureError):
    """请求签名已过期。"""


class InvalidSignatureError(SignatureError):
    """请求签名不正确。"""


# 请求参数
class ParametersError(RequestError):
    """请求地址或参数有误。"""


class InvalidApiUrlError(ParametersError):
    """平台报告请求地址或参数不正确。"""


class InvalidParametersError(ParametersError):
    """请求参数缺失、不合法或响应中的成功标志为假值。"""


# 限流
class ApiLimitError(RequestError):
    """HTTP 429 或平台错误码表明请求被限流。"""


class TooManyRequestsError(ApiLimitError):
    """平台报告接口请求过于频繁。"""


# 业务处理
class BusinessOperationError(RequestError):
    """响应码命中当前路由声明的业务失败码。"""


# 未知错误
class UnknownRequestError(RequestError):
    """请求失败且未匹配已知错误分类。"""


# 响应错误
class ResponseError(BaseApiError):
    """响应解析或校验失败。"""


# 响应数据
class ResponseDataError(ResponseError):
    """响应无法解析或数据结构不符合预期。"""
