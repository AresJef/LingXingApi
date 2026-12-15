from __future__ import annotations

from lingxingapi.base.route import Route

# fmt: off
# 仓库 - 仓库设置 ----------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/Warehouse/WarehouseLists/
WAREHOUSES: Route = Route("/erp/sc/data/local_inventory/warehouse", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Warehouse/warehouseBin/
WAREHOUSE_BINS: Route = Route("/erp/sc/routing/data/local_inventory/warehouseBin", readonly=True)

# 仓库 - 库存&流水 ---------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/Warehouse/FBAStock/
FBA_INVENTORY: Route = Route("/erp/sc/routing/fba/fbaStock/fbaList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Warehouse/FBAStock_v2/
FBA_INVENTORY_DETAILS: Route = Route("/basicOpen/openapi/storage/fbaWarehouseDetail", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Warehouse/AwdWarehouseDetail/
AWD_INVENTORY: Route = Route("/basicOpen/openapi/storage/awdWarehouseDetail", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Warehouse/InventoryDetails/
SELLER_INVENTORY: Route = Route("/erp/sc/routing/data/local_inventory/inventoryDetails", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Warehouse/inventoryBinDetails/
SELLER_INVENTORY_BINS: Route = Route("/erp/sc/routing/data/local_inventory/inventoryBinDetails", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Warehouse/GetBatchDetailList/
SELLER_INVENTORY_BATCHES: Route = Route("/erp/sc/routing/data/local_inventory/getBatchDetailList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Warehouse/GetBatchStatementList/
SELLER_INVENTORY_RECORDS: Route = Route("/erp/sc/routing/data/local_inventory/getBatchStatementList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Warehouse/WarehouseStatementNew/
SELLER_INVENTORY_OPERATIONS: Route = Route("/erp/sc/routing/inventoryLog/WareHouseInventory/wareHouseCenterStatement", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Warehouse/wareHouseBinStatement/
SELLER_INVENTORY_BIN_RECORDS: Route = Route("/erp/sc/routing/data/local_inventory/wareHouseBinStatement", readonly=True)
