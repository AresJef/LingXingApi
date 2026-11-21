# -*- coding: utf-8 -*-
from __future__ import annotations

from pydantic import BaseModel, Field, field_validator
from lingxingapi.base import schema as base_schema
from lingxingapi.base.schema import ResponseV1, ResponseResult, FlattenDataList
from lingxingapi.fields import IntOrNone2Zero, FloatOrNone2Zero, StrOrNone2Blank


_PRODUCT_LOGISTICS_SUFFIXES: frozenset[str] = frozenset(
    {
        "cg_transport_costs",
        "currency",
        "clearance_price",
        "clearance_price_currency",
        "bg_import_hs_code",
        "bg_tax_rate",
    }
)


# 产品 --------------------------------------------------------------------------------------------------------------------------
# . Products
class ProductQuotePriceTier(BaseModel):
    """领星本地产品供应商报价定价梯度"""

    moq: int = Field(
        description="适用本档报价的最小采购量。",
        examples=[0],
    )
    price_excl_tax: float = Field(
        description="本档报价的不含税单价 [原字段 'price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="price",
    )
    price_with_tax: float = Field(
        description="本档报价的含税单价。",
        examples=[0.0],
    )


class ProductQuotePricing(BaseModel):
    """领星本地产品供应商报价定价信息"""

    currency_code: str = Field(
        description="本条报价明细的币种代码 [原字段 'currency']",
        examples=["CNY"],
        # - - - - - - - - - -
        validation_alias="currency",
    )
    currency_symbol: str = Field(
        description="本条报价明细的币种符号 [原字段 'currency_icon']",
        examples=["￥"],
        # - - - - - - - - - -
        validation_alias="currency_icon",
    )
    is_tax_inclusive: int = Field(
        description="报价是否含税：0 否，1 是 [原字段 'is_tax']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="is_tax",
    )
    tax_rate: float = Field(
        description="接口返回的报价税率百分数。",
        examples=[0.0],
    )
    price_tiers: list[ProductQuotePriceTier] = Field(
        description="按最小采购量区分的阶梯价格列表 [原字段 'step_prices']",
        examples=[[{"moq": 0, "price_excl_tax": 0.0, "price_with_tax": 0.0}]],
        # - - - - - - - - - -
        validation_alias="step_prices",
    )


class ProductSupplierQuote(BaseModel):
    """领星本地产品供应商报价信息"""

    lsku_id: int = Field(
        description="报价对应的领星本地产品 ID [原字段 'product_id']",
        examples=[10001],
        # - - - - - - - - - -
        validation_alias="product_id",
    )
    supplier_id: int = Field(
        description="供应商 ID。",
        examples=[10001],
    )
    supplier_name: str = Field(
        description="供应商名称。",
        examples=["示例供应商"],
    )
    supplier_code: str = Field(
        description="供应商编码。",
        examples=["S001"],
    )
    supplier_level: str = Field(
        description="供应商等级 [原字段 'level_text']",
        examples=["★★★★★"],
        # - - - - - - - - - -
        validation_alias="level_text",
        default="",
    )
    supplier_employees: str = Field(
        description="供应商人员规模的文字说明 [原字段 'employees_text']",
        examples=["1000人以上"],
        # - - - - - - - - - -
        validation_alias="employees_text",
        default="",
    )
    supplier_product_urls: list[str] = Field(
        description="供应商采购链接列表 [原字段 'supplier_product_url']",
        examples=[["https://example.test/product"]],
        # - - - - - - - - - -
        validation_alias="supplier_product_url",
    )
    supplier_note: str = Field(
        description="供应商备注 [原字段 'remark']",
        examples=["示例供应商备注"],
        # - - - - - - - - - -
        validation_alias="remark",
        default="",
    )
    is_primary_supplier: int = Field(
        description="是否为首选供应商：0 否，1 是 [原字段 'is_primary']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="is_primary",
    )
    quote_id: int = Field(
        description="供应商报价 ID [原字段 'psq_id']",
        examples=[10001],
        # - - - - - - - - - -
        validation_alias="psq_id",
    )
    quote_currency_symbol: str = Field(
        description="本条供应商报价的币种符号 [原字段 'cg_currency_icon']",
        examples=["￥"],
        # - - - - - - - - - -
        validation_alias="cg_currency_icon",
    )
    quote_price: float = Field(
        description="供应商报价的采购单价 [原字段 'cg_price']",
        examples=[10.0],
        # - - - - - - - - - -
        validation_alias="cg_price",
    )
    quote_note: str = Field(
        description="本条供应商报价的备注 [原字段 'quote_remark']",
        examples=["示例报价备注"],
        # - - - - - - - - - -
        validation_alias="quote_remark",
    )
    quotes: list[ProductQuotePricing] = Field(
        description="供应商报价明细列表。",
        examples=[
            [
                {
                    "currency_code": "CNY",
                    "currency_symbol": "￥",
                    "is_tax_inclusive": 0,
                    "tax_rate": 0.0,
                    "price_tiers": [
                        {
                            "moq": 0,
                            "price_excl_tax": 0.0,
                            "price_with_tax": 0.0,
                        },
                    ],
                },
            ],
        ],
    )


class ProductAuxiliaryMaterial(BaseModel):
    """领星本地产品关联辅料。"""

    aux_sku: str = Field(
        description="关联辅料的本地 SKU。",
        examples=["AUX-001"],
    )
    aux_name: str = Field(
        description="关联辅料的名称。",
        examples=["示例辅料"],
    )
    aux_ratio_qty: int = Field(
        description="配比中的辅料数量 [原字段 'aux_qty']",
        examples=[2],
        # - - - - - - - - - -
        validation_alias="aux_qty",
    )
    sku_ratio_qty: int = Field(
        description="配比中的产品数量 [原字段 'sku_qty']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="sku_qty",
    )


class ProductQcFile(BaseModel):
    """产品质检模板中的图片或附件。"""

    file_id: int = Field(
        description="质检文件 ID。",
        examples=[10064],
    )
    file_name: str = Field(
        description="文件名称。",
        examples=["质检图片.jpg"],
    )
    file_url: str = Field(
        description="文件路径，可能是相对路径。",
        examples=["/api/file/previewimg/id/10064/type/0.html"],
    )


class ProductQcTemplateItem(BaseModel):
    """产品质检模板中的检查项目。"""

    item_id: IntOrNone2Zero = Field(
        description="质检项 ID [原字段 'pqti_id']",
        examples=[210742283790577665],
        # - - - - - - - - - -
        validation_alias="pqti_id",
    )
    item_name: str = Field(
        description="质检项名称 [原字段 'qc_item']",
        examples=["外观"],
        # - - - - - - - - - -
        validation_alias="qc_item",
    )
    sort: IntOrNone2Zero = Field(
        description="质检项的排序值；0 也可能表示领星未提供有效排序。",
        examples=[0],
    )
    content: list[str] = Field(
        description="该质检项的检查要求列表 [原字段 'qc_content']",
        examples=[["无破损"]],
        # - - - - - - - - - -
        validation_alias="qc_content",
    )
    create_time: str = Field(
        description="领星返回的质检项创建时间，保留原字符串；时区未确认。",
        examples=["2026-09-09 11:20"],
    )


