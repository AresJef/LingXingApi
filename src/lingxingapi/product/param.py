# -*- coding: utf-8 -*-
from __future__ import annotations

from decimal import Decimal
from typing import Optional, Self
from pydantic import (
    Field,
    FieldSerializationInfo,
    SerializerFunctionWrapHandler,
    ValidationInfo,
    field_serializer,
    field_validator,
    model_validator,
)
from lingxingapi import utils
from lingxingapi.base.param import Parameter, PageOffsetAndLength
from lingxingapi.fields import (
    NonEmptyStr,
    CurrencyCode,
    NonNegativeInt,
    NonNegativeFloat,
)


# 产品 --------------------------------------------------------------------------------------------------------------------------
# . Products -------------------------------------------------------------------------------------------------------------------
class Products(PageOffsetAndLength):
    """产品列表查询参数"""

    lskus: Optional[list[object]] = Field(
        description="领星本地 SKU，可传单个字符串或字符串列表；逐项去除首尾空白，保留顺序和重复，逗号字符串不拆分；空列表不筛选 [原参数 'sku_list']",
        examples=[["LOCAL0001"]],
        # - - - - - - - - - -
        default=None,
        alias="sku_list",
    )
    sku_identifiers: Optional[list[object]] = Field(
        description="领星本地 SKU 识别码，可传单个字符串或字符串列表；保留字符串空白、顺序和重复，逗号字符串不拆分，空列表不接受 [原参数 'sku_identifier_list']",
        examples=[["S/N1234567890"]],
        # - - - - - - - - - -
        default=None,
        alias="sku_identifier_list",
    )
    update_start_time: Optional[int] = Field(
        description="产品更新开始时间，包含边界；支持整数秒或日期时间输入。数字字符串按日期文本解析，当前转换不按输入时区偏移换算 [原参数 'update_time_start']",
        examples=[1700000000],
        # - - - - - - - - - -
        default=None,
        alias="update_time_start",
    )
    update_end_time: Optional[int] = Field(
        description="产品更新结束时间，不包含边界；支持整数秒或日期时间输入。数字字符串按日期文本解析，当前转换不按输入时区偏移换算 [原参数 'update_time_end']",
        examples=[1700000000],
        # - - - - - - - - - -
        default=None,
        alias="update_time_end",
    )
    create_start_time: Optional[int] = Field(
        description="产品创建开始时间，包含边界；支持整数秒或日期时间输入。数字字符串按日期文本解析，当前转换不按输入时区偏移换算 [原参数 'create_time_start']",
        examples=[1700000000],
        # - - - - - - - - - -
        default=None,
        alias="create_time_start",
    )
    create_end_time: Optional[int] = Field(
        description="产品创建结束时间，不包含边界；支持整数秒或日期时间输入。数字字符串按日期文本解析，当前转换不按输入时区偏移换算 [原参数 'create_time_end']",
        examples=[1700000000],
        # - - - - - - - - - -
        default=None,
        alias="create_time_end",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("lskus", mode="before")
    @classmethod
    def _validate_lskus(cls, v: object) -> list[str] | None:
        if v is None:
            return None
        return utils.validate_array_of_non_empty_str(v, "领星本地SKU lskus")

    @field_validator("sku_identifiers", mode="before")
    @classmethod
    def _validate_sku_identifiers(cls, v: object) -> list[str] | None:
        if v is None:
            return None
        return utils.validate_array_of_str(v, "领星SKU识别码 sku_identifiers")

    @field_validator(
        "update_start_time",
        "update_end_time",
        "create_start_time",
        "create_end_time",
        mode="before",
    )
    @classmethod
    def _validate_time(cls, v: object, info: ValidationInfo) -> int | None:
        if v is None:
            return None
        dt = utils.validate_datetime(v, False, "产品时间 %s" % info.field_name)
        return int(dt.toseconds())


# . Enable / Disable Products --------------------------------------------------------------------------------------------------
class EnableDisableProducts(Parameter):
    """批量启用/禁用产品参数"""

    lsku_ids: list = Field(
        description="至少一个领星本地产品 ID，来自 Product.lsku_id [原参数 'product_ids']",
        examples=[[870001]],
        # - - - - - - - - - -
        alias="product_ids",
    )
    status: str = Field(
        description="产品启用状态操作；发送 Enable 启用或 Disable 禁用 [原参数 'batch_status']",
        examples=["Enable"],
        # - - - - - - - - - -
        alias="batch_status",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("status", mode="before")
    @classmethod
    def _validate_status(cls, v: str) -> str:
        if v in (1, "Enable", "1"):
            return "Enable"
        if v in (0, "Disable", "0"):
            return "Disable"
        raise ValueError("产品起停用 status 必须为 (0/Disable) 或 (1/Enable)")

    @field_validator("lsku_ids", mode="before")
    @classmethod
    def _validate_lsku_ids(cls, v: object) -> list[int]:
        return utils.validate_array_of_unsigned_int(v, "领星本地产品ID lsku_ids")


# . Product Details ------------------------------------------------------------------------------------------------------------
class ProductDetails(Parameter):
    """产品详情查询参数"""

    lsku_ids: Optional[list] = Field(
        description="领星本地产品 ID，可传单个 ID 或列表；接口最多接受 100 项 [原参数 'productIds']",
        examples=[[10001]],
        # - - - - - - - - - -
        default=None,
        alias="productIds",
    )
    lskus: Optional[list] = Field(
        description="领星本地 SKU，可传单个 SKU 或列表；接口最多接受 100 项 [原参数 'skus']",
        examples=[["LOCAL0001"]],
        # - - - - - - - - - -
        default=None,
        alias="skus",
    )
    sku_identifiers: Optional[list[object]] = Field(
        description="本地 SKU 识别码，可传单个识别码或列表；接口最多接受 100 项；空字符串用于匹配空识别码。",
        examples=[["示例"]],
        # - - - - - - - - - -
        default=None,
        alias="sku_identifiers",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("lsku_ids", mode="before")
    @classmethod
    def _validate_lsku_ids(cls, v) -> list[int] | None:
        if v is None:
            return None
        return utils.validate_array_of_unsigned_int(v, "领星本地产品ID lsku_ids")

    @field_validator("lskus", mode="before")
    @classmethod
    def _validate_lskus(cls, v) -> list[str] | None:
        if v is None:
            return None
        return utils.validate_array_of_non_empty_str(v, "领星本地SKU lskus")

    @field_validator("sku_identifiers", mode="before")
    @classmethod
    def _validate_sku_identifiers(cls, v) -> list[str] | None:
        if v is None:
            return None
        return utils.validate_array_of_str(v, "领星SKU识别码 sku_identifiers")


# . Edit Product ---------------------------------------------------------------------------------------------------------------
class EditProductImage(Parameter):
    """编辑本地产品图片的参数。"""

    image_url: NonEmptyStr = Field(
        description="图片链接 [原参数 'pic_url']",
        examples=["https://example.test/bundle-image-01.jpg"],
        # - - - - - - - - - -
        alias="pic_url",
    )
    is_primary: NonNegativeInt = Field(
        description="是否主图：0 否，1 是",
        examples=[1],
    )


class EditProductComboItem(Parameter):
    """编辑产品捆绑参数"""

    lsku: NonEmptyStr = Field(
        description="领星本地子产品SKU [原参数 'sku']",
        examples=["LOCAL0079"],
        # - - - - - - - - - -
        alias="sku",
    )
    product_qty: NonNegativeInt = Field(
        description="子产品数量 [原参数 'quantity']",
        examples=[1],
        # - - - - - - - - - -
        alias="quantity",
    )


class EditProductQuotePriceTier(Parameter):
    """编辑产品报价的数量阶梯参数。"""

    moq: int = Field(
        description="阶梯报价的最小订购量，至少为 1",
        examples=[1],
        # - - - - - - - - - -
        gt=0,
    )
    price_with_tax: NonNegativeFloat = Field(
        description="该阶梯的含税单价",
        examples=[1.23],
    )


class EditProductQuotePricing(Parameter):
    """编辑产品的单币种报价参数。"""

    currency_code: CurrencyCode = Field(
        description="报价币种代码，支持 CNY 和 USD [原参数 'currency']",
        examples=["CNY"],
        # - - - - - - - - - -
        alias="currency",
    )
    is_tax_inclusive: NonNegativeInt = Field(
        description="报价是否含税：0 否，1 是 [原参数 'is_tax']",
        examples=[1],
        # - - - - - - - - - -
        alias="is_tax",
    )
    tax_rate: NonNegativeFloat = Field(
        description="报价税率，以百分数填写，例如 5.12 表示 5.12%；省略发送 0",
        examples=[5.12],
        # - - - - - - - - - -
        default=0,
    )
    price_tiers: list = Field(
        description="该币种的阶梯报价列表 [原参数 'step_prices']",
        examples=[[{"moq": 1, "price_with_tax": 1.23}]],
        # - - - - - - - - - -
        alias="step_prices",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("price_tiers", mode="before")
    @classmethod
    def _validate_price_tiers(cls, v) -> list[dict]:
        if not isinstance(v, (list, tuple)):
            return [EditProductQuotePriceTier.model_validate_params(v)]
        else:
            return [EditProductQuotePriceTier.model_validate_params(i) for i in v]


class EditProductSupplierQuote(Parameter):
    """编辑产品时的供应商报价参数。"""

    supplier_id: NonNegativeInt = Field(
        description="领星 ERP 供应商 ID [原参数 'erp_supplier_id']",
        examples=[8701],
        # - - - - - - - - - -
        alias="erp_supplier_id",
    )
    is_primary: NonNegativeInt = Field(
        description="是否为首选供应商：0 否，1 是",
        examples=[1],
    )
    product_urls: Optional[list] = Field(
        description="供应商采购链接；没有链接时省略，领星文档上限 20 条 [原参数 'supplier_product_url']",
        examples=[["https://example.test/supplier-product-01"]],
        # - - - - - - - - - -
        default=None,
        alias="supplier_product_url",
    )
    quote_note: Optional[str] = Field(
        description="供应商报价备注 [原参数 'quote_remark']",
        examples=["示例报价备注01"],
        # - - - - - - - - - -
        default=None,
        alias="quote_remark",
    )
    quotes: list = Field(
        description="该供应商的各币种报价列表",
        examples=[
            [
                {
                    "currency_code": "CNY",
                    "is_tax_inclusive": 1,
                    "tax_rate": 5.12,
                    "price_tiers": [{"moq": 1, "price_with_tax": 1.23}],
                },
            ],
        ],
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("product_urls", mode="before")
    @classmethod
    def _validate_product_urls(cls, v) -> list[str] | None:
        if v is None:
            return None
        return utils.validate_array_of_str(v, "供应商产品链接 product_urls")

    @field_validator("quotes", mode="before")
    @classmethod
    def _validate_quotes(cls, v) -> list[dict]:
        if not isinstance(v, (list, tuple)):
            return [EditProductQuotePricing.model_validate_params(v)]
        else:
            return [EditProductQuotePricing.model_validate_params(i) for i in v]


class EditCustomsDeclaration(Parameter):
    """编辑产品报关申报参数"""

    name_cn: Optional[str] = Field(
        description="报关申报品名 （出口国） [原参数 'customs_export_name']",
        examples=["棉布袋"],
        # - - - - - - - - - -
        default=None,
        alias="customs_export_name",
    )
    name_en: Optional[str] = Field(
        description="报关申报品名 （进口国） [原参数 'customs_import_name']",
        examples=["Cotton pouch"],
        # - - - - - - - - - -
        default=None,
        alias="customs_import_name",
    )
    declared_unit: Optional[str] = Field(
        description="报关申报产品单位 [原参数 'customs_declaration_unit']",
        examples=["个"],
        # - - - - - - - - - -
        default=None,
        alias="customs_declaration_unit",
    )
    declared_unit_price: Optional[NonNegativeFloat] = Field(
        description="报关申报单价 （进口国） [原参数 'customs_import_price']",
        examples=[2.5],
        # - - - - - - - - - -
        default=None,
        alias="customs_import_price",
    )
    currency_code: Optional[str] = Field(
        description="报关申报单价货币代码 （进口国） [原参数 'customs_import_price_currency']",
        examples=["USD"],
        # - - - - - - - - - -
        default=None,
        alias="customs_import_price_currency",
    )
    specification: Optional[str] = Field(
        description="报关申报产品规格 [原参数 'customs_declaration_spec']",
        examples=["18 × 12 cm"],
        # - - - - - - - - - -
        default=None,
        alias="customs_declaration_spec",
    )
    country_of_origin: Optional[str] = Field(
        description="报关申报产品原产地 [原参数 'customs_declaration_origin_produce']",
        examples=["中国"],
        # - - - - - - - - - -
        default=None,
        alias="customs_declaration_origin_produce",
    )
    source_from_inland: Optional[str] = Field(
        description="报关申报内陆来源 [原参数 'customs_declaration_inlands_source']",
        examples=["广东"],
        # - - - - - - - - - -
        default=None,
        alias="customs_declaration_inlands_source",
    )
    exemption: Optional[str] = Field(
        description="报关申报免税 [原参数 'customs_declaration_exempt']",
        examples=["照章征税"],
        # - - - - - - - - - -
        default=None,
        alias="customs_declaration_exempt",
    )


class EditCustomsClearance(Parameter):
    """编辑产品报关清关参数"""

    material_cn: Optional[str] = Field(
        description="清关产品材质 [原参数 'customs_clearance_material']",
        examples=["棉"],
        # - - - - - - - - - -
        default=None,
        alias="customs_clearance_material",
    )
    usage_cn: Optional[str] = Field(
        description="清关产品用途 [原参数 'customs_clearance_usage']",
        examples=["日常收纳"],
        # - - - - - - - - - -
        default=None,
        alias="customs_clearance_usage",
    )
    internal_code: Optional[str] = Field(
        description="清关内部编码 [原参数 'customs_clearance_internal_code']",
        examples=["DEMO-01"],
        # - - - - - - - - - -
        default=None,
        alias="customs_clearance_internal_code",
    )
    export_preference_status: Optional[NonNegativeInt] = Field(
        description="清关是否享受优惠 （0: 未设置, 1: 不享惠, 2: 享惠, 3: 不确定） [原参数 'customs_clearance_preferential']",
        examples=[1],
        # - - - - - - - - - -
        default=None,
        alias="customs_clearance_preferential",
    )
    brand_type: Optional[NonNegativeInt] = Field(
        description="清关品牌类型 （0: 未设置, 1: 无品牌, 2: 境内品牌[自主], 3: 境内品牌[收购], 4: 境外品牌[贴牌], 5: 境外品牌[其他]） [原参数 'customs_clearance_brand_type']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias="customs_clearance_brand_type",
    )
    model: Optional[str] = Field(
        description="清关产品型号 [原参数 'customs_clearance_product_pattern']",
        examples=["DEMO-01"],
        # - - - - - - - - - -
        default=None,
        alias="customs_clearance_product_pattern",
    )
    image_url: Optional[str] = Field(
        description="清关产品图片链接 [原参数 'customs_clearance_pic_url']",
        examples=["https://example.test/product-image-01.jpg"],
        # - - - - - - - - - -
        default=None,
        alias="customs_clearance_pic_url",
    )
    allocation_note: Optional[str] = Field(
        description="配货备注 [原参数 'allocation_remark']",
        examples=["单独装箱"],
        # - - - - - - - - - -
        default=None,
        alias="allocation_remark",
    )
    weaving_method: Optional[NonNegativeInt] = Field(
        description="织造类型 （0: 未设置, 1: 针织, 2: 梭织） [原参数 'weaving_mode']",
        examples=[1],
        # - - - - - - - - - -
        default=None,
        alias="weaving_mode",
    )


class EditLocalProductSupplierQuote(EditProductSupplierQuote):
    """普通产品编辑所用的供应商报价。"""

    supplier_id: NonNegativeInt | None = Field(
        description="领星 ERP 供应商 ID；领星文档要求与外部供应商 ID 至少提供一项 [原参数 'erp_supplier_id']",
        examples=[8701],
        # - - - - - - - - - -
        default=None,
        alias="erp_supplier_id",
    )

    external_supplier_id: NonNegativeInt | None = Field(
        description="已建立映射的客户系统供应商 ID；与领星 ERP 供应商 ID 属于不同编号体系 [原参数 'supplier_id']",
        examples=[9701],
        # - - - - - - - - - -
        default=None,
        serialization_alias="supplier_id",
    )
    quote_lead_time: NonNegativeInt | None = Field(
        description="该供应商报价的交期 [原参数 'quote_cg_delivery']",
        examples=[9],
        # - - - - - - - - - -
        default=None,
        alias="quote_cg_delivery",
    )


class EditProductCustomsDeclaration(EditCustomsDeclaration):
    """普通产品编辑支持的报关字段。"""

    hs_code: str | None = Field(
        description="报关 HS 编码 [原参数 'customs_declaration_hs_code']",
        examples=["4202920000"],
        # - - - - - - - - - -
        default=None,
        alias="customs_declaration_hs_code",
    )
    other_declared_elements: str | None = Field(
        description="其他申报要素 [原参数 'other_declare_element']",
        examples=["非品牌"],
        # - - - - - - - - - -
        default=None,
        alias="other_declare_element",
    )
    production_or_sales_entity_name: str | None = Field(
        description="生产销售企业名称 [原参数 'production_and_sales_enterprise_name']",
        examples=["示例纺织有限公司"],
        # - - - - - - - - - -
        default=None,
        alias="production_and_sales_enterprise_name",
    )
    production_or_sales_entity_code: str | None = Field(
        description="生产销售企业代码 [原参数 'production_and_sales_enterprise_code']",
        examples=["91440300MA5F000001"],
        # - - - - - - - - - -
        default=None,
        alias="production_and_sales_enterprise_code",
    )
    first_legal_unit: str | None = Field(
        description="第一法定单位 [原参数 'customs_declaration_first_unit']",
        examples=["个"],
        # - - - - - - - - - -
        default=None,
        alias="customs_declaration_first_unit",
    )
    first_legal_unit_rate: int | float | None = Field(
        description="第一法定单位转换率；编辑省略保留，不能用 0 清空 [原参数 'customs_declaration_first_unit_rate']",
        examples=[0.76],
        # - - - - - - - - - -
        default=None,
        alias="customs_declaration_first_unit_rate",
    )
    second_legal_unit: str | None = Field(
        description="第二法定单位 [原参数 'customs_declaration_second_unit']",
        examples=["套"],
        # - - - - - - - - - -
        default=None,
        alias="customs_declaration_second_unit",
    )
    second_legal_unit_rate: int | float | None = Field(
        description="第二法定单位转换率；编辑省略保留 [原参数 'customs_declaration_second_unit_rate']",
        examples=[0.69],
        # - - - - - - - - - -
        default=None,
        alias="customs_declaration_second_unit_rate",
    )
    extra_quarantine_code: str | None = Field(
        description="附加检疫码 [原参数 'customs_declaration_extra_quarantine_code']",
        examples=["001"],
        # - - - - - - - - - -
        default=None,
        alias="customs_declaration_extra_quarantine_code",
    )


class EditProductCustomsClearance(EditCustomsClearance):
    """普通产品编辑支持的清关字段。"""

    material_en: str | None = Field(
        description="申报用英文材质 [原参数 'customs_clearance_en_material']",
        examples=["Cotton"],
        # - - - - - - - - - -
        default=None,
        alias="customs_clearance_en_material",
    )
    usage_en: str | None = Field(
        description="申报用英文用途 [原参数 'customs_clearance_en_usage']",
        examples=["Storage"],
        # - - - - - - - - - -
        default=None,
        alias="customs_clearance_en_usage",
    )
    unit_price: int | float | None = Field(
        description="默认清关单价 [原参数 'customs_clearance_price']",
        examples=[0.0],
        # - - - - - - - - - -
        default=None,
        alias="customs_clearance_price",
    )
    currency_code: str | None = Field(
        description="默认清关单价的币种代码 [原参数 'customs_clearance_price_currency']",
        examples=["CNY"],
        # - - - - - - - - - -
        default=None,
        alias="customs_clearance_price_currency",
    )
    hs_code: str | None = Field(
        description="默认清关 HS 编码 [原参数 'customs_clearance_hs_code']",
        examples=["4202920000"],
        # - - - - - - - - - -
        default=None,
        alias="customs_clearance_hs_code",
    )
    tax_rate: str | int | float | None = Field(
        description="默认清关税率 [原参数 'customs_clearance_tax_rate']",
        examples=[0.0],
        # - - - - - - - - - -
        default=None,
        alias="customs_clearance_tax_rate",
    )
    note: str | None = Field(
        description="默认清关备注 [原参数 'customs_clearance_remark']",
        examples=["单独申报"],
        # - - - - - - - - - -
        default=None,
        alias="customs_clearance_remark",
    )


class EditProductQcItem(Parameter):
    """新增或编辑自定义质检项。"""

    item_id: str | int | None = Field(
        description="已有质检项 ID；新增时可省略或传空字符串 [原参数 'pqti_id']",
        examples=[210742283790577665],
        # - - - - - - - - - -
        default=None,
        alias="pqti_id",
    )
    item_name: str = Field(
        description="质检项名称 [原参数 'qc_item']",
        examples=["外观"],
        # - - - - - - - - - -
        alias="qc_item",
    )
    sort: int | None = Field(
        description="质检项排序值",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    content: list[str] = Field(
        description="质检内容字符串列表，可包含 HTML [原参数 'qc_content']",
        examples=[['无破损']],
        # - - - - - - - - - -
        alias="qc_content",
    )


class EditProductQcTemplate(Parameter):
    """普通商品的自定义质检模板请求。"""

    items: list[EditProductQcItem] | None = Field(
        description="自定义质检项的完整列表；编辑时遗漏的旧项会被移除 [原参数 'template_item']",
        examples=[[{"item_name": "外观", "content": ["无明显划痕"]}]],
        # - - - - - - - - - -
        default=None,
        alias="template_item",
    )


class EditProductQcStandard(Parameter):
    """普通商品的新质检标准更新参数。"""

    qc_method: int | None = Field(
        description="质检方式：1 抽检，2 全检，3 免检；编辑时省略保留",
        examples=[1],
        # - - - - - - - - - -
        default=None,
    )
    system_template_id: str | int | None = Field(
        description="已有系统质检模板 ID [原参数 'pqt_id']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias="pqt_id",
    )
    custom_template: EditProductQcTemplate | None = Field(
        description="该商品自定义质检模板；读取可能保留服务端空白占位项 [原参数 'custom_qc_template']",
        examples=[{"items": [{"item_name": "外观", "content": ["无明显划痕"]}]}],
        # - - - - - - - - - -
        default=None,
        alias="custom_qc_template",
    )


class EditProductCountryLogistics(Parameter):
    """普通商品在指定国家或地区的物流与清关参数。"""

    purchase_transport_costs: str | int | float | None = Field(
        description="默认含税头程费用 [原参数 'cg_transport_costs']",
        examples=[0.0],
        # - - - - - - - - - -
        default=None,
        alias="cg_transport_costs",
    )
    purchase_transport_currency_code: str | None = Field(
        description="默认头程费用的币种代码 [原参数 'currency']",
        examples=["CNY"],
        # - - - - - - - - - -
        default=None,
        alias="currency",
    )
    clearance_price: str | int | float | None = Field(
        description="指定国家或地区的清关价格",
        examples=[0.0],
        # - - - - - - - - - -
        default=None,
    )
    clearance_currency_code: str | None = Field(
        description="清关价格的币种代码 [原参数 'clearance_price_currency']",
        examples=["CNY"],
        # - - - - - - - - - -
        default=None,
        alias="clearance_price_currency",
    )
    customs_import_hs_code: str | None = Field(
        description="进口地使用的 HS 编码 [原参数 'bg_import_hs_code']",
        examples=["420292"],
        # - - - - - - - - - -
        default=None,
        alias="bg_import_hs_code",
    )
    customs_import_tax_rate: str | int | float | None = Field(
        description="进口地使用的税率 [原参数 'bg_tax_rate']",
        examples=[0.0],
        # - - - - - - - - - -
        default=None,
        alias="bg_tax_rate",
    )
    clearance_note: str | None = Field(
        description="指定国家或地区的清关备注 [原参数 'clearance_remark']",
        examples=["单独申报"],
        # - - - - - - - - - -
        default=None,
        alias="clearance_remark",
    )


class EditProductAuxiliaryRelation(Parameter):
    """普通产品与辅料的配比关系。"""

    aux_sku: NonEmptyStr = Field(
        description="已存在辅料的领星本地 SKU",
        examples=["AUX-DEMO000139"],
    )
    aux_ratio_qty: int | None = Field(
        description="配比中的辅料数量 [原参数 'aux_qty']",
        examples=[2],
        # - - - - - - - - - -
        default=None,
        alias="aux_qty",
    )
    sku_ratio_qty: int | None = Field(
        description="配比中的产品数量 [原参数 'sku_qty']",
        examples=[1],
        # - - - - - - - - - -
        default=None,
        alias="sku_qty",
    )


class EditProductAdditionalBoxSpec(Parameter):
    """非默认箱规。"""

    spec_name: NonEmptyStr = Field(
        description="额外箱规名称 [原参数 'spec_title']",
        examples=["示例箱规"],
        # - - - - - - - - - -
        alias="spec_title",
    )
    product_gross_weight: str | int | float | None = Field(
        description="单品毛重（克） [原参数 'cg_product_gross_weight']",
        examples=[130.7],
        # - - - - - - - - - -
        default=None,
        alias="cg_product_gross_weight",
    )
    package_length: str | int | float | None = Field(
        description="包装长度（厘米） [原参数 'cg_package_length']",
        examples=[12.1],
        # - - - - - - - - - -
        default=None,
        alias="cg_package_length",
    )
    package_width: str | int | float | None = Field(
        description="包装宽度（厘米） [原参数 'cg_package_width']",
        examples=[10.2],
        # - - - - - - - - - -
        default=None,
        alias="cg_package_width",
    )
    package_height: str | int | float | None = Field(
        description="包装高度（厘米） [原参数 'cg_package_height']",
        examples=[9.3],
        # - - - - - - - - - -
        default=None,
        alias="cg_package_height",
    )
    box_weight: str | int | float | None = Field(
        description="单箱重量（千克） [原参数 'cg_box_weight']",
        examples=[1.234],
        # - - - - - - - - - -
        default=None,
        alias="cg_box_weight",
    )
    box_length: str | int | float | None = Field(
        description="外箱长度（厘米） [原参数 'cg_box_length']",
        examples=[22.1],
        # - - - - - - - - - -
        default=None,
        alias="cg_box_length",
    )
    box_width: str | int | float | None = Field(
        description="外箱宽度（厘米） [原参数 'cg_box_width']",
        examples=[20.2],
        # - - - - - - - - - -
        default=None,
        alias="cg_box_width",
    )
    box_height: str | int | float | None = Field(
        description="外箱高度（厘米） [原参数 'cg_box_height']",
        examples=[19.3],
        # - - - - - - - - - -
        default=None,
        alias="cg_box_height",
    )
    box_unit_count: int | None = Field(
        description="单箱产品数量 [原参数 'cg_box_pcs']",
        examples=[6],
        # - - - - - - - - - -
        default=None,
        alias="cg_box_pcs",
    )

    @field_serializer(
        "box_length", "box_width", "box_height", "package_length", "package_width", "package_height",
        "box_weight", "product_gross_weight", when_used="unless-none",
    )
    def _pack_measurement_as_decimal_string(self, value: str | int | float) -> str:
        if isinstance(value, str):
            return value
        return format(Decimal(str(value)), "f")


class EditProductCustomField(Parameter):
    """写入已设置的商品自定义字段值。"""

    field_id: str | int | None = Field(
        description="自定义字段 ID [原参数 'id']",
        examples=[9001],
        # - - - - - - - - - -
        default=None,
        alias="id",
    )
    field_value: str = Field(
        description="自定义字段的待写入值 [原参数 'val']",
        examples=["示例文本"],
        # - - - - - - - - - -
        alias="val",
    )
    character: str | None = Field(
        description="领星自定义字段的 character 参数",
        examples=[None],
        # - - - - - - - - - -
        default=None,
    )


class EditProductSpuAttribute(Parameter):
    """普通商品关联 SPU 时的属性及属性值标识。"""

    attr_id: NonNegativeInt = Field(
        description="产品全局属性 ID [原参数 'pa_id']",
        examples=[20001],
        # - - - - - - - - - -
        alias="pa_id",
    )
    attr_value_id: NonNegativeInt = Field(
        description="产品全局属性值 ID [原参数 'pai_id']",
        examples=["30001"],
        # - - - - - - - - - -
        alias="pai_id",
    )


class EditProduct(Parameter):
    """编辑产品参数"""

    lsku: NonEmptyStr = Field(
        description="领星本地SKU （Product.lsku） [原参数 'sku']",
        examples=["LOCAL0001"],
        # - - - - - - - - - -
        alias="sku",
    )
    product_name: NonEmptyStr = Field(
        description="领星本地产品名称 ",
        examples=["示例商品"],
    )
    sku_identifier: Optional[str] = Field(
        description="领星本地SKU识别码",
        examples=["示例"],
        # - - - - - - - - - -
        default=None,
    )
    spu: str | None = Field(
        description="关联的 SPU 编码；解除关联时传空字符串及空属性列表 [原参数 'api_spu']",
        examples=["SPU-DEMO0001"],
        # - - - - - - - - - -
        default=None,
        alias="api_spu",
    )
    spu_attributes: list[EditProductSpuAttribute] | None = Field(
        description="关联 SPU 下的属性值列表；解除关联时传空列表及空编码 [原参数 'api_spu_attribute']",
        examples=[[{"attr_id": 20001, "attr_value_id": 30001}]],
        # - - - - - - - - - -
        default=None,
        alias="api_spu_attribute",
    )
    combo_items: Optional[list] = Field(
        description="组合产品的子项列表；编辑时可传空列表解除子项关系 [原参数 'group_list']",
        examples=[[{"lsku": "LOCAL0079", "product_qty": 1}]],
        # - - - - - - - - - -
        default=None,
        alias="group_list",
    )
    calculate_combo_purchase_price: Optional[NonNegativeInt] = Field(
        description="组合产品采购价：0 不按子商品计算，1 按各子商品采购价 × 数量加总计算本次采购价 [原参数 'is_related']",
        examples=[1],
        # - - - - - - - - - -
        default=None,
        alias="is_related",
    )
    unit_processing_fee: int | None = Field(
        description="普通组合产品的单位加工费（人民币），可显式传 0；可在领星 ERP 编辑页核对 [原参数 'unit_process_fee']",
        examples=[7],
        # - - - - - - - - - -
        default=None,
        alias="unit_process_fee",
    )
    category_id: Optional[NonNegativeInt] = Field(
        description="领星本地产品分类ID （当ID与名称同时存在时, ID优先）",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    category_name: Optional[str] = Field(
        description="领星本地产品分类名称 [原参数 'category']",
        examples=["示例分类"],
        # - - - - - - - - - -
        default=None,
        alias="category",
    )
    brand_id: Optional[NonNegativeInt] = Field(
        description="领星本地产品品牌ID （当ID与名称同时存在时, ID优先）",
        examples=[10001],
        # - - - - - - - - - -
        default=None,
    )
    brand_name: Optional[str] = Field(
        description="领星本地产品品牌名称 [原参数 'brand']",
        examples=["品牌名称"],
        # - - - - - - - - - -
        default=None,
        alias="brand",
    )
    product_images: Optional[list] = Field(
        description="产品图片列表；编辑时省略则保留，传空列表清空 [原参数 'picture_list']",
        examples=[[{"image_url": "https://example.test/product-image-01.jpg", "is_primary": 1}]],
        # - - - - - - - - - -
        default=None,
        alias="picture_list",
    )
    is_enabled: NonNegativeInt | None = Field(
        description="启用状态：0 停用，1 启用；与销售状态独立 [原参数 'open_status']",
        examples=[1],
        # - - - - - - - - - -
        default=None,
        alias="open_status",
    )
    status: Optional[NonNegativeInt] = Field(
        description="产品销售状态：0 停售，1 在售，2 开发中，3 清仓；新增时领星默认 1",
        examples=[1],
        # - - - - - - - - - -
        default=None,
    )
    product_model: Optional[str] = Field(
        description="产品型号；编辑时传空字符串可清除 [原参数 'model']",
        examples=["示例型号0031"],
        # - - - - - - - - - -
        default=None,
        alias="model",
    )
    product_unit: Optional[str] = Field(
        description="产品单位；编辑时传空字符串可清除 [原参数 'unit']",
        examples=["个"],
        # - - - - - - - - - -
        default=None,
        alias="unit",
    )
    product_description: Optional[str] = Field(
        description="产品描述；编辑时传空字符串可清除 [原参数 'description']",
        examples=["棉布收纳袋"],
        # - - - - - - - - - -
        default=None,
        alias="description",
    )
    product_special_attrs: Optional[list] = Field(
        description="产品特殊属性 ID 列表（1 含电、2 纯电、3 液体、4 粉末、5 膏体、6 带磁）；编辑时传空列表可清除 [原参数 'special_attr']",
        examples=[[1]],
        # - - - - - - - - - -
        default=None,
        alias="special_attr",
    )
    product_material: Optional[str] = Field(
        description="采购产品材质 [原参数 'cg_product_material']",
        examples=["棉"],
        # - - - - - - - - - -
        default=None,
        alias="cg_product_material",
    )
    product_gross_weight: Optional[NonNegativeFloat] = Field(
        description="采购产品总重 （单位: G） [原参数 'cg_product_gross_weight']",
        examples=[1.0],
        # - - - - - - - - - -
        default=None,
        alias="cg_product_gross_weight",
    )
    product_net_weight: Optional[NonNegativeFloat] = Field(
        description="采购产品净重 （单位: G） [原参数 'cg_product_net_weight']",
        examples=[1.0],
        # - - - - - - - - - -
        default=None,
        alias="cg_product_net_weight",
    )
    product_length: Optional[NonNegativeFloat] = Field(
        description="采购产品长度 （单位: cm） [原参数 'cg_product_length']",
        examples=[1.0],
        # - - - - - - - - - -
        default=None,
        alias="cg_product_length",
    )
    product_width: Optional[NonNegativeFloat] = Field(
        description="采购产品宽度 （单位: cm） [原参数 'cg_product_width']",
        examples=[1.0],
        # - - - - - - - - - -
        default=None,
        alias="cg_product_width",
    )
    product_height: Optional[NonNegativeFloat] = Field(
        description="采购产品高度 （单位: cm） [原参数 'cg_product_height']",
        examples=[1.0],
        # - - - - - - - - - -
        default=None,
        alias="cg_product_height",
    )
    package_length: Optional[NonNegativeFloat] = Field(
        description="采购包装长度 （单位: cm） [原参数 'cg_package_length']",
        examples=[1.0],
        # - - - - - - - - - -
        default=None,
        alias="cg_package_length",
    )
    package_width: Optional[NonNegativeFloat] = Field(
        description="采购包装宽度 （单位: cm） [原参数 'cg_package_width']",
        examples=[1.0],
        # - - - - - - - - - -
        default=None,
        alias="cg_package_width",
    )
    package_height: Optional[NonNegativeFloat] = Field(
        description="采购包装高度 （单位: cm） [原参数 'cg_package_height']",
        examples=[1.0],
        # - - - - - - - - - -
        default=None,
        alias="cg_package_height",
    )
    box_weight: Optional[NonNegativeFloat] = Field(
        description="采购外箱重量 （单位: KG） [原参数 'cg_box_weight']",
        examples=[1.0],
        # - - - - - - - - - -
        default=None,
        alias="cg_box_weight",
    )
    box_length: Optional[NonNegativeFloat] = Field(
        description="采购外箱长度 （单位: cm） [原参数 'cg_box_length']",
        examples=[1.0],
        # - - - - - - - - - -
        default=None,
        alias="cg_box_length",
    )
    box_width: Optional[NonNegativeFloat] = Field(
        description="采购外箱宽度 （单位: cm） [原参数 'cg_box_width']",
        examples=[1.0],
        # - - - - - - - - - -
        default=None,
        alias="cg_box_width",
    )
    box_height: Optional[NonNegativeFloat] = Field(
        description="采购外箱高度 （单位: cm） [原参数 'cg_box_height']",
        examples=[1.0],
        # - - - - - - - - - -
        default=None,
        alias="cg_box_height",
    )
    box_unit_count: Optional[NonNegativeInt] = Field(
        description="每个外箱可装入的商品件数 [原参数 'cg_box_pcs']",
        examples=[1],
        # - - - - - - - - - -
        default=None,
        alias="cg_box_pcs",
    )
    additional_box_specs: list[EditProductAdditionalBoxSpec] | None = Field(
        description="采购的额外箱规，不含默认箱规；不要依赖空列表移除已有箱规 [原参数 'spec_pack_list']",
        examples=[
            [
                {
                    "spec_name": "示例箱规",
                    "product_gross_weight": 130.7,
                    "package_length": 12.1,
                    "package_width": 10.2,
                    "package_height": 9.3,
                    "box_weight": 1.234,
                    "box_length": 22.1,
                    "box_width": 20.2,
                    "box_height": 19.3,
                    "box_unit_count": 6,
                },
            ],
        ],
        # - - - - - - - - - -
        default=None,
        alias="spec_pack_list",
    )
    creator_id: Optional[NonNegativeInt] = Field(
        description="产品创建人的领星账号 ID；新增时默认使用接口账号，编辑时可指定创建人 [原参数 'product_creator_uid']",
        examples=[12345],
        # - - - - - - - - - -
        default=None,
        alias="product_creator_uid",
    )
    developer_id: Optional[NonNegativeInt] = Field(
        description="产品开发者用户ID （当ID与名称同时存在时, ID优先） [原参数 'product_developer_uid']",
        examples=[10001],
        # - - - - - - - - - -
        default=None,
        alias="product_developer_uid",
    )
    developer_name: Optional[str] = Field(
        description="产品开发者姓名 [原参数 'product_developer']",
        examples=["白小白"],
        # - - - - - - - - - -
        default=None,
        alias="product_developer",
    )
    operator_ids: Optional[list] = Field(
        description="产品负责人ID列表 [原参数 'product_duty_uids']",
        examples=[[12345]],
        # - - - - - - - - - -
        default=None,
        alias="product_duty_uids",
    )
    operator_edit_mode: Optional[NonNegativeInt] = Field(
        description="编辑时 0 按本次提交的负责人列表设置，1 在该列表中追加创建人；领星默认 1 [原参数 'is_append_product_duty']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias="is_append_product_duty",
    )
    purchase_staff_id: Optional[NonNegativeInt] = Field(
        description="产品采购人ID （当ID与名称同时存在时, ID优先） [原参数 'cg_opt_uid']",
        examples=[12345],
        # - - - - - - - - - -
        default=None,
        alias="cg_opt_uid",
    )
    purchase_staff_name: Optional[str] = Field(
        description="产品采购人姓名 [原参数 'cg_opt_username']",
        examples=["黑小黑"],
        # - - - - - - - - - -
        default=None,
        alias="cg_opt_username",
    )
    purchase_price: Optional[NonNegativeFloat] = Field(
        description="采购价格 [原参数 'cg_price']",
        examples=[103.156],
        # - - - - - - - - - -
        default=None,
        alias="cg_price",
    )
    purchase_lead_time: Optional[NonNegativeInt] = Field(
        description="采购交期 （单位: 天） [原参数 'cg_delivery']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias="cg_delivery",
    )
    purchase_note: Optional[str] = Field(
        description="采购备注 [原参数 'purchase_remark']",
        examples=["示例"],
        # - - - - - - - - - -
        default=None,
        alias="purchase_remark",
    )
    supplier_quotes: Optional[list] = Field(
        description="供应商报价列表；编辑时省略则保留，传空列表清空原报价 [原参数 'supplier_quote']",
        examples=[
            [
                {
                    "supplier_id": 8701,
                    "is_primary": 1,
                    "quotes": [
                        {
                            "currency_code": "CNY",
                            "is_tax_inclusive": 1,
                            "tax_rate": 5.12,
                            "price_tiers": [{"moq": 1, "price_with_tax": 1.23}],
                        },
                    ],
                },
            ],
        ],
        # - - - - - - - - - -
        default=None,
        alias="supplier_quote",
    )
    auxiliary_materials: list[EditProductAuxiliaryRelation] | None = Field(
        description="该商品的辅料关系及配比；编辑时传空列表可解除原关联 [原参数 'aux_relation_list']",
        examples=[[{"aux_sku": "AUX-DEMO000139", "aux_ratio_qty": 3, "sku_ratio_qty": 2}]],
        # - - - - - - - - - -
        default=None,
        alias="aux_relation_list",
    )
    declaration_name_cn: Optional[str] = Field(
        description="报关申报品名 （出口国） [原参数 'bg_customs_export_name']",
        examples=["棉布袋"],
        # - - - - - - - - - -
        default=None,
        alias="bg_customs_export_name",
    )
    declaration_name_en: Optional[str] = Field(
        description="报关申报品名 （进口国） [原参数 'bg_customs_import_name']",
        examples=["Cotton pouch"],
        # - - - - - - - - - -
        default=None,
        alias="bg_customs_import_name",
    )
    customs_export_hs_code: Optional[str] = Field(
        description="报关申报HS编码 （出口国） [原参数 'bg_export_hs_code']",
        examples=["4202920000"],
        # - - - - - - - - - -
        default=None,
        alias="bg_export_hs_code",
    )
    customs_import_price: Optional[NonNegativeFloat] = Field(
        description="报关申报单价 （进口国） [原参数 'bg_customs_import_price']",
        examples=[0.0],
        # - - - - - - - - - -
        default=None,
        alias="bg_customs_import_price",
    )
    customs_import_currency_code: Optional[str] = Field(
        description="报关申报单价货币代码 （进口国） [原参数 'currency']",
        examples=["USD"],
        # - - - - - - - - - -
        default=None,
        alias="currency",
    )
    customs_declaration: Optional[dict] = Field(
        description="报关信息 [原参数 'declaration']",
        examples=[
            {
                "name_cn": "棉布袋",
                "name_en": "Cotton pouch",
                "declared_unit": "个",
                "declared_unit_price": 2.5,
                "currency_code": "USD",
            },
        ],
        # - - - - - - - - - -
        default=None,
        alias="declaration",
    )
    customs_clearance: Optional[dict] = Field(
        description="清关信息 [原参数 'clearance']",
        examples=[{"material_cn": "棉", "usage_cn": "日常收纳", "model": "DEMO-01"}],
        # - - - - - - - - - -
        default=None,
        alias="clearance",
    )
    logistics_by_country: dict[str, EditProductCountryLogistics] | None = Field(
        description="以国家或地区代码分组的物流设置 [原参数 'product_logistics_list']",
        examples=[{"US": {"purchase_transport_costs": 1.23, "purchase_transport_currency_code": "CNY"}}],
        # - - - - - - - - - -
        default=None,
        alias="product_logistics_list",
    )
    qc_standard: EditProductQcStandard | None = Field(
        description="新质检标准；编辑原有质检项时提交完整保留列表 [原参数 'new_qc_standard']",
        examples=[{"qc_method": 1, "custom_template": {"items": [{"item_name": "外观", "content": ["无明显划痕"]}]}}],
        # - - - - - - - - - -
        default=None,
        alias="new_qc_standard",
    )
    custom_fields: list[EditProductCustomField] | None = Field(
        description="待编辑的产品自定义字段及值",
        examples=[[{"field_id": 9001, "field_value": "示例文本"}]],
        # - - - - - - - - - -
        default=None,
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("product_images", mode="before")
    @classmethod
    def _validate_product_images(cls, v) -> list[dict] | None:
        if v is None:
            return None
        elif not isinstance(v, (list, tuple)):
            return [EditProductImage.model_validate_params(v)]
        else:
            return [EditProductImage.model_validate_params(i) for i in v]

    @field_validator("product_special_attrs", "operator_ids", mode="before")
    @classmethod
    def _validate_unsigned_int_array(cls, v, info: ValidationInfo) -> list[int] | None:
        if v is None:
            return None
        if not v:
            return []
        return utils.validate_array_of_unsigned_int(v, info.field_name)

    @field_validator("combo_items", mode="before")
    @classmethod
    def _validate_combo_items(cls, v) -> list[dict] | None:
        if v is None:
            return None
        elif not isinstance(v, (list, tuple)):
            return [EditProductComboItem.model_validate_params(v)]
        else:
            return [EditProductComboItem.model_validate_params(i) for i in v]

    @field_validator("supplier_quotes", mode="before")
    @classmethod
    def _validate_supplier_quotes(cls, v) -> list[dict] | None:
        if v is None:
            return None
        elif not isinstance(v, (list, tuple)):
            return [EditLocalProductSupplierQuote.model_validate_params(v)]
        else:
            return [EditLocalProductSupplierQuote.model_validate_params(i) for i in v]

    @field_validator("customs_declaration", mode="before")
    @classmethod
    def _validate_customs_declaration(cls, v) -> dict | None:
        if v is None:
            return None
        return EditProductCustomsDeclaration.model_validate_params(v)

    @field_validator("customs_clearance", mode="before")
    @classmethod
    def _validate_customs_clearance(cls, v) -> dict | None:
        if v is None:
            return None
        return EditProductCustomsClearance.model_validate_params(v)

    @field_validator("spu", mode="before")
    @classmethod
    def _require_explicit_empty_spu(cls, value: object) -> object:
        if isinstance(value, str) and value and not value.strip():
            raise ValueError("解除 SPU 关联时请显式传空字符串，不要只传空白")
        return value

    @field_serializer("logistics_by_country", mode="wrap", when_used="unless-none")
    def _pack_logistics_country_prefixes(
        self,
        value: dict[str, EditProductCountryLogistics],
        handler: SerializerFunctionWrapHandler,
        info: FieldSerializationInfo,
    ) -> dict[str, object]:
        regions: dict[str, dict[str, object]] = handler(value)
        if not info.by_alias:
            return regions
        return {
            f"{country}_{field}": amount
            for country, detail in regions.items()
            for field, amount in detail.items()
        }

# . SPU Product Detail ---------------------------------------------------------------------------------------------------------
class SpuProductDetail(Parameter):
    """查询 SPU 商品详情的标识参数。"""

    spu_id: Optional[NonNegativeInt] = Field(
        description="领星 SPU ID，来自 SPU 商品列表 [原字段 'ps_id']",
        examples=[10001],
        # - - - - - - - - - -
        default=None,
        alias="ps_id",
    )
    spu: Optional[NonEmptyStr] = Field(
        description="领星 SPU 编码；忽略首尾空白，不接受空字符串或纯空白。",
        examples=["SPU0001"],
        # - - - - - - - - - -
        default=None,
    )

    @model_validator(mode="after")
    def _require_identifier(self) -> Self:
        if self.spu_id is None and self.spu is None:
            raise ValueError("'spu_id' 和 'spu' 参数需要至少传入其中一个")
        return self


# . Edit SPU Product -----------------------------------------------------------------------------------------------------------
class EditSpuProductItemAttribute(Parameter):
    """编辑SPU多属性产品子项属性参数"""

    attr_id: NonNegativeInt = Field(
        description="领星全局属性 ID [原参数 'pa_id']",
        examples=[20001],
        # - - - - - - - - - -
        alias='pa_id',
    )
    attr_value_id: NonNegativeInt = Field(
        description="该属性下的属性值 ID [原参数 'pai_id']",
        examples=[30001],
        # - - - - - - - - - -
        alias='pai_id',
    )


class EditSpuProductItem(Parameter):
    """编辑SPU多属性产品子项参数"""

    lsku: NonEmptyStr = Field(
        description="子产品领星本地 SKU [原参数 'sku']",
        examples=['DEMO-SPU-SKU-01'],
        # - - - - - - - - - -
        alias='sku',
    )
    product_name: Optional[NonEmptyStr] = Field(
        description="子产品名称；创建不存在的子 SKU 时需要",
        examples=['示例子款'],
        # - - - - - - - - - -
        default=None,
    )
    spu_attributes: list = Field(
        description="子产品使用的 SPU 属性及属性值 ID [原参数 'attribute']",
        examples=[[{'attr_id': 20001, 'attr_value_id': 30001}]],
        # - - - - - - - - - -
        alias='attribute',
    )
    images: Optional[list] = Field(
        description="子产品图片及主图标记；新建子 SKU 时可一起设置，编辑已有子 SKU 后请通过详情确认保存结果 [原参数 'picture_list']",
        examples=[[{"image_url": "https://example.test/product-image-01.jpg", "is_primary": 1}]],
        # - - - - - - - - - -
        default=None,
        alias='picture_list',
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("spu_attributes", mode="before")
    @classmethod
    def _validate_attributes(cls, v: object) -> list[dict[str, object]]:
        if not isinstance(v, (list, tuple)):
            return [EditSpuProductItemAttribute.model_validate_params(v)]
        else:
            return [EditSpuProductItemAttribute.model_validate_params(i) for i in v]

    @field_validator("images", mode="before")
    @classmethod
    def _validate_images(cls, v: object) -> list[dict[str, object]] | None:
        if v is None:
            return None
        elif not isinstance(v, (list, tuple)):
            return [EditProductImage.model_validate_params(v)]
        else:
            return [EditProductImage.model_validate_params(i) for i in v]


class EditSpuProductPurchaseInfo(Parameter):
    """编辑SPU多属性产品采购信息参数"""

    purchase_staff_id: Optional[NonNegativeInt] = Field(
        description="领星采购员账号 ID [原参数 'cg_uid']",
        examples=[12345],
        # - - - - - - - - - -
        default=None,
        alias='cg_uid',
    )
    purchase_lead_time: Optional[NonNegativeInt] = Field(
        description="采购交期（天） [原参数 'cg_delivery']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias='cg_delivery',
    )
    purchase_note: Optional[str] = Field(
        description="采购备注 [原参数 'purchase_remark']",
        examples=["分批交货"],
        # - - - - - - - - - -
        default=None,
        alias='purchase_remark',
    )
    product_material: Optional[str] = Field(
        description="采购产品材质 [原参数 'cg_product_material']",
        examples=["棉"],
        # - - - - - - - - - -
        default=None,
        alias='cg_product_material',
    )
    product_gross_weight: Optional[NonNegativeFloat] = Field(
        description="单品毛重（克） [原参数 'cg_product_gross_weight']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias='cg_product_gross_weight',
    )
    product_net_weight: Optional[NonNegativeFloat] = Field(
        description="单品净重（克） [原参数 'cg_product_net_weight']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias='cg_product_net_weight',
    )
    product_length: Optional[NonNegativeFloat] = Field(
        description="单品长（厘米） [原参数 'cg_product_length']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias='cg_product_length',
    )
    product_width: Optional[NonNegativeFloat] = Field(
        description="单品宽（厘米） [原参数 'cg_product_width']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias='cg_product_width',
    )
    product_height: Optional[NonNegativeFloat] = Field(
        description="单品高（厘米） [原参数 'cg_product_height']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias='cg_product_height',
    )
    package_length: Optional[NonNegativeFloat] = Field(
        description="包装长（厘米） [原参数 'cg_package_length']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias='cg_package_length',
    )
    package_width: Optional[NonNegativeFloat] = Field(
        description="包装宽（厘米） [原参数 'cg_package_width']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias='cg_package_width',
    )
    package_height: Optional[NonNegativeFloat] = Field(
        description="包装高（厘米） [原参数 'cg_package_height']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias='cg_package_height',
    )
    box_weight: Optional[NonNegativeFloat] = Field(
        description="单箱重量（千克） [原参数 'cg_box_weight']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias='cg_box_weight',
    )
    box_length: Optional[NonNegativeFloat] = Field(
        description="外箱长（厘米） [原参数 'cg_box_length']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias='cg_box_length',
    )
    box_width: Optional[NonNegativeFloat] = Field(
        description="外箱宽（厘米） [原参数 'cg_box_width']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias='cg_box_width',
    )
    box_height: Optional[NonNegativeFloat] = Field(
        description="外箱高（厘米） [原参数 'cg_box_height']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias='cg_box_height',
    )
    box_unit_count: Optional[NonNegativeInt] = Field(
        description="每个外箱内的产品件数 [原参数 'cg_box_pcs']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias='cg_box_pcs',
    )


class EditSpuProductCustomsBaseInfo(Parameter):
    """编辑SPU多属性产品报关信息参数"""

    special_attr_ids: Optional[list] = Field(
        description="领星产品特殊属性 ID 列表；1 含电、2 纯电、3 液体、4 粉末、5 膏体、6 带磁 [原参数 'special_attr']",
        examples=[[1]],
        # - - - - - - - - - -
        default=None,
        alias='special_attr',
    )
    customs_export_hs_code: Optional[str] = Field(
        description="中国出口报关 HS 编码 [原参数 'bg_export_hs_code']",
        examples=["4202920000"],
        # - - - - - - - - - -
        default=None,
        alias='bg_export_hs_code',
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("special_attr_ids", mode="before")
    @classmethod
    def _validate_special_attr_ids(cls, v: object) -> list[int] | None:
        if v is None:
            return None
        if not v:
            return []
        return utils.validate_array_of_unsigned_int(v, "产品特殊属性 special_attr_ids")


class EditSpuProductCountryLogistics(Parameter):
    """SPU 在指定国家或地区的物流与清关参数。"""

    purchase_transport_costs: str | int | float | None = Field(
        description="默认含税头程费用 [原参数 'cg_transport_costs']",
        examples=[0.0],
        # - - - - - - - - - -
        default=None,
        alias="cg_transport_costs",
    )
    purchase_transport_currency_code: str | None = Field(
        description="默认头程费用的币种代码 [原参数 'currency']",
        examples=["CNY"],
        # - - - - - - - - - -
        default=None,
        alias="currency",
    )
    clearance_price: str | int | float | None = Field(
        description="指定国家或地区的清关价格",
        examples=[0.0],
        # - - - - - - - - - -
        default=None,
    )
    clearance_currency_code: str | None = Field(
        description="清关价格的币种代码 [原参数 'clearance_price_currency']",
        examples=["CNY"],
        # - - - - - - - - - -
        default=None,
        alias="clearance_price_currency",
    )
    customs_import_hs_code: str | None = Field(
        description="进口地使用的 HS 编码 [原参数 'bg_import_hs_code']",
        examples=["420292"],
        # - - - - - - - - - -
        default=None,
        alias="bg_import_hs_code",
    )
    customs_import_tax_rate: str | int | float | None = Field(
        description="进口地使用的税率 [原参数 'bg_tax_rate']",
        examples=[0.0],
        # - - - - - - - - - -
        default=None,
        alias="bg_tax_rate",
    )


class EditSpuProductCustomsInfo(Parameter):
    """编辑SPU多属性产品报关信息参数"""

    base_info: Optional[dict] = Field(
        description="物流与报关基础信息 [原参数 'base']",
        examples=[{"special_attr_ids": [1], "customs_export_hs_code": "4202920000"}],
        # - - - - - - - - - -
        default=None,
        alias='base',
    )
    declaration: Optional[dict] = Field(
        description="报关申报信息",
        examples=[
            {
                "name_cn": "棉布袋",
                "name_en": "Cotton pouch",
                "declared_unit": "个",
                "declared_unit_price": 2.5,
                "currency_code": "USD",
            },
        ],
        # - - - - - - - - - -
        default=None,
    )
    clearance: Optional[dict] = Field(
        description="默认清关信息",
        examples=[{"material_cn": "棉", "usage_cn": "日常收纳", "model": "DEMO-01"}],
        # - - - - - - - - - -
        default=None,
    )

    logistics_by_country: dict[str, EditSpuProductCountryLogistics] | None = Field(
        description="按国家或地区代码填写的物流与清关费用 [原参数 'fee']",
        examples=[{"US": {"purchase_transport_costs": 1.23, "purchase_transport_currency_code": "USD"}}],
        # - - - - - - - - - -
        default=None,
        alias="fee",
    )

    @field_serializer("logistics_by_country", when_used="unless-none")
    def _pack_fee_country_prefixes(
        self,
        value: dict[str, EditSpuProductCountryLogistics],
        info: FieldSerializationInfo,
    ) -> dict[str, object]:
        if not info.by_alias:
            return value
        return {
            f"{country}_{field}": amount
            for country, detail in value.items()
            for field, amount in detail.model_dump_params().items()
        }

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("base_info", mode="before")
    @classmethod
    def _validate_base_info(cls, v: object) -> dict[str, object] | None:
        if v is None:
            return None
        return EditSpuProductCustomsBaseInfo.model_validate_params(v)

    @field_validator("declaration", mode="before")
    @classmethod
    def _validate_declaration(cls, v: object) -> dict[str, object] | None:
        if v is None:
            return None
        return EditCustomsDeclaration.model_validate_params(v)

    @field_validator("clearance", mode="before")
    @classmethod
    def _validate_clearance(cls, v: object) -> dict[str, object] | None:
        if v is None:
            return None
        return EditCustomsClearance.model_validate_params(v)


class EditSpuProductAuxiliaryRelation(Parameter):
    """SPU 与现有领星本地辅料的配比关系。"""

    aux_sku: NonEmptyStr = Field(
        description="已存在辅料的领星本地 SKU",
        examples=["AUX-DEMO000139"],
    )
    aux_ratio_qty: str | int | float = Field(
        description="配比中的辅料份数 [原参数 'aux_qty']",
        examples=["3"],
        # - - - - - - - - - -
        alias="aux_qty",
    )
    sku_ratio_qty: str | int | float = Field(
        description="配比中的主料份数 [原参数 'sku_qty']",
        examples=["2"],
        # - - - - - - - - - -
        alias="sku_qty",
    )

    @field_serializer("sku_ratio_qty", "aux_ratio_qty")
    def _ratio_as_decimal_string(self, value: str | int | float) -> str:
        if isinstance(value, str):
            return value
        return format(Decimal(str(value)), "f")


class EditSpuProductAttributeSkc(Parameter):
    """指定 SPU 的属性 SKC 编码。"""

    attr_id: NonNegativeInt = Field(
        description="领星属性 ID [原参数 'pa_id']",
        examples=[20001],
        # - - - - - - - - - -
        alias="pa_id",
    )
    skc: str = Field(
        description="属性 SKC 编码；新增时领星可按业务规则生成。",
        examples=["SKC-DEMO01"],
    )


class EditSpuProduct(Parameter):
    """编辑SPU多属性产品参数"""

    spu: NonEmptyStr = Field(
        description="领星本地 SPU 编码",
        examples=['DEMO-SPU-01'],
    )
    spu_name: NonEmptyStr = Field(
        description="SPU 名称",
        examples=['示例款式'],
    )
    items: list = Field(
        description="SPU 的子产品及属性组合 [原参数 'sku_list']",
        examples=[[{'lsku': 'DEMO-SPU-SKU-01', 'product_name': '示例子款', 'spu_attributes': [{'attr_id': 20001, 'attr_value_id': 30001}]}]],
        # - - - - - - - - - -
        alias='sku_list',
    )
    apply_to_new_skus: Optional[NonNegativeInt] = Field(
        description="是否将本次 SPU 信息应用至新生成的 SKU：0 否，1 是 [原参数 'use_spu_template']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias='use_spu_template',
    )
    category_id: Optional[NonNegativeInt] = Field(
        description="领星商品分类 ID [原参数 'cid']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias='cid',
    )
    brand_id: Optional[NonNegativeInt] = Field(
        description="领星商品品牌 ID [原参数 'bid']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias='bid',
    )
    status: Optional[NonNegativeInt] = Field(
        description="销售状态：0 停售、1 在售、2 开发中、3 清仓；领星文档默认 1",
        examples=[2],
        # - - - - - - - - - -
        default=None,
    )
    product_model: Optional[str] = Field(
        description="产品型号；编辑时省略可能清空原值，需要保留时请提交原值 [原参数 'model']",
        examples=["DEMO-01"],
        # - - - - - - - - - -
        default=None,
        alias='model',
    )
    product_unit: Optional[str] = Field(
        description="产品单位；编辑时省略可能清空原值，需要保留时请提交原值 [原参数 'unit']",
        examples=["个"],
        # - - - - - - - - - -
        default=None,
        alias='unit',
    )
    product_description: Optional[str] = Field(
        description="产品描述；编辑时省略可能清空原值，需要保留时请提交原值 [原参数 'description']",
        examples=["棉布收纳袋"],
        # - - - - - - - - - -
        default=None,
        alias='description',
    )
    creator_id: Optional[NonNegativeInt] = Field(
        description="领星创建人账号 ID [原参数 'create_uid']",
        examples=[12345],
        # - - - - - - - - - -
        default=None,
        alias='create_uid',
    )
    developer_id: Optional[NonNegativeInt] = Field(
        description="领星开发人账号 ID [原参数 'developer_uid']",
        examples=[12345],
        # - - - - - - - - - -
        default=None,
        alias='developer_uid',
    )
    operator_ids: Optional[list] = Field(
        description="领星负责人账号 ID 列表；编辑时如要保留原负责人，请传当前完整列表；编辑时传空列表可清空负责人 [原参数 'product_duty_uids']",
        examples=[[12345]],
        # - - - - - - - - - -
        default=None,
        alias='product_duty_uids',
    )
    purchase_info: Optional[dict] = Field(
        description="SPU 的采购信息",
        examples=[{"purchase_staff_id": 12345, "purchase_lead_time": 7, "product_material": "棉"}],
        # - - - - - - - - - -
        default=None,
    )
    auxiliary_materials: list[EditSpuProductAuxiliaryRelation] | None = Field(
        description="SPU 的辅料关联列表及主料、辅料配比；传空列表可解除现有辅料关联 [原参数 'aux_relation_list']",
        examples=[[{"aux_sku": "AUX-DEMO000139", "aux_ratio_qty": 3, "sku_ratio_qty": 2}]],
        # - - - - - - - - - -
        default=None,
        alias="aux_relation_list",
    )
    customs_info: Optional[dict] = Field(
        description="SPU 的物流、报关与清关信息 [原参数 'logistics']",
        examples=[
            {
                "base_info": {"special_attr_ids": [1], "customs_export_hs_code": "4202920000"},
                "declaration": {
                    "name_cn": "棉布袋",
                    "name_en": "Cotton pouch",
                    "declared_unit": "个",
                    "declared_unit_price": 2.5,
                    "currency_code": "USD",
                },
                "clearance": {"material_cn": "棉", "usage_cn": "日常收纳", "model": "DEMO-01"},
                "logistics_by_country": {"US": {"purchase_transport_costs": 1.23, "purchase_transport_currency_code": "USD"}},
            },
        ],
        # - - - - - - - - - -
        default=None,
        alias='logistics',
    )
    attr_skcs: list[EditSpuProductAttributeSkc] | None = Field(
        description="SPU 的属性 SKC 配置列表 [原参数 'attribute_skc_list']",
        examples=[[{"attr_id": 20001, "skc": "SKC-DEMO01"}]],
        # - - - - - - - - - -
        default=None,
        alias="attribute_skc_list",
    )


    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("items", mode="before")
    @classmethod
    def _validate_items(cls, v: object) -> list[dict[str, object]]:
        if not isinstance(v, (list, tuple)):
            return [EditSpuProductItem.model_validate_params(v)]
        else:
            return [EditSpuProductItem.model_validate_params(i) for i in v]

    @field_validator("operator_ids", mode="before")
    @classmethod
    def _validate_unsigned_int_array(cls, v: object, info: ValidationInfo) -> list[int] | None:
        if v is None:
            return None
        if not v:
            return []
        return utils.validate_array_of_unsigned_int(v, info.field_name)

    @field_validator("purchase_info", mode="before")
    @classmethod
    def _validate_purchase_info(cls, v: object) -> dict[str, object] | None:
        if v is None:
            return None
        return EditSpuProductPurchaseInfo.model_validate_params(v)

    @field_validator("customs_info", mode="before")
    @classmethod
    def _validate_customs_info(cls, v: object) -> dict[str, object] | None:
        if v is None:
            return None
        return EditSpuProductCustomsInfo.model_validate_params(v)

# . Edit Bundle Product --------------------------------------------------------------------------------------------------------
class EditBundleProductItem(Parameter):
    """新增或编辑捆绑产品时的子项参数。"""

    lsku: Optional[NonEmptyStr] = Field(
        description="捆绑子项的领星本地 SKU [原参数 'sku']",
        examples=["LOCAL0001"],
        # - - - - - - - - - -
        default=None,
        alias="sku",
    )
    bundle_qty: Optional[NonNegativeInt] = Field(
        description="每份捆绑产品包含的该子项数量 [原参数 'quantity']",
        examples=[2],
        # - - - - - - - - - -
        default=None,
        alias="quantity",
    )
    cost_ratio: Optional[NonNegativeFloat] = Field(
        description="子项成本比例；如指定比例，每项须提供且合计为 1",
        examples=[1.0],
        # - - - - - - - - - -
        default=None,
    )


class EditBundleProduct(Parameter):
    """按 SKU 新增或编辑领星本地捆绑产品的参数。"""

    bundle_sku: NonEmptyStr = Field(
        description="捆绑产品的领星本地 SKU；传已有 SKU 时编辑 [原参数 'sku']",
        examples=["BUNDLE-SKU001"],
        # - - - - - - - - - -
        alias="sku",
    )
    bundle_name: NonEmptyStr = Field(
        description="捆绑产品名称 [原参数 'product_name']",
        examples=["示例捆绑产品01"],
        # - - - - - - - - - -
        alias="product_name",
    )
    category_id: Optional[NonNegativeInt] = Field(
        description="本地分类 ID；清除时传 0 且分类名称传空字符串",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    category_name: Optional[str] = Field(
        description="本地分类名称；清除时传空字符串且分类 ID 传 0 [原参数 'category']",
        examples=["示例分类"],
        # - - - - - - - - - -
        default=None,
        alias="category",
    )
    brand_id: Optional[NonNegativeInt] = Field(
        description="本地品牌 ID；清除时传 0 且品牌名称传空字符串",
        examples=[0],
        # - - - - - - - - - -
        default=None,
    )
    brand_name: Optional[str] = Field(
        description="本地品牌名称；清除时传空字符串且品牌 ID 传 0 [原参数 'brand']",
        examples=["示例品牌"],
        # - - - - - - - - - -
        default=None,
        alias="brand",
    )
    product_model: Optional[str] = Field(
        description="捆绑产品型号；传空字符串清除 [原参数 'model']",
        examples=["DEMO-BUNDLE-01"],
        # - - - - - - - - - -
        default=None,
        alias="model",
    )
    product_unit: Optional[str] = Field(
        description="捆绑产品单位；传空字符串清除 [原参数 'unit']",
        examples=["套"],
        # - - - - - - - - - -
        default=None,
        alias="unit",
    )
    status: NonNegativeInt | None = Field(
        description="捆绑产品状态：0 停售，1 在售，2 开发中，3 清仓；新增时领星默认在售",
        examples=[1],
        # - - - - - - - - - -
        default=None,
    )
    product_description: Optional[str] = Field(
        description="捆绑产品描述；传空字符串清除 [原参数 'description']",
        examples=["棉布袋组合"],
        # - - - - - - - - - -
        default=None,
        alias="description",
    )
    product_images: Optional[list] = Field(
        description="产品图片列表；编辑时省略保留，传空列表清除 [原参数 'picture_list']",
        examples=[
            [{"image_url": "https://example.test/bundle-image-01.jpg", "is_primary": 1}]
        ],
        # - - - - - - - - - -
        default=None,
        alias="picture_list",
    )
    creator_id: Optional[NonNegativeInt] = Field(
        description="捆绑产品创建人账号 ID；编辑时可指定新创建人 [原参数 'product_creator_uid']",
        examples=[870101],
        # - - - - - - - - - -
        default=None,
        alias="product_creator_uid",
    )
    developer_id: Optional[NonNegativeInt] = Field(
        description="开发者账号 ID；清除时传 0 且开发者姓名传空字符串 [原参数 'product_developer_uid']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias="product_developer_uid",
    )
    developer_name: Optional[str] = Field(
        description="开发者姓名；清除时传空字符串且开发者 ID 传 0 [原参数 'product_developer']",
        examples=["示例开发者"],
        # - - - - - - - - - -
        default=None,
        alias="product_developer",
    )
    operator_ids: Optional[list] = Field(
        description="捆绑产品负责人账号 ID 列表；编辑时传空列表且模式为 0 则清空 [原参数 'product_duty_uids']",
        examples=[[12345]],
        # - - - - - - - - - -
        default=None,
        alias="product_duty_uids",
    )
    operator_edit_mode: NonNegativeInt | None = Field(
        description="编辑时是否在提交的负责人列表中追加创建人：0 否，1 是；领星默认 1 [原参数 'is_append_product_duty']",
        examples=[1],
        # - - - - - - - - - -
        default=None,
        alias="is_append_product_duty",
    )
    items: Optional[list] = Field(
        description="捆绑产品的子项列表；新增需提交子项，编辑时按提交内容替换，省略保留 [原参数 'group_list']",
        examples=[[{"lsku": "LOCAL0001", "bundle_qty": 2}]],
        # - - - - - - - - - -
        default=None,
        alias="group_list",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("product_images", mode="before")
    @classmethod
    def _validate_product_images(cls, v) -> list[dict] | None:
        if v is None:
            return None
        elif not isinstance(v, (list, tuple)):
            return [EditProductImage.model_validate_params(v)]
        else:
            return [EditProductImage.model_validate_params(i) for i in v]

    @field_validator("operator_ids", mode="before")
    @classmethod
    def _validate_operator_ids(cls, v, info: ValidationInfo) -> list[int] | None:
        if v is None:
            return None
        if not v:
            return []
        return utils.validate_array_of_unsigned_int(v, info.field_name)

    @field_validator("items", mode="before")
    @classmethod
    def _validate_items(cls, v) -> list[dict] | None:
        if v is None:
            return None
        elif not isinstance(v, (list, tuple)):
            return [EditBundleProductItem.model_validate_params(v)]
        else:
            return [EditBundleProductItem.model_validate_params(i) for i in v]


# . Edit Auxiliary Material ----------------------------------------------------------------------------------------------------
class EditAuxiliarySupplierQuote(EditProductSupplierQuote):
    """编辑辅料时的供应商报价。"""

    external_supplier_id: NonNegativeInt | None = Field(
        description="客户系统供应商 ID，领星在未填写或未匹配时使用 ERP 供应商 ID [原参数 'supplier_id']",
        examples=[9701],
        # - - - - - - - - - -
        default=None,
        serialization_alias="supplier_id",
    )


class EditAuxiliaryMaterial(Parameter):
    """按 SKU 新增或编辑领星本地辅料的参数。"""

    aux_sku: NonEmptyStr = Field(
        description="辅料 SKU；用已有 SKU 编辑，也可用不同 SKU 新增同名辅料 [原参数 'sku']",
        examples=["AUX-EDIT-A"],
        # - - - - - - - - - -
        alias="sku",
    )
    aux_name: NonEmptyStr = Field(
        description="辅料名称 [原参数 'product_name']",
        examples=["示例辅料01"],
        # - - - - - - - - - -
        alias="product_name",
    )
    aux_note: Optional[str] = Field(
        description="辅料备注；编辑时省略或传空字符串均清空 [原参数 'remark']",
        examples=["示例备注01"],
        # - - - - - - - - - -
        default=None,
        alias="remark",
    )
    aux_length: Optional[NonNegativeFloat] = Field(
        description="单品长度（cm）；新增时省略为零，编辑时省略或传 0 保留原值 [原参数 'cg_product_length']",
        examples=[2.1],
        # - - - - - - - - - -
        default=None,
        alias="cg_product_length",
    )
    aux_width: Optional[NonNegativeFloat] = Field(
        description="单品宽度（cm）；新增时省略为零，编辑时省略或传 0 保留原值 [原参数 'cg_product_width']",
        examples=[3.2],
        # - - - - - - - - - -
        default=None,
        alias="cg_product_width",
    )
    aux_height: Optional[NonNegativeFloat] = Field(
        description="单品高度（cm）；新增时省略为零，编辑时省略或传 0 保留原值 [原参数 'cg_product_height']",
        examples=[4.3],
        # - - - - - - - - - -
        default=None,
        alias="cg_product_height",
    )
    aux_net_weight: Optional[NonNegativeFloat] = Field(
        description="单品净重（g）；新增时省略为零，编辑时省略或传 0 保留原值 [原参数 'cg_product_net_weight']",
        examples=[12.5],
        # - - - - - - - - - -
        default=None,
        alias="cg_product_net_weight",
    )
    operator_ids: list[int] | None = Field(
        description="辅料负责人账号 ID 列表；编辑时传 ID 更新负责人，省略保留、传空列表清空；领星文档上限为 50 人 [原参数 'product_duty_uids']",
        examples=[[87020001]],
        # - - - - - - - - - -
        default=None,
        alias="product_duty_uids",
    )
    purchase_price: Optional[NonNegativeFloat] = Field(
        description="采购成本（人民币）；编辑时省略或传 0 均归零 [原参数 'cg_price']",
        examples=[5.4],
        # - - - - - - - - - -
        default=None,
        alias="cg_price",
    )
    supplier_quotes: Optional[list] = Field(
        description="供应商报价；编辑时省略或传空列表均清空 [原参数 'supplier_quote']",
        examples=[
            [
                {
                    "supplier_id": 8701,
                    "is_primary": 1,
                    "quote_note": "示例报价备注01",
                    "quotes": [
                        {
                            "currency_code": "CNY",
                            "is_tax_inclusive": 1,
                            "tax_rate": 5.12,
                            "price_tiers": [{"moq": 1, "price_with_tax": 1.23}],
                        },
                    ],
                },
            ],
        ],
        # - - - - - - - - - -
        default=None,
        alias="supplier_quote",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("operator_ids", mode="before")
    @classmethod
    def _validate_operator_ids(
        cls, value: object, info: ValidationInfo
    ) -> list[int] | None:
        if value is None:
            return None
        if isinstance(value, (list, tuple)) and not value:
            return []
        return utils.validate_array_of_unsigned_int(value, info.field_name)

    @field_validator("supplier_quotes", mode="before")
    @classmethod
    def _validate_supplier_quotes(cls, v) -> list[dict] | None:
        if v is None:
            return None
        elif not isinstance(v, (list, tuple)):
            return [EditAuxiliarySupplierQuote.model_validate_params(v)]
        else:
            return [EditAuxiliarySupplierQuote.model_validate_params(i) for i in v]


# . Create Product Code --------------------------------------------------------------------------------------------------------
class CreateProductCode(Parameter):
    """新增产品编码参数。"""

    code_type: NonEmptyStr = Field(
        description="产品编码类型，领星文档列明 UPC、EAN、ISBN",
        examples=["UPC"],
    )
    codes: list = Field(
        description="待新增编码的字符串列表；去除每项首尾空白，保留前导零、顺序和重复项 [原字段 'commodity_codes']",
        examples=[["400000000008"]],
        # - - - - - - - - - -
        alias="commodity_codes",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("codes", mode="before")
    @classmethod
    def _validate_codes(cls, v) -> list[str]:
        return utils.validate_array_of_non_empty_str(v, "UPC编码列表 codes")


# . Create Product Global Tag --------------------------------------------------------------------------------------------------
class CreateProductGlobalTag(Parameter):
    """创建产品全局标签参数"""

    tag_name: NonEmptyStr = Field(
        description="新建产品全局标签的名称；领星要求最长 15 个字符，中间不能有空格 [原字段 'label']",
        examples=["示例创建标签"],
        # - - - - - - - - - -
        alias="label",
    )


# . Product Tags (Shared) ------------------------------------------------------------------------------------------------------
class MapOfProductAndTags(Parameter):
    """设置产品标签映射参数"""

    lsku: NonEmptyStr = Field(
        description="待操作商品的领星本地 SKU，不是商品 ID；模式 1 要求商品存在 [原字段 'sku']",
        examples=["SDK-DEMO-SKU-1"],
        # - - - - - - - - - -
        alias="sku",
    )
    tag_names: list = Field(
        description="领星产品全局标签名称列表；设置和指定删除使用已存在的标签，按官方文档每个商品最多 10 个；用 UnsetProductTag 的模式 2 清空时传空列表 [原字段 'label_list']",
        examples=[["示例标签A"]],
        # - - - - - - - - - -
        alias="label_list",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("tag_names", mode="before")
    @classmethod
    def _validate_tag_names(cls, v) -> list[str]:
        if not v:
            return []
        return utils.validate_array_of_non_empty_str(v, "产品标签列表 tag_names")


# . Set Product Tag ------------------------------------------------------------------------------------------------------------
class SetProductTag(Parameter):
    """设置产品全局标签参数"""

    mode: NonNegativeInt = Field(
        description="标签设置模式：1 追加，2 覆盖；使用已存在的全局标签，不自动创建标签 [原字段 'type']",
        examples=[1],
        # - - - - - - - - - -
        alias="type",
    )
    product_tags: list = Field(
        description="待追加或覆盖标签的本地商品和标签列表；按官方文档最多 200 个商品 [原字段 'detail_list']",
        examples=[[{"sku": "SDK-DEMO-SKU-1", "label_list": ["示例标签A"]}]],
        # - - - - - - - - - -
        alias="detail_list",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("product_tags", mode="before")
    @classmethod
    def _validate_product_tags(cls, v) -> list[dict]:
        if not isinstance(v, (list, tuple)):
            return [MapOfProductAndTags.model_validate_params(v)]
        else:
            return [MapOfProductAndTags.model_validate_params(i) for i in v]


# . Unset Product Tag ----------------------------------------------------------------------------------------------------------
class UnsetProductTag(Parameter):
    """删除产品全局标签参数"""

    mode: NonNegativeInt = Field(
        description="标签解绑模式：1 解除指定标签，存在但未关联的标签不改变商品；2 清空目标商品标签，应为每个目标显式传 tag_names=[]，列表中的本地 SKU 须已存在 [原字段 'type']",
        examples=[1],
        # - - - - - - - - - -
        alias="type",
    )
    product_tags: list = Field(
        description="待解除标签关联的本地商品和标签列表；按官方文档最多 200 个商品。模式 2 应显式用 tag_names=[]，不要用 None 或 False，它们也会被 SDK 转为空列表，可能清空该商品的所有标签 [原字段 'detail_list']",
        examples=[[{"sku": "SDK-DEMO-SKU-1", "label_list": ["示例标签A"]}]],
        # - - - - - - - - - -
        alias="detail_list",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("product_tags", mode="before")
    @classmethod
    def _validate_product_tags(cls, v) -> list[dict]:
        if not isinstance(v, (list, tuple)):
            return [MapOfProductAndTags.model_validate_params(v)]
        else:
            return [MapOfProductAndTags.model_validate_params(i) for i in v]


# . Edit Product Global Attribute ----------------------------------------------------------------------------------------------
class EditGlobalAttributeValue(Parameter):
    """添加或编辑产品全局属性值的参数。"""

    attr_value_id: Optional[NonNegativeInt] = Field(
        description="已有属性值的 ID；新增属性值时省略 [原字段 'pai_id']",
        examples=[8711],
        # - - - - - - - - - -
        default=None,
        alias="pai_id",
    )
    attr_value: NonEmptyStr = Field(
        description="属性值文本；新增或保留该属性值时均需提供",
        examples=["示例值02"],
    )


class EditProductGlobalAttribute(Parameter):
    """添加或编辑产品全局属性的参数。"""

    attr_id: Optional[NonNegativeInt] = Field(
        description="全局属性的 ID；省略时新增属性 [原字段 'pa_id']",
        examples=[8701],
        # - - - - - - - - - -
        default=None,
        alias="pa_id",
    )
    attr_name: NonEmptyStr = Field(
        description="全局属性的名称",
        examples=["示例属性02"],
    )
    attr_values: list = Field(
        description="此次提交的完整属性值列表。编辑属性时，attr_values 必须包含所有要保留的旧值及其 ID。如果列表里漏掉了已被商品引用的旧值，领星会拒绝整个请求（业务码 301016），原属性值和商品关联都保持不变。遗漏未被引用的旧值会删除该值；空列表也会被领星拒绝（业务码 300000），原属性值不变",
        examples=[[{"pai_id": 8711, "attr_value": "示例值02"}]],
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("attr_values", mode="before")
    @classmethod
    def _validate_attr_values(cls, v) -> list[dict]:
        if not isinstance(v, (list, tuple)):
            v = [v]

        res: list = []
        for i in v:
            if isinstance(i, str):
                i = {"attr_value": i}
            res.append(EditGlobalAttributeValue.model_validate_params(i))
        return res


# . Edit Product Brands --------------------------------------------------------------------------------------------------------
class EditProductBrand(Parameter):
    """添加或编辑单个产品品牌的参数。"""

    brand_id: Optional[NonNegativeInt] = Field(
        description="领星本地品牌 ID；传有效 ID 编辑，省略时新增 [原字段 'id']",
        examples=[8612],
        # - - - - - - - - - -
        default=None,
        alias="id",
    )
    brand_name: NonEmptyStr = Field(
        description="新增或编辑时必填的品牌名称；不接受空字符串 [原字段 'title']",
        examples=["JXAMPLEEXAMPLEEXAMPLEEXAMPLEEX"],
        # - - - - - - - - - -
        alias="title",
    )
    brand_code: Optional[NonEmptyStr] = Field(
        description="可选品牌编码；不接受空字符串",
        examples=["EOD000000O"],
        # - - - - - - - - - -
        default=None,
    )


class EditProductBrands(Parameter):
    """批量添加或编辑产品品牌的参数。"""

    brands: list = Field(
        description="待添加或编辑的品牌列表 [原字段 'data']",
        examples=[
            [
                {
                    "id": 8612,
                    "title": "JXAMPLEEXAMPLEEXAMPLEEXAMPLEEX",
                    "brand_code": "EOD000000O",
                }
            ]
        ],
        # - - - - - - - - - -
        alias="data",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("brands", mode="before")
    @classmethod
    def _validate_brands(cls, v) -> list[dict]:
        if not isinstance(v, (list, tuple)):
            v = [v]

        res: list = []
        for i in v:
            if isinstance(i, str):
                i = {"title": i}
            res.append(EditProductBrand.model_validate_params(i))
        return res


# . Product Categories ---------------------------------------------------------------------------------------------------------
class ProductCategories(PageOffsetAndLength):
    """产品分类查询参数"""

    category_ids: Optional[list] = Field(
        description="用于精确筛选的领星本地分类 ID 列表；省略或传空集合时不筛选 [原字段 'ids']",
        examples=[[85001]],
        # - - - - - - - - - -
        default=None,
        alias="ids",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("category_ids", mode="before")
    @classmethod
    def _validate_category_ids(cls, v) -> list[int] | None:
        if not v:
            return None
        return utils.validate_array_of_unsigned_int(v, "领星本地分类ID category_ids")


# . Edit Product Categories ----------------------------------------------------------------------------------------------------
class EditProductCategory(Parameter):
    """更新产品分类参数"""

    category_id: Optional[NonNegativeInt] = Field(
        description="领星本地产品分类 ID，省略表示新增，提供已有 ID 表示编辑 [原参数 'id']",
        examples=[86001],
        # - - - - - - - - - -
        default=None,
        alias="id",
    )
    category_name: NonEmptyStr = Field(
        description="分类名称；仅编辑简码或父分类也要传入原名称 [原参数 'title']",
        examples=["示例写入分类04"],
        # - - - - - - - - - -
        alias="title",
    )
    category_code: str = Field(
        description="分类简码；非空时最多 10 个英文字母或数字，编辑时省略或传空字符串会清空原简码；仅改名称时请传原简码",
        examples=["FJU389648D"],
        # - - - - - - - - - -
        default="",
    )
    parent_category_id: Optional[NonNegativeInt] = Field(
        description="父分类 ID，0 表示顶层；编辑时省略会将分类移至顶层；仅改名称时请传原父分类 ID [原参数 'parent_cid']",
        examples=[0],
        # - - - - - - - - - -
        default=None,
        alias="parent_cid",
    )


class EditProductCategories(Parameter):
    """批量更新产品分类参数"""

    categories: list = Field(
        description="一次提交的一项或多项本地产品分类 [原参数 'data']",
        examples=[
            [
                {
                    "id": 86001,
                    "title": "示例写入分类04",
                    "category_code": "FJU389648D",
                    "parent_cid": 0,
                },
            ],
        ],
        # - - - - - - - - - -
        alias="data",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("categories", mode="before")
    @classmethod
    def _validate_categories(cls, v) -> list[dict]:
        if not isinstance(v, (list, tuple)):
            v = [v]

        res: list = []
        for i in v:
            if isinstance(i, str):
                i = {"title": i, "category_code": ""}
            res.append(EditProductCategory.model_validate_params(i))
        return res
