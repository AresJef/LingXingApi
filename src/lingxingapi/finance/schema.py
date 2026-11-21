# -*- coding: utf-8 -*-
from __future__ import annotations

from collections.abc import Iterable
from typing import Optional
from cytimes import parse as _parse
from pydantic import AliasChoices, BaseModel, Field, field_validator, model_validator
from lingxingapi import utils
from lingxingapi.base.schema import ResponseV1, ResponseV1TraceId, FlattenDataRecords
from lingxingapi.fields import IntOrNone2Zero, FloatOrNone2Zero, StrOrNone2Blank


# 用户自定义费用管理 --------------------------------------------------------------------------------------------------------------
# . User Fee Types
class UserFeeType(BaseModel):
    """用户自定义费用类型"""

    # 序号 [原字段 'sort']
    seq: int = Field(
        description="排序序号 [原字段 'sort']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="sort",
    )
    # 费用类型ID [原字段 'id']
    fee_type_id: int = Field(
        description="费用类型ID [原字段 'id']",
        examples=[1000001],
        # - - - - - - - - - -
        validation_alias="id",
    )
    # 费用类型名称 [原字段 'name']
    fee_type_name: str = Field(
        description="费用类型名称 [原字段 'name']",
        examples=["示例费用类型"],
        # - - - - - - - - - -
        validation_alias="name",
    )
    # 备用ID
    fpoft_id: str = Field(
        description="备用ID",
        examples=["300000000000000001"],
    )


class UserFeeTypes(ResponseV1):
    """用户自定义费用类型列表"""

    message: Optional[StrOrNone2Blank] = Field(
        description="提示信息，兼容msg；同时提供时优先使用message，None沿用默认成功提示",
        examples=["操作成功"],
        # - - - - - - - - - -
        default=None,
        validation_alias=AliasChoices("message", "msg"),
    )
    data: list[UserFeeType] = Field(
        description="用户自定义费用类型列表",
        examples=[
            [
                {
                    "seq": 0,
                    "fee_type_id": 1000001,
                    "fee_type_name": "示例费用类型",
                    "fpoft_id": "300000000000000001",
                },
            ],
        ],
    )


# 亚马逊交易数据 -----------------------------------------------------------------------------------------------------------------
# . Transactions
class Transaction(BaseModel):
    """跨财务事件族的金额明细行；关联数量和金额角色需按事件及结构分支解释。"""

    # 已确认字段 -------------------------------------------------------
    record_id: int = Field(
        description=(
            "领星记录编号 [原字段 'id']；"
            "官方标注为非唯一键，仅用于辅助查询与排查，不作为明细去重或更新匹配依据。"
        ),
        examples=[26],
        # - - - - - - - - - -
        validation_alias="id",
    )

    record_md5: str = Field(
        description=(
            "领星记录 MD5 标识 [原字段 'md5']；"
            "保留接口原值，生成规则未明确，不作为全局唯一键或整行内容校验依据。"
        ),
        examples=["aaaaaaaaaaa_aa000a0aaa0aa0000000aa0000000a77"],
        # - - - - - - - - - -
        validation_alias="md5",
    )

    transaction_key: str = Field(
        description=(
            "领星交易明细记录键 [原字段 'uniqueKey']；"
            "根据已验证数据，由 "
            "seller_id + "
            "financial_event_group_id + "
            "event_type + "
            "'EventList' + "
            "record_md5"
            " 无分隔拼接；"
            "官方说明 ServiceFee 在账单 Closed 前可导致键变化，Closed 后保持不变；"
            "对于 event_type 为 ServiceFee 的记录，建议先完整获取并校验指定范围内的全部数据，再在同一数据库事务中删除本地同范围的旧记录并写入新数据，避免记录键变化造成旧数据残留；"
            '接口请求使用 eventType="ServiceFeeEventList" 获取此类记录，返回数据中的 eventType 为 "ServiceFee"。'
        ),
        examples=[
            "AA0AAAAA0A0BYAAAAaA0aAAAaAAA0aAaAaaAAAAaA0aAaaAA00A-AAcNShipmentEventListaaaaaaaaaaa_aa000a0aaa0aa0000000aa0000000a77"
        ],
        # - - - - - - - - - -
        validation_alias="uniqueKey",
    )

    event_type: str = Field(
        description="财务事件类型，用于确定明细的解释背景 [原字段 'eventType']。",
        examples=["Shipment"],
        # - - - - - - - - - -
        validation_alias="eventType",
    )

    event_list_level1: str = Field(
        description=(
            "领星展开结果中的第一级列表标签 [原字段 'level1']；"
            "需结合事件类型（event_type）解释，不表示事件子类型，可为空字符串。"
        ),
        examples=["ShipmentItemList"],
        # - - - - - - - - - -
        validation_alias="level1",
    )

    event_list_level2: str = Field(
        description=(
            "领星展开结果中的第二级列表标签 [原字段 'level2']；"
            "需结合事件类型（event_type）及第一级列表标签（event_list_level1）解释，可为空字符串；"
            "列表层级可能省略中间列表，不代表亚马逊原始 JSON 的完整路径或深度。"
        ),
        examples=["ItemChargeList"],
        # - - - - - - - - - -
        validation_alias="level2",
    )

    event_detail_type: str = Field(
        description=(
            "事件明细类型，用于区分当前明细的业务类别 [原字段 'type']；"
            "需结合事件类型（event_type）及列表标签（event_list_level1、event_list_level2）解释。"
        ),
        examples=["Principal"],
        # - - - - - - - - - -
        validation_alias="type",
    )

    account_type: str = Field(
        description=(
            "明细所属的财务账户类别 [原字段 'accountType']；"
            "与事件类型（event_type）为交叉分类关系，不能相互推导。"
        ),
        examples=["Standard"],
        # - - - - - - - - - -
        validation_alias="accountType",
    )

    event_transaction_type: str = Field(
        description=(
            "财务事件的交易类型 [原字段 'transactionType']；"
            "需结合事件类型（event_type）解释，可为空字符串。"
            "不要单凭此字段再次翻转金额符号。"
        ),
        examples=["Charge"],
        # - - - - - - - - - -
        validation_alias="transactionType",
    )

    event_fee_type: str = Field(
        description=(
            "财务事件的费用类型 [原字段 'feeType']；"
            "需结合事件类型（event_type）解释，可为空字符串。"
            "与事件明细类型（event_detail_type）分别保留，不相互补填。"
        ),
        examples=["RunLightningDealFee"],
        # - - - - - - - - - -
        validation_alias="feeType",
    )

    event_debt_recovery_type: str = Field(
        description=(
            "财务事件的债务回收类型 [原字段 'debtRecoveryType']；"
            "需结合事件类型（event_type）解释，可为空字符串。"
        ),
        examples=["DebtPaymentLevel2Failure"],
        # - - - - - - - - - -
        validation_alias="debtRecoveryType",
    )

    source_business_event_type: str = Field(
        description=(
            "源业务事件类型 [原字段 'sourceBusinessEventType']；"
            "需结合事件类型（event_type）解释，可为空字符串。"
            "推测来源为亚马逊 LoanServicingEvent.SourceBusinessEventType。"
        ),
        examples=[""],
        # - - - - - - - - - -
        validation_alias="sourceBusinessEventType",
    )

    event_business_object_type: str = Field(
        description=(
            "财务事件关联的业务对象类型 [原字段 'businessObjectType']；"
            "需结合事件类型（event_type）解释，可为空字符串。"
            "推测来源为亚马逊 PayWithAmazonEvent.BusinessObjectType。"
        ),
        examples=[""],
        # - - - - - - - - - -
        validation_alias="businessObjectType",
    )

    tax_collection_model: str = Field(
        description=(
            "税款征收模式 [原字段 'taxCollectionModel']；"
            "MarketplaceFacilitator 表示亚马逊代卖家预扣并缴纳税款；Standard 表示税款付给卖家，亚马逊不代缴。"
            "可为空字符串，空值不表示 Standard 或税额为零。"
        ),
        examples=["Standard"],
        # - - - - - - - - - -
        validation_alias="taxCollectionModel",
    )

    fulfillment_channel: str = Field(
        description="履约或配送方式标签 [原字段 'fulfillment']",
        examples=["FBA"],
        # - - - - - - - - - -
        validation_alias="fulfillment",
    )

    # 店铺、账户及市场 -------------------------------------------------------
    sid: int = Field(
        description="领星店铺 ID。",
        examples=[10001],
    )

    seller_id: str = Field(
        description="Amazon 卖家账户标识 [原字段 'sellerId']",
        examples=["AA0AAAAA0A0BY"],
        # - - - - - - - - - -
        validation_alias="sellerId",
    )

    seller_name: str = Field(
        description="领星店铺显示名称 [原字段 'storeName']",
        examples=["000-AI"],
        # - - - - - - - - - -
        validation_alias="storeName",
    )

    company_id: int = Field(
        description="记录所属的公司上下文标识 [原字段 'companyId']；0 的业务含义未明确，按接口原值保留。",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="companyId",
    )

    marketplace_id: str = Field(
        description="Amazon 市场标识 [原字段 'marketplaceId']",
        examples=["A0AA0000AAAAE1"],
        # - - - - - - - - - -
        validation_alias="marketplaceId",
    )

    marketplace: str = Field(
        description="Amazon 市场显示名称 [原字段 'marketplaceName']",
        examples=["Amazon.de"],
        # - - - - - - - - - -
        validation_alias="marketplaceName",
    )

    country_code: str = Field(
        description="记录所属国家或地区的代码 [原字段 'countryCode']",
        examples=["DE"],
        # - - - - - - - - - -
        validation_alias="countryCode",
    )

    # 事件分类、金额及记账时间 -------------------------------------------------------
    currency_code: str = Field(
        description="本行金额的币种代码 [原字段 'currencyCode']",
        examples=["EUR"],
        # - - - - - - - - - -
        validation_alias="currencyCode",
    )

    amount: float = Field(
        description="本行带符号金额；不能无条件跨行相加 [原字段 'currencyAmount']",
        examples=[15.0],
        # - - - - - - - - - -
        validation_alias="currencyAmount",
    )

    amount_desc: str = Field(
        description="金额或相关业务说明 [原字段 'amountDescription']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="amountDescription",
    )

    quantity: int = Field(
        description="本行关联的数量；可能在多个金额行重复，不能按行累加为销量",
        examples=[1],
    )

    posted_time_utc: str = Field(
        description="财务记账或结算时间，以 UTC 表示 [原字段 'postedDate']",
        examples=["2026-10-07T21:58:08Z"],
        # - - - - - - - - - -
        validation_alias="postedDate",
    )

    posted_time_loc: str = Field(
        description="财务记账或结算时间，以站点当地时间表示 [原字段 'postedDateLocale']",
        examples=["2026-10-07T23:58:08+02:00"],
        # - - - - - - - - - -
        validation_alias="postedDateLocale",
    )

    # 结算组及状态 -------------------------------------------------------
    settlement_id: IntOrNone2Zero = Field(
        description=(
            "亚马逊结算报告的 Settlement ID [原字段 'settlementId']；"
            "null 或空字符串转为 0，与领星结算编号（settlement_number）分别保留。"
        ),
        examples=[19],
        # - - - - - - - - - -
        validation_alias="settlementId",
    )

    settlement_number: str = Field(
        description=(
            "领星结算编号 [原字段 'fid']；"
            "同一编号可关联多条财务明细，不作为交易明细唯一标识。"
        ),
        examples=["0A0AA0A0AAAAI"],
        # - - - - - - - - - -
        validation_alias="fid",
    )

    financial_event_group_id: str = Field(
        description=(
            "财务事件组标识，同组可关联多条财务明细 [原字段 'financialEventGroupId']；"
            "推测对应亚马逊 FinancialEventGroup.FinancialEventGroupId。"
        ),
        examples=["AAAAaA0aAAAaAAA0aAaAaaAAAAaA0aAaaAA00A-AAcN"],
        # - - - - - - - - - -
        validation_alias="financialEventGroupId",
    )

    processing_status: str = Field(
        description=(
            "结算账单的处理及对账状态，可随时间变化 [原字段 'processingStatus']；"
            "不等同于资金转账状态（fund_transfer_status）。"
        ),
        examples=["Closed"],
        # - - - - - - - - - -
        validation_alias="processingStatus",
    )

    fund_transfer_status: str = Field(
        description=(
            "结算账单的资金转账状态，可随时间变化 [原字段 'fundTransferStatus']；"
            "与账单处理状态（processing_status）分别判断，已结算不代表资金已成功转出。"
        ),
        examples=["Succeeded"],
        # - - - - - - - - - -
        validation_alias="fundTransferStatus",
    )

    # 业务关联标识 -------------------------------------------------------
    business_reference_id: StrOrNone2Blank = Field(
        description=(
            "领星返回的业务关联标识 [原字段 'amazonOrderId']；"
            "需结合事件类型（event_type）解释，可为订单号、广告发票号或移除订单关联标识，可为空字符串。"
            "不统一等同于亚马逊订单号。"
        ),
        examples=["000-0000000-0000024"],
        # - - - - - - - - - -
        validation_alias="amazonOrderId",
    )

    seller_order_id: StrOrNone2Blank = Field(
        description=(
            "卖方订单关联标识 [原字段 'sellerOrderId']；"
            "与业务关联标识（business_reference_id）分别保留，可为空字符串。"
        ),
        examples=["000-0000000-0000024"],
        # - - - - - - - - - -
        validation_alias="sellerOrderId",
    )

    merchant_order_id: StrOrNone2Blank = Field(
        description=(
            "商家订单关联标识 [原字段 'merchantOrderId']；"
            "移除事件中可用于关联商家移除订单，可为空字符串。"
            "与事件订单标识（event_order_id）分别保留，不相互补填。"
        ),
        examples=["AA0aAaa+CK"],
        # - - - - - - - - - -
        validation_alias="merchantOrderId",
    )

    event_order_id: StrOrNone2Blank = Field(
        description=(
            "事件提供的订单标识 [原字段 'orderId']；"
            "需结合事件类型（event_type）解释，移除事件中表示移除货件订单，可为空字符串。"
            "不将其作为订单项标识（order_item_id）的通用父级。"
        ),
        examples=["00000000000021"],
        # - - - - - - - - - -
        validation_alias="orderId",
    )

    event_invoice_id: str = Field(
        description=(
            "财务事件关联的发票标识 [原字段 'invoiceId']；"
            "需结合事件类型（event_type）解释，广告付款事件中用于关联广告发票，可为空字符串。"
            "同一发票可对应多条金额明细，不作为明细唯一键。"
            "与业务关联标识（business_reference_id）分别保留，不相互补填。"
        ),
        examples=["0000000A0AA29"],
        # - - - - - - - - - -
        validation_alias="invoiceId",
    )

    order_item_id: IntOrNone2Zero = Field(
        description=(
            "订单项关联标识 [原字段 'orderItemId']；"
            "订单事件中可用于关联业务关联标识（business_reference_id）所指订单的商品项。"
            "同一订单项可关联多条金额明细，不作为明细唯一键，null 或空字符串转为 0。"
        ),
        examples=[32],
        # - - - - - - - - - -
        validation_alias="orderItemId",
    )

    removal_shipment_item_id: IntOrNone2Zero = Field(
        description=(
            "移除货件商品项标识 [原字段 'removalShipmentItemId']；"
            "移除事件中用于关联事件订单标识（event_order_id）对应货件的商品项，null 或空字符串转为 0。"
            "同一商品项可关联多条金额明细，不作为明细唯一键。"
        ),
        examples=[5],
        # - - - - - - - - - -
        validation_alias="removalShipmentItemId",
    )

    # 订单、商品及项关联 -------------------------------------------------------
    msku: StrOrNone2Blank = Field(
        description="卖家 SKU [原字段 'sellerSku']",
        examples=["000-AA-000-0B-H"],
        # - - - - - - - - - -
        validation_alias="sellerSku",
    )

    lsku: StrOrNone2Blank = Field(
        description="领星本地商品 SKU [原字段 'localSku']",
        examples=["000-AA-000-0B-H"],
        # - - - - - - - - - -
        validation_alias="localSku",
    )

    fnsku: StrOrNone2Blank = Field(
        description="Amazon 履约网络 SKU。",
        examples=["A0000A0AIB"],
    )

    asin: str = Field(
        description="Amazon 商品 ASIN。",
        examples=["A0A0A00A2H"],
    )

    parent_asin: str = Field(
        description=(
            "相关商品 ASIN [原字段 'parentAsin']；"
            "在 Early Reviewer Program 事件中可能指登记商品的 ASIN，不一定是变体父 ASIN。"
        ),
        examples=[""],
        # - - - - - - - - - -
        validation_alias="parentAsin",
    )

    product_name: StrOrNone2Blank = Field(
        description="领星本地配对商品名称 [原字段 'localName']",
        examples=["000-AA-A0A0A00A0J"],
        # - - - - - - - - - -
        validation_alias="localName",
    )

    product_desc: str = Field(
        description="相关商品的描述 [原字段 'productDescription']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="productDescription",
    )

    # 费用、促销及支付计划 -------------------------------------------------------
    business_desc: str = Field(
        description=(
            "业务描述 [原字段 'feeDescription']；"
            "需结合事件类型（event_type）及列表标签（event_list_level1、event_list_level2）解释，可能为商品标题、费用说明或交易／调整类别，可为空字符串。"
        ),
        examples=[
            "000AA Aaaaaaaaaaaaaaa Aaaaaaa- 000+ Aaaaaa, Aaaaaaaaaa a示a AA 000 Aaaaaaaaaaaaaaa Aaaaaaa Aaaaaaaa, 000 AA a例a Aaaa 0000 0000 0000 0000 0000, AaaaAe"
        ],
        # - - - - - - - - - -
        validation_alias="feeDescription",
    )

    fee_reason: str = Field(
        description="费用产生原因，可为空字符串 [原字段 'feeReason']",
        examples=["WeightDimensionChange"],
        # - - - - - - - - - -
        validation_alias="feeReason",
    )

    promotion_id: str = Field(
        description="关联的促销标识 [原字段 'promotionId']",
        examples=["Aaaaaaaaa aaa Aaaa Aaaaaaaa G3"],
        # - - - - - - - - - -
        validation_alias="promotionId",
    )

    deal_id: str = Field(
        description="关联的 Deal 活动标识 [原字段 'dealId']",
        examples=["00a00a00-0a00-00a0-00a0-a0aaa00a0abc"],
        # - - - - - - - - - -
        validation_alias="dealId",
    )

    deal_desc: str = Field(
        description="Deal 活动的内部描述 [原字段 'dealDescription']",
        examples=["示例-0000/00/00 0-00-00-013"],
        # - - - - - - - - - -
        validation_alias="dealDescription",
    )

    coupon_id: str = Field(
        description="关联的优惠券标识 [原字段 'couponId']",
        examples=["0a0aa0a0-a000-0000-aa00-000aa000001l"],
        # - - - - - - - - - -
        validation_alias="couponId",
    )

    coupon_desc: str = Field(
        description="卖家创建优惠券时提供的描述 [原字段 'sellerCouponDescription']",
        examples=["¥000示例示 AAA 000 000AA 例示例示 例示例 0示 A00AAAA0B2"],
        # - - - - - - - - - -
        validation_alias="sellerCouponDescription",
    )

    clip_or_redemption_count: int = Field(
        description=(
            "优惠券领取或核销次数 [原字段 'clipOrRedemptionCount']；"
            "同一优惠券支付事件可在多个金额明细行重复，不能直接逐行累加。"
        ),
        examples=[1],
        # - - - - - - - - - -
        validation_alias="clipOrRedemptionCount",
    )

    payment_event_id: str = Field(
        description=(
            "支付事件标识 [原字段 'paymentEventId']；"
            "同一支付事件可对应多条金额明细，不作为明细唯一键。"
        ),
        examples=["0a0aa0a0-a000-0000-aa00-000aa000000a_0000-00-00_aaaaaaaabm"],
        # - - - - - - - - - -
        validation_alias="paymentEventId",
    )

    enrollment_id: str = Field(
        description=(
            "计划登记标识 [原字段 'enrollmentId']；"
            "推测对应亚马逊 Early Reviewer Program 的登记标识，可为空字符串。"
        ),
        examples=[""],
        # - - - - - - - - - -
        validation_alias="enrollmentId",
    )

    # 税、调整与特定源业务 -------------------------------------------------------
    adjustment_event_id: str = Field(
        description=(
            "调整事件标识 [原字段 'adjustmentEventId']；"
            "可能对应 FBA 清算库存的移除货件调整事件，不作为所有调整事件的通用标识。"
            "可为空字符串。"
        ),
        examples=[""],
        # - - - - - - - - - -
        validation_alias="adjustmentEventId",
    )

    net_co_transaction_id: str = Field(
        description=(
            "库存网络商品互换标识 [原字段 'netCoTransactionId']；"
            "推测对应亚马逊混同库存网络中的商品互换，可为空字符串。"
        ),
        examples=[""],
        # - - - - - - - - - -
        validation_alias="netCoTransactionId",
    )

    safe_t_claim_id: str = Field(
        description="SAFE-T 索赔标识，可为空字符串 [原字段 'safeTClaimId']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="safeTClaimId",
    )

    swap_reason: str = Field(
        description=(
            "库存网络商品互换原因 [原字段 'swapReason']；"
            "推测对应亚马逊混同库存网络中的商品互换，不作为顾客退换货原因使用，可为空字符串。"
        ),
        examples=[""],
        # - - - - - - - - - -
        validation_alias="swapReason",
    )

    reason_code: str = Field(
        description=(
            "财务事件的原因代码 [原字段 'reasonCode']；"
            "需结合事件类型（event_type）解释，可为空字符串。"
        ),
        examples=[""],
        # - - - - - - - - - -
        validation_alias="reasonCode",
    )

    # 记录创建与修改时间 -----------------------------------------------------------
    create_time_cnt: str = Field(
        description="领星记录创建时间 [原字段 'gmtCreate']；时区未确认。",
        examples=["2026-10-08 09:06:01.623"],
        # - - - - - - - - - -
        validation_alias="gmtCreate",
    )

    update_time_cnt: str = Field(
        description="领星记录最近修改时间 [原字段 'gmtModified']；不用于回填财务记账时间。",
        examples=["2026-10-08 09:06:01.623"],
        # - - - - - - - - - -
        validation_alias="gmtModified",
    )


class Transactions(ResponseV1, FlattenDataRecords):
    """亚马逊交易明细列表"""

    data: list[Transaction] = Field(
        description="本页交易明细列表，查询总数量见 total_count [原字段 'data.records']",
        examples=[
            [
                {
                    "record_id": 1480,
                    "record_md5": "aaaaaaaaaaa_00aa0aaa0aa0a000a000000a0a0018b8",
                    "transaction_key": "AA0AAAAA0A5JLAAAAaA0aAAAaAAA0aAaAaaAAAAaA0aAaaAA00A-AFzZShipmentEventListaaaaaaaaaaa_00aa0aaa0aa0a000a000000a0a0018b8",
                    "event_type": "Shipment",
                    "event_list_level1": "ShipmentItemList",
                    "event_list_level2": "ItemFeeList",
                    "event_detail_type": "Commission",
                    "account_type": "Standard",
                    "event_transaction_type": "",
                    "event_fee_type": "",
                    "event_debt_recovery_type": "",
                    "source_business_event_type": "",
                    "event_business_object_type": "",
                    "tax_collection_model": "",
                    "fulfillment_channel": "FBA",
                    "sid": 10005,
                    "seller_id": "AA0AAAAA0A5JL",
                    "seller_name": "000-HN",
                    "company_id": 0,
                    "marketplace_id": "A0AA0000AAAKT8",
                    "marketplace": "Amazon.de",
                    "country_code": "DE",
                    "currency_code": "EUR",
                    "amount": -2.68,
                    "amount_desc": "",
                    "quantity": 1,
                    "posted_time_utc": "2026-10-07T21:58:08Z",
                    "posted_time_loc": "2026-10-07T23:58:08+02:00",
                    "settlement_id": 1326,
                    "settlement_number": "0A0AA0A0AAANZ",
                    "financial_event_group_id": "AAAAaA0aAAAaAAA0aAaAaaAAAAaA0aAaaAA00A-AFzZ",
                    "processing_status": "Closed",
                    "fund_transfer_status": "Succeeded",
                    "business_reference_id": "000-0000000-0001385",
                    "seller_order_id": "000-0000000-0001385",
                    "merchant_order_id": "",
                    "event_order_id": "",
                    "event_invoice_id": "",
                    "order_item_id": 2232,
                    "removal_shipment_item_id": 0,
                    "msku": "000-AA-000-3P-H",
                    "lsku": "000-AA-000-3P-H",
                    "fnsku": "",
                    "asin": "A0A0A00O9B",
                    "parent_asin": "",
                    "product_name": "000-AA-A0A0A00A7Q",
                    "product_desc": "",
                    "business_desc": "000AA Aaaaaaaaaaaaaaa Aaaaaaa- 000+ Aaaaaa, Aaaaaaaaaa a示a AA 000 "
                    "Aaaaaaaaaaaaaaa Aaaaaaa Aaaaaaaa, 000 AA a例a Aaaa 0000 0000 0000 0000 0000, "
                    "AaaaDl",
                    "fee_reason": "",
                    "promotion_id": "",
                    "deal_id": "",
                    "deal_desc": "",
                    "coupon_id": "",
                    "coupon_desc": "",
                    "clip_or_redemption_count": 0,
                    "payment_event_id": "",
                    "enrollment_id": "",
                    "adjustment_event_id": "",
                    "net_co_transaction_id": "",
                    "safe_t_claim_id": "",
                    "swap_reason": "",
                    "reason_code": "",
                    "create_time_cnt": "2026-10-08 09:06:01.623",
                    "update_time_cnt": "2026-10-08 09:06:01.623",
                }
            ]
        ],
    )


# . Settlements
class SettlementIncome(BaseModel):
    """亚马逊结算收入明细"""

    product_sales: float = Field(
        description="商品销售金额 [原字段 'product']",
        examples=[185.77],
        # - - - - - - - - - -
        validation_alias="product",
    )
    shipping_credits: float = Field(
        description="买家运费金额 [原字段 'freight']",
        examples=[1.24],
        # - - - - - - - - - -
        validation_alias="freight",
    )
    giftwrap_credits: float = Field(
        description="包装收入金额 [原字段 'packing']",
        examples=[2.51],
        # - - - - - - - - - -
        validation_alias="packing",
    )
    other: float = Field(
        description="其他收入项金额，保留接口正负号。",
        examples=[31.84],
    )
    tax: float = Field(
        description="收入项税额，保留接口正负号。",
        examples=[112.85],
    )
    total_income: float = Field(
        description="收入合计，以结算币种表示，保留接口正负号 [原字段 'sale']",
        examples=[185.77],
        # - - - - - - - - - -
        validation_alias="sale",
    )


class SettlementRefund(BaseModel):
    """亚马逊结算退费明细"""

    sales_refunds: float = Field(
        description="收入退款金额，保留接口正负号 [原字段 'saleRefund']",
        examples=[-193.11],
        # - - - - - - - - - -
        validation_alias="saleRefund",
    )
    fee_refunds: float = Field(
        description="费用退款 [原字段 'feeRefund']",
        examples=[24.65],
        # - - - - - - - - - -
        validation_alias="feeRefund",
    )
    tax_refunds: float = Field(
        description="税款退款金额，保留接口正负号 [原字段 'tax']",
        examples=[-5.29],
        # - - - - - - - - - -
        validation_alias="tax",
    )
    total_refunds: float = Field(
        description="退款合计，以结算币种表示，保留接口正负号 [原字段 'refund']",
        examples=[-168.46],
        # - - - - - - - - - -
        validation_alias="refund",
    )