class ProductQcTemplate(BaseModel):
    """产品的系统或自定义质检模板。"""

    template_id: IntOrNone2Zero = Field(
        description="质检模板 ID [原字段 'pqt_id']",
        examples=[210742283790577664],
        # - - - - - - - - - -
        validation_alias="pqt_id",
    )
    template_name: str = Field(
        description="质检模板名称 [原字段 'name']",
        examples=["openapi"],
        # - - - - - - - - - -
        validation_alias="name",
    )
    images: list[ProductQcFile] = Field(
        description="质检图片列表 [原字段 'qc_image']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="qc_image",
    )
    attachments: list[ProductQcFile] = Field(
        description="质检附件列表；接口未返回时为空列表 [原字段 'qc_attachment']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="qc_attachment",
        default_factory=list,
    )
    items: list[ProductQcTemplateItem] = Field(
        description="模板中的质检项列表；空占位项不代表已配置质检内容 [原字段 'template_item']",
        examples=[
            [
                {
                    "item_id": 0,
                    "item_name": "",
                    "sort": 0,
                    "content": [],
                    "create_time": "",
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="template_item",
    )


class ProductQcStandard(BaseModel):
    """领星本地产品的质检标准。"""

    qc_method: int = Field(
        description="质检方式代码：1 抽检，2 全检，3 免检。",
        examples=[1],
    )
    qc_method_desc: str = Field(
        description="质检方式说明 [原字段 'qc_method_text']",
        examples=["抽检"],
        # - - - - - - - - - -
        validation_alias="qc_method_text",
    )
    system_template_id: IntOrNone2Zero = Field(
        description="该商品引用的系统质检模板 ID [原字段 'pqt_id']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="pqt_id",
    )
    system_template: ProductQcTemplate = Field(
        description="该商品引用的可复用质检模板 [原字段 'system_qc_template']",
        examples=[
            {
                "template_id": 0,
                "template_name": "",
                "images": [],
                "attachments": [],
                "items": [
                    {
                        "item_id": 0,
                        "item_name": "",
                        "sort": 0,
                        "content": [],
                        "create_time": "",
                    },
                ],
            },
        ],
        # - - - - - - - - - -
        validation_alias="system_qc_template",
    )
    custom_template: ProductQcTemplate = Field(
        description="为该商品单独维护的补充质检要求 [原字段 'custom_qc_template']",
        examples=[
            {
                "template_id": 0,
                "template_name": "",
                "images": [],
                "attachments": [],
                "items": [
                    {
                        "item_id": 0,
                        "item_name": "",
                        "sort": 0,
                        "content": [],
                        "create_time": "",
                    },
                ],
            },
        ],
        # - - - - - - - - - -
        validation_alias="custom_qc_template",
    )


class Product(BaseModel):
    """领星本地产品"""

    lsku_id: int = Field(
        description="领星本地产品 ID [原字段 'id']",
        examples=[10001],
        # - - - - - - - - - -
        validation_alias="id",
    )
    lsku: str = Field(
        description="领星本地产品 SKU [原字段 'sku']",
        examples=["LOCAL0001"],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    sku_identifier: str = Field(
        description="本地产品另设的 SKU 识别码，与本地 SKU 分开。",
        examples=["示例"],
    )
    spu_id: int = Field(
        description="所属 SPU 的领星 ID [原字段 'ps_id']",
        examples=[10001],
        # - - - - - - - - - -
        validation_alias="ps_id",
    )
    spu: str = Field(
        description="所属 SPU 编码",
        examples=["示例"],
    )
    is_combo: int = Field(
        description="是否为组合产品：0 否，1 是。",
        examples=[0],
    )
    category_id: int = Field(
        description="本地产品所属分类的 ID [原字段 'cid']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="cid",
    )
    category_name: str = Field(
        description="本地产品所属分类的名称。",
        examples=[""],
    )
    brand_id: int = Field(
        description="本地产品所属品牌的 ID [原字段 'bid']",
        examples=[10001],
        # - - - - - - - - - -
        validation_alias="bid",
    )
    brand_name: str = Field(
        description="本地产品所属品牌的名称。",
        examples=["品牌名称"],
    )
    image_url: str = Field(
        description="本地产品图片链接 [原字段 'pic_url']",
        examples=["https://example.test/image.jpg"],
        # - - - - - - - - - -
        validation_alias="pic_url",
    )
    product_name: str = Field(
        description="领星本地产品名称。",
        examples=["示例商品"],
    )
    product_note: str = Field(
        description="商品资料中维护的产品备注 [原字段 'product_remark']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="product_remark",
    )
    is_enabled: int = Field(
        description="产品是否启用：0 停用，1 启用；与业务状态独立 [原字段 'open_status']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="open_status",
    )
    status: int = Field(
        description="产品业务状态。领星接口文档列出：0 停售、1 在售、2 开发中、3 清仓。",
        examples=[1],
    )
    status_desc: str = Field(
        description="领星返回的产品业务状态文字 [原字段 'status_text']",
        examples=["在售"],
        # - - - - - - - - - -
        validation_alias="status_text",
    )
    product_developer_id: int = Field(
        description="产品开发人员的领星用户 ID [原字段 'product_developer_uid']",
        examples=[10001],
        # - - - - - - - - - -
        validation_alias="product_developer_uid",
    )
    product_developer_name: str = Field(
        description="产品开发人员的名称 [原字段 'product_developer']",
        examples=["白小白"],
        # - - - - - - - - - -
        validation_alias="product_developer",
    )
    purchase_staff_id: int = Field(
        description="产品采购人员的领星用户 ID [原字段 'cg_opt_uid']",
        examples=[10001],
        # - - - - - - - - - -
        validation_alias="cg_opt_uid",
    )
    purchase_staff_name: str = Field(
        description="产品采购人员的名称 [原字段 'cg_opt_username']",
        examples=["黑小黑"],
        # - - - - - - - - - -
        validation_alias="cg_opt_username",
    )
    purchase_price: float = Field(
        description="商品资料中登记的采购成本，币种为人民币 [原字段 'cg_price']",
        examples=[103.156],
        # - - - - - - - - - -
        validation_alias="cg_price",
    )
    purchase_transport_costs: float = Field(
        description="商品资料中登记的采购运输成本 [原字段 'cg_transport_costs']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="cg_transport_costs",
    )
    purchase_lead_time: int = Field(
        description="采购交期，单位：天 [原字段 'cg_delivery']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="cg_delivery",
    )
    purchase_note: str = Field(
        description="商品资料中维护的采购备注 [原字段 'purchase_remark']",
        examples=["示例"],
        # - - - - - - - - - -
        validation_alias="purchase_remark",
    )
    purchase_1688_note: str = Field(
        description="商品资料中维护的 1688 下单留言 [原字段 'purchase_1688_remark']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="purchase_1688_remark",
    )
    supplier_quotes: list[ProductSupplierQuote] = Field(
        description="该产品的供应商报价列表 [原字段 'supplier_quote']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="supplier_quote",
    )
    auxiliary_materials: list[ProductAuxiliaryMaterial] = Field(
        description="本地产品的关联辅料列表；无关联辅料时为空列表 [原字段 'aux_relation_list']",
        examples=[
            [
                {
                    "aux_sku": "AUX-001",
                    "aux_name": "示例辅料",
                    "aux_ratio_qty": 2,
                    "sku_ratio_qty": 1,
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="aux_relation_list",
    )
    qc_standard: ProductQcStandard = Field(
        description="本地产品的质检标准 [原字段 'new_qc_standard']",
        examples=[
            {
                "qc_method": 1,
                "qc_method_desc": "抽检",
                "system_template_id": 0,
                "system_template": {
                    "template_id": 0,
                    "template_name": "",
                    "images": [],
                    "attachments": [],
                    "items": [
                        {
                            "item_id": 0,
                            "item_name": "",
                            "sort": 0,
                            "content": [],
                            "create_time": "",
                        },
                    ],
                },
                "custom_template": {
                    "template_id": 0,
                    "template_name": "",
                    "images": [],
                    "attachments": [],
                    "items": [
                        {
                            "item_id": 0,
                            "item_name": "",
                            "sort": 0,
                            "content": [],
                            "create_time": "",
                        },
                    ],
                },
            },
        ],
        # - - - - - - - - - -
        validation_alias="new_qc_standard",
    )
    attributes: list[base_schema.SpuProductAttribute] = Field(
        description="产品属性列表 [原字段 'attribute']",
        examples=[[{"attr_id": 10001, "attr_name": "示例", "attr_value": "示例"}]],
        # - - - - - - - - - -
        validation_alias="attribute",
    )
    tags: list[base_schema.TagInfo] = Field(
        description="关联的产品标签列表 [原字段 'global_tags']",
        examples=[[{"tag_id": 10001, "tag_name": "示例标签", "tag_color": "#00B51E"}]],
        # - - - - - - - - - -
        validation_alias="global_tags",
    )
    custom_fields: list[base_schema.CustomField] = Field(
        description="产品资料中的自定义字段及值。",
        examples=[[]],
    )
    create_time_ts: int = Field(
        description="产品创建时间的 Unix 时间戳，单位秒 [原字段 'create_time']",
        examples=[1721317409],
        # - - - - - - - - - -
        validation_alias="create_time",
    )
    update_time_ts: int = Field(
        description="产品最后更新时间的 Unix 时间戳，单位秒 [原字段 'update_time']",
        examples=[1787798859],
        # - - - - - - - - - -
        validation_alias="update_time",
    )


class Products(ResponseV1):
    """领星本地产品列表"""

    data: list[Product] = Field(
        description="本页返回的领星本地产品列表。",
        examples=[
            [
                {
                    "lsku_id": 10001,
                    "lsku": "LOCAL0001",
                    "sku_identifier": "",
                    "spu_id": 0,
                    "spu": "",
                    "is_combo": 0,
                    "category_id": 0,
                    "category_name": "",
                    "brand_id": 10001,
                    "brand_name": "品牌名称",
                    "image_url": "https://example.test/image.jpg",
                    "product_name": "示例商品",
                    "product_note": "",
                    "is_enabled": 1,
                    "status": 1,
                    "status_desc": "在售",
                    "product_developer_id": 0,
                    "product_developer_name": "",
                    "purchase_staff_id": 0,
                    "purchase_staff_name": "",
                    "purchase_price": 103.156,
                    "purchase_transport_costs": 0.0,
                    "purchase_lead_time": 0,
                    "purchase_note": "",
                    "purchase_1688_note": "",
                    "supplier_quotes": [],
                    "auxiliary_materials": [
                        {
                            "aux_sku": "AUX-001",
                            "aux_name": "示例辅料",
                            "aux_ratio_qty": 1,
                            "sku_ratio_qty": 1,
                        },
                    ],
                    "qc_standard": {
                        "qc_method": 1,
                        "qc_method_desc": "抽检",
                        "system_template_id": 0,
                        "system_template": {
                            "template_id": 0,
                            "template_name": "",
                            "images": [],
                            "attachments": [],
                            "items": [
                                {
                                    "item_id": 0,
                                    "item_name": "",
                                    "sort": 0,
                                    "content": [],
                                    "create_time": "",
                                },
                            ],
                        },
                        "custom_template": {
                            "template_id": 0,
                            "template_name": "",
                            "images": [],
                            "attachments": [],
                            "items": [
                                {
                                    "item_id": 0,
                                    "item_name": "",
                                    "sort": 0,
                                    "content": [],
                                    "create_time": "",
                                },
                            ],
                        },
                    },
                    "attributes": [],
                    "tags": [
                        {
                            "tag_id": 10001,
                            "tag_name": "示例标签",
                            "tag_color": "#00B51E",
                        },
                    ],
                    "custom_fields": [],
                    "create_time_ts": 1721317409,
                    "update_time_ts": 1787798859,
                },
            ],
        ],
    )


# . Product Detail
class ProductComboItem(BaseModel):
    """领星本地产品组合信息"""

    lsku_id: int = Field(
        description="组合产品所含单品的领星本地产品 ID [原字段 'product_id']",
        examples=[10104],
        # - - - - - - - - - -
        validation_alias="product_id",
    )
    lsku: str = Field(
        description="组合产品所含单品的本地 SKU [原字段 'sku']",
        examples=["LOCAL0079"],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    product_qty: int = Field(
        description="一份组合产品包含的该单品数量 [原字段 'quantity']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="quantity",
    )


class ProductImage(BaseModel):
    """领星本地产品图片信息"""

    image_url: str = Field(
        description="产品图片链接 [原字段 'pic_url']",
        examples=["https://example.test/image-0006.jpg"],
        # - - - - - - - - - -
        validation_alias="pic_url",
    )
    is_primary: int = Field(
        description="是否为商品主图：0 否，1 是。",
        examples=[1],
    )


class ProductOperator(BaseModel):
    """领星本地产品负责人信息"""

    user_id: int = Field(
        description="产品负责人的领星用户 ID [原字段 'permission_uid']",
        examples=[10001],
        # - - - - - - - - - -
        validation_alias="permission_uid",
    )
    user_name: str = Field(
        description="产品负责人的名称 [原字段 'permission_user_name']",
        examples=["示例负责人0005"],
        # - - - - - - - - - -
        validation_alias="permission_user_name",
    )


class ProductLogistics(BaseModel):
    """领星本地产品在一个国家或地区的物流及报关配置。"""

    purchase_transport_costs: float = Field(
        description="该国家或地区配置的默认头程成本（含税） [原字段 'XX_cg_transport_costs']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="cg_transport_costs",
    )
    purchase_transport_currency_code: str = Field(
        description="默认头程成本的币种代码 [原字段 'XX_currency']",
        examples=["CNY"],
        # - - - - - - - - - -
        validation_alias="currency",
    )
    clearance_price: float = Field(
        description="该国家或地区的清关价格 [原字段 'XX_clearance_price']",
        examples=[0.0],
    )
    clearance_currency_code: str = Field(
        description="清关价格的币种代码 [原字段 'XX_clearance_price_currency']",
        examples=["CNY"],
        # - - - - - - - - - -
        validation_alias="clearance_price_currency",
    )
    customs_import_hs_code: str = Field(
        description="进口国或地区使用的 HS 编码 [原字段 'XX_bg_import_hs_code']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="bg_import_hs_code",
    )
    customs_import_tax_rate: float = Field(
        description="该国家或地区的进口报关税率，保留领星返回的数值口径 [原字段 'XX_bg_tax_rate']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="bg_tax_rate",
    )


class ProductCustomsDeclaration(BaseModel):
    """领星本地产品报关信息"""

    name_cn: str = Field(
        description="中文报关申报品名 [原字段 'customs_export_name']",
        examples=[""],
        # - - - - - - - - - -
        default="",
        validation_alias="customs_export_name",
    )
    name_en: str = Field(
        description="英文报关申报品名 [原字段 'customs_import_name']",
        examples=[""],
        # - - - - - - - - - -
        default="",
        validation_alias="customs_import_name",
    )
    hs_code: str = Field(
        description="报关申报使用的 HS 编码 [原字段 'customs_declaration_hs_code']",
        examples=[""],
        # - - - - - - - - - -
        default="",
        validation_alias="customs_declaration_hs_code",
    )
    declared_unit: str = Field(
        description="报关申报使用的计量单位 [原字段 'customs_declaration_unit']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="customs_declaration_unit",
    )
    declared_unit_price: float = Field(
        description="报关申报单价 [原字段 'customs_import_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="customs_import_price",
    )
    currency_code: str = Field(
        description="报关申报单价的币种代码 [原字段 'customs_import_price_currency']",
        examples=["USD"],
        # - - - - - - - - - -
        validation_alias="customs_import_price_currency",
    )
    currency_symbol: str = Field(
        description="报关申报单价的币种符号 [原字段 'customs_import_price_currency_icon']",
        examples=[""],
        # - - - - - - - - - -
        default="",
        validation_alias="customs_import_price_currency_icon",
    )
    first_legal_unit: StrOrNone2Blank = Field(
        description="法定第一计量单位 [原字段 'customs_declaration_first_unit']",
        examples=["个"],
        # - - - - - - - - - -
        validation_alias="customs_declaration_first_unit",
    )
    first_legal_unit_rate: FloatOrNone2Zero = Field(
        description="法定第一计量单位的转换率 [原字段 'customs_declaration_first_unit_rate']",
        examples=[0.76],
        # - - - - - - - - - -
        validation_alias="customs_declaration_first_unit_rate",
    )
    second_legal_unit: StrOrNone2Blank = Field(
        description="法定第二计量单位 [原字段 'customs_declaration_second_unit']",
        examples=["套"],
        # - - - - - - - - - -
        validation_alias="customs_declaration_second_unit",
    )
    second_legal_unit_rate: FloatOrNone2Zero = Field(
        description="法定第二计量单位的转换率 [原字段 'customs_declaration_second_unit_rate']",
        examples=[0.69],
        # - - - - - - - - - -
        validation_alias="customs_declaration_second_unit_rate",
    )
    specification: str = Field(
        description="报关申报使用的商品规格型号 [原字段 'customs_declaration_spec']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="customs_declaration_spec",
    )
    country_of_origin: str = Field(
        description="报关申报使用的原产国或地区 [原字段 'customs_declaration_origin_produce']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="customs_declaration_origin_produce",
    )
    source_from_inland: str = Field(
        description="报关申报使用的境内货源地 [原字段 'customs_declaration_inlands_source']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="customs_declaration_inlands_source",
    )
    exemption: str = Field(
        description="报关申报的征免方式 [原字段 'customs_declaration_exempt']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="customs_declaration_exempt",
    )
    other_declared_elements: str = Field(
        description="其他报关申报要素 [原字段 'other_declare_element']",
        examples=[""],
        # - - - - - - - - - -
        default="",
        validation_alias="other_declare_element",
    )

    extra_quarantine_code: StrOrNone2Blank = Field(
        description="报关附加检疫码 [原字段 'customs_declaration_extra_quarantine_code']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="customs_declaration_extra_quarantine_code",
    )
    production_or_sales_entity_name: StrOrNone2Blank = Field(
        description="报关单上的境内生产或销售单位名称 [原字段 'production_and_sales_enterprise_name']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="production_and_sales_enterprise_name",
    )
    production_or_sales_entity_code: StrOrNone2Blank = Field(
        description="报关单上的境内生产或销售单位代码 [原字段 'production_and_sales_enterprise_code']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="production_and_sales_enterprise_code",
    )
    cpsc_certifier_id: StrOrNone2Blank = Field(
        description="CPSC 证书申报的认证方标识 [原字段 'cps_certifier_id']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="cps_certifier_id",
    )
    cpsc_product_id: StrOrNone2Blank = Field(
        description="CPSC 证书申报的商品标识 [原字段 'cps_product_id']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="cps_product_id",
    )
    cpsc_version_id: StrOrNone2Blank = Field(
        description="CPSC 合规证书的版本标识 [原字段 'cps_version_id']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="cps_version_id",
    )
    cpsc_filing_method: StrOrNone2Blank = Field(
        description="CPSC 证书申报方式 [原字段 'cps_declare_method']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="cps_declare_method",
    )


class ProductCustomsClearance(BaseModel):
    """领星本地产品清关信息"""

    material_cn: str = Field(
        description="清关申报使用的中文产品材质 [原字段 'customs_clearance_material']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="customs_clearance_material",
    )
    material_en: StrOrNone2Blank = Field(
        description="清关申报使用的英文产品材质 [原字段 'customs_clearance_en_material']",
        examples=[""],
        # - - - - - - - - - -
        default="",
        validation_alias="customs_clearance_en_material",
    )
    usage_cn: str = Field(
        description="清关申报使用的中文产品用途 [原字段 'customs_clearance_usage']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="customs_clearance_usage",
    )
    usage_en: StrOrNone2Blank = Field(
        description="清关申报使用的英文产品用途 [原字段 'customs_clearance_en_usage']",
        examples=[""],
        # - - - - - - - - - -
        default="",
        validation_alias="customs_clearance_en_usage",
    )

    internal_code: str = Field(
        description="清关资料中的内部编码 [原字段 'customs_clearance_internal_code']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="customs_clearance_internal_code",
    )
    export_preference_status: int = Field(
        description="出口享惠状态：0 未设置，1 不享惠，2 享惠，3 不确定 [原字段 'customs_clearance_preferential']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="customs_clearance_preferential",
    )
    export_preference_status_desc: str = Field(
        description="领星返回的出口享惠状态说明 [原字段 'customs_clearance_preferential_text']",
        examples=[""],
        # - - - - - - - - - -
        default="",
        validation_alias="customs_clearance_preferential_text",
    )
    brand_type: int = Field(
        description="清关申报的品牌类型：0 未设置，1 无品牌，2 境内自主品牌，3 境内收购品牌，4 境外贴牌品牌，5 其他境外品牌 [原字段 'customs_clearance_brand_type']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="customs_clearance_brand_type",
    )
    brand_type_desc: str = Field(
        description="领星返回的清关品牌类型说明 [原字段 'customs_clearance_brand_type_text']",
        examples=[""],
        # - - - - - - - - - -
        default="",
        validation_alias="customs_clearance_brand_type_text",
    )
    model: str = Field(
        description="清关申报使用的产品型号 [原字段 'customs_clearance_product_pattern']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="customs_clearance_product_pattern",
    )
    image_url: str = Field(
        description="清关申报使用的产品图片链接 [原字段 'customs_clearance_pic_url']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="customs_clearance_pic_url",
    )
    allocation_note: StrOrNone2Blank = Field(
        description="清关资料中的配货备注 [原字段 'allocation_remark']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="allocation_remark",
    )
    weaving_method: int = Field(
        description="织造方式：0 未设置，1 针织，2 梭织 [原字段 'weaving_mode']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="weaving_mode",
    )
    weaving_method_desc: str = Field(
        description="领星返回的织造方式说明 [原字段 'weaving_mode_text']",
        examples=[""],
        # - - - - - - - - - -
        default="",
        validation_alias="weaving_mode_text",
    )
    unit_price: float = Field(
        description="默认清关单价 [原字段 'customs_clearance_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="customs_clearance_price",
    )
    currency_code: str = Field(
        description="默认清关单价的币种代码 [原字段 'customs_clearance_price_currency']",
        examples=["CNY"],
        # - - - - - - - - - -
        validation_alias="customs_clearance_price_currency",
    )
    currency_symbol: str = Field(
        description="默认清关单价的币种符号 [原字段 'customs_clearance_price_currency_icon']",
        examples=[""],
        # - - - - - - - - - -
        default="",
        validation_alias="customs_clearance_price_currency_icon",
    )
    tax_rate: float = Field(
        description="默认清关税率 [原字段 'customs_clearance_tax_rate']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="customs_clearance_tax_rate",
    )
    hs_code: str = Field(
        description="默认清关使用的 HS 编码 [原字段 'customs_clearance_hs_code']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="customs_clearance_hs_code",
    )
    note: StrOrNone2Blank = Field(
        description="默认清关备注 [原字段 'customs_clearance_remark']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="customs_clearance_remark",
    )


class ProductDetail(BaseModel):
    """领星本地产品详情"""

    lsku_id: int = Field(
        description="领星本地产品 ID [原字段 'id']",
        examples=[10001],
        # - - - - - - - - - -
        validation_alias="id",
    )
    lsku: str = Field(
        description="领星本地产品 SKU [原字段 'sku']",
        examples=['LOCAL0001'],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    sku_identifier: str = Field(
        description="本地产品另设的 SKU 识别码，与本地 SKU 分开。",
        examples=['示例'],
    )
    is_combo: int = Field(
        description="是否为组合产品：0 否，1 是。",
        examples=[0],
    )
    combo_items: list[ProductComboItem] = Field(
        description="组成该组合产品的单品列表 [原字段 'combo_product_list']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="combo_product_list",
    )
    category_id: int = Field(
        description="本地产品所属分类的 ID [原字段 'cid']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="cid",
    )
    category_name: str = Field(
        description="本地产品所属分类的名称。",
        examples=[''],
    )
    brand_id: int = Field(
        description="本地产品所属品牌的 ID [原字段 'bid']",
        examples=[10001],
        # - - - - - - - - - -
        validation_alias="bid",
    )
    brand_name: str = Field(
        description="本地产品所属品牌的名称。",
        examples=['品牌名称'],
    )
    image_url: str = Field(
        description="本地产品图片链接 [原字段 'pic_url']",
        examples=['https://example.test/image.jpg'],
        # - - - - - - - - - -
        validation_alias="pic_url",
    )
    product_images: list[ProductImage] = Field(
        description="本地产品的图片列表 [原字段 'picture_list']",
        examples=[
            [
                {
                    "image_url": "https://example.test/image-0010.jpg",
                    "is_primary": 1,
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="picture_list",
    )
    product_name: str = Field(
        description="领星本地产品名称。",
        examples=['示例商品'],
    )
    product_note: str = Field(
        description="商品资料中维护的产品备注 [原字段 'product_remark']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="product_remark",
    )
    status: int = Field(
        description="产品业务状态。领星接口文档列出：0 停售、1 在售、2 开发中、3 清仓。",
        examples=[1],
    )
    product_model: str = Field(
        description="本地产品的型号 [原字段 'model']",
        examples=["示例型号0031"],
        # - - - - - - - - - -
        validation_alias="model",
    )
    product_unit: str = Field(
        description="本地产品的计量单位，如个、套或台 [原字段 'unit']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="unit",
    )
    product_description: str = Field(
        description="本地产品的描述 [原字段 'description']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="description",
    )
    product_special_attrs: list[int] = Field(
        description="产品特殊属性代码列表；1 含电，2 纯电，3 液体，4 粉末，5 膏体，6 带磁 [原字段 'special_attr']",
        examples=[
            [],
        ],
        # - - - - - - - - - -
        validation_alias="special_attr",
    )
    product_material: str = Field(
        description="采购资料中登记的产品材质 [原字段 'cg_product_material']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="cg_product_material",
    )
    product_gross_weight: FloatOrNone2Zero = Field(
        description="商品毛重，单位：g [原字段 'cg_product_gross_weight']",
        examples=[1.0],
        # - - - - - - - - - -
        validation_alias="cg_product_gross_weight",
    )
    product_net_weight: FloatOrNone2Zero = Field(
        description="商品净重，单位：g [原字段 'cg_product_net_weight']",
        examples=[1.0],
        # - - - - - - - - - -
        validation_alias="cg_product_net_weight",
    )
    product_length: FloatOrNone2Zero = Field(
        description="商品本体长度，单位：cm [原字段 'cg_product_length']",
        examples=[1.0],
        # - - - - - - - - - -
        validation_alias="cg_product_length",
    )
    product_width: FloatOrNone2Zero = Field(
        description="商品本体宽度，单位：cm [原字段 'cg_product_width']",
        examples=[1.0],
        # - - - - - - - - - -
        validation_alias="cg_product_width",
    )
    product_height: FloatOrNone2Zero = Field(
        description="商品本体高度，单位：cm [原字段 'cg_product_height']",
        examples=[1.0],
        # - - - - - - - - - -
        validation_alias="cg_product_height",
    )
    package_length: FloatOrNone2Zero = Field(
        description="包装长度，单位：cm [原字段 'cg_package_length']",
        examples=[1.0],
        # - - - - - - - - - -
        validation_alias="cg_package_length",
    )
    package_width: FloatOrNone2Zero = Field(
        description="包装宽度，单位：cm [原字段 'cg_package_width']",
        examples=[1.0],
        # - - - - - - - - - -
        validation_alias="cg_package_width",
    )
    package_height: FloatOrNone2Zero = Field(
        description="包装高度，单位：cm [原字段 'cg_package_height']",
        examples=[1.0],
        # - - - - - - - - - -
        validation_alias="cg_package_height",
    )
    box_weight: FloatOrNone2Zero = Field(
        description="外箱实重，单位：kg [原字段 'cg_box_weight']",
        examples=[1.0],
        # - - - - - - - - - -
        validation_alias="cg_box_weight",
    )
    box_length: FloatOrNone2Zero = Field(
        description="外箱长度，单位：cm [原字段 'cg_box_length']",
        examples=[1.0],
        # - - - - - - - - - -
        validation_alias="cg_box_length",
    )
    box_width : FloatOrNone2Zero = Field(
        description="外箱宽度，单位：cm [原字段 'cg_box_width']",
        examples=[1.0],
        # - - - - - - - - - -
        validation_alias="cg_box_width",
    )
    box_height: FloatOrNone2Zero = Field(
        description="外箱高度，单位：cm [原字段 'cg_box_height']",
        examples=[1.0],
        # - - - - - - - - - -
        validation_alias="cg_box_height",
    )
    box_unit_count: IntOrNone2Zero = Field(
        description="每箱装入的商品数量 [原字段 'cg_box_pcs']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="cg_box_pcs",
    )
    product_developer_id: int = Field(
        description="产品开发人员的领星用户 ID [原字段 'product_developer_uid']",
        examples=[10001],
        # - - - - - - - - - -
        validation_alias="product_developer_uid",
    )
    product_developer_name: str = Field(
        description="产品开发人员的名称 [原字段 'product_developer']",
        examples=['白小白'],
        # - - - - - - - - - -
        validation_alias="product_developer",
    )
    purchase_staff_name: str = Field(
        description="产品采购人员的名称 [原字段 'cg_opt_username']",
        examples=['黑小黑'],
        # - - - - - - - - - -
        validation_alias="cg_opt_username",
    )
    purchase_price: float = Field(
        description="商品资料中登记的采购成本，币种为人民币 [原字段 'cg_price']",
        examples=[103.156],
        # - - - - - - - - - -
        validation_alias="cg_price",
    )
    purchase_lead_time: int = Field(
        description="采购交期，单位：天 [原字段 'cg_delivery']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="cg_delivery",
    )
    purchase_note: str = Field(
        description="商品资料中维护的采购备注 [原字段 'purchase_remark']",
        examples=['示例'],
        # - - - - - - - - - -
        validation_alias="purchase_remark",
    )
    purchase_1688_note: str = Field(
        description="商品资料中维护的 1688 下单留言 [原字段 'purchase_1688_remark']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="purchase_1688_remark",
    )
    supplier_quotes: list[ProductSupplierQuote] = Field(
        description="该产品的供应商报价列表 [原字段 'supplier_quote']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="supplier_quote",
    )
    auxiliary_materials: list[ProductAuxiliaryMaterial] = Field(
        description="本地产品的关联辅料列表；无关联辅料时为空列表 [原字段 'aux_relation_list']",
        examples=[
            [
                {
                    "aux_sku": "AUX-001",
                    "aux_name": "示例辅料",
                    "aux_ratio_qty": 2,
                    "sku_ratio_qty": 1,
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="aux_relation_list",
    )
    declaration_name_cn: str = Field(
        description="中文报关申报品名 [原字段 'bg_customs_export_name']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="bg_customs_export_name",
    )
    declaration_name_en: str = Field(
        description="英文报关申报品名 [原字段 'bg_customs_import_name']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="bg_customs_import_name",
    )
    customs_export_hs_code: str = Field(
        description="产品资料中的出口报关 HS 编码 [原字段 'bg_export_hs_code']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="bg_export_hs_code",
    )
    customs_import_hs_code: str = Field(
        description="产品资料中的进口报关 HS 编码 [原字段 'bg_import_hs_code']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="bg_import_hs_code",
    )
    customs_import_price: FloatOrNone2Zero = Field(
        description="进口报关申报单价 [原字段 'bg_customs_import_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="bg_customs_import_price",
    )
    customs_declaration: ProductCustomsDeclaration = Field(
        description="该产品的报关申报资料 [原字段 'declaration']",
        examples=[
            {
                "name_cn": "",
                "name_en": "",
                "hs_code": "",
                "declared_unit": "",
                "declared_unit_price": 0.0,
                "currency_code": "USD",
                "currency_symbol": "",
                "first_legal_unit": "",
                "first_legal_unit_rate": 0.0,
                "second_legal_unit": "",
                "second_legal_unit_rate": 0.0,
                "specification": "",
                "country_of_origin": "",
                "source_from_inland": "",
                "exemption": "",
                "other_declared_elements": "",
                "extra_quarantine_code": "",
                "production_or_sales_entity_name": "",
                "production_or_sales_entity_code": "",
                "cpsc_certifier_id": "",
                "cpsc_product_id": "",
                "cpsc_version_id": "",
                "cpsc_filing_method": "",
            },
        ],
        # - - - - - - - - - -
        validation_alias="declaration",
    )
    customs_clearance: ProductCustomsClearance = Field(
        description="该产品的默认清关申报资料 [原字段 'clearance']",
        examples=[
            {
                "material_cn": "",
                "material_en": "",
                "usage_cn": "",
                "usage_en": "",
                "internal_code": "",
                "export_preference_status": 0,
                "export_preference_status_desc": "",
                "brand_type": 0,
                "brand_type_desc": "",
                "model": "",
                "image_url": "",
                "allocation_note": "",
                "weaving_method": 0,
                "weaving_method_desc": "",
                "unit_price": 0.0,
                "currency_code": "CNY",
                "currency_symbol": "",
                "tax_rate": 0.0,
                "hs_code": "",
                "note": "",
            },
        ],
        # - - - - - - - - - -
        validation_alias="clearance",
    )
    logistics_by_country: dict[str, ProductLogistics] = Field(
        description="按领星原始国家或地区代码索引的头程成本、清关价格和进口报关配置 [原字段 'product_logistics_relation']",
        examples=[
            {
                "US": {
                    "purchase_transport_costs": 0.0,
                    "purchase_transport_currency_code": "CNY",
                    "clearance_price": 0.0,
                    "clearance_currency_code": "CNY",
                    "customs_import_hs_code": "",
                    "customs_import_tax_rate": 0.0,
                },
            },
        ],
        # - - - - - - - - - -
        validation_alias="product_logistics_relation",
    )
    qc_standard: ProductQcStandard = Field(
        description="本地产品的质检标准 [原字段 'new_qc_standard']",
        examples=[
            {
                "qc_method": 1,
                "qc_method_desc": "抽检",
                "system_template_id": 0,
                "system_template": {
                    "template_id": 0,
                    "template_name": "",
                    "images": [],
                    "attachments": [],
                    "items": [
                        {
                            "item_id": 0,
                            "item_name": "",
                            "sort": 0,
                            "content": [],
                            "create_time": "",
                        },
                    ],
                },
                "custom_template": {
                    "template_id": 0,
                    "template_name": "",
                    "images": [],
                    "attachments": [],
                    "items": [
                        {
                            "item_id": 0,
                            "item_name": "",
                            "sort": 0,
                            "content": [],
                            "create_time": "",
                        },
                    ],
                },
            },
        ],
        # - - - - - - - - - -
        validation_alias="new_qc_standard",
    )
    operators: list[ProductOperator] = Field(
        description="产品负责人列表 [原字段 'permission_user_info']",
        examples=[
            [
                {
                    "user_id": 10002,
                    "user_name": "示例负责人0002",
                },
            ],
        ],
        # - - - - - - - - - -
        validation_alias="permission_user_info",
    )
    attachment_ids: list[str] = Field(
        description="商品附件 ID 列表 [原字段 'attachment_id']",
        examples=[
            [],
        ],
        # - - - - - - - - - -
        validation_alias="attachment_id",
    )
    tags: list[base_schema.TagInfo] = Field(
        description="关联的产品标签列表 [原字段 'global_tags']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="global_tags",
    )
    custom_fields: list[base_schema.CustomField] = Field(
        description="产品资料中的自定义字段及值。",
        examples=[[]],
    )
    currency_code: str = Field(
        description="领星返回的官方汇率币种代码，不代表采购价币种。 [原字段 'currency']",
        examples=["USD"],
        # - - - - - - - - - -
        validation_alias="currency",
    )

    @field_validator("logistics_by_country", mode="before")
    @classmethod
    def _unpack_logistics_country_prefixes(cls, value: object) -> object:
        if not isinstance(value, list):
            return value

        logistics_by_country: dict[str, dict[str, object]] = {}
        for item in value:
            details: dict[str, object]
            if type(item) is dict and len(item) == len(_PRODUCT_LOGISTICS_SUFFIXES):
                first, second, third, fourth, fifth, sixth = item
                # Exact JSON keys make direct lookups equivalent to per-key partitioning.
                if (
                    type(first)
                    is type(second)
                    is type(third)
                    is type(fourth)
                    is type(fifth)
                    is type(sixth)
                    is str
                ):
                    prefix, sep, _ = first.partition("_")
                    if prefix and sep:
                        wire_prefix: str = prefix + "_"
                        try:
                            details = {
                                "cg_transport_costs": item[
                                    wire_prefix + "cg_transport_costs"
                                ],
                                "currency": item[wire_prefix + "currency"],
                                "clearance_price": item[wire_prefix + "clearance_price"],
                                "clearance_price_currency": item[
                                    wire_prefix + "clearance_price_currency"
                                ],
                                "bg_import_hs_code": item[
                                    wire_prefix + "bg_import_hs_code"
                                ],
                                "bg_tax_rate": item[wire_prefix + "bg_tax_rate"],
                            }
                        except KeyError:
                            pass
                        else:
                            if prefix in logistics_by_country:
                                raise ValueError("同一个国家或地区不能重复出现")
                            logistics_by_country[prefix] = details
                            continue

            # Preserve per-item validation and error order for unusual inputs.
            if not isinstance(item, dict) or not item:
                raise ValueError("每个国家或地区的物流配置必须是非空对象")
            country_code: str | None = None
            details = {}
            for key, field_value in item.items():
                if not isinstance(key, str):
                    raise ValueError("物流配置字段必须是字符串")
                prefix, sep, suffix = key.partition("_")
                if not prefix or not sep or suffix not in _PRODUCT_LOGISTICS_SUFFIXES:
                    raise ValueError("未知物流配置字段或缺少国家或地区前缀")
                if country_code is not None and country_code != prefix:
                    raise ValueError("同一物流配置对象中不能混用国家或地区前缀")
                country_code = prefix
                details[suffix] = field_value
            if country_code in logistics_by_country:
                raise ValueError("同一个国家或地区不能重复出现")
            logistics_by_country[country_code] = details
        return logistics_by_country


class ProductDetails(ResponseV1):
    """领星本地产品详情列表"""

    data: list[ProductDetail] = Field(
        description="本次查询返回的本地产品详情列表。",
        examples=[
            [
                {
                    "lsku_id": 10046,
                    "lsku": "LOCAL0071",
                    "sku_identifier": "",
                    "is_combo": 0,
                    "combo_items": [],
                    "category_id": 0,
                    "category_name": "",
                    "brand_id": 10003,
                    "brand_name": "品牌名称0001",
                    "image_url": "https://example.test/image-0006.jpg",
                    "product_images": [
                        {
                            "image_url": "https://example.test/image-0006.jpg",
                            "is_primary": 1,
                        },
                    ],
                    "product_name": "示例商品0058",
                    "product_note": "",
                    "status": 0,
                    "product_model": "示例型号0013",
                    "product_unit": "",
                    "product_description": "",
                    "product_special_attrs": [],
                    "product_material": "",
                    "product_gross_weight": 120.0,
                    "product_net_weight": 0.0,
                    "product_length": 0.0,
                    "product_width": 0.0,
                    "product_height": 0.0,
                    "package_length": 16.0,
                    "package_width": 11.2,
                    "package_height": 3.9,
                    "box_weight": 0.0,
                    "box_length": 0.0,
                    "box_width": 0.0,
                    "box_height": 0.0,
                    "box_unit_count": 0,
                    "product_developer_id": 0,
                    "product_developer_name": "",
                    "purchase_staff_name": "",
                    "purchase_price": 156.25,
                    "purchase_lead_time": 0,
                    "purchase_note": "",
                    "purchase_1688_note": "",
                    "supplier_quotes": [],
                    "auxiliary_materials": [
                        {
                            "aux_sku": "AUX-0005",
                            "aux_name": "示例辅料0005",
                            "aux_ratio_qty": 1,
                            "sku_ratio_qty": 1,
                        },
                    ],
                    "declaration_name_cn": "",
                    "declaration_name_en": "",
                    "customs_export_hs_code": "",
                    "customs_import_hs_code": "",
                    "customs_import_price": 0.0,
                    "customs_declaration": {
                        "name_cn": "",
                        "name_en": "",
                        "hs_code": "",
                        "declared_unit": "",
                        "declared_unit_price": 0.0,
                        "currency_code": "USD",
                        "currency_symbol": "",
                        "first_legal_unit": "",
                        "first_legal_unit_rate": 0.0,
                        "second_legal_unit": "",
                        "second_legal_unit_rate": 0.0,
                        "specification": "",
                        "country_of_origin": "",
                        "source_from_inland": "",
                        "exemption": "",
                        "other_declared_elements": "",
                        "extra_quarantine_code": "",
                        "production_or_sales_entity_name": "",
                        "production_or_sales_entity_code": "",
                        "cpsc_certifier_id": "",
                        "cpsc_product_id": "",
                        "cpsc_version_id": "",
                        "cpsc_filing_method": "",
                    },
                    "customs_clearance": {
                        "material_cn": "",
                        "material_en": "",
                        "usage_cn": "",
                        "usage_en": "",
                        "internal_code": "",
                        "export_preference_status": 0,
                        "export_preference_status_desc": "",
                        "brand_type": 0,
                        "brand_type_desc": "",
                        "model": "",
                        "image_url": "",
                        "allocation_note": "",
                        "weaving_method": 0,
                        "weaving_method_desc": "",
                        "unit_price": 0.0,
                        "currency_code": "CNY",
                        "currency_symbol": "",
                        "tax_rate": 0.0,
                        "hs_code": "",
                        "note": "",
                    },
                    "logistics_by_country": {
                        "US": {
                            "purchase_transport_costs": 0.0,
                            "purchase_transport_currency_code": "CNY",
                            "clearance_price": 0.0,
                            "clearance_currency_code": "CNY",
                            "customs_import_hs_code": "",
                            "customs_import_tax_rate": 0.0,
                        },
                    },
                    "qc_standard": {
                        "qc_method": 1,
                        "qc_method_desc": "抽检",
                        "system_template_id": 0,
                        "system_template": {
                            "template_id": 0,
                            "template_name": "",
                            "images": [],
                            "attachments": [],
                            "items": [
                                {
                                    "item_id": 0,
                                    "item_name": "",
                                    "sort": 0,
                                    "content": [],
                                    "create_time": "",
                                },
                            ],
                        },
                        "custom_template": {
                            "template_id": 0,
                            "template_name": "",
                            "images": [],
                            "attachments": [],
                            "items": [
                                {
                                    "item_id": 0,
                                    "item_name": "",
                                    "sort": 0,
                                    "content": [],
                                    "create_time": "",
                                },
                            ],
                        },
                    },
                    "operators": [
                        {
                            "user_id": 10002,
                            "user_name": "示例负责人0002",
                        },
                    ],
                    "attachment_ids": [],
                    "tags": [],
                    "custom_fields": [],
                    "currency_code": "USD",
                },
            ],
        ],
    )


# . Edit Product
class EditProduct(BaseModel):
    """领星本地产品编辑结果"""

    # 领星本地产品ID [原字段 'product_id']
    lsku_id: int = Field(validation_alias="product_id")
    # 领星本地产品SKU [原字段 'sku']
    lsku: str = Field(validation_alias="sku")
    # 领星本地SKU识别码
    sku_identifier: str


class EditProductResult(ResponseResult):
    """领星本地产品编辑结果"""

    data: EditProduct


# . SPU Products
class SpuProduct(BaseModel):
    """领星本地SPU多属性产品"""

    # 领星SPU多属性产品ID [原字段 'ps_id']
    spu_id: int = Field(validation_alias="ps_id")
    # 领星SPU多属性产品编码
    spu: str
    # 领星SPU多属性产品名称
    spu_name: str
    # 领星本地产品分类ID [原字段 'cid']
    category_id: int = Field(validation_alias="cid")
    # 领星本地产品品牌ID [原字段 'bid']
    brand_id: int = Field(validation_alias="bid")
    # 产品型号 [原字段 'model']
    product_model: str = Field(validation_alias="model")
    # 产品开发者用户ID (Account.user_id) [原字段 'developer_uid']
    product_developer_id: int = Field(validation_alias="developer_uid")
    # 产品采购人用户ID (Account.user_id) [原字段 'cg_uid']
    purchase_staff_id: int = Field(validation_alias="cg_uid")
    # 采购交期 (单位: 天) [原字段 'cg_delivery']
    purchase_delivery_time: int = Field(validation_alias="cg_delivery")
    # 采购成本 [原字段 'cg_price']
    purchase_price: float = Field(validation_alias="cg_price")
    # 采购备注 [原字段 'purchase_remark']
    purchase_note: str = Field(validation_alias="purchase_remark")
    # 创建人用户ID (Account.user_id) [原字段 'create_uid']
    create_user_id: int = Field(validation_alias="create_uid")
    # 创建时间 (北京时间)
    create_time: str
    # 产品状态 (0: 停售, 1: 在售, 2: 开发中, 3: 清仓)
    status: int


class SpuProducts(ResponseV1):
    """领星本地SPU多属性产品列表"""

    data: list[SpuProduct]


# . SPU Product Detail
class SpuProductOperator(BaseModel):
    """领星SPU多属性产品负责人信息"""

    # 负责人帐号ID (Account.user_id) [原字段 'permission_uid']
    user_id: int = Field(validation_alias="id")
    # 负责人姓名 (Account.display_name) [原字段 'permission_user_name']
    user_name: str = Field(validation_alias="realname")


class SpuProductPurchaseInfo(BaseModel):
    """领星SPU多属性产品采购信息"""

    # fmt: off
    # 产品采购人用户ID (Account.user_id) [原字段 'cg_uid']
    purchase_staff_id: int = Field(validation_alias="cg_uid")
    # 产品采购人姓名 (Account.display_name) [原字段 'cg_user']
    purchase_staff_name: str = Field(validation_alias="cg_user")
    # 采购交期 (单位: 天) [原字段 'cg_delivery']
    purchase_delivery_time: int = Field(validation_alias="cg_delivery")
    # 采购价格 [原字段 'cg_price']
    purchase_price: float = Field(validation_alias="cg_price")
    # 采购备注 [原字段 'purchase_remark']
    purchase_note: str = Field(validation_alias="purchase_remark")
    # 采购产品材质 [原字段 'cg_product_material']
    product_material: str = Field(validation_alias="cg_product_material")
    # 采购产品公制总重 [原字段 'cg_product_gross_weight']
    product_gross_weight_metric: FloatOrNone2Zero = Field(validation_alias="cg_product_gross_weight")
    # 采购产品公制总重单位 [原字段 'cg_product_gross_weight_unit']
    product_gross_weight_metric_unit: str = Field(validation_alias="cg_product_gross_weight_unit")
    # 采购产品英制总重 [原字段 'cg_product_gross_weight_in']
    product_gross_weight_imperial: FloatOrNone2Zero = Field(validation_alias="cg_product_gross_weight_in")
    # 采购产品总重英制单位 [原字段 'cg_product_gross_weight_in_unit']
    product_gross_weight_imperial_unit: str = Field(validation_alias="cg_product_gross_weight_in_unit")
    # 采购产品公制净重 [原字段 'cg_product_net_weight']
    product_net_weight_metric: FloatOrNone2Zero = Field(validation_alias="cg_product_net_weight")
    # 采购产品公制净重单位 [原字段 'cg_product_net_weight_unit']
    product_net_weight_metric_unit: str = Field(validation_alias="cg_product_net_weight_unit")
    # 采购产品英制净重 [原字段 'cg_product_net_weight_in']
    product_net_weight_imperial: FloatOrNone2Zero = Field(validation_alias="cg_product_net_weight_in")
    # 采购产品净重英制单位 [原字段 'cg_product_net_weight_in_unit']
    product_net_weight_imperial_unit: str = Field(validation_alias="cg_product_net_weight_in_unit")
    # 采购产品公制长度 [原字段 'cg_product_length']
    product_length_metric: FloatOrNone2Zero = Field(validation_alias="cg_product_length")
    # 采购产品英制长度 [原字段 'cg_product_length_in']
    product_length_imperial: FloatOrNone2Zero = Field(validation_alias="cg_product_length_in")
    # 采购产品公制宽度 [原字段 'cg_product_width']
    product_width_metric: FloatOrNone2Zero = Field(validation_alias="cg_product_width")
    # 采购产品英制宽度 [原字段 'cg_product_width_in']
    product_width_imperial: FloatOrNone2Zero = Field(validation_alias="cg_product_width_in")
    # 采购产品公制高度 [原字段 'cg_product_height']
    product_height_metric: FloatOrNone2Zero = Field(validation_alias="cg_product_height")
    # 采购产品英制高度 [原字段 'cg_product_height_in']
    product_height_imperial: FloatOrNone2Zero = Field(validation_alias="cg_product_height_in")
    # 采购包装公制长度 [原字段 'cg_package_length']
    package_length_metric: FloatOrNone2Zero = Field(validation_alias="cg_package_length")
    # 采购包装英制长度 [原字段 'cg_package_length_in']
    package_length_imperial: FloatOrNone2Zero = Field(validation_alias="cg_package_length_in")
    # 采购包装公制宽度 [原字段 'cg_package_width']
    package_width_metric: FloatOrNone2Zero = Field(validation_alias="cg_package_width")
    # 采购包装英制宽度 [原字段 'cg_package_width_in']
    package_width_imperial: FloatOrNone2Zero = Field(validation_alias="cg_package_width_in")
    # 采购包装公制高度 [原字段 'cg_package_height']
    package_height_metric: FloatOrNone2Zero = Field(validation_alias="cg_package_height")
    # 采购包装英制高度 [原字段 'cg_package_height_in']
    package_height_imperial: FloatOrNone2Zero = Field(validation_alias="cg_package_height_in")
    # 采购外箱公制重量 [原字段 'cg_box_weight']
    box_weight_metric: FloatOrNone2Zero = Field(validation_alias="cg_box_weight")
    # 采购外箱公制重量单位 [原字段 'cg_box_weight_unit']
    box_weight_metric_unit: str = Field(validation_alias="cg_box_weight_unit")
    # 采购外箱英制重量 [原字段 'cg_box_weight_in']
    box_weight_imperial: FloatOrNone2Zero = Field(validation_alias="cg_box_weight_in")
    # 采购外箱英制重量单位 [原字段 'cg_box_weight_in_unit']
    box_weight_imperial_unit: str = Field(validation_alias="cg_box_weight_in_unit")
    # 采购外箱公制长度 [原字段 'cg_box_length']
    box_length_metric: FloatOrNone2Zero = Field(validation_alias="cg_box_length")
    # 采购外箱英制长度 [原字段 'cg_box_length_in']
    box_length_imperial: FloatOrNone2Zero = Field(validation_alias="cg_box_length_in")
    # 采购外箱公制宽度 [原字段 'cg_box_width']
    box_width_metric : FloatOrNone2Zero = Field(validation_alias="cg_box_width")
    # 采购外箱英制宽度 [原字段 'cg_box_width_in']
    box_width_imperial: FloatOrNone2Zero = Field(validation_alias="cg_box_width_in")
    # 采购外箱公制高度 [原字段 'cg_box_height']
    box_height_metric: FloatOrNone2Zero = Field(validation_alias="cg_box_height")
    # 采购外箱英制高度 [原字段 'cg_box_height_in']
    box_height_imperial: FloatOrNone2Zero = Field(validation_alias="cg_box_height_in")
    # 采购外箱数量 [原字段 'cg_box_pcs']
    box_qty: IntOrNone2Zero = Field(validation_alias="cg_box_pcs")
    # fmt: on


class SpuProductSpecialAttr(BaseModel):
    """领星本地SPU多属性产品特殊属性"""

    # 特殊属性ID [原字段 'id']
    special_attr_id: int = Field(validation_alias="id")
    # 特殊属性值 [原字段 'value']
    special_attr_value: str = Field(validation_alias="value")


class SpuProductCustomsBaseInfo(BaseModel):
    """领星本地SPU多属性产品信息"""

    # 产品特殊属性 [原字段 'special_attr']
    special_attrs: list[SpuProductSpecialAttr] = Field(validation_alias="special_attr")
    # 报关申报HS编码 (出口国) [原字段 'bg_export_hs_code']
    customs_export_hs_code: str = Field(validation_alias="bg_export_hs_code")


class SpuProductCustomsInfo(BaseModel):
    """领星本地产品海关申报信息"""

    # fmt: off
    # 基础产品信息 [原字段 'base']
    base_info: SpuProductCustomsBaseInfo = Field(validation_alias="base")
    # 海关报关信息
    declaration: ProductCustomsDeclaration
    # 海关清关信息
    clearance: ProductCustomsClearance
    # fmt: on


class SpuProductAuxiliaryMaterial(BaseModel):
    """领星本地产品关联辅料"""

    # 辅料ID
    aux_id: int
    # 辅料SKU
    aux_sku: str
    # 辅料名称
    aux_name: str
    # 辅料备注 [原字段 'remark']
    aux_note: str = Field(validation_alias="remark")
    # 辅料配比数量 [原字段 'aux_qty']
    aux_ratio_qty: int = Field(validation_alias="aux_qty")
    # 产品配比数据 [原字段 'sku_qty']
    sku_ratio_qty: int = Field(validation_alias="sku_qty")
    # 辅料采购数量 [原字段 'quantity']
    purchase_qty: int = Field(validation_alias="quantity")
    # 辅料采购价格 [原字段 'cg_price']
    purchase_price: float = Field(validation_alias="cg_price")


class SpuProductDetailItemImage(BaseModel):
    """领星本地SPU多属性产品详情项图片"""

    # 领星本地产品ID [原字段 'product_id']
    lsku_id: int = Field(validation_alias="product_id")
    # 图片ID [原字段 'pp_id']
    image_id: int = Field(validation_alias="pp_id")
    # 图片名称 [原字段 'pic_name']
    image_name: str = Field(validation_alias="pic_name")
    # 图片链接 [原字段 'pic_url']
    image_url: str = Field(validation_alias="pic_url")
    # 图片大小 (单位: Byte) [原字段 'pic_space']
    image_size: int = Field(validation_alias="pic_space")
    # 图片宽度 (单位: PX) [原字段 'pic_size_w']
    image_width: int = Field(validation_alias="pic_size_w")
    # 图片高度 (单位: PX) [原字段 'pic_size_h']
    image_height: int = Field(validation_alias="pic_size_h")
    # 图片类型 [原字段 'pic_type']
    image_type: int = Field(validation_alias="pic_type")
    # 是否为主图 (0: 否, 1: 是)
    is_primary: int


class SpuProductDetailItemAttribute(BaseModel):
    """领星本地SPU多属性产品详情项属性"""

    # 属性ID [原字段 'pa_id']
    attr_id: int = Field(validation_alias="pa_id")
    # 属性值ID [原字段 'pai_id']
    attr_value_id: str = Field(validation_alias="pai_id")
    # 属性值名称 [原字段 'pai_name']
    attr_value_name: str = Field(validation_alias="pai_name")


class SpuProductDetailItem(BaseModel):
    """领星本地SPU多属性产品详情项"""

    # fmt: off
    # 领星本地产品ID [原字段 'product_id']
    lsku_id: int = Field(validation_alias="product_id")
    # 领星本地SKU [原字段 'sku']
    lsku: str = Field(validation_alias="sku")
    # 领星本地产品名称 
    product_name: str
    # 产品图片链接 [原字段 'pic_url']
    image_url: str = Field(validation_alias="pic_url")
    # 产品图片列表 [原字段 'pic_list']
    images: list[SpuProductDetailItemImage] = Field(validation_alias="pic_list")
    # 产品属性列表 [原字段 'attribute']
    attributes: list[SpuProductDetailItemAttribute] = Field(validation_alias="attribute")
    # fmt: on


class SpuProductDetail(BaseModel):
    """领星本地SPU多属性产品详情"""

    # fmt: off
    # 领星SPU多属性产品ID [原字段 'ps_id']
    spu_id: int = Field(validation_alias="ps_id")
    # 领星SPU多属性产品编码
    spu: str
    # 领星SPU多属性产品名称
    spu_name: str
    # 领星本地产品分类ID [原字段 'cid']
    category_id: int = Field(validation_alias="cid")
    # 领星本地产品分类名称
    category_name: str
    # 领星本地产品品牌ID [原字段 'bid']
    brand_id: int = Field(validation_alias="bid")
    # 领星本地产品品牌名称
    brand_name: str
    # 产品图片链接 [原字段 'pic_url']
    image_url: str = Field(validation_alias="pic_url")
    # 产品状态 (0: 停售, 1: 在售, 2: 开发中, 3: 清仓) [原字段 'status']
    status: int
    # 产品状态描述 [原字段 'status_text']
    status_desc: str = Field(validation_alias="status_text")
    # 产品型号 [原字段 'model']
    product_model: str = Field(validation_alias="model")
    # 产品单位 [原字段 'unit']
    product_unit: str = Field(validation_alias="unit")
    # 产品描述 [原字段 'description']
    product_description: str = Field(validation_alias="description")
    # 创建者用户ID (Account.user_id) [原字段 'create_uid']
    product_creator_id: int = Field(validation_alias="create_uid")
    # 创建者姓名 (Account.display_name) [原字段 'create_user']
    product_creator_name: str = Field(validation_alias="create_user")
    # 产品开发者用户ID (Account.user_id) [原字段 'developer_uid']
    product_developer_id: int = Field(validation_alias="developer_uid")
    # 产品开发者姓名 (Account.display_name) [原字段 'developer']
    product_developer_name: str = Field(validation_alias="developer")
    # 产品负责人用户ID列表 (Account.user_id) [原字段 'product_duty_uids']
    operator_ids: list[int] = Field(validation_alias="product_duty_uids")
    # 产品负责人用户信息列表 [原字段 'product_duty_users']
    operators: list[SpuProductOperator] = Field(validation_alias="product_duty_users")
    # 产品采购信息
    purchase_info: SpuProductPurchaseInfo
    # 海关申报信息 [原字段 'logistics']
    customs_info: SpuProductCustomsInfo = Field(validation_alias="logistics")
    # 关联辅料列表 [原字段 'aux_relation_list']
    auxiliary_materials: list[SpuProductAuxiliaryMaterial] = Field(validation_alias="aux_relation_list")
    # 标准产品列表 [原字段 'sku_list']
    items: list[SpuProductDetailItem] = Field(validation_alias="sku_list")
    # 附件信息列表 [原字段 'attachmentFiles']
    attachments: list[base_schema.AttachmentFile] = Field(validation_alias="attachmentFiles")
    # fmt: on


class SpuProductDetailData(ResponseV1):
    """领星本地SPU多属性产品详情"""

    data: SpuProductDetail


# . Edit SPU Product
class EditSpuProductItem(BaseModel):
    """领星本地SPU多属性产品编辑结果项"""

    # 领星本地产品ID [原字段 'product_id']
    lsku_id: int = Field(validation_alias="product_id")
    # 领星本地SKU [原字段 'sku']
    lsku: str = Field(validation_alias="sku")


class EditSpuProduct(BaseModel):
    """领星本地SPU多属性产品编辑结果"""

    # 领星SPU多属性产品ID [原字段 'ps_id']
    spu_id: int = Field(validation_alias="ps_id")
    # 领星SPU多属性产品列表 [原字段 'sku_list']
    items: list[EditSpuProductItem] = Field(validation_alias="sku_list")


class EditSpuProductResult(ResponseResult):
    """领星本地SPU多属性产品编辑结果"""

    data: EditSpuProduct


# . Bundle Product
class BundleProductItem(BaseModel):
    """领星本地产品组合信息"""

    # 领星本地子产品ID [原字段 'productId']
    lsku_id: int = Field(validation_alias="productId")
    # 子产品SKU [原字段 'sku']
    lsku: str = Field(validation_alias="sku")
    # 子产品捆绑数量 [原字段 'bundledQty']
    bundle_qty: int = Field(validation_alias="bundledQty")
    # 子产品费用比例
    cost_ratio: float


class BundleProduct(BaseModel):
    """领星本地产品组合信息"""

    # fmt: off
    # 捆绑产品ID [原字段 'id']
    bundle_id: int = Field(validation_alias="id")
    # 捆绑产品SKU [原字段 'sku']
    bundle_sku: str = Field(validation_alias="sku")
    # 捆绑产品名称 [原字段 'product_name']
    bundle_name: str = Field(validation_alias="product_name")
    # 捆绑产品采购价 [原字段 'cg_price']
    purchase_price: float = Field(validation_alias="cg_price")
    # 捆绑产品状态描述 [原字段 'status_text']
    status_desc: str = Field(validation_alias="status_text")
    # 捆绑产品列表 [原字段 'bundled_products']
    items: list[BundleProductItem] = Field(validation_alias="bundled_products")
    # fmt: on


class BundleProducts(ResponseV1):
    """领星本地产品组合列表"""

    data: list[BundleProduct]


# . Edit Bundle Product
class EditBundleProduct(BaseModel):
    """领星本地产品组合编辑结果"""

    # 捆绑产品ID [原字段 'product_id']
    bundle_id: int = Field(validation_alias="product_id")
    # 捆绑产品SKU [原字段 'sku']
    bundle_sku: str = Field(validation_alias="sku")
    # 捆绑产品SKU识别码
    sku_identifier: str


class EditBundleProductResult(ResponseResult):
    """领星本地产品组合编辑结果"""

    data: EditBundleProduct


# . Auxiliary Material
class AuxiliaryMaterialAssociate(BaseModel):
    """领星本地产品辅料关联的产品信息"""

    # 领星本地产品ID [原字段 'pid']
    lsku_id: int = Field(validation_alias="pid")
    # 领星本地产品SKU [原字段 'sku']
    lsku: str = Field(validation_alias="sku")
    # 领星本地产品名称
    product_name: str
    # 产品关联辅料的数量 [原字段 'quantity']
    aux_qty: int = Field(validation_alias="quantity")
    # 辅料配比数量 [原字段 'aux_qty']
    aux_ratio_qty: int = Field(validation_alias="aux_qty")
    # 产品配比数据 [原字段 'sku_qty']
    sku_ratio_qty: int = Field(validation_alias="sku_qty")


class AuxiliaryMaterial(BaseModel):
    """领星本地产品辅料信息"""

    # fmt: off
    # 辅料分类ID [原字段 'cid']
    category_id: int = Field(validation_alias="cid")
    # 辅料ID [原字段 'id']
    aux_id: int = Field(validation_alias="id")
    # 辅料SKU [原字段 'sku']
    aux_sku: str = Field(validation_alias="sku")
    # 辅料名称 [原字段 'product_name']
    aux_name: str = Field(validation_alias="product_name")
    # 辅料净重 [原字段 'cg_product_net_weight']
    aux_net_weight: float = Field(validation_alias="cg_product_net_weight")
    # 辅料长度 [原字段 'cg_product_length']
    aux_length: float = Field(validation_alias="cg_product_length")
    # 辅料宽度 [原字段 'cg_product_width']
    aux_width: float = Field(validation_alias="cg_product_width")
    # 辅料高度 [原字段 'cg_product_height']
    aux_height: float = Field(validation_alias="cg_product_height")
    # 辅料备注 [原字段 'remark']
    aux_note: str = Field(validation_alias="remark")
    # 辅料采购价格 [原字段 'cg_price']
    purchase_price: float = Field(validation_alias="cg_price")
    # 辅料关联的产品列表 [原字段 'aux_relation_product']
    associates: list[AuxiliaryMaterialAssociate] = Field(validation_alias="aux_relation_product")
    # 供应商报价信息列表 [原字段 'supplier_quote']
    supplier_quotes: list[ProductSupplierQuote] = Field(validation_alias="supplier_quote")
    # fmt: on


class AuxiliaryMaterials(ResponseV1):
    """领星本地产品辅料列表"""

    data: list[AuxiliaryMaterial]


# . Edit Auxiliary Material
class EditAuxiliaryMaterial(BaseModel):
    """领星本地产品辅料编辑结果"""

    # 辅料ID [原字段 'product_id']
    aux_id: int = Field(validation_alias="product_id")
    # 辅料SKU [原字段 'sku']
    aux_sku: str = Field(validation_alias="sku")
    # 辅料SKU识别码
    sku_identifier: str


class EditAuxiliaryMaterialResult(ResponseResult):
    """领星本地产品辅料编辑结果"""

    data: EditAuxiliaryMaterial


# . Product Codes
class ProductCode(BaseModel):
    # 产品编码 ID [原字段 'id']
    code_id: int = Field(validation_alias="id")
    # 产品编码 [原字段 'commodity_code']
    code: str = Field(validation_alias="commodity_code")
    # 编码类型
    code_type: str
    # 编码备注 [原字段 'remark']
    code_note: str = Field(validation_alias="remark")
    # 编码状态 (0: 未使用, 1: 已使用) [原字段 'is_used']
    status: int = Field(validation_alias="is_used")
    # 编码状态描述 [原字段 'is_used_desc']
    status_desc: str = Field(validation_alias="is_used_desc")
    # 创建人的用户ID (Account.user_id) [原字段 'created_user_id']
    create_user_id: int = Field(validation_alias="created_user_id")
    # 创建时间 (北京时间) [原字段 'gmt_create']
    create_time: str = Field(validation_alias="gmt_create")
    # 使用人的用户ID (Account.user_id)
    use_user_id: int
    # 使用时间 (北京时间)
    use_time: str


class ProductCodes(ResponseV1, FlattenDataList):
    """产品编码 (UPC/EAN/ISBN)"""

    data: list[ProductCode]


# . Product Global Tag
class ProductGlobalTag(BaseModel):
    """领星本地产品全局标签信息"""

    # 全局标签ID [原字段 'label_id']
    tag_id: int = Field(validation_alias="label_id")
    # 全局标签名称 [原字段 'label_name']
    tag_name: str = Field(validation_alias="label_name")
    # 全局标签创建时间 (UTC毫秒时间戳) [原字段 'gmt_created']
    create_time_ts: int = Field(validation_alias="gmt_created")


class ProductGlobalTags(ResponseV1, FlattenDataList):
    """领星本地产品全局标签信息"""

    data: list[ProductGlobalTag]


# . Create Product Global Tag
class CreateProductGlobalTag(BaseModel):
    """创建产品全局标签结果"""

    # 全局标签ID [原字段 'label_id']
    tag_id: int = Field(validation_alias="label_id")
    # 全局标签名称 [原字段 'label_name']
    tag_name: str = Field(validation_alias="label_name")


class CreateProductGlobalTagResult(ResponseResult):
    """创建产品全局标签结果"""

    data: CreateProductGlobalTag


# . Product Global Attributes
class ProductGlobalAttributeValue(BaseModel):
    """领星本地产品全局属性值"""

    # 产品属性ID 【原字段 'pa_id'】
    attr_id: int = Field(validation_alias="pa_id")
    # 产品属性值ID [原字段 'pai_id']
    attr_value_id: int = Field(validation_alias="pai_id")
    # 产品属性值编码 [原字段 'attr_val_code']
    attr_value_code: str = Field(validation_alias="attr_val_code")
    # 产品属性值 [原字段 'attr_value']
    attr_value: str
    # 产品属性值创建时间 (北京时间)
    create_time: str


class ProductGlobalAttribute(BaseModel):
    """领星本地产品全局属性"""

    # 产品属性ID [原字段 'pa_id']
    attr_id: int = Field(validation_alias="pa_id")
    # 产品属性名称
    attr_name: str
    # 产品属性编码
    attr_code: str
    # 产品子属性列表 [原字段 'item_list']
    attr_values: list[ProductGlobalAttributeValue] = Field(validation_alias="item_list")
    # 产品属性创建时间 (北京时间)
    create_time: str


class ProductGlobalAttributes(ResponseV1, FlattenDataList):
    """领星本地产品全局属性"""

    data: list[ProductGlobalAttribute]


# . Product Brand
class ProductBrand(BaseModel):
    """领星本地产品品牌信息"""

    # 领星本地品牌ID [原字段 'bid']
    brand_id: int = Field(validation_alias="bid")
    # 品牌名称 [原字段 'title']
    brand_name: str = Field(validation_alias="title")
    # 品牌编码
    brand_code: str


class ProductBrands(ResponseV1):
    """领星本地产品品牌列表"""

    data: list[ProductBrand]


# . Edit Product Brand
class EditProductBrand(BaseModel):
    """更新产品品牌结果"""

    # 添加/编辑的产品品牌ID [原字段 'id']
    brand_id: int = Field(validation_alias="id")
    # 添加/编辑的产品品牌名称 [原字段 'title']
    brand_name: str = Field(validation_alias="title")
    # 添加/编辑的产品品牌编码
    brand_code: str


class EditProductBrandsResult(ResponseResult):
    """更新产品品牌结果"""

    data: list[EditProductBrand]


# . Product Category
class ProductCategory(BaseModel):
    """领星本地产品分类信息"""

    # 领星本地产品分类ID [原字段 'cid']
    category_id: int = Field(validation_alias="cid")
    # 分类名称 [原字段 'title']
    category_name: str = Field(validation_alias="title")
    # 分类编码
    category_code: str
    # 父分类ID [原字段 'parent_cid']
    parent_category_id: int = Field(validation_alias="parent_cid")


class ProductCategories(ResponseV1):
    """领星本地产品分类列表"""

    data: list[ProductCategory]


# . Edit Product Category
class EditProductCategory(BaseModel):
    """更新产品分类结果"""

    # 添加/编辑的产品分类ID [原字段 'id']
    category_id: int = Field(validation_alias="id")
    # 添加/编辑的产品分类名称 [原字段 'title']
    category_name: str = Field(validation_alias="title")
    # 添加/编辑的产品分类编码
    category_code: str
    # 父分类ID [原字段 'parent_cid']
    parent_category_id: str = Field(validation_alias="parent_cid")


class EditProductCategoriesResult(ResponseResult):
    """更新产品分类结果"""

    data: list[EditProductCategory]
