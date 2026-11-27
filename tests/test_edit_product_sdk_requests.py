"""Offline request-boundary tests for the local-product editing SDK."""
from __future__ import annotations

import asyncio
import json
from collections.abc import Mapping

import pytest

from lingxingapi import errors
from lingxingapi.base.api import BaseAPI
from lingxingapi.product.api import ProductAPI
from lingxingapi.product.route import EDIT_PRODUCT
from lingxingapi.product.schema import EditProductResult


_IDENTITY: dict[str, str] = {"sku": "DEMO-EDIT-01", "product_name": "示例商品"}
_SUCCESS: dict[str, object] = {
    "code": 0,
    "message": "success",
    "error_details": [],
    "request_id": "fixture-request",
    "response_time": "2001-05-07 05:14:42",
    "total": 0,
    "data": {"product_id": 870001, "sku": "DEMO-EDIT-01", "sku_identifier": ""},
}


class _Boundary:
    _code1_routes: tuple[str, ...] = ()

    def __init__(self) -> None:
        self.calls: list[tuple[str, str, Mapping[str, object]]] = []
        self.raw: bytes = json.dumps(_SUCCESS, ensure_ascii=False).encode()

    async def _request_with_sign(
        self, method: str, url: str, *, body: Mapping[str, object],
    ) -> dict[str, object]:
        self.calls.append((method, url, body))
        return BaseAPI._handle_response_data(self, url, self.raw, False)


def _call(boundary: _Boundary, **kwargs: object) -> EditProductResult:
    return asyncio.run(ProductAPI.EditProduct(boundary, "DEMO-EDIT-01", "示例商品", **kwargs))


def _exact_body(boundary: _Boundary, expected: dict[str, object]) -> None:
    assert len(boundary.calls) == 1
    method, route, wire = boundary.calls[0]
    assert (method, route) == ("POST", EDIT_PRODUCT)
    # Compare the actual JSON values with types intact (e.g. 0 must not become false).
    assert json.dumps(wire, sort_keys=True) == json.dumps(_IDENTITY | expected, sort_keys=True)


def test_edit_product_args_match_public_signature_order() -> None:
    import ast
    from inspect import getsource, signature
    from textwrap import dedent

    method = ProductAPI.EditProduct
    definition = ast.parse(dedent(getsource(method))).body[0]
    assert isinstance(definition, ast.AsyncFunctionDef)
    assignment = next(
        stmt for stmt in definition.body if isinstance(stmt, ast.Assign)
        and any(isinstance(item, ast.Name) and item.id == "args" for item in stmt.targets)
    )
    body = assignment.value
    assert isinstance(body, ast.Dict)
    keys = [key.value for key in body.keys if isinstance(key, ast.Constant)]
    public = [item for item in signature(method).parameters if item != "self"]
    assert len(body.keys) == len(keys)
    assert keys == public


