# -*- coding: utf-8 -*-
from __future__ import annotations

import datetime
from typing import Annotated, TypeAlias, TypeVar
from pydantic import BeforeValidator, Field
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


ListOrNone2Empty: TypeAlias = Annotated[list[_T], BeforeValidator(_list_or_none_to_empty)]


def _response_message(value: object) -> object:
    return "success" if value is None else value


def default_response_time() -> str:
    now = datetime.datetime.now()
    return "%04d-%02d-%02d %02d:%02d:%02d" % (
        now.year, now.month, now.day, now.hour, now.minute, now.second
    )


def _response_time(value: object) -> object:
    return default_response_time() if value is None else value


ResponseMessage: TypeAlias = Annotated[str, BeforeValidator(_response_message)]
ResponseTime: TypeAlias = Annotated[str, BeforeValidator(_response_time)]
