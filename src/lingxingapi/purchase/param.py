# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import Optional
from pydantic import ValidationInfo, Field, field_validator
from lingxingapi import utils
from lingxingapi.base.param import Parameter, PageOffsetAndLength
from lingxingapi.fields import NonEmptyStr, NonNegativeInt


# 采购 --------------------------------------------------------------------------------------------------------------------------
# . Edit Supplier --------------------------------------------------------------------------------------------------------------
class EditSupplierPaymentAccount(Parameter):
    """新增或编辑供应商的收款账户。"""

    display_name: str | None = Field(
        description="用于区分多个收款账户的显示名称 [原参数 'name']",
        examples=["SDK Test Account"],
        # - - - - - - - - - -
        default=None,
        alias="name",
    )
    account_name: str | None = Field(
        description="收款账户户名",
        examples=["SDK TEST HOLDER"],
        # - - - - - - - - - -
        default=None,
    )
    bank_name: str | None = Field(
        description="收款账户开户行",
        examples=["SDK TEST BANK"],
        # - - - - - - - - - -
        default=None,
    )
    account_number: str | None = Field(
        description="收款账号 [原参数 'account_id']",
        examples=["0000000000000000000"],
        # - - - - - - - - - -
        default=None,
        alias="account_id",
    )
    is_default: int | None = Field(
        description="是否设为默认收款账户（0：否，1：是）",
        examples=[1],
        # - - - - - - - - - -
        default=None,
    )
    is_open: int | None = Field(
        description="收款账户启用标记；领星接受 0 不代表账户已停用",
        examples=[1],
        # - - - - - - - - - -
        default=None,
    )
    feature_key: str | None = Field(
        description="编辑已有账户时回传该账户的功能标识 [原参数 'key']",
        examples=["example_account_key"],
        # - - - - - - - - - -
        default=None,
        alias="key",
    )
    feature_version: str | None = Field(
        description="编辑已有账户时回传该账户的功能版本 [原参数 'version']",
        examples=["1"],
        # - - - - - - - - - -
        default=None,
        alias="version",
    )
    note: str | None = Field(
        description="收款账户备注 [原参数 'remark']",
        examples=["SDK test"],
        # - - - - - - - - - -
        default=None,
        alias="remark",
    )


