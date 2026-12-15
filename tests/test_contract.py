"""SDK 离线契约入口；可验证公开样本或本地提供的受控快照。"""

from __future__ import annotations

from ads_operation_logs_contract import validate_operation_logs_response
from auxiliary_materials_contract import validate_auxiliary_materials_response
from basic_contract import validate_fixture, validate_rename_sellers_response
from bundle_products_contract import validate_bundle_products_response
from create_product_code_contract import validate_create_product_code_response
from create_product_global_tag_contract import (
    validate_create_product_global_tag_response,
)
from edit_auxiliary_material_contract import validate_edit_auxiliary_material_response
from edit_bundle_product_contract import validate_edit_bundle_product_response
from edit_exchange_rate_contract import validate_edit_exchange_rate_response
from edit_product_brands_contract import validate_edit_product_brands_response
from edit_product_categories_contract import validate_edit_product_categories_response
from edit_product_contract import validate_edit_product_response
from edit_product_global_attribute_contract import (
    validate_edit_product_global_attribute_response,
)
from edit_spu_product_contract import validate_edit_spu_product_response
from edit_supplier_contract import verify_edit_supplier_response
from fba_packing_group_boxes_contract import validate_packing_group_boxes_response
from fba_packing_groups_contract import validate_packing_groups_response
from fba_placement_option_boxes_contract import validate_placement_option_boxes_response
from fba_placement_options_contract import validate_placement_options_response
from fba_ship_from_addresses_contract import validate_ship_from_addresses_response
from fba_shipment_boxes_contract import validate_shipment_boxes_response
from fba_shipment_details_contract import validate_shipment_details_response
from fba_shipment_receipt_records_contract import (
    validate_shipment_receipt_records_response,
)
from fba_shipment_transports_contract import validate_shipment_transports_response
from fba_shipments_contract import validate_shipments_response
from fba_sta_plan_detail_contract import validate_sta_plan_detail_response
from fba_sta_plans_contract import validate_sta_plans_response
from finance_ads_campaign_invoices_contract import (
    validate_ads_campaign_invoices_response,
)
from finance_ads_invoice_detail_contract import validate_ads_invoice_detail_response
from finance_ads_invoices_contract import validate_ads_invoices_response
from finance_income_statement_asins_contract import (
    validate_income_statement_asins_response,
)
from finance_income_statement_lskus_contract import (
    validate_income_statement_lskus_response,
)
from finance_income_statement_mskus_contract import (
    validate_income_statement_mskus_response,
)
from finance_income_statement_parent_asins_contract import (
    validate_income_statement_parent_asins_response,
)
from finance_income_statement_sellers_contract import (
    validate_income_statement_sellers_response,
)
from finance_ledger_detail_contract import validate_ledger_detail_response
from finance_ledger_summary_contract import validate_ledger_summary_response
from finance_ledger_valuation_contract import validate_ledger_valuation_response
from finance_receivables_contract import validate_receivables_response
from finance_settlements_contract import validate_settlements_response
from finance_shipment_settlements_contract import validate_shipment_settlements_response
from finance_transactions_contract import validate_transactions_response
from finance_user_fee_types_contract import validate_user_fee_types_response
from portfolios_contract import validate_portfolios_response
from product_brands_contract import validate_product_brands_response
from product_categories_contract import validate_product_categories_response
from product_codes_contract import validate_product_codes_response
from product_details_contract import validate_product_details_response
from product_global_attributes_contract import (
    validate_product_global_attributes_response,
)
from product_global_tags_contract import validate_product_global_tags_response
from product_operate_contract import validate_product_operate_response
from product_tag_mutation_contract import validate_product_tag_response
from products_contract import validate_products_response
from purchase_plan_contract import EXPECTED_CODES, verify
from purchasers_contract import verify_purchasers
from response_contract import ContractError, load_json_bytes, validate_response
from sb_entities_contract import MODELS as SB_ENTITY_MODELS
from sb_entities_contract import validate_sb_entity_response
from sb_reports_contract import MODELS as SB_REPORT_CHECK_MODELS
from sb_reports_contract import validate_sb_report_response
from sd_entities_contract import MODELS as SD_ENTITY_MODELS
from sd_entities_contract import validate_sd_entity_response
from sd_reports_contract import MODELS as SD_REPORT_CHECK_MODELS
from sd_reports_contract import validate_sd_report_response
from sp_campaigns_contract import validate_sp_campaigns_response
from sp_entities_contract import MODELS as SP_ENTITY_MODELS
from sp_entities_contract import validate_sp_entity_response
from sp_reports_contract import HOURLY_MODELS, validate_sp_report_response
from spu_product_detail_contract import validate_spu_product_detail_response
from spu_products_contract import validate_spu_products_response
from suppliers_contract import validate_suppliers_response
from support import (
    source_fba_inventory,
    source_fba_inventory_adjustments,
    source_fba_removal_orders,
    source_fba_removal_shipments,
    source_fba_reserved_inventory,
    source_fba_shipments,
    source_inventory_health,
)

