"""Strict offline Batch ProductDetails wire/output contract."""

from __future__ import annotations

import json
from copy import deepcopy
from typing import NoReturn, get_args, get_origin

from pydantic import BaseModel

from lingxingapi.product import schema
from products_contract import MAPS as PRODUCT_MAPS
from products_contract import ROOT_KEYS, same
from response_contract import ContractError, _validation_input

ENDPOINT = "product.ProductDetails"
PUBLIC_ROOT: tuple[str, ...] = ("code", "message", "errors", "request_id", "response_time", "response_count", "total_count", "data")
IGNORED: dict[str, set[str]] = {
    "ProductDetail": {"br_invoice_list", "bg_tax_rate", "category_full_name", "qc_standard", "spec_pack_list"},
    "ProductCustomsDeclaration": {"merchant_pid", "ns_pid", "s_pid"},
    "ProductSupplierQuote": {"quote_cg_delivery"},
}
OPTIONAL: dict[str, set[str]] = {
    "ProductSupplierQuote": {"level_text", "employees_text", "remark"},
    "ProductQcTemplate": {"qc_attachment"},
    "ProductCustomsDeclaration": {"customs_export_name", "customs_import_name", "customs_declaration_hs_code", "customs_import_price_currency_icon", "other_declare_element"},
    "ProductCustomsClearance": {"customs_clearance_en_material", "customs_clearance_en_usage", "customs_clearance_preferential_text", "customs_clearance_brand_type_text", "weaving_mode_text", "customs_clearance_price_currency_icon"},
}
MAPS: dict[str, dict[str, str]] = {
    **{name: mapping for name, mapping in PRODUCT_MAPS.items() if name not in {"Product", "SpuProductAttribute"}},
    # Generated once from reviewed aliases, then frozen as independent literals.
   'ProductDetail': {'id': 'lsku_id',
                      'sku': 'lsku',
                      'sku_identifier': 'sku_identifier',
                      'is_combo': 'is_combo',
                      'combo_product_list': 'combo_items',
                      'cid': 'category_id',
                      'category_name': 'category_name',
                      'bid': 'brand_id',
                      'brand_name': 'brand_name',
                      'pic_url': 'image_url',
                      'picture_list': 'product_images',
                      'product_name': 'product_name',
                      'product_remark': 'product_note',
                      'status': 'status',
                      'model': 'product_model',
                      'unit': 'product_unit',
                      'description': 'product_description',
                      'special_attr': 'product_special_attrs',
                      'cg_product_material': 'product_material',
                      'cg_product_gross_weight': 'product_gross_weight',
                      'cg_product_net_weight': 'product_net_weight',
                      'cg_product_length': 'product_length',
                      'cg_product_width': 'product_width',
                      'cg_product_height': 'product_height',
                      'cg_package_length': 'package_length',
                      'cg_package_width': 'package_width',
                      'cg_package_height': 'package_height',
                      'cg_box_weight': 'box_weight',
                      'cg_box_length': 'box_length',
                      'cg_box_width': 'box_width',
                      'cg_box_height': 'box_height',
                      'cg_box_pcs': 'box_unit_count',
                      'product_developer_uid': 'developer_id',
                      'product_developer': 'developer_name',
                      'permission_user_info': 'operators',
                      'cg_opt_username': 'purchase_staff_name',
                      'cg_price': 'purchase_price',
                      'cg_delivery': 'purchase_lead_time',
                      'purchase_remark': 'purchase_note',
                      'purchase_1688_remark': 'purchase_1688_note',
                      'supplier_quote': 'supplier_quotes',
                      'aux_relation_list': 'auxiliary_materials',
                      'bg_customs_export_name': 'declaration_name_cn',
                      'bg_customs_import_name': 'declaration_name_en',
                      'bg_export_hs_code': 'customs_export_hs_code',
                      'bg_import_hs_code': 'customs_import_hs_code',
                      'bg_customs_import_price': 'customs_import_price',
                      'currency': 'customs_import_currency_code',
                      'declaration': 'customs_declaration',
                      'clearance': 'customs_clearance',
                      'product_logistics_relation': 'logistics_by_country',
                      'new_qc_standard': 'qc_standard',
                      'attachment_id': 'attachment_ids',
                      'global_tags': 'tags',
                      'custom_fields': 'custom_fields'},
    'ProductComboItem': {'product_id': 'lsku_id', 'sku': 'lsku', 'quantity': 'product_qty'},
    'ProductImage': {'pic_url': 'image_url', 'is_primary': 'is_primary'},
    'ProductCustomsDeclaration': {'customs_export_name': 'name_cn',
                                  'customs_import_name': 'name_en',
                                  'customs_declaration_hs_code': 'hs_code',
                                  'customs_declaration_unit': 'declared_unit',
                                  'customs_import_price': 'declared_unit_price',
                                  'customs_import_price_currency': 'currency_code',
                                  'customs_import_price_currency_icon': 'currency_symbol',
                                  'customs_declaration_first_unit': 'first_legal_unit',
                                  'customs_declaration_first_unit_rate': 'first_legal_unit_rate',
                                  'customs_declaration_second_unit': 'second_legal_unit',
                                  'customs_declaration_second_unit_rate': 'second_legal_unit_rate',
                                  'customs_declaration_spec': 'specification',
                                  'customs_declaration_origin_produce': 'country_of_origin',
                                  'customs_declaration_inlands_source': 'source_from_inland',
                                  'customs_declaration_exempt': 'exemption',
                                  'other_declare_element': 'other_declared_elements',
                                  'customs_declaration_extra_quarantine_code': 'extra_quarantine_code',
                                  'production_and_sales_enterprise_name': 'production_or_sales_entity_name',
                                  'production_and_sales_enterprise_code': 'production_or_sales_entity_code',
                                  'cps_certifier_id': 'cpsc_certifier_id',
                                  'cps_product_id': 'cpsc_product_id',
                                  'cps_version_id': 'cpsc_version_id',
                                  'cps_declare_method': 'cpsc_filing_method'},
    'ProductCustomsClearance': {'customs_clearance_material': 'material_cn',
                                'customs_clearance_en_material': 'material_en',
                                'customs_clearance_usage': 'usage_cn',
                                'customs_clearance_en_usage': 'usage_en',
                                'customs_clearance_internal_code': 'internal_code',
                                'customs_clearance_preferential': 'export_preference_status',
                                'customs_clearance_preferential_text': 'export_preference_status_desc',
                                'customs_clearance_brand_type': 'brand_type',
                                'customs_clearance_brand_type_text': 'brand_type_desc',
                                'customs_clearance_product_pattern': 'model',
                                'customs_clearance_pic_url': 'image_url',
                                'allocation_remark': 'allocation_note',
                                'weaving_mode': 'weaving_method',
                                'weaving_mode_text': 'weaving_method_desc',
                                'customs_clearance_price': 'unit_price',
                                'customs_clearance_price_currency': 'currency_code',
                                'customs_clearance_price_currency_icon': 'currency_symbol',
                                'customs_clearance_tax_rate': 'tax_rate',
                                'customs_clearance_hs_code': 'hs_code',
                                'customs_clearance_remark': 'note'},
    'ProductLogistics': {'cg_transport_costs': 'purchase_transport_costs',
                         'currency': 'purchase_transport_currency_code',
                         'clearance_price': 'clearance_price',
                         'clearance_price_currency': 'clearance_currency_code',
                         'bg_import_hs_code': 'customs_import_hs_code',
                         'bg_tax_rate': 'customs_import_tax_rate'},
    'ProductOperator': {'permission_uid': 'user_id', 'permission_user_name': 'user_name'},
}


