# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import Optional
from pydantic import ValidationInfo, Field, field_validator, model_validator
from lingxingapi import utils
from lingxingapi.base.param import Parameter, PageOffsetAndLength
from lingxingapi.fields import NonEmptyStr, NonNegativeInt


# 共享参数 ---------------------------------------------------------------------------------------------------------------------
# . STA Plan ID
class StaID(Parameter):
    """查询STA计划ID参数"""

    sid: NonNegativeInt = Field(
        description="领星店铺ID, 计划存在性和店铺归属行为以各接口服务端返回为准",
        examples=[10001],
    )
    inbound_plan_id: NonEmptyStr = Field(
        description="STA计划ID, 参数来源: StaPlan.inbound_plan_id, 部分接口可能对无效ID返回成功空结果 [原参数 'inboundPlanId']",
        examples=["wf00000000-0000-0000-0000-000000000001"],
        # - - - - - - - - - -
        alias="inboundPlanId",
    )


# FBA - FBA货件 (STA) ----------------------------------------------------------------------------------------------------------
# . STA Plans
class StaPlans(Parameter):
    """查询STA计划列表参数。

    按北京时间的双闭日期区间筛选创建或更新的STA计划，可组合名称、货件、状态和店铺筛选。
    """

    start_date: str = Field(
        description="开始日期 (北京时间), 双闭区间, 格式: YYYY-MM-DD [原参数 'dateBegin']",
        examples=["2026-10-01"],
        # - - - - - - - - - -
        alias="dateBegin",
    )
    end_date: str = Field(
        description="结束日期 (北京时间), 双闭区间, 格式: YYYY-MM-DD [原参数 'dateEnd']",
        examples=["2026-10-18"],
        # - - - - - - - - - -
        alias="dateEnd",
    )
    date_type: NonNegativeInt = Field(
        description="日期筛选类型，1为计划创建日期，2为计划更新日期 [原参数 'dateType']",
        examples=[1],
        # - - - - - - - - - -
        alias="dateType",
    )
    plan_name: Optional[NonEmptyStr] = Field(
        description="STA计划名称 (模糊搜索) [原参数 'planName']",
        examples=["STA示例计划"],
        # - - - - - - - - - -
        default=None,
        alias="planName",
    )
    shipment_ids: Optional[list[object]] = Field(
        description="货件ID或货件单号列表 (精确搜索) [原参数 'shipmentIdList']",
        examples=[["FBA000000001"]],
        # - - - - - - - - - -
        default=None,
        alias="shipmentIdList",
    )
    statuses: Optional[list[object]] = Field(
        description="STA计划状态列表 ('ACTIVE', 'VOIDED', 'SHIPPED', 'ERRORED') [原参数 'statusList']",
        examples=[["ACTIVE"]],
        # - - - - - - - - - -
        default=None,
        alias="statusList",
    )
    sids: Optional[list[object]] = Field(
        description="领星店铺ID列表",
        examples=[[10001]],
        # - - - - - - - - - -
        default=None,
    )
    page: NonNegativeInt = Field(
        description="分页页码",
        examples=[1],
        # - - - - - - - - - -
        default=1,
    )
    length: NonNegativeInt = Field(
        description="分页大小，服务端上限200",
        examples=[200],
        # - - - - - - - - - -
        default=200,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _validate_date(cls, v: object, info: ValidationInfo) -> str:
        """将输入日期转换为YYYY-MM-DD。"""
        dt = utils.validate_datetime(v, False, "日期 %s" % info.field_name)
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)

    @field_validator("date_type")
    @classmethod
    def _validate_date_type(cls, v: int) -> int:
        """校验创建日期或更新日期类型。

        Args:
            v: 已转换为非负整数的日期类型。

        Returns:
            int: 1（创建日期）或 2（更新日期）。

        Raises:
            ValueError: 日期类型不是 1 或 2。
        """
        if v not in (1, 2):
            raise ValueError("日期类型 date_type 只能为 (1: 创建日期; 2: 更新日期)")
        return v

    @field_validator("shipment_ids", mode="before")
    @classmethod
    def _validate_shipment_ids(cls, v: object) -> Optional[list[str]]:
        """将货件筛选值转换为ID或单号列表。"""
        if v is None:
            return None
        return utils.validate_array_of_non_empty_str(
            v, "货件ID或货件单号列表 shipment_ids"
        )

    @field_validator("statuses", mode="before")
    @classmethod
    def _validate_statuses(cls, v: object) -> Optional[list[str]]:
        """验证并转换STA计划状态列表。"""
        if v is None:
            return None
        statuses = utils.validate_array_of_non_empty_str(v, "STA计划状态列表 statuses")
        for status in statuses:
            if status not in ("ACTIVE", "VOIDED", "SHIPPED", "ERRORED"):
                raise ValueError(
                    "STA计划状态列表 statuses 只能包含 ACTIVE、VOIDED、SHIPPED、ERRORED"
                )
        return statuses

    @field_validator("sids", mode="before")
    @classmethod
    def _validate_sids(cls, v: object) -> Optional[list[int]]:
        """将店铺筛选值转换为非负整数列表。"""
        if v is None:
            return None
        return utils.validate_array_of_unsigned_int(v, "领星店铺ID列表 sids")


