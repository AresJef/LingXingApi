"""Offline SDK, shape, and release-fixture checks for AuxiliaryMaterials."""

from __future__ import annotations

from support.collections import checked_request_bindings
from support.collections.auxiliary_materials import public_evidence

import asyncio
from collections.abc import Mapping
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest
from auxiliary_materials_contract import validate_auxiliary_materials_response
from edit_auxiliary_material_contract import (
    EXPECTED_CODES as _EDIT_CODES,
    LABELS as _EDIT_LABELS,
    SCENARIOS as _EDIT_SCENARIOS,
    validate_edit_auxiliary_material_request,
    validate_edit_auxiliary_material_response,
)
from lingxingapi import errors
from lingxingapi.product.api import ProductAPI
from lingxingapi.product.schema import AuxiliaryMaterials
from response_contract import ContractError, load_json_bytes

_ROUTE: str = "/erp/sc/routing/data/local_inventory/productAuxList"
_FIXTURES: Path = Path(__file__).resolve().parent / "fixtures/product/auxiliary_materials"


def _example() -> dict[str, object]:
    return {
        "code": 0, "message": "success", "error_details": [],
        "request_id": "example-request", "response_time": "2026-01-01 00:00:00", "total": 9,
        "data": [{
            "id": 1, "cid": 0, "sku": "AUX-01", "product_name": "示例辅料", "remark": "示例备注",
            "cg_price": "12.3000", "cg_product_length": "2.0000", "cg_product_width": "3.5000",
            "cg_product_height": "0.5000", "cg_product_net_weight": "5.0000",
            "product_creator_uid": 101, "product_creator_realname": "示例创建人",
            "product_duty_uids": [101, 102], "permission_user_info": ["示例创建人", "示例负责人"],
            "supplier_quote": [], "purchase_supplier_quote": [], "is_aux": 1,
            "aux_relation_product": [{
                "pid": 2, "sku": "SKU-02", "product_name": "示例主料", "quantity": 7,
                "sku_qty": 3, "aux_qty": 4,
            }],
        }],
    }


class SignedStub:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, Mapping[str, object]]] = []

    async def _request_with_sign(
        self, method: str, url: str, *, body: Mapping[str, object]
    ) -> dict[str, object]:
        self.calls.append((method, url, body))
        return _example()


@pytest.mark.parametrize(("arguments", "wire"), (
    ({}, {}),
    ({"offset": None, "length": None}, {}),
    ({"offset": None}, {}),
    ({"length": None}, {}),
    ({"offset": 0}, {"offset": 0}),
    ({"length": 0}, {"length": 0}),
    ({"offset": 0, "length": 0}, {"offset": 0, "length": 0}),
    ({"length": 1}, {"length": 1}),
    ({"length": 999}, {"length": 999}),
    ({"length": 1000}, {"length": 1000}),
    ({"length": 1001}, {"length": 1001}),
    ({"offset": 2, "length": 20}, {"offset": 2, "length": 20}),
    ({"offset": 2**63}, {"offset": 2**63}),
    ({"offset": " 002 ", "length": "020"}, {"offset": 2, "length": 20}),
    ({"offset": 2.0, "length": 20.0}, {"offset": 2, "length": 20}),
    ({"offset": False, "length": True}, {"offset": 0, "length": 1}),
))
def test_auxiliary_materials_signed_wire(arguments: dict[str, object], wire: dict[str, object]) -> None:
    stub = SignedStub()
    result = asyncio.run(ProductAPI.AuxiliaryMaterials(stub, **arguments))
    assert stub.calls == [("POST", _ROUTE, wire)]
    assert (result.response_count, result.total_count) == (1, 9)


@pytest.mark.parametrize("key", ["offset", "length"])
@pytest.mark.parametrize("invalid", [-1, 0.5, "", " ", "bad", [], {}])
def test_auxiliary_materials_invalid_parameter_never_sends(key: str, invalid: object) -> None:
    stub = SignedStub()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(ProductAPI.AuxiliaryMaterials(stub, **{key: invalid}))
    assert stub.calls == []


