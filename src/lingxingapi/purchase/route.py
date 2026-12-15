from __future__ import annotations

from lingxingapi.base.route import Route

# 采购 --------------------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/Purchase/Supplier/
SUPPLIERS: Route = Route("/erp/sc/data/local_inventory/supplier", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Purchase/SupplierEdit/
EDIT_SUPPLIER: Route = Route("/erp/sc/routing/storage/supplier/edit", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Purchase/purchaserLists/
PURCHASERS: Route = Route("/erp/sc/routing/data/purchaser/lists", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Purchase/getPurchasePlans/
PURCHASE_PLANS: Route = Route("/erp/sc/routing/data/local_inventory/getPurchasePlans", readonly=True)
# https://apidoc.lingxing.com/new/api-docs/Purchase/createPurchasePlan/
CREATE_PURCHASE_PLAN: Route = Route("/erp/sc/routing/data/local_inventory/createPurchasePlan", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Purchase/PlanModifyRemark/
EDIT_PURCHASE_PLAN_NOTES: Route = Route("/basicOpen/purchase/planModifyRemark", readonly=False)
# https://apidoc.lingxing.com/new/api-docs/Purchase/PurchasePlanCancel/
CANCEL_PURCHASE_PLANS: Route = Route("/basicOpen/purchase/planCancel", readonly=False)
