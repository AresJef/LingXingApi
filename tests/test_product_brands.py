"""Offline request, response contract and formal fixture checks for ProductBrands."""
from __future__ import annotations

from support.collections import checked_request_bindings
from support.collections.product_brands import public_evidence

import ast
import asyncio
import inspect
import textwrap
from hashlib import sha256
from pathlib import Path

import pytest
from lingxingapi import errors
from lingxingapi.product.api import ProductAPI
from lingxingapi.product.schema import ProductBrand, ProductBrands
from product_brands_contract import validate_product_brands_response
from response_contract import ContractError, load_json_bytes

_ROUTE: str = "/erp/sc/data/local_inventory/brand"
_DIR: Path = Path(__file__).resolve().parent / "fixtures/product/product_brands"
_LABELS: tuple[str, ...] = (
    "first-two", "length-one", "length-two", "offset-one", "omitted", "length-one-only", "offset-zero-only",
    "explicit-none", "length-1000", "length-1001", "length-zero", "tail", "first-two-repeat",
)
_COUNTS: tuple[int, ...] = (16, 1, 2, 2, 16, 1, 16, 16, 16, 16, 16, 0, 16)


def _example() -> dict[str, object]:
    return {
        "code": 0, "message": "success", "error_details": [], "request_id": "example",
        "response_time": "2000-01-01 00:00:00", "total": 16,
        "data": [
            {"bid": 101, "title": "示例品牌一", "brand_code": ""},
            {"bid": 102, "title": "示例品牌二", "brand_code": "SYNTHETIC-CODE"},
        ],
    }


