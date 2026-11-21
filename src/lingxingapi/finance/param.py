# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import Annotated, Literal, Optional
from typing_extensions import Self
from pydantic import (
    Field,
    FieldSerializationInfo,
    ValidationInfo,
    field_serializer,
    field_validator,
    model_validator,
)
from pydantic.json_schema import WithJsonSchema
from lingxingapi import utils
from lingxingapi.base.param import Parameter, PageOffsetAndLength
from lingxingapi.fields import NonEmptyStr, NonNegativeInt, CurrencyCode


# 公共参数 ----------------------------------------------------------------------------------------------------------------------
class FinanceShare(PageOffsetAndLength):
    """财务数据共享参数"""

    mids: Optional[list[object]] = Field(
        description="领星站点 ID 列表，None 时省略 [原字段 'countryCodes']",
        examples=[[1]],
        # - - - - - - - - - -
        default=None,
        alias="countryCodes",
    )
    sids: Optional[list[object]] = Field(
        description="领星店铺 ID 列表，None 时省略",
        examples=[[10001]],
        # - - - - - - - - - -
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("mids", mode="before")
    @classmethod
    def _validate_mids(cls, v: object) -> Optional[list[int]]:
        """规范领星站点ID（Seller.mid）；None保持省略。

        接受非负整数或非空列表/元组，保留元素类型、顺序和重复项；
        沿整数校验接受0和bool，拒绝负数、非整数及空容器。
        """
        if v is None:
            return None
        return utils.validate_array_of_unsigned_int(v, "站点ID mids")

    @field_validator("sids", mode="before")
    @classmethod
    def _validate_sids(cls, v: object) -> Optional[list[int]]:
        """规范领星店铺ID（Seller.sid）；None保持省略。

        接受非负整数或非空列表/元组，保留元素类型、顺序和重复项；
        沿整数校验接受0和bool，拒绝负数、非整数及空容器。
        """
        if v is None:
            return None
        return utils.validate_array_of_unsigned_int(v, "店铺ID sids")


# 亚马逊交易数据 -----------------------------------------------------------------------------------------------------------------
# . Transactions
class Transactions(FinanceShare):
    """结算中心交易明细查询；搜索值规范为数组，事件列表规范为逗号分隔字符串。

    无搜索值时，结算日期或北京时间修改窗口至少提供一种；settlement_id
    搜索也须提供时间窗口。时间范围及七天限制由服务端核验。
    """

    offset: Optional[NonNegativeInt] = Field(
        description="记录偏移量，从0开始；按实际返回条数递增，None时省略。",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    length: Optional[NonNegativeInt] = Field(
        description="每页请求条数，服务端范围1至10000；None时省略并沿用服务端默认值。",
        examples=[20],
        # - - - - - - - - - -
        default=None,
    )

    mids: Optional[list[object]] = Field(
        description="领星站点ID或ID列表；按站点筛选时不要同时传入sids，None时省略 [原字段 'countryCodes']",
        examples=[[1]],
        # - - - - - - - - - -
        default=None,
        alias="countryCodes",
    )
    sids: Optional[list[object]] = Field(
        description="领星店铺ID或ID列表；按店铺筛选时使用，不依赖mids作进一步限制，None时省略。",
        examples=[[10001]],
        # - - - - - - - - - -
        default=None,
    )

    transaction_start_date: Optional[str] = Field(
        description="结算开始日期，双闭区间；建议与结束日期成对提供，日期相差不超过七天 [原字段 'startDate']",
        examples=["2026-10-07"],
        # - - - - - - - - - -
        default=None,
        alias="startDate",
    )
    transaction_end_date: Optional[str] = Field(
        description="结算结束日期，双闭区间；单边日期可能扩大查询范围，None时省略 [原字段 'endDate']",
        examples=["2026-10-07"],
        # - - - - - - - - - -
        default=None,
        alias="endDate",
    )
    update_start_time: Optional[str] = Field(
        description="北京时间的记录修改开始时间，格式 YYYY-MM-DD HH:MM:SS；须与修改结束时间成对提供，不自动换时区 [原字段 'gmtModifiedStart']",
        examples=["2026-10-21 00:00:00"],
        # - - - - - - - - - -
        default=None,
        alias="gmtModifiedStart",
    )
    update_end_time: Optional[str] = Field(
        description="北京时间的记录修改结束时间；与开始时间成对提供，窗口不超过七天，None时省略 [原字段 'gmtModifiedEnd']",
        examples=["2026-10-21 01:00:00"],
        # - - - - - - - - - -
        default=None,
        alias="gmtModifiedEnd",
    )
    event_types: Optional[str] = Field(
        description="来源事件列表，接受逗号分隔字符串或字符串列表；请求使用 EventList 名称 [原字段 'eventType']",
        examples=["ShipmentEventList"],
        # - - - - - - - - - -
        default=None,
        alias="eventType",
    )
    transaction_type: Optional[NonEmptyStr] = Field(
        description="筛选明细类别，对应响应的 event_detail_type，不是 event_transaction_type [原字段 'type']",
        examples=["Principal"],
        # - - - - - - - - - -
        default=None,
        alias="type",
    )
    search_field: Optional[NonEmptyStr] = Field(
        description="搜索字段：transaction_id 查询记录编号（primary_id），transaction_number 查询领星结算编号（id）；也可用 amazon_order_id 或 settlement_id，后者须提供时间条件 [原字段 'searchField']",
        examples=["amazon_order_id"],
        # - - - - - - - - - -
        default=None,
        alias="searchField",
    )
    search_value: Optional[list[NonEmptyStr]] = Field(
        description="搜索值数组；单个非空字符串自动包装为单元素数组，None 时省略 [原字段 'searchValue']",
        examples=[["100-0000000-0000001"]],
        # - - - - - - - - - -
        default=None,
        alias="searchValue",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("transaction_start_date", "transaction_end_date", mode="before")
    @classmethod
    def _validate_date(cls, v: object, info: ValidationInfo) -> Optional[str]:
        """保留输入钟面日期并格式化为 YYYY-MM-DD，不转换时区；None时省略。"""
        if v is None:
            return None
        dt = utils.validate_datetime(v, False, "交易日期 %s" % info.field_name)
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)

    @field_validator("update_start_time", "update_end_time", mode="before")
    @classmethod
    def _validate_time(cls, v: object, info: ValidationInfo) -> Optional[str]:
        """将输入钟面值格式化为 YYYY-MM-DD HH:MM:SS；调用者须使用北京时间，不自动换时区。"""
        if v is None:
            return None
        dt = utils.validate_datetime(v, True, "数据更新时间 %s" % info.field_name)
        return "%04d-%02d-%02d %02d:%02d:%02d" % (
            dt.year,
            dt.month,
            dt.day,
            dt.hour,
            dt.minute,
            dt.second,
        )

    @field_validator("event_types", mode="before")
    @classmethod
    def _validate_event_types(cls, v: object) -> Optional[str]:
        """None保持省略；裁剪事件字符串两端空白并拒绝空字符串。

        单个字符串不拆分；非空列表或元组逐项裁剪和校验后用逗号连接，
        保留元素顺序和重复项，拒绝空容器或非字符串元素。
        """
        if v is None:
            return None
        if isinstance(v, str):
            return utils.validate_non_empty_str(v, "事件类型 event_types")
        values = utils.validate_array_of_non_empty_str(v, "事件类型 event_types")
        if not values:
            raise ValueError("事件类型 event_types 不能为空数组")
        return ",".join(values)

    @field_validator("search_value", mode="before")
    @classmethod
    def _validate_search_value(cls, v: object) -> Optional[list[str]]:
        """将单个搜索字符串或字符串列表规范为非空数组，保留元素顺序。"""
        if v is None:
            return None
        values = utils.validate_array_of_non_empty_str(v, "搜索值 search_value")
        if not values:
            raise ValueError("搜索值 search_value 不能为空数组")
        return values

    @field_validator("search_field", mode="before")
    @classmethod
    def _validate_search_field(cls, v: object) -> object:
        """保留既有 SDK 搜索字段名称到接口名称的映射。"""
        if v is None:
            return None
        if v == "transaction_id":
            return "primary_id"
        if v == "transaction_number":
            return "id"
        return v


# . Settlements
class Settlements(FinanceShare):
    """查询结算汇总；按站点筛选时省略sids，分页使用记录偏移量，日期限制由服务端校验。"""

    offset: Optional[NonNegativeInt] = Field(
        description="记录偏移量，从0开始；按实际返回条数递增，None时省略。",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    length: Optional[NonNegativeInt] = Field(
        description="每页请求条数；None时省略，0会原样发送，不表示使用默认值。",
        examples=[200],
        # - - - - - - - - - -
        default=None,
    )
    mids: Optional[list[object]] = Field(
        description="领星站点ID或ID列表；按站点筛选时不要同时传入sids，None时省略 [原字段 'countryCodes']",
        examples=[[1]],
        # - - - - - - - - - -
        default=None,
        alias="countryCodes",
    )
    sids: Optional[list[object]] = Field(
        description="领星店铺ID或ID列表；按店铺筛选时使用，不依赖mids作进一步限制，None时省略。",
        examples=[[10001]],
        # - - - - - - - - - -
        default=None,
    )

    start_date: str = Field(
        description="查询开始日期，格式 YYYY-MM-DD；与结束日期相差不得超过90天 [原字段 'startDate']",
        examples=["2025-10-01"],
        # - - - - - - - - - -
        alias="startDate",
    )
    end_date: str = Field(
        description="查询结束日期，格式 YYYY-MM-DD [原字段 'endDate']",
        examples=["2025-12-29"],
        # - - - - - - - - - -
        alias="endDate",
    )
    date_type: NonNegativeInt = Field(
        description="日期类型：0 结算开始时间、1 结算结束时间、2 转账时间，均按本地日期筛选 [原字段 'dateType']",
        examples=[0],
        # - - - - - - - - - -
        alias="dateType",
    )
    search_field: Optional[NonEmptyStr] = Field(
        description="搜索字段：settlement_number 对应 id（领星结算编号），settlement_id 对应亚马逊账单编号；配合search_value使用 [原字段 'searchField']",
        examples=["settlement_number"],
        # - - - - - - - - - -
        default=None,
        alias="searchField",
    )
    search_value: Optional[list[NonEmptyStr]] = Field(
        description="搜索值用于批量匹配；单个非空字符串自动包装为单元素数组，None时省略 [原字段 'searchValue']",
        examples=[["0000AAA0KH"]],
        # - - - - - - - - - -
        default=None,
        alias="searchValue",
    )
    currency_code: Optional[CurrencyCode] = Field(
        description="转账金额的目标转换币种；None 时不指定转换币种 [原字段 'currencyCode']",
        examples=["USD"],
        # - - - - - - - - - -
        default=None,
        alias="currencyCode",
    )

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _validate_date(cls, v: object, info: ValidationInfo) -> str:
        """保留输入的日历日期并格式化为 YYYY-MM-DD，不转换时区。"""
        dt = utils.validate_datetime(v, False, "查询日期 %s" % info.field_name)
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)

    @field_validator("search_field", mode="before")
    @classmethod
    def _validate_search_field(cls, v: object) -> object:
        """将settlement_number映射到接口id；其余输入不改写，由服务端校验搜索字段。"""
        if v is None:
            return None
        return "id" if v == "settlement_number" else v

    @field_validator("search_value", mode="before")
    @classmethod
    def _validate_search_value(cls, v: object) -> Optional[list[str]]:
        """接受非空字符串或字符串序列；保留原有单值调用并发送数组。"""
        if v is None:
            return None
        values = utils.validate_array_of_non_empty_str(v, "搜索值 search_value")
        if not values:
            raise ValueError("搜索值 search_value 不能为空数组")
        return values


# . Settlement Variances
class ShipmentSettlement(FinanceShare):
    """发货结算查询参数；日期及日期类型必填，可选筛选为None时省略。

    字符串筛选接受单值或列表，裁剪元素两端空白并拒绝空字符串，保留顺序与重复项；
    空列表原样发送。国家筛选使用country_codes，继承的mids不是本接口公开参数。
    """

    offset: Optional[NonNegativeInt] = Field(
        description="记录偏移量，从0开始；None时省略并使用服务端默认0，每次调用只取一页，按实际返回条数递增。",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    length: Optional[NonNegativeInt] = Field(
        description="每页请求条数，服务端范围1至1000；本地仅校验非负整数，0或超上限值交由服务端校验；None时省略，服务端默认20。",
        examples=[20],
        # - - - - - - - - - -
        default=None,
    )
    sids: Optional[list[object]] = Field(
        description="领星店铺ID或非空ID列表，与卖家账户筛选共同使用；显式None时省略，公开调用仍须提供此参数。",
        examples=[[1168]],
        # - - - - - - - - - -
        default=None,
    )
    seller_ids: list[object] = Field(
        description="Amazon卖家账户标识或列表，与店铺范围共同筛选；字符串裁剪两端空白后须非空，None不接受；至少一个标识由服务端校验，空列表原样发送 [原字段 'amazonSellerIds']",
        examples=[["A0AAAAAAAAA0AB"]],
        # - - - - - - - - - -
        alias="amazonSellerIds",
    )
    start_date: str = Field(
        description="查询开始日期，双闭区间；接受日期字符串、date或datetime，保留输入日历日期并格式化为YYYY-MM-DD，不换算时区 [原字段 'filterBeginDate']",
        examples=["2026-10-01"],
        # - - - - - - - - - -
        alias="filterBeginDate",
    )
    end_date: str = Field(
        description="查询结束日期，双闭区间，须与开始日期成对提供；接受日期字符串、date或datetime，保留输入日历日期并格式化为YYYY-MM-DD，不换算时区 [原字段 'filterEndDate']",
        examples=["2026-10-31"],
        # - - - - - - - - - -
        alias="filterEndDate",
    )
    date_type: NonEmptyStr = Field(
        description="日期类型：整数1下单、2付款、3发货、4结算、5转账、6更新分别转换为01至06；也接受非空字符串代码，裁剪后交由服务端校验 [原字段 'timeType']",
        examples=["03"],
        # - - - - - - - - - -
        alias="timeType",
    )
    mskus: Optional[list[object]] = Field(
        description="卖家SKU或列表；多值匹配任一值，None时省略，空列表原样发送且不筛选。",
        examples=[["000AA-AA-00AAAA-0000-AB"]],
        # - - - - - - - - - -
        default=None,
    )
    lskus: Optional[list[object]] = Field(
        description="领星本地SKU或列表；多值匹配任一值，None时省略，空列表原样发送 [原字段 'skus']",
        examples=[["000AA-AA-00AAAA-0000-AB"]],
        # - - - - - - - - - -
        default=None,
        alias="skus",
    )
    product_names: Optional[list[object]] = Field(
        description="领星本地商品名称或列表；多值匹配任一值，None时省略，空列表原样发送 [原字段 'productNames']",
        examples=[["000-AA-A0A0AAAAAC"]],
        # - - - - - - - - - -
        default=None,
        alias="productNames",
    )
    amazon_order_ids: Optional[list[object]] = Field(
        description="Amazon订单编号或列表；多值匹配任一值，None时省略，空列表原样发送 [原字段 'orderNumbers']",
        examples=[["000-0000000-0002047"]],
        # - - - - - - - - - -
        default=None,
        alias="orderNumbers",
    )
    shipment_ids: Optional[list[object]] = Field(
        description="Amazon配送编号或列表；多值匹配任一值，None时省略，空列表原样发送 [原字段 'shipmentNumbers']",
        examples=[["Aa0aAaAaE"]],
        # - - - - - - - - - -
        default=None,
        alias="shipmentNumbers",
    )
    custom_numbers: Optional[list[object]] = Field(
        description="自定义编号或列表；裁剪两端空白，保留前导零、顺序及重复项；多值匹配任一值，可与Amazon订单编号共同筛选且不自动补填；None时省略，空列表原样发送且不筛选 [原字段 'customNumbers']",
        examples=[["00-00000-00000 aaa-ab"]],
        # - - - - - - - - - -
        default=None,
        alias="customNumbers",
    )
    tracking_numbers: Optional[list[object]] = Field(
        description="物流跟踪号或列表；多值匹配任一值，None时省略，空列表原样发送 [原字段 'trackCodes']",
        examples=[["0000000000000000000133"]],
        # - - - - - - - - - -
        default=None,
        alias="trackCodes",
    )
    country_codes: Optional[list[object]] = Field(
        description="国家或地区代码或列表，如US、UK；多值匹配任一值，不是领星站点ID，None时省略，空列表原样发送 [原字段 'countryCodes']",
        examples=[["US"]],
        # - - - - - - - - - -
        default=None,
        alias="countryCodes",
    )
    fulfillment_type: Optional[Literal["FBA", "FBM"]] = Field(
        description="配送方式，仅支持FBA或FBM；裁剪两端空白且不区分大小写，默认导出保留规范名称，发送时分别转换为01、02；原始代码及其他值本地拒绝，None时省略并不筛选 [原字段 'fulfillmentType']",
        examples=["FBA"],
        # - - - - - - - - - -
        default=None,
        alias="fulfillmentType",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("seller_ids", mode="before")
    @classmethod
    def _validate_seller_ids(cls, v: object) -> list[str]:
        """裁剪卖家标识并拒绝空字符串；保留顺序、重复项及空列表，列表非空由服务端校验。"""
        return utils.validate_array_of_non_empty_str(v, "卖家ID seller_ids")

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _validate_date(cls, v: object, info: ValidationInfo) -> str:
        """保留输入日历日期并格式化为YYYY-MM-DD，不转换时区。"""
        dt = utils.validate_datetime(v, False, "查询日期 %s" % info.field_name)
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)

    @field_validator("date_type", mode="before")
    @classmethod
    def _validate_date_type(cls, v: object) -> object:
        """将整数1至6映射为01至06；其他值仍由原类型及服务端判断。"""
        if v == 1:
            return "01"
        if v == 2:
            return "02"
        if v == 3:
            return "03"
        if v == 4:
            return "04"
        if v == 5:
            return "05"
        if v == 6:
            return "06"
        return v

    @field_validator("fulfillment_type", mode="before")
    @classmethod
    def _validate_fulfillment_type(cls, v: object) -> str | None:
        """裁剪并统一配送名称大小写，再按FBA/FBM字面量校验。"""
        if v is None:
            return None
        return utils.validate_non_empty_str(v, "配送方式 fulfillment_type").upper()

    @field_serializer("fulfillment_type")
    def _serialize_fulfillment_type(
        self, v: str | None, info: FieldSerializationInfo
    ) -> str | None:
        """按接口别名导出时转换为代码，默认导出保留SDK配送名称。"""
        if v is None or not info.by_alias:
            return v
        return {"FBA": "01", "FBM": "02"}[v]

    @field_validator(
        "mskus",
        "lskus",
        "product_names",
        "amazon_order_ids",
        "shipment_ids",
        "custom_numbers",
        "tracking_numbers",
        "country_codes",
        mode="before",
    )
    @classmethod
    def _validate_list_of_str(cls, v: object, info: ValidationInfo) -> list[str] | None:
        """None保持省略；字符串或字符串序列规范为列表，空列表保留。"""
        if v is None:
            return None
        return utils.validate_array_of_non_empty_str(v, "参数 %s" % info.field_name)


# . Receivables
class Receivables(FinanceShare):
    """月度应收报告查询参数；可选值为None时省略，每次调用返回一页。"""

    offset: Optional[NonNegativeInt] = Field(
        description="记录偏移量，从0开始；按实际返回条数递增，None时使用服务端默认0。",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    length: Optional[NonNegativeInt] = Field(
        description="每页请求条数，None时使用服务端默认20。",
        examples=[20],
        # - - - - - - - - - -
        default=None,
    )
    mids: Optional[list[object]] = Field(
        description="领星站点ID或ID列表，对应Seller.mid；与店铺条件共同筛选，None时省略。",
        examples=[[1]],
        # - - - - - - - - - -
        default=None,
        alias="mids",
    )
    sids: Optional[list[object]] = Field(
        description="领星店铺ID或ID列表；None时由服务端选择默认范围，指定范围请显式传入店铺ID。",
        examples=[[1127]],
        # - - - - - - - - - -
        default=None,
    )

    settlement_date: str = Field(
        description="查询结算月；字符串、date或datetime均取输入日历年月，不换算时区 [原字段 'settleMonth']",
        examples=["2026-10"],
        # - - - - - - - - - -
        alias="settleMonth",
    )
    reconciliation_status: Optional[NonNegativeInt] = Field(
        description="月度应收报告的对账状态：0未对账、1已对账；None时省略 [原字段 'archiveStatus']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias="archiveStatus",
    )
    received_state: Optional[NonNegativeInt] = Field(
        description="转账成功金额与到账金额的匹配状态：0不相符、1相符；不是是否已收款，None时省略 [原字段 'receivedState']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias="receivedState",
    )
    sort_field: Optional[NonEmptyStr] = Field(
        description=(
            "已知排序字段：opening_balance（期初余额）、income_amt（收入）、refund_amt（退款）、"
            "expense_amt（支出）、other_amt（其他金额）；兼容旧名 income、refund、spend、other，"
            "分别映射到相同接口字段；其他非空名称由服务端处理，不保证支持排序，"
            "None时省略 [原字段 'sortField']"
        ),
        examples=["opening_balance"],
        # - - - - - - - - - -
        default=None,
        alias="sortField",
    )
    sort_type: Annotated[
        Optional[NonEmptyStr],
        WithJsonSchema(
            {"anyOf": [{"type": "integer"}, {"type": "null"}]}, mode="validation"
        ),
    ] = Field(
        description="排序方向，SDK输入0升序或1降序，发送为asc或desc；None时省略 [原字段 'sortType']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias="sortType",
    )
    currency_code: Optional[CurrencyCode] = Field(
        description="报告金额的目标转换币种；应使用有效大写三位代码，SDK仅校验长度，None时保持原币种 [原字段 'currencyCode']",
        examples=["CNY"],
        # - - - - - - - - - -
        default=None,
        alias="currencyCode",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("settlement_date", mode="before")
    @classmethod
    def _validate_settlement_date(cls, v: object) -> str:
        """将查询日期规范为输入日历年月，缺省日期分量沿用项目默认，不换算时区。"""
        dt = utils.validate_datetime(v, False, "结算日期 settlement_date")
        return "%04d-%02d" % (dt.year, dt.month)

    @field_validator("sort_field", mode="before")
    @classmethod
    def _validate_sort_field(cls, v: object) -> object:
        """将新旧SDK排序名映射为相同原字段；其他非空名称仍由服务端处理，不保证支持排序。"""
        if v is None:
            return None
        if v == "opening_balance":
            return "beginningBalanceCurrencyAmount"
        if v in ("income_amt", "income"):
            return "incomeAmount"
        if v in ("refund_amt", "refund"):
            return "refundAmount"
        if v in ("expense_amt", "spend"):
            return "spendAmount"
        if v == "other_amt":
            return "other"
        return v

    @field_validator("sort_type", mode="before")
    @classmethod
    def _validate_sort_type(cls, v: object) -> str | None:
        """将SDK方向0/1映射为asc/desc，其他输入沿既有规则拒绝。"""
        if v is None:
            return None
        if v == 0:
            return "asc"
        if v == 1:
            return "desc"
        raise ValueError("排序方式 sort_type 必须为 0 (升序) 或 1 (降序)")


# 亚马逊库存数据 -----------------------------------------------------------------------------------------------------------------
# . Ledger Details
class LedgerDetail(PageOffsetAndLength):
    """查询亚马逊库存明细台账参数"""

    offset: Optional[NonNegativeInt] = Field(
        description="分页偏移量；None 时省略，由服务端使用默认值 0；本地按非负整数规则验证",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    length: Optional[NonNegativeInt] = Field(
        description="分页长度；服务端最大值 1000，默认值 20；None 时省略，本地按非负整数规则验证，不限制上限",
        examples=[1000],
        # - - - - - - - - - -
        default=None,
    )
    seller_ids: list[object] = Field(
        description="亚马逊卖家 ID（Seller.seller_id）；接受字符串或字符串列表/元组，元素去除首尾空白后须非空，保留顺序和重复项，允许空容器 [原字段 'sellerIds']",
        examples=[["AA0AAA0AAAA0B"]],
        # - - - - - - - - - -
        alias="sellerIds",
    )
    start_date: str = Field(
        description="统计开始日期，闭合区间；按日期解析规则转换，拒绝 None，不校验与结束日期的先后关系 [原字段 'startDate']",
        examples=["2026-10-01"],
        # - - - - - - - - - -
        alias="startDate",
    )
    end_date: str = Field(
        description="统计结束日期，闭合区间；按日期解析规则转换，拒绝 None，不校验与开始日期的先后关系 [原字段 'endDate']",
        examples=["2026-10-31"],
        # - - - - - - - - - -
        alias="endDate",
    )
    asins: Optional[list[object]] = Field(
        description="亚马逊 ASIN；接受字符串或字符串列表/元组，元素去除首尾空白后须非空，保留顺序和重复项，允许空容器；None 时省略",
        examples=[["A00A0A0AAB"]],
        # - - - - - - - - - -
        default=None,
    )
    mskus: Optional[list[object]] = Field(
        description="卖家商品库存编码（MSKU）；接受字符串或字符串列表/元组，元素去除首尾空白后须非空，保留顺序和重复项，允许空容器；None 时省略",
        examples=[["AA-000AA 000AB"]],
        # - - - - - - - - - -
        default=None,
    )
    fnskus: Optional[list[object]] = Field(
        description="亚马逊配送网络商品标识（FNSKU）；接受字符串或字符串列表/元组，元素去除首尾空白后须非空，保留顺序和重复项，允许空容器；None 时省略",
        examples=[["A00000AAA1"]],
        # - - - - - - - - - -
        default=None,
    )
    country_codes: Optional[list[object]] = Field(
        description="国家代码（库存位置）；接受字符串或字符串列表/元组，元素去除首尾空白后须非空，保留顺序和重复项，允许空容器；None 时省略 [原字段 'locations']",
        examples=[["FR"]],
        # - - - - - - - - - -
        default=None,
        alias="locations",
    )
    event_types: Optional[list[object]] = Field(
        description="库存事件类型；Shipments、CustomerReturns、WhseTransfers、Receipts、VendorReturns、Adjustments 依次转换为字符串代码 01–06，其他非空字符串交由服务端处理；None 时省略 [原字段 'eventTypes']",
        examples=[["06"]],
        # - - - - - - - - - -
        default=None,
        alias="eventTypes",
    )
    reference_id: Optional[str] = Field(
        description="库存事件引用标识，支持模糊搜索，保留字母及前导零；首尾空白沿参数基类规则去除，None 时省略，空字符串不表示仅筛选空引用 [原字段 'referenceId']",
        examples=["40040360129530"],
        # - - - - - - - - - -
        default=None,
        alias="referenceId",
    )
    disposition: Optional[NonEmptyStr] = Field(
        description="库存筛选类别；SELLABLE、UNSELLABLE、ALL 依次转换为字符串代码 01、02、03，表示可售、不可售、全部；其他非空字符串交由服务端处理，None 时省略",
        examples=["01"],
        # - - - - - - - - - -
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("seller_ids", mode="before")
    @classmethod
    def _validate_seller_ids(cls, v: object) -> list[str]:
        """接受字符串或列表/元组，裁剪元素并拒绝非字符串及空白项；保留顺序、重复项和空容器。"""
        return utils.validate_array_of_non_empty_str(v, "卖家ID seller_ids")

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _validate_date(cls, v: object, info: ValidationInfo) -> str:
        """拒绝 None，按日期解析器默认规则解析并仅保留年月日；缺省分量以 1970-01-01 补齐，不校验日期先后。"""
        dt = utils.validate_datetime(v, False, "查询日期 %s" % info.field_name)
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)

    @field_validator("asins", "mskus", "fnskus", "country_codes", mode="before")
    @classmethod
    def _validate_list_of_str(cls, v: object, info: ValidationInfo) -> list[str] | None:
        """None 保持省略；字符串或列表/元组裁剪为非空字符串列表，保留顺序、重复项及空容器。"""
        if v is None:
            return None
        return utils.validate_array_of_non_empty_str(v, "参数 %s" % info.field_name)

    @field_validator("event_types", mode="before")
    @classmethod
    def _validate_event_types(cls, v: object) -> list[str] | None:
        """None 保持省略；字符串或列表/元组逐项裁剪后映射标准名称，拒绝非字符串及空白项，保留顺序、重复项、空容器、代码及未知非空值。"""
        if v is None:
            return None
        res: list = []
        for i in utils.validate_array_of_non_empty_str(v, "事件类型 event_types"):
            if i == "Shipments":
                res.append("01")
            elif i == "CustomerReturns":
                res.append("02")
            elif i == "WhseTransfers":
                res.append("03")
            elif i == "Receipts":
                res.append("04")
            elif i == "VendorReturns":
                res.append("05")
            elif i == "Adjustments":
                res.append("06")
            else:
                res.append(i)
        return res

    @field_validator("disposition", mode="before")
    @classmethod
    def _validate_disposition(cls, v: object) -> object:
        """None 保持省略；按原输入精确匹配标准名称，其余值再裁剪并校验非空字符串，不将带空白名称重新映射为代码。"""
        if v is None:
            return None
        if v == "SELLABLE":
            return "01"
        if v == "UNSELLABLE":
            return "02"
        if v == "ALL":
            return "03"
        return v


# . Ledger Summaries
class LedgerSummary(LedgerDetail):
    """查询亚马逊库存汇总台账参数。

    起止日期按查询维度转换，其他公开筛选项沿用库存台账参数规则。
    event_types 与 reference_id 仅为参数模型的既有兼容字段，公开汇总方法不暴露，
    不表示汇总接口支持这两项筛选。
    """

    reference_id: Optional[NonNegativeInt] = Field(
        description="参数模型保留的引用标识兼容字段；None 时省略，其他值沿非负整数规则转换；公开汇总方法不暴露，不表示服务端支持 [原字段 'referenceId']",
        examples=[None],
        # - - - - - - - - - -
        default=None,
        alias="referenceId",
    )

    query_dimension: NonNegativeInt = Field(
        description="查询维度；1 为月、2 为日，月维度发送 YYYY-MM，日维度发送 YYYY-MM-DD；本地沿非负整数规则转换，不额外限定枚举值 [原字段 'queryType']",
        examples=[1],
        # - - - - - - - - - -
        alias="queryType",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @model_validator(mode="after")
    def _date_adjustments(self) -> Self:
        """仅查询维度为 1 时将已解析的起止日期截为年月；其他值保留年月日，不校验日期先后。"""
        if self.query_dimension == 1:
            self.start_date = self.start_date[:7]
            self.end_date = self.end_date[:7]
        return self


# . Ledger Valuation
class LedgerValuation(PageOffsetAndLength):
    """查询 FBA 成本计价流水的日期、库存动作、商品和分页筛选参数。

    日期类型字符串先去除首尾空白，再将 1/2 补零为 01/02；
    布尔值和浮点数拒绝，其他非空字符串交给服务端判断，不增加枚举限制。
    服务端要求起止日期同月，本地保留原逐字段日期转换，不增加跨字段限制。
    """

    start_date: str = Field(
        description="查询开始日期，转换为 YYYY-MM-DD；服务端要求起止日期同月，本地不额外校验先后或是否同月",
        examples=["2026-10-12"],
    )
    end_date: str = Field(
        description="查询结束日期，转换为 YYYY-MM-DD；服务端要求起止日期同月，本地不额外校验先后或是否同月",
        examples=["2026-10-15"],
    )
    date_type: NonEmptyStr = Field(
        description="日期类型；整数 1/2 及字符串 1/2 分别发送 01/02，01 为库存动作日期、02 为结算日期；拒绝布尔值和浮点数，其他非空字符串不增加本地枚举限制；字符串先去除首尾空白，再匹配并补零 [原字段 'query_type']",
        examples=["01"],
        # - - - - - - - - - -
        alias="query_type",
    )
    transaction_types: Optional[list[object]] = Field(
        description="库存动作类型列表；None 时省略、不筛选，单值转为列表，不增加本地枚举范围限制。类型：1=期初库存-FBA上月结存；10=调拨入库-FBA补货入库；11=调拨入库-FBA途损补回；12=调拨入库-FBA超签入库；13=调拨入库-FBA超签入库 (Close后)；14=调拨入库-FBA补货入库 (无发货单)；20=调拨入库-FBA调仓入库；35=调拨入库-FBA发货在途入库；25=盘点入库-FBA盘点入库；30=FBA退货-FBA无源单销售退货；31=FBA退货-FBA有源单销售退货；200=销售出库-FBA补发货销售；201=销售出库-FBA多渠道销售订单；202=销售出库-FBA亚马逊销售订单；205=其他出库-FBA补货出库；220=盘点出库-FBA盘点出库；15=调拨出库-FBA调仓出库；215=调拨出库-FBA移除；225=调拨出库-FBA发货在途出库；226=调拨出库-FBA发货途损；227=调拨出库-后补发货单在途出库；5=调整单- FBA对账差异入库调整；210=调整单-FBA对账差异出库调整；400=调整单-尾差调整；420=调整单-负库存数量调整；405=调整单-期初成本录入 [原字段 'business_types']",
        examples=[[202]],
        # - - - - - - - - - -
        default=None,
        alias="business_types",
    )
    transaction_numbers: Optional[list[object]] = Field(
        description="库存动作业务编号列表；单字符串转为列表，元素去除首尾空白，空白元素拒绝；None 时省略，空列表原样发送 [原字段 'business_numbers']",
        examples=[["000-0000000-0000154"]],
        # - - - - - - - - - -
        default=None,
        alias="business_numbers",
    )
    source_numbers: Optional[list[object]] = Field(
        description="源头单据及来源参考信息列表；单字符串转为列表，元素去除首尾空白，空白元素拒绝；None 时省略，空列表原样发送 [原字段 'origin_accounts']",
        examples=[
            ["2026-09无源单入库，业务编号：AAA00AA0000B，流水编号：00000000A0002Z"]
        ],
        # - - - - - - - - - -
        default=None,
        alias="origin_accounts",
    )
    warehouse_names: Optional[list[object]] = Field(
        description="仓库名称列表；单字符串转为列表，元素去除首尾空白，空白元素拒绝；None 时省略，空列表原样发送 [原字段 'wh_names']",
        examples=[["000-AA示例例"]],
        # - - - - - - - - - -
        default=None,
        alias="wh_names",
    )
    seller_names: Optional[list[object]] = Field(
        description="领星店铺名称列表；单字符串转为列表，元素去除首尾空白，空白元素拒绝；None 时省略，空列表原样发送 [原字段 'shop_names']",
        examples=[["000-AC"]],
        # - - - - - - - - - -
        default=None,
        alias="shop_names",
    )
    mskus: Optional[list[object]] = Field(
        description="亚马逊卖家 SKU列表；单字符串转为列表，元素去除首尾空白，空白元素拒绝；None 时省略，空列表原样发送",
        examples=[["AA-AA-00-0A0B"]],
        # - - - - - - - - - -
        default=None,
    )
    lskus: Optional[list[object]] = Field(
        description="领星本地 SKU列表；单字符串转为列表，元素去除首尾空白，空白元素拒绝；None 时省略，空列表原样发送 [原字段 'skus']",
        examples=[["AA-AA-00-0A0B"]],
        # - - - - - - - - - -
        default=None,
        alias="skus",
    )
    dispositions: Optional[list[object]] = Field(
        description="库存属性列表：1 为可用在途，2 为可用，3 为次品；None 时省略，单值转为列表，不增加本地枚举范围限制 [原字段 'disposition_types']",
        examples=[[2]],
        # - - - - - - - - - -
        default=None,
        alias="disposition_types",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("transaction_types", mode="before")
    @classmethod
    def _validate_transaction_types(cls, v: object) -> list[int] | None:
        """None 保持省略，其余输入按非空无符号整数数组验证。"""
        if v is None:
            return None
        return utils.validate_array_of_unsigned_int(v, "出入库类型 transaction_types")

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _validate_date(cls, v: object, info: ValidationInfo) -> str:
        """将单个查询日期转换为 YYYY-MM-DD，不增加跨字段日期限制。"""
        dt = utils.validate_datetime(v, False, "查询日期 %s" % info.field_name)
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)

    @field_validator("date_type", mode="before")
    @classmethod
    def _validate_date_type(cls, v: object) -> object:
        """拒绝布尔值与浮点数，字符串先去首尾空白再将 1/2 补零，其他值沿原字段验证。"""
        if isinstance(v, (bool, float)):
            raise ValueError("日期类型 date_type 不接受布尔值或浮点数")
        if isinstance(v, str):
            v = v.strip()
        if v == 1 or v == "1":
            return "01"
        if v == 2 or v == "2":
            return "02"
        return v

    @field_validator(
        "transaction_numbers",
        "source_numbers",
        "warehouse_names",
        "seller_names",
        "mskus",
        "lskus",
        mode="before",
    )
    @classmethod
    def _validate_list_of_str(cls, v: object, info: ValidationInfo) -> list[str] | None:
        """None 保持省略，其余输入转换为去除元素首尾空白的字符串列表。"""
        if v is None:
            return None
        return utils.validate_array_of_non_empty_str(v, "参数 %s" % info.field_name)

    @field_validator("dispositions", mode="before")
    @classmethod
    def _validate_dispositions(cls, v: object) -> list[int] | None:
        """None 保持省略，其余输入按非空无符号整数数组验证，不限制枚举范围。"""
        if v is None:
            return None
        return utils.validate_array_of_unsigned_int(v, "库存处置结果 dispositions")


# 亚马逊广告数据 -----------------------------------------------------------------------------------------------------------------
# . Ads Invoices
class AdsInvoices(FinanceShare):
    """按开票日期查询广告发票；广告短码逐项规范化，其他有效值交服务端处理。

    搜索字段与搜索值应成对使用；单边条件可能不产生筛选，不在本地强制配对。
    日期、ID及分页保留既有宽松验证，不增加枚举、日期范围或分页对齐限制。
    """

    offset: Optional[NonNegativeInt] = Field(
        description="与length共同定位整页，不保证精确逐行偏移；建议固定length并按其倍数递增offset，None时省略并使用服务端默认0。",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    length: Optional[NonNegativeInt] = Field(
        description="每页请求条数；None时省略并使用服务端默认20，0不代表默认值；不增加本地上限。",
        examples=[20],
        # - - - - - - - - - -
        default=None,
    )
    mids: Optional[list[object]] = Field(
        description="领星站点ID或ID列表（Seller.mid），请求键为mids；与sids同时提供时取交集，None时省略。",
        examples=[[1]],
        # - - - - - - - - - -
        default=None,
    )
    sids: Optional[list[object]] = Field(
        description="领星店铺ID或ID列表（Seller.sid），请求键为sids；与mids同时提供时取交集，None时省略。",
        examples=[[10001]],
        # - - - - - - - - - -
        default=None,
    )
    start_date: str = Field(
        description="发票开具开始日期，闭区间，对应invoice_date而非账单周期；保留输入年月日并格式化为YYYY-MM-DD，不转换时区 [原字段 'invoice_start_time']",
        examples=["2026-10-30"],
        # - - - - - - - - - -
        alias="invoice_start_time",
    )
    end_date: str = Field(
        description="发票开具结束日期，闭区间，对应invoice_date而非账单周期；沿用宽松日期解析，可跨月，不增加日期先后或跨度限制 [原字段 'invoice_end_time']",
        examples=["2026-10-31"],
        # - - - - - - - - - -
        alias="invoice_end_time",
    )
    ads_type: Optional[list[NonEmptyStr]] = Field(
        description="广告类型字符串或列表；逐项去首尾空白，将不区分大小写的SP/SB/SBV/SD映射为官方全称，其他非空值原样保留；不同类型可命中同一发票，不应直接累计结果金额，None时省略。SBV可能无匹配结果，视频相关发票也可能出现在SB结果中；需结合发票活动及关联创意的VIDEO类型核对，不能仅依赖SBV。",
        examples=[["SPONSORED PRODUCTS"]],
        # - - - - - - - - - -
        default=None,
    )
    search_field: Optional[NonEmptyStr] = Field(
        description="搜索字段invoice_id、msku、asin或campaign_name；先去首尾空白，campaign_name映射为ads_campaign，其他非空值保留；应与search_value成对使用，None时省略 [原字段 'search_type']",
        examples=["invoice_id"],
        # - - - - - - - - - -
        default=None,
        alias="search_type",
    )
    search_value: Optional[NonEmptyStr] = Field(
        description="搜索值，去除首尾空白；应与search_field成对使用，单独提供可能不筛选，匹配规则由服务端决定，None时省略。",
        examples=["239**********"],
        # - - - - - - - - - -
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _validate_date(cls, v: object, info: ValidationInfo) -> str:
        """沿用宽松解析，取输入自身年月日；不换时区或增加范围限制。"""
        dt = utils.validate_datetime(v, True, "查询时间 %s" % info.field_name)
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)

    @field_validator("ads_type", mode="before")
    @classmethod
    def _validate_ads_type(cls, v: object) -> list[object] | None:
        """逐项先去空白再映射短码，保留顺序、重复、空列表及未知非空值。"""
        if v is None:
            return None
        names = {
            "SP": "SPONSORED PRODUCTS",
            "SB": "SPONSORED BRANDS",
            "SBV": "SPONSORED BRANDS VIDEO",
            "SD": "SPONSORED DISPLAY",
        }
        values = v if isinstance(v, list) else [v]
        return [
            (
                names.get(item.strip().upper(), item.strip())
                if isinstance(item, str)
                else item
            )
            for item in values
        ]

    @field_validator("search_field", mode="before")
    @classmethod
    def _validate_search_field(cls, v: object) -> object:
        """先去首尾空白再映射活动字段；其余输入沿既有字段验证。"""
        if isinstance(v, str):
            v = v.strip()
        return "ads_campaign" if v == "campaign_name" else v


# . Ads Invoice Detail
class AdsInvoiceDetail(Parameter):
    """查询亚马逊广告发票明细参数"""

    sid: NonNegativeInt = Field(
        description="发票所属的领星店铺ID (Seller.sid)，与 invoice_id 使用 AdsInvoices 返回的同一条发票记录",
        examples=[10001],
    )
    invoice_id: NonEmptyStr = Field(
        description="广告发票完整编号 (AdsInvoice.invoice_id)，使用列表返回的原样值；去除首尾空白后不能为空，不截取编号、不修改大小写或内部字符",
        examples=["1111111A1AA11"],
    )


# . Ads Campaign Invoices
class AdsCampaignInvoices(PageOffsetAndLength):
    """查询广告发票活动列表参数。

    批量查询受sid限定，查询不同店铺发票应按店铺分别请求。
    对同一组发票和筛选条件统一分页，并通过invoice_id区分所属发票。
    """

    sid: NonNegativeInt = Field(
        description="领星店铺ID (Seller.sid)，批量查询受该店铺限定，查询不同店铺发票应按店铺分别请求。",
        examples=[10002],
    )
    invoice_id: NonEmptyStr = Field(
        description="广告发票完整编号 (AdsInvoice.invoice_id)，必填且不接受None；支持字符串或字符串列表，字符串沿既有规则仅去除整体首尾空白，列表逐项去除首尾空白后以英文逗号拼接，列表及各项不能为空且各项须为字符串；保留顺序和重复，服务端最多支持100个编号但SDK不在本地限制数量，不额外解析或校验原字符串内的逗号分段",
        examples=["4197018V7SL02"],
    )
    ads_type: Optional[list[NonEmptyStr]] = Field(
        description="广告类型字符串或列表；逐项去除首尾空白，将不区分大小写的SP/SB/SBV/SD映射为SPONSORED PRODUCTS/SPONSORED BRANDS/SPONSORED BRANDS VIDEO/SPONSORED DISPLAY；全称及未知非空字符串保留，None省略，列表顺序、重复及空列表保留；SBV筛选结果可能为空，即使存在名称包含video或“视频”的SB活动",
        examples=[["SPONSORED BRANDS"]],
        # - - - - - - - - - -
        default=None,
    )
    search_field: Optional[NonEmptyStr] = Field(
        description="搜索字段：item用于关联商品，campaign_name用于广告活动名称；先去除首尾空白，再将campaign_name映射为ads_campaign，以search_type发送；其他非空值原样传递，不保证筛选有效；与search_value配合使用，None省略",
        examples=["ads_campaign"],
        # - - - - - - - - - -
        default=None,
        alias="search_type",
    )
    search_value: Optional[NonEmptyStr] = Field(
        description="搜索值，去除首尾空白后不能为空；与search_field同时使用，单独提供任一参数时可能不筛选；SDK不在本地强制配对，None省略；使用item或msku搜索时，未匹配商品可能返回未应用商品筛选的活动结果，返回的items不一定包含搜索值",
        examples=["NQ-891-RA-PR-糹髖-+GS0-8.0  02.3.03/"],
        # - - - - - - - - - -
        default=None,
    )
    offset: Optional[NonNegativeInt] = Field(
        description="分页偏移量，None省略后服务端默认0，显式0保留；服务端按offset与length定位整页，不保证精确逐行偏移，建议固定length并按其倍数递增offset；不增加本地对齐限制",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    length: Optional[NonNegativeInt] = Field(
        description="分页长度，None省略后服务端默认20，显式0会返回空页而非使用默认值；保留既有非负整数验证，不增加本地上限；服务端是否接受具体值由接口决定",
        examples=[200],
        # - - - - - - - - - -
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("invoice_id", mode="before")
    @classmethod
    def _validate_invoice_id(cls, v: object) -> object:
        """将非空字符串列表逐项去空白并拼接，保留原字符串验证行为。"""
        if not isinstance(v, list):
            return v
        if not v:
            raise ValueError("广告发票ID列表不能为空")
        values = []
        for item in v:
            if not isinstance(item, str) or not item.strip():
                raise ValueError("广告发票ID列表的元素须为去除首尾空白后非空的字符串")
            values.append(item.strip())
        return ",".join(values)

    @field_validator("ads_type", mode="before")
    @classmethod
    def _validate_ads_type(cls, v: object) -> list[object] | None:
        """逐项先去空白再映射短码，保留顺序、重复、空列表及未知非空值。"""
        if v is None:
            return None
        names = {
            "SP": "SPONSORED PRODUCTS",
            "SB": "SPONSORED BRANDS",
            "SBV": "SPONSORED BRANDS VIDEO",
            "SD": "SPONSORED DISPLAY",
        }
        values = v if isinstance(v, list) else [v]
        return [
            (
                names.get(item.strip().upper(), item.strip())
                if isinstance(item, str)
                else item
            )
            for item in values
        ]

    @field_validator("search_field", mode="before")
    @classmethod
    def _validate_search_field(cls, v: object) -> object:
        """先去除首尾空白，仅将campaign_name映射为服务端字段名。"""
        if isinstance(v, str):
            v = v.strip()
        return "ads_campaign" if v == "campaign_name" else v


# 亚马逊损益报告 -----------------------------------------------------------------------------------------------------------------
# . Income Statement
class IncomeStatement(FinanceShare):
    """损益报告各查询维度共享参数"""

    sids: Optional[list[object]] = Field(
        description="领星店铺 ID，可传单个整数或整数列表；None 时省略。",
        examples=[[10001]],
        # - - - - - - - - - -
        default=None,
    )

    mids: Optional[list[object]] = Field(
        description="领星站点 ID 或 ID 列表；None 时不筛选",
        examples=[[1]],
        # - - - - - - - - - -
        default=None,
    )
    start_date: str = Field(
        description="结算筛选开始日期，包含当日；日期时间输入仅取日期 [原参数 'startDate']",
        examples=["2026-10-01"],
        # - - - - - - - - - -
        alias="startDate",
    )
    end_date: str = Field(
        description="结算筛选结束日期，包含当日；日期时间输入仅取日期 [原参数 'endDate']",
        examples=["2026-10-31"],
        # - - - - - - - - - -
        alias="endDate",
    )
    query_dimension: Optional[NonNegativeInt] = Field(
        description="查询维度：0 按日期范围，1 将日期转为年月；None 时省略，默认 0，不控制汇总 [原参数 'monthlyQuery']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias="monthlyQuery",
    )
    transaction_status: Optional[NonEmptyStr] = Field(
        description="交易状态：Deferred 为未进入 Transaction 报告、Disbursed 为已进入报告、DisbursedAndPreSettled 为可回款及预结算、All 为全部；先 strip 再兼容 DisbursedAndSettled，None 时省略，默认 Disbursed [原参数 'orderStatus']",
        examples=["Disbursed"],
        # - - - - - - - - - -
        default=None,
        alias="orderStatus",
    )
    summarize: Optional[NonNegativeInt] = Field(
        description="是否汇总：0 返回明细，1 返回汇总；None 时省略，默认 0，其他非负整数交由服务端处理 [原参数 'summaryEnabled']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias="summaryEnabled",
    )
    currency_code: Optional[CurrencyCode] = Field(
        description="目标转换货币代码，三位字符验证后转为大写；None 时保持原币种，支持范围由服务端决定 [原参数 'currencyCode']",
        examples=["USD"],
        # - - - - - - - - - -
        default=None,
        alias="currencyCode",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _validate_date(cls, v: object, info: ValidationInfo) -> str:
        """沿用宽松日期解析，仅取年月日，不在本地限制日期范围。"""
        dt = utils.validate_datetime(v, False, "查询日期 %s" % info.field_name)
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)

    @field_validator("transaction_status", mode="before")
    @classmethod
    def _validate_transaction_status(cls, v: object) -> object:
        """字符串先去除首尾空白，再转换兼容状态名；其他值沿原字段验证。"""
        if isinstance(v, str):
            v = v.strip()
        if v is None:
            return None
        return "DisbursedAndPreSettled" if v == "DisbursedAndSettled" else v

    @field_validator("currency_code", mode="after")
    @classmethod
    def _validate_currency_code(cls, v: str | None) -> str | None:
        """保留原三位字符验证，再转为大写；不增加币种白名单。"""
        return None if v is None else v.upper()

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @model_validator(mode="after")
    def _date_adjustments(self) -> Self:
        """仅维度 1 截取年月，不改变汇总设置或增加日期范围校验。"""
        if self.query_dimension is not None and self.query_dimension == 1:
            self.start_date = self.start_date[:7]
            self.end_date = self.end_date[:7]
        return self


# . Income Statement Ext
class IncomeStatementExt(IncomeStatement):
    """查询损益报告-产品维度参数"""

    search_field: Optional[NonEmptyStr] = Field(
        description="商品搜索字段，由调用接口按查询维度设置；None 时省略。",
        examples=["asin"],
        # - - - - - - - - - -
        default=None,
        alias="searchField",
    )
    search_value: Optional[list[object]] = Field(
        description="商品搜索值，可传单个字符串或字符串列表；逐项去除首尾空白，保留顺序和重复，逗号字符串不拆分；None 时省略。",
        examples=[["A0AAA0AAAA"]],
        # - - - - - - - - - -
        default=None,
        alias="searchValue",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("search_value", mode="before")
    @classmethod
    def _validate_search_value(cls, v: object) -> list[str] | None:
        if v is None:
            return None
        return utils.validate_array_of_non_empty_str(v, "搜索值 search_value")
