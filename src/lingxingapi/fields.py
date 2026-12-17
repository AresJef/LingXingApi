from __future__ import annotations

import datetime
from typing import Annotated, TypeAlias, TypeVar

from pydantic import (
    BeforeValidator,
    Field,
    NonNegativeFloat,
    NonNegativeInt,
    StringConstraints,
    TypeAdapter,
)

from lingxingapi.utils import _format_date, _format_datetime, _format_month, parse_datetime

# Custom Field -----------------------------------------------------------------------------------------------------------------
NonEmptyStr: TypeAlias = Annotated[str, Field(min_length=1)]  # 非空字符串
CountryCode: TypeAlias = Annotated[str, Field(min_length=2, max_length=2)]  # 国家代码, 2位字符
CurrencyCode: TypeAlias = Annotated[str, Field(min_length=3, max_length=3)]  # 货币代码, 3位字符


def _int_or_none_to_zero(value: object) -> object:
    return 0 if value is None or value == "" else value


def _float_or_none_to_zero(value: object) -> object:
    return 0.0 if value is None or value == "" else value


def _str_or_none_to_blank(value: object) -> object:
    return "" if value is None else value


IntOrNone2Zero: TypeAlias = Annotated[int, BeforeValidator(_int_or_none_to_zero)]
FloatOrNone2Zero: TypeAlias = Annotated[float, BeforeValidator(_float_or_none_to_zero)]
StrOrNone2Blank: TypeAlias = Annotated[str, BeforeValidator(_str_or_none_to_blank)]


_T = TypeVar("_T")


def _list_or_none_to_empty(value: object) -> object:
    return [] if value is None else value


ListOrNone2Empty: TypeAlias = Annotated[
    list[_T], BeforeValidator(_list_or_none_to_empty)
]


def _response_message(value: object) -> object:
    return "success" if value is None else value


def default_response_time() -> str:
    return _format_datetime(datetime.datetime.now())


def _response_time(value: object) -> object:
    return default_response_time() if value is None else value


ResponseMessage: TypeAlias = Annotated[str, BeforeValidator(_response_message)]
ResponseTime: TypeAlias = Annotated[str, BeforeValidator(_response_time)]


def _as_list(value: object) -> list[object] | tuple[object, ...]:
    """仅接受单个值或列表、元组，元素类型由各字段严格校验。"""
    if isinstance(value, (list, tuple)):
        return value
    if isinstance(value, (str, int)):
        return [value]
    raise ValueError("参数必须是单个值、列表或元组")


AllowEmptyNonNegativeIntList: TypeAlias = Annotated[
    list[Annotated[int, Field(strict=True, ge=0)]], BeforeValidator(_as_list)
]
NonNegativeIntList: TypeAlias = Annotated[AllowEmptyNonNegativeIntList, Field(min_length=1)]
IntList: TypeAlias = Annotated[
    list[Annotated[int, Field(strict=True)]], Field(min_length=1), BeforeValidator(_as_list)
]
NonEmptyStrList: TypeAlias = Annotated[
    list[Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1)]],
    BeforeValidator(_as_list),
]
RawStrList: TypeAlias = Annotated[
    list[Annotated[str, StringConstraints(strip_whitespace=False, strict=True)]],
    Field(min_length=1),
    BeforeValidator(_as_list),
]

_int_list = TypeAdapter(NonNegativeIntList)
_str_list = TypeAdapter(NonEmptyStrList)


def _csv_ints(value: object) -> str:
    return ",".join(map(str, _int_list.validate_python(value)))


def _csv_strings(value: object) -> str:
    return ",".join(_str_list.validate_python(value))


def _date(value: object) -> str:
    return _format_date(parse_datetime(value))


def _month(value: object) -> str:
    return _format_month(parse_datetime(value))


def _datetime(value: object) -> str:
    return _format_datetime(parse_datetime(value))


CsvNonNegativeInts: TypeAlias = Annotated[str, BeforeValidator(_csv_ints)]
CsvNonEmptyStrs: TypeAlias = Annotated[str, BeforeValidator(_csv_strings)]
DateStr: TypeAlias = Annotated[str, BeforeValidator(_date)]
MonthStr: TypeAlias = Annotated[str, BeforeValidator(_month)]
DateTimeStr: TypeAlias = Annotated[str, BeforeValidator(_datetime)]

__all__ = [
    "NonNegativeInt",
    "NonNegativeFloat",
    "NonEmptyStr",
    "CountryCode",
    "CurrencyCode",
    "IntOrNone2Zero",
    "FloatOrNone2Zero",
    "StrOrNone2Blank",
    "ListOrNone2Empty",
    "ResponseMessage",
    "ResponseTime",
    "default_response_time",
    "AllowEmptyNonNegativeIntList",
    "NonNegativeIntList",
    "IntList",
    "CsvNonNegativeInts",
    "NonEmptyStrList",
    "CsvNonEmptyStrs",
    "RawStrList",
    "DateStr",
    "MonthStr",
    "DateTimeStr",
]