class SettlementExpense(BaseModel):
    """亚马逊结算支出明细"""

    amazon_fees: float = Field(
        description="亚马逊费用金额，保留接口正负号 [原字段 'amazon']",
        examples=[-30.5],
        # - - - - - - - - - -
        validation_alias="amazon",
    )
    storage_fees: float = Field(
        description="仓储费用 [原字段 'storage']",
        examples=[-2.65],
        # - - - - - - - - - -
        validation_alias="storage",
    )
    cost_of_advertising: float = Field(
        description="广告费用金额，保留接口正负号 [原字段 'ad']",
        examples=[-2524.12],
        # - - - - - - - - - -
        validation_alias="ad",
    )
    promotion_amt: float = Field(
        description="促销相关金额，保留接口正负号 [原字段 'promotion']",
        examples=[-257.91],
        # - - - - - - - - - -
        validation_alias="promotion",
    )
    other_fees: float = Field(
        description="其他支出项金额，保留接口正负号 [原字段 'other']",
        examples=[-69.88],
        # - - - - - - - - - -
        validation_alias="other",
    )
    total_expense: float = Field(
        description="支出合计，以结算币种表示，保留接口正负号 [原字段 'pay']",
        examples=[-30.5],
        # - - - - - - - - - -
        validation_alias="pay",
    )


class SettlementTransfer(BaseModel):
    """亚马逊结算账单金额组成。"""

    opening_balance: float = Field(
        description="结算期初余额，以结算币种表示 [原字段 'beginningBalanceCurrencyAmount']",
        examples=[-3800.03],
        # - - - - - - - - - -
        validation_alias="beginningBalanceCurrencyAmount",
    )
    current_settlement_amt: float = Field(
        description=(
            "本期结算金额，以结算币种表示 [原字段 'originalTotalCurrencyAmount']；"
            "本期结算="
            "收入+"
            "退款+"
            "支出，"
            "按接口正负号计算，可能存在微小精度或舍入差异。"
        ),
        examples=[155.27],
        # - - - - - - - - - -
        validation_alias="originalTotalCurrencyAmount",
    )
    credit_card_deduction: float = Field(
        description="信用卡扣款金额，以结算币种表示，保留接口正负号 [原字段 'creditCardDeduction']",
        examples=[42.97],
        # - - - - - - - - - -
        validation_alias="creditCardDeduction",
    )
    returned_reserve_amt: float = Field(
        description=(
            "计入本期账单的预留退回金额，以结算币种表示 [原字段 'previousReserveAmount']；"
            "表示账务退回，不代表资金已到账。"
        ),
        examples=[33.98],
        # - - - - - - - - - -
        validation_alias="previousReserveAmount",
    )
    current_reserve_amt: float = Field(
        description="本期预留金额，以结算币种表示，保留接口正负号 [原字段 'currentReserveAmount']",
        examples=[40.04],
        # - - - - - - - - - -
        validation_alias="currentReserveAmount",
    )
    receivable_amt: float = Field(
        description=(
            "应收金额，以结算币种表示 [原字段 'convertedTotalCurrencyAmount']；"
            "应收金额="
            "期初余额+"
            "本期结算+"
            "信用卡扣款+"
            "预留退回+"
            "本期预留，"
            "按接口正负号计算，可能存在微小精度或舍入差异。不等同于外层实际转账金额（Settlement.transfer_amt）。"
        ),
        examples=[155.27],
        # - - - - - - - - - -
        validation_alias="convertedTotalCurrencyAmount",
    )


class SettlementReconciliation(BaseModel):
    """单个月份的结算对账详情。"""

    check_status: str = Field(
        description="对账状态 [原字段 'checkStatus']",
        examples=["未对账"],
        # - - - - - - - - - -
        validation_alias="checkStatus",
    )
    check_user: StrOrNone2Blank = Field(
        description="对账人，null 转为空字符串 [原字段 'checkUser']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="checkUser",
    )
    check_date: StrOrNone2Blank = Field(
        description="对账日期，null 转为空字符串 [原字段 'checkDate']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="checkDate",
    )


class SettlementAccountInfo(BaseModel):
    """结算关联的账户信息。"""

    account_id: int = Field(
        description="账户信息记录编号。 [原字段 'id']",
        examples=[3],
        # - - - - - - - - - -
        validation_alias="id",
    )
    payment_id: IntOrNone2Zero = Field(
        description="关联付款标识 [原字段 'paymentId']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="paymentId",
    )
    is_manual: int = Field(
        description="手动处理标记 [原字段 'isManual']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="isManual",
    )
    is_received: int = Field(
        description="接收标记 [原字段 'isReceived']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="isReceived",
    )
    platform: StrOrNone2Blank = Field(
        description="关联平台信息。",
        examples=[""],
    )
    received_time: StrOrNone2Blank = Field(
        description="接收时间 [原字段 'receivedTime']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="receivedTime",
    )


class Settlement(BaseModel):
    """亚马逊结算汇总。

    以结算币种按接口正负号理解账单金额关系，可能存在精度或舍入差异::

        transfer.current_settlement_amt = (
            income.total_income + refund.total_refunds + expense.total_expense
        )
        transfer.receivable_amt = (
            transfer.opening_balance + transfer.current_settlement_amt
            + transfer.credit_card_deduction + transfer.returned_reserve_amt
            + transfer.current_reserve_amt
        )

    上述应收金额不等同于实际转账金额 transfer_amt；模型不重算或强制校验等式。
    """

    # 店铺与市场 -------------------------------------------------------
    sid: int = Field(
        description="领星店铺 ID。",
        examples=[1158],
    )
    seller_id: str = Field(
        description="Amazon 卖家账户标识 [原字段 'sellerId']",
        examples=["AAAAA0AAAAWR1"],
        # - - - - - - - - - -
        validation_alias="sellerId",
    )
    seller_name: str = Field(
        description="领星店铺显示名称 [原字段 'storeName']",
        examples=["000-BJ"],
        # - - - - - - - - - -
        validation_alias="storeName",
    )
    country_code: str = Field(
        description="记录所属国家或地区的代码 [原字段 'countryCode']",
        examples=["UK"],
        # - - - - - - - - - -
        validation_alias="countryCode",
    )

    # 账单标识与分类 -------------------------------------------------------
    settlement_id: IntOrNone2Zero = Field(
        description="亚马逊结算报告的 Settlement ID [原字段 'settlementId']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="settlementId",
    )
    settlement_number: str = Field(
        description="领星结算编号 [原字段 'id']",
        examples=["0000AAA0KH"],
        # - - - - - - - - - -
        validation_alias="id",
    )
    financial_event_group_id: str = Field(
        description=(
            "财务事件组标识 [原字段 'financialEventGroupId']；"
            "与结算报告标识（settlement_id）分别保留。"
        ),
        examples=["0aaAaAaaa0AaaAAAa0aA0aA0AaaA0aaaaAAaa-a0bi2"],
        # - - - - - - - - - -
        validation_alias="financialEventGroupId",
    )
    account_type: str = Field(
        description="结算账单类型，可为空字符串 [原字段 'accountType']",
        examples=["Standard"],
        # - - - - - - - - - -
        validation_alias="accountType",
    )
    settlement_note: StrOrNone2Blank = Field(
        description="结算备注 [原字段 'comment']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="comment",
    )

    # 结算周期与处理状态 -------------------------------------------------------
    settlement_start_time_loc: str = Field(
        description="结算开始时间，以当地时间表示，保留原时区偏移 [原字段 'financialEventGroupStartLocale']",
        examples=["2026-11-05T03:33:23+00:00"],
        # - - - - - - - - - -
        validation_alias="financialEventGroupStartLocale",
    )
    settlement_end_time_loc: str = Field(
        description="结算结束时间，以当地时间表示，可为空字符串 [原字段 'financialEventGroupEndLocale']",
        examples=["2026-11-05T04:26:51+01:00"],
        # - - - - - - - - - -
        validation_alias="financialEventGroupEndLocale",
    )
    processing_status: str = Field(
        description="结算账单的处理状态 [原字段 'processingStatus']",
        examples=["Open"],
        # - - - - - - - - - -
        validation_alias="processingStatus",
    )

    # 结算币种、金额及构成 -------------------------------------------------------
    settlement_currency_code: str = Field(
        description="应收金额的结算币种代码 [原字段 'originalTotalCurrencyCode']",
        examples=["GBP"],
        # - - - - - - - - - -
        validation_alias="originalTotalCurrencyCode",
    )
    settlement_currency_symbol: str = Field(
        description="结算币种符号 [原字段 'originCurrencyIcon']",
        examples=["￡"],
        # - - - - - - - - - -
        validation_alias="originCurrencyIcon",
    )
    settlement_amt: float = Field(
        description="应收金额，以结算币种（settlement_currency_code）表示 [原字段 'originalTotalCurrencyAmount']",
        examples=[76.9],
        # - - - - - - - - - -
        validation_alias="originalTotalCurrencyAmount",
    )
    settlement_events_amt: float = Field(
        description=(
            "结算事件金额，保留接口原值 [原字段 'financialEventsAmount']；"
            "不与应收金额（settlement_amt）或本期结算金额（transfer.current_settlement_amt）混用。"
        ),
        examples=[155.27],
        # - - - - - - - - - -
        validation_alias="financialEventsAmount",
    )
    income: SettlementIncome = Field(
        description="结算收入明细，金额以结算币种（settlement_currency_code）表示 [原字段 'sale']",
        examples=[
            {
                "product_sales": 0.0,
                "shipping_credits": 0.0,
                "giftwrap_credits": 0.0,
                "other": 0.0,
                "tax": 0.0,
                "total_income": 0.0,
            }
        ],
        # - - - - - - - - - -
        validation_alias="sale",
    )
    refund: SettlementRefund = Field(
        description="结算退款明细，金额以结算币种（settlement_currency_code）表示。",
        examples=[
            {
                "sales_refunds": 0.0,
                "fee_refunds": 0.0,
                "tax_refunds": 0.0,
                "total_refunds": 0.0,
            }
        ],
    )
    expense: SettlementExpense = Field(
        description="结算支出明细，金额以结算币种（settlement_currency_code）表示 [原字段 'pay']",
        examples=[
            {
                "amazon_fees": 0.0,
                "storage_fees": 0.0,
                "cost_of_advertising": 0.0,
                "promotion_amt": 0.0,
                "other_fees": 0.0,
                "total_expense": 0.0,
            }
        ],
        # - - - - - - - - - -
        validation_alias="pay",
    )
    transfer: SettlementTransfer = Field(
        description=(
            "结算账单的金额组成，以结算币种（settlement_currency_code）表示；"
            "与实际转账金额（transfer_amt）分别保留。"
        ),
        examples=[
            {
                "opening_balance": 0.0,
                "current_settlement_amt": 0.0,
                "credit_card_deduction": 0.0,
                "returned_reserve_amt": 0.0,
                "current_reserve_amt": 0.0,
                "receivable_amt": 0.0,
            }
        ],
        # - - - - - - - - - -
        validation_alias="transfer",
    )

    # 资金转账 -------------------------------------------------------
    transfer_status: str = Field(
        description=(
            "结算账单的资金转账状态 [原字段 'fundTransferStatus']；"
            "与账单处理状态（processing_status）及到账确认结果分别判断。"
        ),
        examples=["Unknown"],
        # - - - - - - - - - -
        validation_alias="fundTransferStatus",
    )
    transfer_currency_code: str = Field(
        description="实际转账币种代码，可为空字符串 [原字段 'convertedTotalCurrencyCode']",
        examples=["EUR"],
        # - - - - - - - - - -
        validation_alias="convertedTotalCurrencyCode",
    )
    transfer_currency_symbol: StrOrNone2Blank = Field(
        description="转账币种符号 [原字段 'convertCurrencyIcon']",
        examples=["€"],
        # - - - - - - - - - -
        validation_alias="convertCurrencyIcon",
    )
    transfer_amt: float = Field(
        description="实际转账金额，以转账币种（transfer_currency_code）表示 [原字段 'convertedTotalCurrencyAmount']",
        examples=[6343.27],
        # - - - - - - - - - -
        validation_alias="convertedTotalCurrencyAmount",
    )
    transfer_to_settlement_amt: float = Field(
        description="转账金额折算为结算币种（settlement_currency_code）后的金额 [原字段 'convertedTotalCurrencyAmountToOrigin']",
        examples=[6343.27],
        # - - - - - - - - - -
        validation_alias="convertedTotalCurrencyAmountToOrigin",
    )
    remittance_rate: float = Field(
        description=(
            "汇款比率 [原字段 'remittanceRate']；"
            "按接口原值使用，不作为币种兑换汇率。"
        ),
        examples=[0.619316],
        # - - - - - - - - - -
        validation_alias="remittanceRate",
    )
    transfer_time_utc: str = Field(
        description=(
            "资金转账时间，以 UTC 表示，可为空字符串 [原字段 'fundTransferDate']；"
            "不表示银行确认到账时间。"
        ),
        examples=["2026-11-05T02:11:11Z"],
        # - - - - - - - - - -
        validation_alias="fundTransferDate",
    )
    transfer_time_loc: str = Field(
        description=(
            "资金转账时间，以当地时间表示，可为空字符串 [原字段 'fundTransferDateLocale']；"
            "不表示银行确认到账时间。"
        ),
        examples=["2026-11-04T18:11:11-08:00"],
        # - - - - - - - - - -
        validation_alias="fundTransferDateLocale",
    )
    trace_number: str = Field(
        description="结算追踪编号，可为空字符串 [原字段 'traceId']",
        examples=["AAA00AAA0AAAAMYS"],
        # - - - - - - - - - -
        validation_alias="traceId",
    )
    bank_account_last_digits: StrOrNone2Blank = Field(
        description="银行账户尾号，保留前导零，可为空字符串 [原字段 'accountTail']",
        examples=["013"],
        # - - - - - - - - - -
        validation_alias="accountTail",
    )

    # 对账与到账关联 -------------------------------------------------------
    reconciliation_result: str = Field(
        description="结算账单的对账结果 [原字段 'reconciliationResult']",
        examples=["未对账"],
        # - - - - - - - - - -
        validation_alias="reconciliationResult",
    )
    reconciliation_result_map: dict[str, SettlementReconciliation] = Field(
        description=(
            "按月份索引的对账详情，字典键解析并格式化为完整日期字符串（YYYY-MM-DD） "
            "[原字段 'reconciliationResultMap']"
        ),
        examples=[
            {
                "2026-10-01": {
                    "check_status": "未对账",
                    "check_user": "",
                    "check_date": "",
                },
                "2026-11-01": {
                    "check_status": "未对账",
                    "check_user": "",
                    "check_date": "",
                },
            }
        ],
        # - - - - - - - - - -
        validation_alias="reconciliationResultMap",
    )
    settlement_account_info: Optional[SettlementAccountInfo] = Field(
        description="结算关联的账户信息 [原字段 'accountInfo']",
        examples=[
            {
                "account_id": 3,
                "payment_id": 0,
                "is_manual": 1,
                "is_received": 1,
                "platform": "",
                "received_time": "",
            }
        ],
        # - - - - - - - - - -
        validation_alias="accountInfo",
    )

    # 结算文件 -------------------------------------------------------
    settlement_file_bucket: str = Field(
        description="结算文件的存储桶标识，可为空字符串 [原字段 'bucket']",
        examples=["aa-aaaaaaa-aaaa-aab"],
        # - - - - - - - - - -
        validation_alias="bucket",
    )
    settlement_file_key: str = Field(
        description="结算文件在存储桶内的对象键，可为空字符串，不是完整下载 URL [原字段 's3FileKey']",
        examples=[
            "A0AAAAAAAAA0AA/aaaa_aaaaaaaaaa_aaaaaa/aaaa0.aaaaa.0.0.aa.0000000a-a000-0000-0a0a-aaa0aa0aa000.A000A0AAAAA0A0.0000.bni"
        ],
        # - - - - - - - - - -
        validation_alias="s3FileKey",
    )

    @field_validator("reconciliation_result_map", mode="after")
    @classmethod
    def _validate_reconciliation_result_map(
        cls, v: dict[str, SettlementReconciliation]
    ) -> dict[str, SettlementReconciliation]:
        """将对账月份键格式化为完整日期，拒绝转换后的重复键。

        缺省日期分量沿用 DEFAULT_DATE；月份输入补1日，完整日期保留实际日。
        沿用cytimes的宽松解析，不另加严格月份或日历格式限制。

        Args:
            v: 已完成字典及月度对账子模型校验的字段值。

        Returns:
            dict[str, SettlementReconciliation]: 日期键格式化后的对账字典。

        Raises:
            ValueError: 日期无法解析，或不同原始键格式化后发生冲突。
        """
        result: dict[str, SettlementReconciliation] = {}
        for key, value in v.items():
            date = _parse(key, default=utils.DEFAULT_DATE).strftime("%Y-%m-%d")
            if date in result:
                raise ValueError("对账月份键格式化后重复，无法保留全部月份项")
            result[date] = value
        return result


class Settlements(ResponseV1, FlattenDataRecords):
    """亚马逊结算汇总列表"""

    data: list[Settlement] = Field(
        description="亚马逊结算汇总记录列表。 [原字段 'data.records']",
        examples=[
            [
                {
                    "sid": 1160,
                    "seller_id": "AAAAA0AAAAWR1",
                    "seller_name": "000-BA",
                    "country_code": "DE",
                    "settlement_id": 4205,
                    "settlement_number": "0AA0AAA0AA71X",
                    "financial_event_group_id": "0AaAaAaAAaAAaaaaAAAAA0aaaaaaAAAA0Aa0aaAaVF7",
                    "account_type": "Standard",
                    "settlement_note": "",
                    "settlement_start_time_loc": "2025-12-11T04:19:22+01:00",
                    "settlement_end_time_loc": "2025-12-15T04:22:08+01:00",
                    "processing_status": "Closed",
                    "settlement_currency_code": "EUR",
                    "settlement_currency_symbol": "€",
                    "settlement_amt": 5632.26,
                    "settlement_events_amt": 5632.26,
                    "income": {
                        "product_sales": 9135.94,
                        "shipping_credits": 171.4,
                        "giftwrap_credits": 0.0,
                        "other": -183.06,
                        "tax": 8.32,
                        "total_income": 9132.6,
                    },
                    "refund": {
                        "sales_refunds": -433.46,
                        "fee_refunds": 62.05,
                        "tax_refunds": 0.0,
                        "total_refunds": -371.41,
                    },
                    "expense": {
                        "amazon_fees": -2616.62,
                        "storage_fees": 0.0,
                        "cost_of_advertising": -512.31,
                        "promotion_amt": 0.0,
                        "other_fees": 0.0,
                        "total_expense": -3128.93,
                    },
                    "transfer": {
                        "opening_balance": 0.0,
                        "current_settlement_amt": 5632.26,
                        "credit_card_deduction": 0.0,
                        "returned_reserve_amt": 0.0,
                        "current_reserve_amt": 0.0,
                        "receivable_amt": 5632.26,
                    },
                    "transfer_status": "Succeeded",
                    "transfer_currency_code": "EUR",
                    "transfer_currency_symbol": "€",
                    "transfer_amt": 5632.26,
                    "transfer_to_settlement_amt": 5632.26,
                    "remittance_rate": 0.61672,
                    "transfer_time_utc": "2025-12-15T03:22:08Z",
                    "transfer_time_loc": "2025-12-15T04:22:08+01:00",
                    "trace_number": "AAA000A000AAAAAA0AA0AAAAAA11IQ",
                    "bank_account_last_digits": "045",
                    "reconciliation_result": "未对账",
                    "reconciliation_result_map": {
                        "2025-12-01": {
                            "check_status": "未对账",
                            "check_user": "",
                            "check_date": "",
                        }
                    },
                    "settlement_account_info": {
                        "account_id": 3,
                        "payment_id": 0,
                        "is_manual": 1,
                        "is_received": 1,
                        "platform": "",
                        "received_time": "",
                    },
                    "settlement_file_bucket": "aa-aaaaaaa-aaaa-aab",
                    "settlement_file_key": "AAAAA0AAAAAA0/aaaa_aaaaaaaaaa_aaaaaa/aaaa0.aaaaa.0.0.aa.aaaa0a0a-a000-000a-a00a-00a00000a000.A0A0AAA0AAAAAA.0000.crj",
                }
            ]
        ],
    )


# . Settlement Variances
class ShipmentSettlement(BaseModel):
    """亚马逊发货与结算差异"""

    # 店铺与销售背景 -------------------------------------------------------
    sid: int = Field(
        description="领星店铺 ID。",
        examples=[1203],
    )
    seller_id: str = Field(
        description="Amazon 卖家账户标识 [原字段 'sellerId']",
        examples=["A0AAA0AAAAAAC"],
        # - - - - - - - - - -
        validation_alias="sellerId",
    )
    seller_name: str = Field(
        description="领星店铺显示名称 [原字段 'sellerName']",
        examples=["000-AZ"],
        # - - - - - - - - - -
        validation_alias="sellerName",
    )
    country_code: str = Field(
        description="记录所属国家或地区代码 [原字段 'countryCode']",
        examples=["UK"],
        # - - - - - - - - - -
        validation_alias="countryCode",
    )
    sales_channel: str = Field(
        description="销售渠道 [原字段 'salesChannel']",
        examples=["Amazon.co.uk"],
        # - - - - - - - - - -
        validation_alias="salesChannel",
    )

    # 订单及订单时间 -------------------------------------------------------
    amazon_order_id: str = Field(
        description="Amazon 销售订单编号 [原字段 'amazonOrderId']",
        examples=["000-0000000-0002914"],
        # - - - - - - - - - -
        validation_alias="amazonOrderId",
    )
    merchant_order_id: StrOrNone2Blank = Field(
        description="卖家提供的自定义订单编号 [原字段 'merchantOrderId']",
        examples=["A000-0000000-0000001"],
        # - - - - - - - - - -
        validation_alias="merchantOrderId",
    )
    purchase_time_loc: StrOrNone2Blank = Field(
        description="下单时间，保留本地时间原文 [原字段 'purchaseDateLocale']",
        examples=["2026-10-07 07:27:31"],
        # - - - - - - - - - -
        validation_alias="purchaseDateLocale",
    )
    payment_time_loc: StrOrNone2Blank = Field(
        description="付款时间，保留本地时间原文 [原字段 'paymentsDateLocale']",
        examples=["2026-10-09 23:46:00"],
        # - - - - - - - - - -
        validation_alias="paymentsDateLocale",
    )

    # 配送与物流 -------------------------------------------------------
    shipment_id: str = Field(
        description="订单配送编号，区别于 FBA 入库货件编号 [原字段 'shipmentId']",
        examples=["AaAaaaAaI"],
        # - - - - - - - - - -
        validation_alias="shipmentId",
    )
    shipment_item_id: str = Field(
        description="订单配送明细编号，不等同于订单商品项编号 [原字段 'shipmentItemId']",
        examples=["A00AaAA0A00AB"],
        # - - - - - - - - - -
        validation_alias="shipmentItemId",
    )
    fulfillment_channel: str = Field(
        description="履约渠道（配送方式）[原字段 'fulfillment']",
        examples=["FBA"],
        # - - - - - - - - - -
        validation_alias="fulfillment",
    )
    fulfillment_center_id: StrOrNone2Blank = Field(
        description="Amazon 履约中心代码 [原字段 'fulfillmentCenterId']",
        examples=["AAI8"],
        # - - - - - - - - - -
        validation_alias="fulfillmentCenterId",
    )
    logistics_mode: StrOrNone2Blank = Field(
        description="物流方式 [原字段 'logisitcsMode']",
        examples=["AMZN_US"],
        # - - - - - - - - - -
        validation_alias="logisitcsMode",
    )
    tracking_number: StrOrNone2Blank = Field(
        description="物流跟踪号 [原字段 'trackingNumber']",
        examples=["AAA000000000093"],
        # - - - - - - - - - -
        validation_alias="trackingNumber",
    )
    shipment_time_loc: StrOrNone2Blank = Field(
        description="发货时间，保留本地时间原文 [原字段 'shipmentsDateLocale']",
        examples=["2026-10-09 23:46:00"],
        # - - - - - - - - - -
        validation_alias="shipmentsDateLocale",
    )

    # 配送目的地 -------------------------------------------------------
    ship_country: StrOrNone2Blank = Field(
        description=(
            "收货国家或地区名称 [原字段 'saleCountryName']；"
            "可能与记录国家代码（country_code）不同。"
        ),
        examples=["美国"],
        # - - - - - - - - - -
        validation_alias="saleCountryName",
    )
    ship_region: StrOrNone2Blank = Field(
        description="收货地区，可包含州、省等地区信息，不限定为区县 [原字段 'region']",
        examples=["DJ"],
        # - - - - - - - - - -
        validation_alias="region",
    )
    ship_city: StrOrNone2Blank = Field(
        description="收货城市 [原字段 'shipCity']",
        examples=["Aaaaafk"],
        # - - - - - - - - - -
        validation_alias="shipCity",
    )
    ship_postcode: StrOrNone2Blank = Field(
        description="收货邮政编码，按字符串保留原格式 [原字段 'shipPostalCode']",
        examples=["01862"],
        # - - - - - - - - - -
        validation_alias="shipPostalCode",
    )

    # 商品与数量 -------------------------------------------------------
    msku: str = Field(
        description="卖家 SKU。",
        examples=["000-AA-000-AB"],
    )
    lsku: StrOrNone2Blank = Field(
        description="领星本地商品 SKU [原字段 'localSku']",
        examples=["000-AA-000-AB"],
        # - - - - - - - - - -
        validation_alias="localSku",
    )
    product_name: StrOrNone2Blank = Field(
        description="领星本地配对商品名称 [原字段 'localName']",
        examples=["000-AA-A0A0AA0AAB"],
        # - - - - - - - - - -
        validation_alias="localName",
    )
    brand_name: StrOrNone2Blank = Field(
        description="领星本地商品品牌名称 [原字段 'brandName']",
        examples=["AAD"],
        # - - - - - - - - - -
        validation_alias="brandName",
    )
    category_name: StrOrNone2Blank = Field(
        description="领星本地商品分类名称 [原字段 'categoryName']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="categoryName",
    )
    quantity: int = Field(
        description="本条商品明细对应的数量，不代表整单总数量",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="quantity",
    )

    # 币种与金额 -------------------------------------------------------
    currency_code: str = Field(
        description="本行各金额字段的币种代码 [原字段 'currencyCode']",
        examples=["GBP"],
        # - - - - - - - - - -
        validation_alias="currencyCode",
    )
    sales_amt: FloatOrNone2Zero = Field(
        description="商品销售金额 [原字段 'itemPrice']",
        examples=[24.67],
        # - - - - - - - - - -
        validation_alias="itemPrice",
    )
    sales_tax_amt: FloatOrNone2Zero = Field(
        description="商品销售税额 [原字段 'itemTax']",
        examples=[4.93],
        # - - - - - - - - - -
        validation_alias="itemTax",
    )
    promotion_discount_amt: FloatOrNone2Zero = Field(
        description=(
            "商品促销折扣金额 [原字段 'itemPromotionDiscount']；"
            "保留接口符号，不额外取反。"
        ),
        examples=[-9.46],
        # - - - - - - - - - -
        validation_alias="itemPromotionDiscount",
    )
    shipping_credits_amt: FloatOrNone2Zero = Field(
        description="买家支付的运费金额 [原字段 'shippingPrice']",
        examples=[1.66],
        # - - - - - - - - - -
        validation_alias="shippingPrice",
    )
    shipping_credits_tax_amt: FloatOrNone2Zero = Field(
        description="买家支付的运费税额 [原字段 'shippingTax']",
        examples=[0.33],
        # - - - - - - - - - -
        validation_alias="shippingTax",
    )
    shipping_discount_amt: FloatOrNone2Zero = Field(
        description=(
            "运费促销折扣金额 [原字段 'shipPromotionDiscount']；"
            "保留接口符号，不额外取反。"
        ),
        examples=[-1.66],
        # - - - - - - - - - -
        validation_alias="shipPromotionDiscount",
    )
    giftwrap_credits_amt: FloatOrNone2Zero = Field(
        description="买家支付的礼品包装金额 [原字段 'giftWrapPrice']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="giftWrapPrice",
    )
    giftwrap_credits_tax_amt: FloatOrNone2Zero = Field(
        description="买家支付的礼品包装税额 [原字段 'giftWrapTax']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="giftWrapTax",
    )

    # 结算与转账 -------------------------------------------------------
    settlement_number: StrOrNone2Blank = Field(
        description=(
            "领星结算编号 [原字段 'settlementId']；"
            "用于关联结算账单，不是 Amazon Settlement ID。"
        ),
        examples=["0AAAAA0000AAB"],
        # - - - - - - - - - -
        validation_alias="settlementId",
    )
    processing_status: StrOrNone2Blank = Field(
        description=(
            "本接口的结算处理状态 [原字段 'processingStatus']；"
            "保留接口原值，与资金转账状态（transfer_status）分别判断。"
        ),
        examples=["已结算"],
        # - - - - - - - - - -
        validation_alias="processingStatus",
    )
    settlement_time_loc: StrOrNone2Blank = Field(
        description=(
            "结算时间，保留本地时间原文 [原字段 'financePostedDateLocale']；"
            "空值不等同于待结算。"
        ),
        examples=["2026-10-13 21:05:21"],
        # - - - - - - - - - -
        validation_alias="financePostedDateLocale",
    )
    settlement_lag: str = Field(
        description=(
            "结算与发货间隔的展示文本 [原字段 'daysBetweenShipAndFiance']；"
            "零间隔不代表已有结算时间。"
        ),
        examples=["00天00小时00分"],
        # - - - - - - - - - -
        validation_alias="daysBetweenShipAndFiance",
    )
    transfer_status: StrOrNone2Blank = Field(
        description=(
            "资金转账状态 [原字段 'fundTransferStatus']；"
            "常见值 Succeeded（转账成功）、Processing（转账中）、Failed（转账失败）、Unknown（状态未知），其余状态文本按接口原文保留；"
            "已结算不代表转账成功，转账成功不代表银行已确认到账。"
        ),
        examples=["Succeeded"],
        # - - - - - - - - - -
        validation_alias="fundTransferStatus",
    )
    transfer_time_loc: StrOrNone2Blank = Field(
        description=(
            "资金转账时间，保留本地时间原文 [原字段 'fundTransferDateLocale']；"
            "不作为银行到账确认时间。"
        ),
        examples=["2026-10-15 04:20:02"],
        # - - - - - - - - - -
        validation_alias="fundTransferDateLocale",
    )

    # 负责人及记录维护 -------------------------------------------------------
    developer_name: StrOrNone2Blank = Field(
        description="商品开发负责人名称 [原字段 'productDeveloper']",
        examples=["示例例"],
        # - - - - - - - - - -
        validation_alias="productDeveloper",
    )
    operator_names: StrOrNone2Blank = Field(
        description="Listing 负责人名称，多人以逗号分隔 [原字段 'listing']",
        examples=["示例例"],
        # - - - - - - - - - -
        validation_alias="listing",
    )
    update_time_cnt: str = Field(
        description=(
            "领星记录更新时间 [原字段 'gmtModified']；"
            "按接口原文保留，不用于回填财务记账时间。"
        ),
        examples=["2026-10-14 09:03:18"],
        # - - - - - - - - - -
        validation_alias="gmtModified",
    )


