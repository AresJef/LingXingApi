from __future__ import annotations

from lingxingapi.base.route import Route

# 产品 --------------------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/Product/ProductLists/
PRODUCTS: Route = Route("/erp/sc/routing/data/local_inventory/productList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Product/batchGetProductInfo/
PRODUCT_DETAILS: Route = Route("/erp/sc/routing/data/local_inventory/batchGetProductInfo", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Product/productOperateBatch/
ENABLE_DISABLE_PRODUCTS: Route = Route("/basicOpen/product/productManager/product/operate/batch", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Product/SetProduct/
EDIT_PRODUCT: Route = Route("/erp/sc/routing/storage/product/set", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Product/spuList/
SPU_PRODUCTS: Route = Route("/erp/sc/routing/storage/spu/spuList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Product/spuInfo/
SPU_PRODUCT_DETAIL: Route = Route("/erp/sc/routing/storage/spu/info", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Product/spuSet/
EDIT_SPU_PRODUCT: Route = Route("/erp/sc/routing/storage/spu/set", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Product/bundledProductList/
BUNDLE_PRODUCTS: Route = Route("/erp/sc/routing/data/local_inventory/bundledProductList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Product/SetBundled/
EDIT_BUNDLE_PRODUCT: Route = Route("/erp/sc/routing/storage/product/setBundled", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Product/productAuxList/
AUXILIARY_MATERIALS: Route = Route("/erp/sc/routing/data/local_inventory/productAuxList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Product/setAux/
EDIT_AUXILIARY_MATERIAL: Route = Route("/erp/sc/routing/storage/product/setAux", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Product/UpcList/
PRODUCT_CODES: Route = Route("/listing/publish/api/upc/upcList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Product/AddCommodityCode/
CREATE_PRODUCT_CODE: Route = Route("/listing/publish/api/upc/addCommodityCode", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Product/GetProductTag/
PRODUCT_GLOBAL_TAGS: Route = Route("/label/operation/v1/label/product/list", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Product/CreateProductTag/
CREATE_PRODUCT_GLOBAL_TAG: Route = Route("/label/operation/v1/label/product/create", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Product/SetProductTag/
SET_PRODUCT_TAG: Route = Route("/label/operation/v1/label/product/mark", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Product/DelProductTag/
UNSET_PRODUCT_TAG: Route = Route("/label/operation/v1/label/product/unmarkLabel", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Product/attributeList/
PRODUCT_GLOBAL_ATTRIBUTES: Route = Route("/erp/sc/routing/storage/attribute/attributeList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Product/attributeSet/
EDIT_PRODUCT_GLOBAL_ATTRIBUTE: Route = Route("/erp/sc/routing/storage/attribute/set", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Product/Brand/
PRODUCT_BRANDS: Route = Route("/erp/sc/data/local_inventory/brand", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Product/SetBrand/
EDIT_PRODUCT_BRANDS: Route = Route("/erp/sc/storage/brand/set", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Product/Category/
PRODUCT_CATEGORIES: Route = Route("/erp/sc/routing/data/local_inventory/category", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Product/SetCategory/
EDIT_PRODUCT_CATEGORIES: Route = Route("/erp/sc/routing/storage/category/set", readonly=False, business_error_codes=frozenset({1000}))