def test_auxiliary_materials_unexpected_argument_never_sends() -> None:
    stub = SignedStub()
    with pytest.raises(TypeError):
        asyncio.run(ProductAPI.AuxiliaryMaterials(stub, sku="AUX-01"))
    assert stub.calls == []


def test_auxiliary_materials_complete_observed_contract() -> None:
    original = _example()
    response = validate_auxiliary_materials_response(original)
    line = response.data[0]
    assert line.purchase_price == 12.3
    assert (line.aux_length, line.aux_width, line.aux_height, line.aux_net_weight) == (2.0, 3.5, 0.5, 5.0)
    assert line.creator_id == 101 and line.operator_ids == [101, 102]
    assert line.supplier_quotes == [] and line.aux_quote is None
    assert not hasattr(line, "is_auxiliary_material")
    item = line.associated_products[0]
    assert (item.sku_ratio_qty, item.aux_ratio_qty, item.aux_qty) == (3, 4, 7)
    assert original["data"][0]["is_aux"] == 1


@pytest.mark.parametrize(("branch", "key", "is_extra"), [
    ("root", "extra", True), ("root", "total", False),
    ("parent", "extra", True), ("parent", "is_aux", False),
    ("child", "extra", True), ("child", "aux_qty", False),
])
def test_auxiliary_materials_contract_rejects_unknown_or_missing(
    branch: str, key: str, is_extra: bool
) -> None:
    raw = _example()
    row = raw["data"][0]
    child = row["aux_relation_product"][0]
    target = {"root": raw, "parent": row, "child": child}[branch]
    if is_extra:
        target[key] = 1
    else:
        del target[key]
    with pytest.raises(ContractError):
        validate_auxiliary_materials_response(raw)


@pytest.mark.parametrize("can_view", [0, 1])
def test_auxiliary_materials_synthetic_quote_detail_and_record_list_are_independent(can_view: int) -> None:
    """Use a synthetic example of the documented object, not as live-coverage evidence."""
    raw = _example()
    row = raw["data"][0]
    current_quote = {
        "currency": "CNY", "currency_icon": "￥", "is_tax": 1, "tax_rate": "13.00",
        "step_prices": [{"moq": 2, "price": "5.00", "price_with_tax": "5.65"}],
    }
    row["supplier_quote"] = [{
        "product_id": 1, "supplier_id": 31, "supplier_name": "示例甲", "supplier_code": "EX",
        "level_text": "", "employees_text": "", "supplier_product_url": ["https://example.invalid/shared"],
        "remark": "", "is_primary": 0, "psq_id": 32, "cg_currency_icon": "￥",
        "cg_price": "3.00", "quote_remark": "", "quotes": [current_quote],
    }]
    row["purchase_supplier_quote"] = {
        "product_id": 1, "cg_price": "4.00", "has_cg_permission": can_view,
        "suppliers": {"31": {
            "supplier_id": 31, "supplier_name": "示例乙", "is_primary": 1,
            "supplier_product_url": ["https://example.invalid/quote"], "contact_person": "示例联系人",
            "contact_number": "01234", "province": "示例省", "city": "示例市", "address": "示例地址",
            "quotes": {"CNY": current_quote},
        }},
    }
    result = AuxiliaryMaterials.model_validate(raw).data[0]
    assert result.purchase_price == 12.3
    assert result.supplier_quotes[0].quote_id == 32 and result.supplier_quotes[0].quote_price == 3.0
    record = result.supplier_quotes[0]
    assert record.is_primary == 0
    assert record.product_urls == ["https://example.invalid/shared"]
    assert record.model_dump()["is_primary"] == 0
    assert record.model_dump()["product_urls"] == ["https://example.invalid/shared"]
    assert not {"is_primary_supplier", "supplier_product_urls"} & record.model_dump().keys()
    detail = result.aux_quote
    assert detail is not None and detail.purchase_price == 4.0
    assert type(detail.can_view_purchase_cost) is int and detail.can_view_purchase_cost == can_view
    assert detail.suppliers["31"].is_primary == 1
    assert detail.suppliers["31"].phone == "01234"
    price = detail.suppliers["31"].quotes["CNY"].price_tiers[0]
    assert (price.moq, price.price_excl_tax, price.price_with_tax) == (2, 5.0, 5.65)
    with pytest.raises(ContractError):
        validate_auxiliary_materials_response(raw)


