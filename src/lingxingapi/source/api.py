# -*- coding: utf-8 -*-
from __future__ import annotations

import datetime
from typing import Literal
from lingxingapi import errors
from lingxingapi.base.api import BaseAPI
from lingxingapi.source import param, route, schema

# Type Aliases ---------------------------------------------------------------------------------------------------------
ORDER_DATE_TYPE = Literal["update_date", "request_date"]
SEARCH_FIELD = Literal["asin", "msku", "fnsku", "title", "transaction_item_id"]
REPORT_REGION = Literal["NA", "EU", "FE"]


# API ------------------------------------------------------------------------------------------------------------------
class SourceAPI(BaseAPI):
    """领星API `亚马逊源数据` 接口

    ## Notice
    请勿直接实例化此类
    """

    # 公共 API --------------------------------------------------------------------------------------
    # 订单数据 - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    # . Orders -----------------------------------------------------------------------------------------------------------------
    async def Orders(
        self,
        sid: int,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        *,
        date_type: int | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.Orders:
        """按店铺和日期范围查询亚马逊源订单明细。

        ## Docs
        领星接口文档: 亚马逊源表数据.[查询亚马逊源报表 - 所有订单](https://apidoc.lingxing.com/new/api-docs/SourceData/AllOrders/)

        Args:
            sid (int): 领星店铺 ID。
            start_date (str | date | datetime): 所选日期口径的开始日期。按下单日期查询时，领星文档注明包含当天。
            end_date (str | date | datetime): 所选日期口径的结束日期。按下单日期查询时，领星文档注明不包含当天。
            date_type (int | None): 1 为下单日期，2 为亚马逊订单更新时间；不传时由领星默认按 1 查询。
            offset (int | None): 分页偏移量，不传时领星默认 0。
            length (int | None): 每页请求的记录数，不传时领星文档注明默认 1000。

        Returns:
            source.schema.Orders: 本页订单商品明细、返回条数和匹配总条数。

        Examples:
            按下单日期查询订单。下方为脱敏样本，店铺 ID 是示例值。

            .. code-block:: python

                result = await client.source.Orders(
                    sid=91001,
                    start_date='2026-10-12',
                    end_date='2026-10-13',
                    date_type=1,
                    offset=0,
                    length=1000,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 业务状态码
                    'code': 0,
                    # 响应消息
                    'message': '操作成功',
                    # 错误信息
                    'errors': [],
                    # 请求 ID
                    'request_id': '123B44C1-ECBC-251A-D3F9-E0D49B2DEC85',
                    # 响应时间
                    'response_time': '2001-05-07 05:14:42',
                    # 本页返回条数
                    'response_count': 1,
                    # 匹配总条数
                    'total_count': 1,
                    # 订单商品明细
                    'data': [
                        {
                            # 领星店铺ID。
                            'sid': 91001,
                            # 亚马逊订单编号。
                            'amazon_order_id': '000-0000000-0000039',
                            # 卖家提供的订单编号。
                            'merchant_order_id': '000-0000000-0000039',
                            # 配送方式 ("Amazon" [AFN] 或 "Merchant" [MFN])。
                            'fulfillment_channel': 'Amazon',
                            # 销售渠道 (如: "Amazon.com")。
                            'sales_channel': 'Amazon.com',
                            # 销售子渠道 (CBA/WBA)。 [原字段 'order_channel']
                            'sales_sub_channel': '',
                            # 订单配送服务级别。 [原字段 'ship_service_level']
                            'shipment_service': 'Standard',
                            # 是否为 B2B 订单，以字符串表示。 [原字段 'is_business_order']
                            'is_b2b_order': 'false',
                            # 订单状态。
                            'order_status': 'Shipped',
                            # 订单商品状态。 [原字段 'item_status']
                            'order_item_status': 'Shipped',
                            # 商品ASIN。
                            'asin': 'A0AAAAAABP',
                            # 亚马逊SKU。 [原字段 'sku']
                            'msku': '000-0-AAA-AA-00AA-0A0A-AA-ABN',
                            # 领星产品ID。 [原字段 'pid']
                            'lsku_id': 82002,
                            # 本地SKU。 [原字段 'local_sku']
                            'lsku': '000-0-AAA-AA-00AA-0A0A-AA-ABN',
                            # 领星产品名称。 [原字段 'local_name']
                            'product_name': '示例本地商品 3',
                            # 商品标题。 [原字段 'product_name']
                            'title': '示例亚马逊商品 1',
                            # 商品链接。 [原字段 'url']
                            'asin_url': '',
                            # 本条订单商品明细的购买件数，不是整单件数。 [原字段 'quantity']
                            'order_qty': 1,
                            # 买家为本条订单商品支付的金额。 [原字段 'item_price']
                            'sales_amt': 29.98,
                            # 买家为本条订单商品支付的税费。 [原字段 'item_tax']
                            'sales_tax_amt': 1.71,
                            # 买家支付运费金额。 [原字段 'shipping_price']
                            'shipping_credits_amt': 0.0,
                            # 买家支付运费税费。 [原字段 'shipping_tax']
                            'shipping_credits_tax_amt': 0.0,
                            # 买家支付礼品包装费金额。 [原字段 'gift_wrap_price']
                            'giftwrap_credits_amt': 0.0,
                            # 买家支付礼品包装费税费。 [原字段 'gift_wrap_tax']
                            'giftwrap_credits_tax_amt': 0.0,
                            # 卖家商品促销折扣金额。 [原字段 'item_promotion_discount']
                            'promotion_discount_amt': 0.0,
                            # 卖家商品运费折扣金额。 [原字段 'ship_promotion_discount']
                            'shipping_discount_amt': 0.0,
                            # 本条订单商品对应的促销标识，保留领星字符串。 [原字段 'promotion_ids']
                            'promotion_labels': '',
                            # 货币代码。 [原字段 'currency']
                            'currency_code': 'USD',
                            # 买家国家代码。 [原字段 'ship_country']
                            'buyer_country_code': 'US',
                            # 买家州/省。 [原字段 'ship_state']
                            'buyer_state': '',
                            # 买家城市。 [原字段 'ship_city']
                            'buyer_city': '',
                            # 买家邮编。 [原字段 'ship_postal_code']
                            'buyer_postcode': '',
                            # 下单时间（UTC）。 [原字段 'purchase_date']
                            'purchase_time_utc': '2026-10-12T17:10:29+00:00',
                            # 下单时间（店铺当地时间）。 [原字段 'purchase_date_local']
                            'purchase_time_loc': '2026-10-12 10:10:29',
                            # 下单日期（店铺当地日期）。 [原字段 'purchase_date_locale']
                            'purchase_date_loc': '2026-10-12',
                            # 发货时间，保留领星返回的时区偏移。 [原字段 'shipment_date']
                            'shipment_time_loc': '2026-10-20T10:54:34-07:00',
                            # 订单更新时间（Unix 秒时间戳）。 [原字段 'last_updated_time']
                            'update_time_ts': 1792518884,
                        },
                    ],
                }
        """
        url = route.ORDERS
        # 解析并验证参数
        args = {
            "sid": sid,
            "start_date": start_date,
            "end_date": end_date,
            "date_type": date_type,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.Orders.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.Orders.model_validate(data)

    # . FBA Orders -------------------------------------------------------------------------------------------------------------
    async def FbaOrders(
        self,
        sid: int,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        *,
        date_type: int | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.FbaOrders:
        """按领星店铺和日期范围查询亚马逊 FBA 订单的货件商品明细。

        ## Docs
        领星接口文档: 亚马逊源表数据.[查询亚马逊源报表 - FBA 订单](https://apidoc.lingxing.com/new/api-docs/SourceData/FbaOrders/)

        Args:
            sid (int): 领星店铺 ID。
            start_date (str | date | datetime): 按 date_type 筛选的开始日期，包含当天；发送格式为 YYYY-MM-DD。
            end_date (str | date | datetime): 按 date_type 筛选的结束日期，不包含当天；发送格式为 YYYY-MM-DD。
            date_type (int | None): 1 为下单日期，2 为配送日期；不传时由领星默认按 1 查询。
            offset (int | None): 分页偏移量，不传时领星默认 0。
            length (int | None): 每页请求的记录数，不传时领星默认 1000；翻页时建议固定页长。返回零行不代表匹配总数为零。

        Returns:
            source.schema.FbaOrders: 本页货件商品明细、返回条数和匹配总条数。

        Examples:
            按下单日期查询 FBA 订单。示例使用脱敏店铺与响应。

            .. code-block:: python

                result = await client.source.FbaOrders(
                    sid=91001,
                    start_date='2026-10-12',
                    end_date='2026-10-13',
                    date_type=1,
                    offset=0,
                    length=1000,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 业务状态码
                    'code': 0,
                    # 响应消息
                    'message': '操作成功',
                    # 错误信息
                    'errors': [],
                    # 请求 ID
                    'request_id': '123B44C1-ECBC-251A-D3F9-E0D49B2DEC85',
                    # 响应时间
                    'response_time': '2001-05-07 05:14:42',
                    # 本页返回条数
                    'response_count': 1,
                    # 匹配总条数
                    'total_count': 1,
                    # 本页货件商品明细
                    'data': [
                        {
                            # 亚马逊订单编号。
                            'amazon_order_id': '000-0000000-0000039',
                            # 亚马逊订单商品编号。
                            'amazon_order_item_id': '000000000000038',
                            # 配送方式 (AFN 或 MFN)。
                            'fulfillment_channel': 'AFN',
                            # 亚马逊货件编号。
                            'shipment_id': 'Aaa0AAa1n',
                            # 亚马逊货件商品编号。
                            'shipment_item_id': 'AaaA0a0AA00bO',
                            # 订单配送服务级别。 [原字段 'ship_service_level']
                            'shipment_service': 'Standard',
                            # 承运商代码。 [原字段 'carrier']
                            'shipment_carrier': 'AMZN_US',
                            # 追踪单号。
                            'tracking_number': 'AAA000000000039',
                            # 亚马逊SKU。 [原字段 'sku']
                            'msku': '000-0-AAA-AA-00AA-0A0A-AA-ABM',
                            # 商品标题。 [原字段 'product_name']
                            'title': '示例亚马逊商品 1',
                            # 本条货件商品的发货件数。 [原字段 'quantity_shipped']
                            'shipped_qty': 1,
                            # 商品销售金额。 [原字段 'item_price']
                            'sales_amt': 29.98,
                            # 商品销售金额税费。 [原字段 'item_tax']
                            'sales_tax_amt': 1.71,
                            # 买家支付运费金额。 [原字段 'shipping_price']
                            'shipping_credits_amt': 0.0,
                            # 买家支付运费税费。 [原字段 'shipping_tax']
                            'shipping_credits_tax_amt': 0.0,
                            # 买家支付礼品包装费金额。 [原字段 'gift_wrap_price']
                            'giftwrap_credits_amt': 0.0,
                            # 买家支付礼品包装费税费。 [原字段 'gift_wrap_tax']
                            'giftwrap_credits_tax_amt': 0.0,
                            # 卖家商品促销折扣金额。 [原字段 'item_promotion_discount']
                            'promotion_discount_amt': 0.0,
                            # 卖家商品运费折扣金额。 [原字段 'ship_promotion_discount']
                            'shipping_discount_amt': 0.0,
                            # 日本站积分字段。 [原字段 'points_granted']
                            'points_discount_amt': 0.0,
                            # 货币代码。 [原字段 'currency']
                            'currency_code': 'USD',
                            # 收件人名称。
                            'recipient_name': '',
                            # 收件联系电话 [原字段 'ship_phone_number']
                            'recipient_phone': '',
                            # 收件国家代码。 [原字段 'ship_country']
                            'recipient_country_code': 'US',
                            # 收件州/省。 [原字段 'ship_state']
                            'recipient_state': '',
                            # 收件城市。 [原字段 'ship_city']
                            'recipient_city': '',
                            # 收件地址第一行。 [原字段 'ship_address_1']
                            'recipient_address1': '',
                            # 收件邮编。 [原字段 'ship_postal_code']
                            'recipient_postcode': '',
                            # 买家名称。
                            'buyer_name': '',
                            # 买家邮箱。
                            'buyer_email': '',
                            # 买家电话。 [原字段 'buyer_phone_number']
                            'buyer_phone': '',
                            # 订单购买时间 (UTC时间)。 [原字段 'purchase_date']
                            'purchase_time_utc': '2026-10-12T17:10:28+00:00',
                            # 订单支付时间 (UTC时间)。 [原字段 'payments_date']
                            'payments_time_utc': '2026-10-20T17:54:34+00:00',
                            # 订单发货时间 (UTC时间)。 [原字段 'shipment_date']
                            'shipment_time_utc': '2026-10-20T17:54:34+00:00',
                            # 预计送达时间 (UTC时间)。 [原字段 'estimated_arrival_date']
                            'estimated_arrival_time_utc': '2026-10-26T03:00:00+00:00',
                            # 报告数据时间 (UTC时间)。 [原字段 'reporting_date']
                            'report_time_utc': '2026-10-20T20:54:41+00:00',
                        },
                    ],
                }
        """
        url = route.FBA_ORDERS
        # 解析并验证参数
        args = {
            "sid": sid,
            "start_date": start_date,
            "end_date": end_date,
            "date_type": date_type,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.FbaOrders.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.FbaOrders.model_validate(data)

    # . FBA Replacement Orders -------------------------------------------------------------------------------------------------
    async def FbaReplacementOrders(
        self,
        sid: int,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        *,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.FbaReplacementOrders:
        """按领星店铺和日期范围查询亚马逊 FBA 换货商品明细。

        ## Docs
        领星接口文档: 亚马逊源表数据.[查询亚马逊源报表 - FBA 换货订单](https://apidoc.lingxing.com/new/api-docs/SourceData/fbaExchangeOrderList/)

        Args:
            sid (int): 领星店铺 ID。
            start_date (str | date | datetime): 开始日期，包含当天；发送格式为 YYYY-MM-DD。
            end_date (str | date | datetime): 结束日期，不包含当天；发送格式为 YYYY-MM-DD。
            offset (int | None): 分页偏移量，不传时领星默认 0。
            length (int | None): 每页请求的记录数，不传时领星默认 1000。

        Returns:
            source.schema.FbaReplacementOrders: 本页换货商品明细、返回条数和匹配总条数。

        Examples:
            按日期范围查询 FBA 换货。下方只展示首条明细，保留领星返回的总数和本页条数。

            .. code-block:: python

                result = await client.source.FbaReplacementOrders(
                    sid=91002,
                    start_date='2025-11-27',
                    end_date='2026-11-27',
                    offset=0,
                    length=3,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 业务状态码
                    'code': 0,
                    # 响应消息
                    'message': '操作成功',
                    # 错误信息
                    'errors': [],
                    # 请求 ID
                    'request_id': '123B44C1-ECBC-251A-D3F9-E0D49B2DEC85',
                    # 响应时间
                    'response_time': '2001-05-07 05:14:42',
                    # 本页返回条数
                    'response_count': 3,
                    # 匹配总条数
                    'total_count': 574,
                    # 本页换货商品明细
                    'data': [
                        {
                            # 领星店铺ID。
                            'sid': 91002,
                            # 订单哈希值，不是唯一键。
                            'order_hash': '0aaaaaa0a0a0a000aaaaa0a00a000039',
                            # 原始亚马逊订单编号。
                            'original_amazon_order_id': '000-0000000-0000042',
                            # 原始亚马逊配送中心代码。
                            'original_fulfillment_center_id': 'BTR1',
                            # 换货亚马逊订单编号。
                            'replacement_amazon_order_id': '000-0000000-0000043',
                            # 换货亚马逊配送中心代码。 [原字段 'fulfillment_center_id']
                            'replacement_fulfillment_center_id': 'BTR1',
                            # 换货商品ASIN。
                            'asin': 'A00AAAAA1N',
                            # 换货亚马逊SKU。 [原字段 'seller_sku']
                            'msku': '000-00-AAAA-AA-00AA-0A0A-AA-ABM',
                            # 本条商品的换货件数。 [原字段 'quantity']
                            'replacement_qty': 1,
                            # 换货原因代码。
                            'replacement_reason_code': 0,
                            # 领星返回的换货原因说明。 [原字段 'replacement_reason_msg']
                            'replacement_reason_desc': 'Other(其他)',
                            # 换货时间，保留领星原始字符串，不补时区。 [原字段 'shipment_date']
                            'replacement_time': '2025-11-30 16:00:00',
                            # 领星返回的数据同步时间戳，数字字符串转整数，不换算单位。 [原字段 'sync_time']
                            'sync_time_ts': 1635023008,
                        },
                    ],
                }
        """
        url = route.FBA_REPLACEMENT_ORDERS
        # 解析并验证参数
        args = {
            "sid": sid,
            "start_date": start_date,
            "end_date": end_date,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.FbaReplacementOrders.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.FbaReplacementOrders.model_validate(data)

    # . FBA Return Orders ------------------------------------------------------------------------------------------------------
    async def FbaReturnOrders(
        self,
        sid: int,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        *,
        date_type: int | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.FbaReturnOrders:
        """按领星店铺和日期范围查询亚马逊 FBA 退货订单商品明细。

        ## Docs
        领星接口文档: 亚马逊源表数据.[查询亚马逊源报表 - FBA 退货订单](https://apidoc.lingxing.com/new/api-docs/SourceData/RefundOrders/)

        Args:
            sid (int): 领星店铺 ID。
            start_date (str | date | datetime): 按 date_type 筛选的开始日期，包含当天；发送格式为 YYYY-MM-DD。
            end_date (str | date | datetime): 按 date_type 筛选的结束日期，不包含当天；发送格式为 YYYY-MM-DD。
            date_type (int | None): 1 按站点退货日期查询，2 按北京时间的更新日期查询；不传时由领星默认按 1 查询。
            offset (int | None): 分页偏移量，不传时领星默认 0。
            length (int | None): 每页请求的记录数，不传时领星默认 1000。

        Returns:
            source.schema.FbaReturnOrders: 本页退货商品明细、返回条数和匹配总条数。

        Examples:
            按站点退货日期查询 FBA 退货订单。示例使用脱敏店铺与响应。

            .. code-block:: python

                result = await client.source.FbaReturnOrders(
                    sid=91001,
                    start_date='2025-08-03',
                    end_date='2025-08-10',
                    date_type=1,
                    offset=1,
                    length=1,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 业务状态码
                    'code': 0,
                    # 响应消息
                    'message': '操作成功',
                    # 错误信息
                    'errors': [],
                    # 请求 ID
                    'request_id': '123B44C1-ECBC-251A-D3F9-E0D49B2DEC85',
                    # 响应时间
                    'response_time': '2001-05-07 05:14:42',
                    # 本页返回条数
                    'response_count': 1,
                    # 匹配总条数
                    'total_count': 11,
                    # 本页退货商品明细
                    'data': [
                        {
                            # 领星店铺ID。
                            'sid': 91001,
                            # 亚马逊订单编号。 [原字段 'order_id']
                            'amazon_order_id': '000-0000000-0000041',
                            # 亚马逊配送中心代码。
                            'fulfillment_center_id': 'PCW1',
                            # 退货商品ASIN。
                            'asin': 'A0A0A00ABM',
                            # 退货亚马逊SKU。 [原字段 'sku']
                            'msku': '000-00-AAAA-AA-00AA-0A0A-AA-ABM',
                            # 退货领星本地SKU。 [原字段 'local_sku']
                            'lsku': '000-00-AAAA-AA-00AA-0A0A-AA-ABM',
                            # 退货亚马逊FNSKU。
                            'fnsku': 'A000000ABO',
                            # 退货商品标题。 [原字段 'product_name']
                            'title': '示例亚马逊商品 1',
                            # 本条商品明细的退货件数。 [原字段 'quantity']
                            'return_qty': 1,
                            # 退货状态。 [原字段 'status']
                            'return_status': 'Unit returned to inventory',
                            # 退货原因。 [原字段 'reason']
                            'return_reason': 'UNDELIVERABLE_UNKNOWN',
                            # 退回商品的库存状态分类，不是退货流程状态。 [原字段 'detailed_disposition']
                            'disposition': 'SELLABLE',
                            # 退货商品的 LPN 编号，与业务标签分开。 [原字段 'license_plate_number']
                            'lpn_number': 'AAAAA000000038',
                            # 退货备注。 [原字段 'remark']
                            'return_note': '',
                            # 买家评论。
                            'customer_comments': '',
                            # 退货标签。 [原字段 'tag']
                            'tags': [],
                            # 订单购买时间 (UTC时间)。 [原字段 'purchase_date']
                            'purchase_time_utc': '2025-07-09T21:54:01Z',
                            # 订单购买日期 (本地日期)。 [原字段 'purchase_date_locale']
                            'purchase_date_loc': '2025-07-09',
                            # 退货时间，保留领星返回的时区偏移。 [原字段 'return_date']
                            'return_time': '2025-08-07T01:57:29+01:00',
                            # 领星单独返回的站点退货日期，不从退货时间换算。 [原字段 'return_date_locale']
                            'return_date_loc': '2025-08-06',
                            # 数据最后修改时间 (北京时间)。 [原字段 'gmt_modified']
                            'update_time_cnt': '2026-10-03 12:44:11',
                        },
                    ],
                }
        """
        url = route.FBA_RETURN_ORDERS
        # 解析并验证参数
        args = {
            "sid": sid,
            "start_date": start_date,
            "end_date": end_date,
            "date_type": date_type,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.FbaReturnOrders.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.FbaReturnOrders.model_validate(data)

    # . FBA Shipments ----------------------------------------------------------------------------------------------------------
    async def FbaShipments(
        self,
        sid: int,
        start_time: str | datetime.date | datetime.datetime,
        end_time: str | datetime.date | datetime.datetime,
        *,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.FbaShipments:
        """查询亚马逊 FBA 发货报表明细。

        ## Docs
        领星接口文档: 亚马逊源表数据.[查询亚马逊源报表 - Amazon Fulfilled Shipments v1](https://apidoc.lingxing.com/new/api-docs/SourceData/v1getAmazonFulfilledShipmentsList/)

        Args:
            sid (int): 领星店铺 ID。
            start_time (str | datetime.date | datetime.datetime): 发货开始时间，按站点当地时间填写；只传日期时用当天 00:00:00。
            end_time (str | datetime.date | datetime.datetime): 发货结束时间，按站点当地时间填写；查到当天结束时请传具体时刻。
            offset (int | None): 分页偏移量；翻页时保持页长一致。
            length (int | None): 每页请求的记录数。

        Returns:
            source.schema.FbaShipments: FBA 发货明细、本次返回条数和匹配总数。

        Examples:
            按店铺和发货时间查询。下方输出只展示一条发货明细，计数保留原值。

            .. code-block:: python

                result = await client.source.FbaShipments(
                    sid=90001,
                    start_time='2026-10-20 00:00:00',
                    end_time='2026-10-27 00:00:00',
                    length=4,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 业务状态码
                    "code": 0,
                    # 响应消息
                    "message": '操作成功',
                    # 错误明细
                    "errors": [],
                    # 请求 ID
                    "request_id": '123B44C1-ECBC-251A-D3F9-E0D49B2DEC85',
                    # 响应时间
                    "response_time": '2001-05-07 05:14:42',
                    # 本次返回条数
                    "response_count": 2,
                    # 匹配总数
                    "total_count": 2,
                    # FBA 发货明细
                    "data": [
                        {
                            # 领星店铺 ID
                            "sid": 90001,
                            # 亚马逊订单编号
                            "amazon_order_id": '000-0000000-0000001',
                            # 亚马逊订单商品编号
                            "amazon_order_item_id": '000000000000002',
                            # 商家订单编号
                            "merchant_order_id": '',
                            # 商家订单商品编号
                            "merchant_order_item_id": '',
                            # 销售渠道 (如: "amazon.com")
                            "sales_channel": 'amazon.com',
                            # 配送方式 (AFN 或 MFN)
                            "fulfillment_channel": 'AFN',
                            # 亚马逊配送中心代码
                            "fulfillment_center_id": 'ATL2',
                            # 亚马逊货件编号
                            "shipment_id": 'AaA0aA00c',
                            # 亚马逊货件商品编号
                            "shipment_item_id": 'AAaaa00aAA0aB',
                            # 订单配送服务级别
                            "shipment_service": 'Standard',
                            # 承运商代码
                            "shipment_carrier": 'USPS',
                            # 追踪单号
                            "tracking_number": '0000000000000000000001',
                            # 亚马逊 SKU
                            "msku": '000-0-AAA-AA-00AA-0A0A-AA-AAB',
                            # 领星本地 SKU
                            "lsku": '000-0-AAA-AA-00AA-0A0A-AA-AAB',
                            # 领星产品名称
                            "product_name": '示例商品 001',
                            # 商品标题
                            "title": '示例商品 001',
                            # 发货商品数量
                            "shipped_qty": 1,
                            # 商品销售金额
                            "sales_amt": 29.98,
                            # 商品销售金额税费
                            "sales_tax_amt": 1.57,
                            # 买家支付运费金额
                            "shipping_credits_amt": 0.0,
                            # 买家支付运费税费
                            "shipping_credits_tax_amt": 0.0,
                            # 买家支付礼品包装费金额
                            "giftwrap_credits_amt": 0.0,
                            # 买家支付礼品包装费税费
                            "giftwrap_credits_tax_amt": 0.0,
                            # 卖家商品促销折扣金额
                            "promotion_discount_amt": 0.0,
                            # 卖家商品运费折扣金额
                            "shipping_discount_amt": 0.0,
                            # 亚马逊积分抵付款金额 (日本站)
                            "points_discount_amt": 0.0,
                            # 货币代码
                            "currency_code": 'USD',
                            # 收件人名称
                            "recipient_name": '',
                            # 收件联系电话
                            "recipient_phone": '',
                            # 收件国家代码
                            "recipient_country_code": '',
                            # 收件州/省
                            "recipient_state": '',
                            # 收件城市
                            "recipient_city": '',
                            # 收件地址1
                            "recipient_address1": '',
                            # 收件地址2
                            "recipient_address2": '',
                            # 收件地址3
                            "recipient_address3": '',
                            # 收件邮编
                            "recipient_postcode": '',
                            # 买家名称
                            "buyer_name": '',
                            # 买家邮箱
                            "buyer_email": '',
                            # 买家电话
                            "buyer_phone": '',
                            # 账单国家代码
                            "billing_country_code": '',
                            # 账单州/省
                            "billing_state": '',
                            # 账单城市
                            "billing_city": '',
                            # 账单地址1
                            "billing_address1": '',
                            # 账单地址2
                            "billing_address2": '',
                            # 账单地址3
                            "billing_address3": '',
                            # 账单邮编
                            "billing_postcode": '',
                            # 订单购买时间 (UTC时间)
                            "purchase_time_utc": '2026-10-16T14:06:41+00:00',
                            # 订单购买时间（站点时间）
                            "purchase_time_loc": '2026-10-16T07:06:41-07:00',
                            # 订单付款时间 (UTC时间)
                            "payments_time_utc": '2026-10-23T21:58:46+00:00',
                            # 订单付款时间（站点时间）
                            "payments_time_loc": '2026-10-23T14:58:46-07:00',
                            # 发货时间（UTC）
                            "shipment_time_utc": '2026-10-23T21:05:45+00:00',
                            # 订单发货时间（站点时间）
                            "shipment_time_loc": '2026-10-23T14:05:45-07:00',
                            # 预计送达时间（UTC）
                            "estimated_arrival_time_utc": '2026-10-27T03:00:00+00:00',
                            # 预计送达日期（站点当地日期）
                            "estimated_arrival_date_loc": '2026-10-26',
                            # 报告数据时间 (UTC时间)
                            "report_time_utc": '2026-10-23T22:05:51+00:00',
                            # 报告数据时间（站点时间）
                            "report_time_loc": '2026-10-23T15:05:51-07:00',
                        },
                    ],
                }
        """
        url = route.FBA_SHIPMENTS_V1
        # 解析并验证参数
        args = {
            "sid": sid,
            "start_time": start_time,
            "end_time": end_time,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.FbaShipments.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.FbaShipments.model_validate(data)

    # . FBM Return Orders ------------------------------------------------------------------------------------------------------
    async def FbmReturnOrders(
        self,
        sid: int,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        *,
        date_type: int | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.FbmReturnOrders:
        """查询亚马逊 FBM 退货报表明细。

        ## Docs
        领星接口文档: 亚马逊源表数据.[查询亚马逊源报表 - FBM退货订单](https://apidoc.lingxing.com/new/api-docs/SourceData/fbmReturnOrderList/)

        Args:
            sid (int): 领星店铺 ID。
            start_date (str | date | datetime): 按所选日期口径查询，包含开始日，字符串格式为 YYYY-MM-DD。
            end_date (str | date | datetime): 按所选日期口径查询，不包含结束日，字符串格式为 YYYY-MM-DD。
            date_type (int | None): 1 按退货日期筛选，2 按下单日期筛选；不传时由领星默认按 1 查询。
            offset (int | None): 分页偏移量，不传时领星默认 0。
            length (int | None): 每页请求的记录数，不传时领星默认 1000。

        Returns:
            source.schema.FbmReturnOrders: 本页退货明细和匹配记录总数。

        Examples:
            按退货日期查询。下方只展示本页首条明细，页内条数和匹配总数仍为完整返回值。

            .. code-block:: python

                result = await client.source.FbmReturnOrders(
                    sid=95002,
                    start_date='2025-11-27',
                    end_date='2026-11-27',
                    date_type=1,
                    offset=0,
                    length=3,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 业务状态码
                    'code': 0,
                    # 响应消息
                    'message': '操作成功',
                    # 错误信息
                    'errors': [],
                    # 请求 ID
                    'request_id': '123B44C1-ECBC-251A-D3F9-E0D49B2DEC85',
                    # 响应时间
                    'response_time': '2001-05-07 05:14:42',
                    # 本页返回条数
                    'response_count': 2,
                    # 匹配总条数
                    'total_count': 2,
                    # 本页退货明细
                    'data': [
                        {
                            # 领星店铺 ID。
                            'sid': 95002,
                            # 领星店铺名称。
                            'seller_name': '示例店铺 95002',
                            # 店铺所在国家名称，不是国家代码。
                            'country': '美国',
                            # 亚马逊订单编号 [原字段 'order_id']
                            'amazon_order_id': '000-0000000-0000001',
                            # 领星 FBM 退货记录 ID，不是亚马逊订单号；本接口不支持用此 ID 筛选，也不保证全局唯一 [原字段 'id']
                            'return_record_id': 100000000000,
                            # 领星返回的订单哈希值，不作为全局唯一键。
                            'order_hash': 'a0aa0a0aa0000a0000a0a00aa0a0aa0c',
                            # 是否为 Prime 订单；Y 表示是，N 表示否。
                            'is_prime': 'N',
                            # 商品ASIN。
                            'asin': 'A0A0AAAAAB',
                            # 亚马逊SKU [原字段 'seller_sku']
                            'msku': '000-00-AA-00-0A0A-AB',
                            # 领星本地SKU [原字段 'local_sku']
                            'lsku': '000-00-AA-00-0A0A-AB',
                            # 领星产品名称 [原字段 'local_name']
                            'product_name': '示例商品 001',
                            # 品牌名称 [原字段 'brand_title']
                            'brand': '示例品牌 001',
                            # 亚马逊商品标题 [原字段 'item_name']
                            'title': '示例商品标题 001',
                            # 商品分类路径 [原字段 'category_title_path']
                            'category': '',
                            # 亚马逊商品详情页链接。
                            'asin_url': 'https://product.example.invalid/dp/A0A0AAAAAB',
                            # 商品图片链接 [原字段 'pic_url']
                            'image_url': 'https://image.example.invalid/product-001.jpg',
                            # 原订单的商品数量 [原字段 'order_quantity']
                            'order_qty': 1,
                            # 该退货明细的商品数量 [原字段 'return_quantity']
                            'return_qty': 1,
                            # 货币代码。
                            'currency_code': 'USD',
                            # 领星返回的订单金额 [原字段 'order_amount']
                            'order_amt': 169.73,
                            # 领星返回的退款金额 [原字段 'refunded_amount']
                            'refund_amt': 0.0,
                            # 发票编号。
                            'invoice_number': '',
                            # 退货状态。
                            'return_status': 'Approved',
                            # 退货类型。
                            'return_type': 'C-Returns',
                            # 退货原因。
                            'return_reason': 'CR-ORDERED_WRONG_ITEM(客户退货-订购错误商品)',
                            # 退货解决方案 [原字段 'resolution']
                            'return_resolution': 'StandardRefund',
                            # 退货备注 [原字段 'remark']
                            'return_note': '',
                            # 退货业务标签列表；SDK 标签对象返回名称和颜色 [原字段 'tag_type_ids']
                            'tags': [],
                            # 退货授权编号（RMA） [原字段 'rma_id']
                            'rma_number': 'AaAA0aaAAAAB',
                            # 退货授权编号的提供方 [原字段 'rma_id_provider']
                            'rma_provider': '',
                            # 退货承运商，不是原订单的配送承运商。
                            'return_carrier': 'UPS',
                            # 退货运单跟踪号 [原字段 'tracking_id']
                            'tracking_number': '0AA000A00000000002',
                            # 退货面单类型。
                            'label_type': 'AmazonPrePaidLabel',
                            # 退货面单费用金额 [原字段 'label_cost']
                            'label_cost_amt': 16.6,
                            # 退货面单费用的支付方。
                            'label_payer': 'Customer',
                            # 是否在退货政策范围内；Y 表示是，N 表示否 [原字段 'in_policy']
                            'is_within_policy': 'Y',
                            # 是否标记 A-to-Z 索赔；Y 表示是，N 表示否 [原字段 'a_to_z_claim']
                            'is_a_to_z_claim': 'N',
                            # SAFE-T 索赔编号。
                            'safet_claim_id': '',
                            # SAFE-T 索赔原因 [原字段 'safet_action_reason']
                            'safet_claim_reason': '',
                            # SAFE-T 索赔状态。
                            'safet_claim_state': '',
                            # SAFE-T 索赔赔付金额；领星返回空字符串或 null 时 SDK 输出 0.0，不代表实际赔付为零 [原字段 'safet_claim_reimbursement_amount']
                            'safet_claim_reimbursement_amt': 0.0,
                            # SAFE-T 索赔创建时间 [原字段 'safet_claim_creation_time']
                            'safet_claim_time': '',
                            # 下单日期，格式为 YYYY-MM-DD。
                            'order_date': '2026-06-04',
                            # 退货日期，格式为 YYYY-MM-DD。
                            'return_date': '2026-06-10',
                            # 退货包裹送达日期；有值时为 YYYY-MM-DD。
                            'return_delivery_date': '2026-06-12',
                            # 领星返回的数据同步时间戳，保留原始整数；0 不作为有效同步日期 [原字段 'sync_time']
                            'sync_time_ts': 0,
                        },
                    ],
                }
        """
        url = route.FBM_RETURN_ORDERS
        # 解析并验证参数
        args = {
            "sid": sid,
            "start_date": start_date,
            "end_date": end_date,
            "date_type": date_type,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.FbmReturnOrders.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.FbmReturnOrders.model_validate(data)

    # FBA 库存数据 - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    # . FBA Removal Orders -----------------------------------------------------------------------------------------------------
    async def FbaRemovalOrders(
        self,
        sid: int,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        *,
        date_type: ORDER_DATE_TYPE = "update_date",
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.FbaRemovalOrders:
        """查询亚马逊 FBA 移除订单的商品明细。

        ## Docs
        领星接口文档: 亚马逊源表数据.[查询亚马逊源报表 - 移除订单（新）](https://apidoc.lingxing.com/new/api-docs/SourceData/RemovalOrderListNew/)

        Args:
            sid (int): 领星店铺 ID。按该店铺对应的亚马逊卖家查询，返回结果可能包含该卖家的其他站点。
            start_date (str | datetime.date | datetime.datetime): 按 date_type 筛选的开始日期，包含当天。
            end_date (str | datetime.date | datetime.datetime): 按 date_type 筛选的结束日期，不包含当天。
            date_type (str): 日期筛选口径。update_date 按数据更新日期（默认），request_date 按移除申请日期。
            offset (int | None): 分页偏移量。
            length (int | None): 每页请求的记录数。请勿用 0 请求空页，领星仍可能返回记录。

        Returns:
            source.schema.FbaRemovalOrders: 本页移除订单明细、返回条数和匹配总数。

        Examples:
            按数据更新日期查询移除订单。下方输出只展示一条商品明细，计数保留原值。

            .. code-block:: python

                result = await client.source.FbaRemovalOrders(
                    sid=90001,
                    start_date="2026-11-09",
                    end_date="2026-11-16",
                    date_type="update_date",
                    length=2,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 业务状态码
                    "code": 0,
                    # 响应消息
                    "message": "success",
                    # 错误明细
                    "errors": [],
                    # 请求 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本次返回条数
                    "response_count": 1,
                    # 匹配总数
                    "total_count": 1,
                    # FBA 移除订单商品明细
                    "data": [
                        {
                            # 移除订单归属的领星店铺 ID；0 表示尚未确定归属店铺
                            "sid": 90002,
                            # 亚马逊卖家 ID
                            "seller_id": "AAAA0AAA000AB",
                            # 站点区域
                            "region": "na",
                            # 站点国家代码
                            "country_code": "CA",
                            # 亚马逊卖家 SKU
                            "msku": "000-00-AAAA-AA-00AA-0A0A-AA-AAC",
                            # 亚马逊 FNSKU
                            "fnsku": "A000A000A2",
                            # 领星本地 SKU
                            "lsku": "000-00-AAAA-AA-00AA-0A0A-AA-AAC",
                            # 领星商品名称
                            "product_name": "示例商品 002",
                            # 被移除库存的属性，例如 Sellable
                            "disposition": "Sellable",
                            # 移除订单编号
                            "removal_order_id": "0A0 1",
                            # 移除订单类型，例如 Return 或 Disposal
                            "removal_order_type": "Return",
                            # 移除订单状态
                            "removal_order_status": "Completed",
                            # 提交移除申请的时间，含时区偏移
                            "request_time": "2026-11-02T20:30:02-06:00",
                            # 订单最近更新的时间，含时区偏移
                            "update_time": "2026-11-09T13:15:13-06:00",
                            # 处理中件数
                            "processing_qty": 0,
                            # 已发货件数
                            "shipped_qty": 1,
                            # 已处置件数
                            "disposed_qty": 0,
                            # 已取消件数
                            "cancelled_qty": 0,
                            # 移除申请件数。对账公式：requested_qty = processing_qty + shipped_qty + disposed_qty + cancelled_qty。
                            "requested_qty": 1,
                            # 本条移除订单商品明细的总移除费
                            "removal_fee": 0.36,
                            # 移除费用的币种代码
                            "currency_code": "CAD",
                            # 退回货物的收件地址
                            "ship_to_address": "",
                        },
                    ],
                }
        """
        url = route.FBA_REMOVAL_ORDERS
        # 解析并验证参数
        args = {
            "sid": sid,
            "start_date": start_date,
            "end_date": end_date,
            "date_type": date_type,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.FbaRemovalOrders.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.FbaRemovalOrders.model_validate(data)

    # . FBA Removal Shipments --------------------------------------------------------------------------------------------------
    async def FbaRemovalShipments(
        self,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        *,
        sid: int | None = None,
        seller_id: str | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.FbaRemovalShipments:
        """查询亚马逊 FBA 移除货件的商品明细。

        ## Docs
        领星接口文档: 亚马逊源表数据.[查询亚马逊源报表 - 移除货件（新）](https://apidoc.lingxing.com/new/api-docs/SourceData/RemovalShipmentList/)

        Args:
            start_date (str | datetime.date | datetime.datetime): 发货开始日期，包含当天。
            end_date (str | datetime.date | datetime.datetime): 发货结束日期，不包含当天。
            sid (int | None): 领星店铺 ID。按该店铺对应的亚马逊卖家查询；与 seller_id 同传时，以 sid 为准。
            seller_id (str | None): 亚马逊卖家 ID。
            offset (int | None): 分页偏移量。
            length (int | None): 每页请求的记录数。请勿用 0 请求空页，领星仍可能返回记录。

        Returns:
            source.schema.FbaRemovalShipments: 本页移除货件明细、返回条数和匹配总数。

        Examples:
            按发货日期查询移除货件。下方只展示一条货件明细，计数保留原值。

            .. code-block:: python

                result = await client.source.FbaRemovalShipments(
                    start_date="2026-11-04",
                    end_date="2026-11-14",
                    sid=90003,
                    seller_id="AAAA0AAA000AD",
                    length=3,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 业务状态码
                    "code": 0,
                    # 响应消息
                    "message": "success",
                    # 错误明细
                    "errors": [],
                    # 请求 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本次返回条数
                    "response_count": 3,
                    # 匹配总数
                    "total_count": 3,
                    # 本页移除货件明细
                    "data": [
                        {
                            # 领星店铺 ID
                            "sid": 90004,
                            # 领星站点 ID
                            "mid": 2,
                            # 站点国家名称
                            "country": "加拿大",
                            # 亚马逊卖家 ID
                            "seller_id": "AAAA0AAA000AD",
                            # 领星店铺帐号名称
                            "seller_account_name": "示例名称 002",
                            # 店铺信息列表
                            "sellers": [
                                {
                                    # 领星站点 ID
                                    "mid": 2,
                                    # 领星店铺 ID
                                    "sid": 90004,
                                    # 领星店铺名称
                                    "seller_name": "示例名称 002",
                                    # 站点国家名称
                                    "country": "加拿大",
                                },
                            ],
                            # 亚马逊 SKU
                            "msku": "000-00-AAAA-AA-00AA-0A0A-AA-AAB",
                            # 亚马逊FNSKU
                            "fnsku": "A000A000AE",
                            # 商品信息列表
                            "products": [
                                {
                                    # 领星本地 SKU
                                    "lsku": "000-00-AAAA-AA-00AA-0A0A-AA-AAB",
                                    # 领星产品名称
                                    "product_name": "示例名称 003",
                                },
                            ],
                            # 被移除库存的属性，例如 Sellable 或 Unsellable
                            "disposition": "Sellable",
                            # 移除订单编号
                            "removal_order_id": "AA 4",
                            # 移除订单类型
                            "removal_order_type": "Return",
                            # 提交移除申请的时间，含时区偏移
                            "request_time": "2026-11-02T18:29:14-08:00",
                            # 货件业务标识，与 uuid_seq 一起识别一条移除货件明细
                            "uuid": "00a00aaa00aaa00a0aaaaaaa0000a0a2",
                            # 同一货件业务标识下的明细序号
                            "uuid_seq": 1,
                            # 已发货商品数量
                            "shipped_qty": 1,
                            # 实际发货时间，含时区偏移
                            "shipment_time": "2026-11-05T11:29:08-08:00",
                            # 同一发货时间的 Unix 时间戳，单位为秒
                            "shipment_time_ts": 1793906948,
                            # 承运商
                            "carrier": "AMZL_CA_PREMIUM",
                            # 运单号
                            "tracking_number": "AAA000000000004",
                            # 移除货件的仓库入库单号
                            "warehouse_inbound_number": "AAA000000000003",
                            # 移除货件收货地址
                            "ship_to_address": {
                                # 国家代码
                                "country_code": "",
                                # 州/省
                                "state": "",
                                # 城市
                                "city": "",
                                # 县/郡
                                "county": "",
                                # 区/镇
                                "district": "",
                                # 详细地址
                                "address": "",
                                # 地址行1
                                "address_line1": "",
                                # 地址行2
                                "address_line2": "",
                                # 地址行3
                                "address_line3": "",
                                # 邮编
                                "postcode": "",
                                # 收件人名称
                                "name": "",
                                # 收件人电话
                                "phone": "",
                            },
                        },
                    ],
                }
        """
        url = route.FBA_REMOVAL_SHIPMENTS
        # 解析并验证参数
        args = {
            "start_date": start_date,
            "end_date": end_date,
            "sid": sid,
            "seller_id": seller_id,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.FbaRemovalShipments.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.FbaRemovalShipments.model_validate(data)

    # . FBA Inventory ----------------------------------------------------------------------------------------------------------
    async def FbaInventory(
        self,
        sid: int,
        *,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.FbaInventory:
        """查询指定领星店铺的亚马逊 FBA 库存源数据。

        ## Docs
        领星接口文档: 亚马逊源表数据.[查询亚马逊源报表 - FBA 库存](https://apidoc.lingxing.com/new/api-docs/SourceData/ManageInventory/)

        Args:
            sid (int): 领星店铺 ID。
            offset (int | None): 分页偏移量。
            length (int | None): 每页请求的记录数。请勿用 0 请求空页，领星仍可能返回记录。

        Returns:
            source.schema.FbaInventory: 本页库存明细、返回条数和匹配总数。

        Examples:
            查询库存的第一页。下方只展示一条库存明细，计数保留原值。

            .. code-block:: python

                result = await client.source.FbaInventory(
                    sid=90002,
                    offset=0,
                    length=2,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 业务状态码
                    "code": 0,
                    # 响应消息
                    "message": "success",
                    # 错误明细
                    "errors": [],
                    # 请求 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本次返回条数
                    "response_count": 2,
                    # 匹配总数
                    "total_count": 390,
                    # 本页库存明细
                    "data": [
                        {
                            # 商品ASIN。
                            "asin": "A00AAAAAFK",
                            # 亚马逊SKU [原字段 'sku']。
                            "msku": "000-AA-00AA-0A-AF",
                            # 亚马逊FNSKU。
                            "fnsku": "A000AA011R",
                            # 商品标题 [原字段 'product_name']。
                            "title": "示例商品 206",
                            # 商品状态。
                            "condition": "",
                            # 商品单位标准价格 [原字段 'your_price']。
                            "standard_price": 0.0,
                            # 商品单位到手价格。
                            "landed_price": 0.0,
                            # 商品单位体积 [原字段 'per_unit_volume']。
                            "item_volume": 0.0,
                            # 商品单位采购成本 [原字段 'cg_price']。
                            "cost_of_goods": 0.0,
                            # 是否是FBM配送 (Yes, No)。
                            "mfn_listing_exists": "",
                            # FBM可售库存数量 [原字段 'mfn_fulfillable_quantity']。
                            "mfn_fulfillable_qty": 0,
                            # 是否是FBA配送 (Yes, No)。
                            "afn_listing_exists": "",
                            # FBA可售库存数量 [原字段 'afn_fulfillable_quantity']。
                            "afn_fulfillable_qty": 0,
                            # FBA不可售库存数量 [原字段 'afn_unsellable_quantity']。
                            "afn_unsellable_qty": 0,
                            # FBA预留库存数量 [原字段 'afn_reserved_quantity']。
                            "afn_reserved_qty": 0,
                            # FBA 仓内库存件数 [原字段 'afn_warehouse_quantity']。按本接口可见分项对账：afn_warehouse_qty ≈ afn_fulfillable_qty + afn_unsellable_qty + afn_reserved_qty。差额可能来自亚马逊运营中心之间的调拨量（afn-fc-transfer-quantity），本接口未单独返回该字段。
                            "afn_warehouse_qty": 0,
                            # FBA 发货计划入库的库存数量 [原字段 'afn_inbound_working_quantity']。
                            "afn_inbound_working_qty": 0,
                            # FBA 发货在途的库存数量 [原字段 'afn_inbound_shipped_quantity']。
                            "afn_inbound_shipped_qty": 0,
                            # FBA 发货入库接收中的库存数量 [原字段 'afn_inbound_receiving_quantity']。
                            "afn_inbound_receiving_qty": 0,
                            # FBA 总库存件数 [原字段 'afn_total_quantity']。对账公式：afn_total_qty = afn_warehouse_qty + afn_inbound_working_qty + afn_inbound_shipped_qty + afn_inbound_receiving_qty。
                            "afn_total_qty": 0,
                            # 库存更新时间 (北京时间) [原字段 'gmt_modified']。
                            "update_time": "2024-11-19 18:52:40",
                        },
                    ],
                }
        """
        url = route.FBA_INVENTORY
        # 解析并验证参数
        args = {
            "sid": sid,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.Seller.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.FbaInventory.model_validate(data)

    # . FBA Reserved Inventory -------------------------------------------------------------------------------------------------
    async def FbaReservedInventory(
        self,
        sid: int,
        *,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.FbaReservedInventory:
        """查询指定领星店铺的亚马逊 FBA 预留库存。

        ## Docs
        领星接口文档: 亚马逊源表数据.[查询亚马逊源报表 - 预留库存](https://apidoc.lingxing.com/new/api-docs/SourceData/ReservedInventory/)

        Args:
            sid (int): 领星店铺 ID。
            offset (int | None): 分页偏移量。
            length (int | None): 每页请求的记录数。请勿用 0 请求空页，领星仍可能返回记录。

        Returns:
            source.schema.FbaReservedInventory: 本页预留库存明细、返回条数和匹配总数。

        Examples:
            查询预留库存的第一页。下方只展示一条库存明细，计数保留原值。

            .. code-block:: python

                result = await client.source.FbaReservedInventory(
                    sid=90002,
                    offset=0,
                    length=2,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 业务状态码
                    "code": 0,
                    # 响应消息
                    "message": "success",
                    # 错误明细
                    "errors": [],
                    # 请求 ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本次返回条数
                    "response_count": 2,
                    # 匹配总数
                    "total_count": 384,
                    # 本页预留库存明细
                    "data": [
                        {
                            # 商品ASIN。
                            "asin": "A00AAAAAFK",
                            # 亚马逊SKU [原字段 'sku']。
                            "msku": "000-AA-00AA-0A-AF",
                            # 亚马逊FNSKU。
                            "fnsku": "A000AA011L",
                            # 商品标题 [原字段 'product_name']。
                            "title": "示例商品 201",
                            # 亚马逊运营中心处理中而预留的库存件数 [原字段 'reserved_fc_processing']。
                            "afn_reserved_fc_processing_qty": 0,
                            # FBA 在库调仓中的库存数量 [原字段 'reserved_fc_transfers']。
                            "afn_reserved_fc_transfers_qty": 0,
                            # 为买家订单预留的库存件数 [原字段 'reserved_customerorders']。
                            "afn_reserved_customer_order_qty": 0,
                            # FBA 预留库存总件数 [原字段 'reserved_qty']。按本接口可见分项对账：afn_reserved_qty ≈ afn_reserved_fc_processing_qty + afn_reserved_fc_transfers_qty + afn_reserved_customer_order_qty。
                            "afn_reserved_qty": 0,
                            # 库存更新时间 [原字段 'gmt_modified']。
                            "update_time": "2024-11-19 18:52:40",
                        },
                    ],
                }
        """
        url = route.FBA_RESERVED_INVENTORY
        # 解析并验证参数
        args = {
            "sid": sid,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.Seller.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.FbaReservedInventory.model_validate(data)

    # . FBA Inventory Health ---------------------------------------------------------------------------------------------------
    async def FbaInventoryHealth(
        self,
        sids: int | list[int],
        *,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.FbaInventoryHealth:
        """查询一个或多个亚马逊店铺的 FBA 库存健康数据。

        ## Docs
        领星接口文档: 亚马逊源表数据.[查询亚马逊源报表：库龄表](https://apidoc.lingxing.com/new/api-docs/SourceData/getFbaAgeList/)

        Args:
            sids (int | list[int]): 领星店铺 ID；传单个 ID 或非空 ID 列表。
            offset (int | None): 从结果开头跳过的记录数。
            length (int | None): 每页请求的记录数；省略时领星返回最多 20 条。

        Returns:
            source.schema.FbaInventoryHealth: 本页库存健康记录及匹配总数。每条记录的 sid 标识所属店铺。

        Examples:
            查询两个店铺。下方是已验证响应的节选，data 只展示第一条，响应计数保持原值。

            .. code-block:: python

                result = await client.source.FbaInventoryHealth(sids=[90002, 90001], offset=0, length=150)
                print(result.model_dump())

            .. code-block:: python

                {
                    # 业务状态码
                    'code': 0,
                    # 提示信息
                    'message': 'success',
                    # 错误明细
                    'errors': [],
                    # 请求链路 ID
                    'request_id': '123B44C1-ECBC-251A-D3F9-E0D49B2DEC85',
                    # 响应时间
                    'response_time': '2001-05-07 05:14:42',
                    # 本页实际记录数
                    'response_count': 110,
                    # 匹配总记录数
                    'total_count': 110,
                    # 本页库存健康记录
                    'data': [
                        {
                            # 该行所属的领星店铺 ID。
                            'sid': 90002,
                            # 站点国家 [原字段 'marketplace']
                            'country': 'US',
                            # 商品ASIN
                            'asin': 'A0AAAAAADT',
                            # 亚马逊SKU [原字段 'sku']
                            'msku': '000-0-AAA-AA-00AA-0A0A-AA-AAD',
                            # 亚马逊FNSKU
                            'fnsku': 'A000AAAA4D',
                            # 商品标题 [原字段 'product_name']
                            'title': '示例商品 094',
                            # 商品状态
                            'condition': '',
                            # 商品类目 [原字段 'product_group']
                            'category': 'gl_office_product',
                            # 商品类目排名 [原字段 'sales_rank']
                            'category_rank': 0,
                            # 商品仓储类型
                            'storage_type': 'Standard',
                            # 库存占用总体积，不包括待移除库存占用的体积；单位见 volume_unit。
                            'storage_volume': 0.0,
                            # 单件商品体积，单位见 volume_unit。
                            'item_volume': 0.0,
                            # 体积单位 [原字段 'volume_unit_measurement']
                            'volume_unit': '',
                            # 可售库存数量 [原字段 'available']
                            'afn_fulfillable_qty': 0,
                            # 待移除库存数量 [原字段 'pending_removal_quantity']
                            'afn_pending_removal_qty': -1,
                            # FBA 发货计划入库的库存数量 [原字段 'inbound_working']
                            'afn_inbound_working_qty': 0,
                            # FBA 发货在途的库存数量 [原字段 'inbound_shipped']
                            'afn_inbound_shipped_qty': 0,
                            # FBA 发货入库接收中的库存数量 [原字段 'inbound_received']
                            'afn_inbound_receiving_qty': 0,
                            # FBA 入库总件数 [原字段 'inbound_quantity']。对账公式：afn_inbound_total_qty = afn_inbound_working_qty + afn_inbound_shipped_qty + afn_inbound_receiving_qty。
                            'afn_inbound_total_qty': 0,
                            # 库龄0-30天的库存数量 [原字段 'inv_age_0_to_30_days']
                            'age_0_to_30_days_qty': 0,
                            # 库龄31-60天的库存数量 [原字段 'inv_age_31_to_60_days']
                            'age_31_to_60_days_qty': 0,
                            # 库龄61-90天的库存数量 [原字段 'inv_age_61_to_90_days']
                            'age_61_to_90_days_qty': 0,
                            # 库龄91-180天的库存数量 [原字段 'inv_age_91_to_180_days']
                            'age_91_to_180_days_qty': 0,
                            # 库龄181-270天的库存数量 [原字段 'inv_age_181_to_270_days']
                            'age_181_to_270_days_qty': 0,
                            # 库龄271-330天的库存数量 [原字段 'inv_age_271_to_330_days_quantity']
                            'age_271_to_330_days_qty': 0,
                            # 库龄331-365天的库存数量 [原字段 'inv_age_331_to_365_days']
                            'age_331_to_365_days_qty': 0,
                            # 库龄365天以上的库存数量 [原字段 'inv_age_365_plus_days']
                            'age_365_plus_days_qty': 0,
                            # 库龄 0–90 天的库存汇总件数 [原字段 'inv_age_0_to_90_days']。对账公式：age_0_to_90_days_qty = age_0_to_30_days_qty + age_31_to_60_days_qty + age_61_to_90_days_qty。
                            'age_0_to_90_days_qty': 0,
                            # 库龄 181–330 天的库存汇总件数 [原字段 'inv_age_181_to_330_days']。对账公式：age_181_to_330_days_qty = age_181_to_270_days_qty + age_271_to_330_days_qty。
                            'age_181_to_330_days_qty': 0,
                            # 库龄 271–365 天的库存汇总件数 [原字段 'inv_age_271_to_365_days']。对账公式（已验证样本）：age_271_to_365_days_qty = age_271_to_330_days_qty + age_331_to_365_days_qty。
                            'age_271_to_365_days_qty': 0,
                            # 库龄 180–365 天档的长期仓储费计费件数 [原字段 'qty_to_be_charged_ltsf_6_mo']
                            'ltsf_180_to_365_days_qty': 0,
                            # 库龄 180–365 天档的预计长期仓储费 [原字段 'projected_ltsf_6_mo']
                            'estimated_ltsf_180_to_365_fee': 0.0,
                            # 库龄365天以上收取长期仓储费的库存数量 [原字段 'qty_to_be_charged_ltsf_12_mo']
                            'ltsf_365_plus_days_qty': 0,
                            # 库龄365天以上预估收取长期仓储费的金额 [原字段 'projected_ltsf_12_mo']
                            'estimated_ltsf_365_plus_fee': 0.0,
                            # 预估截至下一收费日期 (每月15日) 长期仓储费金额 [原字段 'estimated_ltsf_next_charge']
                            'estimated_ltsf_next_charge_fee': 0.0,
                            # 是否免除低库存费 (Yes, No) [原字段 'exempted_from_low_inventory_level_fee']
                            'is_lilf_exempted': 'Yes',
                            # 当前周是否收取低库存费 (Yes, No) [原字段 'low_Inventory_Level_fee_applied_in_current_week']
                            'is_lilf_applied_in_current_week': 'No',
                            # 是否免除低库存成本覆盖费 (Yes, No) [原字段 'exempted_from_low_inventory_cost_coverage_fee']
                            'is_licc_exempted': '',
                            # 当前周是否收取低库存成本覆盖费 (Yes, No) [原字段 'low_inventory_cost_coverage_fee_applied_in_current_week']
                            'is_licc_applied_in_current_week': '',
                            # 未来 30 天预计仓储费，包括月度仓储费和长期仓储费 [原字段 'estimated_storage_cost_next_month']
                            'estimated_30_days_storage_fee': 0.0,
                            # 商品标准价 (不包含促销, 运费, 积分) [原字段 'your_price']
                            'standard_price': 0.0,
                            # 商品促销价 [原字段 'sales_price']
                            'sale_price': 0.0,
                            # 商品详情页的 Featured Offer 价格 [原字段 'featuredoffer_price']
                            'featured_offer_price': 29.98,
                            # 亚马逊商城同款新品最低价，含运费 [原字段 'lowest_price_new_plus_shipping']
                            'lowest_price': 0.0,
                            # 商品最低二手价 (含运费) [原字段 'lowest_price_used']
                            'lowest_used_price': 0.0,
                            # 最近7天发货数量 [原字段 'units_shipped_t7']
                            'shipped_7d_qty': 0,
                            # 最近7天发货销售额 [原字段 'sales_shipped_last_7_days']
                            'shipped_7d_amt': 0.0,
                            # 最近30天发货数量 [原字段 'units_shipped_t30']
                            'shipped_30d_qty': 0,
                            # 最近30天发货销售额 [原字段 'sales_shipped_last_30_days']
                            'shipped_30d_amt': 0.0,
                            # 最近60天发货数量 [原字段 'units_shipped_t60']
                            'shipped_60d_qty': 2,
                            # 最近60天发货销售额 [原字段 'sales_shipped_last_60_days']
                            'shipped_60d_amt': 59.96,
                            # 最近90天发货数量 [原字段 'units_shipped_t90']
                            'shipped_90d_qty': 4,
                            # 最近90天发货销售额 [原字段 'sales_shipped_last_90_days']
                            'shipped_90d_amt': 119.92,
                            # 库存售出率 (过去 90 天销量除以平均可售库存) [原字段 'sell_through']
                            'sell_through_rate': -1.0,
                            # 在亚马逊运营中心存放超过 180 天、且连续至少 6 个月未售出的库存件数 [原字段 'no_sale_last_6_months']
                            'historical_no_sale_6m_qty': 0,
                            # 历史短期供货天数 [原字段 'short_term_historical_days_of_supply']
                            'historical_st_days_of_supply': 1.0,
                            # 历史长期供货天数 [原字段 'long_term_historical_days_of_supply']
                            'historical_lt_days_of_supply': 3.0,
                            # 历史供货天数。短期和长期原值均非空时，可按 historical_days_of_supply = max(historical_st_days_of_supply, historical_lt_days_of_supply) 核对。
                            'historical_days_of_supply': 3.0,
                            # 预估可供货天数 [原字段 'days_of_supply']
                            'estimated_days_of_supply': 0,
                            # 基于过去30天数据预估可供货周数 [原字段 'weeks_of_cover_t30']
                            'estimated_weeks_of_cover_30d': 0.0,
                            # 基于过去90天数据预估可供货周数 [原字段 'weeks_of_cover_t90']
                            'estimated_weeks_of_cover_90d': 0.0,
                            # 预估冗余库存数量 [原字段 'estimated_excess_quantity']
                            'estimated_excess_qty': 0,
                            # 库存健康状态 [原字段 'fba_inventory_level_health_status']
                            'inventory_health_status': 'Out of stock',
                            # 库存预警信息 [原字段 'alert']
                            'inventory_alert': '',
                            # 亚马逊建议维持的健康库存件数 [原字段 'healthy_inventory_level']
                            'recommended_healthy_qty': 0,
                            # 推荐最低库存水平 [原字段 'fba_minimum_inventory_level']
                            'recommended_minimum_qty': 163,
                            # 推荐移除库存数量 [原字段 'recommended_removal_quantity']
                            'recommended_removal_qty': 0,
                            # 推荐促销价格
                            'recommended_sales_price': 0.0,
                            # 推荐促销天数 [原字段 'recommended_sale_duration_days']
                            'recommended_sales_days': 0,
                            # 推荐操作
                            'recommended_action': 'SendToFBA',
                            # 预计推荐操作节省仓储费用 [原字段 'estimated_cost_savings_of_recommended_actions']
                            'estimated_savings_of_recommended_actions': 0.0,
                            # 货币代码 [原字段 'currency']
                            'currency_code': 'USD',
                            # 库存报表的快照日期 [原字段 'snapshot_date']
                            'report_date': '2026-11-26',
                        },
                    ],
                }
        """
        url = route.FBA_INVENTORY_HEALTH
        # 解析并验证参数
        args = {
            "sids": sids,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.FbaInventoryHealth.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.FbaInventoryHealth.model_validate(data)

    # . FBA Inventory Adjustments ----------------------------------------------------------------------------------------------
    async def FbaInventoryAdjustments(
        self,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        *,
        sids: int | list[int] | None = None,
        search_field: SEARCH_FIELD | None = None,
        search_value: str | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.FbaInventoryAdjustments:
        """按报表日期查询亚马逊 FBA 库存调整记录。

        ## Docs
        - 领星接口文档: 亚马逊源表数据.[查询亚马逊源报表 - 盘存记录](https://apidoc.lingxing.com/new/api-docs/SourceData/AdjustmentList/)

        Args:
            start_date (str | date | datetime): 库存调整报表的起始日期（report_date，含当天）。
            end_date (str | date | datetime): 库存调整报表的结束日期（report_date，含当天）。
            sids (int | list[int] | None): 领星店铺 ID 或 ID 列表；不传时不按店铺筛选。
            search_field (str | None): 搜索字段：asin、msku、fnsku、title、transaction_item_id。按 ASIN 筛选实测未生效；需要按商品筛选时，使用 msku 或 fnsku。
            search_value (str | None): 搜索值。要按字段搜索，请同时传入 search_field 和 search_value；实测只传其中一项时未筛选。
            offset (int | None): 分页偏移量。
            length (int | None): 分页长度，领星接受 1–10000，不传时默认 20。

        Returns:
            source.schema.FbaInventoryAdjustments: 库存调整明细及分页计数。

        Examples:
            查询指定店铺和日期范围内某个 MSKU 的库存调整记录。

            .. code-block:: python

                result = await client.source.FbaInventoryAdjustments(
                    start_date='2026-10-01',
                    end_date='2026-10-31',
                    sids=[90003],
                    search_field='msku',
                    search_value='000-0-AAA-AA-00AA-0A0A-AA-AAF',
                    offset=0,
                    length=4,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码。
                    "code": 0,
                    # 响应消息。
                    "message": 'success',
                    # 错误明细。
                    "errors": [],
                    # 请求链路 ID。
                    "request_id": '123B44C1-ECBC-251A-D3F9-E0D49B2DEC85',
                    # 响应时间。
                    "response_time": '2001-05-07 05:14:42',
                    # 本页条目数。
                    "response_count": 1,
                    # 符合条件的记录总数。
                    "total_count": 1,
                    # 库存调整明细列表。
                    "data": [
                        {
                            # 领星店铺 ID。
                            "sid": 90003,
                            # 库存调整交易编号。
                            "transaction_item_id": '00000000000015',
                            # 亚马逊运营中心编码。
                            "fulfillment_center_id": 'LGB7',
                            # 卖家商品库存编码（MSKU）。
                            "msku": '000-0-AAA-AA-00AA-0A0A-AA-AAF',
                            # 亚马逊物流库存编码（FNSKU）。
                            "fnsku": 'A000AAAAAG',
                            # 商品标题。 [原字段 'item_name']
                            "title": '示例商品 007',
                            # 本条记录的库存调整件数。 [原字段 'quantity']
                            "adjustment_qty": 1,
                            # 库存调整原因代码。 [原字段 'reason']
                            "adjustment_reason": 'N',
                            # 库存调整原因说明。 [原字段 'reason_text']
                            "adjustment_reason_desc": 'Transfer from holding account',
                            # 实际库存状况，如 SELLABLE、DEFECTIVE、CUSTOMER_DAMAGED。
                            "disposition": 'SELLABLE',
                            # 库存调整报表日期，也是起止日期的筛选依据。
                            "report_date": '2026-10-03',
                        },
                    ],
                }
        """
        url = route.FBA_INVENTORY_ADJUSTMENTS
        # 解析并验证参数
        args = {
            "start_date": start_date,
            "end_date": end_date,
            "sids": sids,
            "search_field": search_field,
            "search_value": search_value,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.FbaInventoryAdjustments.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.FbaInventoryAdjustments.model_validate(data)

    # 报告导出 - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    # . Export Report Task -----------------------------------------------------------------------------------------------------
    async def ExportReportTask(
        self,
        seller_id: str,
        marketplace_ids: str | list[str],
        region: REPORT_REGION,
        report_type: str,
        start_time: str | datetime.date | datetime.datetime | None = None,
        end_time: str | datetime.date | datetime.datetime | None = None,
    ) -> schema.ExportReportTask:
        """为指定亚马逊卖家创建一次报告导出任务。

        ## Docs
        领星接口文档: 亚马逊源表数据.[报告导出 - 创建导出任务](https://apidoc.lingxing.com/new/api-docs/Statistics/reportCreateReportExportTask/)

        Args:
            seller_id (str): 亚马逊卖家 ID，取自店铺的 Seller.seller_id。
            marketplace_ids (str | list[str]): 亚马逊市场 ID；可传一个 ID 或 ID 列表，发送时统一为列表。
            region (str): 亚马逊站点区域：na 为北美，eu 为欧洲，fe 为远东。
            report_type (str): 亚马逊报告类型，使用所需报表对应的报告类型代码。
            start_time (str | date | datetime | None): 报告数据开始时间；按 UTC 发送，不带时区按 UTC 解释，仅在报告支持日期时传入。
            end_time (str | date | datetime | None): 报告数据结束时间；按 UTC 发送，不带时区按 UTC 解释，仅在报告支持日期时传入。

        Returns:
            source.schema.ExportReportTask: 新建导出任务的回执，包含查询用的任务 ID。

        Examples:
            为一个站点发起预留库存快照导出。 下方为脱敏示例。

            .. code-block:: python

                result = await client.source.ExportReportTask(
                    seller_id='EXAMPLESELLER001',
                    marketplace_ids=['ATVPDKIKX0DER'],
                    region='na',
                    report_type='GET_RESERVED_INVENTORY_DATA',
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 业务状态码
                    'code': 0,
                    # 响应消息
                    'message': 'success',
                    # 错误信息
                    'errors': [],
                    # 请求 ID
                    'request_id': '123B44C1-ECBC-251A-D3F9-E0D49B2DEC85',
                    # 响应时间
                    'response_time': '2001-05-07 05:14:42',
                    # 本次返回对象的数量
                    'response_count': 1,
                    # 匹配对象数
                    'total_count': 1,
                    # 业务数据
                    'data': {
                        # 报告导出任务 ID，传给 ExportReportResult 查询任务进度。
                        'task_id': '00000000-0000-4000-8000-000000000001',
                    },
                }
        """
        url = route.EXPORT_REPORT_TASK
        # 解析并验证参数
        args = {
            "seller_id": seller_id,
            "marketplace_ids": marketplace_ids,
            "region": region,
            "report_type": report_type,
            "start_time": start_time,
            "end_time": end_time,
        }
        try:
            p = param.ExportReportTask.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.ExportReportTask.model_validate(data)

    # . Export Report Result ---------------------------------------------------------------------------------------------------
    async def ExportReportResult(
        self,
        seller_id: str,
        task_id: str,
        region: REPORT_REGION,
    ) -> schema.ExportReportResult:
        """查询已有亚马逊报告导出任务的进度和结果。

        ## Docs
        领星接口文档: 亚马逊源表数据.[报告导出 - 查询导出任务结果](https://apidoc.lingxing.com/new/api-docs/Statistics/reportQueryReportExportTask/)

        Args:
            seller_id (str): 亚马逊卖家 ID，取自店铺的 Seller.seller_id。
            task_id (str): 报告导出任务 ID，取自 ExportReportTask 响应的 data.task_id。
            region (str): 亚马逊站点区域，沿用创建该报告导出任务时传入的 region（包括大小写）。

        Returns:
            source.schema.ExportReportResult: 按 data.progress_status 判断是否已完成；业务状态码为 0 不代表导出成功。刚创建的任务可能先返回 UNKNOWN，可用同一 task_id 稍后查询。

        Examples:
            查询同一个导出任务；确认 DONE 且拿到非空文件 ID 和链接后再下载。 下方为脱敏示例。

            .. code-block:: python

                result = await client.source.ExportReportResult(
                    seller_id='EXAMPLESELLER001',
                    task_id='00000000-0000-4000-8000-000000000001',
                    region='na',
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 业务状态码
                    'code': 0,
                    # 响应消息
                    'message': 'success',
                    # 错误信息
                    'errors': [],
                    # 请求 ID
                    'request_id': '123B44C1-ECBC-251A-D3F9-E0D49B2DEC85',
                    # 响应时间
                    'response_time': '2001-05-07 05:14:42',
                    # 本次返回对象的数量
                    'response_count': 1,
                    # 匹配对象数
                    'total_count': 1,
                    # 业务数据
                    'data': {
                        # 报告文件 ID，非空时可用于 ExportReportRefresh 续期下载链接；空字符串表示没有可用文件 ID，不要与创建导出任务返回的 task_id 混用。
                        'report_document_id': 'example-report-document-001',
                        # 报告生成状态：IN_PROGRESS 导出中、CANCELLED 已取消、DONE 已完成、FATAL 导出失败、IN_QUEUE 排队中、UNKNOWN 未知；UNKNOWN 不一定是终态。
                        'progress_status': 'DONE',
                        # 报告内容的压缩算法（例如 GZIP）；非空时按返回值选择解压方式，空字符串表示领星未提供算法，不表示文件未压缩。
                        'compression_algorithm': '',
                        # 报告下载链接，有效期 5 分钟；当 progress_status 为 DONE 且链接非空时，请及时下载。领星返回 null 时，本字段为空字符串。
                        'url': 'https://example.invalid/report/original',
                    },
                }
        """
        url = route.EXPORT_REPORT_RESULT
        # 解析并验证参数
        args = {
            "seller_id": seller_id,
            "task_id": task_id,
            "region": region,
        }
        try:
            p = param.ExportReportResult.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.ExportReportResult.model_validate(data)

    # . Export Report Refresh --------------------------------------------------------------------------------------------------
    async def ExportReportRefresh(
        self,
        seller_id: str,
        report_document_id: str,
        region: REPORT_REGION,
    ) -> schema.ExportReportRefresh:
        """为已有亚马逊报告续期下载链接，不创建新的导出任务。

        ## Docs
        领星接口文档: 亚马逊源表数据.[报告导出 - 报告下载链接续期](https://apidoc.lingxing.com/new/api-docs/Statistics/AmazonReportExportTask/)

        Args:
            seller_id (str): 亚马逊卖家 ID，取自店铺的 Seller.seller_id。
            report_document_id (str): 报告文件 ID，取自 ExportReportResult 响应的 data.report_document_id。
            region (str): 亚马逊站点区域，沿用创建该报告导出任务时传入的 region（包括大小写）。

        Returns:
            source.schema.ExportReportRefresh: 同一份报告的文件 ID 与续期后的下载链接。

        Examples:
            使用查询结果中的报告文件 ID，取得同一份报告的新下载链接。 下方为脱敏示例。

            .. code-block:: python

                result = await client.source.ExportReportRefresh(
                    seller_id='EXAMPLESELLER001',
                    report_document_id='example-report-document-001',
                    region='na',
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 业务状态码
                    'code': 0,
                    # 响应消息
                    'message': 'success',
                    # 错误信息
                    'errors': [],
                    # 请求 ID
                    'request_id': '123B44C1-ECBC-251A-D3F9-E0D49B2DEC85',
                    # 响应时间
                    'response_time': '2001-05-07 05:14:42',
                    # 本次返回对象的数量
                    'response_count': 1,
                    # 匹配对象数
                    'total_count': 1,
                    # 业务数据
                    'data': {
                        # 此次续期的报告文件 ID。
                        'report_document_id': 'example-report-document-001',
                        # 续期获得的报告下载链接，非空时可下载该报告。
                        'url': 'https://example.invalid/report/renewed',
                    },
                }
        """
        url = route.EXPORT_REPORT_REFRESH
        # 解析并验证参数
        args = {
            "seller_id": seller_id,
            "report_document_id": report_document_id,
            "region": region,
        }
        try:
            p = param.ExportReportRefresh.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.ExportReportRefresh.model_validate(data)
