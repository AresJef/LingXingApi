# -*- coding: utf-8 -*-
from __future__ import annotations

from datetime import UTC
from typing import Optional
from pydantic import ValidationInfo, Field, field_validator
from lingxingapi import utils
from lingxingapi.fields import NonEmptyStr, NonNegativeInt
from lingxingapi.base.param import Parameter, PageOffsetAndLength


# 店铺共享参数 --------------------------------------------------------------------------------------------------------------------
class Seller(PageOffsetAndLength):
    """店铺共享参数"""

    sid: NonNegativeInt = Field(
        description="领星店铺 ID。",
        examples=[90001],
    )


# 订单数据 -----------------------------------------------------------------------------------------------------------------------
# . Orders ---------------------------------------------------------------------------------------------------------------------
class Orders(Seller):
    """按店铺与日期范围查询订单。"""

    start_date: str = Field(
        description="所选日期口径的开始日期，格式为 YYYY-MM-DD；领星文档对下单日期口径注明包含当天。",
        examples=['2026-10-12'],
    )
    end_date: str = Field(
        description="所选日期口径的结束日期，格式为 YYYY-MM-DD；领星文档对下单日期口径注明不包含当天。",
        examples=['2026-10-13'],
    )
    date_type: Optional[NonNegativeInt] = Field(
        description="日期口径：1 为下单日期，2 为亚马逊订单更新时间；不传时由领星默认按 1 查询。",
        examples=[1],
        # - - - - - - - - - -
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _validate_date(cls, v: str, info: ValidationInfo) -> str:
        dt = utils.validate_datetime(v, False, "订单数据日期 %s" % info.field_name)
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)


