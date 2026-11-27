"""Offline SDK/public request and independent response gates for EditSpuProduct."""
from __future__ import annotations

import asyncio
import json
from collections.abc import Mapping
from copy import deepcopy

import pytest

from edit_spu_product_contract import validate_edit_spu_product_response
from lingxingapi import errors
from lingxingapi.base.api import BaseAPI
from lingxingapi.product.api import ProductAPI
from lingxingapi.product.param import EditSpuProductItem
from lingxingapi.product.route import EDIT_SPU_PRODUCT
from lingxingapi.product.schema import EditSpuProductResult
from response_contract import ContractError


_RAW: dict[str, object] = {
    "code": 0,
    "message": "success",
    "error_details": [],
    "request_id": "offline",
    "response_time": "2001-05-07 05:14:42",
    "total": 0,
    "data": {"ps_id": 87001, "sku_list": [{"product_id": 870001, "sku": "DEMO-SKU"}]},
}
_ITEMS: dict[str, object] = {
    "lsku": "DEMO-SKU",
    "product_name": "示例子品",
    "spu_attributes": {"attr_id": 10, "attr_value_id": 11},
    "images": {"image_url": "https://example.invalid/demo.jpg", "is_primary": 1},
}
_OLD_BODY: dict[str, object] = {
    "spu": "DEMO-SPU",
    "spu_name": "示例款",
    "sku_list": [{
        "sku": "DEMO-SKU",
        "product_name": "示例子品",
        "attribute": [{"pa_id": 10, "pai_id": 11}],
        "picture_list": [{"pic_url": "https://example.invalid/demo.jpg", "is_primary": 1}],
    }],
}


def test_edit_spu_child_field_order_keeps_request_alias_sorting() -> None:
    model = EditSpuProductItem.model_validate(_ITEMS)
    assert tuple(EditSpuProductItem.model_fields) == ("lsku", "product_name", "spu_attributes", "images")
    wire = model.model_dump_params()
    assert tuple(wire) == ("attribute", "picture_list", "product_name", "sku")
    assert wire == _OLD_BODY["sku_list"][0]


class _Boundary:
    _code1_routes: tuple[str, ...] = ()

    def __init__(self) -> None:
        self.calls: list[tuple[str, str, Mapping[str, object]]] = []
        self.raw: bytes = json.dumps(_RAW).encode()

    async def _request_with_sign(
        self, method: str, url: str, *, body: Mapping[str, object],
    ) -> dict[str, object]:
        self.calls.append((method, url, body))
        return BaseAPI._handle_response_data(self, url, self.raw, False)


def _call(boundary: _Boundary, **kwargs: object) -> EditSpuProductResult:
    return asyncio.run(ProductAPI.EditSpuProduct(boundary, "DEMO-SPU", "示例款", _ITEMS, **kwargs))


def _sorted_deep(value: object) -> None:
    if isinstance(value, Mapping):
        assert list(value) == sorted(value)
        for item in value.values():
            _sorted_deep(item)
    elif isinstance(value, list):
        for item in value:
            _sorted_deep(item)


def _exact_wire(boundary: _Boundary, changes: dict[str, object]) -> None:
    assert len(boundary.calls) == 1
    method, path, body = boundary.calls[0]
    assert (method, path) == ("POST", EDIT_SPU_PRODUCT)
    assert json.dumps(body, sort_keys=True) == json.dumps(_OLD_BODY | changes, sort_keys=True)
    _sorted_deep(body)


def test_existing_public_call_keeps_wire_and_result() -> None:
    boundary = _Boundary()
    result = _call(boundary)
    _exact_wire(boundary, {})
    assert result.model_dump() == validate_edit_spu_product_response(_RAW).model_dump()