class EditSupplier(Parameter):
    """添加或修改供应商参数。"""

    supplier_name: NonEmptyStr = Field(
        description="供应商名称",
        examples=["SDK Test Supplier"],
    )
    supplier_id: NonNegativeInt | None = Field(
        description="编辑时传领星供应商 ID；新建时省略 [原参数 'sys_supplier_id']",
        examples=[90001],
        # - - - - - - - - - -
        default=None,
        alias="sys_supplier_id",
    )
    supplier_code: str | None = Field(
        description="新建时可指定供应商编码；省略由领星生成，超过 20 个字符的编码会被领星拒绝",
        examples=["SDK-TEST-SUPPLIER"],
        # - - - - - - - - - -
        default=None,
    )
    credit_code: str | None = Field(
        description="供应商统一社会信用代码",
        examples=["SDKTEST-NOT-REGISTERED"],
        # - - - - - - - - - -
        default=None,
    )
    supplier_level: int | None = Field(
        description="供应商等级代码（1 至 5）；编辑时省略可能清空 [原参数 'level']",
        examples=[2],
        # - - - - - - - - - -
        default=None,
        alias="level",
    )
    employees_level: int | None = Field(
        description="员工规模档位（1 至 5）；编辑时省略可能清空 [原参数 'employees']",
        examples=[2],
        # - - - - - - - - - -
        default=None,
        alias="employees",
    )
    contact_person: str | None = Field(
        description="供应商联系人；可传空字符串",
        examples=["SDK Test Contact"],
        # - - - - - - - - - -
        default=None,
    )
    phone: str | None = Field(
        description="供应商联系电话；可传空字符串 [原参数 'contact_number']",
        examples=["00000000000"],
        # - - - - - - - - - -
        default=None,
        alias="contact_number",
    )
    email: str | None = Field(
        description="供应商联系邮箱",
        examples=["supplier-sdk@example.invalid"],
        # - - - - - - - - - -
        default=None,
    )
    qq: str | None = Field(
        description="供应商联系 QQ",
        examples=["000000001"],
        # - - - - - - - - - -
        default=None,
    )
    fax: str | None = Field(
        description="供应商传真",
        examples=["0000000000"],
        # - - - - - - - - - -
        default=None,
    )
    address: str | None = Field(
        description="供应商详细地址",
        examples=["SDK Test Address"],
        # - - - - - - - - - -
        default=None,
    )
    website_url: str | None = Field(
        description="供应商网址 [原参数 'url']",
        examples=["https://example.invalid"],
        # - - - - - - - - - -
        default=None,
        alias="url",
    )
    bank: str | None = Field(
        description="旧版开户行；维护收款账户使用 payment_accounts [原参数 'open_bank']",
        examples=["SDK TEST BANK"],
        # - - - - - - - - - -
        default=None,
        alias="open_bank",
    )
    bank_account_name: str | None = Field(
        description="供应商旧版收款户名 [原参数 'account_name']",
        examples=["SDK TEST HOLDER"],
        # - - - - - - - - - -
        default=None,
        alias="account_name",
    )
    bank_account_number: str | None = Field(
        description="供应商旧版收款银行卡号 [原参数 'bank_card_number']",
        examples=["0000000000000000000"],
        # - - - - - - - - - -
        default=None,
        alias="bank_card_number",
    )
    payment_accounts: list[EditSupplierPaymentAccount] | None = Field(
        description="供应商收款账户列表；编辑时省略保留，传空列表清空 [原参数 'payment_account_group']",
        examples=[[{
            "display_name": "SDK Test Account",
            "account_name": "SDK TEST HOLDER",
            "bank_name": "SDK TEST BANK",
            "account_number": "0000000000000000000",
            "is_default": 1,
            "is_open": 1,
            "note": "SDK test",
        }]],
        # - - - - - - - - - -
        default=None,
        alias="payment_account_group",
    )
    purchase_staff_ids: list[int] | None = Field(
        description="采购跟进人员 ID；编辑时省略保留原关联，传空列表解除关联 [原参数 'purchaser']",
        examples=[[90001]],
        # - - - - - - - - - -
        default=None,
        alias="purchaser",
    )
    payment_method: int | None = Field(
        description="支付方式（1：网银转账，2：网上支付）；编辑时省略可能清空",
        examples=[1],
        # - - - - - - - - - -
        default=None,
    )
    prepayment_pct: str | None = Field(
        description="供应商预付比例字符串，例如 20.00 表示 20% [原参数 'prepay_percent']",
        examples=["20.00"],
        # - - - - - - - - - -
        default=None,
        alias="prepay_percent",
    )
    settlement_method: int | None = Field(
        description="领星要求显式提供结算方式（7：现结，8：月结）",
        examples=[7],
        # - - - - - - - - - -
        default=None,
    )
    settlement_desc: str | None = Field(
        description="供应商结算说明 [原参数 'settlement_description']",
        examples=["SDK Test Cash"],
        # - - - - - - - - - -
        default=None,
        alias="settlement_description",
    )
    note: str | None = Field(
        description="供应商备注 [原参数 'remark']",
        examples=["SDK controlled test only"],
        # - - - - - - - - - -
        default=None,
        alias="remark",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("purchase_staff_ids", mode="before")
    @classmethod
    def _validate_purchase_staff_ids(cls, v: object) -> list[int] | None:
        if v is None:
            return None
        if isinstance(v, (list, tuple)) and not v:
            return []
        return utils.validate_array_of_unsigned_int(
            v, "采购跟进人员ID purchase_staff_ids"
        )


# . Purchase Plans -------------------------------------------------------------------------------------------------------------
class PurchasePlans(PageOffsetAndLength):
    """查询采购计划参数"""

    date_type: str = Field(
        description="日期维度，1 创建时间，2 预计到货日期，3 更新时间 [原参数 'search_field_time']",
        examples=[1],
        # - - - - - - - - - -
        alias="search_field_time",
    )
    start_date: str = Field(
        description="查询起点，包含当天或指定时刻；按更新时间查时保留时分秒",
        examples=["2026-11-26"],
    )
    end_date: str = Field(
        description="查询终点，包含当天或指定时刻；按更新时间查整天时填到当天 23:59:59",
        examples=["2026-11-26"],
    )
    plan_numbers: Optional[list] = Field(
        description="采购计划单号，可传一个或多个 [原参数 'plan_sns']",
        examples=[["PP991126001"]],
        # - - - - - - - - - -
        default=None,
        alias="plan_sns",
    )
    status: Optional[list] = Field(
        description="采购计划状态：2 待采购，-2 已完成，121 待审批，122 已驳回，-3 或 124 已作废",
        examples=[[-3]],
        # - - - - - - - - - -
        default=None,
    )
    is_bundled: Optional[NonNegativeInt] = Field(
        description="是否为捆绑商品，0 否，1 是 [原参数 'is_combo']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias="is_combo",
    )
    has_process_plan: Optional[NonNegativeInt] = Field(
        description="是否关联加工计划，0 否，1 是 [原参数 'is_related_process_plan']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias="is_related_process_plan",
    )
    sids: Optional[list] = Field(
        description="领星店铺 ID，可传一个或多个",
        examples=[[0]],
        # - - - - - - - - - -
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def _validate_date(cls, v: object, info: ValidationInfo) -> str:
        dt = utils.validate_datetime(v, True, "查询日期 %s" % info.field_name)
        return dt.strftime("%Y-%m-%d %H:%M:%S" if info.data.get("date_type") == "update_time" else "%Y-%m-%d")

    @field_validator("date_type", mode="before")
    @classmethod
    def _validate_date_type(cls, v: object) -> str:
        if v == 1:
            return "creator_time"
        elif v == 2:
            return "expect_arrive_time"
        elif v == 3:
            return "update_time"
        return utils.validate_non_empty_str(v, "查询日期类型 date_type")

    @field_validator("plan_numbers", mode="before")
    @classmethod
    def _validate_plan_numbers(cls, v: object) -> list[str] | None:
        if v is None:
            return None
        return utils.validate_array_of_non_empty_str(v, "采购计划单号列表 plan_numbers")

    @field_validator("status", mode="before")
    @classmethod
    def _validate_status(cls, v: object) -> list[int] | None:
        if v is None:
            return None
        return utils.validate_array_of_int(v, "采购计划状态列表 status")

    @field_validator("sids", mode="before")
    @classmethod
    def _validate_sids(cls, v: object) -> list[int] | None:
        if v is None:
            return None
        return utils.validate_array_of_unsigned_int(v, "领星店铺ID列表 sids")


# . Create Purchase Plan -------------------------------------------------------------------------------------------------------
class CreatePurchasePlanCustomField(Parameter):
    """采购计划表头自定义字段。"""

    field_id: str = Field(
        description="自定义字段 ID [原参数 'id']",
        examples=["field_001"],
        # - - - - - - - - - -
        alias="id",
    )

    value: str | None = Field(
        description="自定义字段值 [原参数 'val']",
        examples=["100"],
        # - - - - - - - - - -
        default=None,
        alias="val",
    )

    value_qualifier: str | None = Field(
        description="字段附加属性，例如币种或单位；没有附加属性时可传空字符串 [原参数 'character']",
        examples=["CNY"],
        # - - - - - - - - - -
        default=None,
        alias="character",
    )


class CreatePurchasePlanOptions(Parameter):
    """自动填充采购计划的店铺和 FNSKU。"""

    auto_fill_fnsku: int | None = Field(
        description="自动填充 FNSKU：0 否，1 是 [原参数 'is_auto_fill_fnsku']",
        examples=[1],
        # - - - - - - - - - -
        default=None,
        alias="is_auto_fill_fnsku",
    )

    auto_fill_store: int | None = Field(
        description="自动填充店铺：0 否，1 是 [原参数 'is_auto_fill_store']",
        examples=[1],
        # - - - - - - - - - -
        default=None,
        alias="is_auto_fill_store",
    )


class CreatePurchasePlanItem(Parameter):
    """创建采购计划的产品明细。"""

    lsku: str = Field(
        description="领星本地商品 SKU [原参数 'sku']",
        examples=["SDK-DEMO-PLAN-SKU"],
        # - - - - - - - - - -
        alias="sku",
    )

    purchase_qty: int = Field(
        description="计划采购数量 [原参数 'quantity_plan']",
        examples=[2],
        # - - - - - - - - - -
        alias="quantity_plan",
    )

    sid: str | int | None = Field(
        description="领星店铺 ID",
        examples=["1"],
        # - - - - - - - - - -
        default=None,
    )

    fnsku: str | None = Field(
        description="商品的亚马逊 FNSKU",
        examples=["X000000001"],
        # - - - - - - - - - -
        default=None,
    )

    supplier_id: int | None = Field(
        description="领星供应商 ID",
        examples=[9001],
        # - - - - - - - - - -
        default=None,
    )

    warehouse_id: int | None = Field(
        description="入库仓库 ID [原参数 'wid']",
        examples=[1],
        # - - - - - - - - - -
        default=None,
        alias="wid",
    )

    purchasing_entity_id: int | None = Field(
        description="采购方主体（公司主体）ID [原参数 'purchaser_id']",
        examples=[9001],
        # - - - - - - - - - -
        default=None,
        alias="purchaser_id",
    )

    expect_arrive_date: str | None = Field(
        description="预计到货日期，格式 YYYY-MM-DD [原参数 'expect_arrive_time']",
        examples=["2026-12-10"],
        # - - - - - - - - - -
        default=None,
        alias="expect_arrive_time",
    )

    purchase_staff_id: int | None = Field(
        description="采购员 ID [原参数 'cg_uid']",
        examples=[1],
        # - - - - - - - - - -
        default=None,
        alias="cg_uid",
    )

    responsible_staff_ids: list[int] | None = Field(
        description="采购计划负责人 ID 列表 [原参数 'perm_uid']",
        examples=[[1]],
        # - - - - - - - - - -
        default=None,
        alias="perm_uid",
    )

    product_note: str | None = Field(
        description="该商品明细的备注 [原参数 'remark']",
        examples=["SDK Test Item"],
        # - - - - - - - - - -
        default=None,
        alias="remark",
    )

    options: CreatePurchasePlanOptions | None = Field(
        description="自动填充店铺和 FNSKU 的选项",
        examples=[{"auto_fill_fnsku": 1, "auto_fill_store": 1}],
        # - - - - - - - - - -
        default=None,
    )


class CreatePurchasePlan(Parameter):
    """新建待采购的采购计划。"""

    items: list[CreatePurchasePlanItem] = Field(
        description="本批采购计划的产品明细 [原参数 'data']",
        examples=[[{"lsku": "SDK-DEMO-PLAN-SKU", "purchase_qty": 2}]],
        # - - - - - - - - - -
        alias="data",
    )

    purchase_note: str | None = Field(
        description="采购计划备注，不是商品明细备注 [原参数 'remark']",
        examples=["SDK-TEST-PURCHASE-PLAN"],
        # - - - - - - - - - -
        default=None,
        alias="remark",
    )

    custom_fields: list[CreatePurchasePlanCustomField] | None = Field(
        description="采购计划表头自定义字段",
        examples=[[{"field_id": "field_001", "value": "100", "value_qualifier": "CNY"}]],
        # - - - - - - - - - -
        default=None,
    )


# . Edit Purchase Plan Notes ---------------------------------------------------------------------------------------------------
class EditPurchasePlanNotes(Parameter):
    """按计划单号修改明细备注，按批次号修改计划备注。"""

    purchase_note: str = Field(
        description="新的备注内容，不可为空 [原参数 'value']",
        examples=["SDK-TEST-PURCHASE-PLAN-EDIT"],
        # - - - - - - - - - -
        alias="value",
    )

    plan_numbers: list[str] | None = Field(
        description="采购计划单号列表，用于修改对应明细备注 [原参数 'planSns']",
        examples=[["PP991126001"]],
        # - - - - - - - - - -
        default=None,
        alias="planSns",
    )

    plan_batch_numbers: list[str] | None = Field(
        description="采购计划批次号列表，用于修改对应批次的计划备注 [原参数 'ppgSns']",
        examples=[["PPG991126001"]],
        # - - - - - - - - - -
        default=None,
        alias="ppgSns",
    )


# . Cancel Purchase Plans ------------------------------------------------------------------------------------------------------
class CancelPurchasePlans(Parameter):
    """按单号作废采购计划。"""

    plan_numbers: list[str] = Field(
        description="要作废的采购计划单号列表 [原参数 'plan_sn']",
        examples=[["PP991126001"]],
        # - - - - - - - - - -
        alias="plan_sn",
    )

    reason: str = Field(
        description="作废原因",
        examples=["SDK 测试结束"],
    )
