# -*- coding: utf-8 -*-
from __future__ import annotations

# 采购 --------------------------------------------------------------------------------------------------------------------------
# https://apidoc.lingxing.com/new/api-docs/Purchase/Supplier/
SUPPLIERS: str = "/erp/sc/data/local_inventory/supplier"
# https://apidoc.lingxing.com/new/api-docs/Purchase/SupplierEdit/
EDIT_SUPPLIER: str = "/erp/sc/routing/storage/supplier/edit"
# https://apidoc.lingxing.com/new/api-docs/Purchase/purchaserLists/
PURCHASERS: str = "/erp/sc/routing/data/purchaser/lists"
# https://apidoc.lingxing.com/new/api-docs/Purchase/getPurchasePlans/
PURCHASE_PLANS: str = "/erp/sc/routing/data/local_inventory/getPurchasePlans"
# https://apidoc.lingxing.com/new/api-docs/Purchase/createPurchasePlan/
CREATE_PURCHASE_PLAN: str = "/erp/sc/routing/data/local_inventory/createPurchasePlan"
# https://apidoc.lingxing.com/new/api-docs/Purchase/PlanModifyRemark/
EDIT_PURCHASE_PLAN_NOTES: str = "/basicOpen/purchase/planModifyRemark"
# https://apidoc.lingxing.com/new/api-docs/Purchase/PurchasePlanCancel/
CANCEL_PURCHASE_PLANS: str = "/basicOpen/purchase/planCancel"
