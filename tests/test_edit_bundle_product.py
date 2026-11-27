"""Offline public SDK and formal fixture checks for EditBundleProduct."""
from __future__ import annotations

import asyncio
import json
from collections.abc import Mapping
from hashlib import sha256
from pathlib import Path

import pytest
from pydantic import ValidationError

from edit_bundle_product_contract import (
    MIXED_RATIO_SCENARIO,
    RATIO_SUM_SCENARIO,
    SUCCESS_SCENARIO,
    validate_edit_bundle_product_request,
    validate_edit_bundle_product_response,
)
from lingxingapi import errors
from lingxingapi.base.api import BaseAPI
from lingxingapi.product.api import ProductAPI
from lingxingapi.product.param import EditBundleProduct
from lingxingapi.product.route import EDIT_BUNDLE_PRODUCT
from response_contract import ContractError, load_json_bytes

_FIXTURES: Path = Path(__file__).resolve().parent / "fixtures/product/edit_bundle_product"
_EXAMPLE: dict[str, object] = {
    "code": 0, "message": "success", "error_details": [],
    "request_id": "fixture-request", "response_time": "2001-05-07 05:14:42", "total": 0,
    "data": {"product_id": 870001, "sku": "BUNDLE-SKU001", "sku_identifier": ""},
}


class _Boundary:
    _code1_routes: tuple[str, ...] = ()

    def __init__(self, raw: object) -> None:
        self.raw: bytes = json.dumps(raw, ensure_ascii=False).encode()
        self.calls: list[tuple[str, str, Mapping[str, object]]] = []

    async def _request_with_sign(
        self, method: str, url: str, *, body: Mapping[str, object]
    ) -> dict[str, object]:
        self.calls.append((method, url, body))
        return BaseAPI._handle_response_data(self, url, self.raw, False)


def _sample_records() -> list[dict[str, object]]:
    manifest = load_json_bytes((_FIXTURES / "edit_bundle_product-manifest.json").read_bytes())
    assert (manifest["format"], manifest["endpoint"], manifest["source"]) == (
        "api-fixtures-v1", "product.EditBundleProduct", "local_raw"
    )
    records = manifest["samples"]
    assert len(records) == 45 == len({item["label"] for item in records})
    return records


@pytest.mark.parametrize("index", range(45))
def test_edit_bundle_product_accepted_fixture_sdk_boundary(index: int) -> None:
    record = _sample_records()[index]
    body = record["request"]
    assert record["http_status"] == 200
    assert Path(record["fixture"]).name == record["fixture"]
    evidence = (_FIXTURES / record["fixture"]).read_bytes()
    assert sha256(evidence).hexdigest() == record["sha256"]
    fixture = load_json_bytes(evidence)
    assert (fixture["source"], fixture["endpoint"]) == ("local_raw", "product.EditBundleProduct")
    raw = fixture["response"]
    assert raw["data"]["sku"] == body["sku"]
    expected = validate_edit_bundle_product_response(raw, scenario=record["scenario"])
    inputs = validate_edit_bundle_product_request(body)
    boundary = _Boundary(raw)
    if raw["code"] == 500:
        with pytest.raises(errors.InternalServerError) as exc:
            asyncio.run(ProductAPI.EditBundleProduct(boundary, **inputs))
        assert raw["error_details"] in str(exc.value) and "错误代码: 500" in str(exc.value)
        assert expected is None
    else:
        result = asyncio.run(ProductAPI.EditBundleProduct(boundary, **inputs))
        assert result == expected
    assert len(boundary.calls) == 1
    method, route, actual = boundary.calls[0]
    assert (method, route) == ("POST", EDIT_BUNDLE_PRODUCT)
    # Equality at the serialized JSON boundary distinguishes explicit zeros and numeric types.
    assert json.dumps(actual, sort_keys=True) == json.dumps(body, sort_keys=True)


def test_edit_bundle_product_accepted_fixture_case_distribution() -> None:
    records = _sample_records()
    cases = [item["scenario"] for item in records]
    assert cases.count(SUCCESS_SCENARIO) == 43
    assert cases.count(MIXED_RATIO_SCENARIO) == cases.count(RATIO_SUM_SCENARIO) == 1
    statuses = [item["request"]["status"] for item in records if "status" in item["request"]]
    assert sorted(statuses) == [0, 1, 2]  # 3 is accepted locally; not asserted as live coverage.


