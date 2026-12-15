from __future__ import annotations

from lingxingapi.base.route import Route

# fmt: off
# FBA - FBA货件 (STA) ----------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/FBA/QuerySTATaskList/
STA_PLANS: Route = Route("/amzStaServer/openapi/inbound-plan/page", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/FBA/StaTaskDetail/
STA_PLAN_DETAIL: Route = Route("/amzStaServer/openapi/inbound-plan/detail", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/FBA/ListPackingGroupItems/
PACKING_GROUPS: Route = Route("/amzStaServer/openapi/inbound-packing/listPackingGroupItems", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/FBA/QuerySTATaskBoxInformation/
PACKING_GROUP_BOXES: Route = Route("/amzStaServer/openapi/inbound-plan/listInboundPlanGroupPacking", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/FBA/ShipmentPreView/
PLACEMENT_OPTIONS: Route = Route("/amzStaServer/openapi/inbound-shipment/shipmentPreView", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/FBA/getInboundPackingBoxInfo/
PLACEMENT_OPTION_BOXES: Route = Route("/amzStaServer/openapi/inbound-packing/getInboundPackingBoxInfo", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/FBA/FBAShipmentList/
SHIPMENTS: Route = Route("/erp/sc/data/fba_report/shipmentList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/FBA/ShipmentDetailList/
SHIPMENT_DETAILS: Route = Route("/amzStaServer/openapi/inbound-shipment/shipmentDetailList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/FBA/ListShipmentBoxes/
SHIPMENT_BOXES: Route = Route("/amzStaServer/openapi/inbound-shipment/listShipmentBoxes", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/FBA/GetTransportList/
SHIPMENT_TRANSPORTS: Route = Route("/amzStaServer/openapi/inbound-shipment/getTransportList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/FBA/FBAReceivedInventory/
SHIPMENT_RECEIPT_RECORDS: Route = Route("/erp/sc/data/fba_report/receivedInventory", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/FBA/ShoppingAddress/
SHIPMENT_DELIVERY_ADDRESS: Route = Route("/basicOpen/openapi/fbaShipment/shoppingAddress", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/FBA/ShipFromAddressList/
SHIP_FROM_ADDRESSES: Route = Route("/erp/sc/routing/fba/shipment/shipFromAddressList", readonly=True)