def test_auxiliary_materials_formal_fixtures() -> None:
    """Verify integrity and shape from the public collection only, without private source access."""
    from sample_collection import validate_fixture_inventory

    ENDPOINT = "product.AuxiliaryMaterials"
    LABELS = ('first-two',
     'offset-one-two',
     'offset-two-two',
     'length-one-only',
     'omitted',
     'explicit-none')

    labels = ("first-two", "offset-one-two", "offset-two-two", "length-one-only", "omitted", "explicit-none")
    manifest_path = _FIXTURES / "auxiliary_materials-manifest.json"
    manifest = load_json_bytes(manifest_path.read_bytes())
    assert [entry["label"] for entry in manifest["samples"]] == list(labels)
    names = {f"auxiliary_materials-{label}.json" for label in labels}
    assert {p.name for p in _FIXTURES.glob("*.json")} == names | {manifest_path.name}
    by_label: dict[str, dict[str, object]] = {}
    counts: list[int] = []
    associated = 0
    for label, entry in zip(labels, manifest["samples"], strict=True):
        assert entry["fixture"] == f"auxiliary_materials-{label}.json"
        body = (_FIXTURES / entry["fixture"]).read_bytes()
        assert sha256(body).hexdigest() == entry["sha256"]
        wrapper = load_json_bytes(body)
        assert set(wrapper) == {"source", "endpoint", "response"}
        assert wrapper["source"] == "local_raw" and wrapper["endpoint"] == ENDPOINT
        raw = wrapper["response"]
        model = validate_auxiliary_materials_response(raw)
        assert model.total_count == 269
        counts.append(model.response_count)
        associated += sum(len(row.associated_products) for row in model.data)
        by_label[label] = raw
    assert counts == [2, 2, 2, 1, 269, 269] and associated == 7799
    validate_fixture_inventory(manifest, by_label, "auxiliary_materials")
    bodies = checked_request_bindings(manifest, by_label, "2879e8b885a9c97fe7be38e3c4d14ce9f324c026f148473eb2d95bbf9b9d3ec7")
    public_evidence(by_label, bodies)

    wrong = deepcopy(manifest)
    wrong["samples"][0]["fixture"] = "auxiliary_materials-unregistered.json"
    with pytest.raises(ContractError):
        validate_fixture_inventory(wrong, by_label, "auxiliary_materials")


def _preview(value: object) -> object:
    if isinstance(value, list):
        return [_preview(value[0])] if value else []
    if isinstance(value, dict):
        return {key: _preview(item) for key, item in value.items()}
    return value


def test_auxiliary_materials_public_docs_match_masked_fixture() -> None:
    import ast
    import inspect
    import textwrap

    from lingxingapi.product.schema import AuxiliaryMaterial, AuxiliaryMaterialAssociatedProduct

    first = load_json_bytes((_FIXTURES / "auxiliary_materials-first-two.json").read_bytes())
    expected = _preview(validate_auxiliary_materials_response(first["response"]).model_dump())
    docs = inspect.getdoc(ProductAPI.AuxiliaryMaterials)
    assert docs
    layout, call, shown = docs.split(".. code-block:: python")
    assert all(section in layout for section in ("Args:", "Returns:", "Examples:"))
    assert "offset=0" in call and "length=2" in call and "result.model_dump()" in call
    example = ast.literal_eval(textwrap.dedent(shown))
    assert example == expected
    assert (example["response_count"], example["total_count"]) == (2, 269)
    assert len(example["data"]) == 1
    row = example["data"][0]
    assert len(row["associated_products"]) == 1
    child = row["associated_products"][0]
    assert tuple(row) == tuple(AuxiliaryMaterial.model_fields)
    assert tuple(child) == tuple(AuxiliaryMaterialAssociatedProduct.model_fields)
    assert AuxiliaryMaterials.model_fields["data"].examples == [[row]]
    assert all(field.examples == [child[name]] for name, field in AuxiliaryMaterialAssociatedProduct.model_fields.items())
    supplements = {"operator_ids", "operator_names"}
    assert all(field.examples == [row[name]] for name, field in AuxiliaryMaterial.model_fields.items()
               if name not in supplements)
    observed = {name: AuxiliaryMaterial.model_fields[name].examples for name in supplements}
    if observed == {name: [row[name]] for name in supplements}:
        return
    full = load_json_bytes((_FIXTURES / "auxiliary_materials-omitted.json").read_bytes())
    pair = next(item for item in validate_auxiliary_materials_response(full["response"]).data
                if item.operator_ids and item.operator_names)
    assert observed == {name: [_preview(getattr(pair, name))] for name in supplements}


