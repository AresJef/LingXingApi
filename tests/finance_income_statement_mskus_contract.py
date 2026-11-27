"""IncomeStatementMskus 独立端点的完整原文、公开输出契约。

本端点四项忽略独立登记，成本明细字符串保持不透明，不解析其内容。

空列表和 null 仅证明当前路径形态，不表示未观察嵌套结构已获实采覆盖。
公式仅作说明，不在此重算或强制金额、数量和比率恒等式。
"""
from __future__ import annotations

from pydantic import BaseModel
from copy import deepcopy
import datetime
import json

from lingxingapi.finance.schema import IncomeStatementMsku, IncomeStatementMskus
from response_contract import ContractError, _validation_input

ENDPOINT = "finance.IncomeStatementMskus"
ROUTE = "/bd/profit/report/open/report/msku/list"
ROOT_KEYS = frozenset({"code", "msg", "data"})
PAGE_KEYS = frozenset({
    "records", "total", "size", "current", "pages", "orders",
    "optimizeCountSql", "hitCount", "countId", "maxLimit", "searchCount",
})
# Four explicitly approved ignored fields remain present in original evidence.
IGNORED_FIELDS = frozenset({"isDisplayDetail", "totalFbaAndFbmAmount", "totalFbaAndFbmQuantity", "reportDateMonth"})
ABSENT_DEFAULT_FIELDS = frozenset({"sharedMcFbaFulfillmentFees", "deferredSettlementAmount", "settlementSubtotal"})
WIRE_FIELDS = {
    "fbmSaleAmount": "fbm_product_sales",
    "fbmSalesRefunds": "fbm_product_sales_refunds",
    "fbaSaleAmount": "fba_product_sales",
    "fbaSalesRefunds": "fba_product_sales_refunds",
    "totalSalesAmount": "product_sales",
    "fbaInventoryCredit": "fba_inventory_credits",
    "fbaInventoryCreditQuantity": "fba_inventory_credit_qty",
    "fbaLiquidationProceeds": "fba_liquidation_proceeds",
    "fbaLiquidationProceedsAdjustments": "fba_liquidation_proceeds_adj",
    "shippingCredits": "shipping_credits",
    "shippingCreditRefunds": "shipping_credit_refunds",
    "giftWrapCredits": "giftwrap_credits",
    "giftWrapCreditRefunds": "giftwrap_credit_refunds",
    "promotionalRebates": "promotional_rebates",
    "promotionalRebateRefunds": "promotional_rebate_refunds",
    "guaranteeClaims": "a2z_guarantee_claims",
    "chargebacks": "chargebacks",
    "amazonShippingReimbursement": "amazon_shipping_reimbursement",
    "safeTReimbursement": "safe_t_reimbursement",
    "reimbursements": "other_reimbursement",
    "costOfPoIntegersGranted": "points_granted",
    "costOfPoIntegersReturned": "points_returned",
    "others": "misc_income",
    "netcoTransaction": "netco_transaction",
    "clawbacks": "clawbacks",
    "cashOnDelivery": "cash_on_delivery",
    "sharedComminglingVatIncome": "commingling_vat_income",
    "otherInAmount": "other_income",
    "totalSalesRefunds": "total_sales_refunds",
    "grossProfitIncome": "total_income",
    "platformFee": "selling_fees",
    "fbaDeliveryFee": "fba_fulfillment_fees",
    "mcFbaDeliveryFee": "fba_mcf_fulfillment_fees",
    "sharedMcFbaFulfillmentFees": "fba_mcf_fulfillment_fees_alloc",
    "sharedMcfPreferredFee": "fba_mcf_preferred_fees_alloc",
    "sharedFbaCustomerReturnFee": "fba_customer_return_processing_fees_alloc",
    "sharedFbaTransactionCustomerReturnFee": "fba_customer_return_logistics_fees_alloc",
    "totalFbaDeliveryFee": "fba_transaction_fees",
    "otherTransactionFees": "other_transaction_fees",
    "fbaStorageFee": "fba_storage_fees",
    "sharedFbaStorageFee": "fba_storage_fees_alloc",
    "fbaStorageFeeAccrual": "fba_storage_fees_accr",
    "fbaStorageFeeAccrualDifference": "fba_storage_fees_accr_reversal",
    "longTermStorageFee": "fba_lt_storage_fees",
    "sharedLongTermStorageFee": "fba_lt_storage_fees_alloc",
    "longTermStorageFeeAccrual": "fba_lt_storage_fees_accr",
    "longTermStorageFeeAccrualDifference": "fba_lt_storage_fees_accr_reversal",
    "sharedFbaOverageFee": "fba_overage_fees_alloc",
    "sharedStorageRenewalBilling": "fba_storage_renewal_fees_alloc",
    "sharedStorageReservationFee": "fba_storage_reservation_fees_alloc",
    "sharedFbaDisposalFee": "fba_disposal_fees_alloc",
    "disposalQuantity": "fba_disposal_qty",
    "sharedFbaRemovalFee": "fba_removal_fees_alloc",
    "removalQuantity": "fba_removal_qty",
    "sharedFbaInboundTransportationProgramFee": "fba_inbound_transportation_program_fees_alloc",
    "sharedFbaInboundDefectFee": "fba_inbound_defect_fees_alloc",
    "sharedAmazonPartneredCarrierShipmentFee": "fba_partnered_carrier_shipment_fees_alloc",
    "sharedAwdStorageFee": "awd_storage_fees_alloc",
    "sharedAwdProcessingFee": "awd_processing_fees_alloc",
    "sharedAwdTransportationFee": "awd_transportation_fees_alloc",
    "sharedStarStorageFee": "awd_satellite_storage_fees_alloc",
    "sharedItemFeeAdjustment": "fba_inventory_fees_adj_alloc",
    "sharedOtherFbaInventoryFees": "fba_inventory_other_fees_alloc",
    "totalStorageFee": "fba_inventory_and_inbound_services_fees",
    "sharedLabelingFee": "fba_labeling_fees_alloc",
    "sharedPolybaggingFee": "fba_polybagging_fees_alloc",
    "sharedBubblewrapFee": "fba_bubblewrap_fees_alloc",
    "sharedTapingFee": "fba_taping_fees_alloc",
    "sharedAglInboundFee": "agl_inbound_fees_alloc",
    "sharedFbaSendFee": "send_inbound_fees_alloc",
    "sharedFbaIntegerernationalInboundFee": "fba_international_inbound_fees_alloc",
    "sharedFbaInboundConvenienceFee": "fba_inbound_convenience_fees_alloc",
    "sharedSubscriptionFee": "subscription_fees_alloc",
    "sharedCouponFee": "coupon_fees_alloc",
    "sharedLdFee": "deal_fees_alloc",
    "sharedVineFee": "vine_fees_alloc",
    "sharedEarlyReviewerProgramFee": "early_reviewer_program_fees_alloc",
    "promotionFee": "promotion_and_subscription_fees",
    "sharedOtherServiceFees": "other_service_fees_alloc",
    "sharedLiquidationsFees": "fba_liquidation_fees_alloc",
    "shippingLabelPurchases": "shipping_label_purchases",
    "sharedCarrierShippingLabelAdjustments": "carrier_shipping_label_adj",
    "sharedManualProcessingFee": "fba_manual_processing_fees_alloc",
    "sharedMfnPostageFee": "mfn_postage_fees_alloc",
    "sharedReceivablesDeductions": "receivables_deductions_alloc",
    "sharedAmazonShippingChargeAdjustments": "amazon_shipping_charge_adj_alloc",
    "totalPlatformOtherFee": "platform_other_fees",
    "adsSpCost": "ads_sp_cost",
    "adsSbCost": "ads_sb_cost",
    "adsSbvCost": "ads_sbv_cost",
    "adsSdCost": "ads_sd_cost",
    "sharedAdsAlCost": "ads_amazon_live_cost_alloc",
    "sharedAdsCcCost": "ads_creator_connections_cost_alloc",
    "sharedAdsSspaotCost": "ads_sponsored_tv_cost_alloc",
    "sharedAdsSarCost": "ads_retail_sponsored_cost_alloc",
    "sharedCostOfAdvertising": "ads_cost_diff_alloc",
    "totalAdsCost": "ads_cost",
    "adsSpSales": "ads_sp_sales",
    "sharedAdsSbSales": "ads_sb_sales",
    "sharedAdsSbvSales": "ads_sbv_sales",
    "adsSdSales": "ads_sd_sales",
    "totalAdsSales": "ads_sales",
    "adsSpSalesQuantity": "ads_sp_sales_qty",
    "sharedAdsSbSalesQuantity": "ads_sb_sales_qty",
    "sharedAdsSbvSalesQuantity": "ads_sbv_sales_qty",
    "adsSdSalesQuantity": "ads_sd_sales_qty",
    "totalAdsSalesQuantity": "ads_sales_qty",
    "adjustments": "adjustments",
    "sellingFeeRefunds": "selling_fee_refunds",
    "fbaTransactionFeeRefunds": "fba_transaction_fee_refunds",
    "refundAdministrationFees": "refund_administration_fees",
    "otherTransactionFeeRefunds": "other_transaction_fee_refunds",
    "refundForAdvertiser": "ads_cost_refunds",
    "shippingLabelRefunds": "shipping_label_refunds",
    "pointsAdjusted": "points_adjusted",
    "totalFeeRefunds": "total_fee_refunds",
    "customOrderFeePrincipal": "custom_promotion_principal",
    "customOrderFeeCommission": "custom_promotion_commission",
    "customOrderFee": "custom_promotion_fees",
    "otherFeeStr": "custom_other_fees",
    "platformIncome": "platform_income",
    "platformExpense": "platform_expenses",
    "taxCollectedProduct": "product_tax_collected",
    "taxCollectedShipping": "shipping_tax_collected",
    "taxCollectedGiftWrap": "giftwrap_tax_collected",
    "taxCollectedDiscount": "promotional_rebate_tax_collected",
    "taxCollected": "vat_gst_tax_collected",
    "tcsIgstCollected": "tcs_igst_collected",
    "tcsSgstCollected": "tcs_sgst_collected",
    "tcsCgstCollected": "tcs_cgst_collected",
    "totalSalesTax": "sales_tax_collected",
    "salesTaxWithheld": "sales_tax_withheld",
    "taxRefundedProduct": "product_tax_refunded",
    "taxRefundedShipping": "shipping_tax_refunded",
    "taxRefundedGiftWrap": "giftwrap_tax_refunded",
    "taxRefundedDiscount": "promotional_rebate_tax_refunded",
    "taxRefunded": "vat_gst_tax_refunded",
    "tcsIgstRefunded": "tcs_igst_refunded",
    "tcsSgstRefunded": "tcs_sgst_refunded",
    "tcsCgstRefunded": "tcs_cgst_refunded",
    "salesTaxRefund": "sales_tax_refunded",
    "refundTaxWithheld": "refund_tax_withheld",
    "sharedComminglingVatExpenses": "commingling_vat_expenses",
    "tdsSection194ONet": "tds_section_194o_net",
    "sharedTaxAdjustment": "product_tax_adj_alloc",
    "grossProfitTax": "gross_profit_tax",
    "cgPriceTotal": "purchase_cost",
    "cgPriceAbsTotal": "purchase_abs_cost",
    "cgUnitPrice": "purchase_unit_cost",
    "proportionOfCg": "purchase_cost_ratio",
    "hasCgPriceDetail": "has_purchase_cost_detail",
    "cgTransportCostsTotal": "first_mile_cost",
    "cgTransportUnitCosts": "first_mile_unit_cost",
    "proportionOfCgTransport": "first_mile_cost_ratio",
    "hasCgTransportCostsDetail": "has_first_mile_cost_detail",
    "cgOtherCostsTotal": "other_costs",
    "cgOtherUnitCosts": "other_unit_cost",
    "proportionOfCgOtherCosts": "other_cost_ratio",
    "hasCgOtherCostsDetail": "has_other_cost_detail",
    "totalCost": "cost_of_goods",
    "proportionOfTotalCost": "cost_of_goods_ratio",
    "fbaSalesQuantity": "fba_product_sales_qty",
    "fbmSalesQuantity": "fbm_product_sales_qty",
    "totalSalesQuantity": "product_sales_qty",
    "mcFbaFulfillmentFeesQuantity": "fba_mcf_fulfillment_qty",
    "reshipFbaProductSalesQuantity": "fba_reshipment_qty",
    "reshipFbmProductSalesQuantity": "fbm_reshipment_qty",
    "fbaReturnsSaleableQuantity": "fba_returns_saleable_qty",
    "cgQuantity": "cost_of_goods_qty",
    "cgAbsQuantity": "cost_of_goods_abs_qty",
    "grossProfit": "gross_profit",
    "grossRate": "gross_profit_margin",
    "roi": "roi",
    "exchangeGainLoss": "foreign_exchange_gain_loss_amt",
    "reshipFbaProductSaleRefundsQuantity": "fba_reshipment_returned_qty",
    "reshipFbmProductSaleRefundsQuantity": "fbm_reshipment_returned_qty",
    "totalReshipQuantity": "total_reshipment_qty",
    "refundsQuantity": "total_refunds_qty",
    "refundsRate": "total_refunds_rate",
    "fbaReturnsUnsaleableQuantity": "fba_returns_unsaleable_qty",
    "fbaReturnsQuantity": "fba_returns_qty",
    "fbaReturnsQuantityRate": "fba_returns_rate",
    "currencyCode": "currency_code",
    "currencyIcon": "currency_symbol",
    "transactionStatusCode": "transaction_status",
    "transactionStatus": "transaction_status_desc",
    "deferredSubStatusCode": "deferred_settlement_status",
    "deferredSubStatus": "deferred_settlement_status_desc",
    "deferredSettlementAmount": "deferred_settlement",
    "settlementSubtotal": "settlement_subtotal",
    "postedDateLocale": "report_date_loc",
    "postedDateDayLocale": "report_time_loc",
    "minPostedDateDayLocale": "report_start_time_loc",
    "maxPostedDateDayLocale": "report_end_time_loc",
    "exchangeRate": "exchange_rate",
    "cgPriceDetails": "purchase_cost_details",
    "cgTransportCostsDetails": "first_mile_cost_details",
    "cgOtherCostsDetails": "other_cost_details",
    "id": "id",
    "sid": "sid",
    "storeName": "seller_name",
    "country": "country",
    "countryCode": "country_code",
    "asin": "asin",
    "parentAsin": "parent_asin",
    "msku": "msku",
    "localSku": "lsku",
    "localName": "product_name",
    "model": "product_model",
    "categoryName": "category_name",
    "brandName": "brand_name",
    "itemName": "title",
    "smallImageUrl": "thumbnail_url",
    "productDeveloperRealname": "developer_name",
    "principalRealname": "operator_names",
    "listingTagIds": "tag_ids"
}
RAW_FIELDS = (frozenset(WIRE_FIELDS) - ABSENT_DEFAULT_FIELDS - {"exchangeGainLoss"}) | IGNORED_FIELDS