class ShipmentSettlements(ResponseV1TraceId, FlattenDataRecords):
    """亚马逊发货与结算差异列表"""

    message: Optional[StrOrNone2Blank] = Field(
        description="提示信息，兼容msg；同时提供时优先使用message，None沿用默认成功提示",
        examples=["操作成功"],
        # - - - - - - - - - -
        default=None,
        validation_alias=AliasChoices("message", "msg"),
    )
    data: list[ShipmentSettlement] = Field(
        description="发货结算商品明细列表。 [原字段 'data.records']",
        examples=[
            [
                {
                    "sid": 1168,
                    "seller_id": "A0AAAAAAAAA0AB",
                    "seller_name": "000-AA-AG",
                    "country_code": "US",
                    "sales_channel": "amazon.com",
                    "amazon_order_id": "000-0000000-0002047",
                    "merchant_order_id": "",
                    "purchase_time_loc": "2026-10-31 15:15:12",
                    "payment_time_loc": "2026-10-31 21:59:20",
                    "shipment_id": "Aa0aAaAaE",
                    "shipment_item_id": "AaAaaAaA0a0aB",
                    "fulfillment_channel": "FBA",
                    "fulfillment_center_id": "AAJ1",
                    "logistics_mode": "USPS",
                    "tracking_number": "0000000000000000000133",
                    "shipment_time_loc": "2026-10-31 20:58:14",
                    "ship_country": "美国",
                    "ship_region": "CG",
                    "ship_city": "AAAADZ",
                    "ship_postcode": "00000-0518",
                    "msku": "000AA-AA-00AAAA-0000-AB",
                    "lsku": "000AA-AA-00AAAA-0000-AB",
                    "product_name": "000-AA-A0A0AAAAAC",
                    "brand_name": "AAAD",
                    "category_name": "",
                    "quantity": 1,
                    "currency_code": "USD",
                    "sales_amt": 29.98,
                    "sales_tax_amt": 2.02,
                    "promotion_discount_amt": 0.0,
                    "shipping_credits_amt": 0.0,
                    "shipping_credits_tax_amt": 0.0,
                    "shipping_discount_amt": 0.0,
                    "giftwrap_credits_amt": 0.0,
                    "giftwrap_credits_tax_amt": 0.0,
                    "settlement_number": "0AAAA0A000AAB",
                    "processing_status": "已结算",
                    "settlement_time_loc": "",
                    "settlement_lag": "00天00小时00分",
                    "transfer_status": "Succeeded",
                    "transfer_time_loc": "2026-11-01 18:18:20",
                    "developer_name": "",
                    "operator_names": "示例称",
                    "update_time_cnt": "2026-11-01 22:13:59",
                }
            ]
        ],
    )


# . Receivables
class Receivable(BaseModel):
    """亚马逊月度应收报告记录。

    按接口正负号理解金额关系，可能存在精度或舍入差异::

        other_amt = credit_card_deduction_amt + other_item_amt
        ending_balance = (
            opening_balance + income_amt + refund_amt + expense_amt + other_amt
            - transfer_success_amt - transfer_failed_amt
        )

    其他金额已包含两个子项，不重复相加；到账金额 transfer_received_amt 不参与上述余额公式。
    模型保留接口金额，不重算或强制校验等式。
    """

    # 店铺 -------------------------------------------------------
    sid: int = Field(
        description="领星店铺 ID。",
        examples=[1127],
    )
    seller_name: str = Field(
        description="领星店铺名称 [原字段 'storeName']",
        examples=["000-AA-FX"],
        # - - - - - - - - - -
        validation_alias="storeName",
    )
    country: str = Field(
        description="店铺所属站点的国家或地区名称，通常为中文，按接口原文保留。",
        examples=["美国"],
    )
    country_code: str = Field(
        description="店铺所属站点的国家或地区代码，保留接口原值 [原字段 'countryCode']",
        examples=["US"],
        # - - - - - - - - - -
        validation_alias="countryCode",
    )

    # 账期及对账 -------------------------------------------------------
    settlement_date: str = Field(
        description="应收报告所属结算月，按站点时间统计；年月输入补1日，输出 YYYY-MM-DD [原字段 'settlementDate']",
        examples=["2026-10-01"],
        # - - - - - - - - - -
        validation_alias="settlementDate",
    )
    reconciliation_status: int = Field(
        description="月度应收报告的对账状态：0 未对账，1 已对账 [原字段 'archiveStatus']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="archiveStatus",
    )
    reconciliation_status_desc: str = Field(
        description="对账状态（reconciliation_status）对应的状态文本 [原字段 'archiveStatusName']",
        examples=["未对账"],
        # - - - - - - - - - -
        validation_alias="archiveStatusName",
    )

    # 币种 -------------------------------------------------------
    currency_code: str = Field(
        description="报告币种代码 [原字段 'currencyCode']",
        examples=["USD"],
        # - - - - - - - - - -
        validation_alias="currencyCode",
    )
    currency_symbol: str = Field(
        description="币种显示符号 [原字段 'currencyIcon']",
        examples=["$"],
        # - - - - - - - - - -
        validation_alias="currencyIcon",
    )

    # 期初与本月收支 -------------------------------------------------------
    opening_balance: float = Field(
        description="结算月期初应收余额，可为负数 [原字段 'beginningBalanceCurrencyAmount']",
        examples=[-6.44],
        # - - - - - - - - - -
        validation_alias="beginningBalanceCurrencyAmount",
    )
    income_amt: float = Field(
        description="结算月收入金额，保留接口正负号 [原字段 'incomeAmount']",
        examples=[335387.97],
        # - - - - - - - - - -
        validation_alias="incomeAmount",
    )
    refund_amt: float = Field(
        description="结算月退款金额，保留接口正负号 [原字段 'refundAmount']",
        examples=[-12402.86],
        # - - - - - - - - - -
        validation_alias="refundAmount",
    )
    expense_amt: float = Field(
        description="结算月支出金额，保留接口正负号 [原字段 'spendAmount']",
        examples=[-0.36],
        # - - - - - - - - - -
        validation_alias="spendAmount",
    )
    other_amt: float = Field(
        description="结算月其他金额合计，包含 credit_card_deduction_amt 及 other_item_amt；勿与子项重复累加 [原字段 'other']",
        examples=[131.03],
        # - - - - - - - - - -
        validation_alias="other",
    )
    # 其他金额子项，已计入 other_amt -------------------------------------------------------
    credit_card_deduction_amt: float = Field(
        description="其他金额中的信用卡扣款金额，保留接口正负号 [原字段 'card']",
        examples=[131.03],
        # - - - - - - - - - -
        validation_alias="card",
    )
    other_item_amt: float = Field(
        description="其他金额中的其余项目金额 [原字段 'otherItem']",
        examples=[-0.01],
        # - - - - - - - - - -
        validation_alias="otherItem",
    )

    # 转账及期末余额 -------------------------------------------------------
    transfer_success_amt: float = Field(
        description="结算月转账成功金额，与到账金额分别保留 [原字段 'convertedSuccessAmount']",
        examples=[198344.93],
        # - - - - - - - - - -
        validation_alias="convertedSuccessAmount",
    )
    transfer_failed_amt: float = Field(
        description="结算月转账失败金额，保留接口正负号 [原字段 'convertedFailedAmount']",
        examples=[6383.01],
        # - - - - - - - - - -
        validation_alias="convertedFailedAmount",
    )
    ending_balance: float = Field(
        description="结算月期末应收余额，可为负数，按接口符号计算 [原字段 'endingBalance']",
        examples=[-6.8],
        # - - - - - - - - - -
        validation_alias="endingBalance",
    )

    # 到账金额及备注 -------------------------------------------------------
    transfer_received_amt: float = Field(
        description="结算月到账金额，与转账成功金额分别保留 [原字段 'receivedAmount']",
        examples=[5632.26],
        # - - - - - - - - - -
        validation_alias="receivedAmount",
    )
    note: StrOrNone2Blank = Field(
        description="应收报告备注 [原字段 'remark']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="remark",
    )

    @field_validator("settlement_date", mode="after")
    @classmethod
    def _validate_settlement_date(cls, v: str) -> str:
        """将结算年月规范为完整日期，缺省分量沿用项目 DEFAULT_DATE。

        Args:
            v: 已完成字符串校验的结算日期。

        Returns:
            str: YYYY-MM-DD 日期；年月输入补1日，完整日期保留实际日。

        Raises:
            ValueError: 日期无法解析。沿用 cyTimes 解析规则，不增加严格格式限制。
        """
        return _parse(v, default=utils.DEFAULT_DATE).strftime("%Y-%m-%d")


class Receivables(ResponseV1):
    """亚马逊应收账款列表"""

    data: list[Receivable] = Field(
        description="当前页按店铺列示的月度应收报告记录。",
        examples=[
            [
                {
                    "sid": 1127,
                    "seller_name": "000-AA-FX",
                    "country": "美国",
                    "country_code": "US",
                    "settlement_date": "2026-10-01",
                    "reconciliation_status": 0,
                    "reconciliation_status_desc": "未对账",
                    "currency_code": "USD",
                    "currency_symbol": "$",
                    "opening_balance": -6.44,
                    "income_amt": 0.0,
                    "refund_amt": 0.0,
                    "expense_amt": -0.36,
                    "other_amt": 0.0,
                    "credit_card_deduction_amt": 0.0,
                    "other_item_amt": 0.0,
                    "transfer_success_amt": 0.0,
                    "transfer_failed_amt": 0.0,
                    "ending_balance": -6.8,
                    "transfer_received_amt": 0.0,
                    "note": "",
                }
            ]
        ],
    )


# 亚马逊库存数据 -----------------------------------------------------------------------------------------------------------------
# . Ledger Details
class LedgerDetailItem(BaseModel):
    """亚马逊库存明细台账"""

    uid_md5: str = Field(
        description="联合索引标识，与 uid_idx 共同构成明细的唯一索引。 [原字段 'uniqueMd5']",
        examples=["a0aa0a00a0aaa0000aa000a0a00aaa01"],
        # - - - - - - - - - -
        validation_alias="uniqueMd5",
    )
    uid_idx: int = Field(
        description="联合索引序号，与 uid_md5 共同构成明细的唯一索引。 [原字段 'uniqueMd5Idx']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="uniqueMd5Idx",
    )
    reference_id: str = Field(
        description="库存事件引用标识，含义随事件类型而异；可为空字符串，不是明细唯一键。 [原字段 'referenceId']",
        examples=["40040360129530"],
        # - - - - - - - - - -
        validation_alias="referenceId",
    )
    seller_id: str = Field(
        description="亚马逊卖家 ID。 [原字段 'sellerId']",
        examples=["AA0AAA0AAAA0B"],
        # - - - - - - - - - -
        validation_alias="sellerId",
    )
    asin: str = Field(
        description="亚马逊商品标识（ASIN）。",
        examples=["A00A0A0AAB"],
    )
    msku: str = Field(
        description="卖家为商品分配的库存编码（MSKU）。",
        examples=["AA-000AA 000AB"],
    )
    fnsku: str = Field(
        description="亚马逊配送网络商品标识（FNSKU），用于识别 FBA 库存商品。",
        examples=["A00000AAA1"],
    )
    title: str = Field(
        description="商品标题，可为空字符串。",
        examples=["000AA aaa 000AA Aaa Aaaaaaaaaa Aaaa Aaaa- AA-000A/AA-000AA Aaaa Aaaaa Aaaaaaa Aaaaa & Aaaaaa Aaaaaaa Aaa Aaaaaaaaa - aaa Aaaaa AA0000 AA0000 AA0000 AA0000a AA0000 AA0000 AA0000 A0000 AA0000 AA001"],
    )
    event_type: str = Field(
        description="库存事件类型名称，如 Shipments、CustomerReturns、WhseTransfers、Receipts、VendorReturns、Adjustments。 [原字段 'eventTypeDesc']",
        examples=["Adjustments"],
        # - - - - - - - - - -
        validation_alias="eventTypeDesc",
    )
    event_type_code: str = Field(
        description="库存事件类型代码：01 销售出库、02 客户退货、03 仓间调拨、04 入库、05 卖家移除、06 库存调整。 [原字段 'eventType']",
        examples=["06"],
        # - - - - - - - - - -
        validation_alias="eventType",
    )
    event_reason: str = Field(
        description="库存事件原因，可为空字符串。 [原字段 'reason']",
        examples=["F"],
        # - - - - - - - - - -
        validation_alias="reason",
    )
    event_date: str = Field(
        description="库存事件发生日期，保留接口返回字符串；接口未声明时区。 [原字段 'date']",
        examples=["2026-10-29"],
        # - - - - - - - - - -
        validation_alias="date",
    )
    country_code: str = Field(
        description="库存所在国家或地区代码，不代表买家收货国家。 [原字段 'location']",
        examples=["FR"],
        # - - - - - - - - - -
        validation_alias="location",
    )
    fulfillment_center_id: str = Field(
        description="发生库存事件的亚马逊配送中心代码。 [原字段 'fulfillmentCenter']",
        examples=["ORY4"],
        # - - - - - - - - - -
        validation_alias="fulfillmentCenter",
    )
    disposition: str = Field(
        description="实际库存状况，如 SELLABLE、DEFECTIVE、CUSTOMER_DAMAGED；不可售库存保留具体状况。 [原字段 'dispositionDesc']",
        examples=["SELLABLE"],
        # - - - - - - - - - -
        validation_alias="dispositionDesc",
    )
    disposition_code: str = Field(
        description="库存类别代码：01 可售、02 不可售；不同于具体库存状况描述。 [原字段 'disposition']",
        examples=["01"],
        # - - - - - - - - - -
        validation_alias="disposition",
    )
    quantity: int = Field(
        description="库存事件的有符号数量；正负号按接口原值保留，不是库存余额。",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="quantity",
    )


class LedgerDetail(ResponseV1TraceId, FlattenDataRecords):
    """亚马逊库存明细台账列表"""

    message: Optional[StrOrNone2Blank] = Field(
        description="接口提示信息；兼容 msg，优先 message；选中值为 null 或两键均缺失时使用默认成功提示。",
        examples=["操作成功"],
        # - - - - - - - - - -
        default=None,
        validation_alias=AliasChoices("message", "msg"),
    )
    data: list[LedgerDetailItem] = Field(
        description="当前页的库存事件明细。 [原字段 'data.records']",
        examples=[
            [
                {
                    "uid_md5": "a0aa0a00a0aaa0000aa000a0a00aaa01",
                    "uid_idx": 0,
                    "reference_id": "40040360129530",
                    "seller_id": "AA0AAA0AAAA0B",
                    "asin": "A00A0A0AAB",
                    "msku": "AA-000AA 000AB",
                    "fnsku": "A00000AAA1",
                    "title": "000AA aaa 000AA Aaa Aaaaaaaaaa Aaaa Aaaa- AA-000A/AA-000AA Aaaa Aaaaa Aaaaaaa Aaaaa & Aaaaaa Aaaaaaa Aaa Aaaaaaaaa - aaa Aaaaa AA0000 AA0000 AA0000 AA0000a AA0000 AA0000 AA0000 A0000 AA0000 AA001",
                    "event_type": "Adjustments",
                    "event_type_code": "06",
                    "event_reason": "F",
                    "event_date": "2026-10-29",
                    "country_code": "FR",
                    "fulfillment_center_id": "ORY4",
                    "disposition": "SELLABLE",
                    "disposition_code": "01",
                    "quantity": 1
                }
            ]
        ],
    )


# . Ledger Summary
class LedgerSummaryItem(BaseModel):
    """亚马逊库存汇总台账。

    先列联合索引、卖家与库存位置、商品标识和库存状况，再列库存数量；
    调拨净变动与在途数量相邻展示，汇总日期置于最后。

    库存数量按接口原有正负号相加，变动项按下方字段顺序列示：
        closing_balance = opening_balance + received_qty
            + customer_shipment_qty + customer_returned_qty
            + seller_removal_qty + transfer_net_qty
            + lost_qty + found_qty + damaged_qty + disposed_qty
            + other_event_qty + unknown_event_qty

    transfer_in_transit_qty 独立列示，不重复计入上述仓内库存计算。
    该关系用于解释字段；SDK 保留各字段原值，不据此重算或强制校验。
    """

    # 联合索引 ------------------------------------------------
    uid_md5: str = Field(
        description="联合索引标识，与 uid_idx 共同构成汇总记录的唯一索引。 [原字段 'uniqueMd5']",
        examples=["a0a0000a000a00aa0a000aa0000a0aa1"],
        # - - - - - - - - - -
        validation_alias="uniqueMd5",
    )
    uid_idx: int = Field(
        description="联合索引序号，与 uid_md5 共同构成汇总记录的唯一索引。 [原字段 'uniqueMd5Idx']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="uniqueMd5Idx",
    )

    # 卖家与库存位置 ------------------------------------------------
    seller_id: str = Field(
        description="亚马逊卖家 ID。 [原字段 'sellerId']",
        examples=["AAAAA0AAAAAA1"],
        # - - - - - - - - - -
        validation_alias="sellerId",
    )
    country_code: str = Field(
        description="库存所在国家或地区代码，不代表买家收货国家，也不限于卖家店铺所属国家。 [原字段 'location']",
        examples=["ES"],
        # - - - - - - - - - -
        validation_alias="location",
    )

    # 商品标识 ------------------------------------------------
    asin: str = Field(
        description="亚马逊商品标识（ASIN）。",
        examples=["A0AAAAA0AH"],
    )
    msku: str = Field(
        description="卖家为商品分配的库存编码（MSKU）。",
        examples=["000-AA-AA000 000-0A0A-AB"],
    )
    fnsku: str = Field(
        description="亚马逊配送网络商品标识（FNSKU），用于识别 FBA 库存商品。",
        examples=["A0000AA0AE"],
    )
    title: str = Field(
        description="商品标题，可为空字符串。",
        examples=["Aaaaaaaaa 000 000 Aaa Aaaaaaaaaa, AA-000 AA AA-000 AA Aaaaaaaaaaa aaa Aaaaa 000 000 Aaa Aaaaaaaaaa Aaaaaaaa aaa AAAAA AA0000a AA0000a AA0000a AA0000a AA0000a AA0000a AA0000a AA0000b"],
    )

    # 库存状况 ------------------------------------------------
    disposition_code: str = Field(
        description="库存类别代码：01 可售、02 不可售；不同于具体库存状况描述。 [原字段 'disposition']",
        examples=["01"],
        # - - - - - - - - - -
        validation_alias="disposition",
    )
    disposition: str = Field(
        description="实际库存状况，如 SELLABLE、DEFECTIVE、CUSTOMER_DAMAGED；不可售库存保留具体状况。 [原字段 'dispositionDesc']",
        examples=["SELLABLE"],
        # - - - - - - - - - -
        validation_alias="dispositionDesc",
    )

    # 期初仓内库存 ------------------------------------------------
    opening_balance: int = Field(
        description="汇总期初仓内库存数量，不是金额；与期间有符号库存变动相加得到期末仓内库存。 [原字段 'startingWarehouseBalance']",
        examples=[224],
        # - - - - - - - - - -
        validation_alias="startingWarehouseBalance",
    )

    # 入库、客户交易与移除 ------------------------------------------------
    received_qty: int = Field(
        description="接收入库的有符号库存数量，包含接口返回的负向调整，不取绝对值。 [原字段 'receipts']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="receipts",
    )
    customer_shipment_qty: int = Field(
        description="客户发货的有符号库存数量，不是订单数或发货次数；保留接口正负号。 [原字段 'customerShipments']",
        examples=[-57],
        # - - - - - - - - - -
        validation_alias="customerShipments",
    )
    customer_returned_qty: int = Field(
        description="客户退回的有符号库存数量，不是退货订单数；保留接口正负号。 [原字段 'customerReturns']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="customerReturns",
    )
    seller_removal_qty: int = Field(
        description="卖家移除的有符号库存数量，不是移除订单数；保留接口正负号。 [原字段 'vendorReturns']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="vendorReturns",
    )

    # 仓间调拨 ------------------------------------------------
    transfer_net_qty: int = Field(
        description="仓间调拨净变动数量，保留接口正负号；不等同于调拨总量。 [原字段 'warehouseTransferInOrOut']",
        examples=[-13],
        # - - - - - - - - - -
        validation_alias="warehouseTransferInOrOut",
    )
    transfer_in_transit_qty: int = Field(
        description="仓间调拨在途库存数量，独立列示，不重复计入仓内期末库存计算。 [原字段 'inTransitBetweenWarehouses']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="inTransitBetweenWarehouses",
    )

    # 期间库存调整 ------------------------------------------------
    lost_qty: int = Field(
        description="丢失调整的有符号库存数量，不是事件次数；保留接口正负号。 [原字段 'lost']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="lost",
    )
    found_qty: int = Field(
        description="找回调整的有符号库存数量，不是事件次数；保留接口正负号。 [原字段 'found']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="found",
    )
    damaged_qty: int = Field(
        description="受损调整的有符号库存数量，不是事件次数；保留接口正负号。 [原字段 'damaged']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="damaged",
    )
    disposed_qty: int = Field(
        description="弃置调整的有符号库存数量，不是事件次数；保留接口正负号。 [原字段 'disposed']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="disposed",
    )
    other_event_qty: int = Field(
        description="其他事件的有符号库存变动数量，不是事件次数；保留接口正负号。 [原字段 'otherEvents']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="otherEvents",
    )
    unknown_event_qty: int = Field(
        description="未知事件的有符号库存变动数量，不是事件次数；保留接口正负号。 [原字段 'unKnownEvents']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="unKnownEvents",
    )

    # 期末仓内库存 ------------------------------------------------
    closing_balance: int = Field(
        description="汇总期末仓内库存数量，不是金额；不另行加上仓间调拨在途库存。 [原字段 'endingWareHouseBalance']",
        examples=[154],
        # - - - - - - - - - -
        validation_alias="endingWareHouseBalance",
    )

    # 汇总日期 ------------------------------------------------
    summary_date: str = Field(
        description="汇总所属月份或日期，统一输出 YYYY-MM-DD；月维度补当月1日，日维度保留实际日期，不代表汇总结束日或时区。 [原字段 'date']",
        examples=["2026-10-01"],
        # - - - - - - - - - -
        validation_alias="date",
    )

    @field_validator("summary_date", mode="after")
    @classmethod
    def _validate_summary_date(cls, v: str) -> str:
        """将汇总年月或日期规范为完整日期，缺省分量沿用项目 DEFAULT_DATE。

        Args:
            v: 已完成字符串校验的汇总日期。

        Returns:
            str: YYYY-MM-DD 日期；年月输入补1日，完整日期保留实际日。

        Raises:
            ValueError: 日期无法解析。沿用 cyTimes 解析规则，不增加严格格式限制。
        """
        return _parse(v, default=utils.DEFAULT_DATE).strftime("%Y-%m-%d")