from lingxingapi.ads.schema import Portfolios, SpCampaigns
from lingxingapi.base.schema import ResponseResult
from lingxingapi.basic.schema import RenameSellersResult
from lingxingapi.product.schema import (
    CreateProductCodeResult,
    CreateProductGlobalTagResult,
    EditAuxiliaryMaterialResult,
    EditBundleProductResult,
    EditProductGlobalAttributeResult,
    EditProductResult,
    EditSpuProductResult,
    ProductBrands,
    ProductCategories,
)


def _raw(validate):
    return lambda raw, case: validate(raw)


def _model(validate):
    return lambda raw, case: validate(raw, case["schema"])


def _scenario_model(validate):
    return lambda raw, case: validate(raw, case["schema"], scenario=case.get("scenario"))


def _checked(validate, model, error, *, endpoint=False):
    def check(raw, case):
        if case.get("schema") is not model:
            raise ContractError("input_error", [error])
        if endpoint:
            return validate(raw, endpoint=case["endpoint"], scenario=case.get("scenario"))
        return validate(raw, scenario=case.get("scenario"))

    return check


def _source_page(verify, message, *, exact):
    def check(raw, case):
        result = verify(raw)
        empty = case.get("scenario") == "empty_expected"
        if exact and empty != (not result.data):
            raise ContractError("coverage", [message])
        if empty and result.data:
            raise ContractError("difference", [message])

    return check


def _purchase_plan(raw, case):
    verify(case["endpoint"], raw, EXPECTED_CODES.get(case.get("scenario"), 0))


def _registered_model(handler, model, error):
    def check(raw, case):
        if case["schema"] is not model:
            raise ContractError("input_error", [error])
        return handler(raw, case)

    return check


