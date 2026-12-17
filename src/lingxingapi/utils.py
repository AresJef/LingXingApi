from __future__ import annotations

import datetime
from base64 import b64encode as _b64encode
from hashlib import md5 as _hashlib_md5
from time import time as _unix_time
from typing import TYPE_CHECKING, cast
from urllib.parse import quote_plus as _urllib_quote

from Crypto.Cipher import AES
from Crypto.Cipher._mode_ecb import EcbMode
from Crypto.Util.Padding import pad
from orjson import OPT_SORT_KEYS
from orjson import dumps as _orjson_dumps
from rstimes import Pydt

if TYPE_CHECKING:
    from numpy import datetime64

# Constants ------------------------------------------------------------------------------------------------------------
__all__ = ["md5_encrypt", "generate_sign", "now_ts", "DEFAULT_DATE", "parse_datetime"]
DEFAULT_DATE: datetime.date = datetime.date(1970, 1, 1)


# Cryptography ---------------------------------------------------------------------------------------------------------
def md5_encrypt(text: str) -> str:
    """计算字符串的 UTF-8 MD5 摘要。

    Args:
        text: 要计算摘要的字符串。

    Returns:
        str: 大写的 32 位十六进制摘要。

    Raises:
        UnicodeEncodeError: text 无法编码为 UTF-8。

    Examples:
        >>> md5_encrypt("abc")
        '900150983CD24FB0D6963F7D28E17F72'
    """
    return _hashlib_md5(text.encode("utf-8")).hexdigest().upper()


def generate_sign(params: dict[str, object], app_cipher: EcbMode) -> str:
    """按领星请求协议生成签名，不修改参数字典。

    先按 Python 键顺序排序，仅跳过 None 或等于空串的值。dict/list/tuple
    由 orjson 按嵌套字典键排序序列化，其余值按字符串格式化；False、零和
    空容器均保留。随后连接 key=value、计算大写 MD5、填充、AES-ECB 加密、
    Base64 编码，再以 quote_plus(safe="") 编码。每次调用重新生成签名。

    Args:
        params: 含公共参数和业务参数的字典；SDK 使用字符串键。
        app_cipher: 基于 appId 创建的 AES-ECB 加密器。

    Returns:
        str: URL 编码后的请求签名。

    Raises:
        TypeError: 键无法排序或嵌套值不能由 orjson 序列化。
        ValueError: 加密器拒绝输入。

    Examples:
        >>> cipher = AES.new(b"0" * 16, AES.MODE_ECB)
        >>> isinstance(generate_sign({"value": 0}, cipher), str)
        True
    """
    # 1–3: 对参数进行排序, 并转换为字符串
    items: list[str] = []
    for key in sorted(params.keys()):
        val = params[key]
        if val is None or val == "":
            continue
        if isinstance(val, (dict, list, tuple)):
            val = _orjson_dumps(val, option=OPT_SORT_KEYS).decode("utf-8")
        items.append(f"{key!s}={val!s}")
    canonical: str = "&".join(items)

    # 4: 使用 hashlib.md5 计算字符串的 MD5 值, 并转换为大写十六进制字符串
    md5hex: str = md5_encrypt(canonical)

    # 5: AES-ECB加密, 使用 PKCS#7 填充
    encrypt: bytes = app_cipher.encrypt(pad(md5hex.encode("utf-8"), AES.block_size))

    # 6: 使用 base64 编码, 并进行 URL 安全的编码
    return _urllib_quote(_b64encode(encrypt).decode("utf-8"), safe="")


# Time --------------------------------------------------------------------------------------------------------------
def now_ts() -> int:
    """取得墙上时钟的 Unix 时间戳，按 int 截断到秒。

    Returns:
        int: 当前 Unix 秒数，不是单调时钟值。

    Examples:
        >>> isinstance(now_ts(), int)
        True
    """
    return int(_unix_time())


def parse_datetime(dt: object, param_name: str = "date") -> Pydt:
    """解析日期参数。

    Args:
        dt: 日期输入。
        param_name: 参数名。

    Returns:
        Pydt: 解析后的日期。

    Examples:
        >>> parse_datetime("2026-09").strftime("%Y-%m-%d")
        '2026-09-01'
    """
    if isinstance(dt, bool):
        raise ValueError(f"{param_name} 不接受布尔值")
    if dt is None:
        raise ValueError(f"{param_name!s} 参数不能为 None.")
    try:
        # 由 rsTimes 判定输入是否可解析，保留原始解析异常作为原因。
        value = cast("str | datetime.date | int | float | datetime64", dt)
        return Pydt.parse(value, default=DEFAULT_DATE)
    except Exception as err:
        raise ValueError(
            f"{param_name!s} 参数值 {dt!r} 无法被解析为日期对象."
        ) from err


# 部分平台的 strftime 不会把不足四位的年份补零。直接读取墙钟字段，保留本地日期和时间。
def _format_month(dt: datetime.date) -> str:
    return f"{dt.year:04d}-{dt.month:02d}"


def _format_date(dt: datetime.date) -> str:
    return f"{_format_month(dt)}-{dt.day:02d}"


def _format_datetime(dt: datetime.datetime) -> str:
    return f"{_format_date(dt)} {dt.hour:02d}:{dt.minute:02d}:{dt.second:02d}"
