# -*- coding: utf-8 -*-c
from __future__ import annotations

import datetime
from typing import Literal
from lingxingapi import errors
from lingxingapi.base.api import BaseAPI
from lingxingapi.finance import param, route, schema

# Type Aliases ---------------------------------------------------------------------------------------------------------
TRANSACTION_SEARCH_FIELD = Literal[
    "transaction_id",
    "transaction_number",
    "amazon_order_id",
    "settlement_id",
]
SETTLEMENT_SEARCH_FIELD = Literal[
    "settlement_id",
    "settlement_number",
]
LEDGER_EVENT_TYPE = Literal[
    "Shipments",
    "CustomerReturns",
    "WhseTransfers",
    "Receipts",
    "VendorReturns",
    "Adjustments",
]
LEDGER_DISPOSITION = Literal[
    "SELLABLE",
    "UNSELLABLE",
    "ALL",
]
ADS_TYPE = Literal["SP", "SB", "SBV", "SD"]
ADS_INVOICE_SEARCH_FIELD = Literal[
    "invoice_id",
    "msku",
    "asin",
    "campaign_name",
]
ADS_CAMPAIGN_INVOICE_SEARCH_FIELD = Literal[
    "item",
    "campaign_name",
]
RECEIVABLE_SORT_FIELD = Literal[
    "opening_balance",
    "income_amt",
    "refund_amt",
    "expense_amt",
    "other_amt",
    "income",
    "refund",
    "spend",
    "other",
]
INCOME_STATEMENT_TRANSACTION_STATUS = Literal[
    "Disbursed",
    "Deferred",
    "DisbursedAndSettled",
    "DisbursedAndPreSettled",
    "All",
]


