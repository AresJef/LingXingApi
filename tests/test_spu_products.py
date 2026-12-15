"""Offline wire and independent SPU product list contract."""

from __future__ import annotations
from lingxingapi.base.api import parse_response_data


from support.collections import checked_request_bindings, check_public_relationships
from support.collections.spu_products import public_evidence

import asyncio
from collections.abc import Mapping

import pytest
from lingxingapi import errors
from lingxingapi.product.api import ProductAPI
from lingxingapi.product.schema import SpuProducts
from response_contract import ContractError
from spu_products_contract import validate_spu_products_response

ROUTE: str = "/erp/sc/routing/storage/spu/spuList"


def example() -> dict[str, object]:
    """Produce synthetic inputs; this does not claim upstream coverage."""
    return {"code": 0, "message": "success", "error_details": [],
            "request_id": "example-request", "response_time": "2026-01-01 00:00:00",
            "total": 1, "data": [{
                "ps_id": 1, "spu": "SPU0001", "spu_name": "示例 SPU", "cid": 0, "bid": 0,
                "status": 1, "model": "", "developer_uid": 0, "cg_uid": 0,
                "cg_price": "0.00", "cg_delivery": 0, "purchase_remark": "",
                "create_uid": 2, "create_time": "2026-01-01 00:00:00",
            }]}


class SignedStub:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, Mapping[str, object]]] = []

    async def _request_with_sign(self, method: str, url: str, *, body: Mapping[str, object]) -> dict[str, object]:
        self.calls.append((method, url, body))
        return example()


@pytest.mark.parametrize(("arguments", "wire"), (
    ({}, {}), ({"offset": None, "length": None}, {}),
    ({"offset": 0, "length": 20}, {"offset": 0, "length": 20}),
    ({"offset": 0}, {"offset": 0}), ({"length": 20}, {"length": 20}),
    ({"offset": 0, "length": 0}, {"offset": 0, "length": 0}),
    ({"offset": " 2 ", "length": "05"}, {"offset": 2, "length": 5}),
    ({"offset": 2.0, "length": 20.0}, {"offset": 2, "length": 20}),
    ({"offset": True, "length": False}, {"offset": 1, "length": 0}),
    ({"offset": 0, "length": 199}, {"offset": 0, "length": 199}),
    ({"offset": 0, "length": 200}, {"offset": 0, "length": 200}),
    ({"offset": 0, "length": 201}, {"offset": 0, "length": 201}),
))
def test_spu_products_signed_wire(arguments: dict[str, object], wire: dict[str, object]) -> None:
    stub = SignedStub()
    result = asyncio.run(ProductAPI.SpuProducts(stub, **arguments))
    assert stub.calls == [("POST", ROUTE, wire)]
    assert isinstance(result, SpuProducts)
    assert result.response_count == 1 and result.data[0].purchase_lead_time == 0


@pytest.mark.parametrize("arguments", (
    {"offset": 0.5}, {"offset": -1}, {"length": -1}, {"offset": ""},
    {"length": "abc"}, {"length": [1]},
))
def test_spu_products_rejects_invalid_without_send(arguments: dict[str, object]) -> None:
    stub = SignedStub()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(ProductAPI.SpuProducts(stub, **arguments))
    assert stub.calls == []


def test_spu_products_strict_contract() -> None:
    response = example()
    parsed = validate_spu_products_response(response)
    assert parsed.response_count == parsed.total_count == 1
    assert type(parsed.data[0].purchase_price) is float
    assert validate_spu_products_response({**response, "data": []}).response_count == 0
    with pytest.raises(ContractError):
        validate_spu_products_response({**response, "unexpected": 1})
    with pytest.raises(ContractError):
        validate_spu_products_response({**response, "data": [{}]})
    with pytest.raises(ContractError):
        validate_spu_products_response({**response, "code": 500})


def test_spu_products_formal_fixtures() -> None:
    """Validate released specimens without needing any private capture."""
    from sample_collection import validate_fixture_inventory

    from hashlib import sha256
    from pathlib import Path
    from typing import cast

    ENDPOINT = "product.SpuProducts"
    LABELS = ('default',
     'explicit',
     'offset-only',
     'length-only',
     'both-none',
     'length-0',
     'length-1',
     'head5',
     'offset1',
     'offset5',
     'offset6',
     'length-199',
     'length-200')
    from response_contract import load_json_bytes
    from support.json_types import JSONObject

    directory = Path(__file__).resolve().parent / "fixtures/product/spu_products"
    manifest = cast(JSONObject, load_json_bytes((directory / "spu_products-manifest.json").read_bytes()))
    corpus: dict[str, JSONObject] = {}
    assert [s["label"] for s in manifest["samples"]] == list(LABELS)
    for entry in manifest["samples"]:
        body = (directory / entry["fixture"]).read_bytes()
        assert sha256(body).hexdigest() == entry["sha256"]
        document = load_json_bytes(body)
        assert set(document) == {"source", "endpoint", "response"}
        assert document["source"] == "local_raw" and document["endpoint"] == ENDPOINT
        response = document["response"]
        validate_spu_products_response(response)
        corpus[entry["label"]] = response
    validate_fixture_inventory(manifest, corpus, "spu_products")
    checked_request_bindings(manifest, corpus, "b21dd215f36a7b366d0aa674a5c56fd7a5c23c2a54c84792aa01e6239959dec6")
    checks, coverage = public_evidence(corpus)
    check_public_relationships(manifest, checks, coverage)


def test_spu_products_documented_example_shape() -> None:
    """The static example has the real public key order and value types."""
    import ast
    import inspect
    import textwrap

    from lingxingapi.product.schema import SpuProduct
    from spu_products_contract import ITEM_MAP

    docs = inspect.getdoc(ProductAPI.SpuProducts)
    assert docs is not None
    head, call_example, result = docs.split(".. code-block:: python")
    assert "Args:" in head and "Returns:" in head and "Examples:" in head
    assert "length=20" in call_example and "result.model_dump()" in call_example
    example = ast.literal_eval(textwrap.dedent(result))
    row = example["data"][0]
    assert tuple(row) == tuple(SpuProduct.model_fields)
    assert all(field.examples == [row[name]] for name, field in SpuProduct.model_fields.items())
    assert SpuProducts.model_fields["data"].examples == [[row]]
    input_data = {raw: row[public] for raw, public in ITEM_MAP.items()}
    resulting = SpuProducts.model_validate(
        dict(code=example["code"], message=example["message"], error_details=example["errors"],
             request_id=example["request_id"], response_time=example["response_time"],
             total=example["total_count"], data=[input_data])
    )
    assert resulting.model_dump() == example


def test_spu_products_rejects_unknown_argument_without_send() -> None:
    stub = SignedStub()
    with pytest.raises(TypeError):
        asyncio.run(ProductAPI.SpuProducts(stub, limit=5))
    assert stub.calls == []


def test_spu_products_business_500_is_not_a_schema_error() -> None:
    response = b'{"code":500,"message":"upstream error","error_details":"length limit","data":null}'
    with pytest.raises(errors.InternalServerError):
        parse_response_data(ROUTE, response, False)