CONTRACT_DISPATCH = {
    "purchase.CancelPurchasePlans": _purchase_plan,
    "purchase.CreatePurchasePlan": _purchase_plan,
    "purchase.EditPurchasePlanNotes": _purchase_plan,
    "purchase.PurchasePlans": _purchase_plan,
    "purchase.EditSupplier": lambda raw, case: verify_edit_supplier_response(
        raw, scenario=case.get("scenario")
    ),
    "source.FbaShipments": _raw(source_fba_shipments.verify_response),
    "source.FbaRemovalOrders": _source_page(
        source_fba_removal_orders.verify_response, "标记为空结果的移除订单响应实际非空", exact=False
    ),
    "source.FbaRemovalShipments": _source_page(
        source_fba_removal_shipments.verify_response, "标记为空结果的移除货件响应实际非空", exact=False
    ),
    "source.FbaInventory": _source_page(
        source_fba_inventory.verify_response, "标记为空结果的库存响应实际非空", exact=False
    ),
    "source.FbaReservedInventory": _source_page(
        source_fba_reserved_inventory.verify_response, "标记为空结果的预留库存响应实际非空", exact=False
    ),
    "source.FbaInventoryAdjustments": _source_page(
        source_fba_inventory_adjustments.verify_response, "库存调整明细的空结果与登记场景不符", exact=True
    ),
    "source.FbaInventoryHealth": _raw(source_inventory_health.verify_response),
    "purchase.Purchasers": _raw(verify_purchasers),
    "purchase.Suppliers": _raw(validate_suppliers_response),
    "product.Products": _model(validate_products_response),
    "product.SpuProductDetail": _raw(validate_spu_product_detail_response),
    "product.BundleProducts": _raw(validate_bundle_products_response),
    "product.AuxiliaryMaterials": _raw(validate_auxiliary_materials_response),
    "product.ProductCodes": _raw(validate_product_codes_response),
    "product.ProductGlobalTags": _raw(validate_product_global_tags_response),
    "product.ProductGlobalAttributes": _raw(validate_product_global_attributes_response),
    "product.ProductBrands": _raw(validate_product_brands_response),
    "product.SetProductTag": _checked(
        validate_product_tag_response, ResponseResult, "产品标签修改应复用 ResponseResult", endpoint=True
    ),
    "product.UnsetProductTag": _checked(
        validate_product_tag_response, ResponseResult, "产品标签修改应复用 ResponseResult", endpoint=True
    ),
    "product.EditProduct": _checked(
        validate_edit_product_response, EditProductResult, "EditProduct 的登记 Schema 不符"
    ),
    "product.DisableProducts": _checked(
        validate_product_operate_response, ResponseResult, "产品启用禁用应复用 ResponseResult", endpoint=True
    ),
    "product.EnableProducts": _checked(
        validate_product_operate_response, ResponseResult, "产品启用禁用应复用 ResponseResult", endpoint=True
    ),
    "product.EditSpuProduct": _checked(
        validate_edit_spu_product_response, EditSpuProductResult, "EditSpuProduct 的登记 Schema 不符"
    ),
    "product.EditBundleProduct": _checked(
        validate_edit_bundle_product_response, EditBundleProductResult, "EditBundleProduct 的登记 Schema 不符"
    ),
    "product.EditAuxiliaryMaterial": _checked(
        validate_edit_auxiliary_material_response,
        EditAuxiliaryMaterialResult,
        "EditAuxiliaryMaterial 的登记 Schema 不符",
    ),
    "product.CreateProductCode": _checked(
        validate_create_product_code_response, CreateProductCodeResult, "CreateProductCode 的登记 Schema 不符"
    ),
    "product.CreateProductGlobalTag": _checked(
        validate_create_product_global_tag_response,
        CreateProductGlobalTagResult,
        "CreateProductGlobalTag 的登记 Schema 不符",
    ),
    "product.EditProductGlobalAttribute": _checked(
        validate_edit_product_global_attribute_response,
        EditProductGlobalAttributeResult,
        "EditProductGlobalAttribute 的登记 Schema 不符",
    ),
    "product.EditProductBrands": _checked(
        validate_edit_product_brands_response, ProductBrands, "EditProductBrands 的登记 Schema 不符"
    ),
    "product.EditProductCategories": _checked(
        validate_edit_product_categories_response,
        ProductCategories,
        "EditProductCategories 的登记 Schema 不符",
    ),
    "product.ProductCategories": _raw(validate_product_categories_response),
    "product.SpuProducts": _raw(validate_spu_products_response),
    "product.ProductDetails": _model(validate_product_details_response),
    "finance.UserFeeTypes": _model(validate_user_fee_types_response),
    "finance.IncomeStatementAsins": _model(validate_income_statement_asins_response),
    "finance.IncomeStatementParentAsins": _model(validate_income_statement_parent_asins_response),
    "finance.IncomeStatementMskus": _model(validate_income_statement_mskus_response),
    "finance.IncomeStatementLskus": _model(validate_income_statement_lskus_response),
    "finance.IncomeStatementSellers": _model(validate_income_statement_sellers_response),
    "finance.Receivables": _model(validate_receivables_response),
    "finance.AdsCampaignInvoices": _model(validate_ads_campaign_invoices_response),
    "finance.AdsInvoiceDetail": _model(validate_ads_invoice_detail_response),
    "finance.AdsInvoices": _model(validate_ads_invoices_response),
    "finance.LedgerValuation": _model(validate_ledger_valuation_response),
    "finance.LedgerSummary": _model(validate_ledger_summary_response),
    "finance.LedgerDetail": _model(validate_ledger_detail_response),
    "finance.ShipmentSettlements": _model(validate_shipment_settlements_response),
    "finance.Settlements": _model(validate_settlements_response),
    "finance.Transactions": _model(validate_transactions_response),
    "fba.ShipFromAddresses": _model(validate_ship_from_addresses_response),
    "fba.ShipmentReceiptRecords": _scenario_model(validate_shipment_receipt_records_response),
    "fba.ShipmentTransports": _scenario_model(validate_shipment_transports_response),
    "fba.ShipmentBoxes": _scenario_model(validate_shipment_boxes_response),
    "fba.ShipmentDetails": _scenario_model(validate_shipment_details_response),
    "fba.Shipments": _scenario_model(validate_shipments_response),
    "fba.StaPlans": _scenario_model(validate_sta_plans_response),
    "fba.StaPlanDetail": _scenario_model(validate_sta_plan_detail_response),
    "fba.PackingGroups": _scenario_model(validate_packing_groups_response),
    "fba.PackingGroupBoxes": _scenario_model(validate_packing_group_boxes_response),
    "fba.PlacementOptionBoxes": _scenario_model(validate_placement_option_boxes_response),
    "fba.PlacementOptions": _scenario_model(validate_placement_options_response),
    "basic.EditExchangeRate": _checked(
        validate_edit_exchange_rate_response, ResponseResult, "EditExchangeRate的登记Schema不符"
    ),
}

