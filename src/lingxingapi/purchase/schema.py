# -*- coding: utf-8 -*-
from __future__ import annotations

from pydantic import AliasChoices, BaseModel, Field, field_validator, model_validator
from lingxingapi.base import schema as base_schema
from lingxingapi.base.schema import ResponseV1, ResponseResult, FlattenDataList
from lingxingapi.fields import FloatOrNone2Zero


# 采购 --------------------------------------------------------------------------------------------------------------------------
# . Supplier -------------------------------------------------------------------------------------------------------------------
class SupplierPaymentAccount(BaseModel):
    """供应商收款账户。"""

    display_name: str = Field(
        description="用于区分多个收款账户的显示名称 [原字段 'name']",
        examples=["示例收款账户"],
        # - - - - - - - - - -
        validation_alias="name",
    )
    account_name: str = Field(
        description="收款账户户名",
        examples=["示例户名"],
    )
    bank_name: str = Field(
        description="收款账户开户行",
        examples=["示例银行"],
    )
    account_number: str = Field(
        description="收款账号 [原字段 'account_id']",
        examples=["0000000000000000001"],
        # - - - - - - - - - -
        validation_alias="account_id",
    )
    is_default: int = Field(
        description="是否为默认收款账户",
        examples=[1],
    )
    is_open: int = Field(
        description="收款账户是否启用",
        examples=[1],
    )
    feature_key: str = Field(
        description="收款账户功能标识 [原字段 'key']",
        examples=["default_payment_account"],
        # - - - - - - - - - -
        validation_alias="key",
    )
    feature_version: str = Field(
        description="收款账户功能版本 [原字段 'version']",
        examples=["1.0.0"],
        # - - - - - - - - - -
        validation_alias="version",
    )
    note: str = Field(
        description="收款账户备注 [原字段 'remark']",
        examples=["示例备注"],
        # - - - - - - - - - -
        validation_alias="remark",
    )


