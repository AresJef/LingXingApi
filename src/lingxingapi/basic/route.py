from __future__ import annotations

from lingxingapi.base.route import Route

# fmt: off
# 基础数据 -----------------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/BasicData/AllMarketplace/
MARKETPLACES: Route = Route("/erp/sc/data/seller/allMarketplace", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/BasicData/WorldStateLists/
STATES: Route = Route("/erp/sc/data/worldState/lists", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/BasicData/SellerLists/
SELLERS: Route = Route("/erp/sc/data/seller/lists", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/BasicData/ConceptSellerLists/
CONCEPT_SELLERS: Route = Route("/erp/sc/data/seller/conceptLists", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/BasicData/SellerBatchRename/
RENAME_SELLERS: Route = Route("/erp/sc/data/seller/batchEditSellerName", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/BasicData/AccoutLists/
ACCOUNTS: Route = Route("/erp/sc/data/account/lists", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/BasicData/Currency/
EXCHANGE_RATES: Route = Route("/erp/sc/routing/finance/currency/currencyMonth", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/BasicData/ExchangeRateUpdate/
EDIT_EXCHANGE_RATE: Route = Route("/basicOpen/settings/exchangeRate/update", readonly=False)
