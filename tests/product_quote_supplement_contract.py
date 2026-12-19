"""Strict supplemental contract, without relaxing the historical empty-quote cohort."""
from __future__ import annotations

from copy import deepcopy
from json import loads

from auxiliary_materials_contract import validate_auxiliary_materials_response
from lingxingapi.product import schema
from product_details_contract import validate_product_details_response
from products_contract import same, shape, validate_products_response
from response_contract import ContractError

MODELS = {
    "Products": schema.Products,
    "ProductDetails": schema.ProductDetails,
    "AuxiliaryMaterials": schema.AuxiliaryMaterials,
}
AUX_ACCOUNT = {
    "supplier_id": "supplier_id", "supplier_name": "supplier_name", "is_primary": "is_primary",
    "supplier_product_url": "product_urls", "contact_person": "contact_person",
    "contact_number": "phone", "province": "province", "city": "city", "address": "address",
}


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ContractError("difference", ["商品报价补样：" + message]) from None


def verify_quote_supplement(endpoint: str, raw: dict[str, object], *, empty: bool = False) -> object:
    """Verify the full existing contract and both auxiliary quote structures."""
    if endpoint == "Products":
        parsed = validate_products_response(raw)
    elif endpoint == "ProductDetails":
        parsed = validate_product_details_response(raw)
    elif endpoint == "AuxiliaryMaterials":
        empty_view = deepcopy(raw)
        parsed = schema.AuxiliaryMaterials.model_validate(deepcopy(raw))
        actual = parsed.model_dump()
        require(same(loads(parsed.model_dump_json()), actual), "辅料完整 JSON 输出不一致")
        for wire, item, blank in zip(raw["data"], actual["data"], empty_view["data"], strict=True):
            quote_list, purchase = wire["supplier_quote"], wire["purchase_supplier_quote"]
            shape(quote_list, list[schema.ProductSupplierQuote])
            expected_list = [schema.ProductSupplierQuote.model_validate(r).model_dump() for r in quote_list]
            require(same(item["supplier_quotes"], expected_list), "辅料报价列表映射不一致")
            if purchase != []:
                require(type(purchase) is dict and set(purchase) == {"product_id", "cg_price", "has_cg_permission", "suppliers"},
                        "辅料采购报价根字段不符")
                require(type(purchase["suppliers"]) is dict and bool(purchase["suppliers"]),
                        "辅料采购报价缺供应商")
                aux = item["aux_quote"]
                require(aux["aux_id"] == purchase["product_id"] == wire["id"]
                        and aux["purchase_price"] == float(purchase["cg_price"])
                        and aux["has_purchase_cost_permission"] == purchase["has_cg_permission"]
                        and set(aux["suppliers"]) == set(purchase["suppliers"]), "辅料报价与父项不符")
                for ident, original in purchase["suppliers"].items():
                    out = aux["suppliers"][ident]
                    require(type(original) is dict and set(original) == set(AUX_ACCOUNT) | {"quotes"}
                            and set(out) == set(AUX_ACCOUNT.values()) | {"quotes"},
                            "辅料供应商字段不符")
                    require(str(original["supplier_id"]) == ident and
                            all(same(out[k], original[v]) for v, k in AUX_ACCOUNT.items()),
                            "辅料报价供应商映射不符")
                    require(type(original["quotes"]) is dict and set(out["quotes"]) == set(original["quotes"]),
                            "辅料报价币种映射不符")
                    for currency, pricing in original["quotes"].items():
                        shape(pricing, schema.ProductQuotePricing)
                        require(pricing["currency"] == currency and same(
                            schema.ProductQuotePricing.model_validate(pricing).model_dump(), out["quotes"][currency]),
                            "辅料报价阶梯或币种不符")
            else:
                require(item["aux_quote"] is None, "无辅料报价时输出不符")
            blank["supplier_quote"], blank["purchase_supplier_quote"] = [], []
            item["supplier_quotes"], item["aux_quote"] = [], None
        require(same(validate_auxiliary_materials_response(empty_view).model_dump(), actual),
                "辅料其他字段出现结构变化")
        require(any(item.aux_quote and item.aux_quote.suppliers for item in parsed.data),
                "缺少非空辅料采购报价")
    else:
        raise ContractError("input_error", ["未登记的补样接口"])
    present = [r for r in raw["data"] if r.get("supplier_quote")]
    require(bool(present) is not empty, "非空报价覆盖或清空场景不符")
    require(all(str(q["product_id"]) == str(row["id"]) for row in present for q in row["supplier_quote"]), "报价产品与父项不同")
    return parsed