# . Packing Group Boxes
class PackingGroupBoxes(StaID):
    """查询包装组装箱信息的参数；不验证远端计划或包装组归属。"""

    packing_group_ids: list[str] = Field(
        description="包装组ID列表，来源为同一计划的PackingGroups.packing_group_id [原参数 'packingGroupIdList']",
        examples=[["pg000aa000-0000-0000-a0a0-00aa000aa001"]],
        # - - - - - - - - - -
        alias="packingGroupIdList",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("packing_group_ids", mode="before")
    @classmethod
    def _validate_packing_group_ids(cls, v: object) -> list[str]:
        """将包装组ID转换为列表，不拆分逗号拼接。"""
        return utils.validate_array_of_non_empty_str(
            v, "包装组ID列表 packing_group_ids"
        )


# . Shipments
class Shipments(PageOffsetAndLength):
    """查询FBA货件列表参数"""

    # 继承的offset/length为None时省略，0原样发送，沿用非负整数转换且无本地上限。

    # 领星店铺IDs (多个ID用逗号分隔)
    sids: NonEmptyStr = Field(
        description="领星店铺ID或非空ID列表 [请求字段 'sid']",
        examples=[[10001]],
        # - - - - - - - - - -
        alias="sid",
    )
    # 货件创建开始日期, 左闭右开
    start_date: str = Field(
        description="货件创建开始日期，左闭右开，解析后取自身日历日期且不自动转换时区",
        examples=["2026-10-14"],
    )
    # 货件创建结束日期, 左闭右开
    end_date: str = Field(
        description="货件创建结束日期，左闭右开，解析后取自身日历日期且不自动转换时区",
        examples=["2026-10-18"],
    )
    # 子筛选开始日期, 左闭右开
    sub_start_date: Optional[str] = Field(
        description="子筛选开始日期，左闭右开，取自身日历日期 [请求字段 'start_extra_date']",
        examples=["2026-10-16"],
        # - - - - - - - - - -
        default=None,
        alias="start_extra_date",
    )
    # 子筛选结束日期, 左闭右开
    sub_end_date: Optional[str] = Field(
        description="子筛选结束日期，左闭右开，取自身日历日期 [请求字段 'end_extra_date']",
        examples=["2026-10-25"],
        # - - - - - - - - - -
        default=None,
        alias="end_extra_date",
    )
    # 子筛选日期类型 (1: 货件修改日期)
    sub_date_type: Optional[str] = Field(
        description="子筛选日期类型，1或字符串update表示按货件修改日期筛选 [请求字段 'extra_date_field']",
        examples=["update"],
        # - - - - - - - - - -
        default=None,
        alias="extra_date_field",
    )
    # 货件IDs (多个ID用逗号分隔)
    shipment_ids: Optional[str] = Field(
        description="货件ID，单个字符串或list/tuple裁剪后以逗号连接，空容器发送空字符串 [请求字段 'shipment_id']",
        examples=["FBA00A0AA00C"],
        # - - - - - - - - - -
        default=None,
        alias="shipment_id",
    )
    # 货件状态 (多个状态用逗号分隔)
    # ('DELETED', 'CLOSED', 'CANCELLED', 'WORKING', 'RECEIVING', 'SHIPPED', 'READY_TO_SHIP')
    shipment_statuses: Optional[str] = Field(
        description="货件状态，单个字符串或list/tuple按非空字符串校验后以逗号连接，空容器发送空字符串 [请求字段 'shipment_status']",
        examples=["SHIPPED"],
        # - - - - - - - - - -
        default=None,
        alias="shipment_status",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("sids", mode="before")
    @classmethod
    def _validate_sids(cls, v: object) -> str:
        """将店铺ID转换为逗号分隔的请求字符串。"""
        ids = utils.validate_array_of_unsigned_int(v, "领星店铺ID列表 sids")
        return ",".join(map(str, ids))

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _validate_date(cls, v: object, info: ValidationInfo) -> str:
        """解析日期并保留自身日历分量，不自动转换时区；输出YYYY-MM-DD。"""
        dt = utils.validate_datetime(v, False, "日期 %s" % info.field_name)
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)

    @field_validator("sub_start_date", "sub_end_date", mode="before")
    @classmethod
    def _validate_sub_date(cls, v: object, info: ValidationInfo) -> Optional[str]:
        """按输入自身的日历日期取值，不转换时区。"""
        if v is None:
            return None
        dt = utils.validate_datetime(v, False, "日期 %s" % info.field_name)
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)

    @field_validator("sub_date_type", mode="before")
    @classmethod
    def _validate_sub_date_type(cls, v: object) -> object:
        """将货件修改日期筛选转换为update。"""
        if v is None:
            return None
        if v == 1:
            return "update"
        if v == "update":
            return v
        raise ValueError("子筛选日期类型 sub_date_type 只能为 (1: 货件修改日期)")

    @field_validator("shipment_ids", mode="before")
    @classmethod
    def _validate_shipment_ids(cls, v: object) -> Optional[str]:
        """将货件ID转换为逗号分隔的请求字符串。"""
        if v is None:
            return None
        ids = utils.validate_array_of_non_empty_str(v, "货件IDs shipment_ids")
        return ",".join(ids)

    @field_validator("shipment_statuses", mode="before")
    @classmethod
    def _validate_shipment_statuses(cls, v: object) -> Optional[str]:
        """将货件状态转换为逗号分隔的请求字符串。"""
        if v is None:
            return None
        statuses = utils.validate_array_of_non_empty_str(
            v, "货件状态 shipment_statuses"
        )
        return ",".join(statuses)


