"""Products independent recursive input/output acceptance; no fixture publication."""
from __future__ import annotations
from copy import deepcopy
import json
from typing import NoReturn, get_origin, get_args
from pydantic import BaseModel
from lingxingapi.product import schema
from lingxingapi.base import schema as base_schema
from response_contract import ContractError, _validation_input
ENDPOINT = "product.Products"
ROOT_KEYS = {"code", "message", "error_details", "request_id", "response_time", "data", "total"}
MAPS = {'Product': {'id': 'lsku_id', 'sku': 'lsku', 'sku_identifier': 'sku_identifier', 'ps_id': 'spu_id', 'spu': 'spu', 'attribute': 'spu_attributes', 'is_combo': 'is_combo', 'cid': 'category_id', 'category_name': 'category_name', 'bid': 'brand_id', 'brand_name': 'brand_name', 'pic_url': 'image_url', 'product_name': 'product_name', 'product_remark': 'product_note', 'open_status': 'is_enabled', 'status': 'status', 'status_text': 'status_desc', 'product_developer_uid': 'developer_id', 'product_developer': 'developer_name', 'cg_opt_uid': 'purchase_staff_id', 'cg_opt_username': 'purchase_staff_name', 'cg_price': 'purchase_price', 'cg_transport_costs': 'purchase_transport_costs', 'cg_delivery': 'purchase_lead_time', 'purchase_remark': 'purchase_note', 'purchase_1688_remark': 'purchase_1688_note', 'supplier_quote': 'supplier_quotes', 'aux_relation_list': 'auxiliary_materials', 'new_qc_standard': 'qc_standard', 'global_tags': 'tags', 'custom_fields': 'custom_fields', 'create_time': 'create_time_ts', 'update_time': 'update_time_ts'}, 'ProductSupplierQuote': {'product_id': 'lsku_id', 'supplier_id': 'supplier_id', 'supplier_name': 'supplier_name', 'supplier_code': 'supplier_code', 'level_text': 'supplier_level', 'employees_text': 'supplier_employees', 'supplier_product_url': 'product_urls', 'remark': 'supplier_note', 'is_primary': 'is_primary', 'psq_id': 'quote_id', 'cg_currency_icon': 'quote_currency_symbol', 'cg_price': 'quote_price', 'quote_remark': 'quote_note', 'quotes': 'quotes'}, 'ProductQuotePricing': {'currency': 'currency_code', 'currency_icon': 'currency_symbol', 'is_tax': 'is_tax_inclusive', 'tax_rate': 'tax_rate', 'step_prices': 'price_tiers'}, 'ProductQuotePriceTier': {'moq': 'moq', 'price': 'price_excl_tax', 'price_with_tax': 'price_with_tax'}, 'ProductAuxiliaryMaterial': {'aux_sku': 'aux_sku', 'aux_name': 'aux_name', 'aux_qty': 'aux_ratio_qty', 'sku_qty': 'sku_ratio_qty'}, 'ProductQcStandard': {'qc_method': 'qc_method', 'qc_method_text': 'qc_method_desc', 'pqt_id': 'system_template_id', 'system_qc_template': 'system_template', 'custom_qc_template': 'custom_template'}, 'ProductQcTemplate': {'pqt_id': 'template_id', 'name': 'template_name', 'qc_image': 'images', 'qc_attachment': 'attachments', 'template_item': 'items'}, 'ProductQcTemplateItem': {'pqti_id': 'item_id', 'qc_item': 'item_name', 'sort': 'sort', 'qc_content': 'content', 'create_time': 'create_time'}, 'ProductQcFile': {'file_id': 'file_id', 'file_name': 'file_name', 'file_url': 'file_url'}, 'TagInfo': {'global_tag_id': 'tag_id', 'tag_name': 'tag_name', 'color': 'tag_color'}, 'SpuProductAttribute': {'attr_id': 'attr_id', 'attr_name': 'attr_name', 'attr_value': 'attr_value'}, 'CustomField': {'id': 'field_id', 'name': 'field_name', 'val_text': 'field_value'}}
IGNORES = {"Product": {"br_invoice_list"}, "ProductSupplierQuote": {"quote_cg_delivery"}}
OPTIONAL = {"ProductSupplierQuote": {"level_text", "employees_text", "remark"}, "ProductQcTemplate": {"qc_attachment"}}