def _fail(message: str) -> None:
    raise ContractError("difference", [message]) from None


def _same(left: object, right: object) -> bool:
    try:
        return json.dumps(left, ensure_ascii=False, sort_keys=True, allow_nan=False) == json.dumps(
            right, ensure_ascii=False, sort_keys=True, allow_nan=False,
        )
    except (TypeError, ValueError):
        return False


def _check_mapping() -> None:
    actual = {f.validation_alias or f.alias or name: name
              for name, f in IncomeStatementMsku.model_fields.items()}
    if list(actual.items()) != list(WIRE_FIELDS.items()) or len(actual) != 216:
        _fail("IncomeStatementMsku 的216字段映射或顺序改变")
    defaults = {name: f.default for name, f in IncomeStatementMsku.model_fields.items() if not f.is_required()}
    if not _same(defaults, {"fba_mcf_fulfillment_fees_alloc": 0.0, "deferred_settlement": 0.0, "settlement_subtotal": 0.0, "foreign_exchange_gain_loss_amt": 0.0}):
        _fail("IncomeStatementMsku 记录字段必填性或既有默认改变")


def _nested_keys(value: object, *, output: bool = False) -> None:
    if value is None and not output:
        return
    if type(value) is not list:
        _fail("custom_other_fees 不是列表或已支持的原始null")
    groups = (("otherFeeTypeId", "fee_id"), ("otherFeeName", "fee_name"), ("feeAllocation", "fee_amt"))
    for item in value:
        if type(item) is not dict:
            _fail("CustomOtherFee 元素不是对象")
        if output:
            if set(item) != {"fee_id", "fee_name", "fee_amt"}:
                _fail("CustomOtherFee 公开字段缺失或未知")
        elif set(item) - {key for group in groups for key in group} or any(
            not set(group).intersection(item) for group in groups
        ):
            _fail("CustomOtherFee 原始字段缺失或未知")