@pytest.mark.parametrize(("kwargs", "wire"), (
    ({}, {}),
    ({"status": None}, {}),
    ({"status": 0}, {"status": 0}),
    ({"status": 1}, {"status": 1}),
    ({"status": 2}, {"status": 2}),
    ({"status": 3}, {"status": 3}),
))
def test_edit_bundle_product_status_signed_wire(kwargs: dict[str, object], wire: dict[str, int]) -> None:
    boundary = _Boundary(_EXAMPLE)
    result = asyncio.run(ProductAPI.EditBundleProduct(boundary, "BUNDLE-SKU001", "示例捆绑产品01", **kwargs))
    assert result.data.bundle_id == 870001
    assert boundary.calls == [("POST", EDIT_BUNDLE_PRODUCT, {
        "sku": "BUNDLE-SKU001", "product_name": "示例捆绑产品01", **wire,
    })]


def test_edit_bundle_product_negative_status_never_sends() -> None:
    boundary = _Boundary(_EXAMPLE)
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(ProductAPI.EditBundleProduct(boundary, "BUNDLE-SKU001", "示例捆绑产品01", status=-1))
    assert not boundary.calls


def test_edit_bundle_product_doc_id_only_still_fails_required_fields() -> None:
    boundary = _Boundary(_EXAMPLE | {"data": {"product_id": 870001}})
    with pytest.raises(ValidationError) as exc:
        asyncio.run(ProductAPI.EditBundleProduct(boundary, "BUNDLE-SKU001", "示例捆绑产品01"))
    assert {(error["loc"], error["type"]) for error in exc.value.errors(include_input=False)} == {
        (("data", "sku"), "missing"), (("data", "sku_identifier"), "missing"),
    }
    assert len(boundary.calls) == 1


def test_edit_bundle_product_contract_preserves_empty_and_rejects_bad_shapes() -> None:
    body = {"sku": "BUNDLE-SKU001", "product_name": "示例捆绑产品01"}
    assert validate_edit_bundle_product_request(body | {
        "brand_id": 0, "brand": "", "group_list": [], "product_duty_uids": [],
    }) == {
        "bundle_sku": "BUNDLE-SKU001", "bundle_name": "示例捆绑产品01",
        "brand_id": 0, "brand_name": "", "items": [], "operator_ids": [],
    }
    for extra in ({"status": True}, {"status": None}, {"unknown": 0}, {"group_list": [{"sku": "ITEM"}]}):
        with pytest.raises(ContractError):
            validate_edit_bundle_product_request(body | extra)
    with pytest.raises(ContractError):
        validate_edit_bundle_product_response(_EXAMPLE | {"total": False}, scenario=SUCCESS_SCENARIO)
    with pytest.raises(ContractError):
        validate_edit_bundle_product_response(
            _EXAMPLE | {"data": {"product_id": 870001, "sku": "BUNDLE-SKU001"}}, scenario=SUCCESS_SCENARIO,
        )


@pytest.mark.parametrize(("kwargs", "wire"), (
    ({"creator_id": None, "developer_id": None, "developer_name": None}, {}),
    ({"creator_id": 0, "developer_id": 0, "developer_name": ""},
     {"product_creator_uid": 0, "product_developer_uid": 0, "product_developer": ""}),
    ({"creator_id": 101, "developer_id": 202, "developer_name": "示例开发人"},
     {"product_creator_uid": 101, "product_developer_uid": 202, "product_developer": "示例开发人"}),
))
def test_edit_bundle_product_personnel_renames_keep_wire(
    kwargs: dict[str, object], wire: dict[str, object],
) -> None:
    boundary = _Boundary(_EXAMPLE)
    name = "示例捆绑产品01"
    result = asyncio.run(ProductAPI.EditBundleProduct(boundary, "BUNDLE-SKU001", name, **kwargs))
    assert result.data.bundle_id == 870001
    body = {"sku": "BUNDLE-SKU001", "product_name": name, **wire}
    assert boundary.calls == [("POST", EDIT_BUNDLE_PRODUCT, body)]
    assert EditBundleProduct.model_validate_params(body) == body
    public = EditBundleProduct.model_validate(
        {"bundle_sku": "BUNDLE-SKU001", "bundle_name": name, **kwargs},
    ).model_dump(by_alias=False)
    assert {key: public[key] for key in kwargs} == kwargs


@pytest.mark.parametrize("old_key", ("product_creator_id", "product_developer_id", "product_developer_name"))
def test_edit_bundle_product_legacy_personnel_keyword_is_not_public(old_key: str) -> None:
    boundary = _Boundary(_EXAMPLE)
    with pytest.raises(TypeError, match=old_key):
        asyncio.run(ProductAPI.EditBundleProduct(boundary, "BUNDLE-SKU001", "示例捆绑产品01", **{old_key: 1}))
    assert not boundary.calls
    assert old_key not in EditBundleProduct.model_fields