class LedgerSummary(ResponseV1TraceId, FlattenDataRecords):
    """亚马逊库存汇总台账列表"""

    message: Optional[StrOrNone2Blank] = Field(
        description="接口提示信息；兼容 msg，优先 message；选中值为 null 或两键均缺失时使用默认成功提示。",
        examples=["操作成功"],
        # - - - - - - - - - -
        default=None,
        validation_alias=AliasChoices("message", "msg"),
    )
    data: list[LedgerSummaryItem] = Field(
        description="当前页按查询月份或日期汇总的库存台账记录。 [原字段 'data.records']",
        examples=[
            [
                {
                    "uid_md5": "a0a0000a000a00aa0a000aa0000a0aa1",
                    "uid_idx": 0,
                    "seller_id": "AAAAA0AAAAAA1",
                    "country_code": "ES",
                    "asin": "A0AAAAA0AH",
                    "msku": "000-AA-AA000 000-0A0A-AB",
                    "fnsku": "A0000AA0AE",
                    "title": "Aaaaaaaaa 000 000 Aaa Aaaaaaaaaa, AA-000 AA AA-000 AA Aaaaaaaaaaa aaa Aaaaa 000 000 Aaa Aaaaaaaaaa Aaaaaaaa aaa AAAAA AA0000a AA0000a AA0000a AA0000a AA0000a AA0000a AA0000a AA0000b",
                    "disposition_code": "01",
                    "disposition": "SELLABLE",
                    "opening_balance": 224,
                    "received_qty": 0,
                    "customer_shipment_qty": -57,
                    "customer_returned_qty": 0,
                    "seller_removal_qty": 0,
                    "transfer_net_qty": -13,
                    "transfer_in_transit_qty": 0,
                    "lost_qty": 0,
                    "found_qty": 0,
                    "damaged_qty": 0,
                    "disposed_qty": 0,
                    "other_event_qty": 0,
                    "unknown_event_qty": 0,
                    "closing_balance": 154,
                    "summary_date": "2026-10-01"
                }
            ]
        ],
    )


# . Ledger Valuation
class LedgerValuationItem(BaseModel):
    """FBA 成本计价流水明细。

    缺失的变动数量及成本字段由 SDK 补零，不代表数据源实际返回零。
    变动单价表示本次库存变动采用的单价，不是两个单价之差。
    """

    # 流水标识 ------------------------------------------------
    uid: str = Field(
        description="成本计价流水唯一键 [原字段 'unique_key']",
        examples=["0000000aaa0a00000000a0a000000aa0_1"],
        # - - - - - - - - - -
        validation_alias="unique_key",
    )
    serial_number: str = Field(
        description="成本计价流水编号",
        examples=["00000000A0005V"],
    )

    # 店铺、仓库与商品 ------------------------------------------------
    seller_name: str = Field(
        description="领星店铺名称 [原字段 'shop_name']",
        examples=["000-AC"],
        # - - - - - - - - - -
        validation_alias="shop_name",
    )
    warehouse_name: str = Field(
        description="仓库名称 [原字段 'wh_name']",
        examples=["000-AA示例例"],
        # - - - - - - - - - -
        validation_alias="wh_name",
    )
    sales_platform: StrOrNone2Blank = Field(
        description="销售平台；缺键或 null 时转为空字符串",
        examples=["amazon.de"],
        # - - - - - - - - - -
        default="",
    )
    msku: str = Field(
        description="亚马逊卖家 SKU",
        examples=["AA-AA-00-0A0B"],
    )
    lsku: str = Field(
        description="领星本地 SKU [原字段 'sku']",
        examples=["AA-AA-00-0A0B"],
        # - - - - - - - - - -
        validation_alias="sku",
    )
    disposition: str = Field(
        description="库存属性，如可用、次品、可用在途 [原字段 'disposition_type']",
        examples=["可用"],
        # - - - - - - - - - -
        validation_alias="disposition_type",
    )

    # 库存动作与单据 ------------------------------------------------
    transaction_type_code: str = Field(
        description="库存动作类型编码 [原字段 'business_type']",
        examples=["202"],
        # - - - - - - - - - -
        validation_alias="business_type",
    )
    transaction_type: str = Field(
        description="库存动作类型名称 [原字段 'business_type_desc']",
        examples=["订单发货-FBA亚马逊销售订单"],
        # - - - - - - - - - -
        validation_alias="business_type_desc",
    )
    transaction_number: str = Field(
        description="库存动作对应的业务编号 [原字段 'business_number']",
        examples=["000-0000000-0000154"],
        # - - - - - - - - - -
        validation_alias="business_number",
    )
    transaction_reason: str = Field(
        description="库存动作原因，领星字段称盘点原因 [原字段 'reason']",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="reason",
    )
    source_reference: str = Field(
        description="成本来源单据及关联信息，可含单据号、业务编号和流水编号 [原字段 'origin_account']",
        examples=["2026-09无源单入库，业务编号：AAA00AA0000B，流水编号：00000000A0002Z"],
        # - - - - - - - - - -
        validation_alias="origin_account",
    )

    # 业务日期 ------------------------------------------------
    transaction_date: str = Field(
        description="库存动作日期 [原字段 'stream_date']",
        examples=["2026-10-12"],
        # - - - - - - - - - -
        validation_alias="stream_date",
    )
    settlement_date: StrOrNone2Blank = Field(
        description="结算日期；缺键或 null 时转为空字符串",
        examples=["2026-10-21"],
        # - - - - - - - - - -
        default="",
    )

    # 本次库存变动 ------------------------------------------------
    cost_source: str = Field(
        description="成本取值来源",
        examples=["源单成本"],
        # - - - - - - - - - -
        validation_alias="cost_source",
    )
    balance_qty_chg: int = Field(
        description="本次库存变动数量；缺键时由 SDK 补 0，不代表数据源实际返回零 [原字段 'change_quantity']",
        examples=[-1],
        # - - - - - - - - - -
        default=0,
        validation_alias="change_quantity",
    )
    purchase_unit_price_chg: float = Field(
        description="本次库存变动采用的采购成本单价；缺键时由 SDK 补 0.0 [原字段 'change_purchase_unit_price']",
        examples=[70.17],
        # - - - - - - - - - -
        default=0.0,
        validation_alias="change_purchase_unit_price",
    )
    purchase_amt_chg: float = Field(
        description="本次库存变动的采购成本金额；缺键时由 SDK 补 0.0 [原字段 'change_purchase_amount']",
        examples=[-70.17],
        # - - - - - - - - - -
        default=0.0,
        validation_alias="change_purchase_amount",
    )
    logistics_unit_price_chg: float = Field(
        description="本次库存变动采用的头程物流成本单价；缺键时由 SDK 补 0.0 [原字段 'change_logistics_unit_price']",
        examples=[0.0],
        # - - - - - - - - - -
        default=0.0,
        validation_alias="change_logistics_unit_price",
    )
    logistics_amt_chg: float = Field(
        description="本次库存变动的头程物流成本金额；缺键时由 SDK 补 0.0 [原字段 'change_logistics_amount']",
        examples=[0.0],
        # - - - - - - - - - -
        default=0.0,
        validation_alias="change_logistics_amount",
    )
    other_unit_price_chg: float = Field(
        description="本次库存变动采用的其他成本单价；缺键时由 SDK 补 0.0 [原字段 'change_other_unit_price']",
        examples=[0.0],
        # - - - - - - - - - -
        default=0.0,
        validation_alias="change_other_unit_price",
    )
    other_amt_chg: float = Field(
        description="本次库存变动的其他成本金额；缺键时由 SDK 补 0.0 [原字段 'change_other_amount']",
        examples=[0.0],
        # - - - - - - - - - -
        default=0.0,
        validation_alias="change_other_amount",
    )

    # 结存库存 ------------------------------------------------
    balance_qty: int = Field(
        description="结存库存数量 [原字段 'balance_quantity']",
        examples=[12],
        # - - - - - - - - - -
        validation_alias="balance_quantity",
    )
    purchase_unit_price: float = Field(
        description="结存库存的采购成本单价 [原字段 'balance_purchase_unit_price']",
        examples=[70.17],
        # - - - - - - - - - -
        validation_alias="balance_purchase_unit_price",
    )
    purchase_amt: float = Field(
        description="结存库存的采购成本金额 [原字段 'balance_purchase_amount']",
        examples=[842.04],
        # - - - - - - - - - -
        validation_alias="balance_purchase_amount",
    )
    logistics_unit_price: float = Field(
        description="结存库存的头程物流成本单价 [原字段 'balance_logistics_unit_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="balance_logistics_unit_price",
    )
    logistics_amt: float = Field(
        description="结存库存的头程物流成本金额 [原字段 'balance_logistics_amount']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="balance_logistics_amount",
    )
    other_unit_price: float = Field(
        description="结存库存的其他成本单价 [原字段 'balance_other_unit_price']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="balance_other_unit_price",
    )
    other_amt: float = Field(
        description="结存库存的其他成本金额 [原字段 'balance_other_amount']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="balance_other_amount",
    )

    # 数据更新 ------------------------------------------------
    source_update_time: str = Field(
        description="数据源更新时间，保留原始字符串，不转换时区 [原字段 'source_data_time']",
        examples=["2026-11-09 00:19:25"],
        # - - - - - - - - - -
        validation_alias="source_data_time",
    )
    data_version: str = Field(
        description="成本计算版本号",
        examples=["1794153688166"],
    )

class LedgerValuation(ResponseV1TraceId, FlattenDataRecords):
    """亚马逊库存价值台账列表。"""

    message: Optional[StrOrNone2Blank] = Field(
        description="接口提示信息；兼容 msg，优先 message；选中值为 null 或两键均缺失时使用默认成功提示。",
        examples=["操作成功"],
        # - - - - - - - - - -
        default=None,
        validation_alias=AliasChoices("message", "msg"),
    )
    data: list[LedgerValuationItem] = Field(
        description="当前页的 FBA 成本计价流水记录。 [原字段 'data.records']",
        examples=[
            [
                {
                    "uid": "0000000aaa0a00000000a0a000000aa0_1",
                    "serial_number": "00000000A0005V",
                    "seller_name": "000-AC",
                    "warehouse_name": "000-AA示例例",
                    "sales_platform": "amazon.de",
                    "msku": "AA-AA-00-0A0B",
                    "lsku": "AA-AA-00-0A0B",
                    "disposition": "可用",
                    "transaction_type_code": "202",
                    "transaction_type": "订单发货-FBA亚马逊销售订单",
                    "transaction_number": "000-0000000-0000154",
                    "transaction_reason": "",
                    "source_reference": "2026-09无源单入库，业务编号：AAA00AA0000B，流水编号：00000000A0002Z",
                    "transaction_date": "2026-10-12",
                    "settlement_date": "2026-10-21",
                    "cost_source": "源单成本",
                    "balance_qty_chg": -1,
                    "purchase_unit_price_chg": 70.17,
                    "purchase_amt_chg": -70.17,
                    "logistics_unit_price_chg": 0.0,
                    "logistics_amt_chg": 0.0,
                    "other_unit_price_chg": 0.0,
                    "other_amt_chg": 0.0,
                    "balance_qty": 12,
                    "purchase_unit_price": 70.17,
                    "purchase_amt": 842.04,
                    "logistics_unit_price": 0.0,
                    "logistics_amt": 0.0,
                    "other_unit_price": 0.0,
                    "other_amt": 0.0,
                    "source_update_time": "2026-11-09 00:19:25",
                    "data_version": "1794153688166"
                }
            ]
        ],
    )


# 亚马逊广告数据 -----------------------------------------------------------------------------------------------------------------
# . Ads Invoices
class AdsInvoice(BaseModel):
    """亚马逊广告发票"""

    invoice_id: str = Field(
        description="广告发票编号，按字符串原样保留，不保证跨店铺唯一",
        examples=["1111111A1AA11"],
    )
    sid: int = Field(
        description="领星店铺ID",
        examples=[10001],
    )
    seller_name: str = Field(
        description="领星店铺名称 [原字段 'store_name']",
        examples=["示例店铺-001"],
        # - - - - - - - - - -
        validation_alias="store_name",
    )
    country: str = Field(
        description="国家名称，接口返回中文名称",
        examples=["英国"],
    )
    invoice_status: str = Field(
        description="广告发票状态，如PAID_IN_FULL、ISSUED；保留原字符串，不限制为封闭枚举 [原字段 'status']",
        examples=["PAID_IN_FULL"],
        # - - - - - - - - - -
        validation_alias="status",
    )
    payment_method: StrOrNone2Blank = Field(
        description="付款方式，如UNIFIED_BILLING、CREDIT_CARD；保留原字符串，显式null转空字符串，缺键仍拒绝",
        examples=["UNIFIED_BILLING"],
    )
    invoice_date: str = Field(
        description="广告发票开具日期，保留原日期字符串，不表示付款日期",
        examples=["2026-09-30"],
    )
    billing_start_date: StrOrNone2Blank = Field(
        description="账单周期开始日期，保留原日期字符串，显式null转空字符串，缺键仍拒绝 [原字段 'from_date']",
        examples=["2026-09-30"],
        # - - - - - - - - - -
        validation_alias="from_date",
    )
    billing_end_date: StrOrNone2Blank = Field(
        description="账单周期结束日期，保留原日期字符串，显式null转空字符串，缺键仍拒绝 [原字段 'to_date']",
        examples=["2026-09-30"],
        # - - - - - - - - - -
        validation_alias="to_date",
    )
    currency_symbol: str = Field(
        description="币种符号，保留接口返回的原字符，不据此推断唯一币种代码 [原字段 'currency_icon']",
        examples=["￡"],
        # - - - - - - - - - -
        validation_alias="currency_icon",
    )
    cost_amt: float = Field(
        description="广告花费金额，按发票原币计，保留接口返回值 [原字段 'cost_amount']",
        examples=[520.1],
        # - - - - - - - - - -
        validation_alias="cost_amount",
    )
    tax_amt: float = Field(
        description="税费金额，按发票原币计，保留接口返回值 [原字段 'tax_amount']",
        examples=[103.74],
        # - - - - - - - - - -
        validation_alias="tax_amount",
    )
    other_allocation_amt: float = Field(
        description="广告发票调整金额，按发票原币计并保留正负号 [原字段 'other_allocation_fee']",
        examples=[-1.42],
        # - - - - - - - - - -
        validation_alias="other_allocation_fee",
    )
    invoice_amt: float = Field(
        description="广告发票总金额，按发票原币计，不表示已支付金额或未付余额；保留返回值，不按分项重算 [原字段 'amount']",
        examples=[622.42],
        # - - - - - - - - - -
        validation_alias="amount",
    )