def test_edit_product_added_roots_and_nested_fields_wire() -> None:
    boundary = _Boundary()
    result = _call(
        boundary,
        unit_processing_fee=0,
        is_enabled=0,
        status=2,
        qc_standard={
            "qc_method": 1, "system_template_id": "850000000000000001",
            "custom_template": {
                "items": [{"item_id": "850000000000000002", "item_name": "外观",
                           "sort": 0, "content": ["<p>无破损</p>"]}],
            },
        },
        logistics_by_country={
            "US": {
                "purchase_transport_costs": "1.2300",
                "purchase_transport_currency_code": "USD",
                "clearance_price": "2.5000",
                "clearance_currency_code": "CNY",
                "customs_import_hs_code": "0012",
                "customs_import_tax_rate": "0.1200",
                "clearance_note": "区域",
            },
            "UK": {"clearance_note": ""},
        },
        auxiliary_materials=[{"aux_sku": "DEMO-AUX-01", "sku_ratio_qty": 2, "aux_ratio_qty": 3}],
        additional_box_specs=[{
            "spec_name": "箱规一", "box_unit_count": 10,
            "box_length": "25.0", "box_width": "15.0", "box_height": "10.0",
            "package_length": "12.0", "package_width": "6.0", "package_height": "1.0",
            "box_weight": "6.0", "product_gross_weight": "25.0",
        }],
        spu="DEMO-SPU-01", spu_attributes=[{"attr_id": 2, "attr_value_id": 3}],
        custom_fields=[{"field_id": "850000000000000003", "field_value": "蓝色", "character": ""}],
        supplier_quotes=[{
            "supplier_id": 7, "external_supplier_id": 8, "quote_lead_time": 9, "is_primary": 1,
            "quotes": [{"currency_code": "CNY", "is_tax_inclusive": 1,
                        "price_tiers": [{"moq": 1, "price_with_tax": 20}]}],
        }],
        customs_declaration={
            "hs_code": "0012", "other_declared_elements": "1|2",
            "production_or_sales_entity_name": "示例企业", "production_or_sales_entity_code": "DEMO-1",
            "first_legal_unit": "件", "first_legal_unit_rate": 1.5,
            "second_legal_unit": "千克", "second_legal_unit_rate": 0.75,
            "extra_quarantine_code": "DEMO-2",
        },
        customs_clearance={
            "material_en": "paper", "usage_en": "packing", "unit_price": 2.5,
            "currency_code": "CNY", "hs_code": "0034", "tax_rate": "0.1200", "note": "示例",
        },
    )
    assert result.model_dump() == {
        "code": 0, "message": "success", "errors": [], "request_id": "fixture-request",
        "response_time": "2001-05-07 05:14:42",
        "data": {"lsku_id": 870001, "lsku": "DEMO-EDIT-01", "sku_identifier": ""},
    }
    _exact_body(boundary, {
        "unit_process_fee": 0,
        "open_status": 0,
        "status": 2,
        "new_qc_standard": {
            "qc_method": 1, "pqt_id": "850000000000000001",
            "custom_qc_template": {
                "template_item": [{"pqti_id": "850000000000000002", "qc_item": "外观",
                                   "sort": 0, "qc_content": ["<p>无破损</p>"]}],
            },
        },
        "product_logistics_list": {
            "US_cg_transport_costs": "1.2300", "US_currency": "USD",
            "US_clearance_price": "2.5000", "US_clearance_price_currency": "CNY",
            "US_bg_import_hs_code": "0012", "US_bg_tax_rate": "0.1200",
            "US_clearance_remark": "区域", "UK_clearance_remark": "",
        },
        "aux_relation_list": [{"aux_sku": "DEMO-AUX-01", "sku_qty": 2, "aux_qty": 3}],
        "spec_pack_list": [{
            "spec_title": "箱规一", "cg_box_pcs": 10,
            "cg_box_length": "25.0", "cg_box_width": "15.0", "cg_box_height": "10.0",
            "cg_package_length": "12.0", "cg_package_width": "6.0", "cg_package_height": "1.0",
            "cg_box_weight": "6.0", "cg_product_gross_weight": "25.0",
        }],
        "api_spu": "DEMO-SPU-01", "api_spu_attribute": [{"pa_id": 2, "pai_id": 3}],
        "custom_fields": [{"id": "850000000000000003", "val": "蓝色", "character": ""}],
        "supplier_quote": [{
            "erp_supplier_id": 7, "supplier_id": 8, "quote_cg_delivery": 9, "is_primary": 1,
            "quotes": [{"currency": "CNY", "is_tax": 1, "tax_rate": 0,
                        "step_prices": [{"moq": 1, "price_with_tax": 20.0}]}],
        }],
        "declaration": {
            "customs_declaration_hs_code": "0012", "other_declare_element": "1|2",
            "production_and_sales_enterprise_name": "示例企业",
            "production_and_sales_enterprise_code": "DEMO-1", "customs_declaration_first_unit": "件",
            "customs_declaration_first_unit_rate": 1.5, "customs_declaration_second_unit": "千克",
            "customs_declaration_second_unit_rate": 0.75, "customs_declaration_extra_quarantine_code": "DEMO-2",
        },
        "clearance": {
            "customs_clearance_en_material": "paper", "customs_clearance_en_usage": "packing",
            "customs_clearance_price": 2.5, "customs_clearance_price_currency": "CNY",
            "customs_clearance_hs_code": "0034", "customs_clearance_tax_rate": "0.1200",
            "customs_clearance_remark": "示例",
        },
    })