class Supplier(BaseModel):
    """供应商资料。"""

    supplier_id: int = Field(
        description="领星供应商 ID",
        examples=[9001],
    )
    supplier_name: str = Field(
        description="供应商名称",
        examples=["示例供应商03"],
    )
    supplier_code: str = Field(
        description="供应商编码",
        examples=["ZZ90001"],
    )
    credit_code: str = Field(
        description="统一社会信用代码",
        examples=[""],
    )
    status: int = Field(
        description="供应商启用状态标记",
        examples=[1],
    )
    status_desc: str = Field(
        description="供应商启用状态名称 [原字段 'status_text']",
        examples=["启用"],
        # - - - - - - - - - -
        validation_alias="status_text",
    )
    is_deleted: int = Field(
        description="供应商删除标记（0：未删除，1：已删除） [原字段 'is_delete']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="is_delete",
    )
    supplier_level: str = Field(
        description="供应商等级 [原字段 'level_text']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="level_text",
    )
    employees_level: int = Field(
        description="供应商员工规模代码 [原字段 'employees']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="employees",
    )
    employees_desc: str = Field(
        description="供应商员工规模描述 [原字段 'employees_text']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="employees_text",
    )
    contact_person: str = Field(
        description="供应商联系人",
        examples=[""],
    )
    phone: str = Field(
        description="供应商联系电话 [原字段 'contact_number']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="contact_number",
    )
    email: str = Field(
        description="供应商联系邮箱",
        examples=[""],
    )
    qq: str = Field(
        description="供应商联系 QQ",
        examples=[""],
    )
    fax: str = Field(
        description="供应商传真",
        examples=[""],
    )
    address: str = Field(
        description="供应商详细地址 [原字段 'address_full']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="address_full",
    )
    website_url: str = Field(
        description="供应商网址 [原字段 'url']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="url",
    )
    bank: str = Field(
        description="供应商开户行 [原字段 'open_bank']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="open_bank",
    )
    bank_account_name: str = Field(
        description="供应商银行账户户名 [原字段 'account_name']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="account_name",
    )
    bank_account_number: str = Field(
        description="供应商银行卡号 [原字段 'bank_card_number']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="bank_card_number",
    )
    payment_accounts: list[SupplierPaymentAccount] = Field(
        description="供应商收款账户列表 [原字段 'payment_account_group']",
        examples=[[{
            "display_name": "示例收款账户",
            "account_name": "示例户名",
            "bank_name": "示例银行",
            "account_number": "0000000000000000001",
            "is_default": 1,
            "is_open": 1,
            "feature_key": "default_payment_account",
            "feature_version": "1.0.0",
            "note": "示例备注",
        }]],
        # - - - - - - - - - -
        validation_alias="payment_account_group",
    )
    purchase_staff_ids: list[int] = Field(
        description="采购跟进人员 ID 列表 [原字段 'purchaser']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="purchaser",
    )
    purchasing_entity_id: int = Field(
        description="采购方主体 ID [原字段 'purchaser_id']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="purchaser_id",
    )
    purchasing_entity_name: str = Field(
        description="采购方主体名称 [原字段 'purchaser_id_text']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="purchaser_id_text",
    )
    payment_method: str = Field(
        description="采购支付方式 [原字段 'payment_method_text']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="payment_method_text",
    )
    prepayment_pct: FloatOrNone2Zero = Field(
        description="预付比例，20.0 表示 20% [原字段 'prepay_percent']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="prepay_percent",
    )
    settlement_method: str = Field(
        description="采购结算方式 [原字段 'settlement_method_text']",
        examples=["月结"],
        # - - - - - - - - - -
        validation_alias="settlement_method_text",
    )
    settlement_desc: str = Field(
        description="采购结算描述 [原字段 'settlement_description']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="settlement_description",
    )
    settlement_period_key: str = Field(
        description="结算账期代码 [原字段 'period_config_key']",
        examples=["0"],
        # - - - - - - - - - -
        validation_alias="period_config_key",
    )
    settlement_period_desc: str = Field(
        description="结算账期名称 [原字段 'period_config_text']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="period_config_text",
    )
    warehouse_id: int = Field(
        description="仓库 ID [原字段 'wid']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="wid",
    )
    warehouse_name: str = Field(
        description="仓库名称 [原字段 'w_name']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="w_name",
    )
    receipt_warehouse_id: int = Field(
        description="采购收货仓库 ID [原字段 'receipt_wid']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="receipt_wid",
    )
    receipt_warehouse_name: str = Field(
        description="采购收货仓库名称 [原字段 'receipt_wid_text']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="receipt_wid_text",
    )
    purchase_contract: str = Field(
        description="采购合同名称 [原字段 'pc_name']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="pc_name",
    )
    purchase_contract_template_id: str = Field(
        description="采购合同模板 ID [原字段 'template_id']",
        examples=["0"],
        # - - - - - - - - - -
        validation_alias="template_id",
    )
    purchase_contract_template_name: str = Field(
        description="采购合同模板名称 [原字段 'template_name']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="template_name",
    )
    note: str = Field(
        description="供应商备注 [原字段 'remark']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="remark",
    )

    @field_validator("prepayment_pct", mode="before")
    @classmethod
    def _strip_prepayment_percent_sign(cls, value: object) -> object:
        """兼容领星带百分号的响应，数值单位仍为百分比。"""
        if isinstance(value, str):
            number, separator, tail = value.strip().partition("%")
            if separator and not tail and number.strip():
                return number
        return value

    @field_validator("purchase_staff_ids", mode="before")
    @classmethod
    def _validate_purchase_staff_ids(cls, v: object) -> list[int]:
        """将领星的逗号分隔字符串转换为采购跟进人员 ID 列表"""
        if not v:
            return []
        if not isinstance(v, str):
            raise ValueError("采购跟进人员ID purchase_staff_ids 必须是字符串")
        return [int(x) for x in v.split(",")]


class Suppliers(ResponseV1):
    """供应商列表及分页计数。"""

    data: list[Supplier] = Field(
        description="当前页的供应商列表",
        examples=[[{
            "supplier_id": 9001,
            "supplier_name": "示例供应商03",
            "supplier_code": "ZZ90001",
            "credit_code": "",
            "status": 1,
            "status_desc": "启用",
            "is_deleted": 0,
            "supplier_level": "",
            "employees_level": 0,
            "employees_desc": "",
            "contact_person": "",
            "phone": "",
            "email": "",
            "qq": "",
            "fax": "",
            "address": "",
            "website_url": "",
            "bank": "",
            "bank_account_name": "",
            "bank_account_number": "",
            "payment_accounts": [],
            "purchase_staff_ids": [],
            "purchasing_entity_id": 0,
            "purchasing_entity_name": "",
            "payment_method": "",
            "prepayment_pct": 0.0,
            "settlement_method": "月结",
            "settlement_desc": "",
            "settlement_period_key": "0",
            "settlement_period_desc": "",
            "warehouse_id": 0,
            "warehouse_name": "",
            "receipt_warehouse_id": 0,
            "receipt_warehouse_name": "",
            "purchase_contract": "",
            "purchase_contract_template_id": "0",
            "purchase_contract_template_name": "",
            "note": "",
        }]],
    )


