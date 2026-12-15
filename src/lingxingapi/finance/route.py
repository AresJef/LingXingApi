from __future__ import annotations

from lingxingapi.base.route import Route

# fmt: off
# 用户自定义费用管理 --------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/Finance/feeManagementType/
USER_FEE_TYPES: Route = Route("/bd/fee/management/open/feeManagement/otherFee/type", readonly=True)

# 亚马逊交易数据 -----------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/Finance/settlementTransactionList/
TRANSACTIONS: Route = Route("/bd/sp/api/open/settlement/transaction/detail/list", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Finance/settlementSummaryList/
SETTLEMENTS: Route = Route("/bd/sp/api/open/settlement/summary/list", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Finance/SettlementReport/
SHIPMENT_SETTLEMENT: Route = Route("/cost/center/api/settlement/report", readonly=True, allow_code1=True)
# https://apidoc.lingxing.com/new/api-docs/Finance/receivableReportList/
RECEIVABLES: Route = Route("/bd/sp/api/open/monthly/receivable/report/list", readonly=True)

# 亚马逊库存数据 -----------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/Finance/centerOdsDetailQuery/
LEDGER_DETAIL: Route = Route("/cost/center/ods/detail/query", readonly=True, allow_code1=True)
# https://apidoc.lingxing.com/new/api-docs/Finance/summaryQuery/
LEDGER_SUMMARY: Route = Route("/cost/center/ods/summary/query", readonly=True, allow_code1=True)
# https://apidoc.lingxing.com/new/api-docs/Finance/CostStream/
LEDGER_VALUATION: Route = Route("/cost/center/api/cost/stream", readonly=True)

# 亚马逊广告数据 -----------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/Finance/InvoiceList/
ADS_INVOICES: Route = Route("/bd/profit/report/open/report/ads/invoice/list", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Finance/InvoiceDetail/
ADS_INVOICE_DETAIL: Route = Route("/bd/profit/report/open/report/ads/invoice/detail", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Finance/InvoiceCampaignList/
ADS_CAMPAIGN_INVOICES: Route = Route("/bd/profit/report/open/report/ads/invoice/campaign/list", readonly=True)

# 亚马逊损益报告 -----------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/Finance/bdSeller/
INCOME_STATEMENT_SELLERS: Route = Route("/bd/profit/report/open/report/seller/list", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Finance/bdASIN/
INCOME_STATEMENT_ASINS: Route = Route("/bd/profit/report/open/report/asin/list", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Finance/bdParentASIN/
INCOME_STATEMENT_PARENT_ASINS: Route = Route("/bd/profit/report/open/report/parent/asin/list", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Finance/bdMSKU/
INCOME_STATEMENT_MSKUS: Route = Route("/bd/profit/report/open/report/msku/list", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Finance/bdSKU/
INCOME_STATEMENT_LSKUS: Route = Route("/bd/profit/report/open/report/sku/list", readonly=True)