def test_edit_product_all_new_none_is_same_as_omission() -> None:
    baseline, explicit = _Boundary(), _Boundary()
    default = _call(baseline)
    passed = _call(
        explicit, unit_processing_fee=None, is_enabled=None, qc_standard=None,
        logistics_by_country=None, auxiliary_materials=None, additional_box_specs=None,
        spu=None, spu_attributes=None, custom_fields=None,
    )
    assert passed == default
    _exact_body(baseline, {})
    _exact_body(explicit, {})


def test_edit_product_explicit_empties_and_spu_unlink_remain_explicit() -> None:
    boundary = _Boundary()
    _call(
        boundary, sku_identifier="", product_images=[], qc_standard={}, logistics_by_country={},
        auxiliary_materials=[], additional_box_specs=[], custom_fields=[], supplier_quotes=[],
        customs_declaration={}, customs_clearance={}, spu="", spu_attributes=[],
    )
    _exact_body(boundary, {
        "sku_identifier": "", "picture_list": [], "new_qc_standard": {},
        "product_logistics_list": {}, "aux_relation_list": [], "spec_pack_list": [],
        "custom_fields": [], "supplier_quote": [], "declaration": {}, "clearance": {},
        "api_spu": "", "api_spu_attribute": [],
    })


@pytest.mark.parametrize("changes", [
    {"spu": " ", "spu_attributes": []},
    {"spu": " \t ", "spu_attributes": [{"attr_id": 2, "attr_value_id": 3}]},
    {"spu": "DEMO-SPU-01", "spu_attributes": [{"attr_id": 2}]},
    {"spu_attributes": {"attr_id": 2, "attr_value_id": 3}},
])
def test_edit_product_rejects_invalid_spu_field_values_before_request(changes: dict[str, object]) -> None:
    boundary = _Boundary()
    with pytest.raises(errors.InvalidParametersError):
        _call(boundary, **changes)
    assert boundary.calls == []


@pytest.mark.parametrize(("changes", "wire"), [
    ({"spu": "DEMO-SPU-01"}, {"api_spu": "DEMO-SPU-01"}),
    ({"spu": ""}, {"api_spu": ""}),
    ({"spu_attributes": []}, {"api_spu_attribute": []}),
    ({"spu_attributes": [{"attr_id": 2, "attr_value_id": 3}]},
     {"api_spu_attribute": [{"pa_id": 2, "pai_id": 3}]}),
    ({"spu": "DEMO-SPU-01", "spu_attributes": []}, {"api_spu": "DEMO-SPU-01", "api_spu_attribute": []}),
    ({"spu": "", "spu_attributes": [{"attr_id": 2, "attr_value_id": 3}]},
     {"api_spu": "", "api_spu_attribute": [{"pa_id": 2, "pai_id": 3}]}),
])
def test_edit_product_forwards_each_spu_field_independently(
    changes: dict[str, object], wire: dict[str, object],
) -> None:
    boundary = _Boundary()
    _call(boundary, **changes)
    _exact_body(boundary, wire)