# 保留原顺序，已登记的非广告端点优先于店铺改名模型，广告端点随后。
ADS_DISPATCH = {
    "ads.Portfolios": _checked(validate_portfolios_response, Portfolios, "Portfolios的登记Schema不符"),
    "ads.SpCampaigns": _checked(validate_sp_campaigns_response, SpCampaigns, "SpCampaigns的登记Schema不符"),
    "ads.AdsOperationLogs": _scenario_model(validate_operation_logs_response),
}
for models, handler, error in (
    (SP_ENTITY_MODELS, _scenario_model(validate_sp_entity_response), "SP 实体的登记Schema不符"),
    (SB_ENTITY_MODELS, _scenario_model(validate_sb_entity_response), "SB 的登记Schema不符"),
    (SD_ENTITY_MODELS, _scenario_model(validate_sd_entity_response), "SD接口与Schema不符"),
    (SD_REPORT_CHECK_MODELS, _model(validate_sd_report_response), "SD报告的登记Schema不符"),
    (SB_REPORT_CHECK_MODELS, _model(validate_sb_report_response), "SB报告的登记Schema不符"),
):
    for endpoint, model in models.items():
        ADS_DISPATCH.setdefault(endpoint, _registered_model(handler, model, error))


def test_api_contract(contract_case: dict[str, object]) -> None:
    if contract_case.get("error"):
        raise ContractError("input_error", [contract_case["error"]])
    if contract_case.get("fixture"):
        validate_fixture(contract_case["fixture"])
        return

    raw = load_json_bytes(contract_case["snapshot"])
    scenario = contract_case.get("scenario")
    endpoint = contract_case.get("endpoint")
    if isinstance(scenario, str) and scenario.startswith("quote-supplement/"):
        from product_quote_supplement_contract import MODELS, verify_quote_supplement

        name = str(endpoint).removeprefix("product.")
        if MODELS.get(name) is not contract_case.get("schema"):
            raise ContractError("input_error", ["报价补样登记模型不符"])
        verify_quote_supplement(name, raw, empty=scenario == "quote-supplement/products-quote-cleared")
        return

    if endpoint in CONTRACT_DISPATCH:
        CONTRACT_DISPATCH[endpoint](raw, contract_case)
    elif contract_case["schema"] is RenameSellersResult:
        validate_rename_sellers_response(raw, scenario=scenario)
    elif endpoint in ADS_DISPATCH:
        ADS_DISPATCH[endpoint](raw, contract_case)
    elif contract_case["schema"] in HOURLY_MODELS:
        validate_sp_report_response(raw, contract_case["schema"])
    else:
        validate_response(raw, contract_case["schema"])
