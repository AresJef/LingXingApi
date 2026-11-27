"""Offline strict-response regressions for EditProduct."""
from __future__ import annotations

import pytest

from edit_product_contract import SUCCESS_SCENARIO, validate_edit_product_response
from lingxingapi.product.schema import EditProductResult
from response_contract import ContractError


def _raw(product_id: object = 840001, sku_identifier: object = "") -> dict[str, object]:
    return {
        "code": 0,
        "message": "success",
        "error_details": [],
        "request_id": "DEMO-REQUEST",
        "response_time": "2001-05-07 05:14:42",
        "data": {"product_id": product_id, "sku": "DEMO-EDIT-01", "sku_identifier": sku_identifier},
        "total": 0,
    }


@pytest.mark.parametrize(("product_id", "sku_identifier"), [(840001, ""), ("840001", "DEMO-IDENTIFIER")])
def test_edit_product_success_contract_parses_exact_sdk_output(
    product_id: int | str, sku_identifier: str,
) -> None:
    result = validate_edit_product_response(_raw(product_id, sku_identifier), scenario=SUCCESS_SCENARIO)
    assert isinstance(result, EditProductResult)
    assert result.model_dump() == {
        "code": 0, "message": "success", "errors": [], "request_id": "DEMO-REQUEST",
        "response_time": "2001-05-07 05:14:42",
        "data": {"lsku_id": 840001, "lsku": "DEMO-EDIT-01", "sku_identifier": sku_identifier},
    }
    assert type(result.data.lsku_id) is int


@pytest.mark.parametrize(("key", "value"), [
    ("code", False), ("code", "0"), ("code", 500), ("message", "ok"), ("error_details", None),
    ("error_details", ["DEMO-SENSITIVE-DIAGNOSTIC"]), ("request_id", " "), ("response_time", 0),
    ("total", False), ("total", "0"), ("total", 1), ("data", []), ("unknown", 0),
])
def test_edit_product_success_contract_rejects_root_drift(key: str, value: object) -> None:
    with pytest.raises(ContractError) as caught:
        validate_edit_product_response(_raw() | {key: value})
    assert caught.value.status == "difference"
    assert "DEMO-SENSITIVE-DIAGNOSTIC" not in str(caught.value)


@pytest.mark.parametrize(("key", "value"), [
    ("product_id", 0), ("product_id", -1), ("product_id", False), ("product_id", 840001.0),
    ("product_id", "+840001"), ("product_id", "８４０００１"), ("sku", 1), ("sku", ""),
    ("sku_identifier", None), ("sku_identifier", 1), ("unknown", 0),
])
def test_edit_product_success_contract_rejects_data_drift(key: str, value: object) -> None:
    body = {"product_id": 840001, "sku": "DEMO-EDIT-01", "sku_identifier": "", key: value}
    with pytest.raises(ContractError):
        validate_edit_product_response(_raw() | {"data": body})


def test_edit_product_success_contract_rejects_missing_root_or_data_fields() -> None:
    root = _raw()
    del root["total"]
    with pytest.raises(ContractError):
        validate_edit_product_response(root)
    with pytest.raises(ContractError):
        validate_edit_product_response(_raw() | {"data": {"product_id": 840001, "sku": "DEMO-EDIT-01"}})


def test_edit_product_success_contract_does_not_accept_unknown_scenarios() -> None:
    with pytest.raises(ContractError) as caught:
        validate_edit_product_response(_raw(), scenario="EditProduct[other]")
    assert caught.value.status == "input_error"


def test_edit_product_published_fixtures_response_only() -> None:
    from hashlib import sha256
    from pathlib import Path

    from response_contract import load_json_bytes

    folder = Path(__file__).parent / "fixtures/product/edit_product"
    manifest = load_json_bytes((folder / "edit_product-manifest.json").read_bytes())
    assert len(manifest["samples"]) == 68
    assert {p.name for p in folder.glob("*.json")} == {"edit_product-manifest.json", *(row["fixture"] for row in manifest["samples"])}
    raws = {}
    for row in manifest["samples"]:
        assert Path(row["fixture"]).name == row["fixture"] and row["request"] == {}
        content = (folder / row["fixture"]).read_bytes()
        assert sha256(content).hexdigest() == row["sha256"]
        fixture = load_json_bytes(content)
        assert set(fixture) == {"source", "endpoint", "response"}
        assert (fixture["source"], fixture["endpoint"]) == ("local_raw", "product.EditProduct")
        validate_edit_product_response(fixture["response"])
        raws[row["label"]] = fixture["response"]
    from sample_collection import validate_fixture_inventory
    validate_fixture_inventory(manifest, raws, "edit_product")
    assert {type(row["data"]["product_id"]) for row in raws.values()} == {int, str}
    assert sum(bool(row["data"]["sku_identifier"]) for row in raws.values()) == 1


@pytest.mark.parametrize(("raw", "expected_error"), (
    ({"code": "2001006", "msg": "api sign not correct", "data": None}, "InvalidSignatureError"),
    ({"code": 500, "message": "内部错误", "error_details": "操作未通过校验 [请求码:ABCDEF]", "data": []}, "InternalServerError"),
))
def test_edit_product_unchanged_error_dispatch(raw: dict[str, object], expected_error: str) -> None:
    import json

    from lingxingapi import errors
    from lingxingapi.base.api import BaseAPI
    from lingxingapi.product.route import EDIT_PRODUCT

    class Boundary:
        _code1_routes: tuple[str, ...] = ()

    with pytest.raises(getattr(errors, expected_error)):
        BaseAPI._handle_response_data(Boundary(), EDIT_PRODUCT, json.dumps(raw, ensure_ascii=False).encode(), False)
