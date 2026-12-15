"""Offline SDK request and response contract coverage for the bundle product list."""

from __future__ import annotations
from lingxingapi.base.api import parse_response_data


from support.collections import checked_request_bindings
from support.collections.bundle_products import public_evidence

import asyncio
from collections.abc import Mapping

import pytest
from bundle_products_contract import validate_bundle_products_response
from lingxingapi import errors
from lingxingapi.product.api import ProductAPI
from lingxingapi.product.schema import BundleProducts
from response_contract import ContractError

ROUTE: str = "/erp/sc/routing/data/local_inventory/bundledProductList"


def example() -> dict[str, object]:
    """Use synthetic data to exercise the model, not to claim upstream coverage."""
    return {
        "code": 0, "message": "success", "error_details": [],
        "request_id": "example-request", "response_time": "2026-01-01 00:00:00", "total": 1,
        "data": [{
            "id": 1, "sku": "BUNDLE0001", "product_name": "示例捆绑产品",
            "cg_price": "10.0000", "status_text": "在售",
            "bundled_products": [
                {"productId": 2, "sku": "LOCAL0002", "bundledQty": 2, "cost_ratio": "0.4000"},
                {"productId": 3, "sku": "LOCAL0003", "bundledQty": 3, "cost_ratio": "0.5000"},
            ],
        }],
    }


class SignedStub:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, Mapping[str, object]]] = []

    async def _request_with_sign(
        self, method: str, url: str, *, body: Mapping[str, object]
    ) -> dict[str, object]:
        self.calls.append((method, url, body))
        return example()


@pytest.mark.parametrize(("arguments", "wire"), (
    ({}, {}),
    ({"offset": None, "length": None}, {}),
    ({"offset": 0, "length": None}, {"offset": 0}),
    ({"offset": None, "length": 1}, {"length": 1}),
    ({"offset": 0}, {"offset": 0}),
    ({"length": 1}, {"length": 1}),
    ({"offset": 0, "length": 0}, {"offset": 0, "length": 0}),
    ({"offset": 1, "length": 2}, {"offset": 1, "length": 2}),
    ({"offset": " 2 ", "length": "05"}, {"offset": 2, "length": 5}),
    ({"offset": 2.0, "length": 2.0}, {"offset": 2, "length": 2}),
    ({"offset": True, "length": False}, {"offset": 1, "length": 0}),
    ({"offset": 0, "length": 999}, {"offset": 0, "length": 999}),
    ({"offset": 0, "length": 1000}, {"offset": 0, "length": 1000}),
    ({"offset": 0, "length": 1001}, {"offset": 0, "length": 1001}),
    ({"offset": 2**63, "length": 2}, {"offset": 2**63, "length": 2}),
))
def test_bundle_products_signed_wire(arguments: dict[str, object], wire: dict[str, object]) -> None:
    stub = SignedStub()
    parsed = asyncio.run(ProductAPI.BundleProducts(stub, **arguments))
    assert stub.calls == [("POST", ROUTE, wire)]
    assert isinstance(parsed, BundleProducts)
    assert parsed.response_count == 1


@pytest.mark.parametrize("key", ["offset", "length"])
@pytest.mark.parametrize("invalid", [-1, 0.5, "", " ", "abc", [], {}])
def test_bundle_products_rejects_invalid_without_sending(key: str, invalid: object) -> None:
    stub = SignedStub()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(ProductAPI.BundleProducts(stub, **{key: invalid}))
    assert stub.calls == []


def test_bundle_products_rejects_unknown_argument_without_sending() -> None:
    stub = SignedStub()
    with pytest.raises(TypeError):
        asyncio.run(ProductAPI.BundleProducts(stub, sku="LOCAL0002"))
    assert stub.calls == []


def test_bundle_products_independent_contract() -> None:
    response = example()
    model = validate_bundle_products_response(response)
    assert model.response_count == model.total_count == 1
    assert model.data[0].purchase_price == 10.0
    assert [x.cost_ratio for x in model.data[0].items] == [0.4, 0.5]
    empty = validate_bundle_products_response({**response, "data": []})
    assert empty.response_count == 0 and empty.total_count == 1


@pytest.mark.parametrize(("level", "key"), [
    ("root", "unexpected"), ("item", "unexpected"), ("child", "unexpected"),
    ("root", "total"), ("item", "cg_price"), ("child", "cost_ratio"),
])
def test_bundle_products_contract_rejects_unregistered_or_missing_keys(level: str, key: str) -> None:
    response = example()
    item = response["data"][0]
    child = item["bundled_products"][0]
    target = {"root": response, "item": item, "child": child}[level]
    if key in target:
        del target[key]
    else:
        target[key] = 1
    with pytest.raises(ContractError):
        validate_bundle_products_response(response)


