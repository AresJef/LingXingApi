from __future__ import annotations

from lingxingapi.base.route import Route

# fmt: off
# 销售 - Listing ----------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/Sale/Listing/
LISTINGS: Route = Route("/erp/sc/data/mws/listing", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Sale/UpdatePrincipal/
EDIT_LISTING_OPERATORS: Route = Route("/listing/listing/open/api/asin/updatePrincipal", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Sale/pricingSubmit/
EDIT_LISTING_PRICES: Route = Route("/erp/sc/listing/ProductPricing/pricingSubmit", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Sale/Productlink/
PAIR_LISTING_PRODUCTS: Route = Route("/erp/sc/storage/product/link", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Sale/UnlinkListing/
UNPAIR_LISTING_PRODUCTS: Route = Route("/basicOpen/listingManage/unLinkListingPairs", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Sale/globalTagPageList/
LISTING_GLOBAL_TAGS: Route = Route("/basicOpen/globalTag/listing/page/list", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Sale/globalTagAddTag/
CREATE_LISTING_GLOBAL_TAG: Route = Route("/basicOpen/globalTag/listing/addTag", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Sale/globalTagRemoveTag/
REMOVE_LISTING_GLOBAL_TAG: Route = Route("/basicOpen/globalTag/listing/removeTag", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Sale/queryListingRelationTagList/
LISTING_TAGS: Route = Route("/basicOpen/listingManage/queryListingRelationTagList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Sale/AddGoodsTag/
SET_LISTING_TAG: Route = Route("/basicOpen/listingManage/bindListingAndTag", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Sale/DeleteGoodsTag/
UNSET_LISTING_TAG: Route = Route("/basicOpen/listingManage/removeListingAndTag", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Sale/GetPrices/
LISTING_FBA_FEES: Route = Route("/listing/listing/open/api/listing/getPrices", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Sale/UpdateFbmInventory/
EDIT_LISTING_FBMS: Route = Route("/basicOpen/FbmManagement/modifyFbmInventory", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Sale/listingOperateLogPageList/
LISTING_OPERATION_LOGS: Route = Route("/basicOpen/listingManage/listingOperateLog/pageList", readonly=True)

# 销售 - 刊登管理 ----------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/Sale/PublishManageCategoryRoot/
AMAZON_ROOT_CATEGORIES: Route = Route("/basicOpen/openapi/publish/manage/categoryRoot", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Sale/PublishManageCategoryChildren/
AMAZON_CHILD_CATEGORIES: Route = Route("/basicOpen/openapi/publish/manage/categoryChildren", readonly=True)

# 销售 - 平台订单 ----------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/Sale/Orderlists/
ORDERS: Route = Route("/erp/sc/data/mws/orders", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Sale/OrderDetail/
ORDER_DETAILS: Route = Route("/erp/sc/data/mws/orderDetail", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Sale/ScOrderSetRemark/
EDIT_ORDER_NOTE: Route = Route("/basicOpen/platformOrder/scOrder/setRemark", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Sale/afterSaleList/
AFTER_SALES_ORDERS: Route = Route("/erp/sc/routing/amzod/order/afterSaleList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Sale/MCFOrderList/
MCF_ORDERS: Route = Route("/order/amzod/api/orderList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Sale/ProductInformation/
MCF_ORDER_DETAILS: Route = Route("/order/amzod/api/orderDetails/productInformation", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Sale/LogisticsInformation/
MCF_ORDER_LOGISTICS: Route = Route("/order/amzod/api/orderDetails/logisticsInformation", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Sale/ReturnInfomation/
MCF_AFTER_SALES_ORDERS: Route = Route("/order/amzod/api/orderDetails/returnInformation", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Sale/MutilChannelTransactionDetail/
MCF_ORDER_TRANSACTION: Route = Route("/basicOpen/openapi/salesOrder/multi-channel/list/transaction", readonly=True)

# 销售 - 自发货管理 --------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/Sale/FBMOrderList/
FBM_ORDERS: Route = Route("/erp/sc/routing/order/Order/getOrderList", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Sale/FBMOrderDetail/
FBM_ORDER_DETAIL: Route = Route("/erp/sc/routing/order/Order/getOrderDetail", readonly=True)

# 销售 - 促销管理 ----------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/Sale/promotionalActivitiesCouponList/
PROMOTION_COUPONS: Route = Route("/basicOpen/promotionalActivities/coupon/list", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Sale/promotionalActivitiesSecKillList/
PROMOTION_DEALS: Route = Route("/basicOpen/promotionalActivities/secKill/list", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Sale/promotionalActivitiesManageList/
PROMOTION_ACTIVITIES: Route = Route("/basicOpen/promotionalActivities/manage/list", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Sale/promotionalActivitiesVipDiscountList/
PROMOTION_DISCOUNTS: Route = Route("/basicOpen/promotionalActivities/vipDiscount/list", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Sale/promotionListingList/
PROMOTION_ON_LISTINGS: Route = Route("/basicOpen/promotion/listingList", readonly=True)
