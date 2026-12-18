from __future__ import annotations

import datetime
import math
from enum import Enum
from typing import Annotated, TypeAlias, TypeVar, get_args

from pydantic import (
    AfterValidator,
    BeforeValidator,
    Field,
    FiniteFloat,
    GetCoreSchemaHandler,
    GetJsonSchemaHandler,
    NonNegativeInt,
    StringConstraints,
    TypeAdapter,
)
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema, core_schema
from rstimes import parse_str

from lingxingapi.utils import DEFAULT_DATE, _format_date, _format_datetime, _format_month, parse_datetime

# Custom Field -----------------------------------------------------------------------------------------------------------------
NonEmptyStr: TypeAlias = Annotated[str, Field(min_length=1)]  # 非空字符串
CountryCode: TypeAlias = Annotated[str, Field(min_length=2, max_length=2)]  # 国家代码, 2位字符
CurrencyCode: TypeAlias = Annotated[str, Field(min_length=3, max_length=3)]  # 货币代码, 3位字符


class NonBool:
    """在数值转换前拒绝布尔值。上下限放在此标记之前，可空联合放在外层。"""

    @classmethod
    def __get_pydantic_core_schema__(
        cls, source: object, handler: GetCoreSchemaHandler
    ) -> CoreSchema:
        members = get_args(source)
        if type(None) in members:
            raise TypeError("可空联合必须放在 NonBool 守卫外层")
        if members:
            # 字段级 strict 约束必须分别施加在联合的每个分支上。
            numeric: CoreSchema = core_schema.union_schema([handler(member) for member in members])
            strict: CoreSchema = core_schema.union_schema([
                {**choice, "strict": True} for choice in numeric["choices"]
            ])
        else:
            numeric = handler(source)
            strict = {**numeric, "strict": True}

        # 将禁用值映射到 None，由紧随其后的非空分支拒绝。
        sentinel = core_schema.with_default_schema(
            core_schema.none_schema(), on_error="default", default=None
        )
        # 调用级 strict=False 可覆盖严格设置。smart 联合让原始数字和字符串
        # 优先于宽松布尔转换，在 Python 和 JSON 输入中都只拦截真正的布尔值。
        boolean = core_schema.chain_schema([core_schema.bool_schema(strict=True), sentinel])
        # chain 的输入、输出文档都沿用联合本身，隐藏内部哨兵。
        metadata = {"pydantic_js_annotation_functions": [lambda schema, generate: generate(numeric)]}

        # 宽松 int 会直接返回普通 Enum.value，str 还会将布尔枚举转成文本。
        # 仅检查特殊输入，合法枚举仍交原分支处理严格模式、上下限与转换。
        def guard_enum(value: object) -> object:
            if not isinstance(value, Enum):
                return value
            raw = value.value
            if type(raw) is int:
                return value
            if type(raw) is float and FiniteFloat in members and math.isfinite(raw):
                return value
            if type(raw) is str and str in members:
                return value
            return None

        # JSON 没有枚举，独立 float 分支也不会解包枚举。只在有 int 分支时
        # 增加 Python 守卫，常用标量仍由原生分支直接处理。
        guard: CoreSchema = core_schema.union_schema([boolean, core_schema.any_schema()], metadata=metadata)
        if source is int or int in members:
            guard = core_schema.json_or_python_schema(
                json_schema=guard,
                python_schema=core_schema.union_schema([
                    boolean,
                    core_schema.is_instance_schema((int, float, str, type(None))),
                    core_schema.no_info_plain_validator_function(guard_enum),
                ]),
                metadata=metadata,
            )
        steps = [guard, numeric]
        strict_steps = [guard, strict]
        if str in members:
            # int 分支也可能解包出 Enum 的字符串值，必须检查整个联合的最终输出。
            # Rust 的 Unicode 空白集比 Python str.strip 少四个分隔符。
            forbidden = core_schema.str_schema(
                pattern=r"^[\s\x1c-\x1f]*[+-]?(?i-u:nan|inf(?:inity)?)[\s\x1c-\x1f]*$"
            )
            text_guard = core_schema.union_schema(
                [core_schema.chain_schema([forbidden, sentinel]), core_schema.any_schema()],
                mode="left_to_right",
            )
            output = core_schema.is_instance_schema((str, int, float), metadata=metadata)
            for branch in (steps, strict_steps):
                branch.extend([text_guard, output])
        return core_schema.lax_or_strict_schema(
            core_schema.chain_schema(steps),
            core_schema.chain_schema(strict_steps),
        )

    @classmethod
    def __get_pydantic_json_schema__(
        cls, schema: CoreSchema, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        return handler(schema)


NonBoolNonNegativeInt: TypeAlias = Annotated[int, Field(ge=0), NonBool]
NonBoolInt: TypeAlias = Annotated[int, NonBool]
NonNegativeFloat: TypeAlias = Annotated[FiniteFloat, Field(ge=0), NonBool]
FiniteNumber: TypeAlias = Annotated[int | FiniteFloat, NonBool]
FiniteNumberOrStr: TypeAlias = Annotated[str | int | FiniteFloat, NonBool]


def parse_response_date(value: str) -> str:
    """将响应日期格式化为 YYYY-MM-DD，年月取当月首日。"""
    if not isinstance(value, str):
        raise ValueError("响应日期必须是字符串")
    return _format_date(parse_str(value, default=DEFAULT_DATE))


ResponseDateStr: TypeAlias = Annotated[str, AfterValidator(parse_response_date)]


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


def _comma_separated_list(value: object) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, str):
        raise ValueError("逗号分隔的列表必须是字符串")
    return value.split(",") if value else []


CommaSeparatedList: TypeAlias = Annotated[list[_T], BeforeValidator(_comma_separated_list)]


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
    "NonBool",
    "NonBoolNonNegativeInt",
    "NonBoolInt",
    "FiniteNumber",
    "FiniteNumberOrStr",
    "ResponseDateStr",
    "parse_response_date",
    "CommaSeparatedList",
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
