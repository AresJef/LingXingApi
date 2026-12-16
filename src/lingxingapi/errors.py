"""领星 SDK 异常继承树。

BaseApiError
├── ApiSettingsError
├── RequestError
│   ├── InternetConnectionError
│   ├── ApiProxyError
│   ├── ApiTimeoutError（同时继承 TimeoutError）
│   ├── ServerError
│   │   └── InternalServerError
│   ├── AuthorizationError
│   │   ├── UnauthorizedApiError
│   │   └── UnauthorizedRequestIpError
│   ├── TokenError
│   │   ├── TokenExpiredError
│   │   │   ├── AccessTokenExpiredError
│   │   │   └── RefreshTokenExpiredError
│   │   └── InvalidTokenError
│   │       ├── InvalidAccessTokenError
│   │       └── InvalidRefreshTokenError
│   ├── AppIdOrSecretError
│   ├── SignatureError
│   │   ├── SignatureExpiredError
│   │   └── InvalidSignatureError
│   ├── ParametersError
│   │   ├── InvalidApiUrlError
│   │   └── InvalidParametersError
│   ├── ApiLimitError
│   │   └── TooManyRequestsError
│   ├── BusinessOperationError
│   └── UnknownRequestError
└── ResponseError
    └── ResponseDataError
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence, Set
from copy import deepcopy
from typing import TypeGuard

__all__ = [
    "BaseApiError",
    "ApiSettingsError",
    "RequestError",
    "InternetConnectionError",
    "ApiProxyError",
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


def _normalize_key(key: object) -> str:
    # 字符串枚举的展示名可能与实际键值不同。
    return str.casefold(key) if isinstance(key, str) else str(key).casefold()


def _is_sensitive_key(key: object) -> bool:
    return _normalize_key(key) in _SENSITIVE


def _is_container(value: object) -> TypeGuard[Mapping[object, object] | Sequence[object] | Set[object]]:
    return isinstance(value, (Mapping, Set)) or (
        isinstance(value, Sequence)
        and not isinstance(value, (str, bytes, bytearray, memoryview, range))
    )


def _has_sensitive_key(obj: object) -> bool:
    seen: set[int] = set()

    def inspect(value: object) -> bool:
        if not _is_container(value):
            return False
        identity = id(value)
        if identity in seen:
            return False
        seen.add(identity)
        try:
            if isinstance(value, Mapping):
                return any(
                    _is_sensitive_key(key) or inspect(item)
                    for key, item in value.items()
                )
            return any(inspect(item) for item in value)
        finally:
            seen.remove(identity)

    try:
        return inspect(obj)
    except Exception:
        return True


def _safe_copy(value: object) -> object:
    try:
        return deepcopy(value)
    except Exception:
        return "***"


def _snapshot(obj: object) -> object:
    seen: set[int] = set()

    def clean(value: object) -> object:
        if not _is_container(value):
            return _safe_copy(value)
        identity = id(value)
        if identity in seen:
            return "..."
        seen.add(identity)
        try:
            if isinstance(value, Mapping):
                result = {}
                for key, item in value.items():
                    # JSON 对象键使用底层字符串，避免保留子类的展示行为。
                    copied_key = str.__str__(key) if isinstance(key, str) else deepcopy(key)
                    result[copied_key] = "***" if _is_sensitive_key(key) else clean(item)
                return result
            if isinstance(value, tuple):
                return tuple(clean(item) for item in value)
            items = [clean(item) for item in value]
            if isinstance(value, Set):
                try:
                    return frozenset(items) if isinstance(value, frozenset) else set(items)
                except TypeError:
                    # 映射等成员清洗后可能不再可哈希。
                    return items
            return items
        finally:
            seen.remove(identity)

    try:
        return clean(obj)
    except Exception:
        return "***"


def _display(snapshot: object, max_chars: int = 1000) -> object:
    rendered = repr(snapshot)
    return snapshot if len(rendered) <= max_chars else rendered[:max_chars]


def _redact_diagnostic(obj: object, *, max_chars: int = 1000) -> object:
    try:
        return _display(_snapshot(obj), max_chars)
    except Exception:
        return "***"


def _data_text(data: object, snapshot: object) -> str:
    try:
        if isinstance(data, dict) and isinstance(snapshot, dict):
            # 敏感键的 None 已在快照中变为掩码，展示时仍按原值过滤。
            snapshot = {key: item for key, item in snapshot.items() if data[key] is not None}
        return repr(_display(snapshot))
    except Exception:
        return repr("***")


def _code_text(code: object) -> str:
    try:
        return repr(code)
    except Exception:
        return repr("***")


class BaseApiError(Exception):
    """领星 SDK 自定义异常的基类，提供四个只读属性。

    message 是不含诊断后缀的摘要，url 是完整请求路径字符串或 None。
    err_code 保留业务响应的 int 或 str 原码，令牌端点统一为 int，
    无错误码时为 None。data 每次读取均返回脱敏快照的深拷贝副本，
    保留值为 None 的字段。多次使用时建议先赋给局部变量。
    """

    def __init__(
        self,
        message: object,
        *,
        url: str | None = None,
        err_code: int | str | None = None,
        data: object = None,
    ) -> None:
        self._message = str(message)
        self._url = str(url) if url is not None else None
        self._err_code = err_code
        self._data = _snapshot(data)
        msg = self._message
        if self._url is not None:
            msg += f"\n请求路径: {self._url}"
        if data is not None:
            msg += f"\n数据信息: {_data_text(data, self._data)}"
        if err_code is not None:
            msg += f"\n错误代码: {_code_text(err_code)}"
        super().__init__(msg)

    @property
    def message(self) -> str:
        return self._message

    @property
    def url(self) -> str | None:
        return self._url

    @property
    def err_code(self) -> int | str | None:
        return self._err_code

    @property
    def data(self) -> object:
        return _safe_copy(self._data)

    def __repr__(self) -> str:
        fields = [f"message={self.message!r}"]
        if self.url is not None:
            fields.append(f"url={self.url!r}")
        if self.err_code is not None:
            fields.append(f"err_code={_code_text(self.err_code)}")
        return f"{type(self).__name__}({', '.join(fields)})"


# 客户端配置
class ApiSettingsError(BaseApiError):
    """客户端配置无效。"""


# 请求失败
class RequestError(BaseApiError):
    """请求失败。"""


# 网络连接
class InternetConnectionError(RequestError):
    """连接、代理连接或响应载荷传输失败。"""


class ApiProxyError(RequestError):
    """代理协议错误或代理认证失败导致连接被拒绝。"""


# 超时
class ApiTimeoutError(RequestError, TimeoutError):
    """请求或代理连接超时。"""


# 服务端错误
class ServerError(RequestError):
    """HTTP 非 200 状态（408、429、5xx 除外），子类也表示平台服务内部错误。"""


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
