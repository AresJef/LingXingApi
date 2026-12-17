from __future__ import annotations

from collections.abc import Callable
from typing import Literal, TypedDict
from pydantic import BaseModel, ConfigDict, Field
from pydantic.main import IncEx
from lingxingapi.fields import NonBoolNonNegativeInt


class _DumpOptions(TypedDict, total=False):
    fallback: Callable[[object], object]


def _sort_parameter_value(value: object) -> object:
    if type(value) is dict:
        return {key: _sort_parameter_value(item) for key, item in sorted(value.items())}
    if type(value) is list:
        return [_sort_parameter_value(item) for item in value]
    if type(value) is tuple:
        return tuple(_sort_parameter_value(item) for item in value)
    return value


# 基础模型 -----------------------------------------------------------------------------------------------------------------------
class Parameter(BaseModel):
    model_config = ConfigDict(
        populate_by_name=True,
        str_strip_whitespace=True,
    )

    def model_dump_params(
        self,
        *,
        include: IncEx | None = None,
        exclude: IncEx | None = None,
        context: object = None,
        by_alias: bool | None = True,
        exclude_unset: bool = False,
        exclude_defaults: bool = False,
        exclude_none: bool = True,
        round_trip: bool = False,
        warnings: bool | Literal["none", "warn", "error"] = True,
        fallback: Callable[[object], object] | None = None,
        serialize_as_any: bool = False,
    ) -> dict[str, object]:
        """将模型转换为字典, 并递归按字母顺序排序字典键 `<'dict'>`.

        非 None 的 fallback 转交给 Pydantic 的 BaseModel.model_dump，需该版本支持此参数。
        """
        dump_kwargs: _DumpOptions = {"fallback": fallback} if fallback is not None else {}
        res = self.model_dump(
            mode="python",
            include=include,
            exclude=exclude,
            context=context,
            by_alias=by_alias,
            exclude_unset=exclude_unset,
            exclude_defaults=exclude_defaults,
            exclude_none=exclude_none,
            round_trip=round_trip,
            warnings=warnings,
            serialize_as_any=serialize_as_any,
            **dump_kwargs,
        )
        return {key: _sort_parameter_value(value) for key, value in sorted(res.items())}

    @classmethod
    def model_validate_params(cls, data: object) -> dict[str, object]:
        """将传入的数据进行验证, 转换为字典, 且递归按字母顺序排序字典键"""
        if isinstance(data, BaseModel) and not isinstance(data, cls):
            data = data.model_dump()
        return cls.model_validate(data).model_dump_params()


# 公用参数 -----------------------------------------------------------------------------------------------------------------------
class PageOffsetAndLength(Parameter):
    offset: NonBoolNonNegativeInt | None = Field(
        description="分页偏移量。",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    length: NonBoolNonNegativeInt | None = Field(
        description="每页请求的记录数。",
        examples=[2],
        # - - - - - - - - - -
        default=None,
    )