def _serialization(parsed: IncomeStatementMskus, expected: dict[str, object]) -> None:
    for alias in (False, True):
        for mode in ("python", "json"):
            actual = parsed.model_dump(mode=mode, by_alias=alias, warnings="error")
            if not _same(actual, expected):
                _fail("IncomeStatementMskus 序列化字段、类型或值不符")
            if any(list(row) != list(WIRE_FIELDS.values()) for row in actual["data"]):
                _fail("IncomeStatementMsku 公开字段顺序不符")
        if not _same(json.loads(parsed.model_dump_json(by_alias=alias, warnings="error")), expected):
            _fail("IncomeStatementMskus JSON 序列化不符")


def validate_income_statement_mskus_output(raw: object) -> IncomeStatementMskus:
    """复验完整公开字典，先恢复 records 包装，避免展平模型再次解析列表。"""
    _check_mapping()
    if type(raw) is not dict or set(raw) != set(IncomeStatementMskus.model_fields):
        _fail("IncomeStatementMskus 公开外层字段缺失或未知")
    if type(raw["code"]) is not int or raw["code"] != 0:
        _fail("IncomeStatementMskus 公开code不是成功整数")
    if raw["message"] != "success" or raw["request_id"] != "" or type(raw["errors"]) is not list or raw["errors"]:
        _fail("IncomeStatementMskus 原始缺省元信息的公开结果不符")
    if type(raw["data"]) is not list:
        _fail("IncomeStatementMskus 公开data不是列表")
    for key in ("response_count", "total_count"):
        if type(raw[key]) is not int or raw[key] < 0:
            _fail("IncomeStatementMskus 公开计数类型或范围不符")
    if raw["response_count"] != len(raw["data"]) or raw["total_count"] < len(raw["data"]):
        _fail("IncomeStatementMskus 公开计数与记录不符")
    try:
        datetime.datetime.strptime(raw["response_time"], "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        _fail("IncomeStatementMskus 公开响应时间格式不符")
    for row in raw["data"]:
        if type(row) is not dict or set(row) != set(WIRE_FIELDS.values()):
            _fail("IncomeStatementMsku 公开记录字段缺失或未知")
        _nested_keys(row["custom_other_fees"], output=True)
    try:
        view = _validation_input(deepcopy(raw), IncomeStatementMskus)
        for row in view["data"]:
            for key in ("principalRealname", "listingTagIds"):
                row[key] = ",".join(str(value) for value in row[key])
        view["data"] = {"records": view["data"], "total": raw["total_count"]}
        parsed = IncomeStatementMskus.model_validate(view)
        _serialization(parsed, raw)
    except ContractError:
        raise
    except Exception as error:
        _fail("IncomeStatementMskus 公开输出复验失败：" + type(error).__name__)
    return parsed


def validate_income_statement_mskus_response(
    raw: object, model: type[BaseModel] = IncomeStatementMskus, *, direction: str = "input",
) -> IncomeStatementMskus:
    """检查全部已确认wire键、技术包装与完整模型转换；拒绝未知结构而不猜测。"""
    if model is not IncomeStatementMskus or direction not in ("input", "output"):
        raise ContractError("input_error", ["IncomeStatementMskus Schema或方向登记不符"])
    if direction == "output":
        return validate_income_statement_mskus_output(raw)
    _check_mapping()
    if type(raw) is not dict or set(raw) != ROOT_KEYS:
        _fail("IncomeStatementMskus 原始外层字段缺失或未知")
    if type(raw["code"]) is not int or raw["code"] != 0:
        _fail("IncomeStatementMskus 不是成功业务响应")
    if raw["msg"] is not None and type(raw["msg"]) is not str:
        _fail("IncomeStatementMskus msg出现未支持的结构类型")
    page = raw["data"]
    if type(page) is not dict or set(page) != PAGE_KEYS:
        _fail("IncomeStatementMskus 分页包装字段缺失或未知")
    if type(page["records"]) is not list:
        _fail("IncomeStatementMskus records不是完整列表")
    for key in ("total", "size", "current", "pages"):
        if type(page[key]) is not int or page[key] < 0:
            _fail("IncomeStatementMskus 分页计数类型或范围不符：" + key)
    if len(page["records"]) > page["total"]:
        _fail("IncomeStatementMskus 原文记录数超过total")
    if type(page["orders"]) is not list or page["orders"]:
        _fail("IncomeStatementMskus orders出现未覆盖结构")
    for key in ("optimizeCountSql", "hitCount", "searchCount"):
        if type(page[key]) is not bool:
            _fail("IncomeStatementMskus 分页标志类型不符：" + key)
    for key in ("countId", "maxLimit"):
        if page[key] is not None:
            _fail("IncomeStatementMskus 分页辅助值出现未覆盖非null结构：" + key)
    expected = []
    for index, row in enumerate(page["records"]):
        if type(row) is not dict or set(row) - {"exchangeGainLoss"} != RAW_FIELDS:
            _fail(f"IncomeStatementMsku records[{index}]字段缺失或未知")
        if row["isDisplayDetail"] is not None:
            _fail("isDisplayDetail 不是本接口已观察的null")
        _nested_keys(row["otherFeeStr"])
        try:
            expected.append(IncomeStatementMsku.model_validate(deepcopy(row)).model_dump(warnings="error"))
        except Exception as error:
            _fail(f"IncomeStatementMsku records[{index}]完整Schema失败：" + type(error).__name__)
    lower = datetime.datetime.now().replace(microsecond=0)
    try:
        parsed = IncomeStatementMskus.model_validate(deepcopy(raw))
        dump = parsed.model_dump(warnings="error")
    except Exception as error:
        _fail("IncomeStatementMskus 完整Schema失败：" + type(error).__name__)
    upper = datetime.datetime.now().replace(microsecond=0)
    if not _same(dump["data"], expected):
        _fail("IncomeStatementMskus 原文到公开记录转换不符")
    if parsed.code != 0 or parsed.message != "success" or parsed.errors != [] or parsed.request_id != "":
        _fail("IncomeStatementMskus SDK缺省元信息不符")
    if type(parsed.response_count) is not int or parsed.response_count != len(expected) or type(parsed.total_count) is not int or parsed.total_count != page["total"]:
        _fail("IncomeStatementMskus 展平计数不符")
    try:
        generated = datetime.datetime.strptime(parsed.response_time, "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        _fail("IncomeStatementMskus SDK默认时间格式不符")
    if not min(lower, upper) <= generated <= max(lower, upper):
        _fail("IncomeStatementMskus SDK默认时间不在本次解析窗口")
    _serialization(parsed, dump)
    validate_income_statement_mskus_output(dump)
    return parsed