def test_edit_product_existing_payload_remains_exact() -> None:
    boundary = _Boundary()
    _call(
        boundary, sku_identifier="", status=0, operator_ids=[], operator_edit_mode=0,
        category_id=0, category_name="", product_images={"image_url": "https://example.com/p.jpg", "is_primary": 1},
        purchase_price=12.25, product_width=1.5, box_unit_count=0,
        combo_items={"lsku": "DEMO-ITEM", "product_qty": 1}, calculate_combo_purchase_price=0,
        customs_declaration={"name_cn": "申报品名"}, customs_clearance={"material_cn": "纸"},
    )
    _exact_body(boundary, {
        "sku_identifier": "", "status": 0, "product_duty_uids": [], "is_append_product_duty": 0,
        "category_id": 0, "category": "", "picture_list": [{"pic_url": "https://example.com/p.jpg", "is_primary": 1}],
        "cg_price": 12.25, "cg_product_width": 1.5, "cg_box_pcs": 0,
        "group_list": [{"sku": "DEMO-ITEM", "quantity": 1}], "is_related": 0,
        "declaration": {"customs_export_name": "申报品名"}, "clearance": {"customs_clearance_material": "纸"},
    })


def test_edit_product_has_no_legacy_qc_spu_wrapper_or_wire_only_public_arguments() -> None:
    boundary = _Boundary()
    for name, value in {
        "legacy_qc_standard": {}, "new_qc_standard": {}, "api_spu": "DEMO-SPU-01", "api_spu_attribute": [],
        "spu_link": {"spu": "DEMO-SPU", "attributes": []}, "spu_attribute": [],
    }.items():
        with pytest.raises(TypeError, match=name):
            _call(boundary, **{name: value})
    assert boundary.calls == []

def test_edit_product_boxes_use_vendor_decimal_strings_without_reordering_rows() -> None:
    boundary = _Boundary()
    _call(boundary, additional_box_specs=[
        {"spec_name": "大箱", "box_unit_count": 0, "box_length": 0, "box_width": 15.2,
         "box_height": "10.000", "package_length": 1e-5, "package_width": 0.0,
         "package_height": 2, "box_weight": 3.2, "product_gross_weight": 4},
        {"spec_name": "小箱", "box_length": ""},
    ])
    _exact_body(boundary, {"spec_pack_list": [
        {"spec_title": "大箱", "cg_box_pcs": 0, "cg_box_length": "0", "cg_box_width": "15.2",
         "cg_box_height": "10.000", "cg_package_length": "0.00001", "cg_package_width": "0.0",
         "cg_package_height": "2", "cg_box_weight": "3.2", "cg_product_gross_weight": "4"},
        {"spec_title": "小箱", "cg_box_length": ""},
    ]})


def test_edit_product_nested_wire_sorted_before_transport() -> None:
    boundary = _Boundary()
    _call(
        boundary,
        logistics_by_country={"US": {"clearance_note": "z", "clearance_price": "1"},
                              "UK": {"clearance_price": 0}},
        additional_box_specs=[{"spec_name": "额外", "box_width": "2", "box_length": "1"}],
        qc_standard={"system_template_id": "1", "qc_method": 2,
                     "custom_template": {"items": [{"item_name": "外观", "sort": 0, "content": ["b", "a"]}]}},
        customs_clearance={"material_cn": "纸", "usage_cn": "包装"},
    )
    assert len(boundary.calls) == 1
    body = boundary.calls[0][2]

    def check_order(value: object) -> None:
        if isinstance(value, dict):
            assert list(value) == sorted(value)
            for child in value.values():
                check_order(child)
        elif isinstance(value, list):
            for child in value:
                check_order(child)

    check_order(body)
    assert body["new_qc_standard"]["custom_qc_template"]["template_item"][0]["qc_content"] == ["b", "a"]


def test_edit_product_spu_public_and_wire_inputs_are_equivalent() -> None:
    from lingxingapi.product.param import EditProduct

    public = {"spu": "DEMO-SPU", "spu_attributes": [
        {"attr_id": 8, "attr_value_id": 5}, {"attr_id": 2, "attr_value_id": 3},
    ]}
    wire = {
        "api_spu": "DEMO-SPU",
        "api_spu_attribute": [{"pa_id": 8, "pai_id": 5}, {"pa_id": 2, "pai_id": 3}],
    }
    from_public = EditProduct.model_validate(_IDENTITY | public)
    from_wire = EditProduct.model_validate(_IDENTITY | wire)
    assert from_public == from_wire
    assert from_public.model_dump_params() == _IDENTITY | wire
    assert from_wire.model_dump_params(by_alias=False) == {
        "lsku": _IDENTITY["sku"], "product_name": _IDENTITY["product_name"], **public,
    }