class _SigningBoundary:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, dict[str, object]]] = []

    async def _request_with_sign(self, method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        self.calls.append((method, url, body))
        return _example()


@pytest.mark.parametrize(("arguments", "wire"), [
    ({}, {}), ({"offset": None, "length": None}, {}), ({"offset": None, "length": 1}, {"length": 1}),
    ({"offset": 0}, {"offset": 0}), ({"length": 0}, {"length": 0}), ({"length": 1000}, {"length": 1000}),
    ({"length": 1001}, {"length": 1001}), ({"offset": 1, "length": 2}, {"offset": 1, "length": 2}),
    ({"offset": " 002 ", "length": "020"}, {"offset": 2, "length": 20}),
    ({"offset": 2.0, "length": 20.0}, {"offset": 2, "length": 20}),
    ({"offset": False, "length": True}, {"offset": 0, "length": 1}),
])
def test_product_brands_signed_wire(arguments: dict[str, object], wire: dict[str, object]) -> None:
    stub = _SigningBoundary()
    parsed = asyncio.run(ProductAPI.ProductBrands(stub, **arguments))
    assert stub.calls == [("POST", _ROUTE, wire)]
    assert parsed.model_dump() == validate_product_brands_response(_example()).model_dump()
    assert [brand.brand_code for brand in parsed.data] == ["", "SYNTHETIC-CODE"]


@pytest.mark.parametrize("key", ["offset", "length"])
@pytest.mark.parametrize("value", [-1, 0.5, "", "invalid", [], {}])
def test_product_brands_invalid_parameter_does_not_send(key: str, value: object) -> None:
    stub = _SigningBoundary()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(ProductAPI.ProductBrands(stub, **{key: value}))
    assert stub.calls == []


def test_product_brands_unsupported_argument_does_not_send() -> None:
    stub = _SigningBoundary()
    with pytest.raises(TypeError):
        asyncio.run(ProductAPI.ProductBrands(stub, brand_id=1))
    assert stub.calls == []


@pytest.mark.parametrize(("level", "key"), [
    ("root", "data"), ("root", "extra"), ("row", "brand_code"), ("row", "extra"),
])
def test_product_brands_strict_shape(level: str, key: str) -> None:
    raw = _example()
    target = raw if level == "root" else raw["data"][0]
    if key in target:
        del target[key]
    else:
        target[key] = 1
    with pytest.raises(ContractError):
        validate_product_brands_response(raw)


@pytest.mark.parametrize(("key", "value"), [("bid", "101"), ("title", None), ("brand_code", 11)])
def test_product_brands_strict_source_types(key: str, value: object) -> None:
    raw = _example()
    raw["data"][0][key] = value
    with pytest.raises(ContractError):
        validate_product_brands_response(raw)


def test_product_brands_empty_page_preserves_total() -> None:
    raw = _example()
    raw["data"] = []
    parsed = validate_product_brands_response(raw)
    assert parsed.data == [] and (parsed.response_count, parsed.total_count) == (0, 16)


def test_product_brands_rejects_total_smaller_than_page() -> None:
    raw = _example()
    raw["total"] = 1
    with pytest.raises(ContractError):
        validate_product_brands_response(raw)


def test_product_brands_formal_fixtures() -> None:
    from sample_collection import validate_fixture_inventory

    ENDPOINT = "product.ProductBrands"
    LABELS = ('first-two',
     'length-one',
     'length-two',
     'offset-one',
     'omitted',
     'length-one-only',
     'offset-zero-only',
     'explicit-none',
     'length-1000',
     'length-1001',
     'length-zero',
     'tail',
     'first-two-repeat')

    manifest_name = "product_brands-manifest.json"
    manifest = load_json_bytes((_DIR / manifest_name).read_bytes())
    assert tuple(entry["label"] for entry in manifest["samples"]) == _LABELS
    assert {path.name for path in _DIR.glob("*.json")} == {manifest_name, *(f"product_brands-{x}.json" for x in _LABELS)}
    by_label: dict[str, dict[str, object]] = {}
    dumps: dict[str, list[ProductBrand]] = {}
    for label, entry, count in zip(_LABELS, manifest["samples"], _COUNTS, strict=True):
        assert entry["fixture"] == f"product_brands-{label}.json"
        fixture = (_DIR / entry["fixture"]).read_bytes()
        assert sha256(fixture).hexdigest() == entry["sha256"]
        wrapped = load_json_bytes(fixture)
        assert set(wrapped) == {"source", "endpoint", "response"}
        assert wrapped["source"] == "local_raw" and wrapped["endpoint"] == ENDPOINT
        raw = wrapped["response"]
        by_label[label] = raw
        parsed = validate_product_brands_response(raw)
        assert (parsed.response_count, parsed.total_count) == (count, 16)
        assert all(row.brand_code == "" for row in parsed.data)
        dumps[label] = parsed.data
    first = dumps["first-two"]
    assert len({row.brand_id for row in first}) == 16
    pages = {"length-one": first[:1], "length-two": first[:2], "length-one-only": first[:1],
             "offset-one": first[1:3], "tail": []}
    for label, entries in dumps.items():
        assert entries == pages.get(label, first)
    validate_fixture_inventory(manifest, by_label, "product_brands")
    checked_request_bindings(manifest, by_label, "42ccdf01b25f8640c0787f5bea16b2146b20f5eac409a6f791fdf840795ba52b")
    public_evidence(by_label)


def test_product_brands_docs_use_formal_redacted_record() -> None:
    wrapped = load_json_bytes((_DIR / "product_brands-first-two.json").read_bytes())
    expected = validate_product_brands_response(wrapped["response"]).model_dump()
    expected["data"] = expected["data"][:1]
    doc = inspect.getdoc(ProductAPI.ProductBrands)
    assert doc
    header, call, preview = doc.split(".. code-block:: python")
    assert all(part in header for part in ("Args:", "Returns:", "Examples:"))
    assert "ProductBrands(" in call and ".model_dump()" in call
    shown = ast.literal_eval(textwrap.dedent(preview))
    assert tuple(shown) == tuple(expected)
    assert shown == expected | {"request_id": shown["request_id"], "response_time": shown["response_time"]}
    first = shown["data"][0]
    assert all(field.examples == [first[key]] for key, field in ProductBrand.model_fields.items())
    assert ProductBrands.model_fields["data"].examples == [[first]]

_WRITE_ROUTE: str = "/erp/sc/storage/brand/set"
_WRITE_DIR: Path = _DIR.with_name("edit_product_brands")


def _write_fixture(label: str) -> tuple[dict[str, object], dict[str, object]]:
    manifest = load_json_bytes((_WRITE_DIR / "edit_product_brands-manifest.json").read_bytes())
    sample = next(row for row in manifest["samples"] if row["label"] == label)
    raw = (_WRITE_DIR / sample["fixture"]).read_bytes()
    assert sha256(raw).hexdigest() == sample["sha256"]
    wrap = load_json_bytes(raw)
    assert set(wrap) == {"source", "endpoint", "response"}
    assert wrap["source"] == "local_raw" and wrap["endpoint"] == "product.EditProductBrands"
    return sample, wrap["response"]


@pytest.mark.parametrize("label", ["create-single", "create-batch", "reject-title-length", "rename",
                                   "change-code", "omit-code", "restore"])
def test_edit_brands_formal_replays_exact_sdk_request_and_response(label: str) -> None:
    import json
    from lingxingapi.base.api import BaseAPI
    from edit_product_brands_contract import validate_edit_product_brands_response

    sample, raw = _write_fixture(label)
    calls: list[tuple[str, str, object]] = []

    class Boundary:
        async def _request_with_sign(self, method: str, url: str, *, body: object) -> object:
            calls.append((method, url, body))
            return BaseAPI._handle_response_data(self, url, json.dumps(raw).encode(), False)

    wire_keys = {"id": "brand_id", "title": "brand_name", "brand_code": "brand_code"}
    sdk_args = [row["title"] if set(row) == {"title"} else {wire_keys[k]: v for k, v in row.items()}
                for row in sample["request"]["data"]]
    expected = validate_edit_product_brands_response(raw, scenario=sample["scenario"])
    if label == "reject-title-length":
        with pytest.raises(errors.InvalidParametersError, match="title长度不能超过 32"):
            asyncio.run(ProductAPI.EditProductBrands(Boundary(), *sdk_args))
    else:
        parsed = asyncio.run(ProductAPI.EditProductBrands(Boundary(), *sdk_args))
        assert type(parsed) is ProductBrands and expected is not None
        assert all(type(item) is ProductBrand for item in parsed.data)
        assert parsed.model_dump() == expected.model_dump()
        assert tuple(parsed.model_dump()) == (
            "code", "message", "errors", "request_id", "response_time", "response_count", "total_count", "data",
        )
        assert (parsed.response_count, parsed.total_count) == (len(raw["data"]), raw["total"])
    assert calls == [("POST", _WRITE_ROUTE, sample["request"])]


@pytest.mark.parametrize("item", [" ", {"brand_code": "VALID"}, {"brand_name": "A", "brand_id": -1},
                                  {"brand_name": "A", "brand_code": ""}, {"brand_name": "A", "brand_code": " "}])
def test_edit_brands_local_rejection_does_not_send(item: str | dict[str, object]) -> None:
    stub = _SigningBoundary()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(ProductAPI.EditProductBrands(stub, item))
    assert stub.calls == []


def test_edit_brand_public_fixture_index() -> None:
    published = load_json_bytes((_WRITE_DIR / "edit_product_brands-manifest.json").read_bytes())
    labels = tuple(r["label"] for r in published["samples"])
    assert len(set(labels)) == len(labels)
    for label in labels:
        _write_fixture(label)


def test_brand_alias_choices_and_shared_response_schema() -> None:
    from pydantic import ValidationError
    from lingxingapi.product import param, schema

    assert not hasattr(schema, "EditProductBrand")
    assert param.EditProductBrand.model_fields["brand_id"].alias == "id"
    assert ProductBrands.model_fields["data"].annotation == list[ProductBrand]
    from typing import get_type_hints

    assert not hasattr(schema, "EditProductBrandsResult")
    assert get_type_hints(ProductAPI.EditProductBrands)["return"] is ProductBrands
    assert get_type_hints(ProductAPI.ProductBrands)["return"] is ProductBrands
    data = {"title": "示例品牌", "brand_code": ""}
    assert ProductBrand.model_validate({"bid": 8612, **data}).brand_id == 8612
    assert ProductBrand.model_validate({"id": "8612", **data}).brand_id == 8612
    assert ProductBrand.model_validate({"bid": 8612, "id": 8613, **data}).brand_id == 8612
    with pytest.raises(ValidationError):
        ProductBrand.model_validate({"bid": "invalid", "id": 8613, **data})
    for malformed in ({"id": 8612, "title": "示例品牌"}, {"id": 8612, **data, "brand_code": None}):
        with pytest.raises(ValidationError):
            ProductBrand.model_validate(malformed)
