"""Offline public SDK HTTP boundary tests for enable / disable product writes."""
from __future__ import annotations

import asyncio

import pytest

from lingxingapi import API, errors
from lingxingapi.base.schema import ResponseResult
from lingxingapi.product.param import EnableDisableProducts
from lingxingapi.product.route import ENABLE_DISABLE_PRODUCTS
from test_bearer_auth import assert_signed_send, capture_transport

_TOKEN: str = "synthetic-product-operate-token"
_RAW: dict[str, object] = {
    "code": 0, "message": "success", "error_details": [],
    "request_id": "synthetic-request", "response_time": "2001-05-07 05:14:42",
    "total": 0, "data": None,
}
_METHODS: tuple[tuple[str, str], ...] = (
    ("EnableProducts", "Enable"), ("DisableProducts", "Disable"),
)


def _invoke(method: str, ids: tuple[object, ...]) -> ResponseResult:
    async def run() -> ResponseResult:
        async with API("0" * 16, "synthetic-only-secret") as client:
            client._state.access_token = _TOKEN
            call = getattr(client.product, method)
            return await call(*ids)

    return asyncio.run(run())


@pytest.mark.parametrize(("method", "operation"), _METHODS)
@pytest.mark.parametrize("ids", [(870001,), (870002, 870001), (870002, 0, 870001, 870002)])
def test_product_operate_public_body_signing_and_result(
    monkeypatch: pytest.MonkeyPatch, method: str, operation: str, ids: tuple[int, ...],
) -> None:
    fixed = _RAW | {"total": len(ids)}
    sends = capture_transport(monkeypatch, lambda sent: fixed)

    async def run() -> None:
        async with API("0" * 16, "synthetic-only-secret") as client:
            client._state.access_token = _TOKEN
            result = await getattr(client.product, method)(*ids)
            assert type(result) is ResponseResult
            assert result.model_dump() == {
                "code": 0, "message": "success", "errors": [],
                "request_id": _RAW["request_id"], "response_time": _RAW["response_time"], "data": None,
            }
            assert len(sends) == 1
            sent = sends[0]
            assert sent["method"] == "POST" and str(sent["url"]).endswith(ENABLE_DISABLE_PRODUCTS)
            assert_signed_send(client, sent, _TOKEN)
            content = sent["body"]
            assert content == {"batch_status": operation, "product_ids": list(ids)}
            assert all(type(a) is type(b) for a, b in zip(content["product_ids"], ids, strict=True))

    asyncio.run(run())


@pytest.mark.parametrize(("method", "operation"), _METHODS)
@pytest.mark.parametrize("ids", [(), (True,), (870002, 0, False, 870002), (-1,), ("10",), (10.0,), (0, -1), (None,), ([10, 11],)])
def test_bad_public_id_is_rejected_before_request(
    monkeypatch: pytest.MonkeyPatch, method: str, operation: str, ids: tuple[object, ...],
) -> None:
    sends = capture_transport(monkeypatch, lambda sent: _RAW)
    with pytest.raises(errors.InvalidParametersError):
        _invoke(method, ids)
    assert sends == []


@pytest.mark.parametrize(("method", "operation"), _METHODS)
def test_vendor_business_error_does_not_enter_a_success_model(
    monkeypatch: pytest.MonkeyPatch, method: str, operation: str,
) -> None:
    sends = capture_transport(monkeypatch, lambda sent: _RAW | {
        "code": 500, "message": "synthetic operation failed", "error_details": "rejected",
    })
    with pytest.raises(errors.InternalServerError):
        _invoke(method, (75001,))
    assert len(sends) == 1 and sends[0]["body"] == {"batch_status": operation, "product_ids": [75001]}


@pytest.mark.parametrize(("alias", "wire"), [
    (0, "Disable"), ("0", "Disable"), (1, "Enable"), ("1", "Enable"),
])
def test_product_operate_local_parameter_compatibility_only(alias: str | int, wire: str) -> None:
    p = EnableDisableProducts.model_validate({"status": alias, "lsku_ids": 870001})
    assert p.model_dump_params() == {"batch_status": wire, "product_ids": [870001]}


@pytest.mark.parametrize(("method", "operation"), _METHODS)
@pytest.mark.parametrize(("key", "value"), [
    ("code", False), ("total", 1), ("total", "0"), ("data", []), ("error_details", None), ("unknown", True),
])
def test_product_operate_formal_contract_rejects_drift(method: str, operation: str, key: str, value: object) -> None:
    from product_operate_contract import validate_product_operate_response
    from response_contract import ContractError

    with pytest.raises(ContractError):
        validate_product_operate_response(_RAW | {key: value}, endpoint="product." + method, scenario=method + "[single]")


@pytest.mark.parametrize("title", ["EnableProducts", "DisableProducts"])
def test_product_operate_formal_fixtures_are_response_only(title: str) -> None:
    from hashlib import sha256
    from pathlib import Path

    from documentation_contract import documentation_example
    from lingxingapi.product.api import ProductAPI
    from sample_collection import validate_fixture_inventory
    from product_operate_contract import validate_product_operate_response
    from response_contract import load_json_bytes

    prefix = "enable_products" if title == "EnableProducts" else "disable_products"
    endpoint = f"product.{title}"
    folder = Path(__file__).parent / "fixtures/product" / prefix
    manifest_name = f"{prefix}-manifest.json"
    manifest = load_json_bytes((folder / manifest_name).read_bytes())
    assert len(manifest["samples"]) == 2
    assert {p.name for p in folder.glob("*.json")} == {manifest_name, *(r["fixture"] for r in manifest["samples"])}
    responses = {}
    docs_result = documentation_example(getattr(ProductAPI, title))[1]
    for record in manifest["samples"]:
        name = record["fixture"]
        assert Path(name).name == name and record["request"] == {}
        frozen = (folder / name).read_bytes()
        assert sha256(frozen).hexdigest() == record["sha256"]
        fixture = load_json_bytes(frozen)
        assert set(fixture) == {"source", "endpoint", "response"}
        assert (fixture["source"], fixture["endpoint"]) == ("local_raw", endpoint)
        responses[record["label"]] = fixture["response"]
        result = validate_product_operate_response(fixture["response"], endpoint=endpoint, scenario=record["scenario"])
        assert result.model_dump() == docs_result
    validate_fixture_inventory(manifest, responses, prefix)