def test_edit_product_parameter_model_orders_wire_without_mutating_input() -> None:
    from copy import deepcopy

    from lingxingapi.product.param import EditProduct

    data = {
        "lsku": "DEMO-EDIT-01", "product_name": "示例商品",
        "spu": "DEMO-SPU",
        "spu_attributes": [
            {"attr_id": 8, "attr_value_id": 5}, {"attr_id": 2, "attr_value_id": 3},
        ],
        "logistics_by_country": {
            "US": {"clearance_note": "", "clearance_price": 0},
            "UK": {"clearance_currency_code": "GBP"},
        },
    }
    original = deepcopy(data)
    model = EditProduct.model_validate(data)
    assert data == original
    expected = {
        "api_spu": "DEMO-SPU",
        "api_spu_attribute": [{"pa_id": 8, "pai_id": 5}, {"pa_id": 2, "pai_id": 3}],
        "product_logistics_list": {
            "UK_clearance_price_currency": "GBP",
            "US_clearance_price": 0,
            "US_clearance_remark": "",
        },
        **_IDENTITY,
    }
    assert json.dumps(model.model_dump_params()) == json.dumps(dict(sorted(expected.items())))
    assert model.model_dump_params(by_alias=False)["logistics_by_country"] == data["logistics_by_country"]
    assert model.model_dump_params(
        include={"logistics_by_country": {"US": {"clearance_price"}}},
    ) == {"product_logistics_list": {"US_clearance_price": 0}}


