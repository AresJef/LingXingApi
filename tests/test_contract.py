"""SDK 离线契约入口；可验证公开样本或本地提供的受控快照。"""

from __future__ import annotations

from response_contract import ContractError, load_json_bytes, validate_fixture, validate_response, validate_rename_sellers_response
from lingxingapi.basic.schema import RenameSellersResult
from lingxingapi.base.schema import ResponseResult
from edit_exchange_rate_contract import validate_edit_exchange_rate_response
from sp_entities_contract import MODELS as SP_ENTITY_MODELS, validate_sp_entity_response
from sb_entities_contract import MODELS as SB_ENTITY_MODELS, validate_sb_entity_response
from sd_entities_contract import MODELS as SD_ENTITY_MODELS, validate_sd_entity_response
from sp_reports_contract import HOURLY_MODELS, validate_sp_report_response
from sb_reports_contract import MODELS as SB_REPORT_CHECK_MODELS, validate_sb_report_response
from sd_reports_contract import MODELS as SD_REPORT_CHECK_MODELS, validate_sd_report_response
from ads_operation_logs_contract import validate_operation_logs_response


def test_api_contract(contract_case: dict[str, object]) -> None:
    if contract_case.get("error"):
        raise ContractError("input_error", [contract_case["error"]])
    if contract_case.get("fixture"):
        validate_fixture(contract_case["fixture"])
    else:
        raw = load_json_bytes(contract_case["snapshot"])
        scenario = contract_case.get("scenario")
        if isinstance(scenario, str) and scenario.startswith("quote-supplement/"):
            from product_quote_supplement_contract import MODELS, verify_quote_supplement
            endpoint = str(contract_case.get("endpoint")).removeprefix("product.")
            if MODELS.get(endpoint) is not contract_case.get("schema"):
                raise ContractError("input_error", ["报价补样登记模型不符"])
            verify_quote_supplement(endpoint, raw, empty=scenario == "quote-supplement/products-quote-cleared")
        elif contract_case.get("endpoint") in {"purchase.PurchasePlans", "purchase.CreatePurchasePlan",
                                                 "purchase.EditPurchasePlanNotes", "purchase.CancelPurchasePlans"}:
            from purchase_plan_contract import EXPECTED_CODES, verify
            verify(contract_case["endpoint"], raw, EXPECTED_CODES.get(scenario, 0))
        elif contract_case.get("endpoint") == "purchase.EditSupplier":
            from edit_supplier_contract import verify_edit_supplier_response
            verify_edit_supplier_response(raw, scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "source.FbaShipments":
            from support.source_fba_shipments import verify_response
            verify_response(raw)
        elif contract_case.get("endpoint") == "source.FbaRemovalOrders":
            from support.source_fba_removal_orders import verify_response
            result = verify_response(raw)
            if scenario == "empty_expected" and result.data:
                raise ContractError("difference", ["标记为空结果的移除订单响应实际非空"])
        elif contract_case.get("endpoint") == "source.FbaRemovalShipments":
            from support.source_fba_removal_shipments import verify_response
            result = verify_response(raw)
            if scenario == "empty_expected" and result.data:
                raise ContractError("difference", ["标记为空结果的移除货件响应实际非空"])
        elif contract_case.get("endpoint") == "source.FbaInventory":
            from support.source_fba_inventory import verify_response
            result = verify_response(raw)
            if scenario == "empty_expected" and result.data:
                raise ContractError("difference", ["标记为空结果的库存响应实际非空"])
        elif contract_case.get("endpoint") == "source.FbaReservedInventory":
            from support.source_fba_reserved_inventory import verify_response
            result = verify_response(raw)
            if scenario == "empty_expected" and result.data:
                raise ContractError("difference", ["标记为空结果的预留库存响应实际非空"])
        elif contract_case.get("endpoint") == "source.FbaInventoryAdjustments":
            from support.source_fba_inventory_adjustments import verify_response
            result = verify_response(raw)
            if (scenario == "empty_expected") != (not result.data):
                raise ContractError("coverage", ["库存调整明细的空结果与登记场景不符"])
        elif contract_case.get("endpoint") == "source.FbaInventoryHealth":
            from support.source_inventory_health import verify_response
            verify_response(raw)
        elif contract_case.get("endpoint") == "purchase.Purchasers":
            from purchasers_contract import verify_purchasers
            verify_purchasers(raw)
        elif contract_case.get("endpoint") == "purchase.Suppliers":
            from suppliers_contract import validate_suppliers_response
            validate_suppliers_response(raw)
        elif contract_case.get("endpoint") == "product.Products":
            from products_contract import validate_products_response
            validate_products_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "product.SpuProductDetail":
            from spu_product_detail_contract import validate_spu_product_detail_response
            validate_spu_product_detail_response(raw)
        elif contract_case.get("endpoint") == "product.BundleProducts":
            from bundle_products_contract import validate_bundle_products_response
            validate_bundle_products_response(raw)
        elif contract_case.get("endpoint") == "product.AuxiliaryMaterials":
            from auxiliary_materials_contract import validate_auxiliary_materials_response
            validate_auxiliary_materials_response(raw)
        elif contract_case.get("endpoint") == "product.ProductCodes":
            from product_codes_contract import validate_product_codes_response
            validate_product_codes_response(raw)
        elif contract_case.get("endpoint") == "product.ProductGlobalTags":
            from product_global_tags_contract import validate_product_global_tags_response
            validate_product_global_tags_response(raw)
        elif contract_case.get("endpoint") == "product.ProductGlobalAttributes":
            from product_global_attributes_contract import validate_product_global_attributes_response
            validate_product_global_attributes_response(raw)
        elif contract_case.get("endpoint") == "product.ProductBrands":
            from product_brands_contract import validate_product_brands_response
            validate_product_brands_response(raw)
        elif contract_case.get("endpoint") in {"product.SetProductTag", "product.UnsetProductTag"}:
            from product_tag_mutation_contract import validate_product_tag_response
            if contract_case.get("schema") is not ResponseResult:
                raise ContractError("input_error", ["产品标签修改应复用 ResponseResult"])
            validate_product_tag_response(raw, endpoint=contract_case["endpoint"], scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "product.EditProduct":
            from edit_product_contract import validate_edit_product_response
            from lingxingapi.product.schema import EditProductResult
            if contract_case.get("schema") is not EditProductResult:
                raise ContractError("input_error", ["EditProduct 的登记 Schema 不符"])
            validate_edit_product_response(raw, scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") in {"product.EnableProducts", "product.DisableProducts"}:
            from product_operate_contract import validate_product_operate_response
            if contract_case.get("schema") is not ResponseResult:
                raise ContractError("input_error", ["产品启用禁用应复用 ResponseResult"])
            validate_product_operate_response(raw, endpoint=contract_case["endpoint"], scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "product.EditSpuProduct":
            from edit_spu_product_contract import validate_edit_spu_product_response
            from lingxingapi.product.schema import EditSpuProductResult
            if contract_case.get("schema") is not EditSpuProductResult:
                raise ContractError("input_error", ["EditSpuProduct 的登记 Schema 不符"])
            validate_edit_spu_product_response(raw, scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "product.EditBundleProduct":
            from edit_bundle_product_contract import validate_edit_bundle_product_response
            from lingxingapi.product.schema import EditBundleProductResult
            if contract_case.get("schema") is not EditBundleProductResult:
                raise ContractError("input_error", ["EditBundleProduct 的登记 Schema 不符"])
            validate_edit_bundle_product_response(raw, scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "product.EditAuxiliaryMaterial":
            from edit_auxiliary_material_contract import validate_edit_auxiliary_material_response
            from lingxingapi.product.schema import EditAuxiliaryMaterialResult
            if contract_case.get("schema") is not EditAuxiliaryMaterialResult:
                raise ContractError("input_error", ["EditAuxiliaryMaterial 的登记 Schema 不符"])
            validate_edit_auxiliary_material_response(raw, scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "product.CreateProductCode":
            from create_product_code_contract import validate_create_product_code_response
            from lingxingapi.product.schema import CreateProductCodeResult
            if contract_case.get("schema") is not CreateProductCodeResult:
                raise ContractError("input_error", ["CreateProductCode 的登记 Schema 不符"])
            validate_create_product_code_response(raw, scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "product.CreateProductGlobalTag":
            from create_product_global_tag_contract import validate_create_product_global_tag_response
            from lingxingapi.product.schema import CreateProductGlobalTagResult
            if contract_case.get("schema") is not CreateProductGlobalTagResult:
                raise ContractError("input_error", ["CreateProductGlobalTag 的登记 Schema 不符"])
            validate_create_product_global_tag_response(raw, scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "product.EditProductGlobalAttribute":
            from edit_product_global_attribute_contract import validate_edit_product_global_attribute_response
            from lingxingapi.product.schema import EditProductGlobalAttributeResult

            if contract_case["schema"] is not EditProductGlobalAttributeResult:
                raise ContractError("input_error", ["EditProductGlobalAttribute 的登记 Schema 不符"])
            validate_edit_product_global_attribute_response(raw, scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "product.EditProductBrands":
            from edit_product_brands_contract import validate_edit_product_brands_response
            from lingxingapi.product.schema import ProductBrands

            if contract_case["schema"] is not ProductBrands:
                raise ContractError("input_error", ["EditProductBrands 的登记 Schema 不符"])
            validate_edit_product_brands_response(raw, scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "product.EditProductCategories":
            from edit_product_categories_contract import validate_edit_product_categories_response
            from lingxingapi.product.schema import ProductCategories

            if contract_case["schema"] is not ProductCategories:
                raise ContractError("input_error", ["EditProductCategories 的登记 Schema 不符"])
            validate_edit_product_categories_response(raw, scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "product.ProductCategories":
            from product_categories_contract import validate_product_categories_response
            validate_product_categories_response(raw)
        elif contract_case.get("endpoint") == "product.SpuProducts":
            from spu_products_contract import validate_spu_products_response
            validate_spu_products_response(raw)
        elif contract_case.get("endpoint") == "product.ProductDetails":
            from product_details_contract import validate_product_details_response
            validate_product_details_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "finance.UserFeeTypes":
            from finance_user_fee_types_contract import validate_user_fee_types_response
            validate_user_fee_types_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "finance.IncomeStatementAsins":
            from finance_income_statement_asins_contract import validate_income_statement_asins_response
            validate_income_statement_asins_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "finance.IncomeStatementParentAsins":
            from finance_income_statement_parent_asins_contract import validate_income_statement_parent_asins_response
            validate_income_statement_parent_asins_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "finance.IncomeStatementMskus":
            from finance_income_statement_mskus_contract import validate_income_statement_mskus_response
            validate_income_statement_mskus_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "finance.IncomeStatementLskus":
            from finance_income_statement_lskus_contract import validate_income_statement_lskus_response
            validate_income_statement_lskus_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "finance.IncomeStatementSellers":
            from finance_income_statement_sellers_contract import validate_income_statement_sellers_response
            validate_income_statement_sellers_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "finance.Receivables":
            from finance_receivables_contract import validate_receivables_response
            validate_receivables_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "finance.AdsCampaignInvoices":
            from finance_ads_campaign_invoices_contract import validate_ads_campaign_invoices_response
            validate_ads_campaign_invoices_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "finance.AdsInvoiceDetail":
            from finance_ads_invoice_detail_contract import validate_ads_invoice_detail_response
            validate_ads_invoice_detail_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "finance.AdsInvoices":
            from finance_ads_invoices_contract import validate_ads_invoices_response
            validate_ads_invoices_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "finance.LedgerValuation":
            from finance_ledger_valuation_contract import validate_ledger_valuation_response
            validate_ledger_valuation_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "finance.LedgerSummary":
            from finance_ledger_summary_contract import validate_ledger_summary_response
            validate_ledger_summary_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "finance.LedgerDetail":
            from finance_ledger_detail_contract import validate_ledger_detail_response
            validate_ledger_detail_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "finance.ShipmentSettlements":
            from finance_shipment_settlements_contract import validate_shipment_settlements_response
            validate_shipment_settlements_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "finance.Settlements":
            from finance_settlements_contract import validate_settlements_response
            validate_settlements_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "finance.Transactions":
            from finance_transactions_contract import validate_transactions_response
            validate_transactions_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "fba.ShipFromAddresses":
            from fba_ship_from_addresses_contract import validate_ship_from_addresses_response
            validate_ship_from_addresses_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") == "fba.ShipmentReceiptRecords":
            from fba_shipment_receipt_records_contract import validate_shipment_receipt_records_response
            validate_shipment_receipt_records_response(raw, contract_case["schema"], scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "fba.ShipmentTransports":
            from fba_shipment_transports_contract import validate_shipment_transports_response
            validate_shipment_transports_response(raw, contract_case["schema"], scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "fba.ShipmentBoxes":
            from fba_shipment_boxes_contract import validate_shipment_boxes_response
            validate_shipment_boxes_response(raw, contract_case["schema"], scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "fba.ShipmentDetails":
            from fba_shipment_details_contract import validate_shipment_details_response
            validate_shipment_details_response(raw, contract_case["schema"], scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "fba.Shipments":
            from fba_shipments_contract import validate_shipments_response
            validate_shipments_response(raw, contract_case["schema"], scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "fba.StaPlans":
            from fba_sta_plans_contract import validate_sta_plans_response
            validate_sta_plans_response(raw, contract_case["schema"], scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "fba.StaPlanDetail":
            from fba_sta_plan_detail_contract import validate_sta_plan_detail_response
            validate_sta_plan_detail_response(raw, contract_case["schema"], scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "fba.PackingGroups":
            from fba_packing_groups_contract import validate_packing_groups_response
            validate_packing_groups_response(raw, contract_case["schema"], scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "fba.PackingGroupBoxes":
            from fba_packing_group_boxes_contract import validate_packing_group_boxes_response
            validate_packing_group_boxes_response(raw, contract_case["schema"], scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "fba.PlacementOptionBoxes":
            from fba_placement_option_boxes_contract import validate_placement_option_boxes_response
            validate_placement_option_boxes_response(raw, contract_case["schema"], scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "fba.PlacementOptions":
            from fba_placement_options_contract import validate_placement_options_response
            validate_placement_options_response(raw, contract_case["schema"], scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "basic.EditExchangeRate":
            if contract_case["schema"] is not ResponseResult:
                raise ContractError("input_error", ["EditExchangeRate的登记Schema不符"])
            validate_edit_exchange_rate_response(raw, scenario=contract_case.get("scenario"))
        elif contract_case["schema"] is RenameSellersResult:
            validate_rename_sellers_response(raw, scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "ads.Portfolios":
            from lingxingapi.ads.schema import Portfolios
            from portfolios_contract import validate_portfolios_response
            if contract_case["schema"] is not Portfolios:
                raise ContractError("input_error", ["Portfolios的登记Schema不符"])
            validate_portfolios_response(raw, scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "ads.SpCampaigns":
            from lingxingapi.ads.schema import SpCampaigns
            from sp_campaigns_contract import validate_sp_campaigns_response
            if contract_case["schema"] is not SpCampaigns:
                raise ContractError("input_error", ["SpCampaigns的登记Schema不符"])
            validate_sp_campaigns_response(raw, scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") == "ads.AdsOperationLogs":
            validate_operation_logs_response(raw, contract_case["schema"], scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") in SP_ENTITY_MODELS:
            if contract_case["schema"] is not SP_ENTITY_MODELS[contract_case["endpoint"]]:
                raise ContractError("input_error", ["SP 实体的登记Schema不符"])
            validate_sp_entity_response(raw, contract_case["schema"], scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") in SB_ENTITY_MODELS:
            if contract_case["schema"] is not SB_ENTITY_MODELS[contract_case["endpoint"]]:
                raise ContractError("input_error", ["SB 的登记Schema不符"])
            validate_sb_entity_response(raw, contract_case["schema"], scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") in SD_ENTITY_MODELS:
            if contract_case["schema"] is not SD_ENTITY_MODELS[contract_case["endpoint"]]:
                raise ContractError('input_error', ['SD接口与Schema不符'])
            validate_sd_entity_response(raw, contract_case["schema"], scenario=contract_case.get("scenario"))
        elif contract_case.get("endpoint") in SD_REPORT_CHECK_MODELS:
            if contract_case["schema"] is not SD_REPORT_CHECK_MODELS[contract_case["endpoint"]]:
                raise ContractError("input_error", ["SD报告的登记Schema不符"])
            validate_sd_report_response(raw, contract_case["schema"])
        elif contract_case.get("endpoint") in SB_REPORT_CHECK_MODELS:
            if contract_case["schema"] is not SB_REPORT_CHECK_MODELS[contract_case["endpoint"]]:
                raise ContractError("input_error", ["SB报告的登记Schema不符"])
            validate_sb_report_response(raw, contract_case["schema"])
        elif contract_case["schema"] in HOURLY_MODELS:
            validate_sp_report_response(raw, contract_case["schema"])
        else:
            validate_response(raw, contract_case["schema"])
