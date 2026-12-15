from __future__ import annotations

from lingxingapi.base.route import Route

# fmt: off
# 订单数据 -----------------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/SourceData/AllOrders/
ORDERS: Route = Route("/erp/sc/data/mws_report/allOrders", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/SourceData/FbaOrders/
FBA_ORDERS: Route = Route("/erp/sc/data/mws_report/fbaOrders", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/SourceData/fbaExchangeOrderList/
FBA_REPLACEMENT_ORDERS: Route = Route("/erp/sc/routing/data/order/fbaExchangeOrderList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/SourceData/RefundOrders/
FBA_RETURN_ORDERS: Route = Route("/erp/sc/data/mws_report/refundOrders", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/SourceData/v1getAmazonFulfilledShipmentsList/
FBA_SHIPMENTS_V1: Route = Route("/erp/sc/data/mws_report_v1/getAmazonFulfilledShipmentsList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/SourceData/fbmReturnOrderList/
FBM_RETURN_ORDERS: Route = Route("/erp/sc/routing/data/order/fbmReturnOrderList", readonly=True)

# FBA 库存数据 -------------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/SourceData/RemovalOrderListNew/
FBA_REMOVAL_ORDERS: Route = Route("/erp/sc/routing/data/order/removalOrderListNew", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/SourceData/RemovalShipmentList/
FBA_REMOVAL_SHIPMENTS: Route = Route("/erp/sc/statistic/removalShipment/list", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/SourceData/ManageInventory/
FBA_INVENTORY: Route = Route("/erp/sc/data/mws_report/manageInventory", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/SourceData/ReservedInventory/
FBA_RESERVED_INVENTORY: Route = Route("/erp/sc/data/mws_report/reservedInventory", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/SourceData/getFbaAgeList/
FBA_INVENTORY_HEALTH: Route = Route("/erp/sc/routing/fba/fbaStock/getFbaAgeList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/SourceData/AdjustmentList/
FBA_INVENTORY_ADJUSTMENTS: Route = Route("/basicOpen/openapi/mwsReport/adjustmentList", readonly=True)

# 导出报告 -----------------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/Statistics/reportCreateReportExportTask/
EXPORT_REPORT_TASK: Route = Route("/basicOpen/report/create/reportExportTask", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Statistics/reportQueryReportExportTask/
EXPORT_REPORT_RESULT: Route = Route("/basicOpen/report/query/reportExportTask", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Statistics/AmazonReportExportTask/
EXPORT_REPORT_REFRESH: Route = Route("/basicOpen/report/amazonReportExportTask", readonly=False)
