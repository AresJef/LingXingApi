from __future__ import annotations

from pydantic import BaseModel, Field
from lingxingapi.base.schema import ResponseV1, FlattenDataList
from lingxingapi.fields import IntOrNone2Zero, FloatOrNone2Zero, StrOrNone2Blank


# 订单数据 -----------------------------------------------------------------------------------------------------------------------
# . Orders ---------------------------------------------------------------------------------------------------------------------
class Order(BaseModel):
    """亚马逊源订单商品明细。"""

    sid: int = Field(
        description="领星店铺ID。",
        examples=[91001],
    )
    amazon_order_id: str = Field(
        description="亚马逊订单编号。",
        examples=['000-0000000-0000039'],
    )
    merchant_order_id: str = Field(
        description="卖家提供的订单编号。",
        examples=['000-0000000-0000039'],
    )
    fulfillment_channel: str = Field(
        description="配送方式 (\"Amazon\" [AFN] 或 \"Merchant\" [MFN])。",
        examples=['Amazon'],
    )
    sales_channel: str = Field(
        description="销售渠道 (如: \"Amazon.com\")。",
        examples=['Amazon.com'],
    )
    sales_sub_channel: str = Field(
        description="销售子渠道 (CBA/WBA)。 [原字段 'order_channel']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="order_channel",
    )
    shipment_service: str = Field(
        description="订单配送服务级别。 [原字段 'ship_service_level']",
        examples=['Standard'],
        # - - - - - - - - - -
        validation_alias="ship_service_level",
    )
    is_b2b_order: str = Field(
        description="是否为 B2B 订单，以字符串表示。 [原字段 'is_business_order']",
        examples=['false'],
        # - - - - - - - - - -
        validation_alias="is_business_order",
    )
    order_status: str = Field(
        description="订单状态。",
        examples=['Shipped'],
    )
    order_item_status: str = Field(
        description="订单商品状态。 [原字段 'item_status']",
        examples=['Shipped'],
        # - - - - - - - - - -
        validation_alias="item_status",
    )
    asin: str = Field(
        description="商品ASIN。",
        examples=['A0AAAAAABP'],
    )
    msku: str = Field(
        description="亚马逊SKU。 [原字段 'sku']",
        examples=['000-0-AAA-AA-00AA-0A0A-AA-ABN'],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    lsku_id: int = Field(
        description="领星产品ID。 [原字段 'pid']",
        examples=[82002],
        # - - - - - - - - - -
        validation_alias="pid",
    )
    lsku: str = Field(
        description="本地SKU。 [原字段 'local_sku']",
        examples=['000-0-AAA-AA-00AA-0A0A-AA-ABN'],
        # - - - - - - - - - -
        validation_alias="local_sku",
    )
    product_name: str = Field(
        description="领星产品名称。 [原字段 'local_name']",
        examples=['示例本地商品 3'],
        # - - - - - - - - - -
        validation_alias="local_name",
    )
    title: str = Field(
        description="商品标题。 [原字段 'product_name']",
        examples=['示例亚马逊商品 1'],
        # - - - - - - - - - -
        validation_alias="product_name",
    )
    asin_url: str = Field(
        description="商品链接。 [原字段 'url']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="url",
    )
    order_qty: int = Field(
        description="本条订单商品明细的购买件数，不是整单件数。 [原字段 'quantity']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="quantity",
    )
    sales_amt: FloatOrNone2Zero = Field(
        description="买家为本条订单商品支付的金额。 [原字段 'item_price']",
        examples=[29.98],
        # - - - - - - - - - -
        validation_alias="item_price",
    )
    sales_tax_amt: FloatOrNone2Zero = Field(
        description="买家为本条订单商品支付的税费。 [原字段 'item_tax']",
        examples=[1.71],
        # - - - - - - - - - -
        validation_alias="item_tax",
    )
    shipping_credits_amt: FloatOrNone2Zero = Field(
        description="买家支付运费金额。 [原字段 'shipping_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="shipping_price",
    )
    shipping_credits_tax_amt: FloatOrNone2Zero = Field(
        description="买家支付运费税费。 [原字段 'shipping_tax']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="shipping_tax",
    )
    giftwrap_credits_amt: FloatOrNone2Zero = Field(
        description="买家支付礼品包装费金额。 [原字段 'gift_wrap_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="gift_wrap_price",
    )
    giftwrap_credits_tax_amt: FloatOrNone2Zero = Field(
        description="买家支付礼品包装费税费。 [原字段 'gift_wrap_tax']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="gift_wrap_tax",
    )
    promotion_discount_amt: FloatOrNone2Zero = Field(
        description="卖家商品促销折扣金额。 [原字段 'item_promotion_discount']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="item_promotion_discount",
    )
    shipping_discount_amt: FloatOrNone2Zero = Field(
        description="卖家商品运费折扣金额。 [原字段 'ship_promotion_discount']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="ship_promotion_discount",
    )
    promotion_labels: str = Field(
        description="本条订单商品对应的促销标识，保留领星字符串。 [原字段 'promotion_ids']",
        examples=['BR Aabn Aabo Aaaaaabq Aaaaaaabp A0AA0AAAAA0AD8'],
        # - - - - - - - - - -
        validation_alias="promotion_ids",
    )
    currency_code: str = Field(
        description="货币代码。 [原字段 'currency']",
        examples=['USD'],
        # - - - - - - - - - -
        validation_alias="currency",
    )
    buyer_country_code: str = Field(
        description="买家国家代码。 [原字段 'ship_country']",
        examples=['US'],
        # - - - - - - - - - -
        validation_alias="ship_country",
    )
    buyer_state: str = Field(
        description="买家州/省。 [原字段 'ship_state']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="ship_state",
    )
    buyer_city: str = Field(
        description="买家城市。 [原字段 'ship_city']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="ship_city",
    )
    buyer_postcode: str = Field(
        description="买家邮编。 [原字段 'ship_postal_code']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="ship_postal_code",
    )
    purchase_time_utc: str = Field(
        description="下单时间（UTC）。 [原字段 'purchase_date']",
        examples=['2026-10-12T17:10:29+00:00'],
        # - - - - - - - - - -
        validation_alias="purchase_date",
    )
    purchase_time_loc: str = Field(
        description="下单时间（店铺当地时间）。 [原字段 'purchase_date_local']",
        examples=['2026-10-12 10:10:29'],
        # - - - - - - - - - -
        validation_alias="purchase_date_local",
    )
    purchase_date_loc: str = Field(
        description="下单日期（店铺当地日期）。 [原字段 'purchase_date_locale']",
        examples=['2026-10-12'],
        # - - - - - - - - - -
        validation_alias="purchase_date_locale",
    )
    shipment_time_loc: str = Field(
        description="发货时间，保留领星返回的时区偏移。 [原字段 'shipment_date']",
        examples=['2026-10-20T10:54:34-07:00'],
        # - - - - - - - - - -
        validation_alias="shipment_date",
    )
    update_time_ts: int = Field(
        description="订单更新时间（Unix 秒时间戳）。 [原字段 'last_updated_time']",
        examples=[1792518884],
        # - - - - - - - - - -
        validation_alias="last_updated_time",
    )


class Orders(ResponseV1):
    """亚马逊源订单列表。"""

    data: list[Order] = Field(
        description="本页订单商品明细。",
        examples=[[
            {
                'sid': 91001,
                'amazon_order_id': '000-0000000-0000039',
                'merchant_order_id': '000-0000000-0000039',
                'fulfillment_channel': 'Amazon',
                'sales_channel': 'Amazon.com',
                'sales_sub_channel': '',
                'shipment_service': 'Standard',
                'is_b2b_order': 'false',
                'order_status': 'Shipped',
                'order_item_status': 'Shipped',
                'asin': 'A0AAAAAABP',
                'msku': '000-0-AAA-AA-00AA-0A0A-AA-ABN',
                'lsku_id': 82002,
                'lsku': '000-0-AAA-AA-00AA-0A0A-AA-ABN',
                'product_name': '示例本地商品 3',
                'title': '示例亚马逊商品 1',
                'asin_url': '',
                'order_qty': 1,
                'sales_amt': 29.98,
                'sales_tax_amt': 1.71,
                'shipping_credits_amt': 0.0,
                'shipping_credits_tax_amt': 0.0,
                'giftwrap_credits_amt': 0.0,
                'giftwrap_credits_tax_amt': 0.0,
                'promotion_discount_amt': 0.0,
                'shipping_discount_amt': 0.0,
                'promotion_labels': '',
                'currency_code': 'USD',
                'buyer_country_code': 'US',
                'buyer_state': '',
                'buyer_city': '',
                'buyer_postcode': '',
                'purchase_time_utc': '2026-10-12T17:10:29+00:00',
                'purchase_time_loc': '2026-10-12 10:10:29',
                'purchase_date_loc': '2026-10-12',
                'shipment_time_loc': '2026-10-20T10:54:34-07:00',
                'update_time_ts': 1792518884,
            },
        ]],
    )


# . FBA Orders -----------------------------------------------------------------------------------------------------------------
class FbaOrder(BaseModel):
    """亚马逊 FBA 订单的货件商品明细。"""

    amazon_order_id: str = Field(
        description="亚马逊订单编号。",
        examples=['000-0000000-0000039'],
    )
    amazon_order_item_id: str = Field(
        description="亚马逊订单商品编号。",
        examples=['000000000000038'],
    )
    fulfillment_channel: str = Field(
        description="配送方式 (AFN 或 MFN)。",
        examples=['AFN'],
    )
    shipment_id: str = Field(
        description="亚马逊货件编号。",
        examples=['Aaa0AAa1n'],
    )
    shipment_item_id: str = Field(
        description="亚马逊货件商品编号。",
        examples=['AaaA0a0AA00bO'],
    )
    shipment_service: str = Field(
        description="订单配送服务级别。 [原字段 'ship_service_level']",
        examples=['Standard'],
        # - - - - - - - - - -
        validation_alias="ship_service_level",
    )
    shipment_carrier: str = Field(
        description="承运商代码。 [原字段 'carrier']",
        examples=['AMZN_US'],
        # - - - - - - - - - -
        validation_alias="carrier",
    )
    tracking_number: str = Field(
        description="追踪单号。",
        examples=['AAA000000000039'],
    )
    msku: str = Field(
        description="亚马逊SKU。 [原字段 'sku']",
        examples=['000-0-AAA-AA-00AA-0A0A-AA-ABM'],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    title: str = Field(
        description="商品标题。 [原字段 'product_name']",
        examples=['示例亚马逊商品 1'],
        # - - - - - - - - - -
        validation_alias="product_name",
    )
    shipped_qty: int = Field(
        description="本条货件商品的发货件数。 [原字段 'quantity_shipped']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="quantity_shipped",
    )
    sales_amt: FloatOrNone2Zero = Field(
        description="商品销售金额。 [原字段 'item_price']",
        examples=[29.98],
        # - - - - - - - - - -
        validation_alias="item_price",
    )
    sales_tax_amt: FloatOrNone2Zero = Field(
        description="商品销售金额税费。 [原字段 'item_tax']",
        examples=[1.71],
        # - - - - - - - - - -
        validation_alias="item_tax",
    )
    shipping_credits_amt: FloatOrNone2Zero = Field(
        description="买家支付运费金额。 [原字段 'shipping_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="shipping_price",
    )
    shipping_credits_tax_amt: FloatOrNone2Zero = Field(
        description="买家支付运费税费。 [原字段 'shipping_tax']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="shipping_tax",
    )
    giftwrap_credits_amt: FloatOrNone2Zero = Field(
        description="买家支付礼品包装费金额。 [原字段 'gift_wrap_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="gift_wrap_price",
    )
    giftwrap_credits_tax_amt: FloatOrNone2Zero = Field(
        description="买家支付礼品包装费税费。 [原字段 'gift_wrap_tax']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="gift_wrap_tax",
    )
    promotion_discount_amt: FloatOrNone2Zero = Field(
        description="卖家商品促销折扣金额。 [原字段 'item_promotion_discount']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="item_promotion_discount",
    )
    shipping_discount_amt: FloatOrNone2Zero = Field(
        description="卖家商品运费折扣金额。 [原字段 'ship_promotion_discount']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="ship_promotion_discount",
    )
    points_discount_amt: FloatOrNone2Zero = Field(
        description="日本站积分字段。 [原字段 'points_granted']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="points_granted",
    )
    currency_code: str = Field(
        description="货币代码。 [原字段 'currency']",
        examples=['USD'],
        # - - - - - - - - - -
        validation_alias="currency",
    )
    recipient_name: str = Field(
        description="收件人名称。",
        examples=[''],
    )
    recipient_phone: StrOrNone2Blank = Field(
        description="收件联系电话 [原字段 'ship_phone_number']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="ship_phone_number",
    )
    recipient_country_code: str = Field(
        description="收件国家代码。 [原字段 'ship_country']",
        examples=['US'],
        # - - - - - - - - - -
        validation_alias="ship_country",
    )
    recipient_state: str = Field(
        description="收件州/省。 [原字段 'ship_state']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="ship_state",
    )
    recipient_city: str = Field(
        description="收件城市。 [原字段 'ship_city']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="ship_city",
    )
    recipient_address1: str = Field(
        description="收件地址第一行。 [原字段 'ship_address_1']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="ship_address_1",
    )
    recipient_postcode: str = Field(
        description="收件邮编。 [原字段 'ship_postal_code']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="ship_postal_code",
    )
    buyer_name: str = Field(
        description="买家名称。",
        examples=[''],
    )
    buyer_email: str = Field(
        description="买家邮箱。",
        examples=[''],
    )
    buyer_phone: str = Field(
        description="买家电话。 [原字段 'buyer_phone_number']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="buyer_phone_number",
    )
    purchase_time_utc: str = Field(
        description="订单购买时间 (UTC时间)。 [原字段 'purchase_date']",
        examples=['2026-10-12T17:10:28+00:00'],
        # - - - - - - - - - -
        validation_alias="purchase_date",
    )
    payments_time_utc: str = Field(
        description="订单支付时间 (UTC时间)。 [原字段 'payments_date']",
        examples=['2026-10-20T17:54:34+00:00'],
        # - - - - - - - - - -
        validation_alias="payments_date",
    )
    shipment_time_utc: str = Field(
        description="订单发货时间 (UTC时间)。 [原字段 'shipment_date']",
        examples=['2026-10-20T17:54:34+00:00'],
        # - - - - - - - - - -
        validation_alias="shipment_date",
    )
    estimated_arrival_time_utc: str = Field(
        description="预计送达时间 (UTC时间)。 [原字段 'estimated_arrival_date']",
        examples=['2026-10-26T03:00:00+00:00'],
        # - - - - - - - - - -
        validation_alias="estimated_arrival_date",
    )
    report_time_utc: str = Field(
        description="报告数据时间 (UTC时间)。 [原字段 'reporting_date']",
        examples=['2026-10-20T20:54:41+00:00'],
        # - - - - - - - - - -
        validation_alias="reporting_date",
    )


class FbaOrders(ResponseV1):
    """亚马逊 FBA 源订单列表。"""

    data: list[FbaOrder] = Field(
        description="本页 FBA 订单的货件商品明细。",
        examples=[[
            {
                'amazon_order_id': '000-0000000-0000039',
                'amazon_order_item_id': '000000000000038',
                'fulfillment_channel': 'AFN',
                'shipment_id': 'Aaa0AAa1n',
                'shipment_item_id': 'AaaA0a0AA00bO',
                'shipment_service': 'Standard',
                'shipment_carrier': 'AMZN_US',
                'tracking_number': 'AAA000000000039',
                'msku': '000-0-AAA-AA-00AA-0A0A-AA-ABM',
                'title': '示例亚马逊商品 1',
                'shipped_qty': 1,
                'sales_amt': 29.98,
                'sales_tax_amt': 1.71,
                'shipping_credits_amt': 0.0,
                'shipping_credits_tax_amt': 0.0,
                'giftwrap_credits_amt': 0.0,
                'giftwrap_credits_tax_amt': 0.0,
                'promotion_discount_amt': 0.0,
                'shipping_discount_amt': 0.0,
                'points_discount_amt': 0.0,
                'currency_code': 'USD',
                'recipient_name': '',
                'recipient_phone': '',
                'recipient_country_code': 'US',
                'recipient_state': '',
                'recipient_city': '',
                'recipient_address1': '',
                'recipient_postcode': '',
                'buyer_name': '',
                'buyer_email': '',
                'buyer_phone': '',
                'purchase_time_utc': '2026-10-12T17:10:28+00:00',
                'payments_time_utc': '2026-10-20T17:54:34+00:00',
                'shipment_time_utc': '2026-10-20T17:54:34+00:00',
                'estimated_arrival_time_utc': '2026-10-26T03:00:00+00:00',
                'report_time_utc': '2026-10-20T20:54:41+00:00',
            },
        ]],
    )


# . FBA Replacement Orders -----------------------------------------------------------------------------------------------------
class FbaReplacementOrder(BaseModel):
    """亚马逊 FBA 换货商品明细。"""

    sid: int = Field(
        description="领星店铺ID。",
        examples=[91002],
    )
    order_hash: str = Field(
        description="订单哈希值，不是唯一键。",
        examples=['0aaaaaa0a0a0a000aaaaa0a00a000039'],
    )
    original_amazon_order_id: str = Field(
        description="原始亚马逊订单编号。",
        examples=['000-0000000-0000042'],
        # - - - - - - - - - -
        validation_alias="original_amazon_order_id",
    )
    original_fulfillment_center_id: str = Field(
        description="原始亚马逊配送中心代码。",
        examples=['BTR1'],
        # - - - - - - - - - -
        validation_alias="original_fulfillment_center_id",
    )
    replacement_amazon_order_id: str = Field(
        description="换货亚马逊订单编号。",
        examples=['000-0000000-0000043'],
    )
    replacement_fulfillment_center_id: str = Field(
        description="换货亚马逊配送中心代码。 [原字段 'fulfillment_center_id']",
        examples=['BTR1'],
        # - - - - - - - - - -
        validation_alias="fulfillment_center_id",
    )
    asin: str = Field(
        description="换货商品ASIN。",
        examples=['A00AAAAA1N'],
    )
    msku: str = Field(
        description="换货亚马逊SKU。 [原字段 'seller_sku']",
        examples=['000-00-AAAA-AA-00AA-0A0A-AA-ABM'],
        # - - - - - - - - - -
        validation_alias="seller_sku",
    )
    replacement_qty: int = Field(
        description="本条商品的换货件数。 [原字段 'quantity']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="quantity",
    )
    replacement_reason_code: int = Field(
        description="换货原因代码。",
        examples=[0],
    )
    replacement_reason_desc: str = Field(
        description="领星返回的换货原因说明。 [原字段 'replacement_reason_msg']",
        examples=['Other(其他)'],
        # - - - - - - - - - -
        validation_alias="replacement_reason_msg",
    )
    replacement_time: str = Field(
        description="换货时间，保留领星原始字符串，不补时区。 [原字段 'shipment_date']",
        examples=['2025-11-30 16:00:00'],
        # - - - - - - - - - -
        validation_alias="shipment_date",
    )
    sync_time_ts: int = Field(
        description="领星返回的数据同步时间戳，数字字符串转整数，不换算单位。 [原字段 'sync_time']",
        examples=[1635023008],
        # - - - - - - - - - -
        validation_alias="sync_time",
    )


class FbaReplacementOrders(ResponseV1):
    """亚马逊 FBA 换货源订单列表。"""

    data: list[FbaReplacementOrder] = Field(
        description="本页 FBA 换货商品明细。",
        examples=[[
            {
                'sid': 91002,
                'order_hash': '0aaaaaa0a0a0a000aaaaa0a00a000039',
                'original_amazon_order_id': '000-0000000-0000042',
                'original_fulfillment_center_id': 'BTR1',
                'replacement_amazon_order_id': '000-0000000-0000043',
                'replacement_fulfillment_center_id': 'BTR1',
                'asin': 'A00AAAAA1N',
                'msku': '000-00-AAAA-AA-00AA-0A0A-AA-ABM',
                'replacement_qty': 1,
                'replacement_reason_code': 0,
                'replacement_reason_desc': 'Other(其他)',
                'replacement_time': '2025-11-30 16:00:00',
                'sync_time_ts': 1635023008,
            },
        ]],
    )


# . FBA Return Orders ----------------------------------------------------------------------------------------------------------
class ReturnOrderTag(BaseModel):
    """亚马逊 FBA 退货单标签。"""

    tag_name: str = Field(
        description="退货业务标签的名称。",
        examples=[""],
    )
    tag_color: str = Field(
        description="退货业务标签的颜色。",
        examples=[""],
    )


class FbaReturnOrder(BaseModel):
    """亚马逊 FBA 退货订单商品明细。"""

    sid: int = Field(
        description="领星店铺ID。",
        examples=[91001],
    )
    amazon_order_id: str = Field(
        description="亚马逊订单编号。 [原字段 'order_id']",
        examples=['000-0000000-0000041'],
        # - - - - - - - - - -
        validation_alias="order_id",
    )
    fulfillment_center_id: str = Field(
        description="亚马逊配送中心代码。",
        examples=['PCW1'],
    )
    asin: str = Field(
        description="退货商品ASIN。",
        examples=['A0A0A00ABM'],
    )
    msku: str = Field(
        description="退货亚马逊SKU。 [原字段 'sku']",
        examples=['000-00-AAAA-AA-00AA-0A0A-AA-ABM'],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    lsku: str = Field(
        description="退货领星本地SKU。 [原字段 'local_sku']",
        examples=['000-00-AAAA-AA-00AA-0A0A-AA-ABM'],
        # - - - - - - - - - -
        validation_alias="local_sku",
    )
    fnsku: str = Field(
        description="退货亚马逊FNSKU。",
        examples=['A000000ABO'],
    )
    title: str = Field(
        description="退货商品标题。 [原字段 'product_name']",
        examples=['示例亚马逊商品 1'],
        # - - - - - - - - - -
        validation_alias="product_name",
    )
    return_qty: int = Field(
        description="本条商品明细的退货件数。 [原字段 'quantity']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="quantity",
    )
    return_status: str = Field(
        description="退货状态。 [原字段 'status']",
        examples=['Unit returned to inventory'],
        # - - - - - - - - - -
        validation_alias="status",
    )
    return_reason: str = Field(
        description="退货原因。 [原字段 'reason']",
        examples=['UNDELIVERABLE_UNKNOWN'],
        # - - - - - - - - - -
        validation_alias="reason",
    )
    disposition: str = Field(
        description="退回商品的库存状态分类，不是退货流程状态。 [原字段 'detailed_disposition']",
        examples=['SELLABLE'],
        # - - - - - - - - - -
        validation_alias="detailed_disposition",
    )
    lpn_number: str = Field(
        description="退货商品的 LPN 编号，与业务标签分开。 [原字段 'license_plate_number']",
        examples=['AAAAA000000038'],
        # - - - - - - - - - -
        validation_alias="license_plate_number",
    )
    return_note: str = Field(
        description="退货备注。 [原字段 'remark']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="remark",
    )
    customer_comments: str = Field(
        description="买家评论。",
        examples=[''],
    )
    tags: list[ReturnOrderTag] = Field(
        description="退货标签。 [原字段 'tag']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="tag",
    )
    purchase_time_utc: str = Field(
        description="订单购买时间 (UTC时间)。 [原字段 'purchase_date']",
        examples=['2025-07-09T21:54:01Z'],
        # - - - - - - - - - -
        validation_alias="purchase_date",
    )
    purchase_date_loc: str = Field(
        description="订单购买日期 (本地日期)。 [原字段 'purchase_date_locale']",
        examples=['2025-07-09'],
        # - - - - - - - - - -
        validation_alias="purchase_date_locale",
    )
    return_time: str = Field(
        description="退货时间，保留领星返回的时区偏移。 [原字段 'return_date']",
        examples=['2025-08-07T01:57:29+01:00'],
        # - - - - - - - - - -
        validation_alias="return_date",
    )
    return_date_loc: str = Field(
        description="领星单独返回的站点退货日期，不从退货时间换算。 [原字段 'return_date_locale']",
        examples=['2025-08-06'],
        # - - - - - - - - - -
        validation_alias="return_date_locale",
    )
    update_time_cn: str = Field(
        description="数据最后修改时间 (北京时间)。 [原字段 'gmt_modified']",
        examples=['2026-10-03 12:44:11'],
        # - - - - - - - - - -
        validation_alias="gmt_modified",
    )


class FbaReturnOrders(ResponseV1):
    """亚马逊 FBA 退货源订单列表。"""

    data: list[FbaReturnOrder] = Field(
        description="本页 FBA 订单的退货商品明细。",
        examples=[[
            {
                'sid': 91001,
                'amazon_order_id': '000-0000000-0000041',
                'fulfillment_center_id': 'PCW1',
                'asin': 'A0A0A00ABM',
                'msku': '000-00-AAAA-AA-00AA-0A0A-AA-ABM',
                'lsku': '000-00-AAAA-AA-00AA-0A0A-AA-ABM',
                'fnsku': 'A000000ABO',
                'title': '示例亚马逊商品 1',
                'return_qty': 1,
                'return_status': 'Unit returned to inventory',
                'return_reason': 'UNDELIVERABLE_UNKNOWN',
                'disposition': 'SELLABLE',
                'lpn_number': 'AAAAA000000038',
                'return_note': '',
                'customer_comments': '',
                'tags': [],
                'purchase_time_utc': '2025-07-09T21:54:01Z',
                'purchase_date_loc': '2025-07-09',
                'return_time': '2025-08-07T01:57:29+01:00',
                'return_date_loc': '2025-08-06',
                'update_time_cn': '2026-10-03 12:44:11',
            },
        ]],
    )


# . FBA Shipments --------------------------------------------------------------------------------------------------------------
class FbaShipment(BaseModel):
    """亚马逊 FBA 发货报表中的一条商品明细。"""

    sid: int = Field(
        description="领星店铺 ID",
        examples=[90001],
    )
    amazon_order_id: str = Field(
        description="亚马逊订单编号",
        examples=["000-0000000-0000001"],
    )
    amazon_order_item_id: str = Field(
        description="亚马逊订单商品编号",
        examples=["000000000000002"],
    )
    merchant_order_id: str = Field(
        description="商家订单编号",
        examples=[""],
    )
    merchant_order_item_id: str = Field(
        description="商家订单商品编号",
        examples=[""],
    )
    sales_channel: str = Field(
        description="销售渠道 (如: \"amazon.com\")",
        examples=["amazon.com"],
    )
    fulfillment_channel: str = Field(
        description="配送方式 (AFN 或 MFN)",
        examples=["AFN"],
    )
    fulfillment_center_id: str = Field(
        description="亚马逊配送中心代码",
        examples=["ATL2"],
    )
    shipment_id: str = Field(
        description="亚马逊货件编号",
        examples=["AaA0aA00c"],
    )
    shipment_item_id: str = Field(
        description="亚马逊货件商品编号",
        examples=["AAaaa00aAA0aB"],
    )
    shipment_service: str = Field(
        description="订单配送服务级别 [原字段 'ship_service_level']",
        examples=["Standard"],
        # - - - - - - - - - -
        validation_alias="ship_service_level",
    )
    shipment_carrier: str = Field(
        description="承运商代码 [原字段 'carrier']",
        examples=["USPS"],
        # - - - - - - - - - -
        validation_alias="carrier",
    )
    tracking_number: str = Field(
        description="追踪单号",
        examples=["0000000000000000000001"],
    )
    msku: str = Field(
        description="亚马逊 SKU",
        examples=["000-0-AAA-AA-00AA-0A0A-AA-AAB"],
    )
    lsku: str = Field(
        description="领星本地 SKU [原字段 'local_sku']",
        examples=["000-0-AAA-AA-00AA-0A0A-AA-AAB"],
        # - - - - - - - - - -
        validation_alias="local_sku",
    )
    product_name: str = Field(
        description="领星产品名称 [原字段 'local_name']",
        examples=["示例商品 001"],
        # - - - - - - - - - -
        validation_alias="local_name",
    )
    title: str = Field(
        description="商品标题 [原字段 'product_name']",
        examples=["示例商品 001"],
        # - - - - - - - - - -
        validation_alias="product_name",
    )
    shipped_qty: int = Field(
        description="发货商品数量 [原字段 'quantity_shipped']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="quantity_shipped",
    )
    sales_amt: FloatOrNone2Zero = Field(
        description="商品销售金额 [原字段 'item_price']",
        examples=[29.98],
        # - - - - - - - - - -
        validation_alias="item_price",
    )
    sales_tax_amt: FloatOrNone2Zero = Field(
        description="商品销售金额税费 [原字段 'item_tax']",
        examples=[1.57],
        # - - - - - - - - - -
        validation_alias="item_tax",
    )
    shipping_credits_amt: FloatOrNone2Zero = Field(
        description="买家支付运费金额 [原字段 'shipping_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="shipping_price",
    )
    shipping_credits_tax_amt: FloatOrNone2Zero = Field(
        description="买家支付运费税费 [原字段 'shipping_tax']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="shipping_tax",
    )
    giftwrap_credits_amt: FloatOrNone2Zero = Field(
        description="买家支付礼品包装费金额 [原字段 'gift_wrap_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="gift_wrap_price",
    )
    giftwrap_credits_tax_amt: FloatOrNone2Zero = Field(
        description="买家支付礼品包装费税费 [原字段 'gift_wrap_tax']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="gift_wrap_tax",
    )
    promotion_discount_amt: FloatOrNone2Zero = Field(
        description="卖家商品促销折扣金额 [原字段 'item_promotion_discount']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="item_promotion_discount",
    )
    shipping_discount_amt: FloatOrNone2Zero = Field(
        description="卖家商品运费折扣金额 [原字段 'ship_promotion_discount']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="ship_promotion_discount",
    )
    points_discount_amt: FloatOrNone2Zero = Field(
        description="亚马逊积分抵付款金额 (日本站) [原字段 'points_granted']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="points_granted",
    )
    currency_code: str = Field(
        description="货币代码 [原字段 'currency']",
        examples=["USD"],
        # - - - - - - - - - -
        validation_alias="currency",
    )
    recipient_name: str = Field(
        description="收件人名称",
        examples=[""],
    )
    recipient_phone: StrOrNone2Blank = Field(
        description="收件联系电话 [原字段 'ship_phone_number']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="ship_phone_number",
    )
    recipient_country_code: str = Field(
        description="收件国家代码 [原字段 'ship_country']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="ship_country",
    )
    recipient_state: str = Field(
        description="收件州/省 [原字段 'ship_state']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="ship_state",
    )
    recipient_city: str = Field(
        description="收件城市 [原字段 'ship_city']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="ship_city",
    )
    recipient_address1: str = Field(
        description="收件地址1 [原字段 'ship_address_1']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="ship_address_1",
    )
    recipient_address2: str = Field(
        description="收件地址2 [原字段 'ship_address_2']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="ship_address_2",
    )
    recipient_address3: str = Field(
        description="收件地址3 [原字段 'ship_address_3']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="ship_address_3",
    )
    recipient_postcode: str = Field(
        description="收件邮编 [原字段 'ship_postal_code']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="ship_postal_code",
    )
    buyer_name: str = Field(
        description="买家名称",
        examples=[""],
    )
    buyer_email: str = Field(
        description="买家邮箱",
        examples=[""],
    )
    buyer_phone: str = Field(
        description="买家电话 [原字段 'buyer_phone_number']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="buyer_phone_number",
    )
    billing_country_code: str = Field(
        description="账单国家代码 [原字段 'bill_country']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="bill_country",
    )
    billing_state: str = Field(
        description="账单州/省 [原字段 'bill_state']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="bill_state",
    )
    billing_city: str = Field(
        description="账单城市 [原字段 'bill_city']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="bill_city",
    )
    billing_address1: str = Field(
        description="账单地址1 [原字段 'bill_address_1']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="bill_address_1",
    )
    billing_address2: str = Field(
        description="账单地址2 [原字段 'bill_address_2']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="bill_address_2",
    )
    billing_address3: str = Field(
        description="账单地址3 [原字段 'bill_address_3']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="bill_address_3",
    )
    billing_postcode: str = Field(
        description="账单邮编 [原字段 'bill_postal_code']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="bill_postal_code",
    )
    purchase_time_utc: str = Field(
        description="订单购买时间 (UTC时间) [原字段 'purchase_date']",
        examples=["2026-10-16T14:06:41+00:00"],
        # - - - - - - - - - -
        validation_alias="purchase_date",
    )
    purchase_time_loc: str = Field(
        description="订单购买时间（站点时间） [原字段 'purchase_date_locale']",
        examples=["2026-10-16T07:06:41-07:00"],
        # - - - - - - - - - -
        validation_alias="purchase_date_locale",
    )
    payments_time_utc: str = Field(
        description="订单付款时间 (UTC时间) [原字段 'payments_date']",
        examples=["2026-10-23T21:58:46+00:00"],
        # - - - - - - - - - -
        validation_alias="payments_date",
    )
    payments_time_loc: str = Field(
        description="订单付款时间（站点时间） [原字段 'payments_date_locale']",
        examples=["2026-10-23T14:58:46-07:00"],
        # - - - - - - - - - -
        validation_alias="payments_date_locale",
    )
    shipment_time_utc: str = Field(
        description="发货时间（UTC） [原字段 'shipment_date']",
        examples=["2026-10-23T21:05:45+00:00"],
        # - - - - - - - - - -
        validation_alias="shipment_date",
    )
    shipment_time_loc: str = Field(
        description="订单发货时间（站点时间） [原字段 'shipment_date_locale']",
        examples=["2026-10-23T14:05:45-07:00"],
        # - - - - - - - - - -
        validation_alias="shipment_date_locale",
    )
    estimated_arrival_time_utc: str = Field(
        description="预计送达时间（UTC） [原字段 'estimated_arrival_date']",
        examples=["2026-10-27T03:00:00+00:00"],
        # - - - - - - - - - -
        validation_alias="estimated_arrival_date",
    )
    estimated_arrival_date_loc: str = Field(
        description="预计送达日期（站点当地日期） [原字段 'estimated_arrival_date_locale']",
        examples=["2026-10-26"],
        # - - - - - - - - - -
        validation_alias="estimated_arrival_date_locale",
    )
    report_time_utc: str = Field(
        description="报告数据时间 (UTC时间) [原字段 'reporting_date']",
        examples=["2026-10-23T22:05:51+00:00"],
        # - - - - - - - - - -
        validation_alias="reporting_date",
    )
    report_time_loc: str = Field(
        description="报告数据时间（站点时间） [原字段 'reporting_date_locale']",
        examples=["2026-10-23T15:05:51-07:00"],
        # - - - - - - - - - -
        validation_alias="reporting_date_locale",
    )


class FbaShipments(ResponseV1):
    """亚马逊 FBA 发货报表结果。"""

    data: list[FbaShipment] = Field(
        description="本页的 FBA 发货明细，每条记录对应一个货件商品。",
        examples=[
            [
                {
                    "sid": 90001,
                    "amazon_order_id": "000-0000000-0000001",
                    "amazon_order_item_id": "000000000000002",
                    "merchant_order_id": "",
                    "merchant_order_item_id": "",
                    "sales_channel": "amazon.com",
                    "fulfillment_channel": "AFN",
                    "fulfillment_center_id": "ATL2",
                    "shipment_id": "AaA0aA00c",
                    "shipment_item_id": "AAaaa00aAA0aB",
                    "shipment_service": "Standard",
                    "shipment_carrier": "USPS",
                    "tracking_number": "0000000000000000000001",
                    "msku": "000-0-AAA-AA-00AA-0A0A-AA-AAB",
                    "lsku": "000-0-AAA-AA-00AA-0A0A-AA-AAB",
                    "product_name": "示例商品 001",
                    "title": "示例商品 001",
                    "shipped_qty": 1,
                    "sales_amt": 29.98,
                    "sales_tax_amt": 1.57,
                    "shipping_credits_amt": 0.0,
                    "shipping_credits_tax_amt": 0.0,
                    "giftwrap_credits_amt": 0.0,
                    "giftwrap_credits_tax_amt": 0.0,
                    "promotion_discount_amt": 0.0,
                    "shipping_discount_amt": 0.0,
                    "points_discount_amt": 0.0,
                    "currency_code": "USD",
                    "recipient_name": "",
                    "recipient_phone": "",
                    "recipient_country_code": "",
                    "recipient_state": "",
                    "recipient_city": "",
                    "recipient_address1": "",
                    "recipient_address2": "",
                    "recipient_address3": "",
                    "recipient_postcode": "",
                    "buyer_name": "",
                    "buyer_email": "",
                    "buyer_phone": "",
                    "billing_country_code": "",
                    "billing_state": "",
                    "billing_city": "",
                    "billing_address1": "",
                    "billing_address2": "",
                    "billing_address3": "",
                    "billing_postcode": "",
                    "purchase_time_utc": "2026-10-16T14:06:41+00:00",
                    "purchase_time_loc": "2026-10-16T07:06:41-07:00",
                    "payments_time_utc": "2026-10-23T21:58:46+00:00",
                    "payments_time_loc": "2026-10-23T14:58:46-07:00",
                    "shipment_time_utc": "2026-10-23T21:05:45+00:00",
                    "shipment_time_loc": "2026-10-23T14:05:45-07:00",
                    "estimated_arrival_time_utc": "2026-10-27T03:00:00+00:00",
                    "estimated_arrival_date_loc": "2026-10-26",
                    "report_time_utc": "2026-10-23T22:05:51+00:00",
                    "report_time_loc": "2026-10-23T15:05:51-07:00",
                },
            ],
        ],
    )


# . FBM Return Orders ----------------------------------------------------------------------------------------------------------
class FbmReturnOrder(BaseModel):
    """亚马逊 FBM 退货报表中的一条明细。"""

    sid: int = Field(
        description="领星店铺 ID。",
        examples=[95002],
    )
    seller_name: str = Field(
        description="领星店铺名称。",
        examples=['示例店铺 95002'],
    )
    country: str = Field(
        description="店铺所在国家名称，不是国家代码。",
        examples=['美国'],
    )
    amazon_order_id: str = Field(
        description="亚马逊订单编号 [原字段 'order_id']",
        examples=['000-0000000-0000001'],
        # - - - - - - - - - -
        validation_alias="order_id",
    )
    return_record_id: int = Field(
        description="领星 FBM 退货记录 ID，不是亚马逊订单号；本接口不支持用此 ID 筛选，也不保证全局唯一 [原字段 'id']",
        examples=[100000000000],
        # - - - - - - - - - -
        validation_alias="id",
    )
    order_hash: str = Field(
        description="领星返回的订单哈希值，不作为全局唯一键。",
        examples=['a0aa0a0aa0000a0000a0a00aa0a0aa0c'],
    )
    is_prime: str = Field(
        description="是否为 Prime 订单；Y 表示是，N 表示否。",
        examples=['N'],
    )
    asin: str = Field(
        description="商品ASIN。",
        examples=['A0A0AAAAAB'],
    )
    msku: str = Field(
        description="亚马逊SKU [原字段 'seller_sku']",
        examples=['000-00-AA-00-0A0A-AB'],
        # - - - - - - - - - -
        validation_alias="seller_sku",
    )
    lsku: str = Field(
        description="领星本地SKU [原字段 'local_sku']",
        examples=['000-00-AA-00-0A0A-AB'],
        # - - - - - - - - - -
        validation_alias="local_sku",
    )
    product_name: str = Field(
        description="领星产品名称 [原字段 'local_name']",
        examples=['示例商品 001'],
        # - - - - - - - - - -
        validation_alias="local_name",
    )
    brand: str = Field(
        description="品牌名称 [原字段 'brand_title']",
        examples=['示例品牌 001'],
        # - - - - - - - - - -
        validation_alias="brand_title",
    )
    title: str = Field(
        description="亚马逊商品标题 [原字段 'item_name']",
        examples=['示例商品标题 001'],
        # - - - - - - - - - -
        validation_alias="item_name",
    )
    category: str = Field(
        description="商品分类路径 [原字段 'category_title_path']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="category_title_path",
    )
    asin_url: str = Field(
        description="亚马逊商品详情页链接。",
        examples=['https://product.example.invalid/dp/A0A0AAAAAB'],
    )
    image_url: str = Field(
        description="商品图片链接 [原字段 'pic_url']",
        examples=['https://image.example.invalid/product-001.jpg'],
        # - - - - - - - - - -
        validation_alias="pic_url",
    )
    order_qty: int = Field(
        description="原订单的商品数量 [原字段 'order_quantity']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="order_quantity",
    )
    return_qty: int = Field(
        description="该退货明细的商品数量 [原字段 'return_quantity']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="return_quantity",
    )
    currency_code: str = Field(
        description="货币代码。",
        examples=['USD'],
    )
    order_amt: float = Field(
        description="领星返回的订单金额 [原字段 'order_amount']",
        examples=[169.73],
        # - - - - - - - - - -
        validation_alias="order_amount",
    )
    refund_amt: float = Field(
        description="领星返回的退款金额 [原字段 'refunded_amount']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="refunded_amount",
    )
    invoice_number: str = Field(
        description="发票编号。",
        examples=[''],
    )
    return_status: str = Field(
        description="退货状态。",
        examples=['Approved'],
    )
    return_type: str = Field(
        description="退货类型。",
        examples=['C-Returns'],
    )
    return_reason: str = Field(
        description="退货原因。",
        examples=['CR-ORDERED_WRONG_ITEM(客户退货-订购错误商品)'],
    )
    return_resolution: str = Field(
        description="退货解决方案 [原字段 'resolution']",
        examples=['StandardRefund'],
        # - - - - - - - - - -
        validation_alias="resolution",
    )
    return_note: str = Field(
        description="退货备注 [原字段 'remark']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="remark",
    )
    tags: list[ReturnOrderTag] = Field(
        description="退货业务标签列表；SDK 标签对象返回名称和颜色 [原字段 'tag_type_ids']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="tag_type_ids",
    )
    rma_number: str = Field(
        description="退货授权编号（RMA） [原字段 'rma_id']",
        examples=['AaAA0aaAAAAB'],
        # - - - - - - - - - -
        validation_alias="rma_id",
    )
    rma_provider: str = Field(
        description="退货授权编号的提供方 [原字段 'rma_id_provider']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="rma_id_provider",
    )
    return_carrier: str = Field(
        description="退货承运商，不是原订单的配送承运商。",
        examples=['UPS'],
        # - - - - - - - - - -
        validation_alias="return_carrier",
    )
    tracking_number: str = Field(
        description="退货运单跟踪号 [原字段 'tracking_id']",
        examples=['0AA000A00000000002'],
        # - - - - - - - - - -
        validation_alias="tracking_id",
    )
    label_type: str = Field(
        description="退货面单类型。",
        examples=['AmazonPrePaidLabel'],
    )
    label_cost: float = Field(
        description="退货面单费用金额",
        examples=[16.6],
        # - - - - - - - - - -
        validation_alias="label_cost",
    )
    label_payer: str = Field(
        description="退货面单费用的支付方。",
        examples=['Customer'],
    )
    is_within_policy: str = Field(
        description="是否在退货政策范围内；Y 表示是，N 表示否 [原字段 'in_policy']",
        examples=['Y'],
        # - - - - - - - - - -
        validation_alias="in_policy",
    )
    is_a_to_z_claim: str = Field(
        description="是否标记 A-to-Z 索赔；Y 表示是，N 表示否 [原字段 'a_to_z_claim']",
        examples=['N'],
        # - - - - - - - - - -
        validation_alias="a_to_z_claim",
    )
    safet_claim_id: str = Field(
        description="SAFE-T 索赔编号。",
        examples=[''],
    )
    safet_claim_reason: str = Field(
        description="SAFE-T 索赔原因 [原字段 'safet_action_reason']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="safet_action_reason",
    )
    safet_claim_state: str = Field(
        description="SAFE-T 索赔状态。",
        examples=[''],
    )
    safet_claim_reimbursement_amt: FloatOrNone2Zero = Field(
        description="SAFE-T 索赔赔付金额；领星返回空字符串或 null 时 SDK 输出 0.0，不代表实际赔付为零 [原字段 'safet_claim_reimbursement_amount']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="safet_claim_reimbursement_amount",
    )
    safet_claim_time: str = Field(
        description="SAFE-T 索赔创建时间 [原字段 'safet_claim_creation_time']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="safet_claim_creation_time",
    )
    order_date: str = Field(
        description="下单日期，格式为 YYYY-MM-DD。",
        examples=['2026-06-04'],
    )
    return_date: str = Field(
        description="退货日期，格式为 YYYY-MM-DD。",
        examples=['2026-06-10'],
    )
    return_delivery_date: str = Field(
        description="退货包裹送达日期；有值时为 YYYY-MM-DD。",
        examples=['2026-06-12'],
    )
    sync_time_ts: int = Field(
        description="领星返回的数据同步时间戳，保留原始整数；0 不作为有效同步日期 [原字段 'sync_time']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="sync_time",
    )


class FbmReturnOrders(ResponseV1):
    """亚马逊 FBM 退货报表查询结果。"""

    data: list[FbmReturnOrder] = Field(
        description="本页的 FBM 退货明细列表。",
        examples=[
            [
                {
                    'sid': 95002,
                    'seller_name': '示例店铺 95002',
                    'country': '美国',
                    'amazon_order_id': '000-0000000-0000001',
                    'return_record_id': 100000000000,
                    'order_hash': 'a0aa0a0aa0000a0000a0a00aa0a0aa0c',
                    'is_prime': 'N',
                    'asin': 'A0A0AAAAAB',
                    'msku': '000-00-AA-00-0A0A-AB',
                    'lsku': '000-00-AA-00-0A0A-AB',
                    'product_name': '示例商品 001',
                    'brand': '示例品牌 001',
                    'title': '示例商品标题 001',
                    'category': '',
                    'asin_url': 'https://product.example.invalid/dp/A0A0AAAAAB',
                    'image_url': 'https://image.example.invalid/product-001.jpg',
                    'order_qty': 1,
                    'return_qty': 1,
                    'currency_code': 'USD',
                    'order_amt': 169.73,
                    'refund_amt': 0.0,
                    'invoice_number': '',
                    'return_status': 'Approved',
                    'return_type': 'C-Returns',
                    'return_reason': 'CR-ORDERED_WRONG_ITEM(客户退货-订购错误商品)',
                    'return_resolution': 'StandardRefund',
                    'return_note': '',
                    'tags': [],
                    'rma_number': 'AaAA0aaAAAAB',
                    'rma_provider': '',
                    'return_carrier': 'UPS',
                    'tracking_number': '0AA000A00000000002',
                    'label_type': 'AmazonPrePaidLabel',
                    'label_cost': 16.6,
                    'label_payer': 'Customer',
                    'is_within_policy': 'Y',
                    'is_a_to_z_claim': 'N',
                    'safet_claim_id': '',
                    'safet_claim_reason': '',
                    'safet_claim_state': '',
                    'safet_claim_reimbursement_amt': 0.0,
                    'safet_claim_time': '',
                    'order_date': '2026-06-04',
                    'return_date': '2026-06-10',
                    'return_delivery_date': '2026-06-12',
                    'sync_time_ts': 0,
                },
            ],
        ],
    )


# FBA 库存数据 -------------------------------------------------------------------------------------------------------------------
# . FBA Removal Orders ---------------------------------------------------------------------------------------------------------
class FbaRemovalOrder(BaseModel):
    """亚马逊 FBA 移除订单中的一条商品明细。"""

    # 店铺与站点
    sid: int = Field(
        description="移除订单归属的领星店铺 ID；0 表示尚未确定归属店铺",
        examples=[90002],
    )
    seller_id: str = Field(
        description="亚马逊卖家 ID",
        examples=["AAAA0AAA000AB"],
    )
    region: str = Field(
        description="站点区域",
        examples=["na"],
    )
    country_code: str = Field(
        description="站点国家代码",
        examples=["CA"],
    )

    # 商品与库存属性
    msku: str = Field(
        description="亚马逊卖家 SKU [原字段 'sku']",
        examples=["000-00-AAAA-AA-00AA-0A0A-AA-AAC"],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    fnsku: str = Field(
        description="亚马逊 FNSKU",
        examples=["A000A000A2"],
    )
    lsku: str = Field(
        description="领星本地 SKU [原字段 'local_sku']",
        examples=["000-00-AAAA-AA-00AA-0A0A-AA-AAC"],
        # - - - - - - - - - -
        validation_alias="local_sku",
    )
    product_name: str = Field(
        description="领星商品名称 [原字段 'local_name']",
        examples=["示例商品 002"],
        # - - - - - - - - - -
        validation_alias="local_name",
    )
    disposition: str = Field(
        description="被移除库存的属性，例如 Sellable",
        examples=["Sellable"],
    )

    # 移除订单
    removal_order_id: str = Field(
        description="移除订单编号 [原字段 'order_id']",
        examples=["0A0 1"],
        # - - - - - - - - - -
        validation_alias="order_id",
    )
    removal_order_type: str = Field(
        description="移除订单类型，例如 Return 或 Disposal [原字段 'order_type']",
        examples=["Return"],
        # - - - - - - - - - -
        validation_alias="order_type",
    )
    removal_order_status: str = Field(
        description="移除订单状态 [原字段 'order_status']",
        examples=["Completed"],
        # - - - - - - - - - -
        validation_alias="order_status",
    )
    request_time: str = Field(
        description="提交移除申请的时间，含时区偏移 [原字段 'request_date']",
        examples=["2026-11-02T20:30:02-06:00"],
        # - - - - - - - - - -
        validation_alias="request_date",
    )
    update_time: str = Field(
        description="订单最近更新的时间，含时区偏移 [原字段 'last_updated_date']",
        examples=["2026-11-09T13:15:13-06:00"],
        # - - - - - - - - - -
        validation_alias="last_updated_date",
    )

    # 数量
    processing_qty: int = Field(
        description="处理中件数 [原字段 'in_process_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="in_process_quantity",
    )
    shipped_qty: int = Field(
        description="已发货件数 [原字段 'shipped_quantity']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="shipped_quantity",
    )
    disposed_qty: int = Field(
        description="已处置件数 [原字段 'disposed_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="disposed_quantity",
    )
    cancelled_qty: int = Field(
        description="已取消件数 [原字段 'cancelled_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="cancelled_quantity",
    )
    requested_qty: int = Field(
        description="移除申请件数 [原字段 'requested_quantity']。对账公式：requested_qty = processing_qty + shipped_qty + disposed_qty + cancelled_qty。",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="requested_quantity",
    )

    # 费用与币种
    removal_fee: float = Field(
        description="本条移除订单商品明细的总移除费",
        examples=[0.36],
    )
    currency_code: str = Field(
        description="移除费用的币种代码 [原字段 'currency']",
        examples=["CAD"],
        # - - - - - - - - - -
        validation_alias="currency",
    )

    # 配送地址
    ship_to_address: str = Field(
        description="退回货物的收件地址 [原字段 'address_detail']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="address_detail",
    )


class FbaRemovalOrders(ResponseV1):
    """亚马逊 FBA 移除订单查询结果。"""

    data: list[FbaRemovalOrder] = Field(
        description="本页的 FBA 移除订单商品明细。",
        examples=[
            [
                {
                    "sid": 90002,
                    "seller_id": "AAAA0AAA000AB",
                    "region": "na",
                    "country_code": "CA",
                    "msku": "000-00-AAAA-AA-00AA-0A0A-AA-AAC",
                    "fnsku": "A000A000A2",
                    "lsku": "000-00-AAAA-AA-00AA-0A0A-AA-AAC",
                    "product_name": "示例商品 002",
                    "disposition": "Sellable",
                    "removal_order_id": "0A0 1",
                    "removal_order_type": "Return",
                    "removal_order_status": "Completed",
                    "request_time": "2026-11-02T20:30:02-06:00",
                    "update_time": "2026-11-09T13:15:13-06:00",
                    "processing_qty": 0,
                    "shipped_qty": 1,
                    "disposed_qty": 0,
                    "cancelled_qty": 0,
                    "requested_qty": 1,
                    "removal_fee": 0.36,
                    "currency_code": "CAD",
                    "ship_to_address": "",
                },
            ],
        ],
    )


# . FBA Removal Shipments ------------------------------------------------------------------------------------------------------
class FbaRemovalShipmentSeller(BaseModel):
    """亚马逊FBA移除货件店铺信息"""

    mid: int = Field(
        description="领星站点 ID",
        examples=[2],
    )
    sid: int = Field(
        description="领星店铺 ID",
        examples=[90004],
    )
    seller_name: str = Field(
        description="领星店铺名称 [原字段 'name']",
        examples=["示例名称 002"],
        # - - - - - - - - - -
        validation_alias="name",
    )
    country: str = Field(
        description="站点国家名称 [原字段 'marketplace']",
        examples=["加拿大"],
        # - - - - - - - - - -
        validation_alias="marketplace",
    )


class FbaRemovalShipmentProduct(BaseModel):
    """亚马逊FBA移除货件商品信息"""

    lsku: str = Field(
        description="领星本地 SKU [原字段 'local_sku']",
        examples=["000-00-AAAA-AA-00AA-0A0A-AA-AAB"],
        # - - - - - - - - - -
        validation_alias="local_sku",
    )
    product_name: str = Field(
        description="领星产品名称 [原字段 'local_name']",
        examples=["示例名称 003"],
        # - - - - - - - - - -
        validation_alias="local_name",
    )


class FbaRemovalShipmentShipToAddress(BaseModel):
    """亚马逊FBA移除货件收件地址"""

    country_code: str = Field(
        description="国家代码 [原字段 'ship_country']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="ship_country",
    )
    state: str = Field(
        description="州/省 [原字段 'ship_state']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="ship_state",
    )
    city: str = Field(
        description="城市 [原字段 'ship_city']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="ship_city",
    )
    county: str = Field(
        description="县/郡",
        examples=[""],
    )
    district: str = Field(
        description="区/镇",
        examples=[""],
    )
    address: str = Field(
        description="详细地址",
        examples=[""],
    )
    address_line1: str = Field(
        description="地址行1",
        examples=[""],
    )
    address_line2: str = Field(
        description="地址行2",
        examples=[""],
    )
    address_line3: str = Field(
        description="地址行3",
        examples=[""],
    )
    postcode: str = Field(
        description="邮编 [原字段 'ship_postal_code']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="ship_postal_code",
    )
    name: str = Field(
        description="收件人名称",
        examples=[""],
    )
    phone: str = Field(
        description="收件人电话",
        examples=[""],
    )


class FbaRemovalShipment(BaseModel):
    """亚马逊FBA移除货件"""

    # 店铺与站点
    sid: int = Field(
        description="领星店铺 ID",
        examples=[90004],
    )
    mid: IntOrNone2Zero = Field(
        description="领星站点 ID",
        examples=[2],
    )
    country: StrOrNone2Blank = Field(
        description="站点国家名称 [原字段 'marketplace']",
        examples=["加拿大"],
        # - - - - - - - - - -
        validation_alias="marketplace",
    )
    seller_id: str = Field(
        description="亚马逊卖家 ID",
        examples=["AAAA0AAA000AD"],
    )
    seller_account_name: str = Field(
        description="领星店铺帐号名称",
        examples=["示例名称 002"],
    )
    sellers: list[FbaRemovalShipmentSeller] = Field(
        description="店铺信息列表 [原字段 'seller_name']",
        examples=[
            [
                {
                    "mid": 2,
                    "sid": 90004,
                    "seller_name": "示例名称 002",
                    "country": "加拿大"
                }
            ]
        ],
        # - - - - - - - - - -
        validation_alias="seller_name",
    )

    # 商品与库存属性
    msku: str = Field(
        description="亚马逊 SKU [原字段 'sku']",
        examples=["000-00-AAAA-AA-00AA-0A0A-AA-AAB"],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    fnsku: str = Field(
        description="亚马逊FNSKU",
        examples=["A000A000AE"],
    )
    products: list[FbaRemovalShipmentProduct] = Field(
        description="商品信息列表 [原字段 'local_info']",
        examples=[
            [
                {
                    "lsku": "000-00-AAAA-AA-00AA-0A0A-AA-AAB",
                    "product_name": "示例名称 003"
                }
            ]
        ],
        # - - - - - - - - - -
        validation_alias="local_info",
    )
    disposition: str = Field(
        description="被移除库存的属性，例如 Sellable 或 Unsellable",
        examples=["Sellable"],
    )

    # 移除订单
    removal_order_id: str = Field(
        description="移除订单编号 [原字段 'order_id']",
        examples=["AA 4"],
        # - - - - - - - - - -
        validation_alias="order_id",
    )
    removal_order_type: str = Field(
        description="移除订单类型",
        examples=["Return"],
        # - - - - - - - - - -
        validation_alias="removal_order_type",
    )
    request_time: str = Field(
        description="提交移除申请的时间，含时区偏移 [原字段 'request_date']",
        examples=["2026-11-02T18:29:14-08:00"],
        # - - - - - - - - - -
        validation_alias="request_date",
    )

    # 货件明细标识
    uuid: str = Field(
        description="货件业务标识，与 uuid_seq 一起识别一条移除货件明细 [原字段 'uuid_new']",
        examples=["00a00aaa00aaa00a0aaaaaaa0000a0a2"],
        # - - - - - - - - - -
        validation_alias="uuid_new",
    )
    uuid_seq: int = Field(
        description="同一货件业务标识下的明细序号 [原字段 'uuid_num_new']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="uuid_num_new",
    )

    # 发货与物流
    shipped_qty: int = Field(
        description="已发货商品数量 [原字段 'shipped_quantity']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="shipped_quantity",
    )
    shipment_time: str = Field(
        description="实际发货时间，含时区偏移 [原字段 'shipment_date']",
        examples=["2026-11-05T11:29:08-08:00"],
        # - - - - - - - - - -
        validation_alias="shipment_date",
    )
    shipment_time_ts: int = Field(
        description="同一发货时间的 Unix 时间戳，单位为秒 [原字段 'shipment_date_timestamp']",
        examples=[1793906948],
        # - - - - - - - - - -
        validation_alias="shipment_date_timestamp",
    )
    carrier: str = Field(
        description="承运商",
        examples=["AMZL_CA_PREMIUM"],
    )
    tracking_number: str = Field(
        description="运单号",
        examples=["AAA000000000004"],
    )
    warehouse_inbound_number: str = Field(
        description="移除货件的仓库入库单号 [原字段 'overseas_removal_order_no']",
        examples=["AAA000000000003"],
        # - - - - - - - - - -
        validation_alias="overseas_removal_order_no",
    )

    # 收件地址
    ship_to_address: FbaRemovalShipmentShipToAddress = Field(
        description="移除货件收货地址 [原字段 'delivery_info']",
        examples=[
            {
                "country_code": "",
                "state": "",
                "city": "",
                "county": "",
                "district": "",
                "address": "",
                "address_line1": "",
                "address_line2": "",
                "address_line3": "",
                "postcode": "",
                "name": "",
                "phone": ""
            }
        ],
        # - - - - - - - - - -
        validation_alias="delivery_info",
    )


class FbaRemovalShipments(ResponseV1):
    """亚马逊FBA移除货件列表"""

    data: list[FbaRemovalShipment] = Field(
        description="本页的 FBA 移除货件商品明细",
        examples=[
            [
                {
                    "sid": 90004,
                    "mid": 2,
                    "country": "加拿大",
                    "seller_id": "AAAA0AAA000AD",
                    "seller_account_name": "示例名称 002",
                    "sellers": [
                        {
                            "mid": 2,
                            "sid": 90004,
                            "seller_name": "示例名称 002",
                            "country": "加拿大"
                        }
                    ],
                    "msku": "000-00-AAAA-AA-00AA-0A0A-AA-AAB",
                    "fnsku": "A000A000AE",
                    "products": [
                        {
                            "lsku": "000-00-AAAA-AA-00AA-0A0A-AA-AAB",
                            "product_name": "示例名称 003"
                        }
                    ],
                    "disposition": "Sellable",
                    "removal_order_id": "AA 4",
                    "removal_order_type": "Return",
                    "request_time": "2026-11-02T18:29:14-08:00",
                    "uuid": "00a00aaa00aaa00a0aaaaaaa0000a0a2",
                    "uuid_seq": 1,
                    "shipped_qty": 1,
                    "shipment_time": "2026-11-05T11:29:08-08:00",
                    "shipment_time_ts": 1793906948,
                    "carrier": "AMZL_CA_PREMIUM",
                    "tracking_number": "AAA000000000004",
                    "warehouse_inbound_number": "AAA000000000003",
                    "ship_to_address": {
                        "country_code": "",
                        "state": "",
                        "city": "",
                        "county": "",
                        "district": "",
                        "address": "",
                        "address_line1": "",
                        "address_line2": "",
                        "address_line3": "",
                        "postcode": "",
                        "name": "",
                        "phone": ""
                    }
                }
            ]
        ],
    )


# . FBA Inventory --------------------------------------------------------------------------------------------------------------
class FbaInventoryItem(BaseModel):
    """亚马逊 FBA 库存明细"""

    asin: str = Field(
        description="商品ASIN。",
        examples=['A00AAAAAFK'],
    )
    msku: str = Field(
        description="亚马逊SKU [原字段 'sku']。",
        examples=['000-AA-00AA-0A-AF'],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    fnsku: str = Field(
        description="亚马逊FNSKU。",
        examples=['A000AA011R'],
    )
    title: str = Field(
        description="商品标题 [原字段 'product_name']。",
        examples=['示例商品 206'],
        # - - - - - - - - - -
        validation_alias="product_name",
    )
    condition: str = Field(
        description="商品状态。",
        examples=[''],
    )
    standard_price: float = Field(
        description="商品单位标准价格 [原字段 'your_price']。",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="your_price",
    )
    landed_price: float = Field(
        description="商品单位到手价格。",
        examples=[0.0],
    )
    item_volume: float = Field(
        description="商品单位体积 [原字段 'per_unit_volume']。",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="per_unit_volume",
    )
    cost_of_goods: FloatOrNone2Zero = Field(
        description="商品单位采购成本 [原字段 'cg_price']。",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="cg_price",
    )
    has_mfn_listing: str = Field(
        description="是否是FBM配送 (Yes, No) [原字段 'mfn_listing_exists']。",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="mfn_listing_exists",
    )
    mfn_fulfillable_qty: int = Field(
        description="FBM可售库存数量 [原字段 'mfn_fulfillable_quantity']。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="mfn_fulfillable_quantity",
    )
    has_afn_listing: str = Field(
        description="是否是FBA配送 (Yes, No) [原字段 'afn_listing_exists']。",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="afn_listing_exists",
    )
    afn_fulfillable_qty: int = Field(
        description="FBA可售库存数量 [原字段 'afn_fulfillable_quantity']。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_fulfillable_quantity",
    )
    afn_unsellable_qty: int = Field(
        description="FBA不可售库存数量 [原字段 'afn_unsellable_quantity']。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_unsellable_quantity",
    )
    afn_reserved_qty: int = Field(
        description="FBA预留库存数量 [原字段 'afn_reserved_quantity']。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_reserved_quantity",
    )
    afn_warehouse_qty: int = Field(
        description="FBA 仓内库存件数 [原字段 'afn_warehouse_quantity']。按本接口可见分项对账：afn_warehouse_qty ≈ afn_fulfillable_qty + afn_unsellable_qty + afn_reserved_qty。差额可能来自亚马逊运营中心之间的调拨量（afn-fc-transfer-quantity），本接口未单独返回该字段。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_warehouse_quantity",
    )
    afn_inbound_working_qty: int = Field(
        description="FBA 发货计划入库的库存数量 [原字段 'afn_inbound_working_quantity']。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_inbound_working_quantity",
    )
    afn_inbound_shipped_qty: int = Field(
        description="FBA 发货在途的库存数量 [原字段 'afn_inbound_shipped_quantity']。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_inbound_shipped_quantity",
    )
    afn_inbound_receiving_qty: int = Field(
        description="FBA 发货入库接收中的库存数量 [原字段 'afn_inbound_receiving_quantity']。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_inbound_receiving_quantity",
    )
    afn_total_qty: int = Field(
        description="FBA 总库存件数 [原字段 'afn_total_quantity']。对账公式：afn_total_qty = afn_warehouse_qty + afn_inbound_working_qty + afn_inbound_shipped_qty + afn_inbound_receiving_qty。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="afn_total_quantity",
    )
    update_time: str = Field(
        description="库存更新时间 (北京时间) [原字段 'gmt_modified']。",
        examples=['2024-11-19 18:52:40'],
        # - - - - - - - - - -
        validation_alias="gmt_modified",
    )


class FbaInventory(ResponseV1):
    """亚马逊 FBA 库存列表。"""

    data: list[FbaInventoryItem] = Field(
        description="本页库存明细。",
        examples=[[{
            "asin": 'A00AAAAAFK',
            "msku": '000-AA-00AA-0A-AF',
            "fnsku": 'A000AA011R',
            "title": '示例商品 206',
            "condition": '',
            "standard_price": 0.0,
            "landed_price": 0.0,
            "item_volume": 0.0,
            "cost_of_goods": 0.0,
            "has_mfn_listing": '',
            "mfn_fulfillable_qty": 0,
            "has_afn_listing": '',
            "afn_fulfillable_qty": 0,
            "afn_unsellable_qty": 0,
            "afn_reserved_qty": 0,
            "afn_warehouse_qty": 0,
            "afn_inbound_working_qty": 0,
            "afn_inbound_shipped_qty": 0,
            "afn_inbound_receiving_qty": 0,
            "afn_total_qty": 0,
            "update_time": '2024-11-19 18:52:40',
        }]],
    )


# . FBA Reserved Inventory -----------------------------------------------------------------------------------------------------
class FbaReservedInventoryItem(BaseModel):
    """亚马逊 FBA 预留库存明细。"""

    asin: str = Field(
        description="商品ASIN。",
        examples=['A00AAAAAFK'],
    )
    msku: str = Field(
        description="亚马逊SKU [原字段 'sku']。",
        examples=['000-AA-00AA-0A-AF'],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    fnsku: str = Field(
        description="亚马逊FNSKU。",
        examples=['A000AA011L'],
    )
    title: str = Field(
        description="商品标题 [原字段 'product_name']。",
        examples=['示例商品 201'],
        # - - - - - - - - - -
        validation_alias="product_name",
    )
    afn_reserved_fc_processing_qty: int = Field(
        description="亚马逊运营中心处理中而预留的库存件数 [原字段 'reserved_fc_processing']。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="reserved_fc_processing",
    )
    afn_reserved_fc_transfers_qty: int = Field(
        description="FBA 在库调仓中的库存数量 [原字段 'reserved_fc_transfers']。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="reserved_fc_transfers",
    )
    afn_reserved_customer_order_qty: int = Field(
        description="为买家订单预留的库存件数 [原字段 'reserved_customerorders']。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="reserved_customerorders",
    )
    afn_reserved_qty: int = Field(
        description="FBA 预留库存总件数 [原字段 'reserved_qty']。按本接口可见分项对账：afn_reserved_qty ≈ afn_reserved_fc_processing_qty + afn_reserved_fc_transfers_qty + afn_reserved_customer_order_qty。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="reserved_qty",
    )
    update_time: str = Field(
        description="库存更新时间 [原字段 'gmt_modified']。",
        examples=['2024-11-19 18:52:40'],
        # - - - - - - - - - -
        validation_alias="gmt_modified",
    )


class FbaReservedInventory(ResponseV1):
    """亚马逊 FBA 预留库存列表。"""

    data: list[FbaReservedInventoryItem] = Field(
        description="本页预留库存明细。",
        examples=[[{
            "asin": 'A00AAAAAFK',
            "msku": '000-AA-00AA-0A-AF',
            "fnsku": 'A000AA011L',
            "title": '示例商品 201',
            "afn_reserved_fc_processing_qty": 0,
            "afn_reserved_fc_transfers_qty": 0,
            "afn_reserved_customer_order_qty": 0,
            "afn_reserved_qty": 0,
            "update_time": '2024-11-19 18:52:40',
        }]],
    )


# . FBA Inventory Health -------------------------------------------------------------------------------------------------------
class FbaInventoryHealthItem(BaseModel):
    """商品在单个店铺的 FBA 库存、库龄和仓储费用。"""

    sid: int = Field(
        description="该行所属的领星店铺 ID。",
        examples=[90002],
    )
    country: str = Field(
        description="站点国家 [原字段 'marketplace']",
        examples=['US'],
        # - - - - - - - - - -
        validation_alias="marketplace",
    )
    asin: str = Field(
        description="商品ASIN",
        examples=['A0AAAAAADT'],
    )
    msku: str = Field(
        description="亚马逊SKU [原字段 'sku']",
        examples=['000-0-AAA-AA-00AA-0A0A-AA-AAD'],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    fnsku: str = Field(
        description="亚马逊FNSKU",
        examples=['A000AAAA4D'],
    )
    title: str = Field(
        description="商品标题 [原字段 'product_name']",
        examples=['示例商品 094'],
        # - - - - - - - - - -
        validation_alias="product_name",
    )
    condition: str = Field(
        description="商品状态",
        examples=[''],
    )
    category: str = Field(
        description="商品类目 [原字段 'product_group']",
        examples=['gl_office_product'],
        # - - - - - - - - - -
        validation_alias="product_group",
    )
    category_rank: IntOrNone2Zero = Field(
        description="商品类目排名 [原字段 'sales_rank']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="sales_rank",
    )
    storage_type: str = Field(
        description="商品仓储类型",
        examples=['Standard'],
    )
    storage_volume: FloatOrNone2Zero = Field(
        description="库存占用总体积，不包括待移除库存占用的体积；单位见 volume_unit。",
        examples=[0.0],
    )
    item_volume: float = Field(
        description="单件商品体积，单位见 volume_unit。",
        examples=[0.0],
    )
    volume_unit: str = Field(
        description="体积单位 [原字段 'volume_unit_measurement']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="volume_unit_measurement",
    )
    afn_fulfillable_qty: int = Field(
        description="可售库存数量 [原字段 'available']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="available",
    )
    afn_pending_removal_qty: int = Field(
        description="待移除库存数量 [原字段 'pending_removal_quantity']",
        examples=[-1],
        # - - - - - - - - - -
        validation_alias="pending_removal_quantity",
    )
    afn_inbound_working_qty: IntOrNone2Zero = Field(
        description="FBA 发货计划入库的库存数量 [原字段 'inbound_working']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inbound_working",
    )
    afn_inbound_shipped_qty: IntOrNone2Zero = Field(
        description="FBA 发货在途的库存数量 [原字段 'inbound_shipped']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inbound_shipped",
    )
    afn_inbound_receiving_qty: IntOrNone2Zero = Field(
        description="FBA 发货入库接收中的库存数量 [原字段 'inbound_received']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inbound_received",
    )
    afn_inbound_total_qty: IntOrNone2Zero = Field(
        description="FBA 入库总件数 [原字段 'inbound_quantity']。对账公式：afn_inbound_total_qty = afn_inbound_working_qty + afn_inbound_shipped_qty + afn_inbound_receiving_qty。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inbound_quantity",
    )
    age_0d_to_30d_qty: int = Field(
        description="库龄0-30天的库存数量 [原字段 'inv_age_0_to_30_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_0_to_30_days",
    )
    age_31d_to_60d_qty: int = Field(
        description="库龄31-60天的库存数量 [原字段 'inv_age_31_to_60_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_31_to_60_days",
    )
    age_61d_to_90d_qty: int = Field(
        description="库龄61-90天的库存数量 [原字段 'inv_age_61_to_90_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_61_to_90_days",
    )
    age_91d_to_180d_qty: int = Field(
        description="库龄91-180天的库存数量 [原字段 'inv_age_91_to_180_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_91_to_180_days",
    )
    age_181d_to_270d_qty: int = Field(
        description="库龄181-270天的库存数量 [原字段 'inv_age_181_to_270_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_181_to_270_days",
    )
    age_271d_to_330d_qty: int = Field(
        description="库龄271-330天的库存数量 [原字段 'inv_age_271_to_330_days_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_271_to_330_days_quantity",
    )
    age_331d_to_365d_qty: int = Field(
        description="库龄331-365天的库存数量 [原字段 'inv_age_331_to_365_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_331_to_365_days",
    )
    age_365d_plus_qty: int = Field(
        description="库龄365天以上的库存数量 [原字段 'inv_age_365_plus_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_365_plus_days",
    )
    age_0d_to_90d_qty: int = Field(
        description="库龄 0–90 天的库存汇总件数 [原字段 'inv_age_0_to_90_days']。对账公式：age_0d_to_90d_qty = age_0d_to_30d_qty + age_31d_to_60d_qty + age_61d_to_90d_qty。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_0_to_90_days",
    )
    age_181d_to_330d_qty: int = Field(
        description="库龄 181–330 天的库存汇总件数 [原字段 'inv_age_181_to_330_days']。对账公式：age_181d_to_330d_qty = age_181d_to_270d_qty + age_271d_to_330d_qty。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_181_to_330_days",
    )
    age_271d_to_365d_qty: int = Field(
        description="库龄 271–365 天的库存汇总件数 [原字段 'inv_age_271_to_365_days']。对账公式（已验证样本）：age_271d_to_365d_qty = age_271d_to_330d_qty + age_331d_to_365d_qty。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inv_age_271_to_365_days",
    )
    ltsf_180d_to_365d_qty: int = Field(
        description="库龄 180–365 天档的长期仓储费计费件数 [原字段 'qty_to_be_charged_ltsf_6_mo']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="qty_to_be_charged_ltsf_6_mo",
    )
    estimated_ltsf_180_to_365_fee: FloatOrNone2Zero = Field(
        description="库龄 180–365 天档的预计长期仓储费 [原字段 'projected_ltsf_6_mo']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="projected_ltsf_6_mo",
    )
    ltsf_365d_plus_qty: int = Field(
        description="库龄365天以上收取长期仓储费的库存数量 [原字段 'qty_to_be_charged_ltsf_12_mo']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="qty_to_be_charged_ltsf_12_mo",
    )
    estimated_ltsf_365_plus_fee: FloatOrNone2Zero = Field(
        description="库龄365天以上预估收取长期仓储费的金额 [原字段 'projected_ltsf_12_mo']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="projected_ltsf_12_mo",
    )
    estimated_ltsf_next_charge_fee: FloatOrNone2Zero = Field(
        description="预估截至下一收费日期 (每月15日) 长期仓储费金额 [原字段 'estimated_ltsf_next_charge']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="estimated_ltsf_next_charge",
    )
    is_lilf_exempted: str = Field(
        description="是否免除低库存费 (Yes, No) [原字段 'exempted_from_low_inventory_level_fee']",
        examples=['Yes'],
        # - - - - - - - - - -
        validation_alias="exempted_from_low_inventory_level_fee",
    )
    is_lilf_applied_in_current_week: str = Field(
        description="当前周是否收取低库存费 (Yes, No) [原字段 'low_Inventory_Level_fee_applied_in_current_week']",
        examples=['No'],
        # - - - - - - - - - -
        validation_alias="low_Inventory_Level_fee_applied_in_current_week",
    )
    is_licc_exempted: str = Field(
        description="是否免除低库存成本覆盖费 (Yes, No) [原字段 'exempted_from_low_inventory_cost_coverage_fee']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="exempted_from_low_inventory_cost_coverage_fee",
    )
    is_licc_applied_in_current_week: str = Field(
        description="当前周是否收取低库存成本覆盖费 (Yes, No) [原字段 'low_inventory_cost_coverage_fee_applied_in_current_week']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="low_inventory_cost_coverage_fee_applied_in_current_week",
    )
    estimated_30d_storage_fee: FloatOrNone2Zero = Field(
        description="未来 30 天预计仓储费，包括月度仓储费和长期仓储费 [原字段 'estimated_storage_cost_next_month']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="estimated_storage_cost_next_month",
    )
    standard_price: FloatOrNone2Zero = Field(
        description="商品标准价 (不包含促销, 运费, 积分) [原字段 'your_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="your_price",
    )
    sale_price: FloatOrNone2Zero = Field(
        description="商品促销价 [原字段 'sales_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sales_price",
    )
    featured_offer_price: FloatOrNone2Zero = Field(
        description="商品详情页的 Featured Offer 价格 [原字段 'featuredoffer_price']",
        examples=[29.98],
        # - - - - - - - - - -
        validation_alias="featuredoffer_price",
    )
    lowest_price: FloatOrNone2Zero = Field(
        description="亚马逊商城同款新品最低价，含运费 [原字段 'lowest_price_new_plus_shipping']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="lowest_price_new_plus_shipping",
    )
    lowest_used_price: FloatOrNone2Zero = Field(
        description="商品最低二手价 (含运费) [原字段 'lowest_price_used']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="lowest_price_used",
    )
    shipped_7d_qty: IntOrNone2Zero = Field(
        description="最近7天发货数量 [原字段 'units_shipped_t7']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="units_shipped_t7",
    )
    shipped_7d_amt: FloatOrNone2Zero = Field(
        description="最近7天发货销售额 [原字段 'sales_shipped_last_7_days']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sales_shipped_last_7_days",
    )
    shipped_30d_qty: IntOrNone2Zero = Field(
        description="最近30天发货数量 [原字段 'units_shipped_t30']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="units_shipped_t30",
    )
    shipped_30d_amt: FloatOrNone2Zero = Field(
        description="最近30天发货销售额 [原字段 'sales_shipped_last_30_days']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sales_shipped_last_30_days",
    )
    shipped_60d_qty: IntOrNone2Zero = Field(
        description="最近60天发货数量 [原字段 'units_shipped_t60']",
        examples=[2],
        # - - - - - - - - - -
        validation_alias="units_shipped_t60",
    )
    shipped_60d_amt: FloatOrNone2Zero = Field(
        description="最近60天发货销售额 [原字段 'sales_shipped_last_60_days']",
        examples=[59.96],
        # - - - - - - - - - -
        validation_alias="sales_shipped_last_60_days",
    )
    shipped_90d_qty: IntOrNone2Zero = Field(
        description="最近90天发货数量 [原字段 'units_shipped_t90']",
        examples=[4],
        # - - - - - - - - - -
        validation_alias="units_shipped_t90",
    )
    shipped_90d_amt: FloatOrNone2Zero = Field(
        description="最近90天发货销售额 [原字段 'sales_shipped_last_90_days']",
        examples=[119.92],
        # - - - - - - - - - -
        validation_alias="sales_shipped_last_90_days",
    )
    sell_through_rate: FloatOrNone2Zero = Field(
        description="库存售出率 (过去 90 天销量除以平均可售库存) [原字段 'sell_through']",
        examples=[-1.0],
        # - - - - - - - - - -
        validation_alias="sell_through",
    )
    historical_no_sale_6m_qty: IntOrNone2Zero = Field(
        description="在亚马逊运营中心存放超过 180 天、且连续至少 6 个月未售出的库存件数 [原字段 'no_sale_last_6_months']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="no_sale_last_6_months",
    )
    historical_st_days_of_supply: FloatOrNone2Zero = Field(
        description="历史短期供货天数 [原字段 'short_term_historical_days_of_supply']",
        examples=[1.0],
        # - - - - - - - - - -
        validation_alias="short_term_historical_days_of_supply",
    )
    historical_lt_days_of_supply: FloatOrNone2Zero = Field(
        description="历史长期供货天数 [原字段 'long_term_historical_days_of_supply']",
        examples=[3.0],
        # - - - - - - - - - -
        validation_alias="long_term_historical_days_of_supply",
    )
    historical_days_of_supply: FloatOrNone2Zero = Field(
        description="历史供货天数。短期和长期原值均非空时，可按 historical_days_of_supply = max(historical_st_days_of_supply, historical_lt_days_of_supply) 核对。",
        examples=[3.0],
    )
    estimated_days_of_supply: IntOrNone2Zero = Field(
        description="预估可供货天数 [原字段 'days_of_supply']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="days_of_supply",
    )
    estimated_weeks_of_cover_30d: FloatOrNone2Zero = Field(
        description="基于过去30天数据预估可供货周数 [原字段 'weeks_of_cover_t30']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="weeks_of_cover_t30",
    )
    estimated_weeks_of_cover_90d: FloatOrNone2Zero = Field(
        description="基于过去90天数据预估可供货周数 [原字段 'weeks_of_cover_t90']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="weeks_of_cover_t90",
    )
    estimated_excess_qty: IntOrNone2Zero = Field(
        description="预估冗余库存数量 [原字段 'estimated_excess_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="estimated_excess_quantity",
    )
    inventory_health_status: str = Field(
        description="库存健康状态 [原字段 'fba_inventory_level_health_status']",
        examples=['Out of stock'],
        # - - - - - - - - - -
        validation_alias="fba_inventory_level_health_status",
    )
    inventory_alert: str = Field(
        description="库存预警信息 [原字段 'alert']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="alert",
    )
    recommended_healthy_qty: IntOrNone2Zero = Field(
        description="亚马逊建议维持的健康库存件数 [原字段 'healthy_inventory_level']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="healthy_inventory_level",
    )
    recommended_minimum_qty: IntOrNone2Zero = Field(
        description="推荐最低库存水平 [原字段 'fba_minimum_inventory_level']",
        examples=[163],
        # - - - - - - - - - -
        validation_alias="fba_minimum_inventory_level",
    )
    recommended_removal_qty: IntOrNone2Zero = Field(
        description="推荐移除库存数量 [原字段 'recommended_removal_quantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="recommended_removal_quantity",
    )
    recommended_sales_price: FloatOrNone2Zero = Field(
        description="推荐促销价格",
        examples=[0.0],
    )
    recommended_sales_days: IntOrNone2Zero = Field(
        description="推荐促销天数 [原字段 'recommended_sale_duration_days']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="recommended_sale_duration_days",
    )
    recommended_action: str = Field(
        description="推荐操作",
        examples=['SendToFBA'],
    )
    estimated_savings_of_recommended_actions: float = Field(
        description="预计推荐操作节省仓储费用 [原字段 'estimated_cost_savings_of_recommended_actions']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="estimated_cost_savings_of_recommended_actions",
    )
    currency_code: str = Field(
        description="货币代码 [原字段 'currency']",
        examples=['USD'],
        # - - - - - - - - - -
        validation_alias="currency",
    )
    report_date: str = Field(
        description="库存报表的快照日期 [原字段 'snapshot_date']",
        examples=['2026-11-26'],
        # - - - - - - - - - -
        validation_alias="snapshot_date",
    )


class FbaInventoryHealth(ResponseV1, FlattenDataList):
    """FBA 库存健康结果及分页计数。"""

    data: list[FbaInventoryHealthItem] = Field(
        description="本页的 FBA 库存健康记录。",
        examples=[[
            {
                'sid': 90002,
                'country': 'US',
                'asin': 'A0AAAAAADT',
                'msku': '000-0-AAA-AA-00AA-0A0A-AA-AAD',
                'fnsku': 'A000AAAA4D',
                'title': '示例商品 094',
                'condition': '',
                'category': 'gl_office_product',
                'category_rank': 0,
                'storage_type': 'Standard',
                'storage_volume': 0.0,
                'item_volume': 0.0,
                'volume_unit': '',
                'afn_fulfillable_qty': 0,
                'afn_pending_removal_qty': -1,
                'afn_inbound_working_qty': 0,
                'afn_inbound_shipped_qty': 0,
                'afn_inbound_receiving_qty': 0,
                'afn_inbound_total_qty': 0,
                'age_0d_to_30d_qty': 0,
                'age_31d_to_60d_qty': 0,
                'age_61d_to_90d_qty': 0,
                'age_91d_to_180d_qty': 0,
                'age_181d_to_270d_qty': 0,
                'age_271d_to_330d_qty': 0,
                'age_331d_to_365d_qty': 0,
                'age_365d_plus_qty': 0,
                'age_0d_to_90d_qty': 0,
                'age_181d_to_330d_qty': 0,
                'age_271d_to_365d_qty': 0,
                'ltsf_180d_to_365d_qty': 0,
                'estimated_ltsf_180_to_365_fee': 0.0,
                'ltsf_365d_plus_qty': 0,
                'estimated_ltsf_365_plus_fee': 0.0,
                'estimated_ltsf_next_charge_fee': 0.0,
                'is_lilf_exempted': 'Yes',
                'is_lilf_applied_in_current_week': 'No',
                'is_licc_exempted': '',
                'is_licc_applied_in_current_week': '',
                'estimated_30d_storage_fee': 0.0,
                'standard_price': 0.0,
                'sale_price': 0.0,
                'featured_offer_price': 29.98,
                'lowest_price': 0.0,
                'lowest_used_price': 0.0,
                'shipped_7d_qty': 0,
                'shipped_7d_amt': 0.0,
                'shipped_30d_qty': 0,
                'shipped_30d_amt': 0.0,
                'shipped_60d_qty': 2,
                'shipped_60d_amt': 59.96,
                'shipped_90d_qty': 4,
                'shipped_90d_amt': 119.92,
                'sell_through_rate': -1.0,
                'historical_no_sale_6m_qty': 0,
                'historical_st_days_of_supply': 1.0,
                'historical_lt_days_of_supply': 3.0,
                'historical_days_of_supply': 3.0,
                'estimated_days_of_supply': 0,
                'estimated_weeks_of_cover_30d': 0.0,
                'estimated_weeks_of_cover_90d': 0.0,
                'estimated_excess_qty': 0,
                'inventory_health_status': 'Out of stock',
                'inventory_alert': '',
                'recommended_healthy_qty': 0,
                'recommended_minimum_qty': 163,
                'recommended_removal_qty': 0,
                'recommended_sales_price': 0.0,
                'recommended_sales_days': 0,
                'recommended_action': 'SendToFBA',
                'estimated_savings_of_recommended_actions': 0.0,
                'currency_code': 'USD',
                'report_date': '2026-11-26',
            },
        ]],
    )


# . FBA Inventory Adjustments --------------------------------------------------------------------------------------------------
class FbaInventoryAdjustment(BaseModel):
    """亚马逊 FBA 库存调整明细"""

    sid: int = Field(
        description="领星店铺 ID。",
        examples=[90003],
    )
    transaction_item_id: str = Field(
        description="库存调整交易编号。",
        examples=['00000000000015'],
    )
    fulfillment_center_id: str = Field(
        description="亚马逊运营中心编码。",
        examples=['LGB7'],
    )
    msku: str = Field(
        description="卖家商品库存编码（MSKU）。",
        examples=['000-0-AAA-AA-00AA-0A0A-AA-AAF'],
    )
    fnsku: str = Field(
        description="亚马逊物流库存编码（FNSKU）。",
        examples=['A000AAAAAG'],
    )
    title: str = Field(
        description="商品标题。 [原字段 'item_name']",
        examples=['示例商品 007'],
        # - - - - - - - - - -
        validation_alias="item_name",
    )
    adjustment_qty: int = Field(
        description="本条记录的库存调整件数。 [原字段 'quantity']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="quantity",
    )
    adjustment_reason: str = Field(
        description="库存调整原因代码。 [原字段 'reason']",
        examples=['N'],
        # - - - - - - - - - -
        validation_alias="reason",
    )
    adjustment_reason_desc: str = Field(
        description="库存调整原因说明。 [原字段 'reason_text']",
        examples=['Transfer from holding account'],
        # - - - - - - - - - -
        validation_alias="reason_text",
    )
    disposition: str = Field(
        description="实际库存状况，如 SELLABLE、DEFECTIVE、CUSTOMER_DAMAGED。",
        examples=['SELLABLE'],
    )
    report_date: str = Field(
        description="库存调整报表日期，也是起止日期的筛选依据。",
        examples=['2026-10-03'],
    )


class FbaInventoryAdjustments(ResponseV1):
    """亚马逊 FBA 库存调整列表"""

    data: list[FbaInventoryAdjustment] = Field(
        description="库存调整明细列表。",
        examples=[[{
            "sid": 90003,
            "transaction_item_id": '00000000000015',
            "fulfillment_center_id": 'LGB7',
            "msku": '000-0-AAA-AA-00AA-0A0A-AA-AAF',
            "fnsku": 'A000AAAAAG',
            "title": '示例商品 007',
            "adjustment_qty": 1,
            "adjustment_reason": 'N',
            "adjustment_reason_desc": 'Transfer from holding account',
            "disposition": 'SELLABLE',
            "report_date": '2026-10-03',
        }]],
    )


# 报告导出 -----------------------------------------------------------------------------------------------------------------------
# . Export Report Task ---------------------------------------------------------------------------------------------------------
class ExportReportTaskId(BaseModel):
    """导出报告任务ID"""

    task_id: str = Field(
        description="报告导出任务 ID，传给 ExportReportResult 查询任务进度。",
        examples=['00000000-0000-4000-8000-000000000001'],
    )


class ExportReportTask(ResponseV1):
    """报告导出任务"""

    data: ExportReportTaskId = Field(
        description="新建导出任务的回执，包含查询用的任务 ID。",
        examples=[
            {
                'task_id': '00000000-0000-4000-8000-000000000001',
            },
        ],
    )


# . Export Report Result -------------------------------------------------------------------------------------------------------
class ExportReportResultData(BaseModel):
    """报告导出结果数据"""

    report_document_id: StrOrNone2Blank = Field(
        description="报告文件 ID，非空时可用于 ExportReportRefresh 续期下载链接；空字符串表示没有可用文件 ID，不要与创建导出任务返回的 task_id 混用。",
        examples=['example-report-document-001'],
    )
    progress_status: StrOrNone2Blank = Field(
        description="报告生成状态：IN_PROGRESS 导出中、CANCELLED 已取消、DONE 已完成、FATAL 导出失败、IN_QUEUE 排队中、UNKNOWN 未知；UNKNOWN 不一定是终态。",
        examples=['DONE'],
    )
    compression_algorithm: StrOrNone2Blank = Field(
        description="报告内容的压缩算法（例如 GZIP）；非空时按返回值选择解压方式，空字符串表示领星未提供算法，不表示文件未压缩。",
        examples=[''],
    )
    url: StrOrNone2Blank = Field(
        description="报告下载链接，有效期 5 分钟；当 progress_status 为 DONE 且链接非空时，请及时下载。领星返回 null 时，本字段为空字符串。",
        examples=['https://example.invalid/report/original'],
    )


class ExportReportResult(ResponseV1):
    """报告导出结果"""

    data: ExportReportResultData = Field(
        description="报告导出结果，包含文件 ID、生成状态、压缩算法和下载链接。",
        examples=[
            {
                'report_document_id': 'example-report-document-001',
                'progress_status': 'DONE',
                'compression_algorithm': '',
                'url': 'https://example.invalid/report/original',
            },
        ],
    )


# . Export Report Refresh ------------------------------------------------------------------------------------------------------
class ExportReportRefreshData(BaseModel):
    """报告导出结果续期数据"""

    report_document_id: str = Field(
        description="此次续期的报告文件 ID。",
        examples=['example-report-document-001'],
    )
    url: str = Field(
        description="续期获得的报告下载链接，非空时可下载该报告。",
        examples=['https://example.invalid/report/renewed'],
    )


class ExportReportRefresh(ResponseV1):
    """报告导出结果续期"""

    data: ExportReportRefreshData = Field(
        description="同一份报告的文件 ID 与续期后的下载链接。",
        examples=[
            {
                'report_document_id': 'example-report-document-001',
                'url': 'https://example.invalid/report/renewed',
            },
        ],
    )