def fail(message: str) -> NoReturn:
    raise ContractError("difference", [message]) from None

def same(a: object, b: object) -> bool:
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return list(a) == list(b) and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(same(x,y) for x,y in zip(a,b))
    return a == b

def shape(value: object, annotation: object, output: bool = False, path: str = "$") -> None:
    origin = get_origin(annotation)
    if origin is list:
        if type(value) is not list:
            fail(path + ": expected list")
        for i, item in enumerate(value):
            shape(item, get_args(annotation)[0], output, path + "[]")
    elif isinstance(annotation, type) and issubclass(annotation, BaseModel):
        if type(value) is not dict:
            fail(path + ": expected object")
        name = annotation.__name__
        mapping = MAPS[name]
        actual = {f.validation_alias or f.alias or n:n for n,f in annotation.model_fields.items()}
        if actual != mapping or list(actual) != list(mapping):
            fail(name + ": schema mapping changed")
        keys = set(mapping.values()) if output else set(mapping)
        ignored = set() if output else IGNORES.get(name, set())
        optional = set() if output else OPTIONAL.get(name, set())
        if set(value) - keys - ignored or keys - set(value) - optional:
            fail(path + ": missing or unknown fields")
        if output and list(value) != list(mapping.values()):
            fail(path + ": output field order changed")
        for wire, public in mapping.items():
            key = public if output else wire
            if key in value:
                shape(value[key], annotation.model_fields[public].annotation, output, path + "." + public)

def serial(parsed: schema.Products, expected: dict[str, object]) -> None:
    for alias in (False,True):
        for mode in ("python","json"):
            if not same(parsed.model_dump(mode=mode, by_alias=alias), expected):
                fail("Products output types/values/order changed")
        if not same(json.loads(parsed.model_dump_json(by_alias=alias)), expected):
            fail("Products JSON output changed")

def validate_products_output(raw: object) -> schema.Products:
    if type(raw) is not dict or list(raw) != list(schema.Products.model_fields):
        fail("Products output root keys/order")
    shape(raw["data"], list[schema.Product], True)
    try:
        parsed = schema.Products.model_validate(_validation_input(deepcopy(raw), schema.Products))
    except Exception as error:
        fail("Products output schema: " + type(error).__name__)
    serial(parsed, raw)
    if type(raw["response_count"]) is not int or raw["response_count"] != len(raw["data"]):
        fail("Products output count")
    if type(raw["total_count"]) is not int or raw["total_count"] < len(raw["data"]):
        fail("Products output total")
    return parsed

def validate_products_response(
    raw: object, model: type[BaseModel] = schema.Products, *, direction: str = "input"
) -> schema.Products:
    if model is not schema.Products or direction not in ("input","output"):
        raise ContractError("input_error", ["Products model/direction"])
    if direction == "output":
        return validate_products_output(raw)
    if type(raw) is not dict or set(raw) != ROOT_KEYS:
        fail("Products input root keys")
    if type(raw["code"]) is not int or raw["code"] != 0:
        fail("Products non-success")
    if type(raw["total"]) is not int or raw["total"] < 0:
        fail("Products total type/range")
    shape(raw["data"], list[schema.Product])
    if raw["total"] < len(raw["data"]):
        fail("Products records exceed total")
    before = deepcopy(raw)
    try:
        expected = [schema.Product.model_validate(deepcopy(row)).model_dump() for row in raw["data"]]
        parsed = schema.Products.model_validate(deepcopy(raw))
    except Exception as error:
        fail("Products complete schema: " + type(error).__name__)
    if not same(before,raw) or not same(parsed.model_dump()["data"],expected):
        fail("Products input changed or record conversion mismatch")
    if parsed.response_count != len(expected) or parsed.total_count != raw["total"]:
        fail("Products count conversion")
    output = parsed.model_dump()
    serial(parsed,output)
    validate_products_output(output)
    return parsed