def fail(message: str) -> NoReturn:
    raise ContractError("difference", [message]) from None


def logistics_sections(raw: object, path: str) -> dict[str, dict[str, object]]:
    """Unpack raw regions independently of the SDK's normalization validator."""
    if type(raw) is not list:
        fail(path + ": expected raw region list")
    regions: dict[str, dict[str, object]] = {}
    suffixes = set(MAPS["ProductLogistics"])
    for record in raw:
        if type(record) is not dict or len(record) != len(suffixes):
            fail(path + ": invalid region row keys")
        fields: dict[str, object] = {}
        prefixes: set[str] = set()
        for key, value in record.items():
            if type(key) is not str:
                fail(path + ": invalid region row key")
            prefix, sep, suffix = key.partition("_")
            if not sep or not prefix or suffix not in suffixes:
                fail(path + ": invalid region prefix or suffix")
            prefixes.add(prefix)
            fields[suffix] = value
        if len(prefixes) != 1 or set(fields) != suffixes:
            fail(path + ": mixed prefix or incomplete region row")
        prefix = next(iter(prefixes))
        if prefix in regions:
            fail(path + ": repeated region")
        regions[prefix] = fields
    return regions


def shape(value: object, annotation: object, *, output: bool, path: str) -> None:
    """Reject unknown/missing model fields before and after validation."""
    origin = get_origin(annotation)
    if origin is list:
        if type(value) is not list:
            fail(path + ": expected list")
        for item in value:
            shape(item, get_args(annotation)[0], output=output, path=path + "[]")
    elif origin is dict and get_args(annotation)[1] is schema.ProductLogistics:
        sections = value if output else logistics_sections(value, path)
        if type(sections) is not dict or any(type(k) is not str or not k for k in sections):
            fail(path + ": invalid region object")
        for child in sections.values():
            shape(child, schema.ProductLogistics, output=output, path=path + ".*")
    elif isinstance(annotation, type) and issubclass(annotation, BaseModel):
        if type(value) is not dict:
            fail(path + ": expected object")
        name = annotation.__name__
        mapping = MAPS[name]
        actual = {field.validation_alias or field.alias or key: key for key, field in annotation.model_fields.items()}
        if list(actual.items()) != list(mapping.items()):
            fail(name + ": schema mapping changed")
        if output:
            if list(value) != list(mapping.values()):
                fail(path + ": public keys or order changed")
        else:
            ignored = IGNORED.get(name, set())
            optional = OPTIONAL.get(name, set())
            keys = set(mapping)
            if value.keys() - keys - ignored or keys - value.keys() - optional:
                fail(path + ": missing or unknown fields")
            if name in {"ProductDetail", "ProductCustomsDeclaration"} and not ignored <= value.keys():
                fail(path + ": missing deliberately ignored evidence field")
        for wire, public in mapping.items():
            key = public if output else wire
            if key in value:
                shape(value[key], annotation.model_fields[public].annotation, output=output, path=path + "." + public)