# API ------------------------------------------------------------------------------------------------------------------
class FinanceAPI(BaseAPI):
    """领星API `财务数据` 接口

    ## Notice
    请勿直接实例化此类
    """

    # 公共 API --------------------------------------------------------------------------------------
    # . 用户自定义费用管理 - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    async def UserFeeTypes(self) -> schema.UserFeeTypes:
        """查询用户自定义费用类型列表。

        ## Docs
        领星接口文档: 财务.[查询费用类型列表](https://apidoc.lingxing.com/new/api-docs/Finance/feeManagementType/)

        Returns:
            finance.schema.UserFeeTypes: 费用类型列表及响应信息；缺失的元信息沿用SDK默认生成行为。

        Examples:
            获取费用类型列表。

            .. code-block:: python

                result = await client.finance.UserFeeTypes()
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息，兼容原字段msg
                    "message": "操作成功",
                    # 错误信息
                    "errors": [],
                    # 请求ID，原响应缺失时默认为空字符串
                    "request_id": "",
                    # 响应时间，原响应缺失时由SDK使用本地当前时间生成
                    "response_time": "2001-05-07 05:14:42",
                    # 响应数据量
                    "response_count": 1,
                    # 总数据量
                    "total_count": 1,
                    # 响应数据
                    "data": [
                        {
                            # 排序序号 [原字段 'sort']
                            "seq": 0,
                            # 费用类型ID [原字段 'id']
                            "fee_type_id": 1000001,
                            # 费用类型名称 [原字段 'name']
                            "fee_type_name": "示例费用类型",
                            # 备用ID
                            "fpoft_id": "300000000000000001",
                        },
                    ],
                }
        """
        url = route.USER_FEE_TYPES
        # 发送请求
        data = await self._request_with_sign("POST", url)
        return schema.UserFeeTypes.model_validate(data)

    # . 亚马逊交易数据 - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    async def Transactions(
        self,
        transaction_start_date: str | datetime.date | datetime.datetime | None = None,
        transaction_end_date: str | datetime.date | datetime.datetime | None = None,
        update_start_time: str | datetime.date | datetime.datetime | None = None,
        update_end_time: str | datetime.date | datetime.datetime | None = None,
        *,
        mids: int | list[int] | None = None,
        sids: int | list[int] | None = None,
        event_types: str | list[str] | None = None,
        transaction_type: str | None = None,
        search_field: TRANSACTION_SEARCH_FIELD | None = None,
        search_value: str | list[str] | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.Transactions:
        """查询结算中心的交易明细，每次调用返回一页。

        ## Docs
        领星接口文档: 财务.[查询结算中心 - 交易明细](https://apidoc.lingxing.com/new/api-docs/Finance/settlementTransactionList/)

        Args:
            transaction_start_date (str | datetime.date | datetime.datetime | None): 结算开始日期，双闭区间；建议与结束日期成对提供，日期相差不超过七天。
            transaction_end_date (str | datetime.date | datetime.datetime | None): 结算结束日期；单边日期可能扩大查询范围。
            update_start_time (str | datetime.date | datetime.datetime | None): 北京时间的记录修改开始时间，须与结束时间成对提供；SDK保留输入钟面值，不自动换时区。
            update_end_time (str | datetime.date | datetime.datetime | None): 北京时间的记录修改结束时间，须与开始时间成对提供；修改窗口不超过七天。
            mids (int | list[int] | None): 领星站点ID或ID列表；按站点筛选时不传sids。
            sids (int | list[int] | None): 领星店铺ID或ID列表；按店铺筛选时使用，不依赖mids进一步限制。
            event_types (str | list[str] | None): 请求来源名称，例如 ShipmentEventList；可用逗号分隔字符串或字符串列表。
            transaction_type (str | None): 筛选明细类别，对应返回的 event_detail_type，原请求字段为 type。
            search_field (TRANSACTION_SEARCH_FIELD | None): transaction_id 查询记录id，transaction_number 查询领星结算编号；也支持 amazon_order_id 和 settlement_id。
            search_value (str | list[str] | None): 接受单个非空字符串或字符串列表；单值自动包装为请求数组，多值用于批量匹配。
            offset (int | None): 记录偏移量，从0开始；按实际返回条数递增。
            length (int | None): 每页请求条数，服务端范围1至10000；None时沿用服务端默认值。

        无搜索值时，结算日期或修改窗口至少提供一种；settlement_id搜索也须提供时间窗口。
        可选参数为None时省略；不自动翻页，完整拉取需按offset继续读取并核对total_count。

        Returns:
            finance.schema.Transactions: 本页交易明细及响应元信息，data为明细列表。

        Examples:
            查询一页明细并打印默认输出，列表仅展示一条完整明细，计数保留完整响应值。

            .. code-block:: python

                result = await client.finance.Transactions(
                    offset=0,
                    length=2,
                    sids=[10005],
                    transaction_start_date="2026-10-06",
                    transaction_end_date="2026-10-08",
                    event_types="ShipmentEventList",
                    search_field="amazon_order_id",
                    search_value=['000-0000000-0001385'],
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # SDK提示信息
                    "message": "success",
                    # 错误信息
                    "errors": [],
                    # 请求标识
                    "request_id": "",
                    # SDK响应时间
                    "response_time": "2026-11-04 23:48:46",
                    # 本页完整记录数量
                    "response_count": 2,
                    # 查询总记录数量 [原字段 'data.total']
                    "total_count": 5,
                    # 交易明细列表 [原字段 'data.records']
                    "data": [
                        {
                            # 领星记录编号 [原字段 'id']；官方标注为非唯一键，仅用于辅助查询与排查，不作为明细去重或更新匹配依据。
                            "record_id": 1480,
                            # 领星记录 MD5 标识 [原字段 'md5']；保留接口原值，生成规则未明确，不作为全局唯一键或整行内容校验依据。
                            "record_md5": "aaaaaaaaaaa_00aa0aaa0aa0a000a000000a0a0018b8",
                            # 领星交易明细记录键 [原字段 'uniqueKey']；根据已验证数据，由 seller_id + financial_event_group_id + event_type + 'EventList' + record_md5 无分隔拼接；官方说明 ServiceFee 在账单 Closed 前可导致键变化，Closed 后保持不变；对于 event_type 为 ServiceFee 的记录，建议先完整获取并校验指定范围内的全部数据，再在同一数据库事务中删除本地同范围的旧记录并写入新数据，避免记录键变化造成旧数据残留；接口请求使用 eventType="ServiceFeeEventList" 获取此类记录，返回数据中的 eventType 为 "ServiceFee"。
                            "transaction_key": "AA0AAAAA0A5JLAAAAaA0aAAAaAAA0aAaAaaAAAAaA0aAaaAA00A-AFzZShipmentEventListaaaaaaaaaaa_00aa0aaa0aa0a000a000000a0a0018b8",
                            # 财务事件类型，用于确定明细的解释背景 [原字段 'eventType']。
                            "event_type": "Shipment",
                            # 领星展开结果中的第一级列表标签 [原字段 'level1']；需结合事件类型（event_type）解释，不表示事件子类型，可为空字符串。
                            "event_list_level1": "ShipmentItemList",
                            # 领星展开结果中的第二级列表标签 [原字段 'level2']；需结合事件类型（event_type）及第一级列表标签（event_list_level1）解释，可为空字符串；列表层级可能省略中间列表，不代表亚马逊原始 JSON 的完整路径或深度。
                            "event_list_level2": "ItemFeeList",
                            # 事件明细类型，用于区分当前明细的业务类别 [原字段 'type']；需结合事件类型（event_type）及列表标签（event_list_level1、event_list_level2）解释。
                            "event_detail_type": "Commission",
                            # 明细所属的财务账户类别 [原字段 'accountType']；与事件类型（event_type）为交叉分类关系，不能相互推导。
                            "account_type": "Standard",
                            # 财务事件的交易类型 [原字段 'transactionType']；需结合事件类型（event_type）解释，可为空字符串。不要单凭此字段再次翻转金额符号。
                            "event_transaction_type": "",
                            # 财务事件的费用类型 [原字段 'feeType']；需结合事件类型（event_type）解释，可为空字符串。与事件明细类型（event_detail_type）分别保留，不相互补填。
                            "event_fee_type": "",
                            # 财务事件的债务回收类型 [原字段 'debtRecoveryType']；需结合事件类型（event_type）解释，可为空字符串。
                            "event_debt_recovery_type": "",
                            # 源业务事件类型 [原字段 'sourceBusinessEventType']；需结合事件类型（event_type）解释，可为空字符串。推测来源为亚马逊 LoanServicingEvent.SourceBusinessEventType。
                            "source_business_event_type": "",
                            # 财务事件关联的业务对象类型 [原字段 'businessObjectType']；需结合事件类型（event_type）解释，可为空字符串。推测来源为亚马逊 PayWithAmazonEvent.BusinessObjectType。
                            "event_business_object_type": "",
                            # 税款征收模式 [原字段 'taxCollectionModel']；MarketplaceFacilitator 表示亚马逊代卖家预扣并缴纳税款；Standard 表示税款付给卖家，亚马逊不代缴。可为空字符串，空值不表示 Standard 或税额为零。
                            "tax_collection_model": "",
                            # 履约或配送方式标签 [原字段 'fulfillment']
                            "fulfillment_channel": "FBA",
                            # 领星店铺 ID。
                            "sid": 10005,
                            # Amazon 卖家账户标识 [原字段 'sellerId']
                            "seller_id": "AA0AAAAA0A5JL",
                            # 领星店铺显示名称 [原字段 'storeName']
                            "seller_name": "000-HN",
                            # 记录所属的公司上下文标识 [原字段 'companyId']；0 的业务含义未明确，按接口原值保留。
                            "company_id": 0,
                            # Amazon 市场标识 [原字段 'marketplaceId']
                            "marketplace_id": "A0AA0000AAAKT8",
                            # Amazon 市场显示名称 [原字段 'marketplaceName']
                            "marketplace": "Amazon.de",
                            # 记录所属国家或地区的代码 [原字段 'countryCode']
                            "country_code": "DE",
                            # 本行金额的币种代码 [原字段 'currencyCode']
                            "currency_code": "EUR",
                            # 本行带符号金额；不能无条件跨行相加 [原字段 'currencyAmount']
                            "amount": -2.68,
                            # 金额或相关业务说明 [原字段 'amountDescription']
                            "amount_desc": "",
                            # 本行关联的数量；可能在多个金额行重复，不能按行累加为销量
                            "quantity": 1,
                            # 财务记账或结算时间，以 UTC 表示 [原字段 'postedDate']
                            "posted_time_utc": "2026-10-07T21:58:08Z",
                            # 财务记账或结算时间，以站点当地时间表示 [原字段 'postedDateLocale']
                            "posted_time_loc": "2026-10-07T23:58:08+02:00",
                            # 亚马逊结算报告的 Settlement ID [原字段 'settlementId']；null 或空字符串转为 0，与领星结算编号（settlement_number）分别保留。
                            "settlement_id": 1326,
                            # 领星结算编号 [原字段 'fid']；同一编号可关联多条财务明细，不作为交易明细唯一标识。
                            "settlement_number": "0A0AA0A0AAANZ",
                            # 财务事件组标识，同组可关联多条财务明细 [原字段 'financialEventGroupId']；推测对应亚马逊 FinancialEventGroup.FinancialEventGroupId。
                            "financial_event_group_id": "AAAAaA0aAAAaAAA0aAaAaaAAAAaA0aAaaAA00A-AFzZ",
                            # 结算账单的处理及对账状态，可随时间变化 [原字段 'processingStatus']；不等同于资金转账状态（fund_transfer_status）。
                            "processing_status": "Closed",
                            # 结算账单的资金转账状态，可随时间变化 [原字段 'fundTransferStatus']；与账单处理状态（processing_status）分别判断，已结算不代表资金已成功转出。
                            "fund_transfer_status": "Succeeded",
                            # 领星返回的业务关联标识 [原字段 'amazonOrderId']；需结合事件类型（event_type）解释，可为订单号、广告发票号或移除订单关联标识，可为空字符串。不统一等同于亚马逊订单号。
                            "business_reference_id": "000-0000000-0001385",
                            # 卖方订单关联标识 [原字段 'sellerOrderId']；与业务关联标识（business_reference_id）分别保留，可为空字符串。
                            "seller_order_id": "000-0000000-0001385",
                            # 商家订单关联标识 [原字段 'merchantOrderId']；移除事件中可用于关联商家移除订单，可为空字符串。与事件订单标识（event_order_id）分别保留，不相互补填。
                            "merchant_order_id": "",
                            # 事件提供的订单标识 [原字段 'orderId']；需结合事件类型（event_type）解释，移除事件中表示移除货件订单，可为空字符串。不将其作为订单项标识（order_item_id）的通用父级。
                            "event_order_id": "",
                            # 财务事件关联的发票标识 [原字段 'invoiceId']；需结合事件类型（event_type）解释，广告付款事件中用于关联广告发票，可为空字符串。同一发票可对应多条金额明细，不作为明细唯一键。与业务关联标识（business_reference_id）分别保留，不相互补填。
                            "event_invoice_id": "",
                            # 订单项关联标识 [原字段 'orderItemId']；订单事件中可用于关联业务关联标识（business_reference_id）所指订单的商品项。同一订单项可关联多条金额明细，不作为明细唯一键，null 或空字符串转为 0。
                            "order_item_id": 2232,
                            # 移除货件商品项标识 [原字段 'removalShipmentItemId']；移除事件中用于关联事件订单标识（event_order_id）对应货件的商品项，null 或空字符串转为 0。同一商品项可关联多条金额明细，不作为明细唯一键。
                            "removal_shipment_item_id": 0,
                            # 卖家 SKU [原字段 'sellerSku']
                            "msku": "000-AA-000-3P-H",
                            # 领星本地商品 SKU [原字段 'localSku']
                            "lsku": "000-AA-000-3P-H",
                            # Amazon 履约网络 SKU。
                            "fnsku": "",
                            # Amazon 商品 ASIN。
                            "asin": "A0A0A00O9B",
                            # 相关商品 ASIN [原字段 'parentAsin']；在 Early Reviewer Program 事件中可能指登记商品的 ASIN，不一定是变体父 ASIN。
                            "parent_asin": "",
                            # 领星本地配对商品名称 [原字段 'localName']
                            "product_name": "000-AA-A0A0A00A7Q",
                            # 相关商品的描述 [原字段 'productDescription']
                            "product_desc": "",
                            # 业务描述 [原字段 'feeDescription']；需结合事件类型（event_type）及列表标签（event_list_level1、event_list_level2）解释，可能为商品标题、费用说明或交易／调整类别，可为空字符串。
                            "business_desc": "000AA Aaaaaaaaaaaaaaa Aaaaaaa- 000+ Aaaaaa, Aaaaaaaaaa a示a AA 000 Aaaaaaaaaaaaaaa Aaaaaaa Aaaaaaaa, 000 AA a例a Aaaa 0000 0000 0000 0000 0000, AaaaDl",
                            # 费用产生原因，可为空字符串 [原字段 'feeReason']
                            "fee_reason": "",
                            # 关联的促销标识 [原字段 'promotionId']
                            "promotion_id": "",
                            # 关联的 Deal 活动标识 [原字段 'dealId']
                            "deal_id": "",
                            # Deal 活动的内部描述 [原字段 'dealDescription']
                            "deal_desc": "",
                            # 关联的优惠券标识 [原字段 'couponId']
                            "coupon_id": "",
                            # 卖家创建优惠券时提供的描述 [原字段 'sellerCouponDescription']
                            "coupon_desc": "",
                            # 优惠券领取或核销次数 [原字段 'clipOrRedemptionCount']；同一优惠券支付事件可在多个金额明细行重复，不能直接逐行累加。
                            "clip_or_redemption_count": 0,
                            # 支付事件标识 [原字段 'paymentEventId']；同一支付事件可对应多条金额明细，不作为明细唯一键。
                            "payment_event_id": "",
                            # 计划登记标识 [原字段 'enrollmentId']；推测对应亚马逊 Early Reviewer Program 的登记标识，可为空字符串。
                            "enrollment_id": "",
                            # 调整事件标识 [原字段 'adjustmentEventId']；可能对应 FBA 清算库存的移除货件调整事件，不作为所有调整事件的通用标识。可为空字符串。
                            "adjustment_event_id": "",
                            # 库存网络商品互换标识 [原字段 'netCoTransactionId']；推测对应亚马逊混同库存网络中的商品互换，可为空字符串。
                            "net_co_transaction_id": "",
                            # SAFE-T 索赔标识，可为空字符串 [原字段 'safeTClaimId']
                            "safe_t_claim_id": "",
                            # 库存网络商品互换原因 [原字段 'swapReason']；推测对应亚马逊混同库存网络中的商品互换，不作为顾客退换货原因使用，可为空字符串。
                            "swap_reason": "",
                            # 财务事件的原因代码 [原字段 'reasonCode']；需结合事件类型（event_type）解释，可为空字符串。
                            "reason_code": "",
                            # 领星记录创建时间 [原字段 'gmtCreate']；时区未确认。
                            "create_time_cnt": "2026-10-08 09:06:01.623",
                            # 领星记录最近修改时间 [原字段 'gmtModified']；不用于回填财务记账时间。
                            "update_time_cnt": "2026-10-08 09:06:01.623",
                        },
                    ],
                }
        """
        url = route.TRANSACTIONS
        # 构建参数
        args = {
            "mids": mids,
            "sids": sids,
            "transaction_start_date": transaction_start_date,
            "transaction_end_date": transaction_end_date,
            "update_start_time": update_start_time,
            "update_end_time": update_end_time,
            "event_types": event_types,
            "transaction_type": transaction_type,
            "search_field": search_field,
            "search_value": search_value,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.Transactions.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.Transactions.model_validate(data)

    async def Settlements(
        self,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        date_type: int,
        *,
        mids: int | list[int] | None = None,
        sids: int | list[int] | None = None,
        search_field: SETTLEMENT_SEARCH_FIELD | None = None,
        search_value: str | list[str] | None = None,
        currency_code: str | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.Settlements:
        """查询结算中心的亚马逊结算汇总，每次调用返回一页。

        ## Docs
        领星接口文档: 财务.[查询结算中心 - 结算汇总](https://apidoc.lingxing.com/new/api-docs/Finance/settlementSummaryList/)

        Args:
            start_date (str | datetime.date | datetime.datetime): 查询开始日期，与结束日期相差不得超过90天。
            end_date (str | datetime.date | datetime.datetime): 查询结束日期；日期对象保留其日历日期，不转换时区。
            date_type (int): 日期类型：0 结算开始时间、1 结算结束时间、2 转账时间，均为本地日期。
            mids (int | list[int] | None): 领星站点ID或ID列表；按站点筛选时不传sids，None时省略。
            sids (int | list[int] | None): 领星店铺ID或ID列表；按店铺筛选时使用，不依赖mids进一步限制。
            search_field (SETTLEMENT_SEARCH_FIELD | None): settlement_number（领星结算编号）或settlement_id（亚马逊账单编号），配合search_value使用。
            search_value (str | list[str] | None): 单个非空字符串或字符串列表，支持批量匹配；请求按数组发送，None时省略。
            currency_code (str | None): 转账金额目标转换币种；None 时不指定转换币种。
            offset (int | None): 记录偏移量，从0开始；按实际返回条数递增，None时省略。
            length (int | None): 每页请求条数；None时省略，0原样发送，不表示使用默认值。

        不自动翻页，完整拉取需按offset继续读取并核对total_count。

        Returns:
            finance.schema.Settlements: 结算汇总列表及响应数量、总数量等元信息。

        Examples:
            查询指定结算日期范围，并打印公开结果字典。

            .. code-block:: python

                result = await client.finance.Settlements(
                    '2025-09-28', '2025-12-26', 1, offset=200, length=200
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 业务响应码
                    'code': 0,
                    # 响应消息
                    'message': 'success',
                    # 错误详情
                    'errors': [],
                    # 请求标识，接口未返回时为空字符串
                    'request_id': '',
                    # 响应时间，接口未返回时由 SDK 生成
                    'response_time': '2026-11-05 00:00:00',
                    # 本页完整记录数量
                    'response_count': 200,
                    # 查询总记录数量 [原字段 'data.total']
                    'total_count': 1752,
                    # 亚马逊结算汇总记录列表。 [原字段 'data.records']
                    'data': [
                        {
                            # 领星店铺 ID。
                            'sid': 1160,
                            # Amazon 卖家账户标识 [原字段 'sellerId']
                            'seller_id': 'AAAAA0AAAAWR1',
                            # 领星店铺显示名称 [原字段 'storeName']
                            'seller_name': '000-BA',
                            # 记录所属国家或地区的代码 [原字段 'countryCode']
                            'country_code': 'DE',
                            # 亚马逊结算报告的 Settlement ID [原字段 'settlementId']
                            'settlement_id': 4205,
                            # 领星结算编号 [原字段 'id']
                            'settlement_number': '0AA0AAA0AA71X',
                            # 财务事件组标识 [原字段 'financialEventGroupId']；与结算报告标识（settlement_id）分别保留。
                            'financial_event_group_id': '0AaAaAaAAaAAaaaaAAAAA0aaaaaaAAAA0Aa0aaAaVF7',
                            # 结算账单类型，可为空字符串 [原字段 'accountType']
                            'account_type': 'Standard',
                            # 结算备注 [原字段 'comment']
                            'settlement_note': '',
                            # 结算开始时间，以当地时间表示，保留原时区偏移 [原字段 'financialEventGroupStartLocale']
                            'settlement_start_time_loc': '2025-12-11T04:19:22+01:00',
                            # 结算结束时间，以当地时间表示，可为空字符串 [原字段 'financialEventGroupEndLocale']
                            'settlement_end_time_loc': '2025-12-15T04:22:08+01:00',
                            # 结算账单的处理状态 [原字段 'processingStatus']
                            'processing_status': 'Closed',
                            # 应收金额的结算币种代码 [原字段 'originalTotalCurrencyCode']
                            'settlement_currency_code': 'EUR',
                            # 结算币种符号 [原字段 'originCurrencyIcon']
                            'settlement_currency_symbol': '€',
                            # 应收金额，以结算币种（settlement_currency_code）表示 [原字段 'originalTotalCurrencyAmount']
                            'settlement_amt': 5632.26,
                            # 结算事件金额，保留接口原值 [原字段 'financialEventsAmount']；不与应收金额（settlement_amt）或本期结算金额（transfer.current_settlement_amt）混用。
                            'settlement_events_amt': 5632.26,
                            # 结算收入明细，金额以结算币种（settlement_currency_code）表示 [原字段 'sale']
                            'income': {
                                # 商品销售金额 [原字段 'product']
                                'product_sales': 9135.94,
                                # 买家运费金额 [原字段 'freight']
                                'shipping_credits': 171.4,
                                # 包装收入金额 [原字段 'packing']
                                'giftwrap_credits': 0.0,
                                # 其他收入项金额，保留接口正负号。
                                'other': -183.06,
                                # 收入项税额，保留接口正负号。
                                'tax': 8.32,
                                # 收入合计，以结算币种表示，保留接口正负号 [原字段 'sale']
                                'total_income': 9132.6,
                            },
                            # 结算退款明细，金额以结算币种（settlement_currency_code）表示。
                            'refund': {
                                # 收入退款金额，保留接口正负号 [原字段 'saleRefund']
                                'sales_refunds': -433.46,
                                # 费用退款 [原字段 'feeRefund']
                                'fee_refunds': 62.05,
                                # 税款退款金额，保留接口正负号 [原字段 'tax']
                                'tax_refunds': 0.0,
                                # 退款合计，以结算币种表示，保留接口正负号 [原字段 'refund']
                                'total_refunds': -371.41,
                            },
                            # 结算支出明细，金额以结算币种（settlement_currency_code）表示 [原字段 'pay']
                            'expense': {
                                # 亚马逊费用金额，保留接口正负号 [原字段 'amazon']
                                'amazon_fees': -2616.62,
                                # 仓储费用 [原字段 'storage']
                                'storage_fees': 0.0,
                                # 广告费用金额，保留接口正负号 [原字段 'ad']
                                'cost_of_advertising': -512.31,
                                # 促销相关金额，保留接口正负号 [原字段 'promotion']
                                'promotion_amt': 0.0,
                                # 其他支出项金额，保留接口正负号 [原字段 'other']
                                'other_fees': 0.0,
                                # 支出合计，以结算币种表示，保留接口正负号 [原字段 'pay']
                                'total_expense': -3128.93,
                            },
                            # 结算账单的金额组成，以结算币种（settlement_currency_code）表示；与实际转账金额（transfer_amt）分别保留。
                            'transfer': {
                                # 结算期初余额，以结算币种表示 [原字段 'beginningBalanceCurrencyAmount']
                                'opening_balance': 0.0,
                                # 本期结算金额，以结算币种表示 [原字段 'originalTotalCurrencyAmount']；本期结算=收入+退款+支出，按接口正负号计算，可能存在微小精度或舍入差异。
                                'current_settlement_amt': 5632.26,
                                # 信用卡扣款金额，以结算币种表示，保留接口正负号 [原字段 'creditCardDeduction']
                                'credit_card_deduction': 0.0,
                                # 计入本期账单的预留退回金额，以结算币种表示 [原字段 'previousReserveAmount']；表示账务退回，不代表资金已到账。
                                'returned_reserve_amt': 0.0,
                                # 本期预留金额，以结算币种表示，保留接口正负号 [原字段 'currentReserveAmount']
                                'current_reserve_amt': 0.0,
                                # 应收金额，以结算币种表示 [原字段 'convertedTotalCurrencyAmount']；应收金额=期初余额+本期结算+信用卡扣款+预留退回+本期预留，按接口正负号计算，可能存在微小精度或舍入差异。不等同于外层实际转账金额（Settlement.transfer_amt）。
                                'receivable_amt': 5632.26,
                            },
                            # 结算账单的资金转账状态 [原字段 'fundTransferStatus']；与账单处理状态（processing_status）及到账确认结果分别判断。
                            'transfer_status': 'Succeeded',
                            # 实际转账币种代码，可为空字符串 [原字段 'convertedTotalCurrencyCode']
                            'transfer_currency_code': 'EUR',
                            # 转账币种符号 [原字段 'convertCurrencyIcon']
                            'transfer_currency_symbol': '€',
                            # 实际转账金额，以转账币种（transfer_currency_code）表示 [原字段 'convertedTotalCurrencyAmount']
                            'transfer_amt': 5632.26,
                            # 转账金额折算为结算币种（settlement_currency_code）后的金额 [原字段 'convertedTotalCurrencyAmountToOrigin']
                            'transfer_to_settlement_amt': 5632.26,
                            # 汇款比率 [原字段 'remittanceRate']；按接口原值使用，不作为币种兑换汇率。
                            'remittance_rate': 0.61672,
                            # 资金转账时间，以 UTC 表示，可为空字符串 [原字段 'fundTransferDate']；不表示银行确认到账时间。
                            'transfer_time_utc': '2025-12-15T03:22:08Z',
                            # 资金转账时间，以当地时间表示，可为空字符串 [原字段 'fundTransferDateLocale']；不表示银行确认到账时间。
                            'transfer_time_loc': '2025-12-15T04:22:08+01:00',
                            # 结算追踪编号，可为空字符串 [原字段 'traceId']
                            'trace_number': 'AAA000A000AAAAAA0AA0AAAAAA11IQ',
                            # 银行账户尾号，保留前导零，可为空字符串 [原字段 'accountTail']
                            'bank_account_last_digits': '045',
                            # 结算账单的对账结果 [原字段 'reconciliationResult']
                            'reconciliation_result': '未对账',
                            # 按月份索引的对账详情，字典键解析并格式化为完整日期字符串（YYYY-MM-DD） [原字段 'reconciliationResultMap']
                            'reconciliation_result_map': {
                                # 该月份的结算对账详情
                                '2025-12-01': {
                                    # 对账状态 [原字段 'checkStatus']
                                    'check_status': '未对账',
                                    # 对账人，null 转为空字符串 [原字段 'checkUser']
                                    'check_user': '',
                                    # 对账日期，null 转为空字符串 [原字段 'checkDate']
                                    'check_date': '',
                                },
                            },
                            # 结算关联的账户信息 [原字段 'accountInfo']
                            'settlement_account_info': {
                                # 账户信息记录编号。 [原字段 'id']
                                'account_id': 3,
                                # 关联付款标识 [原字段 'paymentId']
                                'payment_id': 0,
                                # 手动处理标记 [原字段 'isManual']
                                'is_manual': 1,
                                # 接收标记 [原字段 'isReceived']
                                'is_received': 1,
                                # 关联平台信息。
                                'platform': '',
                                # 接收时间 [原字段 'receivedTime']
                                'received_time': '',
                            },
                            # 结算文件的存储桶标识，可为空字符串 [原字段 'bucket']
                            'settlement_file_bucket': 'aa-aaaaaaa-aaaa-aab',
                            # 结算文件在存储桶内的对象键，可为空字符串，不是完整下载 URL [原字段 's3FileKey']
                            'settlement_file_key': 'AAAAA0AAAAAA0/aaaa_aaaaaaaaaa_aaaaaa/aaaa0.aaaaa.0.0.aa.aaaa0a0a-a000-000a-a00a-00a00000a000.A0A0AAA0AAAAAA.0000.crj',
                        },
                    ],
                }
        """
        url = route.SETTLEMENTS
        # 构建参数
        args = {
            "start_date": start_date,
            "end_date": end_date,
            "date_type": date_type,
            "mids": mids,
            "sids": sids,
            "search_field": search_field,
            "search_value": search_value,
            "currency_code": currency_code,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.Settlements.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.Settlements.model_validate(data)

    async def ShipmentSettlements(
        self,
        sids: int | list[int] | None,
        seller_ids: str | list[str],
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        date_type: int | str,
        *,
        mskus: str | list[str] | None = None,
        lskus: str | list[str] | None = None,
        product_names: str | list[str] | None = None,
        amazon_order_ids: str | list[str] | None = None,
        shipment_ids: str | list[str] | None = None,
        custom_numbers: str | list[str] | None = None,
        tracking_numbers: str | list[str] | None = None,
        country_codes: str | list[str] | None = None,
        fulfillment_type: Literal["FBA", "FBM"] | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.ShipmentSettlements:
        """查询亚马逊发货结算报告。

        ## Docs
        领星接口文档: 财务.[查询发货结算报告](https://apidoc.lingxing.com/new/api-docs/Finance/SettlementReport/)

        Args:
            sids (int | list[int] | None): 领星店铺ID或非空列表，与seller_ids共同筛选；须提供此参数，显式None时省略。
            seller_ids (str | list[str]): Amazon卖家账户标识或列表，须与店铺对应；至少一个标识由服务端校验，None不接受。
            start_date (str | date | datetime): 开始日期，双闭区间；与end_date成对提供，输入只取日历日期并格式化为YYYY-MM-DD，不换算时区。
            end_date (str | date | datetime): 结束日期，双闭区间；输入只取日历日期并格式化为YYYY-MM-DD，不换算时区。
            date_type (int | str): 整数1下单、2付款、3发货、4结算、5转账、6更新分别发送01至06；也接受非空字符串代码，由服务端校验。
            mskus (str | list[str] | None): 卖家SKU或列表。
            lskus (str | list[str] | None): 领星本地SKU或列表。
            product_names (str | list[str] | None): 领星本地商品名称或列表。
            amazon_order_ids (str | list[str] | None): Amazon订单编号或列表。
            shipment_ids (str | list[str] | None): Amazon配送编号或列表。
            custom_numbers (str | list[str] | None): 自定义编号或列表；保留前导零、顺序及重复项，多值匹配任一值，可与Amazon订单编号共同筛选。
            tracking_numbers (str | list[str] | None): 物流跟踪号或列表。
            country_codes (str | list[str] | None): 国家或地区代码或列表，如US、UK；不是站点ID。
            fulfillment_type (Literal["FBA", "FBM"] | None): 仅支持FBA或FBM，裁剪两端空白且不区分大小写；分别发送01或02，原始代码及其他值本地拒绝，None不筛选。
            offset (int | None): 记录偏移量，从0开始，None时服务端使用0。
            length (int | None): 服务端每页1至1000条；本地仅校验非负整数，0或超上限值交由服务端校验，None时服务端使用20。

        Returns:
            finance.schema.ShipmentSettlements: 发货结算商品明细及本页条数、总条数；每次只请求一页。

        SKU、品名、Amazon订单编号、配送编号、自定义编号、跟踪号及国家列表内按任一值匹配。
        这些筛选字段共同限制结果；可选筛选为None时不限制。
        自定义编号独立传入，不根据其他订单编号字段自动补填。
        字符串及列表元素裁剪两端空白后须非空，保留顺序及重复项；空列表原样发送。
        可选列表建议使用None表示不筛选；seller_ids的空列表仍交由服务端校验。
        日期、店铺与卖家范围建议完整提供；不以反向日期返回空集判断没有数据。
        翻页时按实际返回条数递增offset，并结合total_count判断结束；不使用包装页号作为游标。

        Examples:
            查询指定店铺的发货结算明细；筛选配送方式时可将None改为FBA或FBM。

            .. code-block:: python

                result = await client.finance.ShipmentSettlements(
                    sids=1168,
                    seller_ids="A0AAAAAAAAA0AB",
                    start_date="2026-10-01",
                    end_date="2026-10-31",
                    date_type=3,
                    fulfillment_type=None,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 接口状态码
                    "code": 1,
                    # 响应提示信息 [原字段 'msg']
                    "message": "操作成功",
                    # 错误详情
                    "errors": [],
                    # 请求链路标识 [原字段 'traceId']
                    "request_id": "00000000-0000-0000-0000-000000000001",
                    # SDK响应时间
                    "response_time": "2026-11-06 10:00:00",
                    # 本页完整记录数，展示仅保留一个代表项
                    "response_count": 20,
                    # 符合查询条件的总记录数 [原字段 'data.total']
                    "total_count": 8209,
                    # 本页商品明细列表 [原字段 'data.records']
                    'data': [
                        {
                            # 领星店铺 ID。
                            "sid": 1168,
                            # Amazon 卖家账户标识 [原字段 'sellerId']
                            "seller_id": "A0AAAAAAAAA0AB",
                            # 领星店铺显示名称 [原字段 'sellerName']
                            "seller_name": "000-AA-AG",
                            # 记录所属国家或地区代码 [原字段 'countryCode']
                            "country_code": "US",
                            # 销售渠道 [原字段 'salesChannel']
                            "sales_channel": "amazon.com",
                            # Amazon 销售订单编号 [原字段 'amazonOrderId']
                            "amazon_order_id": "000-0000000-0002047",
                            # 自定义订单编号 [原字段 'merchantOrderId']
                            "merchant_order_id": "",
                            # 下单时间，保留本地时间原文 [原字段 'purchaseDateLocale']
                            "purchase_time_loc": "2026-10-31 15:15:12",
                            # 付款时间，保留本地时间原文 [原字段 'paymentsDateLocale']
                            "payment_time_loc": "2026-10-31 21:59:20",
                            # 订单配送编号，区别于 FBA 入库货件编号 [原字段 'shipmentId']
                            "shipment_id": "Aa0aAaAaE",
                            # 订单配送明细编号，不等同于订单商品项编号 [原字段 'shipmentItemId']
                            "shipment_item_id": "AaAaaAaA0a0aB",
                            # 履约渠道 [原字段 'fulfillment']
                            "fulfillment_channel": "FBA",
                            # Amazon 履约中心代码 [原字段 'fulfillmentCenterId']
                            "fulfillment_center_id": "AAJ1",
                            # 物流方式 [原字段 'logisitcsMode']
                            "logistics_mode": "USPS",
                            # 物流跟踪号 [原字段 'trackingNumber']
                            "tracking_number": "0000000000000000000133",
                            # 发货时间，保留本地时间原文 [原字段 'shipmentsDateLocale']
                            "shipment_time_loc": "2026-10-31 20:58:14",
                            # 收货国家或地区名称 [原字段 'saleCountryName']；可能与记录国家代码（country_code）不同。
                            "ship_country": "美国",
                            # 收货地区，可包含州、省等地区信息，不限定为区县 [原字段 'region']
                            "ship_region": "CG",
                            # 收货城市 [原字段 'shipCity']
                            "ship_city": "AAAADZ",
                            # 收货邮政编码，按字符串保留原格式 [原字段 'shipPostalCode']
                            "ship_postcode": "00000-0518",
                            # 卖家 SKU。
                            "msku": "000AA-AA-00AAAA-0000-AB",
                            # 领星本地商品 SKU [原字段 'localSku']
                            "lsku": "000AA-AA-00AAAA-0000-AB",
                            # 领星本地配对商品名称 [原字段 'localName']
                            "product_name": "000-AA-A0A0AAAAAC",
                            # 领星本地商品品牌名称 [原字段 'brandName']
                            "brand_name": "AAAD",
                            # 领星本地商品分类名称 [原字段 'categoryName']
                            "category_name": "",
                            # 本条商品明细对应的数量，不代表整单总数量
                            "quantity": 1,
                            # 本行各金额字段的币种代码 [原字段 'currencyCode']
                            "currency_code": "USD",
                            # 商品销售金额 [原字段 'itemPrice']
                            "sales_amt": 29.98,
                            # 商品销售税额 [原字段 'itemTax']
                            "sales_tax_amt": 2.02,
                            # 商品促销折扣金额 [原字段 'itemPromotionDiscount']；保留接口符号，不额外取反。
                            "promotion_discount_amt": 0.0,
                            # 买家运费金额 [原字段 'shippingPrice']
                            "shipping_credits_amt": 0.0,
                            # 买家运费税额 [原字段 'shippingTax']
                            "shipping_credits_tax_amt": 0.0,
                            # 运费促销折扣金额 [原字段 'shipPromotionDiscount']；保留接口符号，不额外取反。
                            "shipping_discount_amt": 0.0,
                            # 礼品包装金额 [原字段 'giftWrapPrice']
                            "giftwrap_credits_amt": 0.0,
                            # 礼品包装税额 [原字段 'giftWrapTax']
                            "giftwrap_credits_tax_amt": 0.0,
                            # 领星结算编号 [原字段 'settlementId']；用于关联结算账单，不是 Amazon Settlement ID。
                            "settlement_number": "0AAAA0A000AAB",
                            # 本接口的结算处理状态 [原字段 'processingStatus']；保留接口原值，与资金转账状态（transfer_status）分别判断。
                            "processing_status": "已结算",
                            # 结算时间，保留本地时间原文 [原字段 'financePostedDateLocale']；空值不等同于待结算。
                            "settlement_time_loc": "",
                            # 结算与发货间隔的展示文本 [原字段 'daysBetweenShipAndFiance']；零间隔不代表已有结算时间。
                            "settlement_lag": "00天00小时00分",
                            # 资金转账状态 [原字段 'fundTransferStatus']；已结算不代表转账成功，转账成功不代表银行已确认到账。
                            "transfer_status": "Succeeded",
                            # 资金转账时间，保留本地时间原文 [原字段 'fundTransferDateLocale']；不作为银行到账确认时间。
                            "transfer_time_loc": "2026-11-01 18:18:20",
                            # 商品开发负责人名称 [原字段 'productDeveloper']
                            "developer_name": "",
                            # Listing 负责人名称，多人以逗号分隔 [原字段 'listing']
                            "operator_names": "示例称",
                            # 领星记录更新时间 [原字段 'gmtModified']；按接口原文保留，不用于回填财务记账时间。
                            "update_time_cnt": "2026-11-01 22:13:59",
                        },
                    ],
                }
        """
        url = route.SHIPMENT_SETTLEMENT
        # 构建参数
        args = {
            "sids": sids,
            "seller_ids": seller_ids,
            "start_date": start_date,
            "end_date": end_date,
            "date_type": date_type,
            "mskus": mskus,
            "lskus": lskus,
            "product_names": product_names,
            "amazon_order_ids": amazon_order_ids,
            "shipment_ids": shipment_ids,
            "custom_numbers": custom_numbers,
            "tracking_numbers": tracking_numbers,
            "country_codes": country_codes,
            "fulfillment_type": fulfillment_type,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.ShipmentSettlement.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.ShipmentSettlements.model_validate(data)

    async def Receivables(
        self,
        settlement_date: str | datetime.date | datetime.datetime,
        *,
        mids: int | list[int] | None = None,
        sids: int | list[int] | None = None,
        reconciliation_status: int | None = None,
        received_state: int | None = None,
        sort_field: RECEIVABLE_SORT_FIELD | None = None,
        sort_type: int | None = None,
        currency_code: str | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.Receivables:
        """查询按店铺汇总的亚马逊月度应收报告。

        ## Docs
        领星接口文档: 财务.[应收报告-列表查询](https://apidoc.lingxing.com/new/api-docs/Finance/receivableReportList/)

        Args:
            settlement_date (str | date | datetime): 查询结算月，取输入的日历年月，不换算时区。
            mids (int | list[int] | None): 领星站点ID（Seller.mid）或列表，与店铺条件共同筛选；None时省略。
            sids (int | list[int] | None): 领星店铺ID或列表；None时由服务端选择默认范围，不能据此认定覆盖所有店铺。
            reconciliation_status (int | None): 对账状态，0未对账、1已对账；None时不指定此条件。
            received_state (int | None): 转账成功金额与到账金额的匹配状态，0不相符、1相符；金额均为0也属于相符，不等同于是否已收款。
            sort_field (str | None): 已知排序字段 opening_balance、income_amt、refund_amt、expense_amt、other_amt；兼容旧名 income、refund、spend、other，分别映射到相同接口字段；其他非空名称由服务端处理，不保证支持排序，None时省略。
            sort_type (int | None): 配合排序字段使用，0升序、1降序；SDK发送asc或desc，None时省略。
            currency_code (str | None): 目标转换币种；应使用有效的大写三位代码，SDK仅校验长度，None时保持原币种。
            offset (int | None): 记录偏移量，从0开始；每次只取一页，按实际返回条数递增，None时使用服务端默认0。
            length (int | None): 每页请求条数，建议正数；None时使用服务端默认20，0不表示自动拉取全量。

        Returns:
            finance.schema.Receivables: 当前页报告及总记录数，结算月份输出为当月1日的日期字符串。

        Examples:
            查询指定店铺的结算月报告：

            .. code-block:: python

                result = await client.finance.Receivables(
                    "2026-10", sids=[1127], offset=0, length=100
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "操作成功",
                    # 错误信息 [原字段 'error_details']
                    "errors": [],
                    # 请求链路ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 本页记录数
                    "response_count": 1,
                    # 总记录数 [原字段 'total']
                    "total_count": 1,
                    # 本页月度应收报告记录
                    "data": [
                        {
                            # 领星店铺 ID。
                            "sid": 1127,
                            # 领星店铺名称 [原字段 'storeName']
                            "seller_name": "000-AA-FX",
                            # 店铺所属站点的国家或地区名称。
                            "country": "美国",
                            # 店铺所属站点的国家或地区代码，保留接口原值 [原字段 'countryCode']
                            "country_code": "US",
                            # 应收报告所属结算月，按站点时间统计；年月输入补1日，输出 YYYY-MM-DD [原字段 'settlementDate']
                            "settlement_date": "2026-10-01",
                            # 月度应收报告的对账状态：0 未对账，1 已对账 [原字段 'archiveStatus']
                            "reconciliation_status": 0,
                            # 对账状态（reconciliation_status）对应的状态文本 [原字段 'archiveStatusName']
                            "reconciliation_status_desc": "未对账",
                            # 报告币种代码 [原字段 'currencyCode']
                            "currency_code": "USD",
                            # 币种显示符号 [原字段 'currencyIcon']
                            "currency_symbol": "$",
                            # 结算月期初应收余额，可为负数 [原字段 'beginningBalanceCurrencyAmount']
                            "opening_balance": -6.44,
                            # 结算月收入金额，保留接口正负号 [原字段 'incomeAmount']
                            "income_amt": 0.0,
                            # 结算月退款金额，保留接口正负号 [原字段 'refundAmount']
                            "refund_amt": 0.0,
                            # 结算月支出金额，保留接口正负号 [原字段 'spendAmount']
                            "expense_amt": -0.36,
                            # 结算月其他金额合计，包含 credit_card_deduction_amt 及 other_item_amt；勿与子项重复累加 [原字段 'other']
                            "other_amt": 0.0,
                            # 其他金额中的信用卡扣款金额，保留接口正负号 [原字段 'card']
                            "credit_card_deduction_amt": 0.0,
                            # 其他金额中的其余项目金额 [原字段 'otherItem']
                            "other_item_amt": 0.0,
                            # 结算月转账成功金额，与到账金额分别保留 [原字段 'convertedSuccessAmount']
                            "transfer_success_amt": 0.0,
                            # 结算月转账失败金额，保留接口正负号 [原字段 'convertedFailedAmount']
                            "transfer_failed_amt": 0.0,
                            # 结算月期末应收余额，可为负数，按接口符号计算 [原字段 'endingBalance']
                            "ending_balance": -6.8,
                            # 结算月到账金额，与转账成功金额分别保留 [原字段 'receivedAmount']
                            "transfer_received_amt": 0.0,
                            # 应收报告备注 [原字段 'remark']
                            "note": "",
                        },
                    ],
                }
        """
        url = route.RECEIVABLES
        # 构建参数
        args = {
            "settlement_date": settlement_date,
            "mids": mids,
            "sids": sids,
            "reconciliation_status": reconciliation_status,
            "received_state": received_state,
            "sort_field": sort_field,
            "sort_type": sort_type,
            "currency_code": currency_code,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.Receivables.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.Receivables.model_validate(data)

    # . 亚马逊库存数据 - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    async def LedgerDetail(
        self,
        seller_ids: str | list[str],
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        *,
        asins: str | list[str] | None = None,
        mskus: str | list[str] | None = None,
        fnskus: str | list[str] | None = None,
        country_codes: str | list[str] | None = None,
        event_types: LEDGER_EVENT_TYPE | list[LEDGER_EVENT_TYPE] | None = None,
        disposition: LEDGER_DISPOSITION | None = None,
        reference_id: str | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.LedgerDetail:
        """查询亚马逊库存明细台账。

        ## Docs
        领星接口文档: 财务.[查询库存分类账detail数据](https://apidoc.lingxing.com/new/api-docs/Finance/centerOdsDetailQuery/)

        Args:
            seller_ids (str | list[str]): 亚马逊卖家 ID 或列表（Seller.seller_id）。
            start_date (str | datetime.date | datetime.datetime): 统计开始日期，闭合区间，按既有日期解析规则转换。
            end_date (str | datetime.date | datetime.datetime): 统计结束日期，闭合区间，按既有日期解析规则转换。
            asins (str | list[str] | None): 亚马逊 ASIN 或列表；None 时不筛选。
            mskus (str | list[str] | None): 亚马逊 SKU 或列表；None 时不筛选。
            fnskus (str | list[str] | None): 亚马逊 FNSKU 或列表；None 时不筛选。
            country_codes (str | list[str] | None): 国家代码（库存位置）或列表，以 locations 发送；None 时不筛选。
            event_types (str | list[str] | None): 库存事件类型或列表；Shipments、CustomerReturns、WhseTransfers、Receipts、VendorReturns、Adjustments 依次转换为字符串代码 01–06。
                名称按现有数组字符串规则去除首尾空白后匹配；代码及其他非空字符串交由服务端处理，None 时不筛选。
            disposition (str | None): 库存筛选类别；SELLABLE、UNSELLABLE、ALL 依次转换为字符串代码 01、02、03，表示可售、不可售、全部。
                名称按原输入精确匹配；其他非空字符串随后沿既有字符串规则处理，不保证服务端接受。请使用准确名称或代码，None 时不筛选。
                返回的 disposition 为实际库存状况描述，不一定与筛选类别名称相同。
            reference_id (str | None): 库存事件引用标识，支持模糊搜索；可传 FBA 字母数字号或数字字符串，并保留前导零。
                首尾空白沿参数基类规则去除；None 时省略，空字符串不表示仅筛选空引用。引用不是库存流水唯一键，需结合事件类型解释。
            offset (int | None): 分页偏移量；None 时省略，由服务端使用默认值 0。
                服务端结合 offset 与 length 确定整页，不是精确行截取。
                建议保持 length 不变，并按 length 的倍数递增 offset；改变 length 后，原 offset 不保证对应相同的记录位置。
            length (int | None): 分页长度；服务端最大值 1000，None 时省略，由服务端使用默认值 20；本地沿既有非负整数规则验证。

        Returns:
            finance.schema.LedgerDetail: 查询到的亚马逊库存明细台账结果。

        Examples:
            查询库存明细台账并打印公开模型字典：

            .. code-block:: python

                result = await client.finance.LedgerDetail(
                    seller_ids=["AA0AAA0AAAA0B"],
                    start_date="2026-10-01",
                    end_date="2026-10-31",
                    event_types=["06"],
                    reference_id="40040360129530",
                    offset=0,
                    length=1000,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 1,
                    # 提示信息 [原字段 'msg']
                    "message": "操作成功",
                    # 错误信息
                    "errors": [],
                    # 请求ID [原字段 'traceId']
                    "request_id": "00000000-0000-0000-0000-000000000000.0000000000012",
                    # 响应时间
                    "response_time": "2026-11-09 14:53:15",
                    # 响应数据量
                    "response_count": 1,
                    # 总数据量 [原字段 'data.total']
                    "total_count": 1,
                    # 响应数据 [原字段 'data.records']
                    "data": [
                        {
                            # 与 uid_idx 共同构成唯一索引 [原字段 'uniqueMd5']
                            "uid_md5": "a0aa0a00a0aaa0000aa000a0a00aaa01",
                            # 与 uid_md5 共同构成唯一索引 [原字段 'uniqueMd5Idx']
                            "uid_idx": 0,
                            # 库存事件引用标识 [原字段 'referenceId']
                            "reference_id": "40040360129530",
                            # 亚马逊卖家ID [原字段 'sellerId']
                            "seller_id": "AA0AAA0AAAA0B",
                            # 亚马逊ASIN
                            "asin": "A00A0A0AAB",
                            # 卖家商品库存编码（MSKU）
                            "msku": "AA-000AA 000AB",
                            # 亚马逊配送网络商品标识（FNSKU）
                            "fnsku": "A00000AAA1",
                            # 商品标题
                            "title": "000AA aaa 000AA Aaa Aaaaaaaaaa Aaaa Aaaa- AA-000A/AA-000AA Aaaa Aaaaa Aaaaaaa Aaaaa & Aaaaaa Aaaaaaa Aaa Aaaaaaaaa - aaa Aaaaa AA0000 AA0000 AA0000 AA0000a AA0000 AA0000 AA0000 A0000 AA0000 AA001",
                            # 事件类型 [原字段 'eventTypeDesc']
                            "event_type": "Adjustments",
                            # 事件类型编码 [原字段 'eventType']
                            "event_type_code": "06",
                            # 事件原因 [原字段 'reason']
                            "event_reason": "F",
                            # 库存事件发生日期，接口未声明时区 [原字段 'date']
                            "event_date": "2026-10-29",
                            # 国家代码 (库存位置) [原字段 'location']
                            "country_code": "FR",
                            # 亚马逊配送中心代码 [原字段 'fulfillmentCenter']
                            "fulfillment_center_id": "ORY4",
                            # 实际库存状况描述 [原字段 'dispositionDesc']
                            "disposition": "SELLABLE",
                            # 库存筛选类别编码 [原字段 'disposition']
                            "disposition_code": "01",
                            # 有符号的库存事件数量
                            "quantity": 1,
                        },
                    ],
                }
        """
        url = route.LEDGER_DETAIL
        # 构建参数
        args = {
            "seller_ids": seller_ids,
            "start_date": start_date,
            "end_date": end_date,
            "asins": asins,
            "mskus": mskus,
            "fnskus": fnskus,
            "country_codes": country_codes,
            "event_types": event_types,
            "disposition": disposition,
            "reference_id": reference_id,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.LedgerDetail.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.LedgerDetail.model_validate(data)

    async def LedgerSummary(
        self,
        seller_ids: str | list[str],
        query_dimension: int,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        *,
        asins: str | list[str] | None = None,
        mskus: str | list[str] | None = None,
        fnskus: str | list[str] | None = None,
        country_codes: str | list[str] | None = None,
        disposition: LEDGER_DISPOSITION | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.LedgerSummary:
        """查询亚马逊库存汇总台账。

        ## Docs
        领星接口文档: 财务.[查询库存分类账summary数据](https://apidoc.lingxing.com/new/api-docs/Finance/summaryQuery/)

        Args:
            seller_ids (str | list[str]): 亚马逊卖家 ID（Seller.seller_id），以 sellerIds 数组发送；接受单个字符串或字符串列表/元组。
                元素去除首尾空白后须非空，保留顺序和重复项；空容器保持为空数组，不自动改为省略。
            query_dimension (int): 查询维度，以 queryType 发送；1 为月维度，2 为日维度，无默认值。
                本地沿非负整数规则转换，不额外限定枚举值；其他可转换的非负整数交由服务端处理，不保证服务端接受。
            start_date (str | datetime.date | datetime.datetime): 统计开始日期，闭合区间，拒绝 None；按既有日期解析规则转换。
                月维度可输入年月或完整日期，发送 YYYY-MM；日维度发送 YYYY-MM-DD。不校验与结束日期的先后关系。
            end_date (str | datetime.date | datetime.datetime): 统计结束日期，闭合区间，拒绝 None；按既有日期解析规则转换。
                月维度可输入年月或完整日期，发送 YYYY-MM；日维度发送 YYYY-MM-DD。不校验与开始日期的先后关系。
            asins (str | list[str] | None): 亚马逊 ASIN 或列表；None 时省略，不筛选。
                可选商品和库存位置筛选均接受字符串或字符串列表/元组，裁剪元素后保留顺序和重复项；空容器仍发送为空数组。
                同时提供不同筛选项时取交集。
            mskus (str | list[str] | None): 卖家商品库存编码（MSKU）或列表；None 时省略，不筛选。
            fnskus (str | list[str] | None): 亚马逊配送网络商品标识（FNSKU）或列表；None 时省略，不筛选。
            country_codes (str | list[str] | None): 库存所在国家/地区代码或列表，以 locations 数组发送，不限定为卖家店铺所属国家；None 时省略，不筛选。
            disposition (str | None): 库存筛选类别；SELLABLE、UNSELLABLE、ALL 依次转换为字符串代码 01、02、03，表示可售、不可售、全部。
                名称按原输入精确匹配；代码及其他非空字符串随后沿既有字符串规则处理，不保证服务端接受。请使用准确名称或代码，None 时省略，不筛选。
                返回的 disposition 为实际库存状况描述，不一定与筛选类别名称相同。
            offset (int | None): 分页偏移量；None 时省略，由服务端使用默认值 0。
                服务端可能结合 offset 与 length 确定整页，offset 不保证精确逐行偏移。
                建议保持 length 不变，并按 length 的倍数递增 offset；改变 length 后，原 offset 不保证对应相同的记录位置。
            length (int | None): 分页长度；服务端最大值 1000，None 时省略，由服务端使用默认值 20；本地沿既有非负整数规则验证，不限制上限。

        Returns:
            finance.schema.LedgerSummary: 查询到的亚马逊库存汇总台账结果。

        Examples:
            查询月维度库存汇总台账并打印公开模型字典：

            .. code-block:: python

                result = await client.finance.LedgerSummary(
                    seller_ids=["AAAAA0AAAAAA1"],
                    query_dimension=1,
                    start_date="2026-10",
                    end_date="2026-10",
                    asins=["A0AAAAA0AH"],
                    mskus=["000-AA-AA000 000-0A0A-AB"],
                    fnskus=["A0000AA0AE"],
                    country_codes=["ES"],
                    disposition="01",
                    offset=0,
                    length=1000,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 1,
                    # 提示信息 [原字段 'msg']
                    "message": "操作成功",
                    # 错误信息
                    "errors": [],
                    # 请求ID [原字段 'traceId']
                    "request_id": "0aaa00aa-0aa0-0a0a-00a0-aa00a000000a.0000000000001",
                    # 响应时间
                    "response_time": "2026-11-09 19:42:30",
                    # 响应数据量
                    "response_count": 1,
                    # 总数据量 [原字段 'data.total']
                    "total_count": 1,
                    # 响应数据 [原字段 'data.records']
                    "data": [
                        {
                            # 联合索引标识，与 uid_idx 共同构成汇总记录的唯一索引。 [原字段 'uniqueMd5']
                            "uid_md5": "a0a0000a000a00aa0a000aa0000a0aa1",
                            # 联合索引序号，与 uid_md5 共同构成汇总记录的唯一索引。 [原字段 'uniqueMd5Idx']
                            "uid_idx": 0,
                            # 亚马逊卖家 ID。 [原字段 'sellerId']
                            "seller_id": "AAAAA0AAAAAA1",
                            # 库存所在国家或地区代码，不代表买家收货国家，也不限于卖家店铺所属国家。 [原字段 'location']
                            "country_code": "ES",
                            # 亚马逊商品标识（ASIN）。
                            "asin": "A0AAAAA0AH",
                            # 卖家为商品分配的库存编码（MSKU）。
                            "msku": "000-AA-AA000 000-0A0A-AB",
                            # 亚马逊配送网络商品标识（FNSKU），用于识别 FBA 库存商品。
                            "fnsku": "A0000AA0AE",
                            # 商品标题，可为空字符串。
                            "title": "Aaaaaaaaa 000 000 Aaa Aaaaaaaaaa, AA-000 AA AA-000 AA Aaaaaaaaaaa aaa Aaaaa 000 000 Aaa Aaaaaaaaaa Aaaaaaaa aaa AAAAA AA0000a AA0000a AA0000a AA0000a AA0000a AA0000a AA0000a AA0000b",
                            # 库存类别代码：01 可售、02 不可售；不同于具体库存状况描述。 [原字段 'disposition']
                            "disposition_code": "01",
                            # 实际库存状况，如 SELLABLE、DEFECTIVE、CUSTOMER_DAMAGED；不可售库存保留具体状况。 [原字段 'dispositionDesc']
                            "disposition": "SELLABLE",
                            # 汇总期初仓内库存数量，不是金额；与期间有符号库存变动相加得到期末仓内库存。 [原字段 'startingWarehouseBalance']
                            "opening_balance": 224,
                            # 接收入库的有符号库存数量，包含接口返回的负向调整，不取绝对值。 [原字段 'receipts']
                            "received_qty": 0,
                            # 客户发货的有符号库存数量，不是订单数或发货次数；保留接口正负号。 [原字段 'customerShipments']
                            "customer_shipment_qty": -57,
                            # 客户退回的有符号库存数量，不是退货订单数；保留接口正负号。 [原字段 'customerReturns']
                            "customer_returned_qty": 0,
                            # 卖家移除的有符号库存数量，不是移除订单数；保留接口正负号。 [原字段 'vendorReturns']
                            "seller_removal_qty": 0,
                            # 仓间调拨净变动数量，保留接口正负号；不等同于调拨总量。 [原字段 'warehouseTransferInOrOut']
                            "transfer_net_qty": -13,
                            # 仓间调拨在途库存数量，独立列示，不重复计入仓内期末库存计算。 [原字段 'inTransitBetweenWarehouses']
                            "transfer_in_transit_qty": 0,
                            # 丢失调整的有符号库存数量，不是事件次数；保留接口正负号。 [原字段 'lost']
                            "lost_qty": 0,
                            # 找回调整的有符号库存数量，不是事件次数；保留接口正负号。 [原字段 'found']
                            "found_qty": 0,
                            # 受损调整的有符号库存数量，不是事件次数；保留接口正负号。 [原字段 'damaged']
                            "damaged_qty": 0,
                            # 弃置调整的有符号库存数量，不是事件次数；保留接口正负号。 [原字段 'disposed']
                            "disposed_qty": 0,
                            # 其他事件的有符号库存变动数量，不是事件次数；保留接口正负号。 [原字段 'otherEvents']
                            "other_event_qty": 0,
                            # 未知事件的有符号库存变动数量，不是事件次数；保留接口正负号。 [原字段 'unKnownEvents']
                            "unknown_event_qty": 0,
                            # 汇总期末仓内库存数量，不是金额；不另行加上仓间调拨在途库存。 [原字段 'endingWareHouseBalance']
                            "closing_balance": 154,
                            # 汇总所属月份或日期，统一输出 YYYY-MM-DD；月维度补当月1日，日维度保留实际日期，不代表汇总结束日或时区。 [原字段 'date']
                            "summary_date": "2026-10-01",
                        },
                    ],
                }
        """
        url = route.LEDGER_SUMMARY
        # 构建参数
        args = {
            "seller_ids": seller_ids,
            "query_dimension": query_dimension,
            "start_date": start_date,
            "end_date": end_date,
            "asins": asins,
            "mskus": mskus,
            "fnskus": fnskus,
            "country_codes": country_codes,
            "disposition": disposition,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.LedgerSummary.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.LedgerSummary.model_validate(data)

    async def LedgerValuation(
        self,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        date_type: int | str,
        *,
        transaction_types: int | list[int] | None = None,
        transaction_numbers: str | list[str] | None = None,
        source_numbers: str | list[str] | None = None,
        warehouse_names: str | list[str] | None = None,
        seller_names: str | list[str] | None = None,
        mskus: str | list[str] | None = None,
        lskus: str | list[str] | None = None,
        dispositions: int | list[int] | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.LedgerValuation:
        """查询亚马逊库存价值台账。

        ## Docs
        领星接口文档: 财务.[查询FBA成本计价流水](https://apidoc.lingxing.com/new/api-docs/Finance/CostStream/)

        Args:
            start_date (str | datetime.date | datetime.datetime): 查询开始日期，转换为 YYYY-MM-DD；服务端要求起止日期不能跨月份。
            end_date (str | datetime.date | datetime.datetime): 查询结束日期，转换为 YYYY-MM-DD；本地不额外校验日期先后或是否同月。
            date_type (int | str): 日期类型。整数 1/2 及字符串 "1"/"2" 分别发送 "01"/"02"；字符串 "01"/"02" 保持。
                01 按库存动作日期筛选，02 按结算日期筛选；结算日期用于销售、退货场景，其他库存动作可能没有结算日期。
                布尔值和浮点数在本地拒绝；其他值沿既有非空字符串验证，合法的其他非空字符串交给服务端判断。
                字符串先去除首尾空白，再按日期类型补零；例如 " 1 " 发送 "01"。
            transaction_types (int | list[int] | None): 库存动作类型或列表；None 时省略，不筛选类型。可选类型：
                - 1: 期初库存-FBA上月结存
                - 10: 调拨入库-FBA补货入库
                - 11: 调拨入库-FBA途损补回
                - 12: 调拨入库-FBA超签入库
                - 13: 调拨入库-FBA超签入库 (Close后)
                - 14: 调拨入库-FBA补货入库 (无发货单)
                - 20: 调拨入库-FBA调仓入库
                - 35: 调拨入库-FBA发货在途入库
                - 25: 盘点入库-FBA盘点入库
                - 30: FBA退货-FBA无源单销售退货
                - 31: FBA退货-FBA有源单销售退货
                - 200: 销售出库-FBA补发货销售
                - 201: 销售出库-FBA多渠道销售订单
                - 202: 销售出库-FBA亚马逊销售订单
                - 205: 其他出库-FBA补货出库
                - 220: 盘点出库-FBA盘点出库
                - 15: 调拨出库-FBA调仓出库
                - 215: 调拨出库-FBA移除
                - 225: 调拨出库-FBA发货在途出库
                - 226: 调拨出库-FBA发货途损
                - 227: 调拨出库-后补发货单在途出库
                - 5: 调整单- FBA对账差异入库调整
                - 210: 调整单-FBA对账差异出库调整
                - 400: 调整单-尾差调整
                - 420: 调整单-负库存数量调整
                - 405: 调整单-期初成本录入
            transaction_numbers (str | list[str] | None): 库存动作单号或列表；None 时省略，不筛选。
            source_numbers (str | list[str] | None): 源头单据及完整来源参考信息，或其列表；None 时省略，不筛选。
            warehouse_names (str | list[str] | None): 仓库名称或列表；None 时省略，不筛选。
            seller_names (str | list[str] | None): 领星店铺名称或列表；None 时省略，不筛选。
            mskus (str | list[str] | None): 亚马逊SKU或列表；None 时省略，不筛选。
            lskus (str | list[str] | None): 领星本地SKU或列表；None 时省略，不筛选。
            dispositions (int | list[int] | None): 库存属性或列表；1 为可用在途，2 为可用，3 为次品；None 时省略，不筛选。
            offset (int | None): 分页偏移量；None 时省略，服务端从首项开始。接口按 offset 与 length 确定整页，不保证精确逐行偏移；建议固定 length，并按其倍数递增 offset。
            length (int | None): 分页长度；None 时 SDK 省略该键，服务端默认分页大小回显为 10000。该值不表示最大允许长度或每次实际返回条数；显式传入时按该值请求。

        Returns:
            finance.schema.LedgerValuation: 查询到的亚马逊库存价值台账结果。

        Examples:
            按库存动作日期及业务筛选条件查询，并打印结果。

            .. code-block:: python

                result = await client.finance.LedgerValuation(
                    start_date="2026-10-12",
                    end_date="2026-10-15",
                    date_type="01",
                    transaction_types=[202],
                    transaction_numbers=["000-0000000-0000154"],
                    source_numbers=["2026-09无源单入库，业务编号：AAA00AA0000B，流水编号：00000000A0002Z"],
                    warehouse_names=["000-AA示例例"],
                    seller_names=["000-AC"],
                    mskus=["AA-AA-00-0A0B"],
                    lskus=["AA-AA-00-0A0B"],
                    dispositions=[2],
                    offset=0,
                    length=200,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息 [原字段 'msg']
                    "message": "操作成功",
                    # 错误信息
                    "errors": [],
                    # 请求ID [原字段 'traceId']
                    "request_id": "000a0000-aaa0-0a0a-a0aa-00aaa0aa00aa.0000000000001",
                    # 响应时间
                    "response_time": "2026-11-10 00:01:59",
                    # 响应数据量
                    "response_count": 1,
                    # 总数据量 [原字段 'data.total']
                    "total_count": 1,
                    # 响应数据 [原字段 'data.records']
                    "data": [
                        {
                            # 成本计价流水唯一键 [原字段 'unique_key']
                            "uid": "0000000aaa0a00000000a0a000000aa0_1",
                            # 成本计价流水编号
                            "serial_number": "00000000A0005V",
                            # 领星店铺名称 [原字段 'shop_name']
                            "seller_name": "000-AC",
                            # 仓库名称 [原字段 'wh_name']
                            "warehouse_name": "000-AA示例例",
                            # 销售平台
                            "sales_platform": "amazon.de",
                            # 亚马逊卖家 SKU
                            "msku": "AA-AA-00-0A0B",
                            # 领星本地 SKU [原字段 'sku']
                            "lsku": "AA-AA-00-0A0B",
                            # 库存属性，如可用、次品、可用在途 [原字段 'disposition_type']
                            "disposition": "可用",
                            # 库存动作类型编码 [原字段 'business_type']
                            "transaction_type_code": "202",
                            # 库存动作类型名称 [原字段 'business_type_desc']
                            "transaction_type": "订单发货-FBA亚马逊销售订单",
                            # 库存动作对应的业务编号 [原字段 'business_number']
                            "transaction_number": "000-0000000-0000154",
                            # 库存动作原因，领星字段称盘点原因 [原字段 'reason']
                            "transaction_reason": "",
                            # 成本来源单据及关联信息，可含单据号、业务编号和流水编号 [原字段 'origin_account']
                            "source_reference": "2026-09无源单入库，业务编号：AAA00AA0000B，流水编号：00000000A0002Z",
                            # 库存动作日期 [原字段 'stream_date']
                            "transaction_date": "2026-10-12",
                            # 结算日期
                            "settlement_date": "2026-10-21",
                            # 成本取值来源
                            "cost_source": "源单成本",
                            # 本次库存变动数量 [原字段 'change_quantity']
                            "balance_qty_chg": -1,
                            # 本次库存变动采用的采购成本单价 [原字段 'change_purchase_unit_price']
                            "purchase_unit_price_chg": 70.17,
                            # 本次库存变动的采购成本金额 [原字段 'change_purchase_amount']
                            "purchase_amt_chg": -70.17,
                            # 本次库存变动采用的头程物流成本单价 [原字段 'change_logistics_unit_price']
                            "logistics_unit_price_chg": 0.0,
                            # 本次库存变动的头程物流成本金额 [原字段 'change_logistics_amount']
                            "logistics_amt_chg": 0.0,
                            # 本次库存变动采用的其他成本单价 [原字段 'change_other_unit_price']
                            "other_unit_price_chg": 0.0,
                            # 本次库存变动的其他成本金额 [原字段 'change_other_amount']
                            "other_amt_chg": 0.0,
                            # 结存库存数量 [原字段 'balance_quantity']
                            "balance_qty": 12,
                            # 结存库存的采购成本单价 [原字段 'balance_purchase_unit_price']
                            "purchase_unit_price": 70.17,
                            # 结存库存的采购成本金额 [原字段 'balance_purchase_amount']
                            "purchase_amt": 842.04,
                            # 结存库存的头程物流成本单价 [原字段 'balance_logistics_unit_price']
                            "logistics_unit_price": 0.0,
                            # 结存库存的头程物流成本金额 [原字段 'balance_logistics_amount']
                            "logistics_amt": 0.0,
                            # 结存库存的其他成本单价 [原字段 'balance_other_unit_price']
                            "other_unit_price": 0.0,
                            # 结存库存的其他成本金额 [原字段 'balance_other_amount']
                            "other_amt": 0.0,
                            # 数据源更新时间，保留原始字符串，不转换时区 [原字段 'source_data_time']
                            "source_update_time": "2026-11-09 00:19:25",
                            # 成本计算版本号
                            "data_version": "1794153688166",
                        },
                    ],
                }
        """
        url = route.LEDGER_VALUATION
        # 构建参数
        args = {
            "start_date": start_date,
            "end_date": end_date,
            "date_type": date_type,
            "transaction_types": transaction_types,
            "transaction_numbers": transaction_numbers,
            "source_numbers": source_numbers,
            "warehouse_names": warehouse_names,
            "seller_names": seller_names,
            "mskus": mskus,
            "lskus": lskus,
            "dispositions": dispositions,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.LedgerValuation.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.LedgerValuation.model_validate(data)

    # . 亚马逊广告数据 - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    async def AdsInvoices(
        self,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        *,
        ads_type: str | list[str] | None = None,
        mids: int | list[int] | None = None,
        sids: int | list[int] | None = None,
        search_field: ADS_INVOICE_SEARCH_FIELD | None = None,
        search_value: str | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.AdsInvoices:
        """按发票开具日期查询亚马逊广告发票列表。

        ## Docs
        领星接口文档: 财务.[查询广告发票列表](https://apidoc.lingxing.com/new/api-docs/Finance/InvoiceList/)

        Args:
            start_date (str | datetime.date | datetime.datetime): 发票开具开始日期，闭区间，对应返回的invoice_date，不是账单周期开始日期。按输入自身年月日格式化，不转换时区；沿用宽松解析，调用前应核对日期。
            end_date (str | datetime.date | datetime.datetime): 发票开具结束日期，闭区间，对应invoice_date，不是账单周期结束日期。可跨月，不增加本地日期先后或跨度限制。
            ads_type (str | list[str] | None): 广告类型字符串或列表。逐项去除首尾空白，将不区分大小写的SP、SB、SBV、SD分别映射为SPONSORED PRODUCTS、SPONSORED BRANDS、SPONSORED BRANDS VIDEO、SPONSORED DISPLAY；其他非空值保留。单值与列表采用相同转换，顺序、重复和空列表保持；None时省略。不同类型可命中同一发票，返回金额不应跨类型直接累计。SBV筛选不保证覆盖视频广告相关发票；相关发票也可能出现在SB结果中。核对视频发票时，可查询SB，按campaign_id关联发票活动与广告创意，并核对创意类型VIDEO；这不表示所有视频发票均归SB，也不保证SB覆盖全部视频发票。
            mids (int | list[int] | None): 领星站点ID或列表（Seller.mid），实际请求键为mids；与sids同时提供时取交集，None时省略。
            sids (int | list[int] | None): 领星店铺ID或列表（Seller.sid），实际请求键为sids；与mids同时提供时取交集，None时省略。
            search_field (str | None): 搜索字段invoice_id、msku、asin或campaign_name。先去首尾空白，再将campaign_name映射为请求中的ads_campaign；其他非空值保留。应与search_value成对使用，单边条件可能不产生筛选；不在本地强制配对，None时省略。
            search_value (str | None): 搜索值，去首尾空白后与search_field配合使用；发票编号建议传完整值，匹配规则由服务端决定，None时省略。
            offset (int | None): 与length共同定位整页，不保证精确逐行偏移。建议固定length并按其倍数递增offset，不按累计已收条数定位末页；None时省略并使用服务端默认0，不增加本地对齐限制。
            length (int | None): 每页请求条数，None时省略并使用服务端默认20；0会原样发送，不表示使用默认值，可能返回空列表但total仍非零。不增加本地上限，返回数量可能小于请求长度。

        Returns:
            finance.schema.AdsInvoices: 广告发票列表及当前页、总记录数量；同一发票可匹配多个广告类型。显式code=0、total=0且data=null的成功空结果输出空列表。

        Examples:
            查询指定开票日期内的发票，并查看公开模型输出。

            .. code-block:: python

                result = await client.finance.AdsInvoices(
                    start_date="2026-09-01",
                    end_date="2026-09-30",
                    offset=0,
                    length=200,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "success",
                    # 错误信息 [原字段 'error_details']
                    "errors": [],
                    # 请求ID
                    "request_id": "00000000-0000-0000-0000-000000000001",
                    # 响应时间
                    "response_time": "2026-11-10 00:00:00",
                    # 响应数据量，保留完整响应的实际数量
                    "response_count": 200,
                    # 总数据量，保留接口返回的总数 [原字段 'total']
                    "total_count": 1523,
                    # 响应数据，展示一个完整代表项
                    "data": [
                        {
                            # 广告发票编号，按字符串原样保留，不保证跨店铺唯一
                            "invoice_id": "1111111A1AA11",
                            # 领星店铺ID
                            "sid": 10001,
                            # 领星店铺名称 [原字段 'store_name']
                            "seller_name": "示例店铺-001",
                            # 国家名称，接口返回中文名称
                            "country": "英国",
                            # 广告发票状态，如PAID_IN_FULL、ISSUED；保留原字符串，不限制为封闭枚举 [原字段 'status']
                            "invoice_status": "PAID_IN_FULL",
                            # 付款方式，如UNIFIED_BILLING、CREDIT_CARD；保留接口返回的原字符串
                            "payment_method": "UNIFIED_BILLING",
                            # 广告发票开具日期，保留原日期字符串，不表示付款日期
                            "invoice_date": "2026-09-30",
                            # 账单周期开始日期，保留接口返回的原日期字符串 [原字段 'from_date']
                            "billing_start_date": "2026-09-30",
                            # 账单周期结束日期，保留接口返回的原日期字符串 [原字段 'to_date']
                            "billing_end_date": "2026-09-30",
                            # 币种符号，保留接口返回的原字符，不据此推断唯一币种代码 [原字段 'currency_icon']
                            "currency_symbol": "￡",
                            # 广告花费金额，按发票原币计，保留接口返回值 [原字段 'cost_amount']
                            "cost_amt": 520.1,
                            # 税费金额，按发票原币计，保留接口返回值 [原字段 'tax_amount']
                            "tax_amt": 103.74,
                            # 广告发票调整金额，按发票原币计并保留正负号 [原字段 'other_allocation_fee']
                            "other_allocation_amt": -1.42,
                            # 广告发票总金额，按发票原币计，不表示已支付金额或未付余额；保留返回值，不按分项重算 [原字段 'amount']
                            "invoice_amt": 622.42,
                        },
                        ...
                    ]
                }
        """
        url = route.ADS_INVOICES
        # 构建参数
        args = {
            "start_date": start_date,
            "end_date": end_date,
            "ads_type": ads_type,
            "mids": mids,
            "sids": sids,
            "search_field": search_field,
            "search_value": search_value,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.AdsInvoices.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.AdsInvoices.model_validate(data)

    async def AdsInvoiceDetail(
        self,
        sid: int,
        invoice_id: str,
    ) -> schema.AdsInvoiceDetail:
        """查询亚马逊广告发票详情

        ## Docs
        领星接口文档: 财务.[查询广告发票基本信息](https://apidoc.lingxing.com/new/api-docs/Finance/InvoiceDetail/)

        Args:
            sid (int): 发票所属的领星店铺ID (Seller.sid)，与 invoice_id 使用 AdsInvoices 返回的同一条发票记录。
            invoice_id (str): 广告发票完整编号 (AdsInvoice.invoice_id)，使用列表返回的原样值；去除首尾空白后不能为空，不截取编号、不修改大小写或内部字符。

        Returns:
            finance.schema.AdsInvoiceDetail: 单个广告发票详情；无匹配时 data 为 None，response_count 和 total_count 均为 0。

        Examples:
            使用同一条列表记录对应的店铺与发票编号查询详情：

            .. code-block:: python

                result = await client.finance.AdsInvoiceDetail(
                    sid=10001,
                    invoice_id="1111111A1AA11",
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "success",
                    # 错误信息 [原字段 'error_details']
                    "errors": [],
                    # 请求ID
                    "request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85",
                    # 响应时间
                    "response_time": "2001-05-07 05:14:42",
                    # 响应数据量
                    "response_count": 1,
                    # 总数据量 [原字段 'total']
                    "total_count": 1,
                    # 响应数据
                    "data": {
                        # 广告发票ID
                        "invoice_id": "1111111A1AA11",
                        # 付款方式
                        "payment_method": "UNIFIED_BILLING",
                        # 广告发票总金额 [原字段 'amount']
                        "invoice_amt": 501.82,
                        # 币种代码
                        "currency_code": "EUR",
                        # 币种符号 [原字段 'currency_icon']
                        "currency_symbol": "€",
                        # 账单地址 [原字段 'address']
                        "billing_address": "",
                        # 账单周期开始日期 [原字段 'from_date']
                        "billing_start_date": "2026-10-31",
                        # 账单周期结束日期 [原字段 'to_date']
                        "billing_end_date": "2026-10-31",
                        # 广告发票开具日期
                        "invoice_date": "2026-10-31",
                    },
                }
        """
        url = route.ADS_INVOICE_DETAIL
        # 构建参数
        args = {
            "sid": sid,
            "invoice_id": invoice_id,
        }
        try:
            p = param.AdsInvoiceDetail.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.AdsInvoiceDetail.model_validate(data)

    async def AdsCampaignInvoices(
        self,
        sid: int,
        invoice_id: str | list[str],
        *,
        ads_type: str | list[str] | None = None,
        search_field: ADS_CAMPAIGN_INVOICE_SEARCH_FIELD | None = None,
        search_value: str | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.AdsCampaignInvoices:
        """查询亚马逊广告活动发票明细

        ## Docs
        领星接口文档: 财务.[查询广告发票活动列表](https://apidoc.lingxing.com/new/api-docs/Finance/InvoiceCampaignList/)

        Args:
            sid (int): 领星店铺ID (Seller.sid)。批量查询受sid限定，查询不同店铺发票应按店铺分别请求。
            invoice_id (str | list[str]): 广告发票完整编号 (AdsInvoice.invoice_id)，必填且不接受None。
                字符串支持英文逗号分隔的多个编号，沿既有规则仅去除整体首尾空白。
                列表逐项去除首尾空白后以英文逗号拼接；空列表、空白元素及非字符串元素拒绝。
                保留顺序和重复；服务端最多支持100个编号，SDK不在本地限制数量。
                不额外解析或校验原字符串内的逗号分段。
                对同一组发票和筛选条件统一分页，并通过invoice_id区分所属发票。
            ads_type (str | list[str] | None): 广告类型或类型列表，默认None不筛选。
                每个字符串先去除首尾空白，再将不区分大小写的SP、SB、SBV、SD分别
                映射为SPONSORED PRODUCTS、SPONSORED BRANDS、SPONSORED BRANDS VIDEO、
                SPONSORED DISPLAY。全称及未知非空字符串保留，不增加枚举限制；
                列表顺序、重复及空列表保留，不拆分字符串中的逗号。
                SBV筛选结果可能为空，即使存在名称包含video或“视频”的SB活动。
            search_field (str | None): 搜索字段，默认None省略。item用于关联商品，
                campaign_name用于广告活动名称；先去除首尾空白，再将campaign_name
                映射为ads_campaign，以search_type发送。其他非空值原样传递，
                不保证筛选有效；字段名称不自动转换大小写。
            search_value (str | None): 搜索值，默认None省略，去除首尾空白后不能为空。
                与search_field同时使用；单独提供任一参数时可能不筛选，SDK不在本地强制配对。
                匹配方式与结果由服务端决定。使用item或msku搜索时，
                未匹配商品可能返回未应用商品筛选的活动结果；返回的items不一定包含搜索值。
            offset (int | None): 分页偏移量，None省略后服务端默认0，显式0保留。
                服务端按offset与length定位整页，不保证精确逐行偏移；建议固定length，
                并按0、length、2*length递增offset，不增加本地对齐限制。
            length (int | None): 分页长度，None省略后服务端默认20。
                显式0返回空页而非使用默认值；保留既有非负整数验证，不增加本地上限，
                服务端是否接受具体值由接口决定。

        Returns:
            finance.schema.AdsCampaignInvoices: 查询到的亚马逊广告活动发票明细结果。
                不同请求返回的items顺序可能不同。

        Examples:
            查询指定发票的广告活动并打印结果。

            .. code-block:: python

                result = await client.finance.AdsCampaignInvoices(
                    invoice_id="4197018V7SL02",
                    length=200,
                    offset=0,
                    search_field="ads_campaign",
                    search_value="NQ-891-RA-PR-糹髖-+GS0-8.0  02.3.03/",
                    sid=10002,
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "success",
                    # 错误信息 [原字段 'error_details']
                    "errors": [],
                    # 请求ID
                    "request_id": "11111111-1111-1111-1111-111111111111",
                    # 响应时间
                    "response_time": "2026-01-01 00:00:00",
                    # 响应数据量
                    "response_count": 1,
                    # 总数据量 [原字段 'total']
                    "total_count": 1,
                    # 响应数据
                    "data": [
                        {
                            # 该广告活动费用所属的发票编号
                            "invoice_id": "4197018V7SL02",
                            # 广告活动ID
                            "campaign_id": "599025785632010",
                            # 广告活动名称
                            "campaign_name": "NQ-891-RA-PR-糹髖-+GS0-8.0  02.3.03/",
                            # 广告类型 [原字段 'ads_type']
                            "ad_type": "SPONSORED BRANDS",
                            # 广告数据来源 [原字段 'origin']
                            "source": "归因",
                            # 承担该活动费用的商品标识列表
                            "items": ["R9ITYRIMOT"],
                            # 费用币种符号 [原字段 'currency_icon']
                            "currency_symbol": "€",
                            # 计价方式
                            "price_type": "CPC",
                            # 接口返回的计费事件数量，CPC 下为点击次数；vCPM 的事件单位尚不明确，可能返回 -1 [原字段 'cost_event_count']
                            "event_count": 2,
                            # 接口返回的事件单价，CPC 下为平均点击单价；vCPM 下的单价口径尚不明确 [原字段 'cost_per_unit']
                            "cost_per_event": 2.92,
                            # 该活动的广告花费，不含其他费用分摊 [原字段 'cost_amount']
                            "cost_amt": 5.83,
                            # 分摊到该活动的其他费用金额 [原字段 'other_allocation_fee']
                            "other_allocation_amt": 0.0,
                        },
                    ]
                }
        """
        url = route.ADS_CAMPAIGN_INVOICES
        # 构建参数
        args = {
            "sid": sid,
            "invoice_id": invoice_id,
            "ads_type": ads_type,
            "search_field": search_field,
            "search_value": search_value,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.AdsCampaignInvoices.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.AdsCampaignInvoices.model_validate(data)

    # . 亚马逊损益报告 - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    async def IncomeStatementSellers(
        self,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        *,
        query_dimension: int | None = None,
        mids: int | list[int] | None = None,
        sids: int | list[int] | None = None,
        transaction_status: INCOME_STATEMENT_TRANSACTION_STATUS | None = None,
        summarize: int | None = None,
        currency_code: str | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.IncomeStatementSellers:
        """查询损益报告-店铺维度。

        ## Docs
        领星接口文档: 财务.[查询利润报表-店铺](https://apidoc.lingxing.com/new/api-docs/Finance/bdSeller/)

        Args:
            start_date (str | datetime.date | datetime.datetime): 结算筛选开始日期，包含当日；日期时间仅取日期。
            end_date (str | datetime.date | datetime.datetime): 结算筛选结束日期，包含当日；不得早于开始日期。日维度两日期之差不得超过31天（可含32个日期），月维度须为同一月份，由服务端校验。
            query_dimension (int | None): 0 按日期范围，1 查询整月（日期转为年月）；None 省略，由服务端默认使用0。此参数不控制汇总，建议使用0或1。
            mids (int | list[int] | None): 领星站点 ID 或 ID 列表（Seller.mid），None 不筛选；与 sids 同传不保证交集筛选。
            sids (int | list[int] | None): 领星店铺 ID 或 ID 列表（Seller.sid），None 不筛选。
            transaction_status (str | None): Deferred 为未进入Transaction报告，Disbursed 为已进入Transaction报告，DisbursedAndPreSettled 为可回款及预结算，All 为全部；先去首尾空白，再将兼容名 DisbursedAndSettled 映射为 DisbursedAndPreSettled。None 省略，由服务端默认使用 Disbursed；未知值不保证正确筛选。
            summarize (int | None): 0 返回明细，1 返回店铺汇总；None 省略，由服务端默认使用0。建议使用0或1，SDK不增加枚举限制。
            currency_code (str | None): 目标转换币种，经三位字符验证后转为大写；None 保持原币种。支持范围由服务端决定。传入 ZZZ 等服务端不支持的币种时，领星可能返回 HTTP 200、code=0 及非空记录，但部分金额为 null，导致 SDK 响应校验失败。
            offset (int | None): 分页偏移量，None 省略，由服务端默认使用0；按整页定位，建议固定页长递增。记录顺序可能变化，跨页结果不保证无重复或遗漏。
            length (int | None): 分页长度，None 省略，由服务端默认使用15；服务端最大10000，0返回空页，不在SDK新增上限。

        Returns:
            finance.schema.IncomeStatementSellers: 损益报告的店铺维度结果。

        Examples:
            查询店铺损益明细，输出仅展示一条完整记录。

            .. code-block:: python

                result = await client.finance.IncomeStatementSellers(
                    "2026-10-01", "2026-10-31", length=100
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": "success",
                    # 错误信息
                    "errors": [],
                    # 请求ID
                    "request_id": "",
                    # 响应时间
                    "response_time": "2025-08-13 19:23:04",
                    # 响应数据量
                    "response_count": 100,
                    # 总数据量
                    "total_count": 3150,
                    # 响应数据
                    "data": [
                        {
                            # FBM 商品销售金额 [原字段 'fbmSaleAmount']
                            "fbm_product_sales": 0.0,
                            # FBM 商品销售退款金额 [原字段 'fbmSalesRefunds']
                            "fbm_product_sales_refunds": 0.0,
                            # FBA 商品销售金额 [原字段 'fbaSaleAmount']
                            "fba_product_sales": 8052.37,
                            # FBA 商品销售退款金额 [原字段 'fbaSalesRefunds']
                            "fba_product_sales_refunds": -997.42,
                            # 商品销售总金额 [原字段 'totalSalesAmount']。 product_sales = fbm_product_sales + fba_product_sales。
                            "product_sales": 8052.37,
                            # FBA库存赔付/补偿金额 [原字段 'fbaInventoryCredit']
                            "fba_inventory_credits": 42.99,
                            # FBA库存赔付/补偿数量 [原字段 'fbaInventoryCreditQuantity']
                            "fba_inventory_credit_qty": 2,
                            # FBA清算收益金额 [原字段 'fbaLiquidationProceeds']
                            "fba_liquidation_proceeds": 0.0,
                            # FBA清算收益调整金额 [原字段 'fbaLiquidationProceedsAdjustments']
                            "fba_liquidation_proceeds_adj": 0.0,
                            # 向买家收取的配送运费金额 [原字段 'shippingCredits']
                            "shipping_credits": 231.85,
                            # 退还买家的配送运费金额 [原字段 'shippingCreditRefunds']
                            "shipping_credit_refunds": -23.44,
                            # 向买家收取的礼品包装费金额 [原字段 'giftWrapCredits']
                            "giftwrap_credits": 0.0,
                            # 退还买家的礼品包装费金额 [原字段 'giftWrapCreditRefunds']
                            "giftwrap_credit_refunds": 0.0,
                            # 卖家承担的促销折扣金额 [原字段 'promotionalRebates']
                            "promotional_rebates": -299.21,
                            # 退款时冲回的促销折扣金额 [原字段 'promotionalRebateRefunds']
                            "promotional_rebate_refunds": 56.04,
                            # 亚马逊 A-to-Z 保障索赔产生的调整金额 [原字段 'guaranteeClaims']
                            "a2z_guarantee_claims": 0.0,
                            # 买家支付拒付产生的调整金额
                            "chargebacks": 0.0,
                            # 亚马逊运费补偿金额 [原字段 'amazonShippingReimbursement']
                            "amazon_shipping_reimbursement": 0.0,
                            # 亚马逊 SAFE-T 索赔赔付金额 [原字段 'safeTReimbursement']
                            "safe_t_reimbursement": 0.0,
                            # 其他补偿/赔付金额 [原字段 'reimbursements']
                            "other_reimbursement": 0.0,
                            # 发放 Amazon Points 产生的积分费用金额（日本站） [原字段 'costOfPoIntegersGranted']
                            "points_granted": 0.0,
                            # 退还 Amazon Points 对应的积分费用返还金额（日本站） [原字段 'costOfPoIntegersReturned']
                            "points_returned": 0.0,
                            # 其他收入及调整金额，包含卖家奖励 [原字段 'others']
                            "misc_income": 0.0,
                            # NetCo 库存交换交易产生的调整金额 [原字段 'netcoTransaction']
                            "netco_transaction": 0.0,
                            # 已发放赔付款项的收回或冲回金额
                            "clawbacks": 0.0,
                            # 货到付款（COD）相关金额，按领星利润报表口径返回 [原字段 'cashOnDelivery']
                            "cash_on_delivery": 0.0,
                            # 混仓 VAT 收入金额 [原字段 'sharedComminglingVatIncome']
                            "commingling_vat_income": 0.0,
                            # 其他收入及相关调整的合计金额 [原字段 'otherInAmount']。 已有非零样本支持的构成项：giftwrap_credits、fba_liquidation_proceeds、fba_liquidation_proceeds_adj、a2z_guarantee_claims、points_granted、misc_income。按业务分类列入但缺少非零计入证据的候选项：amazon_shipping_reimbursement、safe_t_reimbursement、other_reimbursement、netco_transaction、clawbacks。cash_on_delivery 和 commingling_vat_income 是否计入尚不确定。上述六个已支持构成项不代表始终能单独核对全部合计，以接口返回值为准。
                            "other_income": 0.0,
                            # 销售及相关收入退款的合计金额 [原字段 'totalSalesRefunds']。 total_sales_refunds = fbm_product_sales_refunds + fba_product_sales_refunds + shipping_credit_refunds + giftwrap_credit_refunds + promotional_rebate_refunds + chargebacks + points_returned。
                            "total_sales_refunds": -964.82,
                            # 收入合计金额，用于毛利润计算 [原字段 'grossProfitIncome']。 total_income ≈ product_sales + fba_inventory_credits + shipping_credits + promotional_rebates + other_income + total_sales_refunds。
                            "total_income": 7063.18,
                            # FBA 与 FBM 订单的销售佣金合计，不含 FBA 履约费及销售佣金退款 [原字段 'platformFee']
                            "selling_fees": -1160.32,
                            # 亚马逊站内 FBA 订单的履约费用，不含亚马逊多渠道配送（MCF）履约费 [原字段 'fbaDeliveryFee']
                            "fba_fulfillment_fees": -951.46,
                            # 亚马逊多渠道配送（MCF）的订单履约费用 [原字段 'mcFbaDeliveryFee']
                            "fba_mcf_fulfillment_fees": -8.07,
                            # 亚马逊多渠道配送（MCF）分摊费用金额 [原字段 'sharedMcFbaFulfillmentFees']
                            "fba_mcf_fulfillment_fees_alloc": 0.0,
                            # 亚马逊多渠道配送（MCF）优惠计划相关的分摊金额 [原字段 'sharedMcfPreferredFee']
                            "fba_mcf_preferred_fees_alloc": 0.0,
                            # FBA 买家退货按件处理费（分摊）[原字段 'sharedFbaCustomerReturnFee']
                            "fba_customer_return_processing_fees_alloc": 0.0,
                            # FBA 买家退货物流相关费用（分摊）[原字段 'sharedFbaTransactionCustomerReturnFee']
                            "fba_customer_return_logistics_fees_alloc": 0.0,
                            # 领星利润报表汇总的 FBA 履约及相关交易费用 [原字段 'totalFbaDeliveryFee']。 fba_transaction_fees ≈ fba_fulfillment_fees + fba_mcf_fulfillment_fees + fba_mcf_preferred_fees_alloc + fba_customer_return_processing_fees_alloc + fba_customer_return_logistics_fees_alloc。 按接口原符号相加，允许微小差额；fba_customer_return_processing_fees_alloc、fba_mcf_preferred_fees_alloc 为候选项，以接口原值为准。汇总支出时不要与组成项重复计入。
                            "fba_transaction_fees": -959.53,
                            # 订单交易中归入“其他”的费用金额，不含单列的费用退款 [原字段 'otherTransactionFees']
                            "other_transaction_fees": 0.0,
                            # 亚马逊 FBA 月度库存仓储费，不含长期仓储费 [原字段 'fbaStorageFee']
                            "fba_storage_fees": -2.81,
                            # FBA 月度库存仓储费差异（分摊）[原字段 'sharedFbaStorageFee']
                            "fba_storage_fees_alloc": -0.01,
                            # FBA 月度库存仓储费的本月计提金额 [原字段 'fbaStorageFeeAccrual']
                            "fba_storage_fees_accr": 0.0,
                            # FBA 月度库存仓储费的上月冲销金额 [原字段 'fbaStorageFeeAccrualDifference']
                            "fba_storage_fees_accr_reversal": 0.0,
                            # FBA 长期库存仓储费 [原字段 'longTermStorageFee']
                            "fba_lt_storage_fees": 0.0,
                            # FBA 长期仓储费差异（分摊）[原字段 'sharedLongTermStorageFee']
                            "fba_lt_storage_fees_alloc": 0.0,
                            # FBA 长期仓储费的本月计提金额 [原字段 'longTermStorageFeeAccrual']
                            "fba_lt_storage_fees_accr": 0.0,
                            # FBA 长期仓储费的上月冲销金额 [原字段 'longTermStorageFeeAccrualDifference']
                            "fba_lt_storage_fees_accr_reversal": 0.0,
                            # FBA 仓储超量费（分摊）[原字段 'sharedFbaOverageFee']
                            "fba_overage_fees_alloc": 0.0,
                            # 库存续订费用（分摊）[原字段 'sharedStorageRenewalBilling']
                            "fba_storage_renewal_fees_alloc": 0.0,
                            # 仓储预留费用（分摊）[原字段 'sharedStorageReservationFee']
                            "fba_storage_reservation_fees_alloc": 0.0,
                            # FBA 库存销毁费（分摊）[原字段 'sharedFbaDisposalFee']
                            "fba_disposal_fees_alloc": 0.0,
                            # FBA 库存销毁数量 [原字段 'disposalQuantity']
                            "fba_disposal_qty": 0,
                            # FBA 库存移除费（分摊）[原字段 'sharedFbaRemovalFee']
                            "fba_removal_fees_alloc": 0.0,
                            # FBA 库存移除数量 [原字段 'removalQuantity']
                            "fba_removal_qty": 0,
                            # FBA 入仓手续费（分摊）[原字段 'sharedFbaInboundTransportationProgramFee']
                            "fba_inbound_transportation_program_fees_alloc": 0.0,
                            # FBA 入库缺陷费（分摊）[原字段 'sharedFbaInboundDefectFee']
                            "fba_inbound_defect_fees_alloc": 0.0,
                            # FBA 合作承运商入库运输费（分摊）[原字段 'sharedAmazonPartneredCarrierShipmentFee']
                            "fba_partnered_carrier_shipment_fees_alloc": 0.0,
                            # 亚马逊仓储和分拨（AWD）仓储费（分摊）[原字段 'sharedAwdStorageFee']
                            "awd_storage_fees_alloc": 0.0,
                            # 亚马逊仓储和分拨（AWD）处理费（分摊）[原字段 'sharedAwdProcessingFee']
                            "awd_processing_fees_alloc": 0.0,
                            # 亚马逊仓储和分拨（AWD）运输费（分摊）[原字段 'sharedAwdTransportationFee']
                            "awd_transportation_fees_alloc": 0.0,
                            # 卫星仓仓储费（分摊）[原字段 'sharedStarStorageFee']
                            "awd_satellite_storage_fees_alloc": 0.0,
                            # FBA 库存费用调整金额（分摊）[原字段 'sharedItemFeeAdjustment']
                            "fba_inventory_fees_adj_alloc": 0.0,
                            # FBA 其他仓储费用（分摊）[原字段 'sharedOtherFbaInventoryFees']
                            "fba_inventory_other_fees_alloc": 0.0,
                            # FBA 仓储及入库服务费用合计 [原字段 'totalStorageFee']。 fba_inventory_and_inbound_services_fees ≈ fba_storage_fees + fba_storage_fees_alloc + fba_storage_fees_accr + fba_storage_fees_accr_reversal + fba_lt_storage_fees + fba_lt_storage_fees_alloc + fba_lt_storage_fees_accr + fba_lt_storage_fees_accr_reversal + fba_overage_fees_alloc + fba_storage_renewal_fees_alloc + fba_storage_reservation_fees_alloc + fba_disposal_fees_alloc + fba_removal_fees_alloc + fba_inbound_transportation_program_fees_alloc + fba_inbound_defect_fees_alloc + fba_partnered_carrier_shipment_fees_alloc + awd_storage_fees_alloc + awd_processing_fees_alloc + awd_transportation_fees_alloc + awd_satellite_storage_fees_alloc + fba_inventory_fees_adj_alloc + fba_inventory_other_fees_alloc。 各子项按接口返回的正负号相加，可能与接口返回的小计略有差异，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "fba_inventory_and_inbound_services_fees": -2.82,
                            # FBA 商品贴标费用（分摊） [原字段 'sharedLabelingFee']
                            "fba_labeling_fees_alloc": 0.0,
                            # FBA 商品塑料袋包装费用（分摊） [原字段 'sharedPolybaggingFee']
                            "fba_polybagging_fees_alloc": 0.0,
                            # FBA 商品气泡膜包装费用（分摊） [原字段 'sharedBubblewrapFee']
                            "fba_bubblewrap_fees_alloc": 0.0,
                            # FBA 商品胶带处理费用（分摊） [原字段 'sharedTapingFee']
                            "fba_taping_fees_alloc": 0.0,
                            # 亚马逊全球物流（AGL）的国际入库物流相关费用（分摊） [原字段 'sharedAglInboundFee']
                            "agl_inbound_fees_alloc": 0.0,
                            # 亚马逊跨境承运伙伴方案（SEND）的国际入库物流相关费用（分摊） [原字段 'sharedFbaSendFee']
                            "send_inbound_fees_alloc": 0.0,
                            # FBA 国际入库物流相关费用小计（分摊）[原字段 'sharedFbaIntegerernationalInboundFee']。 fba_international_inbound_fees_alloc ≈ agl_inbound_fees_alloc + send_inbound_fees_alloc。 按接口原符号核对，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "fba_international_inbound_fees_alloc": 0.0,
                            # 领星利润报表归类为入库配置费的 FBA 入库服务费用（分摊） [原字段 'sharedFbaInboundConvenienceFee']
                            "fba_inbound_convenience_fees_alloc": 0.0,
                            # 亚马逊卖家销售计划订阅费（分摊） [原字段 'sharedSubscriptionFee']
                            "subscription_fees_alloc": 0.0,
                            # 亚马逊优惠券活动服务费，不含买家获得的优惠券折扣额（分摊） [原字段 'sharedCouponFee']
                            "coupon_fees_alloc": 0.0,
                            # 亚马逊活动费用，按领星利润报表的秒杀费口径分摊 [原字段 'sharedLdFee']
                            "deal_fees_alloc": -2482.99,
                            # 亚马逊 Vine 计划费用（分摊） [原字段 'sharedVineFee']
                            "vine_fees_alloc": 0.0,
                            # 亚马逊早期评论人计划的历史费用（分摊） [原字段 'sharedEarlyReviewerProgramFee']
                            "early_reviewer_program_fees_alloc": 0.0,
                            # 推广与卖家订阅服务费用小计 [原字段 'promotionFee']。 promotion_and_subscription_fees ≈ subscription_fees_alloc + coupon_fees_alloc + deal_fees_alloc + vine_fees_alloc + early_reviewer_program_fees_alloc。 按接口原符号相加，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "promotion_and_subscription_fees": -2482.99,
                            # 领星利润报表归类为其他服务费的金额（分摊） [原字段 'sharedOtherServiceFees']
                            "other_service_fees_alloc": 0.0,
                            # FBA 库存清算费用（分摊） [原字段 'sharedLiquidationsFees']
                            "fba_liquidation_fees_alloc": 0.0,
                            # 通过亚马逊购买运输标签的费用 [原字段 'shippingLabelPurchases']
                            "shipping_label_purchases": 0.0,
                            # 承运人对运输标签费用的调整金额，可为补扣或返还 [原字段 'sharedCarrierShippingLabelAdjustments']
                            "carrier_shipping_label_adj": 0.0,
                            # 因未提供准确箱内商品信息而产生的 FBA 人工处理费用（分摊） [原字段 'sharedManualProcessingFee']
                            "fba_manual_processing_fees_alloc": 0.0,
                            # 卖家自配送（MFN）邮资（分摊） [原字段 'sharedMfnPostageFee']
                            "mfn_postage_fees_alloc": 0.0,
                            # 领星归类为透明计划标签费的金额（分摊） [原字段 'sharedReceivablesDeductions']
                            "receivables_deductions_alloc": 0.0,
                            # Amazon Shipping 运费调整金额（分摊） [原字段 'sharedAmazonShippingChargeAdjustments']
                            "amazon_shipping_charge_adj_alloc": 0.0,
                            # 平台其他费用小计金额 [原字段 'totalPlatformOtherFee']。 以下为对账用近似关系，各项按接口原符号相加；人工处理费按领星对账指南列入，尚无非零样本验证。 platform_other_fees ≈ other_service_fees_alloc + fba_liquidation_fees_alloc + shipping_label_purchases + carrier_shipping_label_adj + fba_manual_processing_fees_alloc + mfn_postage_fees_alloc + receivables_deductions_alloc + amazon_shipping_charge_adj_alloc。 此关系仅供对账参考，不是精确等式或 SDK 计算逻辑，以接口返回的小计为准。
                            "platform_other_fees": 0.0,
                            # 商品推广（Sponsored Products，SP）广告费用 [原字段 'adsSpCost']
                            "ads_sp_cost": -419.0,
                            # 品牌推广（Sponsored Brands，SB）广告费用，按领星 SB 项归集 [原字段 'adsSbCost']
                            "ads_sb_cost": -90.35,
                            # 品牌推广视频（Sponsored Brands video，SBV）广告费用，按领星 SBV 项单列 [原字段 'adsSbvCost']
                            "ads_sbv_cost": 0.0,
                            # 展示型推广（Sponsored Display，SD）广告费用 [原字段 'adsSdCost']
                            "ads_sd_cost": 0.0,
                            # Amazon Live 广告费用（分摊） [原字段 'sharedAdsAlCost']
                            "ads_amazon_live_cost_alloc": 0.0,
                            # Amazon Creator Connections 创作者计划费用（分摊） [原字段 'sharedAdsCcCost']
                            "ads_creator_connections_cost_alloc": 0.0,
                            # 领星利润报表归类为 TV 广告的费用（分摊） [原字段 'sharedAdsSspaotCost']
                            "ads_sponsored_tv_cost_alloc": 0.0,
                            # 领星利润报表归类为零售商赞助广告的费用（分摊） [原字段 'sharedAdsSarCost']
                            "ads_retail_sponsored_cost_alloc": 0.0,
                            # 亚马逊结算实际扣款与广告报表金额之间的差异（分摊） [原字段 'sharedCostOfAdvertising']
                            "ads_cost_diff_alloc": 0.0,
                            # 广告费用小计，不含单列的广告退款 [原字段 'totalAdsCost']。 ads_cost ≈ ads_sp_cost + ads_sb_cost + ads_sbv_cost + ads_sd_cost + ads_amazon_live_cost_alloc + ads_creator_connections_cost_alloc + ads_sponsored_tv_cost_alloc + ads_retail_sponsored_cost_alloc + ads_cost_diff_alloc。 按接口原符号相加，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "ads_cost": -509.35,
                            # SP（商品推广）归因销售额 [原字段 'adsSpSales']
                            "ads_sp_sales": 2980.24,
                            # SB（品牌推广，不含单列的 SBV）归因销售额 [原字段 'sharedAdsSbSales']
                            "ads_sb_sales": 251.52,
                            # SBV（品牌推广视频）归因销售额 [原字段 'sharedAdsSbvSales']
                            "ads_sbv_sales": 28.89,
                            # SD（展示型推广）归因销售额 [原字段 'adsSdSales']
                            "ads_sd_sales": 0.0,
                            # 广告归因销售总额，按 SP、SB、SBV、SD 四项原符号相加核对 [原字段 'totalAdsSales']。ads_sales = ads_sp_sales + ads_sb_sales + ads_sbv_sales + ads_sd_sales
                            "ads_sales": 3260.65,
                            # SP（商品推广）归因销售件数 [原字段 'adsSpSalesQuantity']
                            "ads_sp_sales_qty": 88,
                            # SB（品牌推广，不含单列的 SBV）归因销售件数 [原字段 'sharedAdsSbSalesQuantity']
                            "ads_sb_sales_qty": 6,
                            # SBV（品牌推广视频）归因销售件数 [原字段 'sharedAdsSbvSalesQuantity']
                            "ads_sbv_sales_qty": 1,
                            # SD（展示型推广）归因销售件数 [原字段 'adsSdSalesQuantity']
                            "ads_sd_sales_qty": 0,
                            # 广告归因销售总件数，按 SP、SB、SBV、SD 四项相加，不是订单数 [原字段 'totalAdsSalesQuantity']。ads_sales_qty = ads_sp_sales_qty + ads_sb_sales_qty + ads_sbv_sales_qty + ads_sd_sales_qty
                            "ads_sales_qty": 95,
                            # 领星利润报表在平台支出下单列的调整金额，可为正数或负数
                            "adjustments": 0.0,
                            # 平台销售费用退款金额 [原字段 'sellingFeeRefunds']
                            "selling_fee_refunds": 143.66,
                            # FBA 发货费用退款金额 [原字段 'fbaTransactionFeeRefunds']
                            "fba_transaction_fee_refunds": 6.99,
                            # 亚马逊扣收的退款管理费，按接口原符号计入费用退款净额 [原字段 'refundAdministrationFees']
                            "refund_administration_fees": -26.66,
                            # 其他订单交易费用的退款金额 [原字段 'otherTransactionFeeRefunds']
                            "other_transaction_fee_refunds": 0.0,
                            # 广告费用退款金额 [原字段 'refundForAdvertiser']
                            "ads_cost_refunds": 0.0,
                            # 运输标签费用退款金额 [原字段 'shippingLabelRefunds']
                            "shipping_label_refunds": 0.0,
                            # 亚马逊积分相关费用的调整金额，不是积分数量或积分退回金额 [原字段 'pointsAdjusted']
                            "points_adjusted": 0.0,
                            # 领星利润报表的费用退款及相关调整净额。各项按接口原符号相加。 [原字段 'totalFeeRefunds']。 total_fee_refunds = selling_fee_refunds + fba_transaction_fee_refunds + refund_administration_fees + other_transaction_fee_refunds + ads_cost_refunds + shipping_label_refunds + points_adjusted。 以接口返回的小计为准，SDK 不重新计算。
                            "total_fee_refunds": 123.99,
                            # 领星记录的订单站外推广本金金额 [原字段 'customOrderFeePrincipal']
                            "custom_promotion_principal": 0.0,
                            # 领星记录的订单站外推广佣金金额 [原字段 'customOrderFeeCommission']
                            "custom_promotion_commission": 0.0,
                            # 领星记录的订单站外推广费用合计，按接口原符号汇总本金与佣金 [原字段 'customOrderFee']。 custom_promotion_fees = custom_promotion_principal + custom_promotion_commission。 以接口返回的小计为准，SDK 不重新计算。
                            "custom_promotion_fees": 0.0,
                            # 领星记录的其他自定义费用明细列表，不计入站外推广费用小计 [原字段 'otherFeeStr']
                            "custom_other_fees": [],
                            # 平台收入汇总金额，通常约等于 total_income 与 total_fee_refunds 之和 [原字段 'platformIncome']。 platform_income ≈ total_income + total_fee_refunds；总项可能受币种转换和利润配置口径影响，以接口返回值为准。
                            "platform_income": 7187.17,
                            # 平台支出汇总金额 [原字段 'platformExpense']。按下列十项的原符号相加核对（≈），以接口返回值为准。 platform_expenses ≈ selling_fees + fba_transaction_fees + other_transaction_fees + fba_inventory_and_inbound_services_fees + fba_international_inbound_fees_alloc + fba_inbound_convenience_fees_alloc + promotion_and_subscription_fees + platform_other_fees + ads_cost + adjustments
                            "platform_expenses": -5115.01,
                            # 商品售价对应的税额 [原字段 'taxCollectedProduct']
                            "product_tax_collected": 554.33,
                            # 买家运费对应的税额 [原字段 'taxCollectedShipping']
                            "shipping_tax_collected": 1.4,
                            # 礼品包装费对应的税额 [原字段 'taxCollectedGiftWrap']
                            "giftwrap_tax_collected": 0.0,
                            # 商品或运费促销折扣对应的税额 [原字段 'taxCollectedDiscount']
                            "promotional_rebate_tax_collected": 0.0,
                            # 领星单列的 VAT/GST 金额，包括补计税和清算相关税额，不是全部 VAT/GST 的合计 [原字段 'taxCollected']
                            "vat_gst_tax_collected": 0.0,
                            # 印度综合商品及服务税（IGST）的源头征收税额 [原字段 'tcsIgstCollected']
                            "tcs_igst_collected": 0.0,
                            # 印度邦级商品及服务税（SGST）的源头征收税额 [原字段 'tcsSgstCollected']
                            "tcs_sgst_collected": 0.0,
                            # 印度中央商品及服务税（CGST）的源头征收税额 [原字段 'tcsCgstCollected']
                            "tcs_cgst_collected": 0.0,
                            # 销售税小计 [原字段 'totalSalesTax']。各项按接口原符号相加，以接口返回值为准。 sales_tax_collected = product_tax_collected + shipping_tax_collected + giftwrap_tax_collected + promotional_rebate_tax_collected + vat_gst_tax_collected + tcs_igst_collected + tcs_sgst_collected + tcs_cgst_collected
                            "sales_tax_collected": 555.73,
                            # 亚马逊平台代扣的市场税金额，不计入销售税小计 [原字段 'salesTaxWithheld']
                            "sales_tax_withheld": -555.73,
                            # 商品售价对应的税额退款 [原字段 'taxRefundedProduct']
                            "product_tax_refunded": -59.87,
                            # 买家运费对应的税额退款 [原字段 'taxRefundedShipping']
                            "shipping_tax_refunded": 0.0,
                            # 礼品包装费对应的税额退款 [原字段 'taxRefundedGiftWrap']
                            "giftwrap_tax_refunded": 0.0,
                            # 商品或运费促销折扣对应的税额退款 [原字段 'taxRefundedDiscount']
                            "promotional_rebate_tax_refunded": 0.0,
                            # 领星单列的 VAT/GST 退款金额，不是全部销售税退款的合计 [原字段 'taxRefunded']
                            "vat_gst_tax_refunded": 0.0,
                            # 印度综合商品及服务税（IGST）的源头征收税退回金额 [原字段 'tcsIgstRefunded']
                            "tcs_igst_refunded": 0.0,
                            # 印度邦级商品及服务税（SGST）的源头征收税退回金额 [原字段 'tcsSgstRefunded']
                            "tcs_sgst_refunded": 0.0,
                            # 印度中央商品及服务税（CGST）的源头征收税退回金额 [原字段 'tcsCgstRefunded']
                            "tcs_cgst_refunded": 0.0,
                            # 销售税退款小计 [原字段 'salesTaxRefund']。各项按接口原符号相加，以接口返回值为准。 sales_tax_refunded = product_tax_refunded + shipping_tax_refunded + giftwrap_tax_refunded + promotional_rebate_tax_refunded + vat_gst_tax_refunded + tcs_igst_refunded + tcs_sgst_refunded + tcs_cgst_refunded
                            "sales_tax_refunded": -59.87,
                            # 亚马逊平台代扣市场税的退回或冲回金额，不计入销售税退款小计 [原字段 'refundTaxWithheld']
                            "refund_tax_withheld": 59.87,
                            # FBA 库存互换交易中由卖家承担的增值税（VAT）金额 [原字段 'sharedComminglingVatExpenses']
                            "commingling_vat_expenses": 0.0,
                            # 印度电商平台按第 194-O 条对卖家款项代扣的所得税（TDS）相关净额 [原字段 'tdsSection194ONet']
                            "tds_section_194o_net": 0.0,
                            # 商品税调整金额（分摊） [原字段 'sharedTaxAdjustment']
                            "product_tax_adj_alloc": 0.0,
                            # 领星利润报表返回的税费金额，非 SDK 求和计算 [原字段 'grossProfitTax']
                            "gross_profit_tax": 0.0,
                            # 商品采购净成本金额，成本计入与冲回按原正负号合计 [原字段 'cgPriceTotal']
                            "purchase_cost": -4245.99,
                            # 采购成本明细金额的绝对值合计，不是采购净成本取绝对值；用于核对采购均价 [原字段 'cgPriceAbsTotal']
                            "purchase_abs_cost": 4278.56,
                            # 领星利润报表返回的每件商品采购均价 [原字段 'cgUnitPrice']
                            "purchase_unit_cost": 17.68,
                            # 采购成本占商品销售额的比例，约等于 abs(purchase_cost) / abs(product_sales)；商品销售额为 0 时返回 0 [原字段 'proportionOfCg']
                            "purchase_cost_ratio": 0.5273,
                            # 领星返回的采购成本明细标记，不用于判断采购成本是否非零 [原字段 'hasCgPriceDetail']
                            "has_purchase_cost_detail": 1,
                            # 计入商品成本的头程物流金额 [原字段 'cgTransportCostsTotal']
                            "first_mile_cost": 0.0,
                            # 领星利润报表返回的每件商品头程均价 [原字段 'cgTransportUnitCosts']
                            "first_mile_unit_cost": 0.0,
                            # 头程成本占商品销售额的比例。候选核对公式：first_mile_cost_ratio ≈ abs(first_mile_cost) / abs(product_sales)，待非零样本验证 [原字段 'proportionOfCgTransport']
                            "first_mile_cost_ratio": 0.0,
                            # 领星返回的头程成本明细标记，不用于判断头程成本是否非零 [原字段 'hasCgTransportCostsDetail']
                            "has_first_mile_cost_detail": 1,
                            # 采购和头程之外、计入商品合计成本的其他成本金额 [原字段 'cgOtherCostsTotal']
                            "other_costs": 0.0,
                            # 领星利润报表返回的每件商品其他成本均价 [原字段 'cgOtherUnitCosts']
                            "other_unit_cost": 0.0,
                            # 其他成本占商品销售额的比例。候选核对公式：other_cost_ratio ≈ abs(other_costs) / abs(product_sales)，待非零样本验证 [原字段 'proportionOfCgOtherCosts']
                            "other_cost_ratio": 0.0,
                            # 领星返回的其他成本明细标记，不用于判断其他成本是否非零 [原字段 'hasCgOtherCostsDetail']
                            "has_other_cost_detail": 0,
                            # 商品合计成本，采购成本、头程成本和其他成本按原正负号相加 [原字段 'totalCost']。cost_of_goods = purchase_cost + first_mile_cost + other_costs
                            "cost_of_goods": -4245.99,
                            # 合计成本占商品销售额的比例。cost_of_goods_ratio ≈ abs(cost_of_goods) / abs(product_sales)。商品销售额为 0 时返回 0；按返回金额核对可能有精度差 [原字段 'proportionOfTotalCost']
                            "cost_of_goods_ratio": 0.5273,
                            # FBA 商品销售数量，不含多渠道配送 [原字段 'fbaSalesQuantity']
                            "fba_product_sales_qty": 236,
                            # FBM 商品销售数量 [原字段 'fbmSalesQuantity']
                            "fbm_product_sales_qty": 0,
                            # 商品销售总数量 [原字段 'totalSalesQuantity']。 product_sales_qty = fba_product_sales_qty + fbm_product_sales_qty。
                            "product_sales_qty": 236,
                            # 亚马逊多渠道配送（MCF）的商品数量 [原字段 'mcFbaFulfillmentFeesQuantity']
                            "fba_mcf_fulfillment_qty": 1,
                            # FBA 补发或换货发出的商品数量，不含补换货退回量 [原字段 'reshipFbaProductSalesQuantity']
                            "fba_reshipment_qty": 4,
                            # FBM 补发或换货发出的商品数量，不含补换货退回量 [原字段 'reshipFbmProductSalesQuantity']
                            "fbm_reshipment_qty": 0,
                            # FBA 退货后重新入库且可售的商品数量 [原字段 'fbaReturnsSaleableQuantity']
                            "fba_returns_saleable_qty": 1,
                            # 领星利润报表返回的商品成本净数量（带正负号），非 SDK 计算。已发放记录可按以下公式核对 [原字段 'cgQuantity']。 cost_of_goods_qty = - fba_product_sales_qty - fbm_product_sales_qty - fba_mcf_fulfillment_qty - fba_reshipment_qty - fbm_reshipment_qty + fba_returns_saleable_qty
                            "cost_of_goods_qty": -240,
                            # 领星利润报表返回的商品成本数量绝对值合计，各项数量按绝对值相加，发出和退回不相互抵销，用作采购均价的数量分母 [原字段 'cgAbsQuantity']。已发放（Disbursed）记录按以下公式核对，结果精确相等；已推迟（Deferred）记录可能不相等，以接口返回值为准。cost_of_goods_abs_qty = fba_product_sales_qty + fbm_product_sales_qty + fba_mcf_fulfillment_qty + fba_reshipment_qty + fbm_reshipment_qty + fba_returns_saleable_qty。
                            "cost_of_goods_abs_qty": 242,
                            # 领星按报表配置计算的毛利润金额。可用平台收入、平台支出与合计成本按原符号相加核对，以接口返回值为准 [原字段 'grossProfit']。gross_profit ≈ platform_income + platform_expenses + cost_of_goods
                            "gross_profit": -2173.83,
                            # 领星利润报表返回的毛利率。收入合计非零时，约等于毛利润除以收入合计的绝对值；以接口返回值为准 [原字段 'grossRate']。gross_profit_margin ≈ gross_profit / abs(total_income)
                            "gross_profit_margin": -0.3078,
                            # 领星利润报表返回的投资回报率。已发放按平台支出与合计成本的绝对值之和核对，已推迟按平台支出的绝对值核对；以接口返回值为准。已发放（Disbursed）：roi ≈ gross_profit / (abs(platform_expenses) + abs(cost_of_goods))；已推迟（Deferred）：roi ≈ gross_profit / abs(platform_expenses)
                            "roi": -0.2322,
                            # 按领星利润报表口径统计的 FBA 补发或换货退回商品件数。 [原字段 'reshipFbaProductSaleRefundsQuantity']
                            "fba_reshipment_returned_qty": 0,
                            # 按领星利润报表口径统计的 FBM 补发或换货退回商品件数。 [原字段 'reshipFbmProductSaleRefundsQuantity']
                            "fbm_reshipment_returned_qty": 0,
                            # FBA 与 FBM 补发或换货的发出件数和退回件数之和，不是净出库件数。 [原字段 'totalReshipQuantity']。 total_reshipment_qty = fba_reshipment_qty + fbm_reshipment_qty + fba_reshipment_returned_qty + fbm_reshipment_returned_qty
                            "total_reshipment_qty": 4,
                            # 商品退款件数，按领星利润报表口径统计。不是退款订单数，也不是 FBA 实物退货量。 [原字段 'refundsQuantity']
                            "total_refunds_qty": 25,
                            # 商品退款率，以小数表示，0.05 表示 5%。可用商品退款件数除以商品销量、多渠道销量与补（换）货合计件数之和近似核对，以接口返回值为准。 [原字段 'refundsRate']。 total_refunds_rate ≈ total_refunds_qty / (product_sales_qty + fba_mcf_fulfillment_qty + total_reshipment_qty)
                            "total_refunds_rate": 0.1037,
                            # 领星利润报表中归为不可售的 FBA 退货商品件数。 [原字段 'fbaReturnsUnsaleableQuantity']
                            "fba_returns_unsaleable_qty": 9,
                            # FBA 商品退货总件数，为可售与不可售退货件数之和，不是退款件数或退货订单数。 [原字段 'fbaReturnsQuantity']。 fba_returns_qty = fba_returns_saleable_qty + fba_returns_unsaleable_qty
                            "fba_returns_qty": 10,
                            # FBA 商品退货率，以小数表示，0.05 表示 5%。可用 FBA 退货件数除以商品销量与亚马逊多渠道配送（MCF）销量之和近似核对，以接口返回值为准。 [原字段 'fbaReturnsQuantityRate']。 fba_returns_rate ≈ fba_returns_qty / (product_sales_qty + fba_mcf_fulfillment_qty)
                            "fba_returns_rate": 0.0422,
                            # 本条利润报表记录的币种代码，例如 USD、EUR、JPY。
                            "currency_code": "USD",
                            # 币种的显示符号或文本，例如 $、CA$、JP¥，不能用来唯一识别币种。 [原字段 'currencyIcon']
                            "currency_symbol": "$",
                            # 本条利润报表记录的交易状态码，如 Disbursed、Deferred；不是查询条件，也不表示银行到账状态。
                            "transaction_status": "Disbursed",
                            # 交易状态的显示文字，如已发放、已推迟，以接口返回为准。
                            "transaction_status_desc": "已发放",
                            # 领星返回的延迟结算子状态码，已发放记录也可能有值。
                            "deferred_settlement_status": "Disbursed",
                            # 延迟结算子状态的显示文字，可能为空字符串。
                            "deferred_settlement_status_desc": "",
                            # 领星返回的延迟结算相关金额，已发放记录也可能非零，不表示待发放余额。接口未返回此字段时默认为 0.0。
                            "deferred_settlement": 5873.23,
                            # 领星利润报表返回的结算小计，不表示银行到账金额。接口未返回此字段时默认为 0.0。
                            "settlement_subtotal": 5873.23,
                            # 领星返回的本地报表归属日期。合法完整日期保留原日期；原值仅有年月时，以该月第一天表示。不代表实际结算日，也不保证落在查询日期范围内。
                            "report_date_loc": "2026-10-20",
                            # 领星返回的本地报告时间；返回 null 时转为空字符串。
                            "report_time_loc": "",
                            # 领星返回的本地报告起始时间；返回 null 时转为空字符串，不用查询开始日期补齐。
                            "report_start_time_loc": "",
                            # 领星返回的本地报告结束时间；返回 null 时转为空字符串，不用查询结束日期补齐。
                            "report_end_time_loc": "",
                            # 领星店铺 ID。
                            "sid": 1,
                            # 领星店铺名称 [原字段 'storeName']
                            "seller_name": "Store-US",
                            # 店铺所属站点的国家或地区中文名称。
                            "country": "美国",
                            # 店铺所属站点的国家或地区代码，保留接口原值 [原字段 'countryCode']
                            "country_code": "US",
                            # 店铺负责人名称，多人以英文逗号分隔；显式 null 转为空字符串 [原字段 'sellerPrincipalRealname']
                            "operator_names": "白小白,黑小黑",
                        },
                        ...
                    ]
                }
        """
        url = route.INCOME_STATEMENT_SELLERS
        # 构建参数
        args = {
            "start_date": start_date,
            "end_date": end_date,
            "mids": mids,
            "sids": sids,
            "query_dimension": query_dimension,
            "transaction_status": transaction_status,
            "summarize": summarize,
            "currency_code": currency_code,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.IncomeStatement.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.IncomeStatementSellers.model_validate(data)

    async def IncomeStatementAsins(
        self,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        *,
        query_dimension: int | None = None,
        mids: int | list[int] | None = None,
        sids: int | list[int] | None = None,
        transaction_status: INCOME_STATEMENT_TRANSACTION_STATUS | None = None,
        summarize: int | None = None,
        currency_code: str | None = None,
        search_value: str | list[str] | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.IncomeStatementAsins:
        """查询损益报告-ASIN维度。

        ## Docs
        领星接口文档: 财务.[查询利润报表-ASIN](https://apidoc.lingxing.com/new/api-docs/Finance/bdASIN/)

        Args:
            start_date (str | datetime.date | datetime.datetime): 结算筛选开始日期，包含当日；日期时间仅取日期。
            end_date (str | datetime.date | datetime.datetime): 结算筛选结束日期，包含当日；不得早于开始日期。日维度两日期之差不得超过31天（可含32个日期），月维度须为同一月份，由服务端校验。
            query_dimension (int | None): 0 按日期范围，1 查询整月（日期转为年月）；None 省略，由服务端默认使用0。此参数不控制汇总，建议使用0或1。
            mids (int | list[int] | None): 领星站点 ID 或 ID 列表（Seller.mid），None 不筛选；与 sids 同传不保证交集筛选。
            sids (int | list[int] | None): 领星店铺 ID 或 ID 列表（Seller.sid），None 不筛选。
            transaction_status (str | None): Deferred 为未进入Transaction报告，Disbursed 为已进入Transaction报告，DisbursedAndPreSettled 为可回款及预结算，All 为全部；先去首尾空白，再将兼容名 DisbursedAndSettled 映射为 DisbursedAndPreSettled。None 省略，由服务端默认使用 Disbursed；未知值不保证正确筛选。
            summarize (int | None): 0 返回明细，1 按 ASIN 汇总所选时间范围的数据；None 省略，由服务端默认使用0。与 query_dimension 独立，建议使用0或1，SDK不增加枚举限制。
            currency_code (str | None): 目标转换币种，经三位字符验证后转为大写；None 保持原币种。支持范围由服务端决定。传入 ZZZ 等服务端不支持的币种时，领星可能返回 HTTP 200、code=0 及非空记录，但部分金额为 null，导致 SDK 响应校验失败。
            search_value (str | list[str] | None): ASIN 搜索值，可传单个字符串或字符串列表；逐项去除首尾空白，保留顺序和重复，逗号字符串不拆分；支持部分 ASIN 搜索，不保证仅按完整 ASIN 精确匹配。None 或空列表时不筛选。
            offset (int | None): 分页偏移量，None 省略，由服务端默认使用0；按整页定位，建议固定页长递增。记录顺序可能变化，跨页结果不保证无重复或遗漏。
            length (int | None): 分页长度，None 省略，由服务端默认使用15；服务端最大10000，0返回空页，不在SDK新增上限。

        Returns:
            finance.schema.IncomeStatementAsins: 损益报告的 ASIN 维度结果。

        Examples:
            查询 ASIN 损益明细，输出仅展示一条完整记录。

            .. code-block:: python

                result = await client.finance.IncomeStatementAsins(
                    "2026-10-01", "2026-10-31",
                    mids=1, summarize=1, offset=80, length=20
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # code
                    "code": 0,
                    # message
                    "message": 'success',
                    # errors
                    "errors": [],
                    # request_id
                    "request_id": '',
                    # response_time
                    "response_time": '2025-08-13 19:23:04',
                    # response_count
                    "response_count": 20,
                    # total_count
                    "total_count": 158,
                    # data
                    "data": [
                        {
                            # FBM 商品销售金额 [原字段 'fbmSaleAmount']
                            "fbm_product_sales": 0.0,
                            # FBM 商品销售退款金额 [原字段 'fbmSalesRefunds']
                            "fbm_product_sales_refunds": 0.0,
                            # FBA 商品销售金额 [原字段 'fbaSaleAmount']
                            "fba_product_sales": 15269.22,
                            # FBA 商品销售退款金额 [原字段 'fbaSalesRefunds']
                            "fba_product_sales_refunds": -745.11,
                            # 商品销售总金额 [原字段 'totalSalesAmount']。 product_sales = fbm_product_sales + fba_product_sales。
                            "product_sales": 15269.22,
                            # FBA库存赔付/补偿金额 [原字段 'fbaInventoryCredit']
                            "fba_inventory_credits": 459.05,
                            # FBA库存赔付/补偿数量 [原字段 'fbaInventoryCreditQuantity']
                            "fba_inventory_credit_qty": 20,
                            # FBA清算收益金额 [原字段 'fbaLiquidationProceeds']
                            "fba_liquidation_proceeds": 0.0,
                            # FBA清算收益调整金额 [原字段 'fbaLiquidationProceedsAdjustments']
                            "fba_liquidation_proceeds_adj": 0.0,
                            # 向买家收取的配送运费金额 [原字段 'shippingCredits']
                            "shipping_credits": 287.33,
                            # 退还买家的配送运费金额 [原字段 'shippingCreditRefunds']
                            "shipping_credit_refunds": -16.69,
                            # 向买家收取的礼品包装费金额 [原字段 'giftWrapCredits']
                            "giftwrap_credits": 0.0,
                            # 退还买家的礼品包装费金额 [原字段 'giftWrapCreditRefunds']
                            "giftwrap_credit_refunds": 0.0,
                            # 卖家承担的促销折扣金额 [原字段 'promotionalRebates']
                            "promotional_rebates": -311.56,
                            # 退款时冲回的促销折扣金额 [原字段 'promotionalRebateRefunds']
                            "promotional_rebate_refunds": 21.19,
                            # 亚马逊 A-to-Z 保障索赔产生的调整金额 [原字段 'guaranteeClaims']
                            "a2z_guarantee_claims": 0.0,
                            # 买家支付拒付产生的调整金额
                            "chargebacks": 0.0,
                            # 亚马逊运费补偿金额 [原字段 'amazonShippingReimbursement']
                            "amazon_shipping_reimbursement": 0.0,
                            # 亚马逊 SAFE-T 索赔赔付金额 [原字段 'safeTReimbursement']
                            "safe_t_reimbursement": 0.0,
                            # 其他补偿/赔付金额 [原字段 'reimbursements']
                            "other_reimbursement": 0.0,
                            # 发放 Amazon Points 产生的积分费用金额（日本站） [原字段 'costOfPoIntegersGranted']
                            "points_granted": 0.0,
                            # 退还 Amazon Points 对应的积分费用返还金额（日本站） [原字段 'costOfPoIntegersReturned']
                            "points_returned": 0.0,
                            # 其他收入及调整金额，包含卖家奖励 [原字段 'others']
                            "misc_income": 0.0,
                            # NetCo 库存交换交易产生的调整金额 [原字段 'netcoTransaction']
                            "netco_transaction": 0.0,
                            # 已发放赔付款项的收回或冲回金额
                            "clawbacks": 0.0,
                            # 货到付款（COD）相关金额，按领星利润报表口径返回 [原字段 'cashOnDelivery']
                            "cash_on_delivery": 0.0,
                            # 混仓 VAT 收入金额 [原字段 'sharedComminglingVatIncome']
                            "commingling_vat_income": 0.0,
                            # 其他收入及相关调整的合计金额 [原字段 'otherInAmount']。 已有非零样本支持的构成项：giftwrap_credits、fba_liquidation_proceeds、fba_liquidation_proceeds_adj、a2z_guarantee_claims、points_granted、misc_income。按业务分类列入但缺少非零计入证据的候选项：amazon_shipping_reimbursement、safe_t_reimbursement、other_reimbursement、netco_transaction、clawbacks。cash_on_delivery 和 commingling_vat_income 是否计入尚不确定。上述六个已支持构成项不代表始终能单独核对全部合计，以接口返回值为准。
                            "other_income": 0.0,
                            # 销售及相关收入退款的合计金额 [原字段 'totalSalesRefunds']。 total_sales_refunds = fbm_product_sales_refunds + fba_product_sales_refunds + shipping_credit_refunds + giftwrap_credit_refunds + promotional_rebate_refunds + chargebacks + points_returned。
                            "total_sales_refunds": -740.61,
                            # 收入合计金额，用于毛利润计算 [原字段 'grossProfitIncome']。 total_income ≈ product_sales + fba_inventory_credits + shipping_credits + promotional_rebates + other_income + total_sales_refunds。
                            "total_income": 14963.43,
                            # FBA 与 FBM 订单的销售佣金合计，不含 FBA 履约费及销售佣金退款 [原字段 'platformFee']
                            "selling_fees": -2283.11,
                            # 亚马逊站内 FBA 订单的履约费用，不含亚马逊多渠道配送（MCF）履约费 [原字段 'fbaDeliveryFee']
                            "fba_fulfillment_fees": -2024.44,
                            # 亚马逊多渠道配送（MCF）的订单履约费用 [原字段 'mcFbaDeliveryFee']
                            "fba_mcf_fulfillment_fees": 0.0,
                            # 亚马逊多渠道配送（MCF）分摊费用金额 [原字段 'sharedMcFbaFulfillmentFees']
                            "fba_mcf_fulfillment_fees_alloc": 0.0,
                            # 亚马逊多渠道配送（MCF）优惠计划相关的分摊金额 [原字段 'sharedMcfPreferredFee']
                            "fba_mcf_preferred_fees_alloc": 0.0,
                            # FBA 买家退货按件处理费（分摊）[原字段 'sharedFbaCustomerReturnFee']
                            "fba_customer_return_processing_fees_alloc": 0.0,
                            # FBA 买家退货物流相关费用（分摊）[原字段 'sharedFbaTransactionCustomerReturnFee']
                            "fba_customer_return_logistics_fees_alloc": 0.0,
                            # 领星利润报表汇总的 FBA 履约及相关交易费用 [原字段 'totalFbaDeliveryFee']。 fba_transaction_fees ≈ fba_fulfillment_fees + fba_mcf_fulfillment_fees + fba_mcf_preferred_fees_alloc + fba_customer_return_processing_fees_alloc + fba_customer_return_logistics_fees_alloc。 按接口原符号相加，允许微小差额；fba_customer_return_processing_fees_alloc、fba_mcf_preferred_fees_alloc 为候选项，以接口原值为准。汇总支出时不要与组成项重复计入。
                            "fba_transaction_fees": -2024.44,
                            # 订单交易中归入“其他”的费用金额，不含单列的费用退款 [原字段 'otherTransactionFees']
                            "other_transaction_fees": 0.0,
                            # 亚马逊 FBA 月度库存仓储费，不含长期仓储费 [原字段 'fbaStorageFee']
                            "fba_storage_fees": -27.57,
                            # FBA 月度库存仓储费差异（分摊）[原字段 'sharedFbaStorageFee']
                            "fba_storage_fees_alloc": 0.09,
                            # FBA 月度库存仓储费的本月计提金额 [原字段 'fbaStorageFeeAccrual']
                            "fba_storage_fees_accr": 0.0,
                            # FBA 月度库存仓储费的上月冲销金额 [原字段 'fbaStorageFeeAccrualDifference']
                            "fba_storage_fees_accr_reversal": 0.0,
                            # FBA 长期库存仓储费 [原字段 'longTermStorageFee']
                            "fba_lt_storage_fees": -6.37,
                            # FBA 长期仓储费差异（分摊）[原字段 'sharedLongTermStorageFee']
                            "fba_lt_storage_fees_alloc": 0.06,
                            # FBA 长期仓储费的本月计提金额 [原字段 'longTermStorageFeeAccrual']
                            "fba_lt_storage_fees_accr": 0.0,
                            # FBA 长期仓储费的上月冲销金额 [原字段 'longTermStorageFeeAccrualDifference']
                            "fba_lt_storage_fees_accr_reversal": 0.0,
                            # FBA 仓储超量费（分摊）[原字段 'sharedFbaOverageFee']
                            "fba_overage_fees_alloc": 0.0,
                            # 库存续订费用（分摊）[原字段 'sharedStorageRenewalBilling']
                            "fba_storage_renewal_fees_alloc": 0.0,
                            # 仓储预留费用（分摊）[原字段 'sharedStorageReservationFee']
                            "fba_storage_reservation_fees_alloc": 0.0,
                            # FBA 库存销毁费（分摊）[原字段 'sharedFbaDisposalFee']
                            "fba_disposal_fees_alloc": 0.0,
                            # FBA 库存销毁数量 [原字段 'disposalQuantity']
                            "fba_disposal_qty": 0,
                            # FBA 库存移除费（分摊）[原字段 'sharedFbaRemovalFee']
                            "fba_removal_fees_alloc": -5.52,
                            # FBA 库存移除数量 [原字段 'removalQuantity']
                            "fba_removal_qty": 12,
                            # FBA 入仓手续费（分摊）[原字段 'sharedFbaInboundTransportationProgramFee']
                            "fba_inbound_transportation_program_fees_alloc": 0.0,
                            # FBA 入库缺陷费（分摊）[原字段 'sharedFbaInboundDefectFee']
                            "fba_inbound_defect_fees_alloc": -5.95,
                            # FBA 合作承运商入库运输费（分摊）[原字段 'sharedAmazonPartneredCarrierShipmentFee']
                            "fba_partnered_carrier_shipment_fees_alloc": -37.38,
                            # 亚马逊仓储和分拨（AWD）仓储费（分摊）[原字段 'sharedAwdStorageFee']
                            "awd_storage_fees_alloc": 0.0,
                            # 亚马逊仓储和分拨（AWD）处理费（分摊）[原字段 'sharedAwdProcessingFee']
                            "awd_processing_fees_alloc": 0.0,
                            # 亚马逊仓储和分拨（AWD）运输费（分摊）[原字段 'sharedAwdTransportationFee']
                            "awd_transportation_fees_alloc": 0.0,
                            # 卫星仓仓储费（分摊）[原字段 'sharedStarStorageFee']
                            "awd_satellite_storage_fees_alloc": 0.0,
                            # FBA 库存费用调整金额（分摊）[原字段 'sharedItemFeeAdjustment']
                            "fba_inventory_fees_adj_alloc": 0.0,
                            # FBA 其他仓储费用（分摊）[原字段 'sharedOtherFbaInventoryFees']
                            "fba_inventory_other_fees_alloc": 0.0,
                            # FBA 仓储及入库服务费用合计 [原字段 'totalStorageFee']。 fba_inventory_and_inbound_services_fees ≈ fba_storage_fees + fba_storage_fees_alloc + fba_storage_fees_accr + fba_storage_fees_accr_reversal + fba_lt_storage_fees + fba_lt_storage_fees_alloc + fba_lt_storage_fees_accr + fba_lt_storage_fees_accr_reversal + fba_overage_fees_alloc + fba_storage_renewal_fees_alloc + fba_storage_reservation_fees_alloc + fba_disposal_fees_alloc + fba_removal_fees_alloc + fba_inbound_transportation_program_fees_alloc + fba_inbound_defect_fees_alloc + fba_partnered_carrier_shipment_fees_alloc + awd_storage_fees_alloc + awd_processing_fees_alloc + awd_transportation_fees_alloc + awd_satellite_storage_fees_alloc + fba_inventory_fees_adj_alloc + fba_inventory_other_fees_alloc。 各子项按接口返回的正负号相加，可能与接口返回的小计略有差异，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "fba_inventory_and_inbound_services_fees": -82.64,
                            # FBA 商品贴标费用（分摊） [原字段 'sharedLabelingFee']
                            "fba_labeling_fees_alloc": 0.0,
                            # FBA 商品塑料袋包装费用（分摊） [原字段 'sharedPolybaggingFee']
                            "fba_polybagging_fees_alloc": 0.0,
                            # FBA 商品气泡膜包装费用（分摊） [原字段 'sharedBubblewrapFee']
                            "fba_bubblewrap_fees_alloc": 0.0,
                            # FBA 商品胶带处理费用（分摊） [原字段 'sharedTapingFee']
                            "fba_taping_fees_alloc": 0.0,
                            # 亚马逊全球物流（AGL）的国际入库物流相关费用（分摊） [原字段 'sharedAglInboundFee']
                            "agl_inbound_fees_alloc": 0.0,
                            # 亚马逊跨境承运伙伴方案（SEND）的国际入库物流相关费用（分摊） [原字段 'sharedFbaSendFee']
                            "send_inbound_fees_alloc": 0.0,
                            # FBA 国际入库物流相关费用小计（分摊）[原字段 'sharedFbaIntegerernationalInboundFee']。 fba_international_inbound_fees_alloc ≈ agl_inbound_fees_alloc + send_inbound_fees_alloc。 按接口原符号核对，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "fba_international_inbound_fees_alloc": 0.0,
                            # 领星利润报表归类为入库配置费的 FBA 入库服务费用（分摊） [原字段 'sharedFbaInboundConvenienceFee']
                            "fba_inbound_convenience_fees_alloc": -0.02,
                            # 亚马逊卖家销售计划订阅费（分摊） [原字段 'sharedSubscriptionFee']
                            "subscription_fees_alloc": -4.63,
                            # 亚马逊优惠券活动服务费，不含买家获得的优惠券折扣额（分摊） [原字段 'sharedCouponFee']
                            "coupon_fees_alloc": 0.0,
                            # 亚马逊活动费用，按领星利润报表的秒杀费口径分摊 [原字段 'sharedLdFee']
                            "deal_fees_alloc": -435.06,
                            # 亚马逊 Vine 计划费用（分摊） [原字段 'sharedVineFee']
                            "vine_fees_alloc": -18.98,
                            # 亚马逊早期评论人计划的历史费用（分摊） [原字段 'sharedEarlyReviewerProgramFee']
                            "early_reviewer_program_fees_alloc": 0.0,
                            # 推广与卖家订阅服务费用小计 [原字段 'promotionFee']。 promotion_and_subscription_fees ≈ subscription_fees_alloc + coupon_fees_alloc + deal_fees_alloc + vine_fees_alloc + early_reviewer_program_fees_alloc。 按接口原符号相加，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "promotion_and_subscription_fees": -458.67,
                            # 领星利润报表归类为其他服务费的金额（分摊） [原字段 'sharedOtherServiceFees']
                            "other_service_fees_alloc": 0.0,
                            # FBA 库存清算费用（分摊） [原字段 'sharedLiquidationsFees']
                            "fba_liquidation_fees_alloc": 0.0,
                            # 通过亚马逊购买运输标签的费用 [原字段 'shippingLabelPurchases']
                            "shipping_label_purchases": 0.0,
                            # 承运人对运输标签费用的调整金额，可为补扣或返还 [原字段 'sharedCarrierShippingLabelAdjustments']
                            "carrier_shipping_label_adj": 0.0,
                            # 因未提供准确箱内商品信息而产生的 FBA 人工处理费用（分摊） [原字段 'sharedManualProcessingFee']
                            "fba_manual_processing_fees_alloc": 0.0,
                            # 卖家自配送（MFN）邮资（分摊） [原字段 'sharedMfnPostageFee']
                            "mfn_postage_fees_alloc": 0.0,
                            # 领星归类为透明计划标签费的金额（分摊） [原字段 'sharedReceivablesDeductions']
                            "receivables_deductions_alloc": 0.0,
                            # Amazon Shipping 运费调整金额（分摊） [原字段 'sharedAmazonShippingChargeAdjustments']
                            "amazon_shipping_charge_adj_alloc": 0.0,
                            # 平台其他费用小计金额 [原字段 'totalPlatformOtherFee']。 以下为对账用近似关系，各项按接口原符号相加；人工处理费按领星对账指南列入，尚无非零样本验证。 platform_other_fees ≈ other_service_fees_alloc + fba_liquidation_fees_alloc + shipping_label_purchases + carrier_shipping_label_adj + fba_manual_processing_fees_alloc + mfn_postage_fees_alloc + receivables_deductions_alloc + amazon_shipping_charge_adj_alloc。 此关系仅供对账参考，不是精确等式或 SDK 计算逻辑，以接口返回的小计为准。
                            "platform_other_fees": 0.0,
                            # 商品推广（Sponsored Products，SP）广告费用 [原字段 'adsSpCost']
                            "ads_sp_cost": -630.57,
                            # 品牌推广（Sponsored Brands，SB）广告费用，按领星 SB 项归集 [原字段 'adsSbCost']
                            "ads_sb_cost": -258.91,
                            # 品牌推广视频（Sponsored Brands video，SBV）广告费用，按领星 SBV 项单列 [原字段 'adsSbvCost']
                            "ads_sbv_cost": 0.0,
                            # 展示型推广（Sponsored Display，SD）广告费用 [原字段 'adsSdCost']
                            "ads_sd_cost": -7.74,
                            # Amazon Live 广告费用（分摊） [原字段 'sharedAdsAlCost']
                            "ads_amazon_live_cost_alloc": 0.0,
                            # Amazon Creator Connections 创作者计划费用（分摊） [原字段 'sharedAdsCcCost']
                            "ads_creator_connections_cost_alloc": 0.0,
                            # 领星利润报表归类为 TV 广告的费用（分摊） [原字段 'sharedAdsSspaotCost']
                            "ads_sponsored_tv_cost_alloc": 0.0,
                            # 领星利润报表归类为零售商赞助广告的费用（分摊） [原字段 'sharedAdsSarCost']
                            "ads_retail_sponsored_cost_alloc": 0.0,
                            # 亚马逊结算实际扣款与广告报表金额之间的差异（分摊） [原字段 'sharedCostOfAdvertising']
                            "ads_cost_diff_alloc": 0.0,
                            # 广告费用小计，不含单列的广告退款 [原字段 'totalAdsCost']。 ads_cost ≈ ads_sp_cost + ads_sb_cost + ads_sbv_cost + ads_sd_cost + ads_amazon_live_cost_alloc + ads_creator_connections_cost_alloc + ads_sponsored_tv_cost_alloc + ads_retail_sponsored_cost_alloc + ads_cost_diff_alloc。 按接口原符号相加，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "ads_cost": -897.22,
                            # SP（商品推广）归因销售额 [原字段 'adsSpSales']
                            "ads_sp_sales": 1612.54,
                            # SB（品牌推广，不含单列的 SBV）归因销售额 [原字段 'sharedAdsSbSales']
                            "ads_sb_sales": 708.76,
                            # SBV（品牌推广视频）归因销售额 [原字段 'sharedAdsSbvSales']
                            "ads_sbv_sales": 209.94,
                            # SD（展示型推广）归因销售额 [原字段 'adsSdSales']
                            "ads_sd_sales": 0.0,
                            # 广告归因销售总额，按 SP、SB、SBV、SD 四项原符号相加核对 [原字段 'totalAdsSales']。ads_sales = ads_sp_sales + ads_sb_sales + ads_sbv_sales + ads_sd_sales
                            "ads_sales": 2531.24,
                            # SP（商品推广）归因销售件数 [原字段 'adsSpSalesQuantity']
                            "ads_sp_sales_qty": 50,
                            # SB（品牌推广，不含单列的 SBV）归因销售件数 [原字段 'sharedAdsSbSalesQuantity']
                            "ads_sb_sales_qty": 22,
                            # SBV（品牌推广视频）归因销售件数 [原字段 'sharedAdsSbvSalesQuantity']
                            "ads_sbv_sales_qty": 10,
                            # SD（展示型推广）归因销售件数 [原字段 'adsSdSalesQuantity']
                            "ads_sd_sales_qty": 0,
                            # 广告归因销售总件数，按 SP、SB、SBV、SD 四项相加，不是订单数 [原字段 'totalAdsSalesQuantity']。ads_sales_qty = ads_sp_sales_qty + ads_sb_sales_qty + ads_sbv_sales_qty + ads_sd_sales_qty
                            "ads_sales_qty": 82,
                            # 领星利润报表在平台支出下单列的调整金额，可为正数或负数
                            "adjustments": -59.25,
                            # 平台销售费用退款金额 [原字段 'sellingFeeRefunds']
                            "selling_fee_refunds": 112.07,
                            # FBA 发货费用退款金额 [原字段 'fbaTransactionFeeRefunds']
                            "fba_transaction_fee_refunds": 0.0,
                            # 亚马逊扣收的退款管理费，按接口原符号计入费用退款净额 [原字段 'refundAdministrationFees']
                            "refund_administration_fees": -22.42,
                            # 其他订单交易费用的退款金额 [原字段 'otherTransactionFeeRefunds']
                            "other_transaction_fee_refunds": 0.0,
                            # 广告费用退款金额 [原字段 'refundForAdvertiser']
                            "ads_cost_refunds": 0.0,
                            # 运输标签费用退款金额 [原字段 'shippingLabelRefunds']
                            "shipping_label_refunds": 0.0,
                            # 亚马逊积分相关费用的调整金额，不是积分数量或积分退回金额 [原字段 'pointsAdjusted']
                            "points_adjusted": 0.0,
                            # 领星利润报表的费用退款及相关调整净额。各项按接口原符号相加。 [原字段 'totalFeeRefunds']。 total_fee_refunds = selling_fee_refunds + fba_transaction_fee_refunds + refund_administration_fees + other_transaction_fee_refunds + ads_cost_refunds + shipping_label_refunds + points_adjusted。 以接口返回的小计为准，SDK 不重新计算。
                            "total_fee_refunds": 89.65,
                            # 领星记录的订单站外推广本金金额 [原字段 'customOrderFeePrincipal']
                            "custom_promotion_principal": 0.0,
                            # 领星记录的订单站外推广佣金金额 [原字段 'customOrderFeeCommission']
                            "custom_promotion_commission": 0.0,
                            # 领星记录的订单站外推广费用合计，按接口原符号汇总本金与佣金 [原字段 'customOrderFee']。 custom_promotion_fees = custom_promotion_principal + custom_promotion_commission。 以接口返回的小计为准，SDK 不重新计算。
                            "custom_promotion_fees": 0.0,
                            # 领星记录的其他自定义费用明细列表，不计入站外推广费用小计 [原字段 'otherFeeStr']
                            "custom_other_fees": [],
                            # 平台收入汇总金额，通常约等于 total_income 与 total_fee_refunds 之和 [原字段 'platformIncome']。 platform_income ≈ total_income + total_fee_refunds；总项可能受币种转换和利润配置口径影响，以接口返回值为准。
                            "platform_income": 15053.08,
                            # 平台支出汇总金额 [原字段 'platformExpense']。按下列十项的原符号相加核对（≈），以接口返回值为准。 platform_expenses ≈ selling_fees + fba_transaction_fees + other_transaction_fees + fba_inventory_and_inbound_services_fees + fba_international_inbound_fees_alloc + fba_inbound_convenience_fees_alloc + promotion_and_subscription_fees + platform_other_fees + ads_cost + adjustments
                            "platform_expenses": -5805.35,
                            # 商品售价对应的税额 [原字段 'taxCollectedProduct']
                            "product_tax_collected": 1100.71,
                            # 买家运费对应的税额 [原字段 'taxCollectedShipping']
                            "shipping_tax_collected": 0.74,
                            # 礼品包装费对应的税额 [原字段 'taxCollectedGiftWrap']
                            "giftwrap_tax_collected": 0.0,
                            # 商品或运费促销折扣对应的税额 [原字段 'taxCollectedDiscount']
                            "promotional_rebate_tax_collected": 0.0,
                            # 领星单列的 VAT/GST 金额，包括补计税和清算相关税额，不是全部 VAT/GST 的合计 [原字段 'taxCollected']
                            "vat_gst_tax_collected": 2.92,
                            # 印度综合商品及服务税（IGST）的源头征收税额 [原字段 'tcsIgstCollected']
                            "tcs_igst_collected": 0.0,
                            # 印度邦级商品及服务税（SGST）的源头征收税额 [原字段 'tcsSgstCollected']
                            "tcs_sgst_collected": 0.0,
                            # 印度中央商品及服务税（CGST）的源头征收税额 [原字段 'tcsCgstCollected']
                            "tcs_cgst_collected": 0.0,
                            # 销售税小计 [原字段 'totalSalesTax']。各项按接口原符号相加，以接口返回值为准。 sales_tax_collected = product_tax_collected + shipping_tax_collected + giftwrap_tax_collected + promotional_rebate_tax_collected + vat_gst_tax_collected + tcs_igst_collected + tcs_sgst_collected + tcs_cgst_collected
                            "sales_tax_collected": 1104.37,
                            # 亚马逊平台代扣的市场税金额，不计入销售税小计 [原字段 'salesTaxWithheld']
                            "sales_tax_withheld": -1104.37,
                            # 商品售价对应的税额退款 [原字段 'taxRefundedProduct']
                            "product_tax_refunded": -55.27,
                            # 买家运费对应的税额退款 [原字段 'taxRefundedShipping']
                            "shipping_tax_refunded": 0.0,
                            # 礼品包装费对应的税额退款 [原字段 'taxRefundedGiftWrap']
                            "giftwrap_tax_refunded": 0.0,
                            # 商品或运费促销折扣对应的税额退款 [原字段 'taxRefundedDiscount']
                            "promotional_rebate_tax_refunded": 0.0,
                            # 领星单列的 VAT/GST 退款金额，不是全部销售税退款的合计 [原字段 'taxRefunded']
                            "vat_gst_tax_refunded": -0.21,
                            # 印度综合商品及服务税（IGST）的源头征收税退回金额 [原字段 'tcsIgstRefunded']
                            "tcs_igst_refunded": 0.0,
                            # 印度邦级商品及服务税（SGST）的源头征收税退回金额 [原字段 'tcsSgstRefunded']
                            "tcs_sgst_refunded": 0.0,
                            # 印度中央商品及服务税（CGST）的源头征收税退回金额 [原字段 'tcsCgstRefunded']
                            "tcs_cgst_refunded": 0.0,
                            # 销售税退款小计 [原字段 'salesTaxRefund']。各项按接口原符号相加，以接口返回值为准。 sales_tax_refunded = product_tax_refunded + shipping_tax_refunded + giftwrap_tax_refunded + promotional_rebate_tax_refunded + vat_gst_tax_refunded + tcs_igst_refunded + tcs_sgst_refunded + tcs_cgst_refunded
                            "sales_tax_refunded": -55.48,
                            # 亚马逊平台代扣市场税的退回或冲回金额，不计入销售税退款小计 [原字段 'refundTaxWithheld']
                            "refund_tax_withheld": 56.23,
                            # FBA 库存互换交易中由卖家承担的增值税（VAT）金额 [原字段 'sharedComminglingVatExpenses']
                            "commingling_vat_expenses": 0.0,
                            # 印度电商平台按第 194-O 条对卖家款项代扣的所得税（TDS）相关净额 [原字段 'tdsSection194ONet']
                            "tds_section_194o_net": 0.0,
                            # 商品税调整金额（分摊） [原字段 'sharedTaxAdjustment']
                            "product_tax_adj_alloc": 0.0,
                            # 领星利润报表返回的税费金额，非 SDK 求和计算 [原字段 'grossProfitTax']
                            "gross_profit_tax": 0.0,
                            # 商品采购净成本金额，成本计入与冲回按原正负号合计 [原字段 'cgPriceTotal']
                            "purchase_cost": -8581.01,
                            # 采购成本明细金额的绝对值合计，不是采购净成本取绝对值；用于核对采购均价 [原字段 'cgPriceAbsTotal']
                            "purchase_abs_cost": 9193.57,
                            # 领星利润报表返回的每件商品采购均价 [原字段 'cgUnitPrice']
                            "purchase_unit_cost": 18.03,
                            # 采购成本占商品销售额的比例，约等于 abs(purchase_cost) / abs(product_sales)；商品销售额为 0 时返回 0 [原字段 'proportionOfCg']
                            "purchase_cost_ratio": 0.562,
                            # 领星返回的采购成本明细标记，不用于判断采购成本是否非零 [原字段 'hasCgPriceDetail']
                            "has_purchase_cost_detail": 1,
                            # 计入商品成本的头程物流金额 [原字段 'cgTransportCostsTotal']
                            "first_mile_cost": 0.0,
                            # 领星利润报表返回的每件商品头程均价 [原字段 'cgTransportUnitCosts']
                            "first_mile_unit_cost": 0.0,
                            # 头程成本占商品销售额的比例。候选核对公式：first_mile_cost_ratio ≈ abs(first_mile_cost) / abs(product_sales)，待非零样本验证 [原字段 'proportionOfCgTransport']
                            "first_mile_cost_ratio": 0.0,
                            # 领星返回的头程成本明细标记，不用于判断头程成本是否非零 [原字段 'hasCgTransportCostsDetail']
                            "has_first_mile_cost_detail": 1,
                            # 采购和头程之外、计入商品合计成本的其他成本金额 [原字段 'cgOtherCostsTotal']
                            "other_costs": 0.0,
                            # 领星利润报表返回的每件商品其他成本均价 [原字段 'cgOtherUnitCosts']
                            "other_unit_cost": 0.0,
                            # 其他成本占商品销售额的比例。候选核对公式：other_cost_ratio ≈ abs(other_costs) / abs(product_sales)，待非零样本验证 [原字段 'proportionOfCgOtherCosts']
                            "other_cost_ratio": 0.0,
                            # 领星返回的其他成本明细标记，不用于判断其他成本是否非零 [原字段 'hasCgOtherCostsDetail']
                            "has_other_cost_detail": 0,
                            # 商品合计成本，采购成本、头程成本和其他成本按原正负号相加 [原字段 'totalCost']。cost_of_goods = purchase_cost + first_mile_cost + other_costs
                            "cost_of_goods": -8581.01,
                            # 合计成本占商品销售额的比例。cost_of_goods_ratio ≈ abs(cost_of_goods) / abs(product_sales)。商品销售额为 0 时返回 0；按返回金额核对可能有精度差 [原字段 'proportionOfTotalCost']
                            "cost_of_goods_ratio": 0.562,
                            # FBA 商品销售数量，不含多渠道配送 [原字段 'fbaSalesQuantity']
                            "fba_product_sales_qty": 481,
                            # FBM 商品销售数量 [原字段 'fbmSalesQuantity']
                            "fbm_product_sales_qty": 0,
                            # 商品销售总数量 [原字段 'totalSalesQuantity']。 product_sales_qty = fba_product_sales_qty + fbm_product_sales_qty。
                            "product_sales_qty": 481,
                            # 亚马逊多渠道配送（MCF）的商品数量 [原字段 'mcFbaFulfillmentFeesQuantity']
                            "fba_mcf_fulfillment_qty": 0,
                            # FBA 补发或换货发出的商品数量，不含补换货退回量 [原字段 'reshipFbaProductSalesQuantity']
                            "fba_reshipment_qty": 11,
                            # FBM 补发或换货发出的商品数量，不含补换货退回量 [原字段 'reshipFbmProductSalesQuantity']
                            "fbm_reshipment_qty": 0,
                            # FBA 退货后重新入库且可售的商品数量 [原字段 'fbaReturnsSaleableQuantity']
                            "fba_returns_saleable_qty": 18,
                            # 领星利润报表返回的商品成本净数量（带正负号），非 SDK 计算。已发放记录可按以下公式核对 [原字段 'cgQuantity']。 cost_of_goods_qty = - fba_product_sales_qty - fbm_product_sales_qty - fba_mcf_fulfillment_qty - fba_reshipment_qty - fbm_reshipment_qty + fba_returns_saleable_qty
                            "cost_of_goods_qty": -474,
                            # 领星利润报表返回的商品成本数量绝对值合计，各项数量按绝对值相加，发出和退回不相互抵销，用作采购均价的数量分母 [原字段 'cgAbsQuantity']。已发放（Disbursed）记录按以下公式核对，结果精确相等；已推迟（Deferred）记录可能不相等，以接口返回值为准。cost_of_goods_abs_qty = fba_product_sales_qty + fbm_product_sales_qty + fba_mcf_fulfillment_qty + fba_reshipment_qty + fbm_reshipment_qty + fba_returns_saleable_qty。
                            "cost_of_goods_abs_qty": 510,
                            # 领星按报表配置计算的毛利润金额。可用平台收入、平台支出与合计成本按原符号相加核对，以接口返回值为准 [原字段 'grossProfit']。gross_profit ≈ platform_income + platform_expenses + cost_of_goods
                            "gross_profit": 666.72,
                            # 领星利润报表返回的毛利率。收入合计非零时，约等于毛利润除以收入合计的绝对值；以接口返回值为准 [原字段 'grossRate']。gross_profit_margin ≈ gross_profit / abs(total_income)
                            "gross_profit_margin": 0.0446,
                            # 领星利润报表返回的投资回报率。已发放按平台支出与合计成本的绝对值之和核对，已推迟按平台支出的绝对值核对；以接口返回值为准。已发放（Disbursed）：roi ≈ gross_profit / (abs(platform_expenses) + abs(cost_of_goods))；已推迟（Deferred）：roi ≈ gross_profit / abs(platform_expenses)
                            "roi": 0.0463,
                            # 按领星利润报表口径统计的 FBA 补发或换货退回商品件数。 [原字段 'reshipFbaProductSaleRefundsQuantity']
                            "fba_reshipment_returned_qty": 0,
                            # 按领星利润报表口径统计的 FBM 补发或换货退回商品件数。 [原字段 'reshipFbmProductSaleRefundsQuantity']
                            "fbm_reshipment_returned_qty": 0,
                            # FBA 与 FBM 补发或换货的发出件数和退回件数之和，不是净出库件数。 [原字段 'totalReshipQuantity']。 total_reshipment_qty = fba_reshipment_qty + fbm_reshipment_qty + fba_reshipment_returned_qty + fbm_reshipment_returned_qty
                            "total_reshipment_qty": 11,
                            # 商品退款件数，按领星利润报表口径统计。不是退款订单数，也不是 FBA 实物退货量。 [原字段 'refundsQuantity']
                            "total_refunds_qty": 24,
                            # 商品退款率，以小数表示，0.05 表示 5%。可用商品退款件数除以商品销量、多渠道销量与补（换）货合计件数之和近似核对，以接口返回值为准。 [原字段 'refundsRate']。 total_refunds_rate ≈ total_refunds_qty / (product_sales_qty + fba_mcf_fulfillment_qty + total_reshipment_qty)
                            "total_refunds_rate": 0.0488,
                            # 领星利润报表中归为不可售的 FBA 退货商品件数。 [原字段 'fbaReturnsUnsaleableQuantity']
                            "fba_returns_unsaleable_qty": 13,
                            # FBA 商品退货总件数，为可售与不可售退货件数之和，不是退款件数或退货订单数。 [原字段 'fbaReturnsQuantity']。 fba_returns_qty = fba_returns_saleable_qty + fba_returns_unsaleable_qty
                            "fba_returns_qty": 31,
                            # FBA 商品退货率，以小数表示，0.05 表示 5%。可用 FBA 退货件数除以商品销量与亚马逊多渠道配送（MCF）销量之和近似核对，以接口返回值为准。 [原字段 'fbaReturnsQuantityRate']。 fba_returns_rate ≈ fba_returns_qty / (product_sales_qty + fba_mcf_fulfillment_qty)
                            "fba_returns_rate": 0.0644,
                            # 本条利润报表记录的币种代码，例如 USD、EUR、JPY。
                            "currency_code": 'USD',
                            # 币种的显示符号或文本，例如 $、CA$、JP¥，不能用来唯一识别币种。 [原字段 'currencyIcon']
                            "currency_symbol": '$',
                            # 本条利润报表记录的交易状态码，如 Disbursed、Deferred；不是查询条件，也不表示银行到账状态。
                            "transaction_status": 'Disbursed',
                            # 交易状态的显示文字，如已发放、已推迟，以接口返回为准。
                            "transaction_status_desc": '已发放',
                            # 领星返回的延迟结算子状态码，已发放记录也可能有值。
                            "deferred_settlement_status": 'Disbursed',
                            # 延迟结算子状态的显示文字，可能为空字符串。
                            "deferred_settlement_status_desc": '',
                            # 领星返回的延迟结算相关金额，已发放记录也可能非零，不表示待发放余额。接口未返回此字段时默认为 0.0。
                            "deferred_settlement": 0.0,
                            # 领星利润报表返回的结算小计，不表示银行到账金额。接口未返回此字段时默认为 0.0。
                            "settlement_subtotal": 0.0,
                            # 领星返回的本地报表归属日期。合法完整日期保留原日期；原值仅有年月时，以该月第一天表示。不代表实际结算日，也不保证落在查询日期范围内。
                            "report_date_loc": '2026-10-01',
                            # 领星返回的本地报告时间；返回 null 时转为空字符串。
                            "report_time_loc": '',
                            # 领星返回的本地报告起始时间；返回 null 时转为空字符串，不用查询开始日期补齐。
                            "report_start_time_loc": '',
                            # 领星返回的本地报告结束时间；返回 null 时转为空字符串，不用查询结束日期补齐。
                            "report_end_time_loc": '',
                            # 领星返回的报表记录 ID，不是业务唯一键。
                            "id": '77207311447236838082653795538615929656636485570513643555739505365981082140794',
                            # 领星随该记录返回的单个店铺 ID；记录涉及多个店铺时，完整的店铺 ID 列表见 sids。
                            "sid": 10001,
                            # 该记录涉及的领星店铺 ID 列表。
                            "sids": [10001],
                            # 该记录涉及的店铺名称列表。
                            "seller_names": ['示例店铺'],
                            # 领星随该记录返回的国家代码。
                            "country_code": 'US',
                            # 该记录涉及的国家名称列表。
                            "countries": ['美国'],
                            # 该记录对应的亚马逊商品 ASIN。
                            "asin": 'A0AAA0AAAA',
                            # 领星返回的商品父 ASIN。
                            "parent_asin": 'A0AAA0AAAA',
                            # 领星返回的关联 ASIN 列表。
                            "asins": ['A0AAA0AAAA'],
                            # 该商品在领星关联的本地 SKU，不是亚马逊 MSKU。
                            "lsku": 'LOCAL0001',
                            # 领星本地商品名称，与亚马逊商品标题分开。
                            "product_name": '示例商品',
                            # 领星返回的商品型号。
                            "product_model": '示例',
                            # 领星本地商品分类名称。
                            "category_name": '',
                            # 领星本地商品品牌名称。
                            "brand_name": '品牌名称',
                            # 亚马逊商品标题。
                            "title": 'Example product',
                            # 亚马逊商品缩略图链接。
                            "thumbnail_url": 'https://example.test/image.jpg',
                            # 该商品的产品开发负责人姓名。
                            "developer_name": '白小白',
                            # 该商品的负责人姓名列表。
                            "operator_names": ['白小白'],
                            # 亚马逊 Listing 的标签 ID 列表。
                            "tag_ids": [10001],
                        },
                        ...
                    ],
                }
        """
        url = route.INCOME_STATEMENT_ASINS
        # 构建参数
        args = {
            "start_date": start_date,
            "end_date": end_date,
            "mids": mids,
            "sids": sids,
            "query_dimension": query_dimension,
            "transaction_status": transaction_status,
            "summarize": summarize,
            "currency_code": currency_code,
            "search_field": None if search_value is None else "asin",
            "search_value": search_value,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.IncomeStatementExt.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.IncomeStatementAsins.model_validate(data)

    async def IncomeStatementParentAsins(
        self,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        *,
        query_dimension: int | None = None,
        mids: int | list[int] | None = None,
        sids: int | list[int] | None = None,
        transaction_status: INCOME_STATEMENT_TRANSACTION_STATUS | None = None,
        summarize: int | None = None,
        currency_code: str | None = None,
        search_value: str | list[str] | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.IncomeStatementAsins:
        """查询损益报告-父ASIN维度。

        ## Docs
        领星接口文档: 财务.[查询利润报表-父ASIN](https://apidoc.lingxing.com/new/api-docs/Finance/bdParentASIN/)

        Args:
            start_date (str | datetime.date | datetime.datetime): 结算筛选开始日期，包含当日；日期时间仅取日期。
            end_date (str | datetime.date | datetime.datetime): 结算筛选结束日期，包含当日；不得早于开始日期。日维度两日期之差不得超过31天（可含32个日期），月维度须为同一月份，由服务端校验。
            query_dimension (int | None): 0 按日期范围，1 查询整月（日期转为年月）；None 省略，由服务端默认使用0。此参数不控制汇总，建议使用0或1。
            mids (int | list[int] | None): 领星站点 ID 或 ID 列表（Seller.mid），None 不筛选；与 sids 同传不保证交集筛选。
            sids (int | list[int] | None): 领星店铺 ID 或 ID 列表（Seller.sid），None 不筛选。
            transaction_status (str | None): Deferred 为未进入Transaction报告，Disbursed 为已进入Transaction报告，DisbursedAndPreSettled 为可回款及预结算，All 为全部；先去首尾空白，再将兼容名 DisbursedAndSettled 映射为 DisbursedAndPreSettled。None 省略，由服务端默认使用 Disbursed；未知值不保证正确筛选。
            summarize (int | None): 0 返回明细，1 按父 ASIN 汇总所选时间范围的数据；None 省略，由服务端默认使用0。与 query_dimension 独立，建议使用0或1，SDK不增加枚举限制。
            currency_code (str | None): 目标转换币种，经三位字符验证后转为大写；None 保持原币种。支持范围由服务端决定。传入 ZZZ 等服务端不支持的币种时，领星可能返回 HTTP 200、code=0 及非空记录，但部分金额为 null，导致 SDK 响应校验失败。
            search_value (str | list[str] | None): 父 ASIN 搜索值，可传单个字符串或字符串列表；逐项去除首尾空白，保留顺序和重复，逗号字符串不拆分；支持部分父 ASIN 搜索，不保证仅按完整父 ASIN 精确匹配。None 或空列表时不筛选。
            offset (int | None): 分页偏移量，None 省略，由服务端默认使用0；按整页定位，建议固定页长递增。记录顺序可能变化，跨页结果不保证无重复或遗漏。
            length (int | None): 分页长度，None 省略，由服务端默认使用15；服务端最大10000，0返回空页，不在SDK新增上限。

        Returns:
            finance.schema.IncomeStatementAsins: 损益报告的父 ASIN 维度结果。

        Examples:
            查询父ASIN利润报告并查看结果。

            .. code-block:: python

                result = await client.finance.IncomeStatementParentAsins(
                    "2026-10-01", "2026-10-31", mids=1, length=5
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # code
                    "code": 0,
                    # message
                    "message": 'success',
                    # errors
                    "errors": [],
                    # request_id
                    "request_id": '00000000-0000-4000-8000-000000000000',
                    # response_time
                    "response_time": '2026-11-19 00:00:00',
                    # response_count
                    "response_count": 5,
                    # total_count
                    "total_count": 3691,
                    # 损益报告的 父ASIN 维度记录列表，来自 data.records。
                    "data": [
                        {
                            # FBM 商品销售金额 [原字段 'fbmSaleAmount']
                            "fbm_product_sales": 0.0,
                            # FBM 商品销售退款金额 [原字段 'fbmSalesRefunds']
                            "fbm_product_sales_refunds": 0.0,
                            # FBA 商品销售金额 [原字段 'fbaSaleAmount']
                            "fba_product_sales": 89.67,
                            # FBA 商品销售退款金额 [原字段 'fbaSalesRefunds']
                            "fba_product_sales_refunds": 0.0,
                            # 商品销售总金额 [原字段 'totalSalesAmount']。 product_sales = fbm_product_sales + fba_product_sales。
                            "product_sales": 89.67,
                            # FBA库存赔付/补偿金额 [原字段 'fbaInventoryCredit']
                            "fba_inventory_credits": 0.0,
                            # FBA库存赔付/补偿数量 [原字段 'fbaInventoryCreditQuantity']
                            "fba_inventory_credit_qty": 0,
                            # FBA清算收益金额 [原字段 'fbaLiquidationProceeds']
                            "fba_liquidation_proceeds": 0.0,
                            # FBA清算收益调整金额 [原字段 'fbaLiquidationProceedsAdjustments']
                            "fba_liquidation_proceeds_adj": 0.0,
                            # 向买家收取的配送运费金额 [原字段 'shippingCredits']
                            "shipping_credits": 6.55,
                            # 退还买家的配送运费金额 [原字段 'shippingCreditRefunds']
                            "shipping_credit_refunds": 0.0,
                            # 向买家收取的礼品包装费金额 [原字段 'giftWrapCredits']
                            "giftwrap_credits": 0.0,
                            # 退还买家的礼品包装费金额 [原字段 'giftWrapCreditRefunds']
                            "giftwrap_credit_refunds": 0.0,
                            # 卖家承担的促销折扣金额 [原字段 'promotionalRebates']
                            "promotional_rebates": -6.55,
                            # 退款时冲回的促销折扣金额 [原字段 'promotionalRebateRefunds']
                            "promotional_rebate_refunds": 0.0,
                            # 亚马逊 A-to-Z 保障索赔产生的调整金额 [原字段 'guaranteeClaims']
                            "a2z_guarantee_claims": 0.0,
                            # 买家支付拒付产生的调整金额
                            "chargebacks": 0.0,
                            # 亚马逊运费补偿金额 [原字段 'amazonShippingReimbursement']
                            "amazon_shipping_reimbursement": 0.0,
                            # 亚马逊 SAFE-T 索赔赔付金额 [原字段 'safeTReimbursement']
                            "safe_t_reimbursement": 0.0,
                            # 其他补偿/赔付金额 [原字段 'reimbursements']
                            "other_reimbursement": 0.0,
                            # 发放 Amazon Points 产生的积分费用金额（日本站） [原字段 'costOfPoIntegersGranted']
                            "points_granted": 0.0,
                            # 退还 Amazon Points 对应的积分费用返还金额（日本站） [原字段 'costOfPoIntegersReturned']
                            "points_returned": 0.0,
                            # 其他收入及调整金额，包含卖家奖励 [原字段 'others']
                            "misc_income": 0.0,
                            # NetCo 库存交换交易产生的调整金额 [原字段 'netcoTransaction']
                            "netco_transaction": 0.0,
                            # 已发放赔付款项的收回或冲回金额
                            "clawbacks": 0.0,
                            # 货到付款（COD）相关金额，按领星利润报表口径返回 [原字段 'cashOnDelivery']
                            "cash_on_delivery": 0.0,
                            # 混仓 VAT 收入金额 [原字段 'sharedComminglingVatIncome']
                            "commingling_vat_income": 0.0,
                            # 其他收入及相关调整的合计金额 [原字段 'otherInAmount']。 已有非零样本支持的构成项：giftwrap_credits、fba_liquidation_proceeds、fba_liquidation_proceeds_adj、a2z_guarantee_claims、points_granted、misc_income。按业务分类列入但缺少非零计入证据的候选项：amazon_shipping_reimbursement、safe_t_reimbursement、other_reimbursement、netco_transaction、clawbacks。cash_on_delivery 和 commingling_vat_income 是否计入尚不确定。上述六个已支持构成项不代表始终能单独核对全部合计，以接口返回值为准。
                            "other_income": 0.0,
                            # 销售及相关收入退款的合计金额 [原字段 'totalSalesRefunds']。 total_sales_refunds = fbm_product_sales_refunds + fba_product_sales_refunds + shipping_credit_refunds + giftwrap_credit_refunds + promotional_rebate_refunds + chargebacks + points_returned。
                            "total_sales_refunds": 0.0,
                            # 收入合计金额，用于毛利润计算 [原字段 'grossProfitIncome']。 total_income ≈ product_sales + fba_inventory_credits + shipping_credits + promotional_rebates + other_income + total_sales_refunds。
                            "total_income": 89.67,
                            # FBA 与 FBM 订单的销售佣金合计，不含 FBA 履约费及销售佣金退款 [原字段 'platformFee']
                            "selling_fees": -13.44,
                            # 亚马逊站内 FBA 订单的履约费用，不含亚马逊多渠道配送（MCF）履约费 [原字段 'fbaDeliveryFee']
                            "fba_fulfillment_fees": -11.58,
                            # 亚马逊多渠道配送（MCF）的订单履约费用 [原字段 'mcFbaDeliveryFee']
                            "fba_mcf_fulfillment_fees": 0.0,
                            # 亚马逊多渠道配送（MCF）分摊费用金额 [原字段 'sharedMcFbaFulfillmentFees']
                            "fba_mcf_fulfillment_fees_alloc": 0.0,
                            # 亚马逊多渠道配送（MCF）优惠计划相关的分摊金额 [原字段 'sharedMcfPreferredFee']
                            "fba_mcf_preferred_fees_alloc": 0.0,
                            # FBA 买家退货按件处理费（分摊）[原字段 'sharedFbaCustomerReturnFee']
                            "fba_customer_return_processing_fees_alloc": 0.0,
                            # FBA 买家退货物流相关费用（分摊）[原字段 'sharedFbaTransactionCustomerReturnFee']
                            "fba_customer_return_logistics_fees_alloc": 0.0,
                            # 领星利润报表汇总的 FBA 履约及相关交易费用 [原字段 'totalFbaDeliveryFee']。 fba_transaction_fees ≈ fba_fulfillment_fees + fba_mcf_fulfillment_fees + fba_mcf_preferred_fees_alloc + fba_customer_return_processing_fees_alloc + fba_customer_return_logistics_fees_alloc。 按接口原符号相加，允许微小差额；fba_customer_return_processing_fees_alloc、fba_mcf_preferred_fees_alloc 为候选项，以接口原值为准。汇总支出时不要与组成项重复计入。
                            "fba_transaction_fees": -11.58,
                            # 订单交易中归入“其他”的费用金额，不含单列的费用退款 [原字段 'otherTransactionFees']
                            "other_transaction_fees": 0.0,
                            # 亚马逊 FBA 月度库存仓储费，不含长期仓储费 [原字段 'fbaStorageFee']
                            "fba_storage_fees": -0.06,
                            # FBA 月度库存仓储费差异（分摊）[原字段 'sharedFbaStorageFee']
                            "fba_storage_fees_alloc": 0.01,
                            # FBA 月度库存仓储费的本月计提金额 [原字段 'fbaStorageFeeAccrual']
                            "fba_storage_fees_accr": 0.0,
                            # FBA 月度库存仓储费的上月冲销金额 [原字段 'fbaStorageFeeAccrualDifference']
                            "fba_storage_fees_accr_reversal": 0.0,
                            # FBA 长期库存仓储费 [原字段 'longTermStorageFee']
                            "fba_lt_storage_fees": 0.0,
                            # FBA 长期仓储费差异（分摊）[原字段 'sharedLongTermStorageFee']
                            "fba_lt_storage_fees_alloc": 0.0,
                            # FBA 长期仓储费的本月计提金额 [原字段 'longTermStorageFeeAccrual']
                            "fba_lt_storage_fees_accr": 0.0,
                            # FBA 长期仓储费的上月冲销金额 [原字段 'longTermStorageFeeAccrualDifference']
                            "fba_lt_storage_fees_accr_reversal": 0.0,
                            # FBA 仓储超量费（分摊）[原字段 'sharedFbaOverageFee']
                            "fba_overage_fees_alloc": 0.0,
                            # 库存续订费用（分摊）[原字段 'sharedStorageRenewalBilling']
                            "fba_storage_renewal_fees_alloc": 0.0,
                            # 仓储预留费用（分摊）[原字段 'sharedStorageReservationFee']
                            "fba_storage_reservation_fees_alloc": 0.0,
                            # FBA 库存销毁费（分摊）[原字段 'sharedFbaDisposalFee']
                            "fba_disposal_fees_alloc": 0.0,
                            # FBA 库存销毁数量 [原字段 'disposalQuantity']
                            "fba_disposal_qty": 0,
                            # FBA 库存移除费（分摊）[原字段 'sharedFbaRemovalFee']
                            "fba_removal_fees_alloc": 0.0,
                            # FBA 库存移除数量 [原字段 'removalQuantity']
                            "fba_removal_qty": 0,
                            # FBA 入仓手续费（分摊）[原字段 'sharedFbaInboundTransportationProgramFee']
                            "fba_inbound_transportation_program_fees_alloc": 0.0,
                            # FBA 入库缺陷费（分摊）[原字段 'sharedFbaInboundDefectFee']
                            "fba_inbound_defect_fees_alloc": 0.0,
                            # FBA 合作承运商入库运输费（分摊）[原字段 'sharedAmazonPartneredCarrierShipmentFee']
                            "fba_partnered_carrier_shipment_fees_alloc": 0.0,
                            # 亚马逊仓储和分拨（AWD）仓储费（分摊）[原字段 'sharedAwdStorageFee']
                            "awd_storage_fees_alloc": 0.0,
                            # 亚马逊仓储和分拨（AWD）处理费（分摊）[原字段 'sharedAwdProcessingFee']
                            "awd_processing_fees_alloc": 0.0,
                            # 亚马逊仓储和分拨（AWD）运输费（分摊）[原字段 'sharedAwdTransportationFee']
                            "awd_transportation_fees_alloc": 0.0,
                            # 卫星仓仓储费（分摊）[原字段 'sharedStarStorageFee']
                            "awd_satellite_storage_fees_alloc": 0.0,
                            # FBA 库存费用调整金额（分摊）[原字段 'sharedItemFeeAdjustment']
                            "fba_inventory_fees_adj_alloc": 0.0,
                            # FBA 其他仓储费用（分摊）[原字段 'sharedOtherFbaInventoryFees']
                            "fba_inventory_other_fees_alloc": 0.0,
                            # FBA 仓储及入库服务费用合计 [原字段 'totalStorageFee']。 fba_inventory_and_inbound_services_fees ≈ fba_storage_fees + fba_storage_fees_alloc + fba_storage_fees_accr + fba_storage_fees_accr_reversal + fba_lt_storage_fees + fba_lt_storage_fees_alloc + fba_lt_storage_fees_accr + fba_lt_storage_fees_accr_reversal + fba_overage_fees_alloc + fba_storage_renewal_fees_alloc + fba_storage_reservation_fees_alloc + fba_disposal_fees_alloc + fba_removal_fees_alloc + fba_inbound_transportation_program_fees_alloc + fba_inbound_defect_fees_alloc + fba_partnered_carrier_shipment_fees_alloc + awd_storage_fees_alloc + awd_processing_fees_alloc + awd_transportation_fees_alloc + awd_satellite_storage_fees_alloc + fba_inventory_fees_adj_alloc + fba_inventory_other_fees_alloc。 各子项按接口返回的正负号相加，可能与接口返回的小计略有差异，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "fba_inventory_and_inbound_services_fees": -0.05,
                            # FBA 商品贴标费用（分摊） [原字段 'sharedLabelingFee']
                            "fba_labeling_fees_alloc": 0.0,
                            # FBA 商品塑料袋包装费用（分摊） [原字段 'sharedPolybaggingFee']
                            "fba_polybagging_fees_alloc": 0.0,
                            # FBA 商品气泡膜包装费用（分摊） [原字段 'sharedBubblewrapFee']
                            "fba_bubblewrap_fees_alloc": 0.0,
                            # FBA 商品胶带处理费用（分摊） [原字段 'sharedTapingFee']
                            "fba_taping_fees_alloc": 0.0,
                            # 亚马逊全球物流（AGL）的国际入库物流相关费用（分摊） [原字段 'sharedAglInboundFee']
                            "agl_inbound_fees_alloc": 0.0,
                            # 亚马逊跨境承运伙伴方案（SEND）的国际入库物流相关费用（分摊） [原字段 'sharedFbaSendFee']
                            "send_inbound_fees_alloc": 0.0,
                            # FBA 国际入库物流相关费用小计（分摊）[原字段 'sharedFbaIntegerernationalInboundFee']。 fba_international_inbound_fees_alloc ≈ agl_inbound_fees_alloc + send_inbound_fees_alloc。 按接口原符号核对，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "fba_international_inbound_fees_alloc": 0.0,
                            # 领星利润报表归类为入库配置费的 FBA 入库服务费用（分摊） [原字段 'sharedFbaInboundConvenienceFee']
                            "fba_inbound_convenience_fees_alloc": 0.0,
                            # 亚马逊卖家销售计划订阅费（分摊） [原字段 'sharedSubscriptionFee']
                            "subscription_fees_alloc": 0.0,
                            # 亚马逊优惠券活动服务费，不含买家获得的优惠券折扣额（分摊） [原字段 'sharedCouponFee']
                            "coupon_fees_alloc": 0.0,
                            # 亚马逊活动费用，按领星利润报表的秒杀费口径分摊 [原字段 'sharedLdFee']
                            "deal_fees_alloc": 0.0,
                            # 亚马逊 Vine 计划费用（分摊） [原字段 'sharedVineFee']
                            "vine_fees_alloc": 0.0,
                            # 亚马逊早期评论人计划的历史费用（分摊） [原字段 'sharedEarlyReviewerProgramFee']
                            "early_reviewer_program_fees_alloc": 0.0,
                            # 推广与卖家订阅服务费用小计 [原字段 'promotionFee']。 promotion_and_subscription_fees ≈ subscription_fees_alloc + coupon_fees_alloc + deal_fees_alloc + vine_fees_alloc + early_reviewer_program_fees_alloc。 按接口原符号相加，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "promotion_and_subscription_fees": 0.0,
                            # 领星利润报表归类为其他服务费的金额（分摊） [原字段 'sharedOtherServiceFees']
                            "other_service_fees_alloc": 0.0,
                            # FBA 库存清算费用（分摊） [原字段 'sharedLiquidationsFees']
                            "fba_liquidation_fees_alloc": 0.0,
                            # 通过亚马逊购买运输标签的费用 [原字段 'shippingLabelPurchases']
                            "shipping_label_purchases": 0.0,
                            # 承运人对运输标签费用的调整金额，可为补扣或返还 [原字段 'sharedCarrierShippingLabelAdjustments']
                            "carrier_shipping_label_adj": 0.0,
                            # 因未提供准确箱内商品信息而产生的 FBA 人工处理费用（分摊） [原字段 'sharedManualProcessingFee']
                            "fba_manual_processing_fees_alloc": 0.0,
                            # 卖家自配送（MFN）邮资（分摊） [原字段 'sharedMfnPostageFee']
                            "mfn_postage_fees_alloc": 0.0,
                            # 领星归类为透明计划标签费的金额（分摊） [原字段 'sharedReceivablesDeductions']
                            "receivables_deductions_alloc": 0.0,
                            # Amazon Shipping 运费调整金额（分摊） [原字段 'sharedAmazonShippingChargeAdjustments']
                            "amazon_shipping_charge_adj_alloc": 0.0,
                            # 平台其他费用小计金额 [原字段 'totalPlatformOtherFee']。 以下为对账用近似关系，各项按接口原符号相加；人工处理费按领星对账指南列入，尚无非零样本验证。 platform_other_fees ≈ other_service_fees_alloc + fba_liquidation_fees_alloc + shipping_label_purchases + carrier_shipping_label_adj + fba_manual_processing_fees_alloc + mfn_postage_fees_alloc + receivables_deductions_alloc + amazon_shipping_charge_adj_alloc。 此关系仅供对账参考，不是精确等式或 SDK 计算逻辑，以接口返回的小计为准。
                            "platform_other_fees": 0.0,
                            # 商品推广（Sponsored Products，SP）广告费用 [原字段 'adsSpCost']
                            "ads_sp_cost": -5.12,
                            # 品牌推广（Sponsored Brands，SB）广告费用，按领星 SB 项归集 [原字段 'adsSbCost']
                            "ads_sb_cost": -0.03,
                            # 品牌推广视频（Sponsored Brands video，SBV）广告费用，按领星 SBV 项单列 [原字段 'adsSbvCost']
                            "ads_sbv_cost": 0.0,
                            # 展示型推广（Sponsored Display，SD）广告费用 [原字段 'adsSdCost']
                            "ads_sd_cost": -0.2,
                            # Amazon Live 广告费用（分摊） [原字段 'sharedAdsAlCost']
                            "ads_amazon_live_cost_alloc": 0.0,
                            # Amazon Creator Connections 创作者计划费用（分摊） [原字段 'sharedAdsCcCost']
                            "ads_creator_connections_cost_alloc": 0.0,
                            # 领星利润报表归类为 TV 广告的费用（分摊） [原字段 'sharedAdsSspaotCost']
                            "ads_sponsored_tv_cost_alloc": 0.0,
                            # 领星利润报表归类为零售商赞助广告的费用（分摊） [原字段 'sharedAdsSarCost']
                            "ads_retail_sponsored_cost_alloc": 0.0,
                            # 亚马逊结算实际扣款与广告报表金额之间的差异（分摊） [原字段 'sharedCostOfAdvertising']
                            "ads_cost_diff_alloc": -0.45,
                            # 广告费用小计，不含单列的广告退款 [原字段 'totalAdsCost']。 ads_cost ≈ ads_sp_cost + ads_sb_cost + ads_sbv_cost + ads_sd_cost + ads_amazon_live_cost_alloc + ads_creator_connections_cost_alloc + ads_sponsored_tv_cost_alloc + ads_retail_sponsored_cost_alloc + ads_cost_diff_alloc。 按接口原符号相加，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "ads_cost": -5.8,
                            # SP（商品推广）归因销售额 [原字段 'adsSpSales']
                            "ads_sp_sales": 0.0,
                            # SB（品牌推广，不含单列的 SBV）归因销售额 [原字段 'sharedAdsSbSales']
                            "ads_sb_sales": 0.0,
                            # SBV（品牌推广视频）归因销售额 [原字段 'sharedAdsSbvSales']
                            "ads_sbv_sales": 0.0,
                            # SD（展示型推广）归因销售额 [原字段 'adsSdSales']
                            "ads_sd_sales": 0.0,
                            # 广告归因销售总额，按 SP、SB、SBV、SD 四项原符号相加核对 [原字段 'totalAdsSales']。ads_sales = ads_sp_sales + ads_sb_sales + ads_sbv_sales + ads_sd_sales
                            "ads_sales": 0.0,
                            # SP（商品推广）归因销售件数 [原字段 'adsSpSalesQuantity']
                            "ads_sp_sales_qty": 0,
                            # SB（品牌推广，不含单列的 SBV）归因销售件数 [原字段 'sharedAdsSbSalesQuantity']
                            "ads_sb_sales_qty": 0,
                            # SBV（品牌推广视频）归因销售件数 [原字段 'sharedAdsSbvSalesQuantity']
                            "ads_sbv_sales_qty": 0,
                            # SD（展示型推广）归因销售件数 [原字段 'adsSdSalesQuantity']
                            "ads_sd_sales_qty": 0,
                            # 广告归因销售总件数，按 SP、SB、SBV、SD 四项相加，不是订单数 [原字段 'totalAdsSalesQuantity']。ads_sales_qty = ads_sp_sales_qty + ads_sb_sales_qty + ads_sbv_sales_qty + ads_sd_sales_qty
                            "ads_sales_qty": 0,
                            # 领星利润报表在平台支出下单列的调整金额，可为正数或负数
                            "adjustments": 0.0,
                            # 平台销售费用退款金额 [原字段 'sellingFeeRefunds']
                            "selling_fee_refunds": 0.0,
                            # FBA 发货费用退款金额 [原字段 'fbaTransactionFeeRefunds']
                            "fba_transaction_fee_refunds": 0.0,
                            # 亚马逊扣收的退款管理费，按接口原符号计入费用退款净额 [原字段 'refundAdministrationFees']
                            "refund_administration_fees": 0.0,
                            # 其他订单交易费用的退款金额 [原字段 'otherTransactionFeeRefunds']
                            "other_transaction_fee_refunds": 0.0,
                            # 广告费用退款金额 [原字段 'refundForAdvertiser']
                            "ads_cost_refunds": 0.0,
                            # 运输标签费用退款金额 [原字段 'shippingLabelRefunds']
                            "shipping_label_refunds": 0.0,
                            # 亚马逊积分相关费用的调整金额，不是积分数量或积分退回金额 [原字段 'pointsAdjusted']
                            "points_adjusted": 0.0,
                            # 领星利润报表的费用退款及相关调整净额。各项按接口原符号相加。 [原字段 'totalFeeRefunds']。 total_fee_refunds = selling_fee_refunds + fba_transaction_fee_refunds + refund_administration_fees + other_transaction_fee_refunds + ads_cost_refunds + shipping_label_refunds + points_adjusted。 以接口返回的小计为准，SDK 不重新计算。
                            "total_fee_refunds": 0.0,
                            # 领星记录的订单站外推广本金金额 [原字段 'customOrderFeePrincipal']
                            "custom_promotion_principal": 0.0,
                            # 领星记录的订单站外推广佣金金额 [原字段 'customOrderFeeCommission']
                            "custom_promotion_commission": 0.0,
                            # 领星记录的订单站外推广费用合计，按接口原符号汇总本金与佣金 [原字段 'customOrderFee']。 custom_promotion_fees = custom_promotion_principal + custom_promotion_commission。 以接口返回的小计为准，SDK 不重新计算。
                            "custom_promotion_fees": 0.0,
                            # 领星记录的其他自定义费用明细列表，不计入站外推广费用小计 [原字段 'otherFeeStr']
                            "custom_other_fees": [],
                            # 平台收入汇总金额，通常约等于 total_income 与 total_fee_refunds 之和 [原字段 'platformIncome']。 platform_income ≈ total_income + total_fee_refunds；总项可能受币种转换和利润配置口径影响，以接口返回值为准。
                            "platform_income": 89.67,
                            # 平台支出汇总金额 [原字段 'platformExpense']。按下列十项的原符号相加核对（≈），以接口返回值为准。 platform_expenses ≈ selling_fees + fba_transaction_fees + other_transaction_fees + fba_inventory_and_inbound_services_fees + fba_international_inbound_fees_alloc + fba_inbound_convenience_fees_alloc + promotion_and_subscription_fees + platform_other_fees + ads_cost + adjustments
                            "platform_expenses": -30.87,
                            # 商品售价对应的税额 [原字段 'taxCollectedProduct']
                            "product_tax_collected": 5.9,
                            # 买家运费对应的税额 [原字段 'taxCollectedShipping']
                            "shipping_tax_collected": 0.0,
                            # 礼品包装费对应的税额 [原字段 'taxCollectedGiftWrap']
                            "giftwrap_tax_collected": 0.0,
                            # 商品或运费促销折扣对应的税额 [原字段 'taxCollectedDiscount']
                            "promotional_rebate_tax_collected": 0.0,
                            # 领星单列的 VAT/GST 金额，包括补计税和清算相关税额，不是全部 VAT/GST 的合计 [原字段 'taxCollected']
                            "vat_gst_tax_collected": 0.0,
                            # 印度综合商品及服务税（IGST）的源头征收税额 [原字段 'tcsIgstCollected']
                            "tcs_igst_collected": 0.0,
                            # 印度邦级商品及服务税（SGST）的源头征收税额 [原字段 'tcsSgstCollected']
                            "tcs_sgst_collected": 0.0,
                            # 印度中央商品及服务税（CGST）的源头征收税额 [原字段 'tcsCgstCollected']
                            "tcs_cgst_collected": 0.0,
                            # 销售税小计 [原字段 'totalSalesTax']。各项按接口原符号相加，以接口返回值为准。 sales_tax_collected = product_tax_collected + shipping_tax_collected + giftwrap_tax_collected + promotional_rebate_tax_collected + vat_gst_tax_collected + tcs_igst_collected + tcs_sgst_collected + tcs_cgst_collected
                            "sales_tax_collected": 5.9,
                            # 亚马逊平台代扣的市场税金额，不计入销售税小计 [原字段 'salesTaxWithheld']
                            "sales_tax_withheld": -5.9,
                            # 商品售价对应的税额退款 [原字段 'taxRefundedProduct']
                            "product_tax_refunded": 0.0,
                            # 买家运费对应的税额退款 [原字段 'taxRefundedShipping']
                            "shipping_tax_refunded": 0.0,
                            # 礼品包装费对应的税额退款 [原字段 'taxRefundedGiftWrap']
                            "giftwrap_tax_refunded": 0.0,
                            # 商品或运费促销折扣对应的税额退款 [原字段 'taxRefundedDiscount']
                            "promotional_rebate_tax_refunded": 0.0,
                            # 领星单列的 VAT/GST 退款金额，不是全部销售税退款的合计 [原字段 'taxRefunded']
                            "vat_gst_tax_refunded": 0.0,
                            # 印度综合商品及服务税（IGST）的源头征收税退回金额 [原字段 'tcsIgstRefunded']
                            "tcs_igst_refunded": 0.0,
                            # 印度邦级商品及服务税（SGST）的源头征收税退回金额 [原字段 'tcsSgstRefunded']
                            "tcs_sgst_refunded": 0.0,
                            # 印度中央商品及服务税（CGST）的源头征收税退回金额 [原字段 'tcsCgstRefunded']
                            "tcs_cgst_refunded": 0.0,
                            # 销售税退款小计 [原字段 'salesTaxRefund']。各项按接口原符号相加，以接口返回值为准。 sales_tax_refunded = product_tax_refunded + shipping_tax_refunded + giftwrap_tax_refunded + promotional_rebate_tax_refunded + vat_gst_tax_refunded + tcs_igst_refunded + tcs_sgst_refunded + tcs_cgst_refunded
                            "sales_tax_refunded": 0.0,
                            # 亚马逊平台代扣市场税的退回或冲回金额，不计入销售税退款小计 [原字段 'refundTaxWithheld']
                            "refund_tax_withheld": 0.0,
                            # FBA 库存互换交易中由卖家承担的增值税（VAT）金额 [原字段 'sharedComminglingVatExpenses']
                            "commingling_vat_expenses": 0.0,
                            # 印度电商平台按第 194-O 条对卖家款项代扣的所得税（TDS）相关净额 [原字段 'tdsSection194ONet']
                            "tds_section_194o_net": 0.0,
                            # 商品税调整金额（分摊） [原字段 'sharedTaxAdjustment']
                            "product_tax_adj_alloc": 0.0,
                            # 领星利润报表返回的税费金额，非 SDK 求和计算 [原字段 'grossProfitTax']
                            "gross_profit_tax": 0.0,
                            # 商品采购净成本金额，成本计入与冲回按原正负号合计 [原字段 'cgPriceTotal']
                            "purchase_cost": -47.02,
                            # 采购成本明细金额的绝对值合计，不是采购净成本取绝对值；用于核对采购均价 [原字段 'cgPriceAbsTotal']
                            "purchase_abs_cost": 47.02,
                            # 领星利润报表返回的每件商品采购均价 [原字段 'cgUnitPrice']
                            "purchase_unit_cost": 15.67,
                            # 采购成本占商品销售额的比例，约等于 abs(purchase_cost) / abs(product_sales)；商品销售额为 0 时返回 0 [原字段 'proportionOfCg']
                            "purchase_cost_ratio": 0.5244,
                            # 领星返回的采购成本明细标记，不用于判断采购成本是否非零 [原字段 'hasCgPriceDetail']
                            "has_purchase_cost_detail": 1,
                            # 计入商品成本的头程物流金额 [原字段 'cgTransportCostsTotal']
                            "first_mile_cost": 0.0,
                            # 领星利润报表返回的每件商品头程均价 [原字段 'cgTransportUnitCosts']
                            "first_mile_unit_cost": 0.0,
                            # 头程成本占商品销售额的比例。候选核对公式：first_mile_cost_ratio ≈ abs(first_mile_cost) / abs(product_sales)，待非零样本验证 [原字段 'proportionOfCgTransport']
                            "first_mile_cost_ratio": 0.0,
                            # 领星返回的头程成本明细标记，不用于判断头程成本是否非零 [原字段 'hasCgTransportCostsDetail']
                            "has_first_mile_cost_detail": 1,
                            # 采购和头程之外、计入商品合计成本的其他成本金额 [原字段 'cgOtherCostsTotal']
                            "other_costs": 0.0,
                            # 领星利润报表返回的每件商品其他成本均价 [原字段 'cgOtherUnitCosts']
                            "other_unit_cost": 0.0,
                            # 其他成本占商品销售额的比例。候选核对公式：other_cost_ratio ≈ abs(other_costs) / abs(product_sales)，待非零样本验证 [原字段 'proportionOfCgOtherCosts']
                            "other_cost_ratio": 0.0,
                            # 领星返回的其他成本明细标记，不用于判断其他成本是否非零 [原字段 'hasCgOtherCostsDetail']
                            "has_other_cost_detail": 0,
                            # 商品合计成本，采购成本、头程成本和其他成本按原正负号相加 [原字段 'totalCost']。cost_of_goods = purchase_cost + first_mile_cost + other_costs
                            "cost_of_goods": -47.02,
                            # 合计成本占商品销售额的比例。cost_of_goods_ratio ≈ abs(cost_of_goods) / abs(product_sales)。商品销售额为 0 时返回 0；按返回金额核对可能有精度差 [原字段 'proportionOfTotalCost']
                            "cost_of_goods_ratio": 0.5244,
                            # FBA 商品销售数量，不含多渠道配送 [原字段 'fbaSalesQuantity']
                            "fba_product_sales_qty": 3,
                            # FBM 商品销售数量 [原字段 'fbmSalesQuantity']
                            "fbm_product_sales_qty": 0,
                            # 商品销售总数量 [原字段 'totalSalesQuantity']。 product_sales_qty = fba_product_sales_qty + fbm_product_sales_qty。
                            "product_sales_qty": 3,
                            # 亚马逊多渠道配送（MCF）的商品数量 [原字段 'mcFbaFulfillmentFeesQuantity']
                            "fba_mcf_fulfillment_qty": 0,
                            # FBA 补发或换货发出的商品数量，不含补换货退回量 [原字段 'reshipFbaProductSalesQuantity']
                            "fba_reshipment_qty": 0,
                            # FBM 补发或换货发出的商品数量，不含补换货退回量 [原字段 'reshipFbmProductSalesQuantity']
                            "fbm_reshipment_qty": 0,
                            # FBA 退货后重新入库且可售的商品数量 [原字段 'fbaReturnsSaleableQuantity']
                            "fba_returns_saleable_qty": 0,
                            # 领星利润报表返回的商品成本净数量（带正负号），非 SDK 计算。已发放记录可按以下公式核对 [原字段 'cgQuantity']。 cost_of_goods_qty = - fba_product_sales_qty - fbm_product_sales_qty - fba_mcf_fulfillment_qty - fba_reshipment_qty - fbm_reshipment_qty + fba_returns_saleable_qty
                            "cost_of_goods_qty": -3,
                            # 领星利润报表返回的商品成本数量绝对值合计，各项数量按绝对值相加，发出和退回不相互抵销，用作采购均价的数量分母 [原字段 'cgAbsQuantity']。已发放（Disbursed）记录按以下公式核对，结果精确相等；已推迟（Deferred）记录可能不相等，以接口返回值为准。cost_of_goods_abs_qty = fba_product_sales_qty + fbm_product_sales_qty + fba_mcf_fulfillment_qty + fba_reshipment_qty + fbm_reshipment_qty + fba_returns_saleable_qty。
                            "cost_of_goods_abs_qty": 3,
                            # 领星按报表配置计算的毛利润金额。可用平台收入、平台支出与合计成本按原符号相加核对，以接口返回值为准 [原字段 'grossProfit']。gross_profit ≈ platform_income + platform_expenses + cost_of_goods
                            "gross_profit": 11.78,
                            # 领星利润报表返回的毛利率。收入合计非零时，约等于毛利润除以收入合计的绝对值；以接口返回值为准 [原字段 'grossRate']。gross_profit_margin ≈ gross_profit / abs(total_income)
                            "gross_profit_margin": 0.1313,
                            # 领星利润报表返回的投资回报率。已发放按平台支出与合计成本的绝对值之和核对，已推迟按平台支出的绝对值核对；以接口返回值为准。已发放（Disbursed）：roi ≈ gross_profit / (abs(platform_expenses) + abs(cost_of_goods))；已推迟（Deferred）：roi ≈ gross_profit / abs(platform_expenses)
                            "roi": 0.1512,
                            # 按领星利润报表口径统计的 FBA 补发或换货退回商品件数。 [原字段 'reshipFbaProductSaleRefundsQuantity']
                            "fba_reshipment_returned_qty": 0,
                            # 按领星利润报表口径统计的 FBM 补发或换货退回商品件数。 [原字段 'reshipFbmProductSaleRefundsQuantity']
                            "fbm_reshipment_returned_qty": 0,
                            # FBA 与 FBM 补发或换货的发出件数和退回件数之和，不是净出库件数。 [原字段 'totalReshipQuantity']。 total_reshipment_qty = fba_reshipment_qty + fbm_reshipment_qty + fba_reshipment_returned_qty + fbm_reshipment_returned_qty
                            "total_reshipment_qty": 0,
                            # 商品退款件数，按领星利润报表口径统计。不是退款订单数，也不是 FBA 实物退货量。 [原字段 'refundsQuantity']
                            "total_refunds_qty": 0,
                            # 商品退款率，以小数表示，0.05 表示 5%。可用商品退款件数除以商品销量、多渠道销量与补（换）货合计件数之和近似核对，以接口返回值为准。 [原字段 'refundsRate']。 total_refunds_rate ≈ total_refunds_qty / (product_sales_qty + fba_mcf_fulfillment_qty + total_reshipment_qty)
                            "total_refunds_rate": 0.0,
                            # 领星利润报表中归为不可售的 FBA 退货商品件数。 [原字段 'fbaReturnsUnsaleableQuantity']
                            "fba_returns_unsaleable_qty": 0,
                            # FBA 商品退货总件数，为可售与不可售退货件数之和，不是退款件数或退货订单数。 [原字段 'fbaReturnsQuantity']。 fba_returns_qty = fba_returns_saleable_qty + fba_returns_unsaleable_qty
                            "fba_returns_qty": 0,
                            # FBA 商品退货率，以小数表示，0.05 表示 5%。可用 FBA 退货件数除以商品销量与亚马逊多渠道配送（MCF）销量之和近似核对，以接口返回值为准。 [原字段 'fbaReturnsQuantityRate']。 fba_returns_rate ≈ fba_returns_qty / (product_sales_qty + fba_mcf_fulfillment_qty)
                            "fba_returns_rate": 0.0,
                            # 本条利润报表记录的币种代码，例如 USD、EUR、JPY。
                            "currency_code": 'USD',
                            # 币种的显示符号或文本，例如 $、CA$、JP¥，不能用来唯一识别币种。 [原字段 'currencyIcon']
                            "currency_symbol": '$',
                            # 本条利润报表记录的交易状态码，如 Disbursed、Deferred；不是查询条件，也不表示银行到账状态。
                            "transaction_status": 'Disbursed',
                            # 交易状态的显示文字，如已发放、已推迟，以接口返回为准。
                            "transaction_status_desc": '已发放',
                            # 领星返回的延迟结算子状态码，已发放记录也可能有值。
                            "deferred_settlement_status": 'Disbursed',
                            # 延迟结算子状态的显示文字，可能为空字符串。
                            "deferred_settlement_status_desc": '',
                            # 领星返回的延迟结算相关金额，已发放记录也可能非零，不表示待发放余额。接口未返回此字段时默认为 0.0。
                            "deferred_settlement": 0.0,
                            # 领星利润报表返回的结算小计，不表示银行到账金额。接口未返回此字段时默认为 0.0。
                            "settlement_subtotal": 0.0,
                            # 领星返回的本地报表归属日期。合法完整日期保留原日期；原值仅有年月时，以该月第一天表示。不代表实际结算日，也不保证落在查询日期范围内。
                            "report_date_loc": '2026-10-01',
                            # 领星返回的本地报告时间；返回 null 时转为空字符串。
                            "report_time_loc": '',
                            # 领星返回的本地报告起始时间；返回 null 时转为空字符串，不用查询开始日期补齐。
                            "report_start_time_loc": '',
                            # 领星返回的本地报告结束时间；返回 null 时转为空字符串，不用查询结束日期补齐。
                            "report_end_time_loc": '',
                            # 领星返回的报表记录 ID，不是业务唯一键。
                            "id": '91172863095470062587209891875366793091376796707906969421006142509460396185445',
                            # 领星随该记录返回的单个店铺 ID；记录涉及多个店铺时，完整的店铺 ID 列表见 sids。
                            "sid": 10001,
                            # 该记录涉及的领星店铺 ID 列表。
                            "sids": [10001],
                            # 该记录涉及的店铺名称列表。
                            "seller_names": ['示例店铺'],
                            # 领星随该记录返回的国家代码。
                            "country_code": 'US',
                            # 该记录涉及的国家名称列表。
                            "countries": ['美国'],
                            # 该记录对应的亚马逊商品 ASIN。
                            "asin": 'A0AAA0AAAA',
                            # 领星返回的商品父 ASIN。
                            "parent_asin": 'A0AAA0AAAA',
                            # 领星返回的关联 ASIN 列表。
                            "asins": ['A0AAA0AAAA'],
                            # 该商品在领星关联的本地 SKU，不是亚马逊 MSKU。
                            "lsku": 'LOCAL0001',
                            # 领星本地商品名称，与亚马逊商品标题分开。
                            "product_name": '示例商品',
                            # 领星返回的商品型号。
                            "product_model": '示例',
                            # 领星本地商品分类名称。
                            "category_name": '',
                            # 领星本地商品品牌名称。
                            "brand_name": '品牌名称',
                            # 亚马逊商品标题。
                            "title": 'Example product',
                            # 亚马逊商品缩略图链接。
                            "thumbnail_url": 'https://example.test/image.jpg',
                            # 该商品的产品开发负责人姓名。
                            "developer_name": '',
                            # 该商品的负责人姓名列表。
                            "operator_names": ['白小白'],
                            # 亚马逊 Listing 的标签 ID 列表。
                            "tag_ids": [10001],
                        },
                    ],
                }
        """
        url = route.INCOME_STATEMENT_PARENT_ASINS
        # 构建参数
        args = {
            "start_date": start_date,
            "end_date": end_date,
            "mids": mids,
            "sids": sids,
            "query_dimension": query_dimension,
            "transaction_status": transaction_status,
            "summarize": summarize,
            "currency_code": currency_code,
            "search_field": None if search_value is None else "parent_asin",
            "search_value": search_value,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.IncomeStatementExt.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.IncomeStatementAsins.model_validate(data)

    async def IncomeStatementMskus(
        self,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        *,
        query_dimension: int | None = None,
        mids: int | list[int] | None = None,
        sids: int | list[int] | None = None,
        transaction_status: INCOME_STATEMENT_TRANSACTION_STATUS | None = None,
        summarize: int | None = None,
        currency_code: str | None = None,
        search_value: str | list[str] | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.IncomeStatementMskus:
        """查询损益报告-亚马逊 SKU 维度。

        ## Docs
        领星接口文档: 财务.[查询利润报表-MSKU](https://apidoc.lingxing.com/new/api-docs/Finance/bdMSKU/)

        Args:
            start_date (str | datetime.date | datetime.datetime): 结算筛选开始日期，包含当日；日期时间输入仅取日期。
            end_date (str | datetime.date | datetime.datetime): 结算筛选结束日期，包含当日；不得早于开始日期。日维度两日期之差不得超过31天，月维度须为同一月份，由服务端校验。
            query_dimension (int | None): 0 按日期范围，1 查询整月（日期转为年月）；None 省略，由服务端默认使用0。不控制汇总，月维度仍可返回按日记录；建议使用0或1。
            mids (int | list[int] | None): 领星站点 ID 或 ID 列表（Seller.mid），None 不筛选；与 sids 同传不保证交集筛选。
            sids (int | list[int] | None): 领星店铺 ID 或 ID 列表（Seller.sid），None 不筛选。
            transaction_status (str | None): Deferred 为未进入Transaction报告，Disbursed 为已进入Transaction报告，DisbursedAndPreSettled 为可回款及预结算，All 按接口定义不含已发放的预结算订单。先去首尾空白，再将兼容名 DisbursedAndSettled 映射为 DisbursedAndPreSettled；None 省略，由服务端默认使用 Disbursed，未知值不保证正确筛选。
            summarize (int | None): 0 返回明细，1 按亚马逊 SKU 汇总；None 省略，由服务端默认使用0。与 query_dimension 独立，建议使用0或1；其他非负整数交由服务端处理。
            currency_code (str | None): 结算金额目标转换货币代码，经三位字符验证后转为大写；None 保持原结算货币，支持范围由服务端决定。传入 ZZZ 等服务端不支持的币种时，领星可能返回 HTTP 200、code=0 及非空记录，但部分金额为 null，导致 SDK 响应校验失败。
            search_value (str | list[str] | None): 亚马逊 SKU 搜索值，可传单个字符串或字符串列表；逐项去除首尾空白，保留顺序和重复，逗号字符串不拆分；可能匹配部分 SKU，不保证仅按完整 SKU 精确匹配。None 或空列表时不筛选。
            offset (int | None): 按记录行数偏移；None 省略，由服务端默认使用0，下一页可按已请求的 length 递增。
            length (int | None): 每页记录数，服务端最大10000；None 省略，由服务端默认使用15，传入0会被领星拒绝。

        Returns:
            finance.schema.IncomeStatementMskus: 损益报告的亚马逊 SKU 维度结果。

        Examples:
            查询亚马逊 SKU 利润报告并查看结果。

            .. code-block:: python

                result = await client.finance.IncomeStatementMskus(
                    "2026-10-20", "2026-10-20", length=5
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": 'success',
                    # 错误信息
                    "errors": [],
                    # 请求 ID
                    "request_id": '',
                    # 响应时间
                    "response_time": '2025-08-13 19:23:04',
                    # 本次完整响应记录数
                    "response_count": 5,
                    # 总记录数
                    "total_count": 1847,
                    # 响应数据
                    "data": [
                        {
                            # FBM 商品销售金额 [原字段 'fbmSaleAmount']
                            "fbm_product_sales": 0.0,
                            # FBM 商品销售退款金额 [原字段 'fbmSalesRefunds']
                            "fbm_product_sales_refunds": 0.0,
                            # FBA 商品销售金额 [原字段 'fbaSaleAmount']
                            "fba_product_sales": 2190.37,
                            # FBA 商品销售退款金额 [原字段 'fbaSalesRefunds']
                            "fba_product_sales_refunds": -144.45,
                            # 商品销售总金额 [原字段 'totalSalesAmount']。 product_sales = fbm_product_sales + fba_product_sales。
                            "product_sales": 2190.37,
                            # FBA库存赔付/补偿金额 [原字段 'fbaInventoryCredit']
                            "fba_inventory_credits": 0.0,
                            # FBA库存赔付/补偿数量 [原字段 'fbaInventoryCreditQuantity']
                            "fba_inventory_credit_qty": 0,
                            # FBA清算收益金额 [原字段 'fbaLiquidationProceeds']
                            "fba_liquidation_proceeds": 0.0,
                            # FBA清算收益调整金额 [原字段 'fbaLiquidationProceedsAdjustments']
                            "fba_liquidation_proceeds_adj": 0.0,
                            # 向买家收取的配送运费金额 [原字段 'shippingCredits']
                            "shipping_credits": 77.54,
                            # 退还买家的配送运费金额 [原字段 'shippingCreditRefunds']
                            "shipping_credit_refunds": -4.49,
                            # 向买家收取的礼品包装费金额 [原字段 'giftWrapCredits']
                            "giftwrap_credits": 0.0,
                            # 退还买家的礼品包装费金额 [原字段 'giftWrapCreditRefunds']
                            "giftwrap_credit_refunds": 0.0,
                            # 卖家承担的促销折扣金额 [原字段 'promotionalRebates']
                            "promotional_rebates": -105.92,
                            # 退款时冲回的促销折扣金额 [原字段 'promotionalRebateRefunds']
                            "promotional_rebate_refunds": 7.38,
                            # 亚马逊 A-to-Z 保障索赔产生的调整金额 [原字段 'guaranteeClaims']
                            "a2z_guarantee_claims": 0.0,
                            # 买家支付拒付产生的调整金额
                            "chargebacks": 0.0,
                            # 亚马逊运费补偿金额 [原字段 'amazonShippingReimbursement']
                            "amazon_shipping_reimbursement": 0.0,
                            # 亚马逊 SAFE-T 索赔赔付金额 [原字段 'safeTReimbursement']
                            "safe_t_reimbursement": 0.0,
                            # 其他补偿/赔付金额 [原字段 'reimbursements']
                            "other_reimbursement": 0.0,
                            # 发放 Amazon Points 产生的积分费用金额（日本站） [原字段 'costOfPoIntegersGranted']
                            "points_granted": 0.0,
                            # 退还 Amazon Points 对应的积分费用返还金额（日本站） [原字段 'costOfPoIntegersReturned']
                            "points_returned": 0.0,
                            # 其他收入及调整金额，包含卖家奖励 [原字段 'others']
                            "misc_income": 0.0,
                            # NetCo 库存交换交易产生的调整金额 [原字段 'netcoTransaction']
                            "netco_transaction": 0.0,
                            # 已发放赔付款项的收回或冲回金额
                            "clawbacks": 0.0,
                            # 货到付款（COD）相关金额，按领星利润报表口径返回 [原字段 'cashOnDelivery']
                            "cash_on_delivery": 0.0,
                            # 混仓 VAT 收入金额 [原字段 'sharedComminglingVatIncome']
                            "commingling_vat_income": 0.0,
                            # 其他收入及相关调整的合计金额 [原字段 'otherInAmount']。 已有非零样本支持的构成项：giftwrap_credits、fba_liquidation_proceeds、fba_liquidation_proceeds_adj、a2z_guarantee_claims、points_granted、misc_income。按业务分类列入但缺少非零计入证据的候选项：amazon_shipping_reimbursement、safe_t_reimbursement、other_reimbursement、netco_transaction、clawbacks。cash_on_delivery 和 commingling_vat_income 是否计入尚不确定。上述六个已支持构成项不代表始终能单独核对全部合计，以接口返回值为准。
                            "other_income": 0.0,
                            # 销售及相关收入退款的合计金额 [原字段 'totalSalesRefunds']。 total_sales_refunds = fbm_product_sales_refunds + fba_product_sales_refunds + shipping_credit_refunds + giftwrap_credit_refunds + promotional_rebate_refunds + chargebacks + points_returned。
                            "total_sales_refunds": -141.56,
                            # 收入合计金额，用于毛利润计算 [原字段 'grossProfitIncome']。 total_income ≈ product_sales + fba_inventory_credits + shipping_credits + promotional_rebates + other_income + total_sales_refunds。
                            "total_income": 2020.43,
                            # FBA 与 FBM 订单的销售佣金合计，不含 FBA 履约费及销售佣金退款 [原字段 'platformFee']
                            "selling_fees": -323.61,
                            # 亚马逊站内 FBA 订单的履约费用，不含亚马逊多渠道配送（MCF）履约费 [原字段 'fbaDeliveryFee']
                            "fba_fulfillment_fees": -294.1,
                            # 亚马逊多渠道配送（MCF）的订单履约费用 [原字段 'mcFbaDeliveryFee']
                            "fba_mcf_fulfillment_fees": 0.0,
                            # 亚马逊多渠道配送（MCF）分摊费用金额 [原字段 'sharedMcFbaFulfillmentFees']
                            "fba_mcf_fulfillment_fees_alloc": 0.0,
                            # 亚马逊多渠道配送（MCF）优惠计划相关的分摊金额 [原字段 'sharedMcfPreferredFee']
                            "fba_mcf_preferred_fees_alloc": 0.0,
                            # FBA 买家退货按件处理费（分摊）[原字段 'sharedFbaCustomerReturnFee']
                            "fba_customer_return_processing_fees_alloc": 0.0,
                            # FBA 买家退货物流相关费用（分摊）[原字段 'sharedFbaTransactionCustomerReturnFee']
                            "fba_customer_return_logistics_fees_alloc": 0.0,
                            # 领星利润报表汇总的 FBA 履约及相关交易费用 [原字段 'totalFbaDeliveryFee']。 fba_transaction_fees ≈ fba_fulfillment_fees + fba_mcf_fulfillment_fees + fba_mcf_preferred_fees_alloc + fba_customer_return_processing_fees_alloc + fba_customer_return_logistics_fees_alloc。 按接口原符号相加，允许微小差额；fba_customer_return_processing_fees_alloc、fba_mcf_preferred_fees_alloc 为候选项，以接口原值为准。汇总支出时不要与组成项重复计入。
                            "fba_transaction_fees": -294.1,
                            # 订单交易中归入“其他”的费用金额，不含单列的费用退款 [原字段 'otherTransactionFees']
                            "other_transaction_fees": 0.0,
                            # 亚马逊 FBA 月度库存仓储费，不含长期仓储费 [原字段 'fbaStorageFee']
                            "fba_storage_fees": -0.44,
                            # FBA 月度库存仓储费差异（分摊）[原字段 'sharedFbaStorageFee']
                            "fba_storage_fees_alloc": -0.01,
                            # FBA 月度库存仓储费的本月计提金额 [原字段 'fbaStorageFeeAccrual']
                            "fba_storage_fees_accr": 0.0,
                            # FBA 月度库存仓储费的上月冲销金额 [原字段 'fbaStorageFeeAccrualDifference']
                            "fba_storage_fees_accr_reversal": 0.0,
                            # FBA 长期库存仓储费 [原字段 'longTermStorageFee']
                            "fba_lt_storage_fees": 0.0,
                            # FBA 长期仓储费差异（分摊）[原字段 'sharedLongTermStorageFee']
                            "fba_lt_storage_fees_alloc": 0.0,
                            # FBA 长期仓储费的本月计提金额 [原字段 'longTermStorageFeeAccrual']
                            "fba_lt_storage_fees_accr": 0.0,
                            # FBA 长期仓储费的上月冲销金额 [原字段 'longTermStorageFeeAccrualDifference']
                            "fba_lt_storage_fees_accr_reversal": 0.0,
                            # FBA 仓储超量费（分摊）[原字段 'sharedFbaOverageFee']
                            "fba_overage_fees_alloc": 0.0,
                            # 库存续订费用（分摊）[原字段 'sharedStorageRenewalBilling']
                            "fba_storage_renewal_fees_alloc": 0.0,
                            # 仓储预留费用（分摊）[原字段 'sharedStorageReservationFee']
                            "fba_storage_reservation_fees_alloc": 0.0,
                            # FBA 库存销毁费（分摊）[原字段 'sharedFbaDisposalFee']
                            "fba_disposal_fees_alloc": 0.0,
                            # FBA 库存销毁数量 [原字段 'disposalQuantity']
                            "fba_disposal_qty": 0,
                            # FBA 库存移除费（分摊）[原字段 'sharedFbaRemovalFee']
                            "fba_removal_fees_alloc": 0.0,
                            # FBA 库存移除数量 [原字段 'removalQuantity']
                            "fba_removal_qty": 0,
                            # FBA 入仓手续费（分摊）[原字段 'sharedFbaInboundTransportationProgramFee']
                            "fba_inbound_transportation_program_fees_alloc": 0.0,
                            # FBA 入库缺陷费（分摊）[原字段 'sharedFbaInboundDefectFee']
                            "fba_inbound_defect_fees_alloc": 0.0,
                            # FBA 合作承运商入库运输费（分摊）[原字段 'sharedAmazonPartneredCarrierShipmentFee']
                            "fba_partnered_carrier_shipment_fees_alloc": 0.0,
                            # 亚马逊仓储和分拨（AWD）仓储费（分摊）[原字段 'sharedAwdStorageFee']
                            "awd_storage_fees_alloc": 0.0,
                            # 亚马逊仓储和分拨（AWD）处理费（分摊）[原字段 'sharedAwdProcessingFee']
                            "awd_processing_fees_alloc": 0.0,
                            # 亚马逊仓储和分拨（AWD）运输费（分摊）[原字段 'sharedAwdTransportationFee']
                            "awd_transportation_fees_alloc": 0.0,
                            # 卫星仓仓储费（分摊）[原字段 'sharedStarStorageFee']
                            "awd_satellite_storage_fees_alloc": 0.0,
                            # FBA 库存费用调整金额（分摊）[原字段 'sharedItemFeeAdjustment']
                            "fba_inventory_fees_adj_alloc": 0.0,
                            # FBA 其他仓储费用（分摊）[原字段 'sharedOtherFbaInventoryFees']
                            "fba_inventory_other_fees_alloc": 0.0,
                            # FBA 仓储及入库服务费用合计 [原字段 'totalStorageFee']。 fba_inventory_and_inbound_services_fees ≈ fba_storage_fees + fba_storage_fees_alloc + fba_storage_fees_accr + fba_storage_fees_accr_reversal + fba_lt_storage_fees + fba_lt_storage_fees_alloc + fba_lt_storage_fees_accr + fba_lt_storage_fees_accr_reversal + fba_overage_fees_alloc + fba_storage_renewal_fees_alloc + fba_storage_reservation_fees_alloc + fba_disposal_fees_alloc + fba_removal_fees_alloc + fba_inbound_transportation_program_fees_alloc + fba_inbound_defect_fees_alloc + fba_partnered_carrier_shipment_fees_alloc + awd_storage_fees_alloc + awd_processing_fees_alloc + awd_transportation_fees_alloc + awd_satellite_storage_fees_alloc + fba_inventory_fees_adj_alloc + fba_inventory_other_fees_alloc。 各子项按接口返回的正负号相加，可能与接口返回的小计略有差异，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "fba_inventory_and_inbound_services_fees": -0.45,
                            # FBA 商品贴标费用（分摊） [原字段 'sharedLabelingFee']
                            "fba_labeling_fees_alloc": 0.0,
                            # FBA 商品塑料袋包装费用（分摊） [原字段 'sharedPolybaggingFee']
                            "fba_polybagging_fees_alloc": 0.0,
                            # FBA 商品气泡膜包装费用（分摊） [原字段 'sharedBubblewrapFee']
                            "fba_bubblewrap_fees_alloc": 0.0,
                            # FBA 商品胶带处理费用（分摊） [原字段 'sharedTapingFee']
                            "fba_taping_fees_alloc": 0.0,
                            # 亚马逊全球物流（AGL）的国际入库物流相关费用（分摊） [原字段 'sharedAglInboundFee']
                            "agl_inbound_fees_alloc": 0.0,
                            # 亚马逊跨境承运伙伴方案（SEND）的国际入库物流相关费用（分摊） [原字段 'sharedFbaSendFee']
                            "send_inbound_fees_alloc": 0.0,
                            # FBA 国际入库物流相关费用小计（分摊）[原字段 'sharedFbaIntegerernationalInboundFee']。 fba_international_inbound_fees_alloc ≈ agl_inbound_fees_alloc + send_inbound_fees_alloc。 按接口原符号核对，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "fba_international_inbound_fees_alloc": 0.0,
                            # 领星利润报表归类为入库配置费的 FBA 入库服务费用（分摊） [原字段 'sharedFbaInboundConvenienceFee']
                            "fba_inbound_convenience_fees_alloc": 0.0,
                            # 亚马逊卖家销售计划订阅费（分摊） [原字段 'sharedSubscriptionFee']
                            "subscription_fees_alloc": 0.0,
                            # 亚马逊优惠券活动服务费，不含买家获得的优惠券折扣额（分摊） [原字段 'sharedCouponFee']
                            "coupon_fees_alloc": 0.0,
                            # 亚马逊活动费用，按领星利润报表的秒杀费口径分摊 [原字段 'sharedLdFee']
                            "deal_fees_alloc": -115.92,
                            # 亚马逊 Vine 计划费用（分摊） [原字段 'sharedVineFee']
                            "vine_fees_alloc": 0.0,
                            # 亚马逊早期评论人计划的历史费用（分摊） [原字段 'sharedEarlyReviewerProgramFee']
                            "early_reviewer_program_fees_alloc": 0.0,
                            # 推广与卖家订阅服务费用小计 [原字段 'promotionFee']。 promotion_and_subscription_fees ≈ subscription_fees_alloc + coupon_fees_alloc + deal_fees_alloc + vine_fees_alloc + early_reviewer_program_fees_alloc。 按接口原符号相加，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "promotion_and_subscription_fees": -115.92,
                            # 领星利润报表归类为其他服务费的金额（分摊） [原字段 'sharedOtherServiceFees']
                            "other_service_fees_alloc": 0.0,
                            # FBA 库存清算费用（分摊） [原字段 'sharedLiquidationsFees']
                            "fba_liquidation_fees_alloc": 0.0,
                            # 通过亚马逊购买运输标签的费用 [原字段 'shippingLabelPurchases']
                            "shipping_label_purchases": 0.0,
                            # 承运人对运输标签费用的调整金额，可为补扣或返还 [原字段 'sharedCarrierShippingLabelAdjustments']
                            "carrier_shipping_label_adj": 0.0,
                            # 因未提供准确箱内商品信息而产生的 FBA 人工处理费用（分摊） [原字段 'sharedManualProcessingFee']
                            "fba_manual_processing_fees_alloc": 0.0,
                            # 卖家自配送（MFN）邮资（分摊） [原字段 'sharedMfnPostageFee']
                            "mfn_postage_fees_alloc": 0.0,
                            # 领星归类为透明计划标签费的金额（分摊） [原字段 'sharedReceivablesDeductions']
                            "receivables_deductions_alloc": 0.0,
                            # Amazon Shipping 运费调整金额（分摊） [原字段 'sharedAmazonShippingChargeAdjustments']
                            "amazon_shipping_charge_adj_alloc": 0.0,
                            # 平台其他费用小计金额 [原字段 'totalPlatformOtherFee']。 以下为对账用近似关系，各项按接口原符号相加；人工处理费按领星对账指南列入，尚无非零样本验证。 platform_other_fees ≈ other_service_fees_alloc + fba_liquidation_fees_alloc + shipping_label_purchases + carrier_shipping_label_adj + fba_manual_processing_fees_alloc + mfn_postage_fees_alloc + receivables_deductions_alloc + amazon_shipping_charge_adj_alloc。 此关系仅供对账参考，不是精确等式或 SDK 计算逻辑，以接口返回的小计为准。
                            "platform_other_fees": 0.0,
                            # 商品推广（Sponsored Products，SP）广告费用 [原字段 'adsSpCost']
                            "ads_sp_cost": 0.0,
                            # 品牌推广（Sponsored Brands，SB）广告费用，按领星 SB 项归集 [原字段 'adsSbCost']
                            "ads_sb_cost": -1.52,
                            # 品牌推广视频（Sponsored Brands video，SBV）广告费用，按领星 SBV 项单列 [原字段 'adsSbvCost']
                            "ads_sbv_cost": 0.0,
                            # 展示型推广（Sponsored Display，SD）广告费用 [原字段 'adsSdCost']
                            "ads_sd_cost": 0.0,
                            # Amazon Live 广告费用（分摊） [原字段 'sharedAdsAlCost']
                            "ads_amazon_live_cost_alloc": 0.0,
                            # Amazon Creator Connections 创作者计划费用（分摊） [原字段 'sharedAdsCcCost']
                            "ads_creator_connections_cost_alloc": 0.0,
                            # 领星利润报表归类为 TV 广告的费用（分摊） [原字段 'sharedAdsSspaotCost']
                            "ads_sponsored_tv_cost_alloc": 0.0,
                            # 领星利润报表归类为零售商赞助广告的费用（分摊） [原字段 'sharedAdsSarCost']
                            "ads_retail_sponsored_cost_alloc": 0.0,
                            # 亚马逊结算实际扣款与广告报表金额之间的差异（分摊） [原字段 'sharedCostOfAdvertising']
                            "ads_cost_diff_alloc": 0.0,
                            # 广告费用小计，不含单列的广告退款 [原字段 'totalAdsCost']。 ads_cost ≈ ads_sp_cost + ads_sb_cost + ads_sbv_cost + ads_sd_cost + ads_amazon_live_cost_alloc + ads_creator_connections_cost_alloc + ads_sponsored_tv_cost_alloc + ads_retail_sponsored_cost_alloc + ads_cost_diff_alloc。 按接口原符号相加，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "ads_cost": -1.52,
                            # SP（商品推广）归因销售额 [原字段 'adsSpSales']
                            "ads_sp_sales": 0.0,
                            # SB（品牌推广，不含单列的 SBV）归因销售额 [原字段 'sharedAdsSbSales']
                            "ads_sb_sales": 20.17,
                            # SBV（品牌推广视频）归因销售额 [原字段 'sharedAdsSbvSales']
                            "ads_sbv_sales": 20.17,
                            # SD（展示型推广）归因销售额 [原字段 'adsSdSales']
                            "ads_sd_sales": 0.0,
                            # 广告归因销售总额，按 SP、SB、SBV、SD 四项原符号相加核对 [原字段 'totalAdsSales']。ads_sales = ads_sp_sales + ads_sb_sales + ads_sbv_sales + ads_sd_sales
                            "ads_sales": 40.34,
                            # SP（商品推广）归因销售件数 [原字段 'adsSpSalesQuantity']
                            "ads_sp_sales_qty": 0,
                            # SB（品牌推广，不含单列的 SBV）归因销售件数 [原字段 'sharedAdsSbSalesQuantity']
                            "ads_sb_sales_qty": 1,
                            # SBV（品牌推广视频）归因销售件数 [原字段 'sharedAdsSbvSalesQuantity']
                            "ads_sbv_sales_qty": 1,
                            # SD（展示型推广）归因销售件数 [原字段 'adsSdSalesQuantity']
                            "ads_sd_sales_qty": 0,
                            # 广告归因销售总件数，按 SP、SB、SBV、SD 四项相加，不是订单数 [原字段 'totalAdsSalesQuantity']。ads_sales_qty = ads_sp_sales_qty + ads_sb_sales_qty + ads_sbv_sales_qty + ads_sd_sales_qty
                            "ads_sales_qty": 2,
                            # 领星利润报表在平台支出下单列的调整金额，可为正数或负数
                            "adjustments": 0.0,
                            # 平台销售费用退款金额 [原字段 'sellingFeeRefunds']
                            "selling_fee_refunds": 21.22,
                            # FBA 发货费用退款金额 [原字段 'fbaTransactionFeeRefunds']
                            "fba_transaction_fee_refunds": 0.0,
                            # 亚马逊扣收的退款管理费，按接口原符号计入费用退款净额 [原字段 'refundAdministrationFees']
                            "refund_administration_fees": -4.26,
                            # 其他订单交易费用的退款金额 [原字段 'otherTransactionFeeRefunds']
                            "other_transaction_fee_refunds": 0.0,
                            # 广告费用退款金额 [原字段 'refundForAdvertiser']
                            "ads_cost_refunds": 0.0,
                            # 运输标签费用退款金额 [原字段 'shippingLabelRefunds']
                            "shipping_label_refunds": 0.0,
                            # 亚马逊积分相关费用的调整金额，不是积分数量或积分退回金额 [原字段 'pointsAdjusted']
                            "points_adjusted": 0.0,
                            # 领星利润报表的费用退款及相关调整净额。各项按接口原符号相加。 [原字段 'totalFeeRefunds']。 total_fee_refunds = selling_fee_refunds + fba_transaction_fee_refunds + refund_administration_fees + other_transaction_fee_refunds + ads_cost_refunds + shipping_label_refunds + points_adjusted。 以接口返回的小计为准，SDK 不重新计算。
                            "total_fee_refunds": 16.96,
                            # 领星记录的订单站外推广本金金额 [原字段 'customOrderFeePrincipal']
                            "custom_promotion_principal": 0.0,
                            # 领星记录的订单站外推广佣金金额 [原字段 'customOrderFeeCommission']
                            "custom_promotion_commission": 0.0,
                            # 领星记录的订单站外推广费用合计，按接口原符号汇总本金与佣金 [原字段 'customOrderFee']。 custom_promotion_fees = custom_promotion_principal + custom_promotion_commission。 以接口返回的小计为准，SDK 不重新计算。
                            "custom_promotion_fees": 0.0,
                            # 领星记录的其他自定义费用明细列表，不计入站外推广费用小计 [原字段 'otherFeeStr']
                            "custom_other_fees": [],
                            # 平台收入汇总金额，通常约等于 total_income 与 total_fee_refunds 之和 [原字段 'platformIncome']。 platform_income ≈ total_income + total_fee_refunds；总项可能受币种转换和利润配置口径影响，以接口返回值为准。
                            "platform_income": 2037.39,
                            # 平台支出汇总金额 [原字段 'platformExpense']。按下列十项的原符号相加核对（≈），以接口返回值为准。 platform_expenses ≈ selling_fees + fba_transaction_fees + other_transaction_fees + fba_inventory_and_inbound_services_fees + fba_international_inbound_fees_alloc + fba_inbound_convenience_fees_alloc + promotion_and_subscription_fees + platform_other_fees + ads_cost + adjustments
                            "platform_expenses": -735.6,
                            # 商品售价对应的税额 [原字段 'taxCollectedProduct']
                            "product_tax_collected": 159.35,
                            # 买家运费对应的税额 [原字段 'taxCollectedShipping']
                            "shipping_tax_collected": 0.25,
                            # 礼品包装费对应的税额 [原字段 'taxCollectedGiftWrap']
                            "giftwrap_tax_collected": 0.0,
                            # 商品或运费促销折扣对应的税额 [原字段 'taxCollectedDiscount']
                            "promotional_rebate_tax_collected": 0.0,
                            # 领星单列的 VAT/GST 金额，包括补计税和清算相关税额，不是全部 VAT/GST 的合计 [原字段 'taxCollected']
                            "vat_gst_tax_collected": 0.0,
                            # 印度综合商品及服务税（IGST）的源头征收税额 [原字段 'tcsIgstCollected']
                            "tcs_igst_collected": 0.0,
                            # 印度邦级商品及服务税（SGST）的源头征收税额 [原字段 'tcsSgstCollected']
                            "tcs_sgst_collected": 0.0,
                            # 印度中央商品及服务税（CGST）的源头征收税额 [原字段 'tcsCgstCollected']
                            "tcs_cgst_collected": 0.0,
                            # 销售税小计 [原字段 'totalSalesTax']。各项按接口原符号相加，以接口返回值为准。 sales_tax_collected = product_tax_collected + shipping_tax_collected + giftwrap_tax_collected + promotional_rebate_tax_collected + vat_gst_tax_collected + tcs_igst_collected + tcs_sgst_collected + tcs_cgst_collected
                            "sales_tax_collected": 159.6,
                            # 亚马逊平台代扣的市场税金额，不计入销售税小计 [原字段 'salesTaxWithheld']
                            "sales_tax_withheld": -159.6,
                            # 商品售价对应的税额退款 [原字段 'taxRefundedProduct']
                            "product_tax_refunded": -7.6,
                            # 买家运费对应的税额退款 [原字段 'taxRefundedShipping']
                            "shipping_tax_refunded": 0.0,
                            # 礼品包装费对应的税额退款 [原字段 'taxRefundedGiftWrap']
                            "giftwrap_tax_refunded": 0.0,
                            # 商品或运费促销折扣对应的税额退款 [原字段 'taxRefundedDiscount']
                            "promotional_rebate_tax_refunded": 0.0,
                            # 领星单列的 VAT/GST 退款金额，不是全部销售税退款的合计 [原字段 'taxRefunded']
                            "vat_gst_tax_refunded": 0.0,
                            # 印度综合商品及服务税（IGST）的源头征收税退回金额 [原字段 'tcsIgstRefunded']
                            "tcs_igst_refunded": 0.0,
                            # 印度邦级商品及服务税（SGST）的源头征收税退回金额 [原字段 'tcsSgstRefunded']
                            "tcs_sgst_refunded": 0.0,
                            # 印度中央商品及服务税（CGST）的源头征收税退回金额 [原字段 'tcsCgstRefunded']
                            "tcs_cgst_refunded": 0.0,
                            # 销售税退款小计 [原字段 'salesTaxRefund']。各项按接口原符号相加，以接口返回值为准。 sales_tax_refunded = product_tax_refunded + shipping_tax_refunded + giftwrap_tax_refunded + promotional_rebate_tax_refunded + vat_gst_tax_refunded + tcs_igst_refunded + tcs_sgst_refunded + tcs_cgst_refunded
                            "sales_tax_refunded": -7.6,
                            # 亚马逊平台代扣市场税的退回或冲回金额，不计入销售税退款小计 [原字段 'refundTaxWithheld']
                            "refund_tax_withheld": 7.6,
                            # FBA 库存互换交易中由卖家承担的增值税（VAT）金额 [原字段 'sharedComminglingVatExpenses']
                            "commingling_vat_expenses": 0.0,
                            # 印度电商平台按第 194-O 条对卖家款项代扣的所得税（TDS）相关净额 [原字段 'tdsSection194ONet']
                            "tds_section_194o_net": 0.0,
                            # 商品税调整金额（分摊） [原字段 'sharedTaxAdjustment']
                            "product_tax_adj_alloc": 0.0,
                            # 领星利润报表返回的税费金额，非 SDK 求和计算 [原字段 'grossProfitTax']
                            "gross_profit_tax": 0.0,
                            # 商品采购净成本金额，成本计入与冲回按原正负号合计 [原字段 'cgPriceTotal']
                            "purchase_cost": -1156.17,
                            # 采购成本明细金额的绝对值合计，不是采购净成本取绝对值；用于核对采购均价 [原字段 'cgPriceAbsTotal']
                            "purchase_abs_cost": 1156.17,
                            # 领星利润报表返回的每件商品采购均价 [原字段 'cgUnitPrice']
                            "purchase_unit_cost": 15.21,
                            # 采购成本占商品销售额的比例，约等于 abs(purchase_cost) / abs(product_sales)；商品销售额为 0 时返回 0 [原字段 'proportionOfCg']
                            "purchase_cost_ratio": 0.5278,
                            # 领星返回的采购成本明细标记，不用于判断采购成本是否非零 [原字段 'hasCgPriceDetail']
                            "has_purchase_cost_detail": 1,
                            # 计入商品成本的头程物流金额 [原字段 'cgTransportCostsTotal']
                            "first_mile_cost": 0.0,
                            # 领星利润报表返回的每件商品头程均价 [原字段 'cgTransportUnitCosts']
                            "first_mile_unit_cost": 0.0,
                            # 头程成本占商品销售额的比例。候选核对公式：first_mile_cost_ratio ≈ abs(first_mile_cost) / abs(product_sales)，待非零样本验证 [原字段 'proportionOfCgTransport']
                            "first_mile_cost_ratio": 0.0,
                            # 领星返回的头程成本明细标记，不用于判断头程成本是否非零 [原字段 'hasCgTransportCostsDetail']
                            "has_first_mile_cost_detail": 1,
                            # 采购和头程之外、计入商品合计成本的其他成本金额 [原字段 'cgOtherCostsTotal']
                            "other_costs": 0.0,
                            # 领星利润报表返回的每件商品其他成本均价 [原字段 'cgOtherUnitCosts']
                            "other_unit_cost": 0.0,
                            # 其他成本占商品销售额的比例。候选核对公式：other_cost_ratio ≈ abs(other_costs) / abs(product_sales)，待非零样本验证 [原字段 'proportionOfCgOtherCosts']
                            "other_cost_ratio": 0.0,
                            # 领星返回的其他成本明细标记，不用于判断其他成本是否非零 [原字段 'hasCgOtherCostsDetail']
                            "has_other_cost_detail": 0,
                            # 商品合计成本，采购成本、头程成本和其他成本按原正负号相加 [原字段 'totalCost']。cost_of_goods = purchase_cost + first_mile_cost + other_costs
                            "cost_of_goods": -1156.17,
                            # 合计成本占商品销售额的比例。cost_of_goods_ratio ≈ abs(cost_of_goods) / abs(product_sales)。商品销售额为 0 时返回 0；按返回金额核对可能有精度差 [原字段 'proportionOfTotalCost']
                            "cost_of_goods_ratio": 0.5278,
                            # FBA 商品销售数量，不含多渠道配送 [原字段 'fbaSalesQuantity']
                            "fba_product_sales_qty": 76,
                            # FBM 商品销售数量 [原字段 'fbmSalesQuantity']
                            "fbm_product_sales_qty": 0,
                            # 商品销售总数量 [原字段 'totalSalesQuantity']。 product_sales_qty = fba_product_sales_qty + fbm_product_sales_qty。
                            "product_sales_qty": 76,
                            # 亚马逊多渠道配送（MCF）的商品数量 [原字段 'mcFbaFulfillmentFeesQuantity']
                            "fba_mcf_fulfillment_qty": 0,
                            # FBA 补发或换货发出的商品数量，不含补换货退回量 [原字段 'reshipFbaProductSalesQuantity']
                            "fba_reshipment_qty": 0,
                            # FBM 补发或换货发出的商品数量，不含补换货退回量 [原字段 'reshipFbmProductSalesQuantity']
                            "fbm_reshipment_qty": 0,
                            # FBA 退货后重新入库且可售的商品数量 [原字段 'fbaReturnsSaleableQuantity']
                            "fba_returns_saleable_qty": 0,
                            # 领星利润报表返回的商品成本净数量（带正负号），非 SDK 计算。已发放记录可按以下公式核对 [原字段 'cgQuantity']。 cost_of_goods_qty = - fba_product_sales_qty - fbm_product_sales_qty - fba_mcf_fulfillment_qty - fba_reshipment_qty - fbm_reshipment_qty + fba_returns_saleable_qty
                            "cost_of_goods_qty": -76,
                            # 领星利润报表返回的商品成本数量绝对值合计，各项数量按绝对值相加，发出和退回不相互抵销，用作采购均价的数量分母 [原字段 'cgAbsQuantity']。已发放（Disbursed）记录按以下公式核对，结果精确相等；已推迟（Deferred）记录可能不相等，以接口返回值为准。cost_of_goods_abs_qty = fba_product_sales_qty + fbm_product_sales_qty + fba_mcf_fulfillment_qty + fba_reshipment_qty + fbm_reshipment_qty + fba_returns_saleable_qty。
                            "cost_of_goods_abs_qty": 76,
                            # 领星按报表配置计算的毛利润金额。可用平台收入、平台支出与合计成本按原符号相加核对，以接口返回值为准 [原字段 'grossProfit']。gross_profit ≈ platform_income + platform_expenses + cost_of_goods
                            "gross_profit": 145.62,
                            # 领星利润报表返回的毛利率。收入合计非零时，约等于毛利润除以收入合计的绝对值；以接口返回值为准 [原字段 'grossRate']。gross_profit_margin ≈ gross_profit / abs(total_income)
                            "gross_profit_margin": 0.0721,
                            # 领星利润报表返回的投资回报率。已发放按平台支出与合计成本的绝对值之和核对，已推迟按平台支出的绝对值核对；以接口返回值为准。已发放（Disbursed）：roi ≈ gross_profit / (abs(platform_expenses) + abs(cost_of_goods))；已推迟（Deferred）：roi ≈ gross_profit / abs(platform_expenses)
                            "roi": 0.077,
                            # 按领星利润报表口径统计的 FBA 补发或换货退回商品件数。 [原字段 'reshipFbaProductSaleRefundsQuantity']
                            "fba_reshipment_returned_qty": 0,
                            # 按领星利润报表口径统计的 FBM 补发或换货退回商品件数。 [原字段 'reshipFbmProductSaleRefundsQuantity']
                            "fbm_reshipment_returned_qty": 0,
                            # FBA 与 FBM 补发或换货的发出件数和退回件数之和，不是净出库件数。 [原字段 'totalReshipQuantity']。 total_reshipment_qty = fba_reshipment_qty + fbm_reshipment_qty + fba_reshipment_returned_qty + fbm_reshipment_returned_qty
                            "total_reshipment_qty": 0,
                            # 商品退款件数，按领星利润报表口径统计。不是退款订单数，也不是 FBA 实物退货量。 [原字段 'refundsQuantity']
                            "total_refunds_qty": 5,
                            # 商品退款率，以小数表示，0.05 表示 5%。可用商品退款件数除以商品销量、多渠道销量与补（换）货合计件数之和近似核对，以接口返回值为准。 [原字段 'refundsRate']。 total_refunds_rate ≈ total_refunds_qty / (product_sales_qty + fba_mcf_fulfillment_qty + total_reshipment_qty)
                            "total_refunds_rate": 0.0658,
                            # 领星利润报表中归为不可售的 FBA 退货商品件数。 [原字段 'fbaReturnsUnsaleableQuantity']
                            "fba_returns_unsaleable_qty": 2,
                            # FBA 商品退货总件数，为可售与不可售退货件数之和，不是退款件数或退货订单数。 [原字段 'fbaReturnsQuantity']。 fba_returns_qty = fba_returns_saleable_qty + fba_returns_unsaleable_qty
                            "fba_returns_qty": 2,
                            # FBA 商品退货率，以小数表示，0.05 表示 5%。可用 FBA 退货件数除以商品销量与亚马逊多渠道配送（MCF）销量之和近似核对，以接口返回值为准。 [原字段 'fbaReturnsQuantityRate']。 fba_returns_rate ≈ fba_returns_qty / (product_sales_qty + fba_mcf_fulfillment_qty)
                            "fba_returns_rate": 0.0263,
                            # 本条利润报表记录的币种代码，例如 USD、EUR、JPY。
                            "currency_code": 'USD',
                            # 币种的显示符号或文本，例如 $、CA$、JP¥，不能用来唯一识别币种。 [原字段 'currencyIcon']
                            "currency_symbol": '$',
                            # 本条利润报表记录的交易状态码，如 Disbursed、Deferred；不是查询条件，也不表示银行到账状态。
                            "transaction_status": 'Disbursed',
                            # 交易状态的显示文字，如已发放、已推迟，以接口返回为准。
                            "transaction_status_desc": '已发放',
                            # 领星返回的延迟结算子状态码，已发放记录也可能有值。
                            "deferred_settlement_status": 'Disbursed',
                            # 延迟结算子状态的显示文字，可能为空字符串。
                            "deferred_settlement_status_desc": '',
                            # 领星返回的延迟结算相关金额，已发放记录也可能非零，不表示待发放余额。接口未返回此字段时默认为 0.0。
                            "deferred_settlement": 0.0,
                            # 领星利润报表返回的结算小计，不表示银行到账金额。接口未返回此字段时默认为 0.0。
                            "settlement_subtotal": 0.0,
                            # 领星返回的本地报表归属日期。合法完整日期保留原日期；原值仅有年月时，以该月第一天表示。不代表实际结算日，也不保证落在查询日期范围内。
                            "report_date_loc": '2026-10-20',
                            # 领星返回的本地报告时间；返回 null 时转为空字符串。
                            "report_time_loc": '',
                            # 领星返回的本地报告起始时间；返回 null 时转为空字符串，不用查询开始日期补齐。
                            "report_start_time_loc": '',
                            # 领星返回的本地报告结束时间；返回 null 时转为空字符串，不用查询结束日期补齐。
                            "report_end_time_loc": '',
                            # 领星返回的金额换算汇率 [原字段 'exchangeRate']
                            "exchange_rate": 1.0,
                            # 采购成本明细 [原字段 'cgPriceDetails']
                            "purchase_cost_details": '[{"mc_fba_fulfillment_fees_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"多渠道销售"},"principal_fba_product_sales_quantity":{"quantity":-76,"amount":-1156.16747,"typeNameCn":"FBA销售"},"principal_fbm_product_sales_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"FBM销售"},"reship_fba_product_sales_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"FBA补（换）货"},"fba_returns_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"退货数（可售）"},"reship_fbm_product_sales_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"FBM补（换）货\\'"}}]',
                            # 头程成本明细 [原字段 'cgTransportCostsDetails']
                            "first_mile_cost_details": '[{"mc_fba_fulfillment_fees_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"多渠道销售"},"principal_fba_product_sales_quantity":{"quantity":-76,"amount":0.0,"typeNameCn":"FBA销售"},"principal_fbm_product_sales_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"FBM销售"},"reship_fbm_product_sales_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"FBM补（换）货\\'"},"fba_returns_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"退货数（可售）"},"reship_fba_product_sales_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"FBA补（换）货"}}]',
                            # 其他成本明细 [原字段 'cgOtherCostsDetails']
                            "other_cost_details": 'null,',
                            # 记录 ID，不作为业务唯一键。
                            "id": '42124890878798556094843235077021718223868304916092899517576003354442521162646',
                            # 领星店铺 ID。
                            "sid": 10001,
                            # 领星店铺名称 [原字段 'storeName']
                            "seller_name": '示例店铺',
                            # 店铺所属站点的国家或地区中文名称。
                            "country": '美国',
                            # 店铺所属站点的国家或地区代码，保留接口原值 [原字段 'countryCode']
                            "country_code": 'US',
                            # 商品 ASIN。
                            "asin": 'A0AAA0AAAA',
                            # 商品的父 ASIN [原字段 'parentAsin']
                            "parent_asin": 'A0AAA0AAAA',
                            # 亚马逊 SKU。
                            "msku": '示例',
                            # 领星本地 SKU；显式 null 转为空字符串 [原字段 'localSku']
                            "lsku": 'LOCAL0001',
                            # 领星本地商品名称；显式 null 转为空字符串 [原字段 'localName']
                            "product_name": '示例商品',
                            # 领星本地产品型号；显式 null 转为空字符串 [原字段 'model']
                            "product_model": '示例',
                            # 领星本地产品分类名称；显式 null 转为空字符串 [原字段 'categoryName']
                            "category_name": '',
                            # 领星本地产品品牌名称；显式 null 转为空字符串 [原字段 'brandName']
                            "brand_name": '品牌名称',
                            # 亚马逊商品标题；显式 null 转为空字符串 [原字段 'itemName']
                            "title": 'Example product',
                            # 亚马逊商品缩略图链接；显式 null 转为空字符串 [原字段 'smallImageUrl']
                            "thumbnail_url": 'https://example.test/image.jpg',
                            # 该商品的产品开发负责人姓名；显式 null 转为空字符串 [原字段 'productDeveloperRealname']
                            "developer_name": '',
                            # 该商品的负责人姓名列表 [原字段 'principalRealname']
                            "operator_names": ['白小白'],
                            # 亚马逊 Listing 的标签 ID 列表 [原字段 'listingTagIds']
                            "tag_ids": [10001],
                        },
                    ],
                }
        """
        url = route.INCOME_STATEMENT_MSKUS
        # 构建参数
        args = {
            "start_date": start_date,
            "end_date": end_date,
            "mids": mids,
            "sids": sids,
            "query_dimension": query_dimension,
            "transaction_status": transaction_status,
            "summarize": summarize,
            "currency_code": currency_code,
            "search_field": None if search_value is None else "seller_sku",
            "search_value": search_value,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.IncomeStatementExt.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.IncomeStatementMskus.model_validate(data)

    async def IncomeStatementLskus(
        self,
        start_date: str | datetime.date | datetime.datetime,
        end_date: str | datetime.date | datetime.datetime,
        *,
        query_dimension: int | None = None,
        mids: int | list[int] | None = None,
        sids: int | list[int] | None = None,
        transaction_status: INCOME_STATEMENT_TRANSACTION_STATUS | None = None,
        summarize: int | None = None,
        currency_code: str | None = None,
        search_value: str | list[str] | None = None,
        offset: int | None = None,
        length: int | None = None,
    ) -> schema.IncomeStatementLskus:
        """查询损益报告-领星本地 SKU 维度。

        ## Docs
        领星接口文档: 财务.[查询利润报表-SKU](https://apidoc.lingxing.com/new/api-docs/Finance/bdSKU/)

        Args:
            start_date (str | datetime.date | datetime.datetime): 结算筛选开始日期，包含当日；日期时间输入仅取日期。
            end_date (str | datetime.date | datetime.datetime): 结算筛选结束日期，包含当日；不得早于开始日期。日维度两日期之差不得超过31天，月维度须为同一月份，由服务端校验。
            query_dimension (int | None): 0 按日期范围，1 将日期转为年月查询；None 省略，由服务端默认使用0。此参数与 summarize 独立，建议使用0或1。
            mids (int | list[int] | None): 领星站点 ID 或 ID 列表（Seller.mid），None 不筛选；与 sids 同传不保证交集筛选。
            sids (int | list[int] | None): 领星店铺 ID 或 ID 列表（Seller.sid），None 不筛选。
            transaction_status (str | None): Deferred 为未进入Transaction报告，Disbursed 为已进入Transaction报告，DisbursedAndPreSettled 为可回款及预结算，All 为全部。先去首尾空白，再将兼容名 DisbursedAndSettled 映射为 DisbursedAndPreSettled；None 省略，由服务端默认使用 Disbursed，未知值不保证正确筛选。
            summarize (int | None): 0 返回明细，1 按领星本地 SKU 汇总；None 省略，由服务端默认使用0。与 query_dimension 独立，建议使用0或1；其他非负整数交由服务端处理。
            currency_code (str | None): 结算金额目标转换货币代码，经三位字符验证后转为大写；None 保持原结算货币，支持范围由服务端决定。传入 ZZZ 等服务端不支持的币种时，领星可能返回 HTTP 200、code=0 及非空记录，但部分金额为 null，导致 SDK 响应校验失败。
            search_value (str | list[str] | None): 领星本地 SKU 搜索值，可传单个字符串或字符串列表；逐项去除首尾空白，保留顺序和重复，逗号字符串不拆分。单个搜索值可能匹配包含该值的多个本地 SKU；多个元素（包括重复值）的筛选结果可能与单个值不同，不应自行去重。None 或空列表时不筛选。
            offset (int | None): 分页偏移量，None 省略，由服务端默认使用0；不保证精确按记录行数偏移，返回顺序可能变化，跨页结果不保证无重复或遗漏。
            length (int | None): 每页记录数，None 省略，由服务端默认使用15；服务端最大10000，传入0返回空页，总记录数仍可非零。

        Returns:
            finance.schema.IncomeStatementLskus: 损益报告的领星本地 SKU 维度结果。

        Examples:
            查询领星本地 SKU 利润报告并查看结果。

            .. code-block:: python

                result = await client.finance.IncomeStatementLskus(
                    "2026-10-20", "2026-10-20", length=5
                )
                print(result.model_dump())

            .. code-block:: python

                {
                    # 状态码
                    "code": 0,
                    # 提示信息
                    "message": 'success',
                    # 错误信息
                    "errors": [],
                    # 请求 ID
                    "request_id": '',
                    # 响应时间
                    "response_time": '2025-08-13 19:23:04',
                    # 本次完整响应记录数
                    "response_count": 5,
                    # 总记录数
                    "total_count": 847,
                    # 响应数据
                    "data": [
                        {
                            # FBM 商品销售金额 [原字段 'fbmSaleAmount']
                            "fbm_product_sales": 0.0,
                            # FBM 商品销售退款金额 [原字段 'fbmSalesRefunds']
                            "fbm_product_sales_refunds": 0.0,
                            # FBA 商品销售金额 [原字段 'fbaSaleAmount']
                            "fba_product_sales": 947.52,
                            # FBA 商品销售退款金额 [原字段 'fbaSalesRefunds']
                            "fba_product_sales_refunds": -80.57,
                            # 商品销售总金额 [原字段 'totalSalesAmount']。 product_sales = fbm_product_sales + fba_product_sales。
                            "product_sales": 947.52,
                            # FBA库存赔付/补偿金额 [原字段 'fbaInventoryCredit']
                            "fba_inventory_credits": 0.0,
                            # FBA库存赔付/补偿数量 [原字段 'fbaInventoryCreditQuantity']
                            "fba_inventory_credit_qty": 0,
                            # FBA清算收益金额 [原字段 'fbaLiquidationProceeds']
                            "fba_liquidation_proceeds": 0.0,
                            # FBA清算收益调整金额 [原字段 'fbaLiquidationProceedsAdjustments']
                            "fba_liquidation_proceeds_adj": 0.0,
                            # 向买家收取的配送运费金额 [原字段 'shippingCredits']
                            "shipping_credits": 39.46,
                            # 退还买家的配送运费金额 [原字段 'shippingCreditRefunds']
                            "shipping_credit_refunds": -2.99,
                            # 向买家收取的礼品包装费金额 [原字段 'giftWrapCredits']
                            "giftwrap_credits": 0.0,
                            # 退还买家的礼品包装费金额 [原字段 'giftWrapCreditRefunds']
                            "giftwrap_credit_refunds": 0.0,
                            # 卖家承担的促销折扣金额 [原字段 'promotionalRebates']
                            "promotional_rebates": -48.48,
                            # 退款时冲回的促销折扣金额 [原字段 'promotionalRebateRefunds']
                            "promotional_rebate_refunds": 8.59,
                            # 亚马逊 A-to-Z 保障索赔产生的调整金额 [原字段 'guaranteeClaims']
                            "a2z_guarantee_claims": 0.0,
                            # 买家支付拒付产生的调整金额
                            "chargebacks": 0.0,
                            # 亚马逊运费补偿金额 [原字段 'amazonShippingReimbursement']
                            "amazon_shipping_reimbursement": 0.0,
                            # 亚马逊 SAFE-T 索赔赔付金额 [原字段 'safeTReimbursement']
                            "safe_t_reimbursement": 0.0,
                            # 其他补偿/赔付金额 [原字段 'reimbursements']
                            "other_reimbursement": 0.0,
                            # 发放 Amazon Points 产生的积分费用金额（日本站） [原字段 'costOfPoIntegersGranted']
                            "points_granted": 0.0,
                            # 退还 Amazon Points 对应的积分费用返还金额（日本站） [原字段 'costOfPoIntegersReturned']
                            "points_returned": 0.0,
                            # 其他收入及调整金额，包含卖家奖励 [原字段 'others']
                            "misc_income": 0.0,
                            # NetCo 库存交换交易产生的调整金额 [原字段 'netcoTransaction']
                            "netco_transaction": 0.0,
                            # 已发放赔付款项的收回或冲回金额
                            "clawbacks": 0.0,
                            # 货到付款（COD）相关金额，按领星利润报表口径返回 [原字段 'cashOnDelivery']
                            "cash_on_delivery": 0.0,
                            # 混仓 VAT 收入金额 [原字段 'sharedComminglingVatIncome']
                            "commingling_vat_income": 0.0,
                            # 其他收入及相关调整的合计金额 [原字段 'otherInAmount']。 已有非零样本支持的构成项：giftwrap_credits、fba_liquidation_proceeds、fba_liquidation_proceeds_adj、a2z_guarantee_claims、points_granted、misc_income。按业务分类列入但缺少非零计入证据的候选项：amazon_shipping_reimbursement、safe_t_reimbursement、other_reimbursement、netco_transaction、clawbacks。cash_on_delivery 和 commingling_vat_income 是否计入尚不确定。上述六个已支持构成项不代表始终能单独核对全部合计，以接口返回值为准。
                            "other_income": 0.0,
                            # 销售及相关收入退款的合计金额 [原字段 'totalSalesRefunds']。 total_sales_refunds = fbm_product_sales_refunds + fba_product_sales_refunds + shipping_credit_refunds + giftwrap_credit_refunds + promotional_rebate_refunds + chargebacks + points_returned。
                            "total_sales_refunds": -74.97,
                            # 收入合计金额，用于毛利润计算 [原字段 'grossProfitIncome']。 total_income ≈ product_sales + fba_inventory_credits + shipping_credits + promotional_rebates + other_income + total_sales_refunds。
                            "total_income": 0.0,
                            # FBA 与 FBM 订单的销售佣金合计，不含 FBA 履约费及销售佣金退款 [原字段 'platformFee']
                            "selling_fees": -139.94,
                            # 亚马逊站内 FBA 订单的履约费用，不含亚马逊多渠道配送（MCF）履约费 [原字段 'fbaDeliveryFee']
                            "fba_fulfillment_fees": -136.23,
                            # 亚马逊多渠道配送（MCF）的订单履约费用 [原字段 'mcFbaDeliveryFee']
                            "fba_mcf_fulfillment_fees": 0.0,
                            # 亚马逊多渠道配送（MCF）分摊费用金额 [原字段 'sharedMcFbaFulfillmentFees']
                            "fba_mcf_fulfillment_fees_alloc": 0.0,
                            # 亚马逊多渠道配送（MCF）优惠计划相关的分摊金额 [原字段 'sharedMcfPreferredFee']
                            "fba_mcf_preferred_fees_alloc": 0.0,
                            # FBA 买家退货按件处理费（分摊）[原字段 'sharedFbaCustomerReturnFee']
                            "fba_customer_return_processing_fees_alloc": 0.0,
                            # FBA 买家退货物流相关费用（分摊）[原字段 'sharedFbaTransactionCustomerReturnFee']
                            "fba_customer_return_logistics_fees_alloc": 0.0,
                            # 领星利润报表汇总的 FBA 履约及相关交易费用 [原字段 'totalFbaDeliveryFee']。 fba_transaction_fees ≈ fba_fulfillment_fees + fba_mcf_fulfillment_fees + fba_mcf_preferred_fees_alloc + fba_customer_return_processing_fees_alloc + fba_customer_return_logistics_fees_alloc。 按接口原符号相加，允许微小差额；fba_customer_return_processing_fees_alloc、fba_mcf_preferred_fees_alloc 为候选项，以接口原值为准。汇总支出时不要与组成项重复计入。
                            "fba_transaction_fees": -136.23,
                            # 订单交易中归入“其他”的费用金额，不含单列的费用退款 [原字段 'otherTransactionFees']
                            "other_transaction_fees": 0.0,
                            # 亚马逊 FBA 月度库存仓储费，不含长期仓储费 [原字段 'fbaStorageFee']
                            "fba_storage_fees": -0.42,
                            # FBA 月度库存仓储费差异（分摊）[原字段 'sharedFbaStorageFee']
                            "fba_storage_fees_alloc": 0.0,
                            # FBA 月度库存仓储费的本月计提金额 [原字段 'fbaStorageFeeAccrual']
                            "fba_storage_fees_accr": 0.0,
                            # FBA 月度库存仓储费的上月冲销金额 [原字段 'fbaStorageFeeAccrualDifference']
                            "fba_storage_fees_accr_reversal": 0.0,
                            # FBA 长期库存仓储费 [原字段 'longTermStorageFee']
                            "fba_lt_storage_fees": 0.0,
                            # FBA 长期仓储费差异（分摊）[原字段 'sharedLongTermStorageFee']
                            "fba_lt_storage_fees_alloc": 0.0,
                            # FBA 长期仓储费的本月计提金额 [原字段 'longTermStorageFeeAccrual']
                            "fba_lt_storage_fees_accr": 0.0,
                            # FBA 长期仓储费的上月冲销金额 [原字段 'longTermStorageFeeAccrualDifference']
                            "fba_lt_storage_fees_accr_reversal": 0.0,
                            # FBA 仓储超量费（分摊）[原字段 'sharedFbaOverageFee']
                            "fba_overage_fees_alloc": 0.0,
                            # 库存续订费用（分摊）[原字段 'sharedStorageRenewalBilling']
                            "fba_storage_renewal_fees_alloc": 0.0,
                            # 仓储预留费用（分摊）[原字段 'sharedStorageReservationFee']
                            "fba_storage_reservation_fees_alloc": 0.0,
                            # FBA 库存销毁费（分摊）[原字段 'sharedFbaDisposalFee']
                            "fba_disposal_fees_alloc": 0.0,
                            # FBA 库存销毁数量 [原字段 'disposalQuantity']
                            "fba_disposal_qty": 0,
                            # FBA 库存移除费（分摊）[原字段 'sharedFbaRemovalFee']
                            "fba_removal_fees_alloc": 0.0,
                            # FBA 库存移除数量 [原字段 'removalQuantity']
                            "fba_removal_qty": 0,
                            # FBA 入仓手续费（分摊）[原字段 'sharedFbaInboundTransportationProgramFee']
                            "fba_inbound_transportation_program_fees_alloc": 0.0,
                            # FBA 入库缺陷费（分摊）[原字段 'sharedFbaInboundDefectFee']
                            "fba_inbound_defect_fees_alloc": 0.0,
                            # FBA 合作承运商入库运输费（分摊）[原字段 'sharedAmazonPartneredCarrierShipmentFee']
                            "fba_partnered_carrier_shipment_fees_alloc": 0.0,
                            # 亚马逊仓储和分拨（AWD）仓储费（分摊）[原字段 'sharedAwdStorageFee']
                            "awd_storage_fees_alloc": 0.0,
                            # 亚马逊仓储和分拨（AWD）处理费（分摊）[原字段 'sharedAwdProcessingFee']
                            "awd_processing_fees_alloc": 0.0,
                            # 亚马逊仓储和分拨（AWD）运输费（分摊）[原字段 'sharedAwdTransportationFee']
                            "awd_transportation_fees_alloc": 0.0,
                            # 卫星仓仓储费（分摊）[原字段 'sharedStarStorageFee']
                            "awd_satellite_storage_fees_alloc": 0.0,
                            # FBA 库存费用调整金额（分摊）[原字段 'sharedItemFeeAdjustment']
                            "fba_inventory_fees_adj_alloc": 0.0,
                            # FBA 其他仓储费用（分摊）[原字段 'sharedOtherFbaInventoryFees']
                            "fba_inventory_other_fees_alloc": 0.0,
                            # FBA 仓储及入库服务费用合计 [原字段 'totalStorageFee']。 fba_inventory_and_inbound_services_fees ≈ fba_storage_fees + fba_storage_fees_alloc + fba_storage_fees_accr + fba_storage_fees_accr_reversal + fba_lt_storage_fees + fba_lt_storage_fees_alloc + fba_lt_storage_fees_accr + fba_lt_storage_fees_accr_reversal + fba_overage_fees_alloc + fba_storage_renewal_fees_alloc + fba_storage_reservation_fees_alloc + fba_disposal_fees_alloc + fba_removal_fees_alloc + fba_inbound_transportation_program_fees_alloc + fba_inbound_defect_fees_alloc + fba_partnered_carrier_shipment_fees_alloc + awd_storage_fees_alloc + awd_processing_fees_alloc + awd_transportation_fees_alloc + awd_satellite_storage_fees_alloc + fba_inventory_fees_adj_alloc + fba_inventory_other_fees_alloc。 各子项按接口返回的正负号相加，可能与接口返回的小计略有差异，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "fba_inventory_and_inbound_services_fees": -0.42,
                            # FBA 商品贴标费用（分摊） [原字段 'sharedLabelingFee']
                            "fba_labeling_fees_alloc": 0.0,
                            # FBA 商品塑料袋包装费用（分摊） [原字段 'sharedPolybaggingFee']
                            "fba_polybagging_fees_alloc": 0.0,
                            # FBA 商品气泡膜包装费用（分摊） [原字段 'sharedBubblewrapFee']
                            "fba_bubblewrap_fees_alloc": 0.0,
                            # FBA 商品胶带处理费用（分摊） [原字段 'sharedTapingFee']
                            "fba_taping_fees_alloc": 0.0,
                            # 亚马逊全球物流（AGL）的国际入库物流相关费用（分摊） [原字段 'sharedAglInboundFee']
                            "agl_inbound_fees_alloc": 0.0,
                            # 亚马逊跨境承运伙伴方案（SEND）的国际入库物流相关费用（分摊） [原字段 'sharedFbaSendFee']
                            "send_inbound_fees_alloc": 0.0,
                            # FBA 国际入库物流相关费用小计（分摊）[原字段 'sharedFbaIntegerernationalInboundFee']。 fba_international_inbound_fees_alloc ≈ agl_inbound_fees_alloc + send_inbound_fees_alloc。 按接口原符号核对，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "fba_international_inbound_fees_alloc": 0.0,
                            # 领星利润报表归类为入库配置费的 FBA 入库服务费用（分摊） [原字段 'sharedFbaInboundConvenienceFee']
                            "fba_inbound_convenience_fees_alloc": 0.0,
                            # 亚马逊卖家销售计划订阅费（分摊） [原字段 'sharedSubscriptionFee']
                            "subscription_fees_alloc": 0.0,
                            # 亚马逊优惠券活动服务费，不含买家获得的优惠券折扣额（分摊） [原字段 'sharedCouponFee']
                            "coupon_fees_alloc": 0.0,
                            # 亚马逊活动费用，按领星利润报表的秒杀费口径分摊 [原字段 'sharedLdFee']
                            "deal_fees_alloc": -50.14,
                            # 亚马逊 Vine 计划费用（分摊） [原字段 'sharedVineFee']
                            "vine_fees_alloc": 0.0,
                            # 亚马逊早期评论人计划的历史费用（分摊） [原字段 'sharedEarlyReviewerProgramFee']
                            "early_reviewer_program_fees_alloc": 0.0,
                            # 推广与卖家订阅服务费用小计 [原字段 'promotionFee']。 promotion_and_subscription_fees ≈ subscription_fees_alloc + coupon_fees_alloc + deal_fees_alloc + vine_fees_alloc + early_reviewer_program_fees_alloc。 按接口原符号相加，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "promotion_and_subscription_fees": -50.14,
                            # 领星利润报表归类为其他服务费的金额（分摊） [原字段 'sharedOtherServiceFees']
                            "other_service_fees_alloc": 0.0,
                            # FBA 库存清算费用（分摊） [原字段 'sharedLiquidationsFees']
                            "fba_liquidation_fees_alloc": 0.0,
                            # 通过亚马逊购买运输标签的费用 [原字段 'shippingLabelPurchases']
                            "shipping_label_purchases": 0.0,
                            # 承运人对运输标签费用的调整金额，可为补扣或返还 [原字段 'sharedCarrierShippingLabelAdjustments']
                            "carrier_shipping_label_adj": 0.0,
                            # 因未提供准确箱内商品信息而产生的 FBA 人工处理费用（分摊） [原字段 'sharedManualProcessingFee']
                            "fba_manual_processing_fees_alloc": 0.0,
                            # 卖家自配送（MFN）邮资（分摊） [原字段 'sharedMfnPostageFee']
                            "mfn_postage_fees_alloc": 0.0,
                            # 领星归类为透明计划标签费的金额（分摊） [原字段 'sharedReceivablesDeductions']
                            "receivables_deductions_alloc": 0.0,
                            # Amazon Shipping 运费调整金额（分摊） [原字段 'sharedAmazonShippingChargeAdjustments']
                            "amazon_shipping_charge_adj_alloc": 0.0,
                            # 平台其他费用小计金额 [原字段 'totalPlatformOtherFee']。 以下为对账用近似关系，各项按接口原符号相加；人工处理费按领星对账指南列入，尚无非零样本验证。 platform_other_fees ≈ other_service_fees_alloc + fba_liquidation_fees_alloc + shipping_label_purchases + carrier_shipping_label_adj + fba_manual_processing_fees_alloc + mfn_postage_fees_alloc + receivables_deductions_alloc + amazon_shipping_charge_adj_alloc。 此关系仅供对账参考，不是精确等式或 SDK 计算逻辑，以接口返回的小计为准。
                            "platform_other_fees": 0.0,
                            # 商品推广（Sponsored Products，SP）广告费用 [原字段 'adsSpCost']
                            "ads_sp_cost": -103.77,
                            # 品牌推广（Sponsored Brands，SB）广告费用，按领星 SB 项归集 [原字段 'adsSbCost']
                            "ads_sb_cost": -0.66,
                            # 品牌推广视频（Sponsored Brands video，SBV）广告费用，按领星 SBV 项单列 [原字段 'adsSbvCost']
                            "ads_sbv_cost": 0.0,
                            # 展示型推广（Sponsored Display，SD）广告费用 [原字段 'adsSdCost']
                            "ads_sd_cost": 0.0,
                            # Amazon Live 广告费用（分摊） [原字段 'sharedAdsAlCost']
                            "ads_amazon_live_cost_alloc": 0.0,
                            # Amazon Creator Connections 创作者计划费用（分摊） [原字段 'sharedAdsCcCost']
                            "ads_creator_connections_cost_alloc": 0.0,
                            # 领星利润报表归类为 TV 广告的费用（分摊） [原字段 'sharedAdsSspaotCost']
                            "ads_sponsored_tv_cost_alloc": 0.0,
                            # 领星利润报表归类为零售商赞助广告的费用（分摊） [原字段 'sharedAdsSarCost']
                            "ads_retail_sponsored_cost_alloc": 0.0,
                            # 亚马逊结算实际扣款与广告报表金额之间的差异（分摊） [原字段 'sharedCostOfAdvertising']
                            "ads_cost_diff_alloc": 0.0,
                            # 广告费用小计，不含单列的广告退款 [原字段 'totalAdsCost']。 ads_cost ≈ ads_sp_cost + ads_sb_cost + ads_sbv_cost + ads_sd_cost + ads_amazon_live_cost_alloc + ads_creator_connections_cost_alloc + ads_sponsored_tv_cost_alloc + ads_retail_sponsored_cost_alloc + ads_cost_diff_alloc。 按接口原符号相加，以接口小计为准；汇总支出时，小计与组成项不重复计入。
                            "ads_cost": -104.43,
                            # SP（商品推广）归因销售额 [原字段 'adsSpSales']
                            "ads_sp_sales": 635.58,
                            # SB（品牌推广，不含单列的 SBV）归因销售额 [原字段 'sharedAdsSbSales']
                            "ads_sb_sales": 8.72,
                            # SBV（品牌推广视频）归因销售额 [原字段 'sharedAdsSbvSales']
                            "ads_sbv_sales": 8.72,
                            # SD（展示型推广）归因销售额 [原字段 'adsSdSales']
                            "ads_sd_sales": 0.0,
                            # 广告归因销售总额，按 SP、SB、SBV、SD 四项原符号相加核对 [原字段 'totalAdsSales']。ads_sales = ads_sp_sales + ads_sb_sales + ads_sbv_sales + ads_sd_sales
                            "ads_sales": 653.02,
                            # SP（商品推广）归因销售件数 [原字段 'adsSpSalesQuantity']
                            "ads_sp_sales_qty": 22,
                            # SB（品牌推广，不含单列的 SBV）归因销售件数 [原字段 'sharedAdsSbSalesQuantity']
                            "ads_sb_sales_qty": 0,
                            # SBV（品牌推广视频）归因销售件数 [原字段 'sharedAdsSbvSalesQuantity']
                            "ads_sbv_sales_qty": 0,
                            # SD（展示型推广）归因销售件数 [原字段 'adsSdSalesQuantity']
                            "ads_sd_sales_qty": 0,
                            # 广告归因销售总件数，按 SP、SB、SBV、SD 四项相加，不是订单数 [原字段 'totalAdsSalesQuantity']。ads_sales_qty = ads_sp_sales_qty + ads_sb_sales_qty + ads_sbv_sales_qty + ads_sd_sales_qty
                            "ads_sales_qty": 22,
                            # 领星利润报表在平台支出下单列的调整金额，可为正数或负数
                            "adjustments": 0.0,
                            # 平台销售费用退款金额 [原字段 'sellingFeeRefunds']
                            "selling_fee_refunds": 11.24,
                            # FBA 发货费用退款金额 [原字段 'fbaTransactionFeeRefunds']
                            "fba_transaction_fee_refunds": 0.0,
                            # 亚马逊扣收的退款管理费，按接口原符号计入费用退款净额 [原字段 'refundAdministrationFees']
                            "refund_administration_fees": -2.25,
                            # 其他订单交易费用的退款金额 [原字段 'otherTransactionFeeRefunds']
                            "other_transaction_fee_refunds": 0.0,
                            # 广告费用退款金额 [原字段 'refundForAdvertiser']
                            "ads_cost_refunds": 0.0,
                            # 运输标签费用退款金额 [原字段 'shippingLabelRefunds']
                            "shipping_label_refunds": 0.0,
                            # 亚马逊积分相关费用的调整金额，不是积分数量或积分退回金额 [原字段 'pointsAdjusted']
                            "points_adjusted": 0.0,
                            # 领星利润报表的费用退款及相关调整净额。各项按接口原符号相加。 [原字段 'totalFeeRefunds']。 total_fee_refunds = selling_fee_refunds + fba_transaction_fee_refunds + refund_administration_fees + other_transaction_fee_refunds + ads_cost_refunds + shipping_label_refunds + points_adjusted。 以接口返回的小计为准，SDK 不重新计算。
                            "total_fee_refunds": 8.99,
                            # 领星记录的订单站外推广本金金额 [原字段 'customOrderFeePrincipal']
                            "custom_promotion_principal": 0.0,
                            # 领星记录的订单站外推广佣金金额 [原字段 'customOrderFeeCommission']
                            "custom_promotion_commission": 0.0,
                            # 领星记录的订单站外推广费用合计，按接口原符号汇总本金与佣金 [原字段 'customOrderFee']。 custom_promotion_fees = custom_promotion_principal + custom_promotion_commission。 以接口返回的小计为准，SDK 不重新计算。
                            "custom_promotion_fees": 0.0,
                            # 领星记录的其他自定义费用明细列表，不计入站外推广费用小计 [原字段 'otherFeeStr']
                            "custom_other_fees": [],
                            # 平台收入汇总金额，通常约等于 total_income 与 total_fee_refunds 之和 [原字段 'platformIncome']。 platform_income ≈ total_income + total_fee_refunds；总项可能受币种转换和利润配置口径影响，以接口返回值为准。
                            "platform_income": 872.52,
                            # 平台支出汇总金额 [原字段 'platformExpense']。按下列十项的原符号相加核对（≈），以接口返回值为准。 platform_expenses ≈ selling_fees + fba_transaction_fees + other_transaction_fees + fba_inventory_and_inbound_services_fees + fba_international_inbound_fees_alloc + fba_inbound_convenience_fees_alloc + promotion_and_subscription_fees + platform_other_fees + ads_cost + adjustments
                            "platform_expenses": -431.16,
                            # 商品售价对应的税额 [原字段 'taxCollectedProduct']
                            "product_tax_collected": 62.69,
                            # 买家运费对应的税额 [原字段 'taxCollectedShipping']
                            "shipping_tax_collected": 0.0,
                            # 礼品包装费对应的税额 [原字段 'taxCollectedGiftWrap']
                            "giftwrap_tax_collected": 0.0,
                            # 商品或运费促销折扣对应的税额 [原字段 'taxCollectedDiscount']
                            "promotional_rebate_tax_collected": 0.0,
                            # 领星单列的 VAT/GST 金额，包括补计税和清算相关税额，不是全部 VAT/GST 的合计 [原字段 'taxCollected']
                            "vat_gst_tax_collected": 0.0,
                            # 印度综合商品及服务税（IGST）的源头征收税额 [原字段 'tcsIgstCollected']
                            "tcs_igst_collected": 0.0,
                            # 印度邦级商品及服务税（SGST）的源头征收税额 [原字段 'tcsSgstCollected']
                            "tcs_sgst_collected": 0.0,
                            # 印度中央商品及服务税（CGST）的源头征收税额 [原字段 'tcsCgstCollected']
                            "tcs_cgst_collected": 0.0,
                            # 销售税小计 [原字段 'totalSalesTax']。各项按接口原符号相加，以接口返回值为准。 sales_tax_collected = product_tax_collected + shipping_tax_collected + giftwrap_tax_collected + promotional_rebate_tax_collected + vat_gst_tax_collected + tcs_igst_collected + tcs_sgst_collected + tcs_cgst_collected
                            "sales_tax_collected": 62.69,
                            # 亚马逊平台代扣的市场税金额，不计入销售税小计 [原字段 'salesTaxWithheld']
                            "sales_tax_withheld": -62.69,
                            # 商品售价对应的税额退款 [原字段 'taxRefundedProduct']
                            "product_tax_refunded": -1.47,
                            # 买家运费对应的税额退款 [原字段 'taxRefundedShipping']
                            "shipping_tax_refunded": 0.0,
                            # 礼品包装费对应的税额退款 [原字段 'taxRefundedGiftWrap']
                            "giftwrap_tax_refunded": 0.0,
                            # 商品或运费促销折扣对应的税额退款 [原字段 'taxRefundedDiscount']
                            "promotional_rebate_tax_refunded": 0.0,
                            # 领星单列的 VAT/GST 退款金额，不是全部销售税退款的合计 [原字段 'taxRefunded']
                            "vat_gst_tax_refunded": 0.0,
                            # 印度综合商品及服务税（IGST）的源头征收税退回金额 [原字段 'tcsIgstRefunded']
                            "tcs_igst_refunded": 0.0,
                            # 印度邦级商品及服务税（SGST）的源头征收税退回金额 [原字段 'tcsSgstRefunded']
                            "tcs_sgst_refunded": 0.0,
                            # 印度中央商品及服务税（CGST）的源头征收税退回金额 [原字段 'tcsCgstRefunded']
                            "tcs_cgst_refunded": 0.0,
                            # 销售税退款小计 [原字段 'salesTaxRefund']。各项按接口原符号相加，以接口返回值为准。 sales_tax_refunded = product_tax_refunded + shipping_tax_refunded + giftwrap_tax_refunded + promotional_rebate_tax_refunded + vat_gst_tax_refunded + tcs_igst_refunded + tcs_sgst_refunded + tcs_cgst_refunded
                            "sales_tax_refunded": -1.47,
                            # 亚马逊平台代扣市场税的退回或冲回金额，不计入销售税退款小计 [原字段 'refundTaxWithheld']
                            "refund_tax_withheld": 1.47,
                            # FBA 库存互换交易中由卖家承担的增值税（VAT）金额 [原字段 'sharedComminglingVatExpenses']
                            "commingling_vat_expenses": 0.0,
                            # 印度电商平台按第 194-O 条对卖家款项代扣的所得税（TDS）相关净额 [原字段 'tdsSection194ONet']
                            "tds_section_194o_net": 0.0,
                            # 商品税调整金额（分摊） [原字段 'sharedTaxAdjustment']
                            "product_tax_adj_alloc": 0.0,
                            # 领星利润报表返回的税费金额，非 SDK 求和计算 [原字段 'grossProfitTax']
                            "gross_profit_tax": 0.0,
                            # 商品采购净成本金额，成本计入与冲回按原正负号合计 [原字段 'cgPriceTotal']
                            "purchase_cost": -532.45,
                            # 采购成本明细金额的绝对值合计，不是采购净成本取绝对值；用于核对采购均价 [原字段 'cgPriceAbsTotal']
                            "purchase_abs_cost": 0.0,
                            # 领星利润报表返回的每件商品采购均价 [原字段 'cgUnitPrice']
                            "purchase_unit_cost": 15.21,
                            # 采购成本占商品销售额的比例，约等于 abs(purchase_cost) / abs(product_sales)；商品销售额为 0 时返回 0 [原字段 'proportionOfCg']
                            "purchase_cost_ratio": 0.5619,
                            # 领星返回的采购成本明细标记，不用于判断采购成本是否非零 [原字段 'hasCgPriceDetail']
                            "has_purchase_cost_detail": 1,
                            # 计入商品成本的头程物流金额 [原字段 'cgTransportCostsTotal']
                            "first_mile_cost": 0.0,
                            # 领星利润报表返回的每件商品头程均价 [原字段 'cgTransportUnitCosts']
                            "first_mile_unit_cost": 0.0,
                            # 头程成本占商品销售额的比例。候选核对公式：first_mile_cost_ratio ≈ abs(first_mile_cost) / abs(product_sales)，待非零样本验证 [原字段 'proportionOfCgTransport']
                            "first_mile_cost_ratio": 0.0,
                            # 领星返回的头程成本明细标记，不用于判断头程成本是否非零 [原字段 'hasCgTransportCostsDetail']
                            "has_first_mile_cost_detail": 1,
                            # 采购和头程之外、计入商品合计成本的其他成本金额 [原字段 'cgOtherCostsTotal']
                            "other_costs": 0.0,
                            # 领星利润报表返回的每件商品其他成本均价 [原字段 'cgOtherUnitCosts']
                            "other_unit_cost": 0.0,
                            # 其他成本占商品销售额的比例。候选核对公式：other_cost_ratio ≈ abs(other_costs) / abs(product_sales)，待非零样本验证 [原字段 'proportionOfCgOtherCosts']
                            "other_cost_ratio": 0.0,
                            # 领星返回的其他成本明细标记，不用于判断其他成本是否非零 [原字段 'hasCgOtherCostsDetail']
                            "has_other_cost_detail": 0,
                            # 商品合计成本，采购成本、头程成本和其他成本按原正负号相加 [原字段 'totalCost']。cost_of_goods = purchase_cost + first_mile_cost + other_costs
                            "cost_of_goods": -532.45,
                            # 合计成本占商品销售额的比例。cost_of_goods_ratio ≈ abs(cost_of_goods) / abs(product_sales)。商品销售额为 0 时返回 0；按返回金额核对可能有精度差 [原字段 'proportionOfTotalCost']
                            "cost_of_goods_ratio": 0.5619,
                            # FBA 商品销售数量，不含多渠道配送 [原字段 'fbaSalesQuantity']
                            "fba_product_sales_qty": 34,
                            # FBM 商品销售数量 [原字段 'fbmSalesQuantity']
                            "fbm_product_sales_qty": 0,
                            # 商品销售总数量 [原字段 'totalSalesQuantity']。 product_sales_qty = fba_product_sales_qty + fbm_product_sales_qty。
                            "product_sales_qty": 34,
                            # 亚马逊多渠道配送（MCF）的商品数量 [原字段 'mcFbaFulfillmentFeesQuantity']
                            "fba_mcf_fulfillment_qty": 0,
                            # FBA 补发或换货发出的商品数量，不含补换货退回量 [原字段 'reshipFbaProductSalesQuantity']
                            "fba_reshipment_qty": 1,
                            # FBM 补发或换货发出的商品数量，不含补换货退回量 [原字段 'reshipFbmProductSalesQuantity']
                            "fbm_reshipment_qty": 0,
                            # FBA 退货后重新入库且可售的商品数量 [原字段 'fbaReturnsSaleableQuantity']
                            "fba_returns_saleable_qty": 0,
                            # 领星利润报表返回的商品成本净数量（带正负号），非 SDK 计算。已发放记录可按以下公式核对 [原字段 'cgQuantity']。 cost_of_goods_qty = - fba_product_sales_qty - fbm_product_sales_qty - fba_mcf_fulfillment_qty - fba_reshipment_qty - fbm_reshipment_qty + fba_returns_saleable_qty
                            "cost_of_goods_qty": 0,
                            # 领星利润报表返回的商品成本数量绝对值合计，各项数量按绝对值相加，发出和退回不相互抵销，用作采购均价的数量分母 [原字段 'cgAbsQuantity']。已发放（Disbursed）记录按以下公式核对，结果精确相等；已推迟（Deferred）记录可能不相等，以接口返回值为准。cost_of_goods_abs_qty = fba_product_sales_qty + fbm_product_sales_qty + fba_mcf_fulfillment_qty + fba_reshipment_qty + fbm_reshipment_qty + fba_returns_saleable_qty。
                            "cost_of_goods_abs_qty": 0,
                            # 领星按报表配置计算的毛利润金额。可用平台收入、平台支出与合计成本按原符号相加核对，以接口返回值为准 [原字段 'grossProfit']。gross_profit ≈ platform_income + platform_expenses + cost_of_goods
                            "gross_profit": -91.09,
                            # 领星利润报表返回的毛利率。收入合计非零时，约等于毛利润除以收入合计的绝对值；以接口返回值为准 [原字段 'grossRate']。gross_profit_margin ≈ gross_profit / abs(total_income)
                            "gross_profit_margin": -0.1055,
                            # 领星利润报表返回的投资回报率。已发放按平台支出与合计成本的绝对值之和核对，已推迟按平台支出的绝对值核对；以接口返回值为准。已发放（Disbursed）：roi ≈ gross_profit / (abs(platform_expenses) + abs(cost_of_goods))；已推迟（Deferred）：roi ≈ gross_profit / abs(platform_expenses)
                            "roi": -0.0945,
                            # 按领星利润报表口径统计的 FBA 补发或换货退回商品件数。 [原字段 'reshipFbaProductSaleRefundsQuantity']
                            "fba_reshipment_returned_qty": 0,
                            # 按领星利润报表口径统计的 FBM 补发或换货退回商品件数。 [原字段 'reshipFbmProductSaleRefundsQuantity']
                            "fbm_reshipment_returned_qty": 0,
                            # FBA 与 FBM 补发或换货的发出件数和退回件数之和，不是净出库件数。 [原字段 'totalReshipQuantity']。 total_reshipment_qty = fba_reshipment_qty + fbm_reshipment_qty + fba_reshipment_returned_qty + fbm_reshipment_returned_qty
                            "total_reshipment_qty": 1,
                            # 商品退款件数，按领星利润报表口径统计。不是退款订单数，也不是 FBA 实物退货量。 [原字段 'refundsQuantity']
                            "total_refunds_qty": 3,
                            # 商品退款率，以小数表示，0.05 表示 5%。可用商品退款件数除以商品销量、多渠道销量与补（换）货合计件数之和近似核对，以接口返回值为准。 [原字段 'refundsRate']。 total_refunds_rate ≈ total_refunds_qty / (product_sales_qty + fba_mcf_fulfillment_qty + total_reshipment_qty)
                            "total_refunds_rate": 0.0857,
                            # 领星利润报表中归为不可售的 FBA 退货商品件数。 [原字段 'fbaReturnsUnsaleableQuantity']
                            "fba_returns_unsaleable_qty": 0,
                            # FBA 商品退货总件数，为可售与不可售退货件数之和，不是退款件数或退货订单数。 [原字段 'fbaReturnsQuantity']。 fba_returns_qty = fba_returns_saleable_qty + fba_returns_unsaleable_qty
                            "fba_returns_qty": 0,
                            # FBA 商品退货率，以小数表示，0.05 表示 5%。可用 FBA 退货件数除以商品销量与亚马逊多渠道配送（MCF）销量之和近似核对，以接口返回值为准。 [原字段 'fbaReturnsQuantityRate']。 fba_returns_rate ≈ fba_returns_qty / (product_sales_qty + fba_mcf_fulfillment_qty)
                            "fba_returns_rate": 0.0,
                            # 本条利润报表记录的币种代码，例如 USD、EUR、JPY。
                            "currency_code": 'USD',
                            # 币种的显示符号或文本，例如 $、CA$、JP¥，不能用来唯一识别币种。 [原字段 'currencyIcon']
                            "currency_symbol": '$',
                            # 本条利润报表记录的交易状态码，如 Disbursed、Deferred；不是查询条件，也不表示银行到账状态。
                            "transaction_status": 'Disbursed',
                            # 交易状态的显示文字，如已发放、已推迟，以接口返回为准。
                            "transaction_status_desc": '已发放',
                            # 领星返回的延迟结算子状态码，已发放记录也可能有值。
                            "deferred_settlement_status": 'Disbursed',
                            # 延迟结算子状态的显示文字，可能为空字符串。
                            "deferred_settlement_status_desc": '',
                            # 领星返回的延迟结算相关金额，已发放记录也可能非零，不表示待发放余额。接口未返回此字段时默认为 0.0。
                            "deferred_settlement": 0.0,
                            # 领星利润报表返回的结算小计，不表示银行到账金额。接口未返回此字段时默认为 0.0。
                            "settlement_subtotal": 0.0,
                            # 领星返回的本地报表归属日期。合法完整日期保留原日期；原值仅有年月时，以该月第一天表示。不代表实际结算日，也不保证落在查询日期范围内。
                            "report_date_loc": '2026-10-20',
                            # 领星返回的本地报告时间；返回 null 时转为空字符串。
                            "report_time_loc": '',
                            # 领星返回的本地报告起始时间；返回 null 时转为空字符串，不用查询开始日期补齐。
                            "report_start_time_loc": '',
                            # 领星返回的本地报告结束时间；返回 null 时转为空字符串，不用查询结束日期补齐。
                            "report_end_time_loc": '',
                            # 记录 ID，不作为业务唯一键。
                            "id": '4054747431055313138302553600314408135829958994094830721719763773938826255100',
                            # 关联的领星店铺 ID 列表；显式 null 或空字符串转为空列表。
                            "sids": [10001],
                            # 关联的领星店铺名称列表；字符串输入转为单元素列表 [原字段 'storeName']
                            "seller_names": ['示例店铺'],
                            # 关联站点的国家或地区中文名称列表；字符串输入转为单元素列表 [原字段 'country']
                            "countries": ['美国'],
                            # 关联站点的国家或地区代码列表，保留接口原值；字符串输入转为单元素列表 [原字段 'countryCode']
                            "country_codes": ['US'],
                            # 关联的 ASIN 列表；显式 null 或空字符串转为空列表。
                            "asins": ['A0AAA0AAAA'],
                            # 领星本地商品 ID [原字段 'pid']
                            "lsku_id": 10001,
                            # 领星本地 SKU [原字段 'localSku']
                            "lsku": 'LOCAL0001',
                            # 领星本地商品名称；显式 null 转为空字符串 [原字段 'localName']
                            "product_name": '示例商品',
                            # 领星本地产品型号；显式 null 转为空字符串 [原字段 'model']
                            "product_model": '示例',
                            # 领星本地产品分类名称；显式 null 转为空字符串 [原字段 'categoryName']
                            "category_name": '',
                            # 领星本地产品品牌名称；显式 null 转为空字符串 [原字段 'brandName']
                            "brand_name": '品牌名称',
                            # 商品标题；显式 null 转为空字符串 [原字段 'itemName']
                            "title": 'Example product',
                            # 商品缩略图链接；显式 null 转为空字符串 [原字段 'smallImageUrl']
                            "thumbnail_url": 'https://example.test/image.jpg',
                            # 商品开发负责人姓名；显式 null 转为空字符串 [原字段 'productDeveloperRealname']
                            "developer_name": '',
                            # 商品负责人姓名列表；显式 null 或空字符串转为空列表 [原字段 'principalRealname']
                            "operator_names": ['黑小黑'],
                            # 商品标签 ID 列表；显式 null 或空字符串转为空列表 [原字段 'listingTagIds']
                            "tag_ids": [10001],
                        },
                    ],
                }
        """
        url = route.INCOME_STATEMENT_LSKUS
        # 构建参数
        args = {
            "start_date": start_date,
            "end_date": end_date,
            "mids": mids,
            "sids": sids,
            "query_dimension": query_dimension,
            "transaction_status": transaction_status,
            "summarize": summarize,
            "currency_code": currency_code,
            "search_field": None if search_value is None else "local_sku",
            "search_value": search_value,
            "offset": offset,
            "length": length,
        }
        try:
            p = param.IncomeStatementExt.model_validate(args)
        except Exception as err:
            raise errors.InvalidParametersError(err, url, args) from err

        # 发送请求
        data = await self._request_with_sign("POST", url, body=p.model_dump_params())
        return schema.IncomeStatementLskus.model_validate(data)