class EditAuxiliarySignedStub(SignedStub):
    async def _request_with_sign(
        self, method: str, url: str, *, body: Mapping[str, object]
    ) -> dict[str, object]:
        self.calls.append((method, url, body))
        return {"code": 0, "data": {"product_id": "123", "sku": "AUX-DEMO", "sku_identifier": ""}}


@pytest.mark.parametrize(("kwargs", "expected"), (
    ({}, {}),
    ({"operator_ids": None}, {}),
    ({"operator_ids": []}, {"product_duty_uids": []}),
    ({"operator_ids": 101}, {"product_duty_uids": [101]}),
    ({"operator_ids": [102, 101, 102]}, {"product_duty_uids": [102, 101, 102]}),
    ({"operator_ids": list(range(1, 51))}, {"product_duty_uids": list(range(1, 51))}),
))
def test_edit_auxiliary_operator_ids_signed_wire(kwargs: dict[str, object], expected: dict[str, object]) -> None:
    stub = EditAuxiliarySignedStub()
    result = asyncio.run(ProductAPI.EditAuxiliaryMaterial(stub, "AUX-DEMO", "示例辅料", **kwargs))
    assert stub.calls == [("POST", "/erp/sc/routing/storage/product/setAux",
                           {"sku": "AUX-DEMO", "product_name": "示例辅料", **expected})]
    assert result.data.model_dump() == {"aux_id": 123, "aux_sku": "AUX-DEMO", "sku_identifier": ""}


@pytest.mark.parametrize("invalid", [-1, [-1], ["101"], [None], 1.5, {}, ""])
def test_edit_auxiliary_invalid_operator_ids_never_send(invalid: object) -> None:
    stub = EditAuxiliarySignedStub()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(ProductAPI.EditAuxiliaryMaterial(stub, "AUX-DEMO", "示例辅料", operator_ids=invalid))
    assert not stub.calls


@pytest.mark.parametrize(("option", "wire"), (
    ({}, {}),
    ({"external_supplier_id": None}, {}),
    ({"external_supplier_id": 0}, {"supplier_id": 0}),
    ({"external_supplier_id": 901}, {"supplier_id": 901}),
))
def test_edit_auxiliary_separate_erp_and_external_supplier_ids(option: dict[str, object], wire: dict[str, object]) -> None:
    from lingxingapi.product.param import EditProductSupplierQuote

    quote = {"supplier_id": 801, "is_primary": 1, "quotes": [], **option}
    stub = EditAuxiliarySignedStub()
    asyncio.run(ProductAPI.EditAuxiliaryMaterial(stub, "AUX-DEMO", "示例辅料", supplier_quotes=quote, operator_ids=[]))
    assert stub.calls == [("POST", "/erp/sc/routing/storage/product/setAux", {
        "sku": "AUX-DEMO", "product_name": "示例辅料", "product_duty_uids": [],
        "supplier_quote": [{"erp_supplier_id": 801, "is_primary": 1, "quotes": [], **wire}],
    })]
    assert EditProductSupplierQuote.model_validate_params(quote) == {
        "erp_supplier_id": 801, "is_primary": 1, "quotes": [],
    }


def test_edit_auxiliary_external_supplier_does_not_replace_required_erp_id() -> None:
    stub = EditAuxiliarySignedStub()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(ProductAPI.EditAuxiliaryMaterial(stub, "AUX-DEMO", "示例辅料", supplier_quotes={
            "external_supplier_id": 901, "is_primary": 1, "quotes": [],
        }))
    assert not stub.calls



