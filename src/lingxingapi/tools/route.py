from __future__ import annotations

from lingxingapi.base.route import Route

# fmt: off
# 工具数据 ----------------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/Tools/GetKeywordList/
MONITOR_KEYWORDS: Route = Route("/erp/sc/routing/tool/toolKeywordRank/getKeywordList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Tools/CompetitiveMonitorList/
MONITOR_ASINS: Route = Route("/basicOpen/tool/competitiveMonitor/list", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Tools/warningMessageGoodsList/
PRODUCT_ALERTS: Route = Route("/basicOpen/settings/warningMessage/goodsList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Tools/warningMessageInventoryList/
INVENTORY_ALERTS: Route = Route("/basicOpen/settings/warningMessage/inventoryList", readonly=True)
