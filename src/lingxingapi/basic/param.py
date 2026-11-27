# -*- coding: utf-8 -*-
from __future__ import annotations

from pydantic import Field, field_validator
from lingxingapi import utils
from lingxingapi.base.param import Parameter
from lingxingapi.fields import (
    NonEmptyStr,
    CountryCode as CountryCodeField,
    CurrencyCode,
    NonNegativeInt,
)


# . Country Code ----------------------------------------------------------------------------------------------------------------
class CountryCode(Parameter):
    """国家代码（两位字符，保留大小写）。"""

    country_code: CountryCodeField = Field(
        description="两字符国家代码，例如 \"US\" 或 \"CA\"；保留输入大小写",
        examples=["US"],
    )


# . Rename Sellers --------------------------------------------------------------------------------------------------------------
class RenameSeller(Parameter):
    """单店改名参数；SID 允许为零，名称去除首尾空白后必须非空。"""

    sid: NonNegativeInt = Field(
        description="领星店铺ID (Seller.sid)",
        examples=[10041],
    )
    name: NonEmptyStr = Field(
        description="新的店铺名称",
        examples=["sample-1"],
    )


class RenameSellers(Parameter):
    """将单项或非空 list/tuple 的改名参数归一化为原生字典列表。"""

    renames: list[object] = Field(
        description="修改店铺名称参数列表 [原参数 'sid_name_list']",
        examples=[[{"name": "sample-1", "sid": 10041}]],
        # - - - - - - - - - -
        alias="sid_name_list",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("renames", mode="before")
    @classmethod
    def _validate_renames(cls, v: object) -> list[dict[str, int | str]]:
        """逐项处理店铺改名；支持单项或非空列表、元组，保留输入顺序。"""
        if isinstance(v, (list, tuple)):
            if len(v) <= 0:
                raise ValueError("必须提供至少一个 rename 来修改店铺名称")
            res = [RenameSeller.model_validate_params(i) for i in v]
        else:
            res = [RenameSeller.model_validate_params(v)]
        return res


# . Excahnge Rate ---------------------------------------------------------------------------------------------------------------
class ExchangeRate(Parameter):
    """汇率查询月份。"""

    date: str = Field(
        description='日期, 格式为 "YYYY-MM"',
        examples=["2026-09"],
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("date", mode="before")
    @classmethod
    def _validate_date(cls, v: object) -> str:
        """取查询月份（YYYY-MM）。"""
        dt = utils.validate_datetime(v, True, "汇率日期 date")
        return "%04d-%02d" % (dt.year, dt.month)


# . Edit Exchange Rate ----------------------------------------------------------------------------------------------------------
class EditExchangeRate(Parameter):
    """汇率修改参数。"""

    date: str = Field(
        description='汇率日期, 格式为 "YYYY-MM"',
        examples=["2016-12"],
    )
    currency_code: CurrencyCode = Field(
        description='货币代码, 如 "CNY", "USD", "EUR" [原参数 \'code\']',
        examples=["VND"],
        # - - - - - - - - - -
        alias="code",
    )
    user_rate: str = Field(
        description="1 单位该币种折合的人民币金额；须为有限正数，量化至十位小数，极小的正数可能归零 [原参数 'my_rate']",
        examples=["0.0003000000"],
        # - - - - - - - - - -
        alias="my_rate",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("date", mode="before")
    @classmethod
    def _validate_date(cls, v: object) -> str:
        """取修改月份（YYYY-MM）。"""
        dt = utils.validate_datetime(v, False, "汇率日期 date")
        return "%04d-%02d" % (dt.year, dt.month)

    @field_validator("user_rate", mode="before")
    @classmethod
    def _validate_user_rate(cls, v: object) -> str:
        """汇率须为有限正数，量化至 10 位小数；极小正数可能归零。"""
        return str(utils.validate_exchange_rate(v, "用户自定义汇率 user_rate"))