def test_bundle_products_business_500_remains_vendor_error() -> None:
    response = b'{"code":500,"message":"length limit","error_details":[],"data":[],"total":0}'
    with pytest.raises(errors.InternalServerError):
        parse_response_data(ROUTE, response, False)


def test_bundle_products_doc_example_matches_masked_fixture() -> None:
    """Docs show a single descendant without rewriting the captured totals."""
    import ast
    import inspect
    import textwrap
    from pathlib import Path

    from lingxingapi.product.schema import BundleProduct, BundleProductItem
    from response_contract import load_json_bytes

    directory = Path(__file__).resolve().parent / "fixtures/product/bundle_products"
    manifest = load_json_bytes((directory / "bundle_products-manifest.json").read_bytes())
    entry = next(s for s in manifest["samples"] if s["label"] == "first-two")
    document = load_json_bytes((directory / entry["fixture"]).read_bytes())
    expected = validate_bundle_products_response(document["response"]).model_dump()
    assert len(expected["data"]) == 1 and len(expected["data"][0]["items"]) == 2
    expected["data"][0]["items"] = expected["data"][0]["items"][:1]

    docs = inspect.getdoc(ProductAPI.BundleProducts)
    assert docs is not None
    head, call_example, result = docs.split(".. code-block:: python")
    assert "Args:" in head and "Returns:" in head and "Examples:" in head
    assert "offset=0" in call_example and "length=2" in call_example and "result.model_dump()" in call_example
    shown = ast.literal_eval(textwrap.dedent(result))
    assert shown == expected and tuple(shown) == tuple(expected)
    record = shown["data"][0]
    child = record["items"][0]
    assert tuple(record) == tuple(BundleProduct.model_fields)
    assert tuple(child) == tuple(BundleProductItem.model_fields)
    assert all(field.examples == [record[name]] for name, field in BundleProduct.model_fields.items())
    assert all(field.examples == [child[name]] for name, field in BundleProductItem.model_fields.items())
    assert BundleProducts.model_fields["data"].examples == [[record]]


def test_bundle_products_formal_fixtures() -> None:
    """Revalidate the frozen redacted collection without private source access."""
    from sample_collection import validate_fixture_inventory

    from copy import deepcopy
    from hashlib import sha256
    from pathlib import Path
    from typing import cast

    ENDPOINT = "product.BundleProducts"
    LABELS = ('first-two',
     'offset-one-two',
     'offset-two-two',
     'length-one-only',
     'omitted',
     'explicit-none',
     'offset-zero-only',
     'length-zero',
     'length-999',
     'length-1000',
     'tail',
     'first-two-repeat')
    from response_contract import load_json_bytes
    from support.json_types import JSONObject

    directory = Path(__file__).resolve().parent / "fixtures/product/bundle_products"
    manifest = cast(JSONObject, load_json_bytes((directory / "bundle_products-manifest.json").read_bytes()))
    assert [entry["label"] for entry in manifest["samples"]] == list(LABELS)
    fixture_names = {f"bundle_products-{label}.json" for label in LABELS}
    assert {path.name for path in directory.glob("*.json")} == fixture_names | {"bundle_products-manifest.json"}

    corpus: dict[str, JSONObject] = {}
    counts: list[int] = []
    components: int = 0
    for label, entry in zip(LABELS, manifest["samples"], strict=True):
        assert entry["fixture"] == f"bundle_products-{label}.json"
        body = (directory / entry["fixture"]).read_bytes()
        assert sha256(body).hexdigest() == entry["sha256"]
        document = load_json_bytes(body)
        assert set(document) == {"source", "endpoint", "response"}
        assert document["source"] == "local_raw" and document["endpoint"] == ENDPOINT
        response = document["response"]
        parsed = validate_bundle_products_response(response)
        assert parsed.total_count == 1
        counts.append(parsed.response_count)
        components += sum(len(row.items) for row in parsed.data)
        corpus[label] = response

    assert len(counts) == 12 and counts.count(0) == 3 and counts.count(1) == 9
    assert components == 18
    validate_fixture_inventory(manifest, corpus, "bundle_products")
    checked_request_bindings(manifest, corpus, "f0acb772bd92f291088b6d875ac3368b64dd3010a33082c22d872f7ca86ec69c")
    public_evidence(corpus)

    unexpected = {**corpus, "unregistered": corpus[LABELS[0]]}
    with pytest.raises(ContractError):
        validate_fixture_inventory(manifest, unexpected, "bundle_products")

    wrong_name = deepcopy(manifest)
    wrong_name["samples"][0]["fixture"] = "bundle_products-unregistered.json"
    with pytest.raises(ContractError):
        validate_fixture_inventory(wrong_name, corpus, "bundle_products")


