from __future__ import annotations

from decimal import Decimal
from pydantic import Field, field_validator
from lingxingapi import fields
from lingxingapi.base.param import Parameter
from lingxingapi.fields import (
    NonBoolNonNegativeInt,
    NonEmptyStr,
    CountryCode as CountryCodeField,
    CurrencyCode,
)


def _validate_exchange_rate(rate: object, param_name: str) -> Decimal:
    """解析有限正汇率，并按当前 Decimal context 量化到十位小数。

    float 及其他非 str/Decimal 对象先转为字符串，再构造 Decimal。
    量化使用当前精度、舍入和 traps，可能设置 context flags；极小正数可
    量化为零，关闭异常 trap 时仍拒绝非有限的量化结果。

    Args:
        rate: 原始汇率，常见输入为 str、int、float 或 Decimal。
        param_name: 用于构建错误信息的参数名称。

    Returns:
        Decimal: 当前 context 下的量化结果，正常有限结果的指数为 -10。

    Raises:
        ValueError: 转换失败、输入非有限或小于或等于零。
            转换异常保留为 cause。
        decimal.DecimalException: 量化触发的 context 异常（如 InvalidOperation）
            原样传播，不包装为 ValueError。

    Examples:
        >>> str(_validate_exchange_rate("1.25", "rate"))
        '1.2500000000'
    """
    if isinstance(rate, str):
        try:
            rate = Decimal(rate)
        except Exception as err:
            raise ValueError(
                "%s 参数值 %r 无法被解析为 Decimal 对象." % (param_name, rate)
            ) from err

    elif not isinstance(rate, Decimal):
        try:
            rate = Decimal(str(rate))
        except Exception as err:
            raise ValueError(
                "%s 参数值 %r 无法被解析为 Decimal 对象." % (param_name, rate)
            ) from err

    if not rate.is_finite() or rate <= 0:
        raise ValueError("%s 参数值必须为正数, 而非 %s." % (param_name, rate))

    result = rate.quantize(Decimal("0.0000000000"))
    if not result.is_finite():
        raise ValueError("%s 参数值必须为正数, 而非 %s." % (param_name, result))
    return result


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

    sid: NonBoolNonNegativeInt = Field(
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

    date: fields.MonthStr = Field(
        description='日期, 格式为 "YYYY-MM"',
        examples=["2026-09"],
    )


# . Edit Exchange Rate ----------------------------------------------------------------------------------------------------------
class EditExchangeRate(Parameter):
    """汇率修改参数。"""

    date: fields.MonthStr = Field(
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

    @field_validator("user_rate", mode="before")
    @classmethod
    def _validate_user_rate(cls, v: object) -> str:
        """汇率须为有限正数，量化至 10 位小数；极小正数可能归零。"""
        return str(_validate_exchange_rate(v, "用户自定义汇率 user_rate"))