def test_edit_product_signs_flattened_spu_and_logistics_before_http(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from lingxingapi import API
    from test_bearer_auth import assert_signed_send, capture_transport

    sends = capture_transport(monkeypatch, lambda sent: _SUCCESS)
    token = "synthetic-product-token"

    async def run() -> None:
        async with API("0" * 16, "synthetic-product-secret") as client:
            client._state.access_token = token
            await client.product.EditProduct(
                "DEMO-EDIT-01", "示例商品",
                spu="DEMO-SPU",
                spu_attributes=[
                    {"attr_id": 8, "attr_value_id": 5}, {"attr_id": 2, "attr_value_id": 3},
                ],
                logistics_by_country={
                    "US": {"clearance_note": "", "clearance_price": 0, "customs_import_hs_code": None},
                    "UK": {"clearance_currency_code": "GBP"},
                },
            )
            assert len(sends) == 1
            sent = sends[0]
            assert sent["method"] == "POST" and str(sent["url"]).endswith(EDIT_PRODUCT)
            assert_signed_send(client, sent, token)
            expected = {
                "api_spu": "DEMO-SPU",
                "api_spu_attribute": [{"pa_id": 8, "pai_id": 5}, {"pa_id": 2, "pai_id": 3}],
                "product_logistics_list": {
                    "UK_clearance_price_currency": "GBP",
                    "US_clearance_price": 0,
                    "US_clearance_remark": "",
                },
                **_IDENTITY,
            }
            assert json.dumps(sent["body"]) == json.dumps(
                dict(sorted(expected.items())),
            )

    asyncio.run(run())


@pytest.mark.parametrize(("identity", "wire_identity"), [
    ({"supplier_id": 7}, {"erp_supplier_id": 7}),
    ({"external_supplier_id": 8}, {"supplier_id": 8}),
    ({"supplier_id": 0}, {"erp_supplier_id": 0}),
    ({"supplier_id": 7, "external_supplier_id": 0}, {"erp_supplier_id": 7, "supplier_id": 0}),
])
def test_edit_product_quote_identifiers_are_alternatives(
    identity: dict[str, int], wire_identity: dict[str, int],
) -> None:
    boundary = _Boundary()
    _call(boundary, supplier_quotes={"is_primary": 1, "quotes": [], **identity})
    _exact_body(boundary, {"supplier_quote": [{"is_primary": 1, "quotes": [], **wire_identity}]})


@pytest.mark.parametrize("identity", [{}, {"supplier_id": None, "external_supplier_id": None}])
def test_edit_product_quote_leaves_missing_supplier_ids_to_lingxing(
    identity: dict[str, None],
) -> None:
    boundary = _Boundary()
    # Synthetic vendor rejection; this does not assert the live code or message.
    response = _SUCCESS | {
        "code": 1,
        "message": "离线模拟：缺少供应商标识",
        "error_details": ["离线模拟：报价行缺少供应商 ID"],
        "data": None,
    }
    boundary.raw = json.dumps(response, ensure_ascii=False).encode()
    with pytest.raises(errors.UnknownRequestError) as captured:
        _call(boundary, supplier_quotes={"is_primary": 1, "quotes": [], **identity})
    _exact_body(boundary, {"supplier_quote": [{"is_primary": 1, "quotes": []}]})
    message = str(captured.value)
    assert f"请求路径: {EDIT_PRODUCT}" in message
    assert "错误代码: 1" in message
    assert response["message"] in message
    assert response["error_details"][0] in message
    assert response["request_id"] in message


def test_public_write_names_forward_existing_wire_and_reject_old_keywords() -> None:
    from inspect import signature

    from lingxingapi.product import param

    boundary = _Boundary()
    _call(
        boundary, combo_items={"lsku": "COMBO-CHILD", "product_qty": 2}, calculate_combo_purchase_price=0,
        creator_id=10, developer_id=11, developer_name="示例开发人", purchase_lead_time=0, box_unit_count=0,
        declaration_name_cn="测试中文", declaration_name_en="TEST EN", operator_edit_mode=0,
        customs_declaration={
            "name_cn": "内部中文", "name_en": "INNER EN", "declared_unit": "", "declared_unit_price": 0,
        },
        customs_clearance={"material_cn": "", "usage_cn": "测试", "export_preference_status": 0, "weaving_method": 0},
    )
    _exact_body(boundary, {
        "group_list": [{"sku": "COMBO-CHILD", "quantity": 2}], "is_related": 0,
        "product_creator_uid": 10, "product_developer_uid": 11, "product_developer": "示例开发人",
        "cg_delivery": 0, "cg_box_pcs": 0, "bg_customs_export_name": "测试中文",
        "bg_customs_import_name": "TEST EN", "is_append_product_duty": 0,
        "declaration": {
            "customs_export_name": "内部中文", "customs_import_name": "INNER EN",
            "customs_declaration_unit": "", "customs_import_price": 0.0,
        },
        "clearance": {
            "customs_clearance_material": "", "customs_clearance_usage": "测试",
            "customs_clearance_preferential": 0, "weaving_mode": 0,
        },
    })
    old = (
        "bundle_items", "auto_bundle_purchase_price", "auto_combo_purchase_price",
        "product_creator_id", "product_developer_id",
        "product_developer_name", "purchase_delivery_time", "box_qty", "customs_export_name",
        "customs_import_name", "operator_update_mode",
    )
    assert not (set(old) & signature(ProductAPI.EditProduct).parameters.keys())
    assert not (set(old) & param.EditProduct.model_fields.keys())
    control = _Boundary()
    for key in old:
        with pytest.raises(TypeError):
            _call(control, **{key: None})
    assert control.calls == []
    assert param.EditProductComboItem.model_validate_params({"sku": "COMBO-CHILD", "quantity": 2}) == {
        "quantity": 2, "sku": "COMBO-CHILD",
    }
    assert "EditProductBundleItem" not in vars(param) and "EditProductQuotePriceTeir" not in vars(param)
    assert param.EditProductQuotePriceTier.model_validate_params({"moq": 2, "price_with_tax": 5.25}) == {
        "moq": 2, "price_with_tax": 5.25,
    }
    assert "operator_edit_mode" in signature(ProductAPI.EditBundleProduct).parameters
    assert "operator_update_mode" not in signature(ProductAPI.EditBundleProduct).parameters
