from __future__ import annotations

import datetime
import math
from decimal import Decimal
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
from pydantic_core import CoreSchema, SchemaValidator, core_schema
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
        choices = tuple(handler(member) for member in members) if members else (handler(source),)
        # 字段级 strict 会落在内层分支上，枚举守卫也必须遵循相同的默认值。
        # 调用级 strict 仍由 Pydantic 同时覆盖外层和内层。
        strict_defaults = {choice.get("strict") for choice in choices}
        field_strict = strict_defaults.pop() if len(strict_defaults) == 1 else None
        if members:
            numeric: CoreSchema = core_schema.union_schema(list(choices))
            strict: CoreSchema = core_schema.union_schema([
                {**choice, "strict": True} for choice in choices
            ])
        else:
            numeric = choices[0]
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

        json_guard = core_schema.union_schema([boolean, core_schema.any_schema()])
        accepts_text = str in members
        accepts_float = any(choice["type"] == "float" for choice in choices)
        if accepts_text:
            # Rust 的 Unicode 空白集比 Python str.strip 少四个分隔符。
            forbidden = core_schema.str_schema(
                pattern=r"^[\s\x1c-\x1f]*[+-]?(?i-u:nan|inf(?:inity)?)[\s\x1c-\x1f]*$"
            )
            text_guard = core_schema.union_schema(
                [core_schema.chain_schema([forbidden, sentinel]), core_schema.any_schema()],
                mode="left_to_right",
            )
            validate_text = SchemaValidator(text_guard).validate_python

        def guarded_steps(schema: CoreSchema, *, strict_mode: bool) -> list[CoreSchema]:
            # 只按枚举原值校验，避免 __index__ 等协议将开关或文本改写成数字。
            # 普通枚举只在宽松模式下解包，混入标量类型的枚举保留对应类型。
            def guard_enum(value: Enum) -> object:
                raw = value.value
                if type(raw) is str:
                    if accepts_text:
                        return validate_text(raw) if not strict_mode or isinstance(value, str) else None
                    return raw if isinstance(value, str) else None
                if type(raw) is int:
                    if isinstance(value, int):
                        return raw
                elif type(raw) is float and math.isfinite(raw):
                    if isinstance(value, float):
                        return raw
                    if not accepts_float:
                        return None
                else:
                    return None
                if strict_mode or numeric["type"] == "float":
                    return None
                return str(raw) if accepts_text else raw

            def guard_python(value: object) -> object:
                # 精确类型判断不放过 IntEnum、StrEnum 或混入 float 的枚举。
                kind = type(value)
                if kind is int or kind is float or kind is str:
                    return value
                if kind is bool:
                    return None
                if kind is Decimal or kind is bytes or value is None:
                    return value
                return guard_enum(value) if isinstance(value, Enum) else value

            guard = core_schema.json_or_python_schema(
                json_schema=json_guard,
                python_schema=core_schema.no_info_plain_validator_function(guard_python),
                metadata=metadata,
            )
            steps: list[CoreSchema] = [guard, schema]
            if accepts_text:
                # bytes 等输入也可能在联合转换后才成为禁用文本。
                output = core_schema.is_instance_schema((str, int, float), metadata=metadata)
                steps.extend([text_guard, output])
            return steps

        return core_schema.lax_or_strict_schema(
            core_schema.chain_schema(guarded_steps(numeric, strict_mode=False)),
            core_schema.chain_schema(guarded_steps(strict, strict_mode=True)),
            strict=field_strict,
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