@pytest.mark.parametrize("label", _EDIT_LABELS)
def test_edit_auxiliary_material_accepted_fixture_sdk_boundary(label: str) -> None:
    import json

    from lingxingapi.base.api import BaseAPI
    from lingxingapi.product.route import EDIT_AUXILIARY_MATERIAL

    directory = _FIXTURES.with_name("edit_auxiliary_material")
    manifest = load_json_bytes((directory / "edit_auxiliary_material-manifest.json").read_bytes())
    assert tuple(item["label"] for item in manifest["samples"]) == _EDIT_LABELS
    item = next(record for record in manifest["samples"] if record["label"] == label)
    assert item["scenario"] == _EDIT_SCENARIOS[label] and item["http_status"] == 200
    body = item["request"]
    evidence = (directory / item["fixture"]).read_bytes()
    assert sha256(evidence).hexdigest() == item["sha256"]
    fixture = load_json_bytes(evidence)
    assert fixture["source"] == "local_raw" and fixture["endpoint"] == "product.EditAuxiliaryMaterial"
    raw = fixture["response"]
    assert raw["data"]["sku"] == body["sku"]
    expected = validate_edit_auxiliary_material_response(raw, scenario=_EDIT_SCENARIOS[label])

    class Boundary:
        def __init__(self) -> None:
            self.calls: list[tuple[str, str, Mapping[str, object]]] = []

        async def _request_with_sign(
            self, method: str, url: str, *, body: Mapping[str, object]
        ) -> dict[str, object]:
            self.calls.append((method, url, body))
            return BaseAPI._handle_response_data(self, url, json.dumps(raw, ensure_ascii=False).encode(), False)

    boundary = Boundary()
    inputs = validate_edit_auxiliary_material_request(body, label=label)
    if _EDIT_CODES[label]:
        with pytest.raises(errors.InternalServerError) as exc:
            asyncio.run(ProductAPI.EditAuxiliaryMaterial(boundary, **inputs))
        assert raw["error_details"] in str(exc.value) and "错误代码: 500" in str(exc.value)
        assert expected is None
    else:
        result = asyncio.run(ProductAPI.EditAuxiliaryMaterial(boundary, **inputs))
        assert result == expected
    assert len(boundary.calls) == 1
    method, route, actual = boundary.calls[0]
    assert (method, route) == ("POST", EDIT_AUXILIARY_MATERIAL)
    # JSON encoding distinguishes original integral defaults from emitted floating-point prices.
    assert json.dumps(actual, sort_keys=True) == json.dumps(body, sort_keys=True)


def test_edit_auxiliary_material_dedicated_contract_rejects_envelope_and_wire_drift() -> None:
    response = {
        "code": 0, "message": "success", "error_details": [],
        "request_id": "fixture", "response_time": "2001-05-07 05:14:42", "total": 0,
        "data": {"product_id": "870003", "sku": "AUX-EDIT-C", "sku_identifier": ""},
    }
    scenario = _EDIT_SCENARIOS["C-minimal-same-name"]
    assert validate_edit_auxiliary_material_response(response, scenario=scenario).data.aux_id == 870003
    bad_rows = ({"product_id": "870003", "sku": "AUX-EDIT-C"},
                response["data"] | {"extra": 0}, response["data"] | {"product_id": 870003})
    for row in bad_rows:
        with pytest.raises(ContractError):
            validate_edit_auxiliary_material_response(response | {"data": row}, scenario=scenario)
    with pytest.raises(ContractError):
        validate_edit_auxiliary_material_response(response | {"total": False}, scenario=scenario)
    minimal = {"sku": "AUX-EDIT-C", "product_name": "示例辅料01"}
    assert validate_edit_auxiliary_material_request(minimal, label="C-minimal-same-name") == {
        "aux_sku": "AUX-EDIT-C", "aux_name": "示例辅料01",
    }
    with pytest.raises(ContractError):
        validate_edit_auxiliary_material_request(minimal | {"remark": None}, label="C-minimal-same-name")