# . Edit Supplier --------------------------------------------------------------------------------------------------------------
class EditSupplier(BaseModel):
    """供应商写入结果。"""

    supplier_id: int = Field(
        description="领星供应商 ID [原字段 'erp_supplier_id']",
        examples=[90001],
        # - - - - - - - - - -
        validation_alias="erp_supplier_id",
    )


class EditSupplierResult(ResponseResult):
    """供应商写入回执。"""

    data: EditSupplier = Field(
        description="供应商写入结果",
        examples=[{"supplier_id": 90001}],
    )


# . Purchaser ------------------------------------------------------------------------------------------------------------------
class Purchaser(BaseModel):
    """采购方主体（公司主体）。"""

    purchasing_entity_id: int = Field(
        description="采购方主体（公司主体）ID [原字段 'purchaser_id']",
        examples=[9004],
        # - - - - - - - - - -
        validation_alias="purchaser_id",
    )
    purchasing_entity_name: str = Field(
        description="采购方主体（公司主体）名称 [原字段 'name']",
        examples=["示例采购方04"],
        # - - - - - - - - - -
        validation_alias="name",
    )
    contact_person: str = Field(
        description="采购方联系人 [原字段 'contacter']",
        examples=["示例联系人04"],
        # - - - - - - - - - -
        validation_alias="contacter",
    )
    phone: str = Field(
        description="采购方联系电话 [原字段 'contact_phone']",
        examples=["2025550104"],
        # - - - - - - - - - -
        validation_alias="contact_phone",
    )
    email: str = Field(
        description="采购方联系邮箱",
        examples=["purchaser04@example.com"],
    )
    address: str = Field(
        description="采购方地址",
        examples=["示例地址04"],
    )


class Purchasers(ResponseV1, FlattenDataList):
    """采购方主体（公司主体）列表。"""

    data: list[Purchaser] = Field(
        description="本页采购方主体（公司主体）列表。",
        examples=[[{
            "purchasing_entity_id": 9004,
            "purchasing_entity_name": "示例采购方04",
            "contact_person": "示例联系人04",
            "phone": "2025550104",
            "email": "purchaser04@example.com",
            "address": "示例地址04",
        }]],
    )

    @field_validator("data", mode="before")
    @classmethod
    def _empty_page(cls, value: object) -> object:
        """把领星的空页列表转成空列表。"""
        return [] if value is None else value


# . Purchase Plans -------------------------------------------------------------------------------------------------------------
class PurchasePlanFile(BaseModel):
    """采购计划文件"""

    file_name: str = Field(
        description="采购计划附件名称 [原字段 'name']",
        examples=["采购计划.xlsx"],
        # - - - - - - - - - -
        validation_alias="name",
    )
    file_url: str = Field(
        description="采购计划附件链接 [原字段 'url']",
        examples=["https://example.invalid/purchase-plan.xlsx"],
        # - - - - - - - - - -
        validation_alias="url",
    )


