# -*- coding: utf-8 -*-
from __future__ import annotations

import datetime
from typing import Annotated, TypeAlias, TypeVar
from pydantic import BeforeValidator, Field, StringConstraints, TypeAdapter
from lingxingapi.utils import parse_datetime
from pydantic import NonNegativeInt, NonNegativeFloat

# Custom Field -----------------------------------------------------------------------------------------------------------------
NonEmptyStr = Annotated[str, Field(min_length=1)]  # 非空字符串
CountryCode = Annotated[str, Field(min_length=2, max_length=2)]  # 国家代码, 2位字符
CurrencyCode = Annotated[str, Field(min_length=3, max_length=3)]  # 货币代码, 3位字符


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
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _response_time(value: object) -> object:
    return default_response_time() if value is None else value


ResponseMessage: TypeAlias = Annotated[str, BeforeValidator(_response_message)]
ResponseTime: TypeAlias = Annotated[str, BeforeValidator(_response_time)]


NonNegativeIntList: TypeAlias = list[Annotated[int, Field(strict=True, ge=0)]]
IntList: TypeAlias = list[Annotated[int, Field(strict=True)]]
NonEmptyStrList: TypeAlias = list[
    Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1)]
]
RawStrList: TypeAlias = list[
    Annotated[str, StringConstraints(strip_whitespace=False, strict=True)]
]

_int_list = TypeAdapter(NonNegativeIntList)
_str_list = TypeAdapter(NonEmptyStrList)


def _csv_ints(value: object) -> str:
    return ",".join(map(str, _int_list.validate_python(value)))


def _csv_strings(value: object) -> str:
    return ",".join(_str_list.validate_python(value))


def _date(value: object) -> str:
    return parse_datetime(value).strftime("%Y-%m-%d")


def _month(value: object) -> str:
    return parse_datetime(value).strftime("%Y-%m")


def _datetime(value: object) -> str:
    return parse_datetime(value).strftime("%Y-%m-%d %H:%M:%S")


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
