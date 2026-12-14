# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import Any, Optional
from typing_extensions import Self
from pydantic import ValidationInfo, Field, field_validator, model_validator
from lingxingapi import utils
from lingxingapi.base.param import PageOffsetAndLength
from lingxingapi.fields import NonEmptyStr, NonNegativeInt, CurrencyCode


# 工具数据 ----------------------------------------------------------------------------------------------------------------------
# . Monitor Keywords
class MonitorKeywords(PageOffsetAndLength):
    """查询关键词监控的参数。"""

    offset: Optional[NonNegativeInt] = Field(
        description="从第几条记录开始返回，以跳过条数计，默认 0。",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    length: Optional[NonNegativeInt] = Field(
        description="每页返回的最大记录数，默认 20，可填 1 至 2000。",
        examples=[2000],
        # - - - - - - - - - -
        default=None,
    )
    mid: Optional[NonNegativeInt] = Field(
        description="领星国家 ID，为单个整数；此接口可能不按国家筛选。",
        examples=[1],
        # - - - - - - - - - -
        default=None,
    )
    start_date: Optional[str] = Field(
        description="关键词开始监控日期的下限（含），格式 YYYY-MM-DD；须同时提供结束日期才筛选。",
        examples=["2025-10-30"],
        # - - - - - - - - - -
        default=None,
    )
    end_date: Optional[str] = Field(
        description="关键词开始监控日期的上限（含），格式 YYYY-MM-DD；须同时提供开始日期才筛选。",
        examples=["2025-10-30"],
        # - - - - - - - - - -
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _validate_date(cls, v: Any, info: ValidationInfo) -> Optional[str]:
        if v is None:
            return v
        dt = utils.validate_datetime(v, False, "关键词创建日期 %s" % info.field_name)
        return "%4d-%02d-%02d" % (dt.year, dt.month, dt.day)


# . Monitor Asins
class MonitorAsins(PageOffsetAndLength):
    """查询竞品监控列表的参数。"""

    offset: Optional[NonNegativeInt] = Field(
        description="分页偏移量，默认 0，按整页定位；例如页长为 2 时，偏移量 2 和 3 均从第 3 条开始。",
        examples=[2],
        # - - - - - - - - - -
        default=None,
    )
    length: Optional[NonNegativeInt] = Field(
        description="每页返回的最大记录数，默认 20，上限 200；设为 0 时只返回总数，不返回明细。",
        examples=[2],
        # - - - - - - - - - -
        default=None,
    )
    start_time: Optional[str] = Field(
        description="竞品更新时间的起点；传入后不保证按该时间筛选。",
        examples=["2026-11-30"],
        # - - - - - - - - - -
        default=None,
    )
    end_time: Optional[str] = Field(
        description="竞品更新时间的终点；传入后不保证按该时间筛选。",
        examples=["2026-12-03"],
        # - - - - - - - - - -
        default=None,
    )
    monitor_levels: Optional[list] = Field(
        description="竞品等级筛选：0 未分级，1 A，2 B，3 C，4 D；可同时选择多个等级。 [原参数 'levels']",
        examples=[[0]],
        # - - - - - - - - - -
        default=None,
        alias="levels",
    )
    search_field: Optional[NonEmptyStr] = Field(
        description="搜索字段；使用 asin 按 ASIN 查询。",
        examples=["asin"],
        # - - - - - - - - - -
        default=None,
    )
    search_value: Optional[NonEmptyStr] = Field(
        description="按 ASIN 精确查询；建议一次传一个完整 ASIN，传入多个可能返回空结果。",
        examples=["TESTASIN01"],
        # - - - - - - - - - -
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("start_time", "end_time", mode="before")
    @classmethod
    def _validate_datetime(cls, v: Any, info: ValidationInfo) -> Optional[str]:
        if v is None:
            return v
        dt = utils.validate_datetime(v, True, "更新时间 %s" % info.field_name)
        return "%4d-%02d-%02d %02d:%02d:%02d" % (
            dt.year,
            dt.month,
            dt.day,
            dt.hour,
            dt.minute,
            dt.second,
        )

    @field_validator("monitor_levels", mode="before")
    @classmethod
    def _validate_levels(cls, v) -> list[int] | None:
        if v is None:
            return None
        return utils.validate_array_of_unsigned_int(v, "监控等级 monitor_levels")

    @field_validator("search_value", mode="before")
    @classmethod
    def _validate_search_value(cls, v) -> str | None:
        if v is None:
            return None
        return ",".join(utils.validate_array_of_non_empty_str(v, "搜索值 search_value"))


# . Product Alerts
class ProductAlerts(PageOffsetAndLength):
    """查询商品预警消息的参数。"""

    start_date: str = Field(
        description="提醒日期的起点（含），格式 YYYY-MM-DD。与 end_date 相差不超过 90 天。",
        examples=["2026-09-05"],
    )
    end_date: str = Field(
        description="提醒日期的终点（含），格式 YYYY-MM-DD。与 start_date 相差不超过 90 天。",
        examples=["2026-12-03"],
    )
    status: int = Field(
        description="消息处理状态筛选：0 仅待处理，1 全部（含已处理和待处理）。 [原参数 'show_status']",
        examples=[1],
        # - - - - - - - - - -
        alias="show_status",
    )
    sids: list[int] | None = Field(
        description="店铺 ID 列表。",
        examples=[[1]],
        # - - - - - - - - - -
        default=None,
    )
    alert_model_ids: list[int] | None = Field(
        description="预警模型 ID 列表：1 Listing 调价、2 FBA 费变更、3 Listing 下架、6 FBA 费异常、7 折扣异常、18 业务指标、20 折扣叠加、21 Buy Box 丢失、26 父 ASIN 变更。 [原参数 'model_id_list']",
        examples=[[1]],
        # - - - - - - - - - -
        default=None,
        alias="model_id_list",
    )
    search_field: str | None = Field(
        description="搜索字段：rule_name 规则名称、asin ASIN、msku MSKU；搜索时与 search_value 一起传。",
        examples=["asin"],
        # - - - - - - - - - -
        default=None,
    )
    search_value: str | None = Field(
        description="搜索值，一次传一个字符串；与 search_field 一起传。",
        examples=["B000000001"],
        # - - - - - - - - - -
        default=None,
    )


# . Inventory Alerts
class InventoryAlerts(PageOffsetAndLength):
    """查询库存预警消息的参数。"""

    start_date: str = Field(
        description="提醒日期的起点（含），格式 YYYY-MM-DD。领星文档规定起止日期相差不超过 90 天。",
        examples=["2026-11-04"],
    )
    end_date: str = Field(
        description="提醒日期的终点（含），格式 YYYY-MM-DD。领星文档规定起止日期相差不超过 90 天。",
        examples=["2026-12-03"],
    )
    status: int = Field(
        description="消息处理状态筛选：0 仅待处理，1 全部（含待处理和已处理）。 [原参数 'show_status']",
        examples=[1],
        # - - - - - - - - - -
        alias="show_status",
    )
    alert_model_ids: list[int] | None = Field(
        description="预警模型 ID 列表：4 本地库存、5 亚马逊库存、22 本地库龄、23 亚马逊库龄。 [原参数 'model_id_list']",
        examples=[[4]],
        # - - - - - - - - - -
        default=None,
        alias="model_id_list",
    )
    product_types: list[int] | None = Field(
        description="监控对象的类型列表：2 按 MSKU，3 按 SKU、仓库、店铺和 FNSKU 的组合。 [原参数 'product_type_list']",
        examples=[[3]],
        # - - - - - - - - - -
        default=None,
        alias="product_type_list",
    )