def serial(parsed: schema.ProductDetails, expected: dict[str, object]) -> None:
    """Verify both alias settings and both dump modes retain exact types and order."""
    for alias in (False, True):
        for mode in ("python", "json"):
            if not same(parsed.model_dump(mode=mode, by_alias=alias), expected):
                fail("ProductDetails serialized output mismatch")
        if not same(json.loads(parsed.model_dump_json(by_alias=alias)), expected):
            fail("ProductDetails JSON output mismatch")


def output_contract(raw: object) -> schema.ProductDetails:
    if type(raw) is not dict or tuple(raw) != PUBLIC_ROOT or tuple(schema.ProductDetails.model_fields) != PUBLIC_ROOT:
        fail("ProductDetails public root keys/order")
    shape(raw["data"], list[schema.ProductDetail], output=True, path="$.data")
    if any(type(raw[k]) is not str for k in ("message", "request_id", "response_time")):
        fail("ProductDetails public envelope text type")
    if type(raw["errors"]) is not list or raw["errors"]:
        fail("ProductDetails public successful envelope errors")
    if (
        type(raw["code"]) is not int or raw["code"] != 0
        or type(raw["response_count"]) is not int or type(raw["total_count"]) is not int
        or raw["response_count"] != len(raw["data"]) or raw["total_count"] != len(raw["data"])
    ):
        fail("ProductDetails public code/count mismatch")
    try:
        attempt = schema.ProductDetails.model_validate(_validation_input(deepcopy(raw), schema.ProductDetails))
    except Exception as error:
        fail("ProductDetails public schema: " + type(error).__name__)
    serial(attempt, raw)
    return attempt


def validate_product_details_response(
    raw: object, model: type[BaseModel] = schema.ProductDetails, *, direction: str = "input",
) -> schema.ProductDetails:
    """Validate the frozen-success contract, not arbitrary SDK payloads."""
    if model is not schema.ProductDetails or direction not in ("input", "output"):
        raise ContractError("input_error", ["ProductDetails model/direction"])
    if direction == "output":
        return output_contract(raw)
    if type(raw) is not dict or set(raw) != ROOT_KEYS:
        fail("ProductDetails raw root keys")
    if type(raw["code"]) is not int or raw["code"] != 0:
        fail("ProductDetails non-success")
    if any(type(raw[k]) is not str for k in ("message", "request_id", "response_time")):
        fail("ProductDetails raw envelope text type")
    if type(raw["error_details"]) is not list or raw["error_details"]:
        fail("ProductDetails successful envelope errors")
    shape(raw["data"], list[schema.ProductDetail], output=False, path="$.data")
    if type(raw["total"]) is not int or raw["total"] != len(raw["data"]):
        fail("ProductDetails raw count mismatch")
    snapshot = deepcopy(raw)
    try:
        payload = deepcopy(raw)
        parsed = schema.ProductDetails.model_validate(payload)
        rows = []
        for row in raw["data"]:
            sdk_row = schema.ProductDetail.model_validate(deepcopy(row)).model_dump()
            regions = logistics_sections(row["product_logistics_relation"], "$.data[].logistics_by_country")
            unpacked = {region: schema.ProductLogistics.model_validate(section).model_dump()
                        for region, section in regions.items()}
            if not same(sdk_row["logistics_by_country"], unpacked):
                fail("ProductDetails independent region conversion mismatch")
            rows.append(sdk_row)
    except ContractError:
        raise
    except Exception as error:
        fail("ProductDetails complete schema: " + type(error).__name__)
    if not same(raw, snapshot) or not same(payload, snapshot):
        fail("ProductDetails raw mutated during validation")
    output = parsed.model_dump()
    if not same(output["data"], rows):
        fail("ProductDetails item/envelope conversion mismatch")
    envelope = {"code":"code", "message":"message", "errors":"error_details", "request_id":"request_id",
                "response_time":"response_time", "total_count":"total"}
    if any(not same(output[public], raw[wire]) for public, wire in envelope.items()):
        fail("ProductDetails metadata conversion mismatch")
    serial(parsed, output)
    output_contract(output)
    return parsed