def test_new_groups_send_all_official_wire_leaves_without_skc_read_flag() -> None:
    boundary = _Boundary()
    result = _call(
        boundary,
        auxiliary_materials=[{"aux_sku": "DEMO-AUX", "sku_ratio_qty": 2, "aux_ratio_qty": "3.00"}],
        attr_skcs=[{"attr_id": 10, "skc": ""}, {"attr_id": 20, "skc": "DEMO-SKC"}],
        customs_info={
            "base_info": {"customs_export_hs_code": "0012"},
            "logistics_by_country": {
                "US": {
                    "purchase_transport_costs": "1.2300", "purchase_transport_currency_code": "USD",
                    "clearance_price": 0, "clearance_currency_code": "USD",
                    "customs_import_hs_code": "001234", "customs_import_tax_rate": 0.25,
                },
                "CA": {"clearance_currency_code": ""},
            },
        },
        operator_ids=[2, 1],
    )
    _exact_wire(boundary, {
        "product_duty_uids": [2, 1],
        "logistics": {
            "base": {"bg_export_hs_code": "0012"},
            "fee": {
                "CA_clearance_price_currency": "", "US_clearance_price_currency": "USD",
                "US_clearance_price": 0, "US_bg_tax_rate": 0.25, "US_bg_import_hs_code": "001234",
                "US_cg_transport_costs": "1.2300", "US_currency": "USD",
            },
        },
        "aux_relation_list": [{"aux_sku": "DEMO-AUX", "sku_qty": "2", "aux_qty": "3.00"}],
        "attribute_skc_list": [{"pa_id": 10, "skc": ""}, {"pa_id": 20, "skc": "DEMO-SKC"}],
    })
    assert result.data.spu_id == 87001


def test_spu_all_new_none_is_omitted_but_explicit_empty_and_zero_survive() -> None:
    boundary = _Boundary()
    _call(boundary, customs_info=None, auxiliary_materials=None, attr_skcs=None, operator_ids=None)
    _exact_wire(boundary, {})
    boundary = _Boundary()
    _call(boundary, customs_info={"logistics_by_country": None})
    _exact_wire(boundary, {"logistics": {}})
    boundary = _Boundary()
    _call(boundary, auxiliary_materials=[], attr_skcs=[], customs_info={"logistics_by_country": {}},
          operator_ids=[], status=0, apply_to_new_skus=0)
    _exact_wire(boundary, {
        "aux_relation_list": [], "attribute_skc_list": [], "logistics": {"fee": {}},
        "product_duty_uids": [], "status": 0, "use_spu_template": 0,
    })


@pytest.mark.parametrize("kwargs", [
    {"auxiliary_materials": [{"aux_sku": "DEMO", "sku_ratio_qty": 1}]},
    {"auxiliary_materials": [{"aux_sku": "", "sku_ratio_qty": 1, "aux_ratio_qty": 2}]},
    {"attr_skcs": [{"skc": "X"}]},
    {"attr_skcs": [{"attr_id": 10, "skc": None}]},
    {"customs_info": {"logistics_by_country": {"US": {"clearance_price": []}}}},
])
def test_extra_spu_parameters_reject_before_transport(kwargs: dict[str, object]) -> None:
    boundary = _Boundary()
    with pytest.raises(errors.InvalidParametersError):
        _call(boundary, **kwargs)
    assert boundary.calls == []


@pytest.mark.parametrize(("key", "replacement"), [
    ("code", False), ("message", "n/a"), ("error_details", None),
    ("request_id", ""), ("response_time", ""), ("total", "0"), ("data", []),
    ("data", {"ps_id": "87001", "sku_list": []}),
    ("data", {"ps_id": 87001, "sku_list": []}),
    ("data", {"ps_id": 87001, "sku_list": [{"product_id": "870001", "sku": "DEMO-SKU"}]}),
    ("data", {"ps_id": 87001, "sku_list": [{"product_id": 870001, "sku": "DEMO-SKU", "unknown": True}]}),
    ("data", {"ps_id": 87001, "sku_list": [{"product_id": 870001, "sku": "DEMO-SKU"}] * 2}),
    ("unknown", True),
])
def test_spu_success_contract_rejects_wire_drift(key: str, replacement: object) -> None:
    with pytest.raises(ContractError):
        validate_edit_spu_product_response(deepcopy(_RAW) | {key: replacement})