class PurchasePlan(BaseModel):
    """采购计划"""

    plan_id: int = Field(
        description="采购计划内部 ID [原字段 'group_id']",
        examples=[810002],
        # - - - - - - - - - -
        validation_alias='group_id',
    )
    plan_number: str = Field(
        description="采购计划单号 [原字段 'plan_sn']",
        examples=["PP991126002"],
        # - - - - - - - - - -
        validation_alias='plan_sn',
    )
    plan_batch_number: str = Field(
        description="采购计划批次号 [原字段 'ppg_sn']",
        examples=["PPG991126002"],
        # - - - - - - - - - -
        validation_alias='ppg_sn',
    )
    sid: int = Field(
        description="采购产品领星店铺ID",
        examples=[0],
    )
    seller_name: str = Field(
        description="采购产品的店铺名称",
        examples=[""],
    )
    country: str = Field(
        description="采购产品销售国家 [原字段 'marketplace']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias='marketplace',
    )
    mskus: list[str] = Field(
        description="亚马逊SKU列表 [原字段 'msku']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias='msku',
    )
    lsku_id: int = Field(
        description="领星本地产品ID [原字段 'product_id']",
        examples=[800001],
        # - - - - - - - - - -
        validation_alias='product_id',
    )
    lsku: str = Field(
        description="本地产品SKU [原字段 'sku']",
        examples=["SDK-DEMO-PLAN-SKU"],
        # - - - - - - - - - -
        validation_alias='sku',
    )
    fnsku: str = Field(
        description="亚马逊FNSKU",
        examples=[""],
    )
    spu: str = Field(
        description="多属性产品编码",
        examples=[""],
    )
    spu_name: str = Field(
        description="多属性产品名称",
        examples=[""],
    )
    spu_attributes: list[base_schema.SpuProductAttribute] = Field(
        description="SPU 属性列表 [原字段 'attribute']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias='attribute',
    )
    product_name: str = Field(
        description="本地产品名称",
        examples=["SDK-DEMO-PLAN-SKU"],
    )
    is_bundled: int = Field(
        description="是否是捆绑产品 [原字段 'is_combo']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias='is_combo',
    )
    is_auxiliary_material: int = Field(
        description="是否是辅料 [原字段 'is_aux']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias='is_aux',
    )
    image_url: str = Field(
        description="产品图片链接 [原字段 'pic_url']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias='pic_url',
    )
    product_note: str = Field(
        description="采购计划商品明细备注 [原字段 'remark']",
        examples=["SDK-TEST-PURCHASE-PLAN-ITEM-B1"],
        # - - - - - - - - - -
        validation_alias='remark',
    )
    purchase_qty: int = Field(
        description="采购数量 [原字段 'quantity_plan']",
        examples=[2],
        # - - - - - - - - - -
        validation_alias='quantity_plan',
    )
    box_unit_count: int = Field(
        description="每箱装入的商品数量 [原字段 'cg_box_pcs']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias='cg_box_pcs',
    )
    supplier_id: int = Field(
        description="供应商ID",
        examples=[0],
    )
    supplier_name: str = Field(
        description="供应商名称",
        examples=[""],
    )
    warehouse_id: int = Field(
        description="仓库ID [原字段 'wid']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias='wid',
    )
    warehouse_name: str = Field(
        description="仓库名称",
        examples=[""],
    )
    purchasing_entity_id: int = Field(
        description="采购方主体（公司主体）ID [原字段 'purchaser_id']",
        examples=[830001],
        # - - - - - - - - - -
        validation_alias='purchaser_id',
    )
    purchasing_entity_name: str = Field(
        description="采购方主体（公司主体）名称 [原字段 'purchaser_name']",
        examples=["示例采购方01"],
        # - - - - - - - - - -
        validation_alias='purchaser_name',
    )
    expect_arrive_date: str = Field(
        description="期望到货日期 [原字段 'expect_arrive_time']",
        examples=["2026-12-06"],
        # - - - - - - - - - -
        validation_alias='expect_arrive_time',
    )
    purchase_note: str = Field(
        description="采购计划批次备注 [原字段 'plan_remark']",
        examples=["SDK-TEST-PURCHASE-PLAN-B"],
        # - - - - - - - - - -
        validation_alias='plan_remark',
    )
    purchase_files: list[PurchasePlanFile] = Field(
        description="采购文件 [原字段 'file']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias='file',
    )
    has_process_plan: int = Field(
        description="是否已关联加工计划 [原字段 'is_related_process_plan']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias='is_related_process_plan',
    )
    status: int = Field(
        description="采购计划状态 (2: 待采购, -2: 已完成, 121: 待审批, 122: 已驳回, -3或124: 已作废)",
        examples=[2],
    )
    status_desc: str = Field(
        description="采购计划状态描述 [原字段 'status_text']",
        examples=["待采购"],
        # - - - - - - - - - -
        validation_alias='status_text',
    )
    is_urgent: int = Field(
        description="是否加急：0 否，1 是",
        examples=[0],
        # - - - - - - - - - -
        default=0,
    )
    purchase_mode: int = Field(
        description="采购方式：0 无，1 组合采，2 单品采，3 委外采 [原字段 'purchase_mark']",
        examples=[0],
        # - - - - - - - - - -
        default=0,
        validation_alias="purchase_mark",
    )
    purchase_mode_desc: str = Field(
        description="采购方式说明 [原字段 'purchase_mark_text']",
        examples=[""],
        # - - - - - - - - - -
        default="",
        validation_alias="purchase_mark_text",
    )
    creator_id: int = Field(
        description="创建人ID [原字段 'creator_uid']",
        examples=[820001],
        # - - - - - - - - - -
        validation_alias='creator_uid',
    )
    creator_name: str = Field(
        description="创建人姓名 [原字段 'creator_real_name']",
        examples=["示例员工01"],
        # - - - - - - - - - -
        validation_alias='creator_real_name',
    )
    purchase_staff_id: int = Field(
        description="采购跟进人员ID [原字段 'cg_uid']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias='cg_uid',
    )
    purchase_staff_name: str = Field(
        description="采购跟进人员姓名 [原字段 'cg_opt_username']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias='cg_opt_username',
    )
    responsible_staff_ids: list[int] = Field(
        description="采购计划负责人 ID 列表 [原字段 'perm_uid']",
        examples=[[]],
        # - - - - - - - - - -
        default_factory=list,
        validation_alias='perm_uid',
    )
    responsible_staff_names: dict[str, str] = Field(
        description="采购计划负责人姓名，以负责人 ID 为键 [原字段 'perm_username']",
        examples=[{}],
        # - - - - - - - - - -
        default_factory=dict,
        validation_alias="perm_username",
    )
    audit_staff_ids: list[int] = Field(
        description="审计人员ID列表 [原字段 'audit_uids']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias='audit_uids',
    )
    create_time: str = Field(
        description="采购计划创建时间 (北京时间)",
        examples=["2026-11-26 20:40:48"],
    )
    update_time: str = Field(
        description="采购计划更新时间 (北京时间)",
        examples=["2026-11-26 20:40:48"],
    )
    custom_fields: list[dict[str, object]] = Field(
        description="采购计划表头自定义字段",
        examples=[[]],
        # - - - - - - - - - -
        default_factory=list,
    )

    @model_validator(mode="before")
    @classmethod
    def _accept_empty_staff_names(cls, value: object) -> object:
        """保留负责人姓名映射，兼容旧的空数组。"""
        if isinstance(value, dict) and value.get("perm_username") == []:
            return {**value, "perm_username": {}}
        return value