class AdsInvoices(ResponseV1):
    """亚马逊广告发票列表"""

    data: list[AdsInvoice] = Field(
        description="广告发票列表；显式code=0、total=0且data=null时输出空列表，data缺键及其他输入仍按模型校验",
        examples=[
            [
                {
                    "invoice_id": "1111111A1AA11",
                    "sid": 10001,
                    "seller_name": "示例店铺-001",
                    "country": "英国",
                    "invoice_status": "PAID_IN_FULL",
                    "payment_method": "UNIFIED_BILLING",
                    "invoice_date": "2026-09-30",
                    "billing_start_date": "2026-09-30",
                    "billing_end_date": "2026-09-30",
                    "currency_symbol": "￡",
                    "cost_amt": 520.1,
                    "tax_amt": 103.74,
                    "other_allocation_amt": -1.42,
                    "invoice_amt": 622.42,
                },
            ],
        ],
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @model_validator(mode="before")
    @classmethod
    def _normalize_empty_data(cls, data: object) -> object:
        """仅将显式code=0、total=0且data=null的成功空响应转换为空列表。"""
        if (
            isinstance(data, dict)
            and data.get("code") == 0
            and data.get("total") == 0
            and "data" in data
            and data["data"] is None
        ):
            return {**data, "data": []}
        return data


# . Ads Invoice Detail
class AdsInvoiceDetailData(BaseModel):
    """亚马逊广告发票明细数据"""

    invoice_id: str = Field(
        description="广告发票编号，保持字符串；查询时需与所属店铺配对。",
        examples=["1111111A1AA11"],
    )
    payment_method: StrOrNone2Blank = Field(
        description="付款方式，保留领星返回的字符串，不限制为 UNIFIED_BILLING 或 CREDIT_CARD；null 转为空字符串，字段仍为必填。",
        examples=["UNIFIED_BILLING"],
    )
    invoice_amt: float = Field(
        description="广告发票总金额，币种由 currency_code 表示，不等同于已付金额或未付余额 [原字段 'amount']。",
        examples=[501.82],
        # - - - - - - - - - -
        validation_alias="amount",
    )
    currency_code: str = Field(
        description="发票金额的币种代码。",
        examples=["EUR"],
    )
    currency_symbol: str = Field(
        description="币种符号，不单独根据符号推断币种代码 [原字段 'currency_icon']。",
        examples=["€"],
        # - - - - - - - - - -
        validation_alias="currency_icon",
    )
    billing_address: StrOrNone2Blank = Field(
        description="账单地址；null 转为空字符串 [原字段 'address']。",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="address",
    )
    billing_start_date: StrOrNone2Blank = Field(
        description="账单周期开始日期；null 转为空字符串，字段仍为必填 [原字段 'from_date']。",
        examples=["2026-10-31"],
        # - - - - - - - - - -
        validation_alias="from_date",
    )
    billing_end_date: StrOrNone2Blank = Field(
        description="账单周期结束日期；null 转为空字符串，字段仍为必填 [原字段 'to_date']。",
        examples=["2026-10-31"],
        # - - - - - - - - - -
        validation_alias="to_date",
    )
    invoice_date: str = Field(
        description="广告发票开具日期，不等同于付款日期。",
        examples=["2026-10-31"],
    )


class AdsInvoiceDetail(ResponseV1):
    """亚马逊广告发票详情；无匹配时 data 为 None，两项计数均为 0。"""

    data: AdsInvoiceDetailData | None = Field(
        description="广告发票详情；无匹配的九字段全 null 占位对象输出 None。",
        examples=[
            {
                "invoice_id": "1111111A1AA11",
                "payment_method": "UNIFIED_BILLING",
                "invoice_amt": 501.82,
                "currency_code": "EUR",
                "currency_symbol": "€",
                "billing_address": "",
                "billing_start_date": "2026-10-31",
                "billing_end_date": "2026-10-31",
                "invoice_date": "2026-10-31"
            }
        ],
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @model_validator(mode="before")
    @classmethod
    def _normalize_empty_data(cls, data: object) -> object:
        """仅转换 code、total 均为整数 0 且九个原始字段全为 null 的占位对象。"""
        if not isinstance(data, dict):
            return data
        if "data" in data and data["data"] is None:
            raise ValueError("原始 data 不能为 null")
        row = data.get("data")
        if (
            type(data.get("code")) is int
            and data["code"] == 0
            and type(data.get("total")) is int
            and data["total"] == 0
            and isinstance(row, dict)
            and set(row) == {
                "invoice_id",
                "payment_method",
                "amount",
                "currency_code",
                "currency_icon",
                "address",
                "from_date",
                "to_date",
                "invoice_date",
            }
            and all(value is None for value in row.values())
        ):
            return {**data, "data": None, "response_count": 0}
        return data


# . Ads Campaign Invoices
class AdsCampaignInvoice(BaseModel):
    """亚马逊广告活动发票明细。

    活动费用与计费事件数量、平均每次事件费用相关，但三者的计算结果可能存在差异，
    请以接口返回的活动费用为准。
    """

    invoice_id: str = Field(
        description="该广告活动费用所属的发票编号",
        examples=["4197018V7SL02"],
    )
    campaign_id: str = Field(
        description="广告活动ID。",
        examples=["599025785632010"],
    )
    campaign_name: str = Field(
        description="广告活动名称。",
        examples=["NQ-891-RA-PR-糹髖-+GS0-8.0  02.3.03/"],
    )
    ad_type: str = Field(
        description="广告类型 [原字段 'ads_type']。",
        examples=["SPONSORED BRANDS"],
        # - - - - - - - - - -
        validation_alias="ads_type",
    )
    source: str = Field(
        description="广告数据来源 [原字段 'origin']。",
        examples=["归因"],
        # - - - - - - - - - -
        validation_alias="origin",
    )
    items: list[str] = Field(
        description="承担该活动费用的商品标识列表，保留接口返回的内容与顺序；商品搜索返回的items不一定包含搜索值，不同请求返回的items顺序可能不同。",
        examples=[["R9ITYRIMOT"]],
    )
    currency_symbol: str = Field(
        description="费用币种符号 [原字段 'currency_icon']。",
        examples=["€"],
        # - - - - - - - - - -
        validation_alias="currency_icon",
    )
    price_type: str = Field(
        description="计价方式，例如 CPC 表示按点击计费。",
        examples=["CPC"],
    )
    event_count: int = Field(
        description="接口返回的计费事件数量，CPC 下为点击次数；vCPM 的事件单位尚不明确，可能返回 -1 [原字段 'cost_event_count']。",
        examples=[2],
        # - - - - - - - - - -
        validation_alias="cost_event_count",
    )
    cost_per_event: float = Field(
        description="接口返回的事件单价，CPC 下为平均点击单价；vCPM 下的单价口径尚不明确，不保证与事件数量相乘等于活动花费 [原字段 'cost_per_unit']。",
        examples=[2.92],
        # - - - - - - - - - -
        validation_alias="cost_per_unit",
    )
    cost_amt: float = Field(
        description="该活动的广告花费，不含其他费用分摊 [原字段 'cost_amount']。",
        examples=[5.83],
        # - - - - - - - - - -
        validation_alias="cost_amount",
    )
    other_allocation_amt: float = Field(
        description="分摊到该活动的其他费用金额 [原字段 'other_allocation_fee']。",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="other_allocation_fee",
    )


class AdsCampaignInvoices(ResponseV1):
    """亚马逊广告活动发票明细列表。

    批量查询受sid限定，查询不同店铺发票应按店铺分别请求。
    对同一组发票和筛选条件统一分页，并通过invoice_id区分所属发票。

    金额关系按同一店铺、同一发票的原币金额核对；下列“活动”指该发票的
    AdsCampaignInvoice 明细，“发票”指对应的 AdsInvoice，Σ 表示对该发票的
    全部活动明细求和。应先取齐各页，不能使用筛选后的部分活动或混合多张发票求和。

    - Σ活动.cost_amt = 发票.cost_amt
    - Σ活动.other_allocation_amt = 发票.tax_amt + 发票.other_allocation_amt
    - Σ(活动.cost_amt + 活动.other_allocation_amt) = 发票.invoice_amt
    - 发票.invoice_amt = 发票.cost_amt + 发票.tax_amt + 发票.other_allocation_amt

    最后一条发票金额关系通常成立，极少数历史记录可能不满足，应以接口返回的
    各项原值为准。以上为金额核对关系，模型不据此强制校验或重算金额。
    """

    data: list[AdsCampaignInvoice] = Field(
        description="广告发票活动明细列表；通过invoice_id区分归属，保留接口返回顺序，空列表表示本次查询未返回活动。",
        examples=[
            [
                {
                    "invoice_id": "4197018V7SL02",
                    "campaign_id": "599025785632010",
                    "campaign_name": "NQ-891-RA-PR-糹髖-+GS0-8.0  02.3.03/",
                    "ad_type": "SPONSORED BRANDS",
                    "source": "归因",
                    "items": ["R9ITYRIMOT"],
                    "currency_symbol": "€",
                    "price_type": "CPC",
                    "event_count": 2,
                    "cost_per_event": 2.92,
                    "cost_amt": 5.83,
                    "other_allocation_amt": 0.0,
                }
            ]
        ],
    )


# 亚马逊损益报告 -----------------------------------------------------------------------------------------------------------------
# . Income Statement
class CustomOtherFee(BaseModel):
    """用户自定义其他费用"""

    fee_id: int = Field(
        description="领星自定义其他费用的类型 ID。",
        examples=[1170],
        # - - - - - - - - - -
        validation_alias=AliasChoices("otherFeeTypeId", "fee_id"),
    )
    fee_name: str = Field(
        description="领星配置的自定义其他费用名称。",
        examples=["测试费7+8"],
        # - - - - - - - - - -
        validation_alias=AliasChoices("otherFeeName", "fee_name"),
    )
    fee_amt: float = Field(
        description="分摊到本条利润报表记录的自定义其他费用金额，保留接口返回的正负号。",
        examples=[-8.01],
        # - - - - - - - - - -
        validation_alias=AliasChoices("feeAllocation", "fee_amt"),
    )


class IncomeStatement(BaseModel):
    """损益报告-项目维度。

    收入按子项、小计、总计列示。商品销量合计列于成本数量基数，广告归因销售额与件数分别按子项、合计列示，其余同概念数量紧随金额。金额按接口原始正负号相加。

    商品销售与退款：
        product_sales = fbm_product_sales + fba_product_sales
        product_sales_qty = fba_product_sales_qty + fbm_product_sales_qty
        total_sales_refunds = fbm_product_sales_refunds + fba_product_sales_refunds
            + shipping_credit_refunds + giftwrap_credit_refunds
            + promotional_rebate_refunds + chargebacks + points_returned

    其他收入构成：
        other_income 的已确认构成项为 giftwrap_credits + fba_liquidation_proceeds
            + fba_liquidation_proceeds_adj + a2z_guarantee_claims
            + points_granted + misc_income。
        amazon_shipping_reimbursement、safe_t_reimbursement、other_reimbursement、
        netco_transaction 和 clawbacks 按业务分类列入其他收入项，其非零计入关系待确认。
        cash_on_delivery 和 commingling_vat_income 是否计入 other_income 尚不确定，
        因而不写入已确认的求和式。

    收入总项的近似关系：
        total_income ≈ product_sales + fba_inventory_credits + shipping_credits
            + promotional_rebates + other_income + total_sales_refunds
        platform_income ≈ total_income + total_fee_refunds
        总项可能受币种转换和利润配置口径影响，以接口返回值为准，不强制重算。

    关联项：
        points_adjusted 属于费用退款关系，tds_section_194o_net 为印度 TDS 税项，
        均不直接加入上述收入求和式。
    """


    # 收入 ----------------------------------------------------------------------------------------------------
    
    # FBM 商品销售与退款 -----------------------------------------------------
    fbm_product_sales: float = Field(
        description="FBM 商品销售金额 [原字段 'fbmSaleAmount']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="fbmSaleAmount",
    )
    fbm_product_sales_refunds: float = Field(
        description="FBM 商品销售退款金额 [原字段 'fbmSalesRefunds']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="fbmSalesRefunds",
    )

    # FBA 商品销售与退款 -----------------------------------------------------
    fba_product_sales: float = Field(
        description="FBA 商品销售金额 [原字段 'fbaSaleAmount']",
        examples=[8052.37],
        # - - - - - - - - - -
        validation_alias="fbaSaleAmount",
    )
    fba_product_sales_refunds: float = Field(
        description="FBA 商品销售退款金额 [原字段 'fbaSalesRefunds']",
        examples=[-997.42],
        # - - - - - - - - - -
        validation_alias="fbaSalesRefunds",
    )

    # 商品销售小计 -----------------------------------------------------------
    product_sales: float = Field(
        description=(
            "商品销售总金额 [原字段 'totalSalesAmount']。 "
            "product_sales = "
            "fbm_product_sales + "
            "fba_product_sales。"
        ),
        examples=[8052.37],
        # - - - - - - - - - -
        validation_alias="totalSalesAmount",
    )
    # 库存赔付 ---------------------------------------------------------------
    fba_inventory_credits: float = Field(
        description="FBA库存赔付/补偿金额 [原字段 'fbaInventoryCredit']",
        examples=[42.99],
        # - - - - - - - - - -
        validation_alias="fbaInventoryCredit",
    )
    fba_inventory_credit_qty: int = Field(
        description="FBA库存赔付/补偿数量 [原字段 'fbaInventoryCreditQuantity']",
        examples=[2],
        # - - - - - - - - - -
        validation_alias="fbaInventoryCreditQuantity",
    )

    # 清算收入及调整 ---------------------------------------------------------
    fba_liquidation_proceeds: float = Field(
        description="FBA清算收益金额 [原字段 'fbaLiquidationProceeds']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="fbaLiquidationProceeds",
    )
    fba_liquidation_proceeds_adj: float = Field(
        description="FBA清算收益调整金额 [原字段 'fbaLiquidationProceedsAdjustments']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="fbaLiquidationProceedsAdjustments",
    )

    # 配送运费及退款 ---------------------------------------------------------
    shipping_credits: float = Field(
        description="向买家收取的配送运费金额 [原字段 'shippingCredits']",
        examples=[231.85],
        # - - - - - - - - - -
        validation_alias="shippingCredits",
    )
    shipping_credit_refunds: float = Field(
        description="退还买家的配送运费金额 [原字段 'shippingCreditRefunds']",
        examples=[-23.44],
        # - - - - - - - - - -
        validation_alias="shippingCreditRefunds",
    )

    # 礼品包装及退款 ---------------------------------------------------------
    giftwrap_credits: float = Field(
        description="向买家收取的礼品包装费金额 [原字段 'giftWrapCredits']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="giftWrapCredits",
    )
    giftwrap_credit_refunds: float = Field(
        description="退还买家的礼品包装费金额 [原字段 'giftWrapCreditRefunds']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="giftWrapCreditRefunds",
    )

    # 促销折扣及退款 ---------------------------------------------------------
    promotional_rebates: float = Field(
        description="卖家承担的促销折扣金额 [原字段 'promotionalRebates']",
        examples=[-299.21],
        # - - - - - - - - - -
        validation_alias="promotionalRebates",
    )
    promotional_rebate_refunds: float = Field(
        description="退款时冲回的促销折扣金额 [原字段 'promotionalRebateRefunds']",
        examples=[56.04],
        # - - - - - - - - - -
        validation_alias="promotionalRebateRefunds",
    )

    # 保障索赔、拒付与赔偿 ---------------------------------------------------
    a2z_guarantee_claims: float = Field(
        description="亚马逊 A-to-Z 保障索赔产生的调整金额 [原字段 'guaranteeClaims']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="guaranteeClaims",
    )
    chargebacks: float = Field(
        description="买家支付拒付产生的调整金额",
        examples=[0.0],
    )
    amazon_shipping_reimbursement: float = Field(
        description="亚马逊运费补偿金额 [原字段 'amazonShippingReimbursement']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="amazonShippingReimbursement",
    )
    safe_t_reimbursement: float = Field(
        description="亚马逊 SAFE-T 索赔赔付金额 [原字段 'safeTReimbursement']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="safeTReimbursement",
    )
    other_reimbursement: float = Field(
        description="其他补偿/赔付金额 [原字段 'reimbursements']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="reimbursements",
    )

    # 积分收入与退回 ---------------------------------------------------------
    points_granted: float = Field(
        description="发放 Amazon Points 产生的积分费用金额（日本站） [原字段 'costOfPoIntegersGranted']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="costOfPoIntegersGranted",
    )
    points_returned: float = Field(
        description="退还 Amazon Points 对应的积分费用返还金额（日本站） [原字段 'costOfPoIntegersReturned']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="costOfPoIntegersReturned",
    )

    # 其他收入相关明细 -------------------------------------------------------
    misc_income: float = Field(
        description="其他收入及调整金额，包含卖家奖励 [原字段 'others']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="others",
    )
    netco_transaction: float = Field(
        description="NetCo 库存交换交易产生的调整金额 [原字段 'netcoTransaction']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="netcoTransaction",
    )
    clawbacks: float = Field(
        description="已发放赔付款项的收回或冲回金额",
        examples=[0.0],
    )

    # 归属尚未确定的收入项 ---------------------------------------------------
    cash_on_delivery: float = Field(
        description="货到付款（COD）相关金额，按领星利润报表口径返回 [原字段 'cashOnDelivery']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="cashOnDelivery",
    )
    commingling_vat_income: float = Field(
        description="混仓 VAT 收入金额 [原字段 'sharedComminglingVatIncome']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedComminglingVatIncome",
    )

    # 其他收入小计 -----------------------------------------------------------
    other_income: float = Field(
        description=(
            "其他收入及相关调整的合计金额 [原字段 'otherInAmount']。 "
            "已有非零样本支持的构成项：giftwrap_credits、fba_liquidation_proceeds、"
            "fba_liquidation_proceeds_adj、a2z_guarantee_claims、points_granted、misc_income。"
            "按业务分类列入但缺少非零计入证据的候选项：amazon_shipping_reimbursement、"
            "safe_t_reimbursement、other_reimbursement、netco_transaction、clawbacks。"
            "cash_on_delivery 和 commingling_vat_income 是否计入尚不确定。"
            "上述六个已支持构成项不代表始终能单独核对全部合计，以接口返回值为准。"
        ),
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="otherInAmount",
    )

    # 销售退款合计 -----------------------------------------------------------
    total_sales_refunds: float = Field(
        description=(
            "销售及相关收入退款的合计金额 [原字段 'totalSalesRefunds']。 "
            "total_sales_refunds = "
            "fbm_product_sales_refunds + "
            "fba_product_sales_refunds + "
            "shipping_credit_refunds + "
            "giftwrap_credit_refunds + "
            "promotional_rebate_refunds + "
            "chargebacks + "
            "points_returned。"
        ),
        examples=[-964.82],
        # - - - - - - - - - -
        validation_alias="totalSalesRefunds",
    )

    # 收入总计 ---------------------------------------------------------------
    total_income: FloatOrNone2Zero = Field(
        description=(
            "收入合计金额，用于毛利润计算 [原字段 'grossProfitIncome']。 "
            "total_income ≈ "
            "product_sales + "
            "fba_inventory_credits + "
            "shipping_credits + "
            "promotional_rebates + "
            "other_income + "
            "total_sales_refunds。"
        ),
        examples=[7063.18],
        # - - - - - - - - - -
        validation_alias="grossProfitIncome",
    )

    # 支出 ----------------------------------------------------------------------------------------------------

    # 销售佣金 ---------------------------------------------------------------
    selling_fees: float = Field(
        description="FBA 与 FBM 订单的销售佣金合计，不含 FBA 履约费及销售佣金退款 [原字段 'platformFee']",
        examples=[-1160.32],
        # - - - - - - - - - -
        validation_alias="platformFee",
    )

    # FBA 配送与交易费用 -----------------------------------------------------
    fba_fulfillment_fees: float = Field(
        description="亚马逊站内 FBA 订单的履约费用，不含亚马逊多渠道配送（MCF）履约费 [原字段 'fbaDeliveryFee']",
        examples=[-951.46],
        # - - - - - - - - - -
        validation_alias="fbaDeliveryFee",
    )
    fba_mcf_fulfillment_fees: float = Field(
        description="亚马逊多渠道配送（MCF）的订单履约费用 [原字段 'mcFbaDeliveryFee']",
        examples=[-8.07],
        # - - - - - - - - - -
        validation_alias="mcFbaDeliveryFee",
    )
    fba_mcf_fulfillment_fees_alloc: FloatOrNone2Zero = Field(
        description="亚马逊多渠道配送（MCF）分摊费用金额 [原字段 'sharedMcFbaFulfillmentFees']",
        examples=[0.0],
        # - - - - - - - - - -
        default=0.0,
        validation_alias="sharedMcFbaFulfillmentFees",
    )
    fba_mcf_preferred_fees_alloc: float = Field(
        description="亚马逊多渠道配送（MCF）优惠计划相关的分摊金额 [原字段 'sharedMcfPreferredFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedMcfPreferredFee",
    )
    fba_customer_return_processing_fees_alloc: float = Field(
        description="FBA 买家退货按件处理费（分摊）[原字段 'sharedFbaCustomerReturnFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedFbaCustomerReturnFee",
    )
    fba_customer_return_logistics_fees_alloc: float = Field(
        description="FBA 买家退货物流相关费用（分摊）[原字段 'sharedFbaTransactionCustomerReturnFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedFbaTransactionCustomerReturnFee",
    )
    fba_transaction_fees: float = Field(
        description=(
            "领星利润报表汇总的 FBA 履约及相关交易费用 [原字段 'totalFbaDeliveryFee']。 "
            "fba_transaction_fees ≈ "
            "fba_fulfillment_fees + "
            "fba_mcf_fulfillment_fees + "
            "fba_mcf_preferred_fees_alloc + "
            "fba_customer_return_processing_fees_alloc + "
            "fba_customer_return_logistics_fees_alloc。 "
            "按接口原符号相加，允许微小差额；fba_customer_return_processing_fees_alloc、fba_mcf_preferred_fees_alloc 为候选项，以接口原值为准。"
            "汇总支出时不要与组成项重复计入。"
        ),
        examples=[-959.53],
        # - - - - - - - - - -
        validation_alias="totalFbaDeliveryFee",
    )

    # 其他交易费用 -----------------------------------------------------------
    other_transaction_fees: float = Field(
        description="订单交易中归入“其他”的费用金额，不含单列的费用退款 [原字段 'otherTransactionFees']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="otherTransactionFees",
    )

    # 仓储与入库服务费用 -----------------------------------------------------
    fba_storage_fees: float = Field(
        description="亚马逊 FBA 月度库存仓储费，不含长期仓储费 [原字段 'fbaStorageFee']",
        examples=[-2.81],
        # - - - - - - - - - -
        validation_alias="fbaStorageFee",
    )
    fba_storage_fees_alloc: float = Field(
        description="FBA 月度库存仓储费差异（分摊）[原字段 'sharedFbaStorageFee']",
        examples=[-0.01],
        # - - - - - - - - - -
        validation_alias="sharedFbaStorageFee",
    )
    fba_storage_fees_accr: float = Field(
        description="FBA 月度库存仓储费的本月计提金额 [原字段 'fbaStorageFeeAccrual']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="fbaStorageFeeAccrual",
    )
    fba_storage_fees_accr_reversal: float = Field(
        description="FBA 月度库存仓储费的上月冲销金额 [原字段 'fbaStorageFeeAccrualDifference']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="fbaStorageFeeAccrualDifference",
    )
    fba_lt_storage_fees: float = Field(
        description="FBA 长期库存仓储费 [原字段 'longTermStorageFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="longTermStorageFee",
    )
    fba_lt_storage_fees_alloc: float = Field(
        description="FBA 长期仓储费差异（分摊）[原字段 'sharedLongTermStorageFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedLongTermStorageFee",
    )
    fba_lt_storage_fees_accr: float = Field(
        description="FBA 长期仓储费的本月计提金额 [原字段 'longTermStorageFeeAccrual']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="longTermStorageFeeAccrual",
    )
    fba_lt_storage_fees_accr_reversal: float = Field(
        description="FBA 长期仓储费的上月冲销金额 [原字段 'longTermStorageFeeAccrualDifference']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="longTermStorageFeeAccrualDifference",
    )
    fba_overage_fees_alloc: float = Field(
        description="FBA 仓储超量费（分摊）[原字段 'sharedFbaOverageFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedFbaOverageFee",
    )
    fba_storage_renewal_fees_alloc: float = Field(
        description="库存续订费用（分摊）[原字段 'sharedStorageRenewalBilling']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedStorageRenewalBilling",
    )
    fba_storage_reservation_fees_alloc: float = Field(
        description="仓储预留费用（分摊）[原字段 'sharedStorageReservationFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedStorageReservationFee",
    )
    fba_disposal_fees_alloc: float = Field(
        description="FBA 库存销毁费（分摊）[原字段 'sharedFbaDisposalFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedFbaDisposalFee",
    )
    fba_disposal_qty: int = Field(
        description="FBA 库存销毁数量 [原字段 'disposalQuantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="disposalQuantity",
    )
    fba_removal_fees_alloc: float = Field(
        description="FBA 库存移除费（分摊）[原字段 'sharedFbaRemovalFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedFbaRemovalFee",
    )
    fba_removal_qty: int = Field(
        description="FBA 库存移除数量 [原字段 'removalQuantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="removalQuantity",
    )
    fba_inbound_transportation_program_fees_alloc: float = Field(
        description="FBA 入仓手续费（分摊）[原字段 'sharedFbaInboundTransportationProgramFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedFbaInboundTransportationProgramFee",
    )
    fba_inbound_defect_fees_alloc: float = Field(
        description="FBA 入库缺陷费（分摊）[原字段 'sharedFbaInboundDefectFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedFbaInboundDefectFee",
    )
    fba_partnered_carrier_shipment_fees_alloc: float = Field(
        description="FBA 合作承运商入库运输费（分摊）[原字段 'sharedAmazonPartneredCarrierShipmentFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedAmazonPartneredCarrierShipmentFee",
    )
    awd_storage_fees_alloc: float = Field(
        description="亚马逊仓储和分拨（AWD）仓储费（分摊）[原字段 'sharedAwdStorageFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedAwdStorageFee",
    )
    awd_processing_fees_alloc: float = Field(
        description="亚马逊仓储和分拨（AWD）处理费（分摊）[原字段 'sharedAwdProcessingFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedAwdProcessingFee",
    )
    awd_transportation_fees_alloc: float = Field(
        description="亚马逊仓储和分拨（AWD）运输费（分摊）[原字段 'sharedAwdTransportationFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedAwdTransportationFee",
    )
    awd_satellite_storage_fees_alloc: float = Field(
        description="卫星仓仓储费（分摊）[原字段 'sharedStarStorageFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedStarStorageFee",
    )
    fba_inventory_fees_adj_alloc: float = Field(
        description="FBA 库存费用调整金额（分摊）[原字段 'sharedItemFeeAdjustment']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedItemFeeAdjustment",
    )
    fba_inventory_other_fees_alloc: float = Field(
        description="FBA 其他仓储费用（分摊）[原字段 'sharedOtherFbaInventoryFees']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedOtherFbaInventoryFees",
    )
    fba_inventory_and_inbound_services_fees: float = Field(
        description=(
            "FBA 仓储及入库服务费用合计 [原字段 'totalStorageFee']。 "
            "fba_inventory_and_inbound_services_fees ≈ "
            "fba_storage_fees + "
            "fba_storage_fees_alloc + "
            "fba_storage_fees_accr + "
            "fba_storage_fees_accr_reversal + "
            "fba_lt_storage_fees + "
            "fba_lt_storage_fees_alloc + "
            "fba_lt_storage_fees_accr + "
            "fba_lt_storage_fees_accr_reversal + "
            "fba_overage_fees_alloc + "
            "fba_storage_renewal_fees_alloc + "
            "fba_storage_reservation_fees_alloc + "
            "fba_disposal_fees_alloc + "
            "fba_removal_fees_alloc + "
            "fba_inbound_transportation_program_fees_alloc + "
            "fba_inbound_defect_fees_alloc + "
            "fba_partnered_carrier_shipment_fees_alloc + "
            "awd_storage_fees_alloc + "
            "awd_processing_fees_alloc + "
            "awd_transportation_fees_alloc + "
            "awd_satellite_storage_fees_alloc + "
            "fba_inventory_fees_adj_alloc + "
            "fba_inventory_other_fees_alloc。 "
            "各子项按接口返回的正负号相加，可能与接口返回的小计略有差异，以接口小计为准；"
            "汇总支出时，小计与组成项不重复计入。"
        ),
        examples=[-2.82],
        # - - - - - - - - - -
        validation_alias="totalStorageFee",
    )

    # FBA 贴标与预处理明细 --------------------------------------------------
    fba_labeling_fees_alloc: float = Field(
        description="FBA 商品贴标费用（分摊） [原字段 'sharedLabelingFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedLabelingFee",
    )
    fba_polybagging_fees_alloc: float = Field(
        description="FBA 商品塑料袋包装费用（分摊） [原字段 'sharedPolybaggingFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedPolybaggingFee",
    )
    fba_bubblewrap_fees_alloc: float = Field(
        description="FBA 商品气泡膜包装费用（分摊） [原字段 'sharedBubblewrapFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedBubblewrapFee",
    )
    fba_taping_fees_alloc: float = Field(
        description="FBA 商品胶带处理费用（分摊） [原字段 'sharedTapingFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedTapingFee",
    )

    # 国际入库运输费用 -------------------------------------------------------
    agl_inbound_fees_alloc: float = Field(
        description=(
            "亚马逊全球物流（AGL）的国际入库物流相关费用（分摊） "
            "[原字段 'sharedAglInboundFee']"
        ),
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedAglInboundFee",
    )
    send_inbound_fees_alloc: float = Field(
        description=(
            "亚马逊跨境承运伙伴方案（SEND）的国际入库物流相关费用（分摊） "
            "[原字段 'sharedFbaSendFee']"
        ),
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedFbaSendFee",
    )
    fba_international_inbound_fees_alloc: float = Field(
        description=(
            "FBA 国际入库物流相关费用小计（分摊）[原字段 'sharedFbaIntegerernationalInboundFee']。 "
            "fba_international_inbound_fees_alloc ≈ "
            "agl_inbound_fees_alloc + "
            "send_inbound_fees_alloc。 "
            "按接口原符号核对，以接口小计为准；汇总支出时，小计与组成项不重复计入。"
        ),
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedFbaIntegerernationalInboundFee",
    )

    # 入库配置费 -------------------------------------------------------------
    fba_inbound_convenience_fees_alloc: float = Field(
        description=(
            "领星利润报表归类为入库配置费的 FBA 入库服务费用（分摊） "
            "[原字段 'sharedFbaInboundConvenienceFee']"
        ),
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedFbaInboundConvenienceFee",
    )

    # 推广与订阅服务费用 -----------------------------------------------------
    subscription_fees_alloc: float = Field(
        description="亚马逊卖家销售计划订阅费（分摊） [原字段 'sharedSubscriptionFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedSubscriptionFee",
    )
    coupon_fees_alloc: float = Field(
        description="亚马逊优惠券活动服务费，不含买家获得的优惠券折扣额（分摊） [原字段 'sharedCouponFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedCouponFee",
    )
    deal_fees_alloc: float = Field(
        description="亚马逊活动费用，按领星利润报表的秒杀费口径分摊 [原字段 'sharedLdFee']",
        examples=[-2482.99],
        # - - - - - - - - - -
        validation_alias="sharedLdFee",
    )
    vine_fees_alloc: float = Field(
        description="亚马逊 Vine 计划费用（分摊） [原字段 'sharedVineFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedVineFee",
    )
    early_reviewer_program_fees_alloc: float = Field(
        description="亚马逊早期评论人计划的历史费用（分摊） [原字段 'sharedEarlyReviewerProgramFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedEarlyReviewerProgramFee",
    )
    promotion_and_subscription_fees: float = Field(
        description=(
            "推广与卖家订阅服务费用小计 [原字段 'promotionFee']。 "
            "promotion_and_subscription_fees ≈ "
            "subscription_fees_alloc + "
            "coupon_fees_alloc + "
            "deal_fees_alloc + "
            "vine_fees_alloc + "
            "early_reviewer_program_fees_alloc。 "
            "按接口原符号相加，以接口小计为准；汇总支出时，小计与组成项不重复计入。"
        ),
        examples=[-2482.99],
        # - - - - - - - - - -
        validation_alias="promotionFee",
    )

    # 平台其他费用 -----------------------------------------------------------
    other_service_fees_alloc: float = Field(
        description="领星利润报表归类为其他服务费的金额（分摊） [原字段 'sharedOtherServiceFees']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedOtherServiceFees",
    )

    fba_liquidation_fees_alloc: float = Field(
        description="FBA 库存清算费用（分摊） [原字段 'sharedLiquidationsFees']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedLiquidationsFees",
    )
    shipping_label_purchases: float = Field(
        description="通过亚马逊购买运输标签的费用 [原字段 'shippingLabelPurchases']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="shippingLabelPurchases",
    )
    carrier_shipping_label_adj: float = Field(
        description="承运人对运输标签费用的调整金额，可为补扣或返还 [原字段 'sharedCarrierShippingLabelAdjustments']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedCarrierShippingLabelAdjustments",
    )
    fba_manual_processing_fees_alloc: float = Field(
        description="因未提供准确箱内商品信息而产生的 FBA 人工处理费用（分摊） [原字段 'sharedManualProcessingFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedManualProcessingFee",
    )
    mfn_postage_fees_alloc: float = Field(
        description="卖家自配送（MFN）邮资（分摊） [原字段 'sharedMfnPostageFee']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedMfnPostageFee",
    )
    receivables_deductions_alloc: FloatOrNone2Zero = Field(
        description="领星归类为透明计划标签费的金额（分摊） [原字段 'sharedReceivablesDeductions']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedReceivablesDeductions",
    )
    amazon_shipping_charge_adj_alloc: FloatOrNone2Zero = Field(
        description="Amazon Shipping 运费调整金额（分摊） [原字段 'sharedAmazonShippingChargeAdjustments']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedAmazonShippingChargeAdjustments",
    )
    platform_other_fees: float = Field(
        description=(
            "平台其他费用小计金额 [原字段 'totalPlatformOtherFee']。 "
            "以下为对账用近似关系，各项按接口原符号相加；"
            "人工处理费按领星对账指南列入，尚无非零样本验证。 "
            "platform_other_fees ≈ "
            "other_service_fees_alloc + "
            "fba_liquidation_fees_alloc + "
            "shipping_label_purchases + "
            "carrier_shipping_label_adj + "
            "fba_manual_processing_fees_alloc + "
            "mfn_postage_fees_alloc + "
            "receivables_deductions_alloc + "
            "amazon_shipping_charge_adj_alloc。 "
            "此关系仅供对账参考，不是精确等式或 SDK 计算逻辑，以接口返回的小计为准。"
        ),
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="totalPlatformOtherFee",
    )

    # 广告费用 ---------------------------------------------------------------
    ads_sp_cost: float = Field(
        description="商品推广（Sponsored Products，SP）广告费用 [原字段 'adsSpCost']",
        examples=[-419.0],
        # - - - - - - - - - -
        validation_alias="adsSpCost",
    )
    ads_sb_cost: float = Field(
        description="品牌推广（Sponsored Brands，SB）广告费用，按领星 SB 项归集 [原字段 'adsSbCost']",
        examples=[-90.35],
        # - - - - - - - - - -
        validation_alias="adsSbCost",
    )
    ads_sbv_cost: float = Field(
        description="品牌推广视频（Sponsored Brands video，SBV）广告费用，按领星 SBV 项单列 [原字段 'adsSbvCost']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="adsSbvCost",
    )
    ads_sd_cost: float = Field(
        description="展示型推广（Sponsored Display，SD）广告费用 [原字段 'adsSdCost']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="adsSdCost",
    )
    ads_amazon_live_cost_alloc: FloatOrNone2Zero = Field(
        description="Amazon Live 广告费用（分摊） [原字段 'sharedAdsAlCost']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedAdsAlCost",
    )
    ads_creator_connections_cost_alloc: FloatOrNone2Zero = Field(
        description="Amazon Creator Connections 创作者计划费用（分摊） [原字段 'sharedAdsCcCost']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedAdsCcCost",
    )
    ads_sponsored_tv_cost_alloc: FloatOrNone2Zero = Field(
        description="领星利润报表归类为 TV 广告的费用（分摊） [原字段 'sharedAdsSspaotCost']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedAdsSspaotCost",
    )
    ads_retail_sponsored_cost_alloc: FloatOrNone2Zero = Field(
        description="领星利润报表归类为零售商赞助广告的费用（分摊） [原字段 'sharedAdsSarCost']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedAdsSarCost",
    )
    ads_cost_diff_alloc: float = Field(
        description="亚马逊结算实际扣款与广告报表金额之间的差异（分摊） [原字段 'sharedCostOfAdvertising']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedCostOfAdvertising",
    )
    ads_cost: float = Field(
        description=(
            "广告费用小计，不含单列的广告退款 [原字段 'totalAdsCost']。 "
            "ads_cost ≈ "
            "ads_sp_cost + "
            "ads_sb_cost + "
            "ads_sbv_cost + "
            "ads_sd_cost + "
            "ads_amazon_live_cost_alloc + "
            "ads_creator_connections_cost_alloc + "
            "ads_sponsored_tv_cost_alloc + "
            "ads_retail_sponsored_cost_alloc + "
            "ads_cost_diff_alloc。 "
            "按接口原符号相加，以接口小计为准；汇总支出时，小计与组成项不重复计入。"
        ),
        examples=[-509.35],
        # - - - - - - - - - -
        validation_alias="totalAdsCost",
    )

    # 广告归因销售额 ---------------------------------------------------------
    ads_sp_sales: FloatOrNone2Zero = Field(
        description=(
            "SP（商品推广）归因销售额 [原字段 'adsSpSales']"
        ),
        examples=[2980.24],
        # - - - - - - - - - -
        validation_alias="adsSpSales",
    )
    ads_sb_sales: FloatOrNone2Zero = Field(
        description=(
            "SB（品牌推广，不含单列的 SBV）归因销售额 [原字段 'sharedAdsSbSales']"
        ),
        examples=[251.52],
        # - - - - - - - - - -
        validation_alias="sharedAdsSbSales",
    )
    ads_sbv_sales: FloatOrNone2Zero = Field(
        description=(
            "SBV（品牌推广视频）归因销售额 [原字段 'sharedAdsSbvSales']"
        ),
        examples=[28.89],
        # - - - - - - - - - -
        validation_alias="sharedAdsSbvSales",
    )
    ads_sd_sales: FloatOrNone2Zero = Field(
        description=(
            "SD（展示型推广）归因销售额 [原字段 'adsSdSales']"
        ),
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="adsSdSales",
    )
    ads_sales: FloatOrNone2Zero = Field(
        description=(
            "广告归因销售总额，按 SP、SB、SBV、SD 四项原符号相加核对 [原字段 'totalAdsSales']。"
            "ads_sales ="
            " ads_sp_sales"
            " + ads_sb_sales"
            " + ads_sbv_sales"
            " + ads_sd_sales"
        ),
        examples=[3260.65],
        # - - - - - - - - - -
        validation_alias="totalAdsSales",
    )

    # 广告归因销售件数 -------------------------------------------------------
    ads_sp_sales_qty: int = Field(
        description=(
            "SP（商品推广）归因销售件数 [原字段 'adsSpSalesQuantity']"
        ),
        examples=[88],
        # - - - - - - - - - -
        validation_alias="adsSpSalesQuantity",
    )
    ads_sb_sales_qty: int = Field(
        description=(
            "SB（品牌推广，不含单列的 SBV）归因销售件数 [原字段 'sharedAdsSbSalesQuantity']"
        ),
        examples=[6],
        # - - - - - - - - - -
        validation_alias="sharedAdsSbSalesQuantity",
    )
    ads_sbv_sales_qty: int = Field(
        description=(
            "SBV（品牌推广视频）归因销售件数 [原字段 'sharedAdsSbvSalesQuantity']"
        ),
        examples=[1],
        # - - - - - - - - - -
        validation_alias="sharedAdsSbvSalesQuantity",
    )
    ads_sd_sales_qty: int = Field(
        description=(
            "SD（展示型推广）归因销售件数 [原字段 'adsSdSalesQuantity']"
        ),
        examples=[0],
        # - - - - - - - - - -
        validation_alias="adsSdSalesQuantity",
    )
    ads_sales_qty: int = Field(
        description=(
            "广告归因销售总件数，按 SP、SB、SBV、SD 四项相加，不是订单数 [原字段 'totalAdsSalesQuantity']。"
            "ads_sales_qty ="
            " ads_sp_sales_qty"
            " + ads_sb_sales_qty"
            " + ads_sbv_sales_qty"
            " + ads_sd_sales_qty"
        ),
        examples=[95],
        # - - - - - - - - - -
        validation_alias="totalAdsSalesQuantity",
    )

    # 平台支出调整 -----------------------------------------------------------
    adjustments: float = Field(
        description="领星利润报表在平台支出下单列的调整金额，可为正数或负数",
        examples=[0.0],
    )

    # 费用退款与合计 ---------------------------------------------------------
    selling_fee_refunds: float = Field(
        description="平台销售费用退款金额 [原字段 'sellingFeeRefunds']",
        examples=[143.66],
        # - - - - - - - - - -
        validation_alias="sellingFeeRefunds",
    )
    fba_transaction_fee_refunds: float = Field(
        description="FBA 发货费用退款金额 [原字段 'fbaTransactionFeeRefunds']",
        examples=[6.99],
        # - - - - - - - - - -
        validation_alias="fbaTransactionFeeRefunds",
    )
    refund_administration_fees: float = Field(
        description="亚马逊扣收的退款管理费，按接口原符号计入费用退款净额 [原字段 'refundAdministrationFees']",
        examples=[-26.66],
        # - - - - - - - - - -
        validation_alias="refundAdministrationFees",
    )
    other_transaction_fee_refunds: float = Field(
        description="其他订单交易费用的退款金额 [原字段 'otherTransactionFeeRefunds']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="otherTransactionFeeRefunds",
    )
    ads_cost_refunds: float = Field(
        description="广告费用退款金额 [原字段 'refundForAdvertiser']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="refundForAdvertiser",
    )
    shipping_label_refunds: float = Field(
        description="运输标签费用退款金额 [原字段 'shippingLabelRefunds']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="shippingLabelRefunds",
    )
    points_adjusted: float = Field(
        description="亚马逊积分相关费用的调整金额，不是积分数量或积分退回金额 [原字段 'pointsAdjusted']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="pointsAdjusted",
    )
    total_fee_refunds: float = Field(
        description=(
            "领星利润报表的费用退款及相关调整净额。各项按接口原符号相加。 [原字段 'totalFeeRefunds']。 "
            "total_fee_refunds = "
            "selling_fee_refunds + "
            "fba_transaction_fee_refunds + "
            "refund_administration_fees + "
            "other_transaction_fee_refunds + "
            "ads_cost_refunds + "
            "shipping_label_refunds + "
            "points_adjusted。 "
            "以接口返回的小计为准，SDK 不重新计算。"
        ),
        examples=[123.99],
        # - - - - - - - - - -
        validation_alias="totalFeeRefunds",
    )

    # 用户自定义推广费用 -----------------------------------------------------
    custom_promotion_principal: float = Field(
        description="领星记录的订单站外推广本金金额 [原字段 'customOrderFeePrincipal']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="customOrderFeePrincipal",
    )
    custom_promotion_commission: float = Field(
        description="领星记录的订单站外推广佣金金额 [原字段 'customOrderFeeCommission']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="customOrderFeeCommission",
    )
    custom_promotion_fees: float = Field(
        description=(
            "领星记录的订单站外推广费用合计，按接口原符号汇总本金与佣金 [原字段 'customOrderFee']。 "
            "custom_promotion_fees = custom_promotion_principal + custom_promotion_commission。 "
            "以接口返回的小计为准，SDK 不重新计算。"
        ),
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="customOrderFee",
    )

    # 用户自定义其他费用 -----------------------------------------------------
    custom_other_fees: list[CustomOtherFee] = Field(
        description="领星记录的其他自定义费用明细列表，不计入站外推广费用小计 [原字段 'otherFeeStr']",
        examples=[[]],
        # - - - - - - - - - -
        validation_alias="otherFeeStr",
    )

    # 平台收支汇总 -----------------------------------------------------------
    platform_income: float = Field(
        description=(
            "平台收入汇总金额，通常约等于 total_income 与 total_fee_refunds 之和 [原字段 'platformIncome']。 "
            "platform_income ≈ "
            "total_income + "
            "total_fee_refunds；"
            "总项可能受币种转换和利润配置口径影响，以接口返回值为准。"
        ),
        examples=[7187.17],
        # - - - - - - - - - -
        validation_alias="platformIncome",
    )
    platform_expenses: float = Field(
        description=(
            "平台支出汇总金额 [原字段 'platformExpense']。按下列十项的原符号相加核对（≈），以接口返回值为准。 "
            "platform_expenses ≈ "
            "selling_fees + "
            "fba_transaction_fees + "
            "other_transaction_fees + "
            "fba_inventory_and_inbound_services_fees + "
            "fba_international_inbound_fees_alloc + "
            "fba_inbound_convenience_fees_alloc + "
            "promotion_and_subscription_fees + "
            "platform_other_fees + "
            "ads_cost + "
            "adjustments"
        ),
        examples=[-5115.01],
        # - - - - - - - - - -
        validation_alias="platformExpense",
    )

    # 税费 ----------------------------------------------------------------------------------------------------

    # 销售税收及代扣 ---------------------------------------------------------
    product_tax_collected: float = Field(
        description="商品售价对应的税额 [原字段 'taxCollectedProduct']",
        examples=[554.33],
        # - - - - - - - - - -
        validation_alias="taxCollectedProduct",
    )
    shipping_tax_collected: float = Field(
        description="买家运费对应的税额 [原字段 'taxCollectedShipping']",
        examples=[1.4],
        # - - - - - - - - - -
        validation_alias="taxCollectedShipping",
    )
    giftwrap_tax_collected: float = Field(
        description="礼品包装费对应的税额 [原字段 'taxCollectedGiftWrap']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="taxCollectedGiftWrap",
    )
    promotional_rebate_tax_collected: float = Field(
        description="商品或运费促销折扣对应的税额 [原字段 'taxCollectedDiscount']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="taxCollectedDiscount",
    )
    vat_gst_tax_collected: float = Field(
        description="领星单列的 VAT/GST 金额，包括补计税和清算相关税额，不是全部 VAT/GST 的合计 [原字段 'taxCollected']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="taxCollected",
    )
    tcs_igst_collected: float = Field(
        description="印度综合商品及服务税（IGST）的源头征收税额 [原字段 'tcsIgstCollected']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="tcsIgstCollected",
    )
    tcs_sgst_collected: float = Field(
        description="印度邦级商品及服务税（SGST）的源头征收税额 [原字段 'tcsSgstCollected']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="tcsSgstCollected",
    )
    tcs_cgst_collected: float = Field(
        description="印度中央商品及服务税（CGST）的源头征收税额 [原字段 'tcsCgstCollected']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="tcsCgstCollected",
    )
    sales_tax_collected: float = Field(
        description=(
            "销售税小计 [原字段 'totalSalesTax']。各项按接口原符号相加，以接口返回值为准。 "
            "sales_tax_collected = "
            "product_tax_collected "
            "+ shipping_tax_collected "
            "+ giftwrap_tax_collected "
            "+ promotional_rebate_tax_collected "
            "+ vat_gst_tax_collected "
            "+ tcs_igst_collected "
            "+ tcs_sgst_collected "
            "+ tcs_cgst_collected"
        ),
        examples=[555.73],
        # - - - - - - - - - -
        validation_alias="totalSalesTax",
    )
    sales_tax_withheld: float = Field(
        description="亚马逊平台代扣的市场税金额，不计入销售税小计 [原字段 'salesTaxWithheld']",
        examples=[-555.73],
        # - - - - - - - - - -
        validation_alias="salesTaxWithheld",
    )

    # 销售税费退款及代扣 -----------------------------------------------------
    product_tax_refunded: float = Field(
        description="商品售价对应的税额退款 [原字段 'taxRefundedProduct']",
        examples=[-59.87],
        # - - - - - - - - - -
        validation_alias="taxRefundedProduct",
    )
    shipping_tax_refunded: float = Field(
        description="买家运费对应的税额退款 [原字段 'taxRefundedShipping']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="taxRefundedShipping",
    )
    giftwrap_tax_refunded: float = Field(
        description="礼品包装费对应的税额退款 [原字段 'taxRefundedGiftWrap']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="taxRefundedGiftWrap",
    )
    promotional_rebate_tax_refunded: float = Field(
        description="商品或运费促销折扣对应的税额退款 [原字段 'taxRefundedDiscount']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="taxRefundedDiscount",
    )
    vat_gst_tax_refunded: float = Field(
        description="领星单列的 VAT/GST 退款金额，不是全部销售税退款的合计 [原字段 'taxRefunded']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="taxRefunded",
    )
    tcs_igst_refunded: float = Field(
        description="印度综合商品及服务税（IGST）的源头征收税退回金额 [原字段 'tcsIgstRefunded']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="tcsIgstRefunded",
    )
    tcs_sgst_refunded: float = Field(
        description="印度邦级商品及服务税（SGST）的源头征收税退回金额 [原字段 'tcsSgstRefunded']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="tcsSgstRefunded",
    )
    tcs_cgst_refunded: float = Field(
        description="印度中央商品及服务税（CGST）的源头征收税退回金额 [原字段 'tcsCgstRefunded']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="tcsCgstRefunded",
    )
    sales_tax_refunded: float = Field(
        description=(
            "销售税退款小计 [原字段 'salesTaxRefund']。各项按接口原符号相加，以接口返回值为准。 "
            "sales_tax_refunded = "
            "product_tax_refunded "
            "+ shipping_tax_refunded "
            "+ giftwrap_tax_refunded "
            "+ promotional_rebate_tax_refunded "
            "+ vat_gst_tax_refunded "
            "+ tcs_igst_refunded "
            "+ tcs_sgst_refunded "
            "+ tcs_cgst_refunded"
        ),
        examples=[-59.87],
        # - - - - - - - - - -
        validation_alias="salesTaxRefund",
    )
    refund_tax_withheld: float = Field(
        description="亚马逊平台代扣市场税的退回或冲回金额，不计入销售税退款小计 [原字段 'refundTaxWithheld']",
        examples=[59.87],
        # - - - - - - - - - -
        validation_alias="refundTaxWithheld",
    )

    # 其他税费 ---------------------------------------------------------------
    commingling_vat_expenses: float = Field(
        description="FBA 库存互换交易中由卖家承担的增值税（VAT）金额 [原字段 'sharedComminglingVatExpenses']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedComminglingVatExpenses",
    )
    tds_section_194o_net: float = Field(
        description="印度电商平台按第 194-O 条对卖家款项代扣的所得税（TDS）相关净额 [原字段 'tdsSection194ONet']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="tdsSection194ONet",
    )
    product_tax_adj_alloc: float = Field(
        description="商品税调整金额（分摊） [原字段 'sharedTaxAdjustment']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="sharedTaxAdjustment",
    )

    # 报表税费 ---------------------------------------------------------------
    gross_profit_tax: FloatOrNone2Zero = Field(
        description="领星利润报表返回的税费金额，非 SDK 求和计算 [原字段 'grossProfitTax']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="grossProfitTax",
    )

    # 成本 ----------------------------------------------------------------------------------------------------

    # 采购成本 ---------------------------------------------------------------
    purchase_cost: float = Field(
        description="商品采购净成本金额，成本计入与冲回按原正负号合计 [原字段 'cgPriceTotal']",
        examples=[-4245.99],
        # - - - - - - - - - -
        validation_alias="cgPriceTotal",
    )
    purchase_abs_cost: FloatOrNone2Zero = Field(
        description="采购成本明细金额的绝对值合计，不是采购净成本取绝对值；用于核对采购均价 [原字段 'cgPriceAbsTotal']",
        examples=[4278.56],
        # - - - - - - - - - -
        validation_alias="cgPriceAbsTotal",
    )
    purchase_unit_cost: float = Field(
        description="领星利润报表返回的每件商品采购均价 [原字段 'cgUnitPrice']",
        examples=[17.68],
        # - - - - - - - - - -
        validation_alias="cgUnitPrice",
    )
    purchase_cost_ratio: float = Field(
        description="采购成本占商品销售额的比例，约等于 abs(purchase_cost) / abs(product_sales)；商品销售额为 0 时返回 0 [原字段 'proportionOfCg']",
        examples=[0.5273],
        # - - - - - - - - - -
        validation_alias="proportionOfCg",
    )
    has_purchase_cost_detail: int = Field(
        description="领星返回的采购成本明细标记，不用于判断采购成本是否非零 [原字段 'hasCgPriceDetail']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="hasCgPriceDetail",
    )

    # 头程成本 ---------------------------------------------------------------
    first_mile_cost: float = Field(
        description="计入商品成本的头程物流金额 [原字段 'cgTransportCostsTotal']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="cgTransportCostsTotal",
    )
    first_mile_unit_cost: float = Field(
        description="领星利润报表返回的每件商品头程均价 [原字段 'cgTransportUnitCosts']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="cgTransportUnitCosts",
    )
    first_mile_cost_ratio: float = Field(
        description="头程成本占商品销售额的比例。候选核对公式：first_mile_cost_ratio ≈ abs(first_mile_cost) / abs(product_sales)，待非零样本验证 [原字段 'proportionOfCgTransport']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="proportionOfCgTransport",
    )
    has_first_mile_cost_detail: int = Field(
        description="领星返回的头程成本明细标记，不用于判断头程成本是否非零 [原字段 'hasCgTransportCostsDetail']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="hasCgTransportCostsDetail",
    )

    # 其他成本 ---------------------------------------------------------------
    other_costs: FloatOrNone2Zero = Field(
        description="采购和头程之外、计入商品合计成本的其他成本金额 [原字段 'cgOtherCostsTotal']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="cgOtherCostsTotal",
    )
    other_unit_cost: FloatOrNone2Zero = Field(
        description="领星利润报表返回的每件商品其他成本均价 [原字段 'cgOtherUnitCosts']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="cgOtherUnitCosts",
    )
    other_cost_ratio: FloatOrNone2Zero = Field(
        description="其他成本占商品销售额的比例。候选核对公式：other_cost_ratio ≈ abs(other_costs) / abs(product_sales)，待非零样本验证 [原字段 'proportionOfCgOtherCosts']",
        examples=[0.0],
        # - - - - - - - - - -
        validation_alias="proportionOfCgOtherCosts",
    )
    has_other_cost_detail: int = Field(
        description="领星返回的其他成本明细标记，不用于判断其他成本是否非零 [原字段 'hasCgOtherCostsDetail']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="hasCgOtherCostsDetail",
    )

    # 成本总额及占比 ---------------------------------------------------------
    cost_of_goods: float = Field(
        description=(
            "商品合计成本，采购成本、头程成本和其他成本按原正负号相加 [原字段 'totalCost']。"
            "cost_of_goods ="
            " purchase_cost"
            " + first_mile_cost"
            " + other_costs"
        ),
        examples=[-4245.99],
        # - - - - - - - - - -
        validation_alias="totalCost",
    )
    cost_of_goods_ratio: float = Field(
        description="合计成本占商品销售额的比例。cost_of_goods_ratio ≈ abs(cost_of_goods) / abs(product_sales)。商品销售额为 0 时返回 0；按返回金额核对可能有精度差 [原字段 'proportionOfTotalCost']",
        examples=[0.5273],
        # - - - - - - - - - -
        validation_alias="proportionOfTotalCost",
    )

    # 成本数量基数 -----------------------------------------------------------
    fba_product_sales_qty: int = Field(
        description="FBA 商品销售数量，不含多渠道配送 [原字段 'fbaSalesQuantity']",
        examples=[236],
        # - - - - - - - - - -
        validation_alias="fbaSalesQuantity",
    )
    fbm_product_sales_qty: int = Field(
        description="FBM 商品销售数量 [原字段 'fbmSalesQuantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="fbmSalesQuantity",
    )
    product_sales_qty: int = Field(
        description=(
            "商品销售总数量 [原字段 'totalSalesQuantity']。 "
            "product_sales_qty = "
            "fba_product_sales_qty + "
            "fbm_product_sales_qty。"
        ),
        examples=[236],
        # - - - - - - - - - -
        validation_alias="totalSalesQuantity",
    )
    fba_mcf_fulfillment_qty: int = Field(
        description="亚马逊多渠道配送（MCF）的商品数量 [原字段 'mcFbaFulfillmentFeesQuantity']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="mcFbaFulfillmentFeesQuantity",
    )
    fba_reshipment_qty: int = Field(
        description="FBA 补发或换货发出的商品数量，不含补换货退回量 [原字段 'reshipFbaProductSalesQuantity']",
        examples=[4],
        # - - - - - - - - - -
        validation_alias="reshipFbaProductSalesQuantity",
    )
    fbm_reshipment_qty: int = Field(
        description="FBM 补发或换货发出的商品数量，不含补换货退回量 [原字段 'reshipFbmProductSalesQuantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="reshipFbmProductSalesQuantity",
    )
    fba_returns_saleable_qty: int = Field(
        description="FBA 退货后重新入库且可售的商品数量 [原字段 'fbaReturnsSaleableQuantity']",
        examples=[1],
        # - - - - - - - - - -
        validation_alias="fbaReturnsSaleableQuantity",
    )
    cost_of_goods_qty: IntOrNone2Zero = Field(
        description=(
            "领星利润报表返回的商品成本净数量（带正负号），非 SDK 计算。已发放记录可按以下公式核对 [原字段 'cgQuantity']。 "
            "cost_of_goods_qty ="
            " - fba_product_sales_qty"
            " - fbm_product_sales_qty"
            " - fba_mcf_fulfillment_qty"
            " - fba_reshipment_qty"
            " - fbm_reshipment_qty"
            " + fba_returns_saleable_qty"
        ),
        examples=[-240],
        # - - - - - - - - - -
        validation_alias="cgQuantity",
    )
    cost_of_goods_abs_qty: IntOrNone2Zero = Field(
        description=(
            "领星利润报表返回的商品成本数量绝对值合计，各项数量按绝对值相加，发出和退回不相互抵销，用作采购均价的数量分母 [原字段 'cgAbsQuantity']。"
            "已发放（Disbursed）记录按以下公式核对，结果精确相等；已推迟（Deferred）记录可能不相等，以接口返回值为准。"
            "cost_of_goods_abs_qty ="
            " fba_product_sales_qty"
            " + fbm_product_sales_qty"
            " + fba_mcf_fulfillment_qty"
            " + fba_reshipment_qty"
            " + fbm_reshipment_qty"
            " + fba_returns_saleable_qty。"
        ),
        examples=[242],
        # - - - - - - - - - -
        validation_alias="cgAbsQuantity",
    )

    # 利润与回报指标 ---------------------------------------------------------
    gross_profit: float = Field(
        description=(
            "领星按报表配置计算的毛利润金额。可用平台收入、平台支出与合计成本按原符号相加核对，以接口返回值为准 [原字段 'grossProfit']。"
            "gross_profit ≈"
            " platform_income"
            " + platform_expenses"
            " + cost_of_goods"
        ),
        examples=[-2173.83],
        # - - - - - - - - - -
        validation_alias="grossProfit",
    )
    gross_profit_margin: float = Field(
        description=(
            "领星利润报表返回的毛利率。收入合计非零时，约等于毛利润除以收入合计的绝对值；以接口返回值为准 [原字段 'grossRate']。"
            "gross_profit_margin ≈ gross_profit / abs(total_income)"
        ),
        examples=[-0.3078],
        # - - - - - - - - - -
        validation_alias="grossRate",
    )
    roi: float = Field(
        description=(
            "领星利润报表返回的投资回报率。已发放按平台支出与合计成本的绝对值之和核对，已推迟按平台支出的绝对值核对；以接口返回值为准。"
            "已发放（Disbursed）：roi ≈ gross_profit / ("
            "abs(platform_expenses)"
            " + abs(cost_of_goods))；"
            "已推迟（Deferred）：roi ≈ gross_profit / abs(platform_expenses)"
        ),
        examples=[-0.2322],
    )

    # 补发与换货统计 ---------------------------------------------------------
    fba_reshipment_returned_qty: int = Field(
        description="按领星利润报表口径统计的 FBA 补发或换货退回商品件数。 [原字段 'reshipFbaProductSaleRefundsQuantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="reshipFbaProductSaleRefundsQuantity",
    )
    fbm_reshipment_returned_qty: int = Field(
        description="按领星利润报表口径统计的 FBM 补发或换货退回商品件数。 [原字段 'reshipFbmProductSaleRefundsQuantity']",
        examples=[0],
        # - - - - - - - - - -
        validation_alias="reshipFbmProductSaleRefundsQuantity",
    )
    total_reshipment_qty: int = Field(
        description=(
            "FBA 与 FBM 补发或换货的发出件数和退回件数之和，不是净出库件数。 [原字段 'totalReshipQuantity']。 "
            "total_reshipment_qty = "
            "fba_reshipment_qty + fbm_reshipment_qty "
            "+ fba_reshipment_returned_qty + fbm_reshipment_returned_qty"
        ),
        examples=[4],
        # - - - - - - - - - -
        validation_alias="totalReshipQuantity",
    )

    # 退款统计 ---------------------------------------------------------------
    total_refunds_qty: int = Field(
        description="商品退款件数，按领星利润报表口径统计。不是退款订单数，也不是 FBA 实物退货量。 [原字段 'refundsQuantity']",
        examples=[25],
        # - - - - - - - - - -
        validation_alias="refundsQuantity",
    )
    total_refunds_rate: float = Field(
        description=(
            "商品退款率，以小数表示，0.05 表示 5%。可用商品退款件数除以商品销量、多渠道销量与补（换）货合计件数之和近似核对，以接口返回值为准。 [原字段 'refundsRate']。 "
            "total_refunds_rate ≈ total_refunds_qty / ("
            "product_sales_qty + fba_mcf_fulfillment_qty + total_reshipment_qty)"
        ),
        examples=[0.1037],
        # - - - - - - - - - -
        validation_alias="refundsRate",
    )

    # FBA 退货统计 -----------------------------------------------------------
    fba_returns_unsaleable_qty: int = Field(
        description="领星利润报表中归为不可售的 FBA 退货商品件数。 [原字段 'fbaReturnsUnsaleableQuantity']",
        examples=[9],
        # - - - - - - - - - -
        validation_alias="fbaReturnsUnsaleableQuantity",
    )
    fba_returns_qty: int = Field(
        description=(
            "FBA 商品退货总件数，为可售与不可售退货件数之和，不是退款件数或退货订单数。 [原字段 'fbaReturnsQuantity']。 "
            "fba_returns_qty = fba_returns_saleable_qty + fba_returns_unsaleable_qty"
        ),
        examples=[10],
        # - - - - - - - - - -
        validation_alias="fbaReturnsQuantity",
    )
    fba_returns_rate: float = Field(
        description=(
            "FBA 商品退货率，以小数表示，0.05 表示 5%。可用 FBA 退货件数除以商品销量与亚马逊多渠道配送（MCF）销量之和近似核对，以接口返回值为准。 [原字段 'fbaReturnsQuantityRate']。 "
            "fba_returns_rate ≈ fba_returns_qty / ("
            "product_sales_qty + fba_mcf_fulfillment_qty)"
        ),
        examples=[0.0422],
        # - - - - - - - - - -
        validation_alias="fbaReturnsQuantityRate",
    )

    # 其他 ----------------------------------------------------------------------------------------------------

    # 币种信息 ---------------------------------------------------------------
    currency_code: str = Field(
        description="本条利润报表记录的币种代码，例如 USD、EUR、JPY。",
        examples=["USD"],
        # - - - - - - - - - -
        validation_alias="currencyCode",
    )
    currency_symbol: str = Field(
        description="币种的显示符号或文本，例如 $、CA$、JP¥，不能用来唯一识别币种。 [原字段 'currencyIcon']",
        examples=["$"],
        # - - - - - - - - - -
        validation_alias="currencyIcon",
    )

    # 交易状态与结算金额 -----------------------------------------------------
    transaction_status: str = Field(
        description="本条利润报表记录的交易状态码，如 Disbursed、Deferred；不是查询条件，也不表示银行到账状态。",
        examples=["Disbursed"],
        # - - - - - - - - - -
        validation_alias="transactionStatusCode",
    )
    transaction_status_desc: str = Field(
        description="交易状态的显示文字，如已发放、已推迟，以接口返回为准。",
        examples=["已发放"],
        # - - - - - - - - - -
        validation_alias="transactionStatus",
    )
    deferred_settlement_status: str = Field(
        description="领星返回的延迟结算子状态码，已发放记录也可能有值。",
        examples=["Disbursed"],
        # - - - - - - - - - -
        validation_alias="deferredSubStatusCode",
    )
    deferred_settlement_status_desc: str = Field(
        description="延迟结算子状态的显示文字，可能为空字符串。",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="deferredSubStatus",
    )
    deferred_settlement: float = Field(
        description=(
            "领星返回的延迟结算相关金额，已发放记录也可能非零，不表示待发放余额。"
            "接口未返回此字段时默认为 0.0。"
        ),
        examples=[5873.23],
        # - - - - - - - - - -
        default=0.0,
        validation_alias="deferredSettlementAmount",
    )
    settlement_subtotal: float = Field(
        description=(
            "领星利润报表返回的结算小计，不表示银行到账金额。"
            "接口未返回此字段时默认为 0.0。"
        ),
        examples=[5873.23],
        # - - - - - - - - - -
        default=0.0,
        validation_alias="settlementSubtotal",
    )

    # 报告时间 ---------------------------------------------------------------
    report_date_loc: str = Field(
        description=(
            "领星返回的本地报表归属日期。合法完整日期保留原日期；"
            "原值仅有年月时，以该月第一天表示。"
            "不代表实际结算日，也不保证落在查询日期范围内。"
        ),
        examples=["2026-10-20"],
        # - - - - - - - - - -
        validation_alias="postedDateLocale",
    )
    report_time_loc: StrOrNone2Blank = Field(
        description="领星返回的本地报告时间；返回 null 时转为空字符串。",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="postedDateDayLocale",
    )
    report_start_time_loc: StrOrNone2Blank = Field(
        description="领星返回的本地报告起始时间；返回 null 时转为空字符串，不用查询开始日期补齐。",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="minPostedDateDayLocale",
    )
    report_end_time_loc: StrOrNone2Blank = Field(
        description="领星返回的本地报告结束时间；返回 null 时转为空字符串，不用查询结束日期补齐。",
        examples=[""],
        # - - - - - - - - - -
        validation_alias="maxPostedDateDayLocale",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("custom_other_fees", mode="before")
    @classmethod
    def _validate_custom_other_fees(cls, v: Iterable[object] | None) -> list[CustomOtherFee]:
        if v is None:
            return []
        return [CustomOtherFee.model_validate(i) for i in v]


    @field_validator("report_date_loc", mode="after")
    @classmethod
    def _validate_report_date_loc(cls, value: str) -> str:
        """沿用 cyTimes 解析规则，将报告月份或日期规范为完整日期。"""
        return _parse(value, default=utils.DEFAULT_DATE).strftime("%Y-%m-%d")


# . Income Statement Sellers
class IncomeStatementSeller(IncomeStatement):
    """损益报告-店铺维度"""

    sid: int = Field(
        description="领星店铺 ID。",
        examples=[1],
    )
    seller_name: str = Field(
        description="领星店铺名称 [原字段 'storeName']",
        examples=["Store-US"],
        # - - - - - - - - - -
        validation_alias="storeName",
    )
    country: str = Field(
        description="店铺所属站点的国家或地区中文名称。",
        examples=["美国"],
    )
    country_code: str = Field(
        description="店铺所属站点的国家或地区代码，保留接口原值 [原字段 'countryCode']",
        examples=["US"],
        # - - - - - - - - - -
        validation_alias="countryCode",
    )
    operator_names: StrOrNone2Blank = Field(
        description="店铺负责人名称，多人以英文逗号分隔；显式 null 转为空字符串 [原字段 'sellerPrincipalRealname']",
        examples=["白小白,黑小黑"],
        # - - - - - - - - - -
        validation_alias="sellerPrincipalRealname",
    )


class IncomeStatementSellers(ResponseV1, FlattenDataRecords):
    """损益报告-店铺维度列表"""

    data: list[IncomeStatementSeller] = Field(
        description="店铺维度利润报表记录列表；由原始 data.records 展平，空页返回空列表。",
        examples=[
            [{'fbm_product_sales': 0.0,
              'fbm_product_sales_refunds': 0.0,
              'fba_product_sales': 8052.37,
              'fba_product_sales_refunds': -997.42,
              'product_sales': 8052.37,
              'fba_inventory_credits': 42.99,
              'fba_inventory_credit_qty': 2,
              'fba_liquidation_proceeds': 0.0,
              'fba_liquidation_proceeds_adj': 0.0,
              'shipping_credits': 231.85,
              'shipping_credit_refunds': -23.44,
              'giftwrap_credits': 0.0,
              'giftwrap_credit_refunds': 0.0,
              'promotional_rebates': -299.21,
              'promotional_rebate_refunds': 56.04,
              'a2z_guarantee_claims': 0.0,
              'chargebacks': 0.0,
              'amazon_shipping_reimbursement': 0.0,
              'safe_t_reimbursement': 0.0,
              'other_reimbursement': 0.0,
              'points_granted': 0.0,
              'points_returned': 0.0,
              'misc_income': 0.0,
              'netco_transaction': 0.0,
              'clawbacks': 0.0,
              'cash_on_delivery': 0.0,
              'commingling_vat_income': 0.0,
              'other_income': 0.0,
              'total_sales_refunds': -964.82,
              'total_income': 7063.18,
              'selling_fees': -1160.32,
              'fba_fulfillment_fees': -951.46,
              'fba_mcf_fulfillment_fees': -8.07,
              'fba_mcf_fulfillment_fees_alloc': 0.0,
              'fba_mcf_preferred_fees_alloc': 0.0,
              'fba_customer_return_processing_fees_alloc': 0.0,
              'fba_customer_return_logistics_fees_alloc': 0.0,
              'fba_transaction_fees': -959.53,
              'other_transaction_fees': 0.0,
              'fba_storage_fees': -2.81,
              'fba_storage_fees_alloc': -0.01,
              'fba_storage_fees_accr': 0.0,
              'fba_storage_fees_accr_reversal': 0.0,
              'fba_lt_storage_fees': 0.0,
              'fba_lt_storage_fees_alloc': 0.0,
              'fba_lt_storage_fees_accr': 0.0,
              'fba_lt_storage_fees_accr_reversal': 0.0,
              'fba_overage_fees_alloc': 0.0,
              'fba_storage_renewal_fees_alloc': 0.0,
              'fba_storage_reservation_fees_alloc': 0.0,
              'fba_disposal_fees_alloc': 0.0,
              'fba_disposal_qty': 0,
              'fba_removal_fees_alloc': 0.0,
              'fba_removal_qty': 0,
              'fba_inbound_transportation_program_fees_alloc': 0.0,
              'fba_inbound_defect_fees_alloc': 0.0,
              'fba_partnered_carrier_shipment_fees_alloc': 0.0,
              'awd_storage_fees_alloc': 0.0,
              'awd_processing_fees_alloc': 0.0,
              'awd_transportation_fees_alloc': 0.0,
              'awd_satellite_storage_fees_alloc': 0.0,
              'fba_inventory_fees_adj_alloc': 0.0,
              'fba_inventory_other_fees_alloc': 0.0,
              'fba_inventory_and_inbound_services_fees': -2.82,
              'fba_labeling_fees_alloc': 0.0,
              'fba_polybagging_fees_alloc': 0.0,
              'fba_bubblewrap_fees_alloc': 0.0,
              'fba_taping_fees_alloc': 0.0,
              'agl_inbound_fees_alloc': 0.0,
              'send_inbound_fees_alloc': 0.0,
              'fba_international_inbound_fees_alloc': 0.0,
              'fba_inbound_convenience_fees_alloc': 0.0,
              'subscription_fees_alloc': 0.0,
              'coupon_fees_alloc': 0.0,
              'deal_fees_alloc': -2482.99,
              'vine_fees_alloc': 0.0,
              'early_reviewer_program_fees_alloc': 0.0,
              'promotion_and_subscription_fees': -2482.99,
              'other_service_fees_alloc': 0.0,
              'fba_liquidation_fees_alloc': 0.0,
              'shipping_label_purchases': 0.0,
              'carrier_shipping_label_adj': 0.0,
              'fba_manual_processing_fees_alloc': 0.0,
              'mfn_postage_fees_alloc': 0.0,
              'receivables_deductions_alloc': 0.0,
              'amazon_shipping_charge_adj_alloc': 0.0,
              'platform_other_fees': 0.0,
              'ads_sp_cost': -419.0,
              'ads_sb_cost': -90.35,
              'ads_sbv_cost': 0.0,
              'ads_sd_cost': 0.0,
              'ads_amazon_live_cost_alloc': 0.0,
              'ads_creator_connections_cost_alloc': 0.0,
              'ads_sponsored_tv_cost_alloc': 0.0,
              'ads_retail_sponsored_cost_alloc': 0.0,
              'ads_cost_diff_alloc': 0.0,
              'ads_cost': -509.35,
              'ads_sp_sales': 2980.24,
              'ads_sb_sales': 251.52,
              'ads_sbv_sales': 28.89,
              'ads_sd_sales': 0.0,
              'ads_sales': 3260.65,
              'ads_sp_sales_qty': 88,
              'ads_sb_sales_qty': 6,
              'ads_sbv_sales_qty': 1,
              'ads_sd_sales_qty': 0,
              'ads_sales_qty': 95,
              'adjustments': 0.0,
              'selling_fee_refunds': 143.66,
              'fba_transaction_fee_refunds': 6.99,
              'refund_administration_fees': -26.66,
              'other_transaction_fee_refunds': 0.0,
              'ads_cost_refunds': 0.0,
              'shipping_label_refunds': 0.0,
              'points_adjusted': 0.0,
              'total_fee_refunds': 123.99,
              'custom_promotion_principal': 0.0,
              'custom_promotion_commission': 0.0,
              'custom_promotion_fees': 0.0,
              'custom_other_fees': [],
              'platform_income': 7187.17,
              'platform_expenses': -5115.01,
              'product_tax_collected': 554.33,
              'shipping_tax_collected': 1.4,
              'giftwrap_tax_collected': 0.0,
              'promotional_rebate_tax_collected': 0.0,
              'vat_gst_tax_collected': 0.0,
              'tcs_igst_collected': 0.0,
              'tcs_sgst_collected': 0.0,
              'tcs_cgst_collected': 0.0,
              'sales_tax_collected': 555.73,
              'sales_tax_withheld': -555.73,
              'product_tax_refunded': -59.87,
              'shipping_tax_refunded': 0.0,
              'giftwrap_tax_refunded': 0.0,
              'promotional_rebate_tax_refunded': 0.0,
              'vat_gst_tax_refunded': 0.0,
              'tcs_igst_refunded': 0.0,
              'tcs_sgst_refunded': 0.0,
              'tcs_cgst_refunded': 0.0,
              'sales_tax_refunded': -59.87,
              'refund_tax_withheld': 59.87,
              'commingling_vat_expenses': 0.0,
              'tds_section_194o_net': 0.0,
              'product_tax_adj_alloc': 0.0,
              'gross_profit_tax': 0.0,
              'purchase_cost': -4245.99,
              'purchase_abs_cost': 4278.56,
              'purchase_unit_cost': 17.68,
              'purchase_cost_ratio': 0.5273,
              'has_purchase_cost_detail': 1,
              'first_mile_cost': 0.0,
              'first_mile_unit_cost': 0.0,
              'first_mile_cost_ratio': 0.0,
              'has_first_mile_cost_detail': 1,
              'other_costs': 0.0,
              'other_unit_cost': 0.0,
              'other_cost_ratio': 0.0,
              'has_other_cost_detail': 0,
              'cost_of_goods': -4245.99,
              'cost_of_goods_ratio': 0.5273,
              'fba_product_sales_qty': 236,
              'fbm_product_sales_qty': 0,
              'product_sales_qty': 236,
              'fba_mcf_fulfillment_qty': 1,
              'fba_reshipment_qty': 4,
              'fbm_reshipment_qty': 0,
              'fba_returns_saleable_qty': 1,
              'cost_of_goods_qty': -240,
              'cost_of_goods_abs_qty': 242,
              'gross_profit': -2173.83,
              'gross_profit_margin': -0.3078,
              'roi': -0.2322,
              'fba_reshipment_returned_qty': 0,
              'fbm_reshipment_returned_qty': 0,
              'total_reshipment_qty': 4,
              'total_refunds_qty': 25,
              'total_refunds_rate': 0.1037,
              'fba_returns_unsaleable_qty': 9,
              'fba_returns_qty': 10,
              'fba_returns_rate': 0.0422,
              'currency_code': 'USD',
              'currency_symbol': '$',
              'transaction_status': 'Disbursed',
              'transaction_status_desc': '已发放',
              'deferred_settlement_status': 'Disbursed',
              'deferred_settlement_status_desc': '',
              'deferred_settlement': 5873.23,
              'settlement_subtotal': 5873.23,
              'report_date_loc': '2026-10-20',
              'report_time_loc': '',
              'report_start_time_loc': '',
              'report_end_time_loc': '',
              'sid': 1,
              'seller_name': 'Store-US',
              'country': '美国',
              'country_code': 'US',
              'operator_names': '白小白,黑小黑'}]
        ],
    )


# . Income Statement Asins
class IncomeStatementAsin(IncomeStatement):
    """损益报告-商品维度明细"""

    id: str = Field(
        description="领星返回的报表记录 ID，不是业务唯一键。",
        examples=['77207311447236838082653795538615929656636485570513643555739505365981082140794'],
    )
    sid: int = Field(
        description="领星随该记录返回的单个店铺 ID；记录涉及多个店铺时，完整的店铺 ID 列表见 sids。",
        examples=[10001],
    )
    sids: list[int] = Field(
        description="该记录涉及的领星店铺 ID 列表。",
        examples=[[10001]],
    )
    seller_names: list[str] = Field(
        description="该记录涉及的店铺名称列表。",
        examples=[['示例店铺']],
        # - - - - - - - - - -
        validation_alias="storeName",
    )
    country_code: str = Field(
        description="领星随该记录返回的国家代码。",
        examples=['US'],
        # - - - - - - - - - -
        validation_alias="countryCode",
    )
    countries: list[str] = Field(
        description="该记录涉及的国家名称列表。",
        examples=[['美国']],
        # - - - - - - - - - -
        validation_alias="country",
    )
    asin: str = Field(
        description="该记录对应的亚马逊商品 ASIN。",
        examples=['A0AAA0AAAA'],
    )
    parent_asin: str = Field(
        description="领星返回的商品父 ASIN。",
        examples=['A0AAA0AAAA'],
        # - - - - - - - - - -
        validation_alias="parentAsin",
    )
    asins: list[str] = Field(
        description="领星返回的关联 ASIN 列表。",
        examples=[['A0AAA0AAAA']],
    )
    lsku: StrOrNone2Blank = Field(
        description="该商品在领星关联的本地 SKU，不是亚马逊 MSKU。",
        examples=['LOCAL0001'],
        # - - - - - - - - - -
        validation_alias="localSku",
    )
    product_name: StrOrNone2Blank = Field(
        description="领星本地商品名称，与亚马逊商品标题分开。",
        examples=['示例商品'],
        # - - - - - - - - - -
        validation_alias="localName",
    )
    product_model: StrOrNone2Blank = Field(
        description="领星返回的商品型号。",
        examples=['示例'],
        # - - - - - - - - - -
        validation_alias="model",
    )
    category_name: StrOrNone2Blank = Field(
        description="领星本地商品分类名称。",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="categoryName",
    )
    brand_name: StrOrNone2Blank = Field(
        description="领星本地商品品牌名称。",
        examples=['品牌名称'],
        # - - - - - - - - - -
        validation_alias="brandName",
    )
    title: StrOrNone2Blank = Field(
        description="亚马逊商品标题。",
        examples=['Example product'],
        # - - - - - - - - - -
        validation_alias="itemName",
    )
    thumbnail_url: StrOrNone2Blank = Field(
        description="亚马逊商品缩略图链接。",
        examples=['https://example.test/image.jpg'],
        # - - - - - - - - - -
        validation_alias="smallImageUrl",
    )
    developer_name: StrOrNone2Blank = Field(
        description="该商品的产品开发负责人姓名。",
        examples=['白小白'],
        # - - - - - - - - - -
        validation_alias="productDeveloperRealname",
    )
    operator_names: list[str] = Field(
        description="该商品的负责人姓名列表。",
        examples=[['白小白']],
        # - - - - - - - - - -
        validation_alias="principalRealname",
    )
    tag_ids: list[int] = Field(
        description="亚马逊 Listing 的标签 ID 列表。",
        examples=[[10001]],
        # - - - - - - - - - -
        validation_alias="listingTagIds",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("sids", "asins", "operator_names", "tag_ids", mode="before")
    @classmethod
    def _validate_comma_separated_fields(cls, v: str | None) -> list[str]:
        if v is None or v == "":
            return []
        return v.split(",")

    @field_validator("seller_names", "countries", mode="before")
    @classmethod
    def _validate_to_list(cls, v: object) -> object:
        return [v] if isinstance(v, str) else v


class IncomeStatementAsins(ResponseV1, FlattenDataRecords):
    """损益报告-商品维度列表"""

    data: list[IncomeStatementAsin] = Field(
        description="损益报告的 ASIN 维度记录列表，来自 data.records。",
        examples=[[{'fbm_product_sales': 0.0,
           'fbm_product_sales_refunds': 0.0,
           'fba_product_sales': 15269.22,
           'fba_product_sales_refunds': -745.11,
           'product_sales': 15269.22,
           'fba_inventory_credits': 459.05,
           'fba_inventory_credit_qty': 20,
           'fba_liquidation_proceeds': 0.0,
           'fba_liquidation_proceeds_adj': 0.0,
           'shipping_credits': 287.33,
           'shipping_credit_refunds': -16.69,
           'giftwrap_credits': 0.0,
           'giftwrap_credit_refunds': 0.0,
           'promotional_rebates': -311.56,
           'promotional_rebate_refunds': 21.19,
           'a2z_guarantee_claims': 0.0,
           'chargebacks': 0.0,
           'amazon_shipping_reimbursement': 0.0,
           'safe_t_reimbursement': 0.0,
           'other_reimbursement': 0.0,
           'points_granted': 0.0,
           'points_returned': 0.0,
           'misc_income': 0.0,
           'netco_transaction': 0.0,
           'clawbacks': 0.0,
           'cash_on_delivery': 0.0,
           'commingling_vat_income': 0.0,
           'other_income': 0.0,
           'total_sales_refunds': -740.61,
           'total_income': 14963.43,
           'selling_fees': -2283.11,
           'fba_fulfillment_fees': -2024.44,
           'fba_mcf_fulfillment_fees': 0.0,
           'fba_mcf_fulfillment_fees_alloc': 0.0,
           'fba_mcf_preferred_fees_alloc': 0.0,
           'fba_customer_return_processing_fees_alloc': 0.0,
           'fba_customer_return_logistics_fees_alloc': 0.0,
           'fba_transaction_fees': -2024.44,
           'other_transaction_fees': 0.0,
           'fba_storage_fees': -27.57,
           'fba_storage_fees_alloc': 0.09,
           'fba_storage_fees_accr': 0.0,
           'fba_storage_fees_accr_reversal': 0.0,
           'fba_lt_storage_fees': -6.37,
           'fba_lt_storage_fees_alloc': 0.06,
           'fba_lt_storage_fees_accr': 0.0,
           'fba_lt_storage_fees_accr_reversal': 0.0,
           'fba_overage_fees_alloc': 0.0,
           'fba_storage_renewal_fees_alloc': 0.0,
           'fba_storage_reservation_fees_alloc': 0.0,
           'fba_disposal_fees_alloc': 0.0,
           'fba_disposal_qty': 0,
           'fba_removal_fees_alloc': -5.52,
           'fba_removal_qty': 12,
           'fba_inbound_transportation_program_fees_alloc': 0.0,
           'fba_inbound_defect_fees_alloc': -5.95,
           'fba_partnered_carrier_shipment_fees_alloc': -37.38,
           'awd_storage_fees_alloc': 0.0,
           'awd_processing_fees_alloc': 0.0,
           'awd_transportation_fees_alloc': 0.0,
           'awd_satellite_storage_fees_alloc': 0.0,
           'fba_inventory_fees_adj_alloc': 0.0,
           'fba_inventory_other_fees_alloc': 0.0,
           'fba_inventory_and_inbound_services_fees': -82.64,
           'fba_labeling_fees_alloc': 0.0,
           'fba_polybagging_fees_alloc': 0.0,
           'fba_bubblewrap_fees_alloc': 0.0,
           'fba_taping_fees_alloc': 0.0,
           'agl_inbound_fees_alloc': 0.0,
           'send_inbound_fees_alloc': 0.0,
           'fba_international_inbound_fees_alloc': 0.0,
           'fba_inbound_convenience_fees_alloc': -0.02,
           'subscription_fees_alloc': -4.63,
           'coupon_fees_alloc': 0.0,
           'deal_fees_alloc': -435.06,
           'vine_fees_alloc': -18.98,
           'early_reviewer_program_fees_alloc': 0.0,
           'promotion_and_subscription_fees': -458.67,
           'other_service_fees_alloc': 0.0,
           'fba_liquidation_fees_alloc': 0.0,
           'shipping_label_purchases': 0.0,
           'carrier_shipping_label_adj': 0.0,
           'fba_manual_processing_fees_alloc': 0.0,
           'mfn_postage_fees_alloc': 0.0,
           'receivables_deductions_alloc': 0.0,
           'amazon_shipping_charge_adj_alloc': 0.0,
           'platform_other_fees': 0.0,
           'ads_sp_cost': -630.57,
           'ads_sb_cost': -258.91,
           'ads_sbv_cost': 0.0,
           'ads_sd_cost': -7.74,
           'ads_amazon_live_cost_alloc': 0.0,
           'ads_creator_connections_cost_alloc': 0.0,
           'ads_sponsored_tv_cost_alloc': 0.0,
           'ads_retail_sponsored_cost_alloc': 0.0,
           'ads_cost_diff_alloc': 0.0,
           'ads_cost': -897.22,
           'ads_sp_sales': 1612.54,
           'ads_sb_sales': 708.76,
           'ads_sbv_sales': 209.94,
           'ads_sd_sales': 0.0,
           'ads_sales': 2531.24,
           'ads_sp_sales_qty': 50,
           'ads_sb_sales_qty': 22,
           'ads_sbv_sales_qty': 10,
           'ads_sd_sales_qty': 0,
           'ads_sales_qty': 82,
           'adjustments': -59.25,
           'selling_fee_refunds': 112.07,
           'fba_transaction_fee_refunds': 0.0,
           'refund_administration_fees': -22.42,
           'other_transaction_fee_refunds': 0.0,
           'ads_cost_refunds': 0.0,
           'shipping_label_refunds': 0.0,
           'points_adjusted': 0.0,
           'total_fee_refunds': 89.65,
           'custom_promotion_principal': 0.0,
           'custom_promotion_commission': 0.0,
           'custom_promotion_fees': 0.0,
           'custom_other_fees': [],
           'platform_income': 15053.08,
           'platform_expenses': -5805.35,
           'product_tax_collected': 1100.71,
           'shipping_tax_collected': 0.74,
           'giftwrap_tax_collected': 0.0,
           'promotional_rebate_tax_collected': 0.0,
           'vat_gst_tax_collected': 2.92,
           'tcs_igst_collected': 0.0,
           'tcs_sgst_collected': 0.0,
           'tcs_cgst_collected': 0.0,
           'sales_tax_collected': 1104.37,
           'sales_tax_withheld': -1104.37,
           'product_tax_refunded': -55.27,
           'shipping_tax_refunded': 0.0,
           'giftwrap_tax_refunded': 0.0,
           'promotional_rebate_tax_refunded': 0.0,
           'vat_gst_tax_refunded': -0.21,
           'tcs_igst_refunded': 0.0,
           'tcs_sgst_refunded': 0.0,
           'tcs_cgst_refunded': 0.0,
           'sales_tax_refunded': -55.48,
           'refund_tax_withheld': 56.23,
           'commingling_vat_expenses': 0.0,
           'tds_section_194o_net': 0.0,
           'product_tax_adj_alloc': 0.0,
           'gross_profit_tax': 0.0,
           'purchase_cost': -8581.01,
           'purchase_abs_cost': 9193.57,
           'purchase_unit_cost': 18.03,
           'purchase_cost_ratio': 0.562,
           'has_purchase_cost_detail': 1,
           'first_mile_cost': 0.0,
           'first_mile_unit_cost': 0.0,
           'first_mile_cost_ratio': 0.0,
           'has_first_mile_cost_detail': 1,
           'other_costs': 0.0,
           'other_unit_cost': 0.0,
           'other_cost_ratio': 0.0,
           'has_other_cost_detail': 0,
           'cost_of_goods': -8581.01,
           'cost_of_goods_ratio': 0.562,
           'fba_product_sales_qty': 481,
           'fbm_product_sales_qty': 0,
           'product_sales_qty': 481,
           'fba_mcf_fulfillment_qty': 0,
           'fba_reshipment_qty': 11,
           'fbm_reshipment_qty': 0,
           'fba_returns_saleable_qty': 18,
           'cost_of_goods_qty': -474,
           'cost_of_goods_abs_qty': 510,
           'gross_profit': 666.72,
           'gross_profit_margin': 0.0446,
           'roi': 0.0463,
           'fba_reshipment_returned_qty': 0,
           'fbm_reshipment_returned_qty': 0,
           'total_reshipment_qty': 11,
           'total_refunds_qty': 24,
           'total_refunds_rate': 0.0488,
           'fba_returns_unsaleable_qty': 13,
           'fba_returns_qty': 31,
           'fba_returns_rate': 0.0644,
           'currency_code': 'USD',
           'currency_symbol': '$',
           'transaction_status': 'Disbursed',
           'transaction_status_desc': '已发放',
           'deferred_settlement_status': 'Disbursed',
           'deferred_settlement_status_desc': '',
           'deferred_settlement': 0.0,
           'settlement_subtotal': 0.0,
           'report_date_loc': '2026-10-01',
           'report_time_loc': '',
           'report_start_time_loc': '',
           'report_end_time_loc': '',
           'id': '77207311447236838082653795538615929656636485570513643555739505365981082140794',
           'sid': 10001,
           'sids': [10001],
           'seller_names': ['示例店铺'],
           'country_code': 'US',
           'countries': ['美国'],
           'asin': 'A0AAA0AAAA',
           'parent_asin': 'A0AAA0AAAA',
           'asins': ['A0AAA0AAAA'],
           'lsku': 'LOCAL0001',
           'product_name': '示例商品',
           'product_model': '示例',
           'category_name': '',
           'brand_name': '品牌名称',
           'title': 'Example product',
           'thumbnail_url': 'https://example.test/image.jpg',
           'developer_name': '白小白',
           'operator_names': ['白小白'],
           'tag_ids': [10001]}]],
    )


# . Income Statement Mskus
class IncomeStatementMsku(IncomeStatement):
    """损益报告-亚马逊SKU维度明细"""

    exchange_rate: float = Field(
        description="领星返回的金额换算汇率 [原字段 'exchangeRate']",
        examples=[1.0],
        # - - - - - - - - - -
        validation_alias="exchangeRate",
    )

    purchase_cost_details: StrOrNone2Blank = Field(
        description="采购成本明细 [原字段 'cgPriceDetails']",
        examples=[
            "[{\"reship_fba_product_sales_quantity\":{\"quantity\":0,\"amount\":0.0,\"typeNameCn\":\"FBA补（换）货\"},"
            "\"reship_fbm_product_sales_quantity\":{\"quantity\":0,\"amount\":0.0,\"typeNameCn\":\"FBM补（换）货'\"},\""
            "principal_fba_product_sales_quantity\":{\"quantity\":0,\"amount\":0.0,\"typeNameCn\":\"FBA销售\"},\"mc"
            "_fba_fulfillment_fees_quantity\":{\"quantity\":0,\"amount\":0.0,\"typeNameCn\":\"多渠道销售\"},\"principa"
            "l_fbm_product_sales_quantity\":{\"quantity\":0,\"amount\":0.0,\"typeNameCn\":\"FBM销售\"},\"fba_return"
            "s_quantity\":{\"quantity\":0,\"amount\":0.0,\"typeNameCn\":\"退货数（可售）\"}}]",
        ],
        # - - - - - - - - - -
        validation_alias="cgPriceDetails",
    )

    first_mile_cost_details: StrOrNone2Blank = Field(
        description="头程成本明细 [原字段 'cgTransportCostsDetails']",
        examples=[
            "[{\"principal_fbm_product_sales_quantity\":{\"quantity\":0,\"amount\":0.0,\"typeNameCn\":\"FBM销售\"},"
            "\"mc_fba_fulfillment_fees_quantity\":{\"quantity\":0,\"amount\":0.0,\"typeNameCn\":\"多渠道销售\"},\"reshi"
            "p_fbm_product_sales_quantity\":{\"quantity\":0,\"amount\":0.0,\"typeNameCn\":\"FBM补（换）货'\"},\"reship"
            "_fba_product_sales_quantity\":{\"quantity\":0,\"amount\":0.0,\"typeNameCn\":\"FBA补（换）货\"},\"fba_retu"
            "rns_quantity\":{\"quantity\":0,\"amount\":0.0,\"typeNameCn\":\"退货数（可售）\"},\"principal_fba_product_sa"
            "les_quantity\":{\"quantity\":0,\"amount\":0.0,\"typeNameCn\":\"FBA销售\"}}]",
        ],
        # - - - - - - - - - -
        validation_alias="cgTransportCostsDetails",
    )

    other_cost_details: StrOrNone2Blank = Field(
        description="其他成本明细 [原字段 'cgOtherCostsDetails']",
        examples=[
            "null,",
        ],
        # - - - - - - - - - -
        validation_alias="cgOtherCostsDetails",
    )

    id: str = Field(
        description="记录 ID，不作为业务唯一键。",
        examples=['42124890878798556094843235077021718223868304916092899517576003354442521162646'],
    )
    sid: int = Field(
        description="领星店铺 ID。",
        examples=[10001],
    )
    seller_name: str = Field(
        description="领星店铺名称 [原字段 'storeName']",
        examples=['示例店铺'],
        # - - - - - - - - - -
        validation_alias="storeName",
    )
    country: str = Field(
        description="店铺所属站点的国家或地区中文名称。",
        examples=['美国'],
    )
    country_code: str = Field(
        description="店铺所属站点的国家或地区代码，保留接口原值 [原字段 'countryCode']",
        examples=['US'],
        # - - - - - - - - - -
        validation_alias="countryCode",
    )
    asin: str = Field(
        description="商品 ASIN。",
        examples=['A0AAA0AAAA'],
    )
    parent_asin: str = Field(
        description="商品的父 ASIN [原字段 'parentAsin']",
        examples=['A0AAA0AAAA'],
        # - - - - - - - - - -
        validation_alias="parentAsin",
    )
    msku: str = Field(
        description="亚马逊 SKU。",
        examples=['示例'],
    )
    lsku: StrOrNone2Blank = Field(
        description="领星本地 SKU；显式 null 转为空字符串 [原字段 'localSku']",
        examples=['LOCAL0001'],
        # - - - - - - - - - -
        validation_alias="localSku",
    )
    product_name: StrOrNone2Blank = Field(
        description="领星本地商品名称；显式 null 转为空字符串 [原字段 'localName']",
        examples=['示例商品'],
        # - - - - - - - - - -
        validation_alias="localName",
    )
    product_model: StrOrNone2Blank = Field(
        description="领星本地产品型号；显式 null 转为空字符串 [原字段 'model']",
        examples=['示例'],
        # - - - - - - - - - -
        validation_alias="model",
    )
    category_name: StrOrNone2Blank = Field(
        description="领星本地产品分类名称；显式 null 转为空字符串 [原字段 'categoryName']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="categoryName",
    )
    brand_name: StrOrNone2Blank = Field(
        description="领星本地产品品牌名称；显式 null 转为空字符串 [原字段 'brandName']",
        examples=['品牌名称'],
        # - - - - - - - - - -
        validation_alias="brandName",
    )
    title: StrOrNone2Blank = Field(
        description="亚马逊商品标题；显式 null 转为空字符串 [原字段 'itemName']",
        examples=['Example product'],
        # - - - - - - - - - -
        validation_alias="itemName",
    )
    thumbnail_url: StrOrNone2Blank = Field(
        description="亚马逊商品缩略图链接；显式 null 转为空字符串 [原字段 'smallImageUrl']",
        examples=['https://example.test/image.jpg'],
        # - - - - - - - - - -
        validation_alias="smallImageUrl",
    )
    developer_name: StrOrNone2Blank = Field(
        description="该商品的产品开发负责人姓名；显式 null 转为空字符串 [原字段 'productDeveloperRealname']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="productDeveloperRealname",
    )
    operator_names: list[str] = Field(
        description="该商品的负责人姓名列表 [原字段 'principalRealname']",
        examples=[["白小白"]],
        # - - - - - - - - - -
        validation_alias="principalRealname",
    )
    tag_ids: list[int] = Field(
        description="亚马逊 Listing 的标签 ID 列表 [原字段 'listingTagIds']",
        examples=[[10001]],
        # - - - - - - - - - -
        validation_alias="listingTagIds",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("operator_names", "tag_ids", mode="before")
    @classmethod
    def _validate_comma_separated_fields(cls, v: str | None) -> list[str]:
        if v is None or v == "":
            return []
        return v.split(",")


class IncomeStatementMskus(ResponseV1, FlattenDataRecords):
    """损益报告-亚马逊SKU维度列表"""

    data: list[IncomeStatementMsku] = Field(
        description="损益报告的亚马逊 SKU 维度记录列表，来自 data.records。",
        examples=[[{'fbm_product_sales': 0.0,
           'fbm_product_sales_refunds': 0.0,
           'fba_product_sales': 2190.37,
           'fba_product_sales_refunds': -144.45,
           'product_sales': 2190.37,
           'fba_inventory_credits': 0.0,
           'fba_inventory_credit_qty': 0,
           'fba_liquidation_proceeds': 0.0,
           'fba_liquidation_proceeds_adj': 0.0,
           'shipping_credits': 77.54,
           'shipping_credit_refunds': -4.49,
           'giftwrap_credits': 0.0,
           'giftwrap_credit_refunds': 0.0,
           'promotional_rebates': -105.92,
           'promotional_rebate_refunds': 7.38,
           'a2z_guarantee_claims': 0.0,
           'chargebacks': 0.0,
           'amazon_shipping_reimbursement': 0.0,
           'safe_t_reimbursement': 0.0,
           'other_reimbursement': 0.0,
           'points_granted': 0.0,
           'points_returned': 0.0,
           'misc_income': 0.0,
           'netco_transaction': 0.0,
           'clawbacks': 0.0,
           'cash_on_delivery': 0.0,
           'commingling_vat_income': 0.0,
           'other_income': 0.0,
           'total_sales_refunds': -141.56,
           'total_income': 2020.43,
           'selling_fees': -323.61,
           'fba_fulfillment_fees': -294.1,
           'fba_mcf_fulfillment_fees': 0.0,
           'fba_mcf_fulfillment_fees_alloc': 0.0,
           'fba_mcf_preferred_fees_alloc': 0.0,
           'fba_customer_return_processing_fees_alloc': 0.0,
           'fba_customer_return_logistics_fees_alloc': 0.0,
           'fba_transaction_fees': -294.1,
           'other_transaction_fees': 0.0,
           'fba_storage_fees': -0.44,
           'fba_storage_fees_alloc': -0.01,
           'fba_storage_fees_accr': 0.0,
           'fba_storage_fees_accr_reversal': 0.0,
           'fba_lt_storage_fees': 0.0,
           'fba_lt_storage_fees_alloc': 0.0,
           'fba_lt_storage_fees_accr': 0.0,
           'fba_lt_storage_fees_accr_reversal': 0.0,
           'fba_overage_fees_alloc': 0.0,
           'fba_storage_renewal_fees_alloc': 0.0,
           'fba_storage_reservation_fees_alloc': 0.0,
           'fba_disposal_fees_alloc': 0.0,
           'fba_disposal_qty': 0,
           'fba_removal_fees_alloc': 0.0,
           'fba_removal_qty': 0,
           'fba_inbound_transportation_program_fees_alloc': 0.0,
           'fba_inbound_defect_fees_alloc': 0.0,
           'fba_partnered_carrier_shipment_fees_alloc': 0.0,
           'awd_storage_fees_alloc': 0.0,
           'awd_processing_fees_alloc': 0.0,
           'awd_transportation_fees_alloc': 0.0,
           'awd_satellite_storage_fees_alloc': 0.0,
           'fba_inventory_fees_adj_alloc': 0.0,
           'fba_inventory_other_fees_alloc': 0.0,
           'fba_inventory_and_inbound_services_fees': -0.45,
           'fba_labeling_fees_alloc': 0.0,
           'fba_polybagging_fees_alloc': 0.0,
           'fba_bubblewrap_fees_alloc': 0.0,
           'fba_taping_fees_alloc': 0.0,
           'agl_inbound_fees_alloc': 0.0,
           'send_inbound_fees_alloc': 0.0,
           'fba_international_inbound_fees_alloc': 0.0,
           'fba_inbound_convenience_fees_alloc': 0.0,
           'subscription_fees_alloc': 0.0,
           'coupon_fees_alloc': 0.0,
           'deal_fees_alloc': -115.92,
           'vine_fees_alloc': 0.0,
           'early_reviewer_program_fees_alloc': 0.0,
           'promotion_and_subscription_fees': -115.92,
           'other_service_fees_alloc': 0.0,
           'fba_liquidation_fees_alloc': 0.0,
           'shipping_label_purchases': 0.0,
           'carrier_shipping_label_adj': 0.0,
           'fba_manual_processing_fees_alloc': 0.0,
           'mfn_postage_fees_alloc': 0.0,
           'receivables_deductions_alloc': 0.0,
           'amazon_shipping_charge_adj_alloc': 0.0,
           'platform_other_fees': 0.0,
           'ads_sp_cost': 0.0,
           'ads_sb_cost': -1.52,
           'ads_sbv_cost': 0.0,
           'ads_sd_cost': 0.0,
           'ads_amazon_live_cost_alloc': 0.0,
           'ads_creator_connections_cost_alloc': 0.0,
           'ads_sponsored_tv_cost_alloc': 0.0,
           'ads_retail_sponsored_cost_alloc': 0.0,
           'ads_cost_diff_alloc': 0.0,
           'ads_cost': -1.52,
           'ads_sp_sales': 0.0,
           'ads_sb_sales': 20.17,
           'ads_sbv_sales': 20.17,
           'ads_sd_sales': 0.0,
           'ads_sales': 40.34,
           'ads_sp_sales_qty': 0,
           'ads_sb_sales_qty': 1,
           'ads_sbv_sales_qty': 1,
           'ads_sd_sales_qty': 0,
           'ads_sales_qty': 2,
           'adjustments': 0.0,
           'selling_fee_refunds': 21.22,
           'fba_transaction_fee_refunds': 0.0,
           'refund_administration_fees': -4.26,
           'other_transaction_fee_refunds': 0.0,
           'ads_cost_refunds': 0.0,
           'shipping_label_refunds': 0.0,
           'points_adjusted': 0.0,
           'total_fee_refunds': 16.96,
           'custom_promotion_principal': 0.0,
           'custom_promotion_commission': 0.0,
           'custom_promotion_fees': 0.0,
           'custom_other_fees': [],
           'platform_income': 2037.39,
           'platform_expenses': -735.6,
           'product_tax_collected': 159.35,
           'shipping_tax_collected': 0.25,
           'giftwrap_tax_collected': 0.0,
           'promotional_rebate_tax_collected': 0.0,
           'vat_gst_tax_collected': 0.0,
           'tcs_igst_collected': 0.0,
           'tcs_sgst_collected': 0.0,
           'tcs_cgst_collected': 0.0,
           'sales_tax_collected': 159.6,
           'sales_tax_withheld': -159.6,
           'product_tax_refunded': -7.6,
           'shipping_tax_refunded': 0.0,
           'giftwrap_tax_refunded': 0.0,
           'promotional_rebate_tax_refunded': 0.0,
           'vat_gst_tax_refunded': 0.0,
           'tcs_igst_refunded': 0.0,
           'tcs_sgst_refunded': 0.0,
           'tcs_cgst_refunded': 0.0,
           'sales_tax_refunded': -7.6,
           'refund_tax_withheld': 7.6,
           'commingling_vat_expenses': 0.0,
           'tds_section_194o_net': 0.0,
           'product_tax_adj_alloc': 0.0,
           'gross_profit_tax': 0.0,
           'purchase_cost': -1156.17,
           'purchase_abs_cost': 1156.17,
           'purchase_unit_cost': 15.21,
           'purchase_cost_ratio': 0.5278,
           'has_purchase_cost_detail': 1,
           'first_mile_cost': 0.0,
           'first_mile_unit_cost': 0.0,
           'first_mile_cost_ratio': 0.0,
           'has_first_mile_cost_detail': 1,
           'other_costs': 0.0,
           'other_unit_cost': 0.0,
           'other_cost_ratio': 0.0,
           'has_other_cost_detail': 0,
           'cost_of_goods': -1156.17,
           'cost_of_goods_ratio': 0.5278,
           'fba_product_sales_qty': 76,
           'fbm_product_sales_qty': 0,
           'product_sales_qty': 76,
           'fba_mcf_fulfillment_qty': 0,
           'fba_reshipment_qty': 0,
           'fbm_reshipment_qty': 0,
           'fba_returns_saleable_qty': 0,
           'cost_of_goods_qty': -76,
           'cost_of_goods_abs_qty': 76,
           'gross_profit': 145.62,
           'gross_profit_margin': 0.0721,
           'roi': 0.077,
           'fba_reshipment_returned_qty': 0,
           'fbm_reshipment_returned_qty': 0,
           'total_reshipment_qty': 0,
           'total_refunds_qty': 5,
           'total_refunds_rate': 0.0658,
           'fba_returns_unsaleable_qty': 2,
           'fba_returns_qty': 2,
           'fba_returns_rate': 0.0263,
           'currency_code': 'USD',
           'currency_symbol': '$',
           'transaction_status': 'Disbursed',
           'transaction_status_desc': '已发放',
           'deferred_settlement_status': 'Disbursed',
           'deferred_settlement_status_desc': '',
           'deferred_settlement': 0.0,
           'settlement_subtotal': 0.0,
           'report_date_loc': '2026-10-20',
           'report_time_loc': '',
           'report_start_time_loc': '',
           'report_end_time_loc': '',
           'exchange_rate': 1.0,
           'purchase_cost_details': '[{"mc_fba_fulfillment_fees_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"多渠道销售"},"principal_fba_product_sales_quantity":{"quantity":-76,"amount":-1156.16747,"typeNameCn":"FBA销售"},"principal_fbm_product_sales_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"FBM销售"},"reship_fba_product_sales_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"FBA补（换）货"},"fba_returns_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"退货数（可售）"},"reship_fbm_product_sales_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"FBM补（换）货\'"}}]',
           'first_mile_cost_details': '[{"mc_fba_fulfillment_fees_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"多渠道销售"},"principal_fba_product_sales_quantity":{"quantity":-76,"amount":0.0,"typeNameCn":"FBA销售"},"principal_fbm_product_sales_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"FBM销售"},"reship_fbm_product_sales_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"FBM补（换）货\'"},"fba_returns_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"退货数（可售）"},"reship_fba_product_sales_quantity":{"quantity":0,"amount":0.0,"typeNameCn":"FBA补（换）货"}}]',
           'other_cost_details': 'null,',
           'id': '42124890878798556094843235077021718223868304916092899517576003354442521162646',
           'sid': 10001,
           'seller_name': '示例店铺',
           'country': '美国',
           'country_code': 'US',
           'asin': 'A0AAA0AAAA',
           'parent_asin': 'A0AAA0AAAA',
           'msku': '示例',
           'lsku': 'LOCAL0001',
           'product_name': '示例商品',
           'product_model': '示例',
           'category_name': '',
           'brand_name': '品牌名称',
           'title': 'Example product',
           'thumbnail_url': 'https://example.test/image.jpg',
           'developer_name': '',
           'operator_names': ['白小白'],
           'tag_ids': [10001]}]],
    )


# . Income Statement Lskus
class IncomeStatementLsku(IncomeStatement):
    """损益报告-领星本地SKU维度明细"""

    id: str = Field(
        description="记录 ID，不作为业务唯一键。",
        examples=['4054747431055313138302553600314408135829958994094830721719763773938826255100'],
    )
    sids: list[int] = Field(
        description="关联的领星店铺 ID 列表；显式 null 或空字符串转为空列表。",
        examples=[[10001]],
    )
    seller_names: list[str] = Field(
        description="关联的领星店铺名称列表；字符串输入转为单元素列表 [原字段 'storeName']",
        examples=[['示例店铺']],
        # - - - - - - - - - -
        validation_alias="storeName",
    )
    countries: list[str] = Field(
        description="关联站点的国家或地区中文名称列表；字符串输入转为单元素列表 [原字段 'country']",
        examples=[['美国']],
        # - - - - - - - - - -
        validation_alias="country",
    )
    country_codes: list[str] = Field(
        description="关联站点的国家或地区代码列表，保留接口原值；字符串输入转为单元素列表 [原字段 'countryCode']",
        examples=[['US']],
        # - - - - - - - - - -
        validation_alias="countryCode",
    )
    asins: list[str] = Field(
        description="关联的 ASIN 列表；显式 null 或空字符串转为空列表。",
        examples=[['A0AAA0AAAA']],
        # - - - - - - - - - -
        validation_alias="asins",
    )
    lsku_id: int = Field(
        description="领星本地商品 ID [原字段 'pid']",
        examples=[10001],
        # - - - - - - - - - -
        validation_alias="pid",
    )
    lsku: str = Field(
        description="领星本地 SKU [原字段 'localSku']",
        examples=['LOCAL0001'],
        # - - - - - - - - - -
        validation_alias="localSku",
    )
    product_name: StrOrNone2Blank = Field(
        description="领星本地商品名称；显式 null 转为空字符串 [原字段 'localName']",
        examples=['示例商品'],
        # - - - - - - - - - -
        validation_alias="localName",
    )
    product_model: StrOrNone2Blank = Field(
        description="领星本地产品型号；显式 null 转为空字符串 [原字段 'model']",
        examples=['示例'],
        # - - - - - - - - - -
        validation_alias="model",
    )
    category_name: StrOrNone2Blank = Field(
        description="领星本地产品分类名称；显式 null 转为空字符串 [原字段 'categoryName']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="categoryName",
    )
    brand_name: StrOrNone2Blank = Field(
        description="领星本地产品品牌名称；显式 null 转为空字符串 [原字段 'brandName']",
        examples=['品牌名称'],
        # - - - - - - - - - -
        validation_alias="brandName",
    )
    title: StrOrNone2Blank = Field(
        description="商品标题；显式 null 转为空字符串 [原字段 'itemName']",
        examples=['Example product'],
        # - - - - - - - - - -
        validation_alias="itemName",
    )
    thumbnail_url: StrOrNone2Blank = Field(
        description="商品缩略图链接；显式 null 转为空字符串 [原字段 'smallImageUrl']",
        examples=['https://example.test/image.jpg'],
        # - - - - - - - - - -
        validation_alias="smallImageUrl",
    )
    developer_name: StrOrNone2Blank = Field(
        description="商品开发负责人姓名；显式 null 转为空字符串 [原字段 'productDeveloperRealname']",
        examples=[''],
        # - - - - - - - - - -
        validation_alias="productDeveloperRealname",
    )
    operator_names: list[str] = Field(
        description="商品负责人姓名列表；显式 null 或空字符串转为空列表 [原字段 'principalRealname']",
        examples=[['黑小黑']],
        # - - - - - - - - - -
        validation_alias="principalRealname",
    )
    tag_ids: list[int] = Field(
        description="商品标签 ID 列表；显式 null 或空字符串转为空列表 [原字段 'listingTagIds']",
        examples=[[10001]],
        # - - - - - - - - - -
        validation_alias="listingTagIds",
    )

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @field_validator("sids", "asins", "operator_names", "tag_ids", mode="before")
    @classmethod
    def _validate_comma_separated_fields(cls, v: str | None) -> list[str]:
        if v is None or v == "":
            return []
        return v.split(",")

    @field_validator("seller_names", "countries", "country_codes", mode="before")
    @classmethod
    def _validate_to_list(cls, v: object) -> object:
        return [v] if isinstance(v, str) else v


class IncomeStatementLskus(ResponseV1, FlattenDataRecords):
    """损益报告-领星本地SKU维度列表"""

    data: list[IncomeStatementLsku] = Field(
        description="损益报告的领星本地 SKU 维度记录列表，来自 data.records。",
        examples=[[{'fbm_product_sales': 0.0,
           'fbm_product_sales_refunds': 0.0,
           'fba_product_sales': 947.52,
           'fba_product_sales_refunds': -80.57,
           'product_sales': 947.52,
           'fba_inventory_credits': 0.0,
           'fba_inventory_credit_qty': 0,
           'fba_liquidation_proceeds': 0.0,
           'fba_liquidation_proceeds_adj': 0.0,
           'shipping_credits': 39.46,
           'shipping_credit_refunds': -2.99,
           'giftwrap_credits': 0.0,
           'giftwrap_credit_refunds': 0.0,
           'promotional_rebates': -48.48,
           'promotional_rebate_refunds': 8.59,
           'a2z_guarantee_claims': 0.0,
           'chargebacks': 0.0,
           'amazon_shipping_reimbursement': 0.0,
           'safe_t_reimbursement': 0.0,
           'other_reimbursement': 0.0,
           'points_granted': 0.0,
           'points_returned': 0.0,
           'misc_income': 0.0,
           'netco_transaction': 0.0,
           'clawbacks': 0.0,
           'cash_on_delivery': 0.0,
           'commingling_vat_income': 0.0,
           'other_income': 0.0,
           'total_sales_refunds': -74.97,
           'total_income': 0.0,
           'selling_fees': -139.94,
           'fba_fulfillment_fees': -136.23,
           'fba_mcf_fulfillment_fees': 0.0,
           'fba_mcf_fulfillment_fees_alloc': 0.0,
           'fba_mcf_preferred_fees_alloc': 0.0,
           'fba_customer_return_processing_fees_alloc': 0.0,
           'fba_customer_return_logistics_fees_alloc': 0.0,
           'fba_transaction_fees': -136.23,
           'other_transaction_fees': 0.0,
           'fba_storage_fees': -0.42,
           'fba_storage_fees_alloc': 0.0,
           'fba_storage_fees_accr': 0.0,
           'fba_storage_fees_accr_reversal': 0.0,
           'fba_lt_storage_fees': 0.0,
           'fba_lt_storage_fees_alloc': 0.0,
           'fba_lt_storage_fees_accr': 0.0,
           'fba_lt_storage_fees_accr_reversal': 0.0,
           'fba_overage_fees_alloc': 0.0,
           'fba_storage_renewal_fees_alloc': 0.0,
           'fba_storage_reservation_fees_alloc': 0.0,
           'fba_disposal_fees_alloc': 0.0,
           'fba_disposal_qty': 0,
           'fba_removal_fees_alloc': 0.0,
           'fba_removal_qty': 0,
           'fba_inbound_transportation_program_fees_alloc': 0.0,
           'fba_inbound_defect_fees_alloc': 0.0,
           'fba_partnered_carrier_shipment_fees_alloc': 0.0,
           'awd_storage_fees_alloc': 0.0,
           'awd_processing_fees_alloc': 0.0,
           'awd_transportation_fees_alloc': 0.0,
           'awd_satellite_storage_fees_alloc': 0.0,
           'fba_inventory_fees_adj_alloc': 0.0,
           'fba_inventory_other_fees_alloc': 0.0,
           'fba_inventory_and_inbound_services_fees': -0.42,
           'fba_labeling_fees_alloc': 0.0,
           'fba_polybagging_fees_alloc': 0.0,
           'fba_bubblewrap_fees_alloc': 0.0,
           'fba_taping_fees_alloc': 0.0,
           'agl_inbound_fees_alloc': 0.0,
           'send_inbound_fees_alloc': 0.0,
           'fba_international_inbound_fees_alloc': 0.0,
           'fba_inbound_convenience_fees_alloc': 0.0,
           'subscription_fees_alloc': 0.0,
           'coupon_fees_alloc': 0.0,
           'deal_fees_alloc': -50.14,
           'vine_fees_alloc': 0.0,
           'early_reviewer_program_fees_alloc': 0.0,
           'promotion_and_subscription_fees': -50.14,
           'other_service_fees_alloc': 0.0,
           'fba_liquidation_fees_alloc': 0.0,
           'shipping_label_purchases': 0.0,
           'carrier_shipping_label_adj': 0.0,
           'fba_manual_processing_fees_alloc': 0.0,
           'mfn_postage_fees_alloc': 0.0,
           'receivables_deductions_alloc': 0.0,
           'amazon_shipping_charge_adj_alloc': 0.0,
           'platform_other_fees': 0.0,
           'ads_sp_cost': -103.77,
           'ads_sb_cost': -0.66,
           'ads_sbv_cost': 0.0,
           'ads_sd_cost': 0.0,
           'ads_amazon_live_cost_alloc': 0.0,
           'ads_creator_connections_cost_alloc': 0.0,
           'ads_sponsored_tv_cost_alloc': 0.0,
           'ads_retail_sponsored_cost_alloc': 0.0,
           'ads_cost_diff_alloc': 0.0,
           'ads_cost': -104.43,
           'ads_sp_sales': 635.58,
           'ads_sb_sales': 8.72,
           'ads_sbv_sales': 8.72,
           'ads_sd_sales': 0.0,
           'ads_sales': 653.02,
           'ads_sp_sales_qty': 22,
           'ads_sb_sales_qty': 0,
           'ads_sbv_sales_qty': 0,
           'ads_sd_sales_qty': 0,
           'ads_sales_qty': 22,
           'adjustments': 0.0,
           'selling_fee_refunds': 11.24,
           'fba_transaction_fee_refunds': 0.0,
           'refund_administration_fees': -2.25,
           'other_transaction_fee_refunds': 0.0,
           'ads_cost_refunds': 0.0,
           'shipping_label_refunds': 0.0,
           'points_adjusted': 0.0,
           'total_fee_refunds': 8.99,
           'custom_promotion_principal': 0.0,
           'custom_promotion_commission': 0.0,
           'custom_promotion_fees': 0.0,
           'custom_other_fees': [],
           'platform_income': 872.52,
           'platform_expenses': -431.16,
           'product_tax_collected': 62.69,
           'shipping_tax_collected': 0.0,
           'giftwrap_tax_collected': 0.0,
           'promotional_rebate_tax_collected': 0.0,
           'vat_gst_tax_collected': 0.0,
           'tcs_igst_collected': 0.0,
           'tcs_sgst_collected': 0.0,
           'tcs_cgst_collected': 0.0,
           'sales_tax_collected': 62.69,
           'sales_tax_withheld': -62.69,
           'product_tax_refunded': -1.47,
           'shipping_tax_refunded': 0.0,
           'giftwrap_tax_refunded': 0.0,
           'promotional_rebate_tax_refunded': 0.0,
           'vat_gst_tax_refunded': 0.0,
           'tcs_igst_refunded': 0.0,
           'tcs_sgst_refunded': 0.0,
           'tcs_cgst_refunded': 0.0,
           'sales_tax_refunded': -1.47,
           'refund_tax_withheld': 1.47,
           'commingling_vat_expenses': 0.0,
           'tds_section_194o_net': 0.0,
           'product_tax_adj_alloc': 0.0,
           'gross_profit_tax': 0.0,
           'purchase_cost': -532.45,
           'purchase_abs_cost': 0.0,
           'purchase_unit_cost': 15.21,
           'purchase_cost_ratio': 0.5619,
           'has_purchase_cost_detail': 1,
           'first_mile_cost': 0.0,
           'first_mile_unit_cost': 0.0,
           'first_mile_cost_ratio': 0.0,
           'has_first_mile_cost_detail': 1,
           'other_costs': 0.0,
           'other_unit_cost': 0.0,
           'other_cost_ratio': 0.0,
           'has_other_cost_detail': 0,
           'cost_of_goods': -532.45,
           'cost_of_goods_ratio': 0.5619,
           'fba_product_sales_qty': 34,
           'fbm_product_sales_qty': 0,
           'product_sales_qty': 34,
           'fba_mcf_fulfillment_qty': 0,
           'fba_reshipment_qty': 1,
           'fbm_reshipment_qty': 0,
           'fba_returns_saleable_qty': 0,
           'cost_of_goods_qty': 0,
           'cost_of_goods_abs_qty': 0,
           'gross_profit': -91.09,
           'gross_profit_margin': -0.1055,
           'roi': -0.0945,
           'fba_reshipment_returned_qty': 0,
           'fbm_reshipment_returned_qty': 0,
           'total_reshipment_qty': 1,
           'total_refunds_qty': 3,
           'total_refunds_rate': 0.0857,
           'fba_returns_unsaleable_qty': 0,
           'fba_returns_qty': 0,
           'fba_returns_rate': 0.0,
           'currency_code': 'USD',
           'currency_symbol': '$',
           'transaction_status': 'Disbursed',
           'transaction_status_desc': '已发放',
           'deferred_settlement_status': 'Disbursed',
           'deferred_settlement_status_desc': '',
           'deferred_settlement': 0.0,
           'settlement_subtotal': 0.0,
           'report_date_loc': '2026-10-20',
           'report_time_loc': '',
           'report_start_time_loc': '',
           'report_end_time_loc': '',
           'id': '4054747431055313138302553600314408135829958994094830721719763773938826255100',
           'sids': [10001],
           'seller_names': ['示例店铺'],
           'countries': ['美国'],
           'country_codes': ['US'],
           'asins': ['A0AAA0AAAA'],
           'lsku_id': 10001,
           'lsku': 'LOCAL0001',
           'product_name': '示例商品',
           'product_model': '示例',
           'category_name': '',
           'brand_name': '品牌名称',
           'title': 'Example product',
           'thumbnail_url': 'https://example.test/image.jpg',
           'developer_name': '',
           'operator_names': ['黑小黑'],
           'tag_ids': [10001]}]],
    )