def test_spu_parameter_model_orders_nested_wire_without_reordering_rows() -> None:
    from lingxingapi.product.param import EditSpuProduct

    payload = EditSpuProduct.model_validate({
        "spu": "DEMO-SPU", "spu_name": "示例款",
        "items": [_ITEMS, _ITEMS | {"lsku": "ANOTHER"}],
        "auxiliary_materials": [
            {"aux_sku": "DEMO-Z", "aux_ratio_qty": 3, "sku_ratio_qty": 2},
            {"aux_sku": "DEMO-A", "aux_ratio_qty": 4, "sku_ratio_qty": 1},
        ],
        "customs_info": {"logistics_by_country": {"US": {"clearance_price": 0,
                                                             "clearance_currency_code": "USD"}}},
    }).model_dump_params()
    _sorted_deep(payload)
    assert payload["sku_list"] == _OLD_BODY["sku_list"] + [_OLD_BODY["sku_list"][0] | {"sku": "ANOTHER"}]
    assert payload["aux_relation_list"] == [
        {"aux_sku": "DEMO-Z", "aux_qty": "3", "sku_qty": "2"},
        {"aux_sku": "DEMO-A", "aux_qty": "4", "sku_qty": "1"},
    ]
    assert payload["logistics"] == {"fee": {"US_clearance_price": 0, "US_clearance_price_currency": "USD"}}


def test_spu_endpoint_signs_exact_sorted_body_and_uses_only_bearer(monkeypatch: pytest.MonkeyPatch) -> None:
    """Intercept the HTTP session only, retaining actual request signing."""
    from lingxingapi import API
    from test_bearer_auth import assert_signed_send, capture_transport

    sends = capture_transport(monkeypatch, lambda sent: _RAW)
    token = "synthetic-spu-token"

    async def run() -> None:
        async with API("0" * 16, "synthetic-spu-secret") as client:
            client._state.access_token = token
            result = await client.product.EditSpuProduct(
                "DEMO-SPU", "示例款", _ITEMS,
                attr_skcs=[{"attr_id": 10, "skc": "DEMO-SKC"}],
                customs_info={"logistics_by_country": {"US": {"clearance_price": 0, "clearance_currency_code": "USD"}}},
                auxiliary_materials=[{"aux_sku": "DEMO-AUX", "sku_ratio_qty": "2", "aux_ratio_qty": "3"}],
            )
            assert result.data.spu_id == 87001
            assert len(sends) == 1
            sent = sends[0]
            assert sent["method"] == "POST" and str(sent["url"]).endswith(EDIT_SPU_PRODUCT)
            assert_signed_send(client, sent, token)
            _sorted_deep(sent["body"])
            assert sent["body"] == _OLD_BODY | {
                "attribute_skc_list": [{"pa_id": 10, "skc": "DEMO-SKC"}],
                "logistics": {"fee": {"US_clearance_price": 0, "US_clearance_price_currency": "USD"}},
                "aux_relation_list": [{"aux_sku": "DEMO-AUX", "sku_qty": "2", "aux_qty": "3"}],
            }

    asyncio.run(run())