class PurchasePlans(ResponseV1):
    """采购计划列表"""

    data: list[PurchasePlan] = Field(
        description="本页采购计划明细。",
        examples=[[{
            "plan_id": 810002,
            "plan_number": "PP991126002",
            "plan_batch_number": "PPG991126002",
            "sid": 0,
            "seller_name": "",
            "country": "",
            "mskus": [],
            "lsku_id": 800001,
            "lsku": "SDK-DEMO-PLAN-SKU",
            "fnsku": "",
            "spu": "",
            "spu_name": "",
            "spu_attributes": [],
            "product_name": "SDK-DEMO-PLAN-SKU",
            "is_bundled": 0,
            "is_auxiliary_material": 0,
            "image_url": "",
            "product_note": "SDK-TEST-PURCHASE-PLAN-ITEM-B1",
            "purchase_qty": 2,
            "box_unit_count": 0,
            "supplier_id": 0,
            "supplier_name": "",
            "warehouse_id": 0,
            "warehouse_name": "",
            "purchasing_entity_id": 830001,
            "purchasing_entity_name": "示例采购方01",
            "expect_arrive_date": "2026-12-06",
            "purchase_note": "SDK-TEST-PURCHASE-PLAN-B",
            "purchase_files": [],
            "has_process_plan": 0,
            "status": 2,
            "status_desc": "待采购",
            "is_urgent": 0,
            "purchase_mode": 0,
            "purchase_mode_desc": "",
            "creator_id": 820001,
            "creator_name": "示例员工01",
            "purchase_staff_id": 0,
            "purchase_staff_name": "",
            "responsible_staff_ids": [],
            "responsible_staff_names": {},
            "audit_staff_ids": [],
            "create_time": "2026-11-26 20:40:48",
            "update_time": "2026-11-26 20:40:48",
            "custom_fields": [],
        }]],
    )
    response_time: str | None = Field(
        description="领星返回的响应时间",
        examples=["2001-05-07 05:14:42"],
        # - - - - - - - - - -
        default=None,
        validation_alias=AliasChoices("response_time", "responseTime"),
    )



# . Create Purchase Plan -------------------------------------------------------------------------------------------------------
class CreatedPurchasePlan(BaseModel):
    """新建采购计划后返回的计划批次号及单号。"""

    plan_batch_number: str = Field(
        description="采购计划批次号 [原字段 'ppg_sn']",
        examples=["PPG991126001"],
        # - - - - - - - - - -
        validation_alias="ppg_sn",
    )
    plan_numbers: list[str] = Field(
        description="本批创建的采购计划单号列表 [原字段 'plan_sn']",
        examples=[["PP991126001"]],
        # - - - - - - - - - -
        validation_alias="plan_sn",
    )


class CreatePurchasePlanResult(ResponseResult):
    """创建采购计划的回执。"""

    data: CreatedPurchasePlan = Field(
        description="新建采购计划的批次号和单号。",
        examples=[{"plan_batch_number": "PPG991126001", "plan_numbers": ["PP991126001"]}],
    )