# . Shipment Details
class ShipmentDetails(StaID):
    """通过STA计划和货件ID，或独立货件单号查询货件详情。

    原方式同时提供 inbound_plan_id 和 shipment_ids；单号方式仅提供
    shipment_confirmation_id。两种标识不可混传。
    """

    inbound_plan_id: Optional[NonEmptyStr] = Field(
        description="STA计划ID, 与shipment_ids同时提供, 不可与shipment_confirmation_id混传 [原参数 'inboundPlanId']",
        examples=["wf00000000-0000-0000-0000-000000000001"],
        # - - - - - - - - - -
        default=None,
        alias="inboundPlanId",
    )
    shipment_ids: Optional[list[str]] = Field(
        description="STA货件ID列表, 与inbound_plan_id同时提供, 不可与shipment_confirmation_id混传 [原参数 'shipmentIds']",
        examples=[["sh00000000-0000-0000-0000-000000000001"]],
        # - - - - - - - - - -
        default=None,
        alias="shipmentIds",
    )
    shipment_confirmation_id: Optional[NonEmptyStr] = Field(
        description="货件单号, 不可与inbound_plan_id或shipment_ids混传 [原参数 'shipmentConfirmationId']",
        examples=["FBA000000001"],
        # - - - - - - - - - -
        default=None,
        alias="shipmentConfirmationId",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("shipment_ids", mode="before")
    @classmethod
    def _validate_shipment_ids(cls, v: object) -> Optional[list[str]]:
        """将货件ID转换为列表。"""
        if v is None:
            return None
        return utils.validate_array_of_non_empty_str(v, "FBA货件IDs shipment_ids")

    @model_validator(mode="after")
    def _validate_query_mode(self) -> ShipmentDetails:
        """验证计划ID与货件ID组合，或独立货件单号。"""
        if self.shipment_confirmation_id is not None:
            if self.inbound_plan_id is not None or self.shipment_ids is not None:
                raise ValueError(
                    "shipment_confirmation_id不可与inbound_plan_id或shipment_ids混传"
                )
        elif self.inbound_plan_id is None or self.shipment_ids is None:
            raise ValueError(
                "需同时提供inbound_plan_id和shipment_ids，或独立提供shipment_confirmation_id"
            )
        return self


# . Shipment Boxes
class ShipmentBoxes(StaID):
    """通过STA计划和货件ID，或独立货件单号查询装箱信息。

    原方式同时提供 inbound_plan_id 和 shipment_ids；单号方式仅提供
    shipment_confirmation_id。两种标识不可混传。
    """

    inbound_plan_id: Optional[NonEmptyStr] = Field(
        description="STA计划ID, 与shipment_ids同时提供, 不可与shipment_confirmation_id混传 [原参数 'inboundPlanId']",
        examples=["wf0000a00a-aa0a-00a0-0a00-a00a0a00a008"],
        # - - - - - - - - - -
        default=None,
        alias="inboundPlanId",
    )
    shipment_ids: Optional[list[str]] = Field(
        description="STA货件ID列表, 与inbound_plan_id同时提供, 不可与shipment_confirmation_id混传 [原参数 'shipmentIdList']",
        examples=[
            ["sh000000a0-a000-0a00-a000-000aa0aa0ab2"],
        ],
        # - - - - - - - - - -
        default=None,
        alias="shipmentIdList",
    )
    shipment_confirmation_id: Optional[NonEmptyStr] = Field(
        description="货件单号, 不可与inbound_plan_id或shipment_ids混传 [原参数 'shipmentConfirmationId']",
        examples=["FBA00A0AA01G"],
        # - - - - - - - - - -
        default=None,
        alias="shipmentConfirmationId",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("shipment_ids", mode="before")
    @classmethod
    def _validate_shipment_ids(cls, v: object) -> Optional[list[str]]:
        """将货件ID转换为列表。"""
        if v is None:
            return None
        return utils.validate_array_of_non_empty_str(v, "FBA货件IDs shipment_ids")

    @model_validator(mode="after")
    def _validate_query_mode(self) -> ShipmentBoxes:
        """验证计划ID与货件ID组合，或独立货件单号。"""
        if self.shipment_confirmation_id is not None:
            if self.inbound_plan_id is not None or self.shipment_ids is not None:
                raise ValueError(
                    "shipment_confirmation_id不可与inbound_plan_id或shipment_ids混传"
                )
        elif self.inbound_plan_id is None or self.shipment_ids is None:
            raise ValueError(
                "需同时提供inbound_plan_id和shipment_ids，或独立提供shipment_confirmation_id"
            )
        return self


# . Shipment Transports
class ShipmentTransports(StaID):
    """查询STA货件承运方式参数。

    必须同时提供领星店铺ID、STA计划ID和STA货件ID。
    """

    # FBA货件ID
    shipment_id: NonEmptyStr = Field(
        description="STA货件ID, 参数来源: Shipment.sta_shipment_id [原字段 'shipmentId']",
        examples=["sh000000a0-a000-0a00-a000-000aa0aa0ab2"],
        # - - - - - - - - - -
        alias="shipmentId",
    )


# . Shipment Receipt
class ShipmentReceiptRecords(PageOffsetAndLength):
    """查询FBA到货接收明细参数。

    日期和货件单号至少提供一种，也可同时提供；未提供日期时，货件单号列表不能为空。
    """

    # 领星店铺ID
    sid: NonNegativeInt = Field(
        description="领星店铺ID",
        examples=[10058],
    )
    # 签收日期
    date: Optional[str] = Field(
        description="签收日期, 格式: YYYY-MM-DD, 与shipment_ids至少提供一种, None时省略 [原参数 'event_date']",
        examples=["2026-09-03"],
        # - - - - - - - - - -
        default=None,
        alias="event_date",
    )
    # FBA货件单号
    shipment_ids: Optional[list[str]] = Field(
        description="FBA货件单号列表, 未提供date时不能为空, 可同时提供, None时省略 [原参数 'fba_shipment_id']",
        examples=[["FBA00A0AAAAB"]],
        # - - - - - - - - - -
        default=None,
        alias="fba_shipment_id",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("date", mode="before")
    @classmethod
    def _validate_date(cls, v: object) -> Optional[str]:
        """将日期转换为YYYY-MM-DD。"""
        if v is None:
            return None
        dt = utils.validate_datetime(v, False, "收件日期 date")
        return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)

    @field_validator("shipment_ids", mode="before")
    @classmethod
    def _validate_shipment_ids(cls, v: object) -> Optional[list[str]]:
        """将货件单号转换为列表。"""
        if v is None:
            return None
        return utils.validate_array_of_non_empty_str(v, "FBA货件单号列表 shipment_ids")

    @model_validator(mode="after")
    def _validate_query_mode(self) -> ShipmentReceiptRecords:
        """未提供日期时，要求至少一个货件单号；允许同时提供。"""
        if self.date is None and not self.shipment_ids:
            raise ValueError("需至少提供date或非空shipment_ids，可同时提供")
        return self


# . Shipment Delivery Address
class ShipmentDeliveryAddress(Parameter):
    """查询FBA货件收货地址参数"""

    # 货件唯一记录ID（Shipment.id）
    id: NonNegativeInt = Field(
        description="货件唯一记录ID，来源为货件列表的id（Shipment.id）。",
        examples=[200001],
    )


# . Ship From Addresses
class ShipFromAddresses(PageOffsetAndLength):
    """查询FBA货件发货地址参数"""

    # 领星店铺ID
    sids: Optional[list[object]] = Field(
        None,
        description="领星店铺ID、非空ID列表或非空元组 [原参数 'sid']",
        examples=[[10001]],
        # - - - - - - - - - -
        alias="sid",
    )
    # 搜索字段 ('alias_name', 'sender_name')
    search_field: Optional[NonEmptyStr] = Field(
        None,
        description="搜索字段：alias_name为地址别名，sender_name为发货方名称；None不筛选。",
        examples=["alias_name"],
    )
    # 搜索内容 (模糊搜索)
    search_value: Optional[NonEmptyStr] = Field(
        None,
        description="对应搜索字段的非空模糊搜索内容；None不筛选。",
        examples=["示例示例示名"],
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("sids", mode="before")
    @classmethod
    def _validate_sids(cls, v: object) -> Optional[list[int]]:
        if v is None:
            return None
        return utils.validate_array_of_unsigned_int(v, "领星店铺ID列表 sids")