def test_frozen_spu_fixtures_are_response_only_and_keep_parent_child_identities() -> None:
    from hashlib import sha256
    from pathlib import Path

    from response_contract import load_json_bytes

    folder = Path(__file__).parent / "fixtures/product/edit_spu_product"
    manifest = load_json_bytes((folder / "edit_spu_product-manifest.json").read_bytes())
    assert len(manifest["samples"]) == 20
    assert {p.name for p in folder.glob("*.json")} == {
        "edit_spu_product-manifest.json", *(record["fixture"] for record in manifest["samples"]),
    }
    raws = {}
    parent_ids = set()
    children_by_id = {}
    for record in manifest["samples"]:
        assert Path(record["fixture"]).name == record["fixture"] and record["request"] == {}
        body = (folder / record["fixture"]).read_bytes()
        assert sha256(body).hexdigest() == record["sha256"]
        fixture = load_json_bytes(body)
        assert set(fixture) == {"source", "endpoint", "response"}
        assert (fixture["source"], fixture["endpoint"]) == ("local_raw", "product.EditSpuProduct")
        raws[record["label"]] = fixture["response"]
        model = validate_edit_spu_product_response(fixture["response"]).data
        parent_ids.add(model.spu_id)
        for row in model.items:
            assert children_by_id.setdefault(row.lsku_id, row.lsku) == row.lsku
    from sample_collection import validate_fixture_inventory
    validate_fixture_inventory(manifest, raws, "edit_spu_product")
    assert parent_ids == {870001, 870002}
    assert children_by_id == {870100 + i: f"DEMO-SPU-SKU-{i:02d}" for i in range(1, 5)}


def test_spu_write_uses_renamed_people_purchase_and_customs_fields() -> None:
    from inspect import signature

    from lingxingapi.product import param

    boundary = _Boundary()
    _call(
        boundary, creator_id=0, developer_id=12, purchase_info={"purchase_lead_time": 0, "box_unit_count": 0},
        customs_info={
            "declaration": {"name_cn": "中文", "name_en": "EN", "declared_unit": "", "declared_unit_price": 0},
            "clearance": {"material_cn": "", "usage_cn": "用途", "export_preference_status": 0, "weaving_method": 0},
        },
    )
    _exact_wire(boundary, {
        "create_uid": 0, "developer_uid": 12, "purchase_info": {"cg_delivery": 0, "cg_box_pcs": 0},
        "logistics": {
            "declaration": {"customs_export_name": "中文", "customs_import_name": "EN",
                            "customs_declaration_unit": "", "customs_import_price": 0.0},
            "clearance": {"customs_clearance_material": "", "customs_clearance_usage": "用途",
                          "customs_clearance_preferential": 0, "weaving_mode": 0},
        },
    })
    assert not {"product_creator_id", "product_developer_id"} & signature(ProductAPI.EditSpuProduct).parameters.keys()
    assert not {"purchase_delivery_time", "box_qty"} & param.EditSpuProductPurchaseInfo.model_fields.keys()
    assert not {"export_name", "import_name", "unit", "import_price"} & param.EditCustomsDeclaration.model_fields.keys()
    assert not {"material", "usage", "preferential", "fabric_type"} & param.EditCustomsClearance.model_fields.keys()


def test_spu_special_attribute_ids_are_write_only_names() -> None:
    from lingxingapi.product.param import EditSpuProductCustomsBaseInfo
    from lingxingapi.product.schema import SpuProductCustomsBaseInfo

    boundary = _Boundary()
    _call(boundary, customs_info={"base_info": {"special_attr_ids": [1, 2, 3]}})
    _exact_wire(boundary, {"logistics": {"base": {"special_attr": [1, 2, 3]}}})
    assert "special_attrs" not in EditSpuProductCustomsBaseInfo.model_fields
    assert EditSpuProductCustomsBaseInfo(special_attr=[1, 2]).model_dump_params() == {"special_attr": [1, 2]}
    assert EditSpuProductCustomsBaseInfo(special_attr_ids=None).model_dump_params() == {}
    assert EditSpuProductCustomsBaseInfo(special_attr_ids=[]).model_dump_params() == {"special_attr": []}
    response = SpuProductCustomsBaseInfo.model_validate({
        "special_attr": [{"id": 1, "value": "含电"}],
        "bg_export_hs_code": "0012",
    })
    assert response.model_dump() == {
        "special_attrs": [{"special_attr_id": 1, "special_attr_value": "含电"}],
        "customs_export_hs_code": "0012",
    }