# . FBA Orders -----------------------------------------------------------------------------------------------------------------
class FbaOrders(Orders):
    """按领星店铺和日期口径查询 FBA 订单。"""

    start_date: str = Field(
        description="按 date_type 筛选的开始日期，包含当天，格式为 YYYY-MM-DD。",
        examples=['2026-10-12'],
    )
    end_date: str = Field(
        description="按 date_type 筛选的结束日期，不包含当天，格式为 YYYY-MM-DD。",
        examples=['2026-10-13'],
    )
    date_type: Optional[NonNegativeInt] = Field(
        description="日期口径：1 为下单日期，2 为配送日期；不传时由领星默认按 1 查询。",
        examples=[1],
        # - - - - - - - - - -
        default=None,
    )
    offset: Optional[NonNegativeInt] = Field(
        description="分页偏移量，不传时领星默认 0。",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    length: Optional[NonNegativeInt] = Field(
        description="每页请求的记录数，不传时领星默认 1000；翻页时建议固定页长。返回零行不代表匹配总数为零。",
        examples=[1000],
        # - - - - - - - - - -
        default=None,
    )


# . FBA Replacement Orders ----------------------------------------------------------------------------------------------------
class FbaReplacementOrders(Seller):
    """按领星店铺和日期范围查询 FBA 换货订单。"""

    start_date: str = Field(
        description="开始日期，包含当天，格式为 YYYY-MM-DD。",
        examples=['2025-11-27'],
    )
    end_date: str = Field(
        description="结束日期，不包含当天，格式为 YYYY-MM-DD。",
        examples=['2026-11-27'],
    )
    offset: Optional[NonNegativeInt] = Field(
        description="分页偏移量，不传时领星默认 0。",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    length: Optional[NonNegativeInt] = Field(
        description="每页请求的记录数，不传时领星默认 1000。",
        examples=[3],
        # - - - - - - - - - -
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _validate_date(cls, v: str, info: ValidationInfo) -> str:
        return Orders._validate_date(v, info)


# . FBA Return Orders -----------------------------------------------------------------------------------------------------------------
class FbaReturnOrders(Orders):
    """按领星店铺和日期口径查询 FBA 退货订单。"""

    start_date: str = Field(
        description="按 date_type 筛选的开始日期，包含当天，格式为 YYYY-MM-DD。",
        examples=['2025-08-03'],
    )
    end_date: str = Field(
        description="按 date_type 筛选的结束日期，不包含当天，格式为 YYYY-MM-DD。",
        examples=['2025-08-10'],
    )
    date_type: Optional[NonNegativeInt] = Field(
        description="日期口径：1 按站点退货日期查询，2 按北京时间的更新日期查询；不传时由领星默认按 1 查询。",
        examples=[1],
        # - - - - - - - - - -
        default=None,
    )
    offset: Optional[NonNegativeInt] = Field(
        description="分页偏移量，不传时领星默认 0。",
        examples=[1],
        # - - - - - - - - - -
        default=None,
    )
    length: Optional[NonNegativeInt] = Field(
        description="每页请求的记录数，不传时领星默认 1000。",
        examples=[1],
        # - - - - - - - - - -
        default=None,
    )


# . FBA Shipments --------------------------------------------------------------------------------------------------------------
class FbaShipments(Seller):
    """按店铺和站点当地发货时间查询 FBA 发货明细。"""

    start_time: str = Field(
        description="发货开始时间，按站点当地时间填写；只传日期时用当天 00:00:00 [原参数 'shipment_date_after']",
        examples=["2026-10-20 00:00:00"],
        # - - - - - - - - - -
        alias="shipment_date_after",
    )
    end_time: str = Field(
        description="发货结束时间，按站点当地时间填写；查到当天结束时请传具体时刻 [原参数 'shipment_date_before']",
        examples=["2026-10-27 00:00:00"],
        # - - - - - - - - - -
        alias="shipment_date_before",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("start_time", "end_time", mode="before")
    @classmethod
    def _validate_time(cls, v: str, info: ValidationInfo) -> str:
        dt = utils.validate_datetime(v, False, "FBA发货订单时间 %s" % info.field_name)
        return "%04d-%02d-%02d %02d:%02d:%02d" % (
            dt.year,
            dt.month,
            dt.day,
            dt.hour,
            dt.minute,
            dt.second,
        )


# . FBM Return Orders -----------------------------------------------------------------------------------------------------------------
class FbmReturnOrders(Orders):
    """按领星店铺和日期口径查询 FBM 退货订单。"""

    sid: NonNegativeInt = Field(
        description="领星店铺 ID。",
        examples=[95002],
    )

    start_date: str = Field(
        description="按 date_type 筛选的开始日期，包含当天，格式为 YYYY-MM-DD。",
        examples=['2025-11-27'],
    )
    end_date: str = Field(
        description="按 date_type 筛选的结束日期，不包含当天，格式为 YYYY-MM-DD。",
        examples=['2026-11-27'],
    )
    date_type: Optional[NonNegativeInt] = Field(
        description="日期口径：1 按退货日期查询，2 按下单日期查询；不传时由领星默认按 1 查询。",
        examples=[1],
        # - - - - - - - - - -
        default=None,
    )
    offset: Optional[NonNegativeInt] = Field(
        description="分页偏移量，不传时领星默认 0。",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    length: Optional[NonNegativeInt] = Field(
        description="每页请求的记录数，不传时领星默认 1000。",
        examples=[3],
        # - - - - - - - - - -
        default=None,
    )


# FBA 库存数据 -------------------------------------------------------------------------------------------------------------------
# . FBA Removal Orders ---------------------------------------------------------------------------------------------------------
class FbaRemovalOrders(Orders):
    """按亚马逊卖家和选定日期口径查询 FBA 移除订单。"""

    start_date: str = Field(
        description="按 date_type 筛选的开始日期，包含当天",
        examples=["2026-11-09"],
    )
    end_date: str = Field(
        description="按 date_type 筛选的结束日期，不包含当天",
        examples=["2026-11-16"],
    )
    date_type: str = Field(
        description="日期筛选口径：update_date 按数据更新日期，request_date 按移除申请日期 [原参数 'search_field_time']",
        examples=["update_date"],
        # - - - - - - - - - -
        alias="search_field_time",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("date_type", mode="before")
    @classmethod
    def _validate_date_type(cls, v) -> str:
        return "last_updated_date" if v == "update_date" else v


# . FBA Removal Shipments ------------------------------------------------------------------------------------------------------
class FbaRemovalShipments(Orders):
    """查询 FBA 移除货件参数"""

    start_date: str = Field(
        description="发货开始日期，包含当天",
        examples=["2026-11-04"],
    )
    end_date: str = Field(
        description="发货结束日期，不包含当天",
        examples=["2026-11-14"],
    )
    sid: Optional[NonNegativeInt] = Field(
        description="领星店铺 ID。按该店铺对应的亚马逊卖家查询；与 seller_id 同传时，以 sid 为准",
        examples=[90003],
        # - - - - - - - - - -
        default=None,
    )
    seller_id: Optional[str] = Field(
        description="亚马逊卖家 ID",
        examples=["AAAA0AAA000AD"],
        # - - - - - - - - - -
        default=None,
    )


# . FBA Inventory Health -------------------------------------------------------------------------------------------------------
class FbaInventoryHealth(PageOffsetAndLength):
    """查询 FBA 库存健康参数"""

    sids: str = Field(
        description="领星店铺 ID；传单个 ID 或非空 ID 列表 [原参数 'sid']",
        examples=[[90002]],
        # - - - - - - - - - -
        alias="sid",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("sids", mode="before")
    @classmethod
    def _validate_sids(cls, value: object) -> str:
        ids = utils.validate_array_of_unsigned_int(value, "领星店铺 IDs")
        return ",".join(str(int(sid)) for sid in ids)


# . FBA Inventory Adjustments --------------------------------------------------------------------------------------------------
class FbaInventoryAdjustments(PageOffsetAndLength):
    """查询 FBA 库存调整参数"""

    length: Optional[NonNegativeInt] = Field(
        description="分页长度，领星接受 1–10000，不传时默认 20。",
        examples=[2],
        # - - - - - - - - - -
        default=None,
    )

    start_date: str = Field(
        description="库存调整报表的起始日期（report_date，含当天）。",
        examples=['2026-10-01'],
    )
    end_date: str = Field(
        description="库存调整报表的结束日期（report_date，含当天）。",
        examples=['2026-10-31'],
    )
    sids: Optional[str] = Field(
        description="领星店铺 ID 或 ID 列表；不传时不按店铺筛选。",
        examples=[[90003]],
        # - - - - - - - - - -
        default=None,
    )
    search_field: Optional[NonEmptyStr] = Field(
        description="搜索字段：asin、msku、fnsku、title、transaction_item_id。按 ASIN 筛选实测未生效；需要按商品筛选时，使用 `msku` 或 `fnsku`。",
        examples=['msku'],
        # - - - - - - - - - -
        default=None,
    )
    search_value: Optional[NonEmptyStr] = Field(
        description="搜索值。要按字段搜索，请同时传入 `search_field` 和 `search_value`；实测只传其中一项时未筛选。",
        examples=['000-0-AAA-AA-00AA-0A0A-AA-AAF'],
        # - - - - - - - - - -
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _validate_date(cls, v: str, info: ValidationInfo) -> str:
        dt = utils.validate_datetime(v, False, "FBA库存调整日期 %s" % info.field_name)
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)

    @field_validator("sids", mode="before")
    @classmethod
    def _validate_sids(cls, v) -> str | None:
        if v is None:
            return v
        sids = utils.validate_array_of_unsigned_int(v, "领星店铺IDs")
        return ",".join(map(str, sids))

    @field_validator("search_field", mode="before")
    @classmethod
    def _validate_search_field(cls, v) -> str | None:
        if v is None:
            return v
        if v == "title":
            return "item_name"
        return v


# 报告导出 -----------------------------------------------------------------------------------------------------------------------
# . Export Report Task ---------------------------------------------------------------------------------------------------------
class ExportReportTask(Parameter):
    """创建报告导出任务参数"""

    seller_id: NonEmptyStr = Field(
        description="亚马逊卖家 ID，取自店铺的 Seller.seller_id。",
        examples=['EXAMPLESELLER001'],
    )
    marketplace_ids: list[NonEmptyStr] = Field(
        description="亚马逊市场 ID；可传一个 ID 或 ID 列表，发送时统一为列表。",
        examples=[['ATVPDKIKX0DER']],
    )
    region: NonEmptyStr = Field(
        description="亚马逊站点区域：na 为北美，eu 为欧洲，fe 为远东。",
        examples=['na'],
    )
    report_type: NonEmptyStr = Field(
        description="亚马逊报告类型，使用所需报表对应的报告类型代码。",
        examples=['GET_RESERVED_INVENTORY_DATA'],
    )
    start_time: Optional[str] = Field(
        description="报告数据开始时间；按 UTC 发送，不带时区按 UTC 解释，仅在报告支持日期时传入 [原参数 'data_start_time']",
        examples=[None],
        # - - - - - - - - - -
        serialization_alias="data_start_time",
        default=None,
    )
    end_time: Optional[str] = Field(
        description="报告数据结束时间；按 UTC 发送，不带时区按 UTC 解释，仅在报告支持日期时传入 [原参数 'data_end_time']",
        examples=[None],
        # - - - - - - - - - -
        serialization_alias="data_end_time",
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("marketplace_ids", mode="before")
    @classmethod
    def _validate_marketplace_ids(cls, v: str) -> str:
        return utils.validate_array_of_non_empty_str(v, "亚马逊市场IDs")

    @field_validator("start_time", "end_time", mode="before")
    @classmethod
    def _validate_utc_time(cls, v: str, info: ValidationInfo) -> str | None:
        if v is None:
            return v
        try:
            dt = utils.Pydt.parse(v, default=utils.DEFAULT_DATE, ignoretz=False)
        except Exception as err:
            raise ValueError("报告导出时间 %s 无法解析为日期对象。" % info.field_name) from err
        return dt.tz_switch(UTC, base_tz=UTC).isoformat()


# . Export Report Result -------------------------------------------------------------------------------------------------------
class ExportReportResult(Parameter):
    """查询报告导出结果参数"""

    seller_id: NonEmptyStr = Field(
        description="亚马逊卖家 ID，取自店铺的 Seller.seller_id。",
        examples=['EXAMPLESELLER001'],
    )
    task_id: NonEmptyStr = Field(
        description="报告导出任务 ID，取自 ExportReportTask 响应的 data.task_id。",
        examples=['00000000-0000-4000-8000-000000000001'],
    )
    region: NonEmptyStr = Field(
        description="亚马逊站点区域（NA、EU、FE），与创建任务时选择的区域一致。",
        examples=["NA"],
    )

    @field_validator("region", mode="after")
    @classmethod
    def _lowercase_region(cls, value: str) -> str:
        return value.lower()


# . Export Report Refresh ------------------------------------------------------------------------------------------------------
class ExportReportRefresh(Parameter):
    """刷新报告导出结果参数"""

    seller_id: NonEmptyStr = Field(
        description="亚马逊卖家 ID，取自店铺的 Seller.seller_id。",
        examples=['EXAMPLESELLER001'],
    )
    report_document_id: NonEmptyStr = Field(
        description="报告文件 ID，取自 ExportReportResult 响应的 data.report_document_id。",
        examples=['example-report-document-001'],
    )
    region: NonEmptyStr = Field(
        description="亚马逊站点区域，沿用创建该报告导出任务时传入的 region（包括大小写）。",
        examples=['na'],
    )
