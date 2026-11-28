"""Offline strict response, fixture relationships and docs for ProductCategories."""
from __future__ import annotations

from support.collections import checked_request_bindings
from support.collections.product_categories import public_evidence

import ast
import asyncio
import inspect
import textwrap
from hashlib import sha256
from pathlib import Path
from unittest.mock import AsyncMock
from typing import get_type_hints

import pytest
from lingxingapi import API
from lingxingapi.product import route as product_route
from lingxingapi.product.api import ProductAPI
from lingxingapi.product.schema import ProductCategories, ProductCategory
from pydantic import ValidationError
from documentation_contract import validate_documentation
from product_categories_contract import validate_product_categories_response
from response_contract import ContractError, load_json_bytes

_DIR: Path = Path(__file__).resolve().parent / "fixtures/product/product_categories"
_LABELS: tuple[str, ...] = (
    "first-two", "length-one", "offset-one", "omitted", "explicit-none", "length-zero", "tail",
    "wire-parent", "wire-child-and-absent", "wire-disjoint-reverse", "wire-disjoint-filtered-page",
    "public-child", "first-two-repeat",
)


def _example() -> dict[str, object]:
    return {
        "code": 0, "message": "success", "error_details": [], "request_id": "example",
        "response_time": "2000-01-01 00:00:00", "total": 2,
        "data": [
            {"cid": 101, "title": "示例父分类", "category_code": "SYNTHETIC", "parent_cid": 0},
            {"cid": 102, "title": "示例子分类", "category_code": "SYNTHETIC", "parent_cid": 101},
        ],
    }


def test_product_categories_public_projection() -> None:
    model = validate_product_categories_response(_example())
    assert (model.response_count, model.total_count) == (2, 2)
    assert [row.category_id for row in model.data] == [101, 102]
    assert [row.parent_category_id for row in model.data] == [0, 101]
    assert [row.category_code for row in model.data] == ["SYNTHETIC", "SYNTHETIC"]


@pytest.mark.parametrize(("level", "key"), [
    ("root", "data"), ("root", "extra"), ("row", "category_code"), ("row", "extra"),
])
def test_product_categories_strict_shape(level: str, key: str) -> None:
    raw = _example()
    target = raw if level == "root" else raw["data"][0]
    if key in target:
        del target[key]
    else:
        target[key] = 1
    with pytest.raises(ContractError):
        validate_product_categories_response(raw)


@pytest.mark.parametrize(("key", "value"), [
    ("cid", "101"), ("title", None), ("category_code", 11), ("parent_cid", False),
])
def test_product_categories_strict_source_types(key: str, value: object) -> None:
    raw = _example()
    raw["data"][0][key] = value
    with pytest.raises(ContractError):
        validate_product_categories_response(raw)


def test_product_categories_empty_page_preserves_total() -> None:
    raw = _example()
    raw["data"] = []
    parsed = validate_product_categories_response(raw)
    assert parsed.data == [] and (parsed.response_count, parsed.total_count) == (0, 2)


def test_product_categories_rejects_total_smaller_than_page() -> None:
    raw = _example()
    raw["total"] = 1
    with pytest.raises(ContractError):
        validate_product_categories_response(raw)


def test_product_categories_formal_fixtures() -> None:
    from sample_collection import validate_fixture_inventory

    ENDPOINT = "product.ProductCategories"
    LABELS = ('first-two',
     'length-one',
     'offset-one',
     'omitted',
     'explicit-none',
     'length-zero',
     'tail',
     'wire-parent',
     'wire-child-and-absent',
     'wire-disjoint-reverse',
     'wire-disjoint-filtered-page',
     'public-child',
     'first-two-repeat')

    manifest_name = "product_categories-manifest.json"
    manifest = load_json_bytes((_DIR / manifest_name).read_bytes())
    assert tuple(entry["label"] for entry in manifest["samples"]) == _LABELS
    assert {path.name for path in _DIR.glob("*.json")} == {
        manifest_name, *(f"product_categories-{label}.json" for label in _LABELS),
    }
    by_label: dict[str, dict[str, object]] = {}
    models: dict[str, ProductCategories] = {}
    for label, entry in zip(_LABELS, manifest["samples"], strict=True):
        assert entry["fixture"] == f"product_categories-{label}.json"
        fixture = (_DIR / entry["fixture"]).read_bytes()
        assert sha256(fixture).hexdigest() == entry["sha256"]
        wrapped = load_json_bytes(fixture)
        assert set(wrapped) == {"source", "endpoint", "response"}
        assert wrapped["source"] == "local_raw" and wrapped["endpoint"] == ENDPOINT
        raw = wrapped["response"]
        by_label[label] = raw
        models[label] = validate_product_categories_response(raw)
    first = models["first-two"].data
    ids = [row.category_id for row in first]
    assert len(ids) == len(set(ids)) == 5 and 0 not in ids
    assert [row.parent_category_id for row in first] == [0, ids[0], 0, ids[2], ids[3]]
    requests = {entry["label"]: entry["request"] for entry in manifest["samples"]}
    assert {entry["label"]: entry["arguments"] for entry in manifest["targets"]} == requests
    missing_id = requests["wire-child-and-absent"]["ids"][1]
    assert type(missing_id) is int and len(str(missing_id)) == 10 and missing_id not in ids
    assert all(type(category_id) is int and len(str(category_id)) == 5 for category_id in ids)
    assert requests["wire-parent"] == {"offset": 0, "length": 20, "ids": [ids[0]]}
    assert requests["wire-child-and-absent"] == {"offset": 0, "length": 20, "ids": [ids[1], missing_id]}
    assert requests["wire-disjoint-reverse"] == {"offset": 0, "length": 20, "ids": [ids[2], ids[1]]}
    assert requests["wire-disjoint-filtered-page"] == {"offset": 1, "length": 1, "ids": [ids[1], ids[2]]}
    assert requests["public-child"] == {}
    codes = [row.category_code for row in first]
    assert len(codes[0]) == 4 and codes[0].isascii() and codes[0].isupper()
    assert codes[0] == codes[1] and codes[2:] == ["", "", ""]
    pages = {
        "length-one": (first[:1], 5),
        "offset-one": (first[1:3], 5),
        "tail": ([], 5),
        "wire-parent": (first[:1], 1),
        "wire-child-and-absent": (first[1:2], 1),
        "wire-disjoint-reverse": (first[1:3], 2),
        "wire-disjoint-filtered-page": (first[2:3], 2),
        # The historical public method dropped the filter and really sent an empty body.
        "public-child": (first, 5),
    }
    for label, parsed in models.items():
        ordered, total = pages.get(label, (first, 5))
        assert parsed.data == ordered
        assert (parsed.response_count, parsed.total_count) == (len(ordered), total)
    validate_fixture_inventory(manifest, by_label, "product_categories")
    bodies = checked_request_bindings(manifest, by_label, "a5a2e3bb387bd658cfcfadc28339eaa914ef47cd0dbe25951ca338236372365e")
    public_evidence(by_label, bodies)


def test_product_categories_docs_use_formal_redacted_record() -> None:
    from documentation_contract import documentation_example
    from types import SimpleNamespace

    manifest = load_json_bytes((_DIR / "product_categories-manifest.json").read_bytes())
    sample = next(row for row in manifest["samples"] if row["label"] == "wire-parent")
    body = (_DIR / sample["fixture"]).read_bytes()
    assert sha256(body).hexdigest() == sample["sha256"]
    raw = load_json_bytes(body)["response"]
    call, shown = documentation_example(ProductAPI.ProductCategories)
    args = [ast.literal_eval(a) for a in call.args]
    kwargs = {k.arg: ast.literal_eval(k.value) for k in call.keywords}
    cap = AsyncMock(return_value=raw)
    response = asyncio.run(ProductAPI.ProductCategories(SimpleNamespace(_request_with_sign=cap), *args, **kwargs))
    cap.assert_awaited_once_with("POST", product_route.PRODUCT_CATEGORIES, body=sample["request"])
    expected = validate_product_categories_response(raw).model_dump()
    assert tuple(shown) == tuple(expected)
    assert shown == expected == response.model_dump()

    # Keep the existing default-page evidence for the independent Schema example.
    schema_raw = load_json_bytes((_DIR / "product_categories-first-two.json").read_bytes())["response"]
    first = validate_product_categories_response(schema_raw).model_dump()["data"][0]
    assert all(field.examples == [first[key]] for key, field in ProductCategory.model_fields.items())
    assert ProductCategories.model_fields["data"].examples == [[first]]


@pytest.mark.parametrize("code_fields, expected", [({}, ""), ({"category_code": ""}, ""), ({"category_code": "EXAMPLE"}, "EXAMPLE")])
def test_edit_category_success_uses_empty_code_only_when_missing(
    code_fields: dict[str, object], expected: str,
) -> None:
    row = {"id": "41", "title": "示例分类", "parent_cid": "", **code_fields}
    result = ProductCategories.model_validate({"code": 0, "data": [row]})
    assert result.data[0].model_dump() == {
        "category_id": 41,
        "category_name": "示例分类",
        "category_code": expected,
        "parent_category_id": 0,
    }


def test_edit_category_success_still_rejects_null_code() -> None:
    row = {"id": "41", "title": "示例分类", "parent_cid": "0", "category_code": None}
    with pytest.raises(ValidationError) as caught:
        ProductCategories.model_validate({"code": 0, "data": [row]})
    assert [(error["loc"], error["type"]) for error in caught.value.errors()] == [
        (("data", 0, "category_code"), "string_type"),
    ]


@pytest.mark.parametrize(
    ("raw_parent", "expected"), [("0", 0), (0, 0), ("", 0), (None, 0), ("123", 123)],
)
def test_edit_category_success_normalizes_required_parent_id(
    raw_parent: object, expected: int,
) -> None:
    result = ProductCategories.model_validate({
        "code": 0, "data": [{"id": "41", "title": "示例分类", "parent_cid": raw_parent}],
    })
    parent = result.data[0].parent_category_id
    assert parent == expected and type(parent) is int


def test_edit_category_success_rejects_missing_parent_id() -> None:
    with pytest.raises(ValidationError) as caught:
        ProductCategories.model_validate({
            "code": 0, "data": [{"id": "41", "title": "示例分类"}],
        })
    assert [(error["loc"], error["type"]) for error in caught.value.errors()] == [
        (("data", 0, "parent_cid"), "missing"),
    ]


def test_read_and_write_counts_preserve_endpoint_semantics() -> None:
    read = ProductCategories.model_validate({
        "code": 0, "total": 8, "data": [{"cid": 41, "title": "示例分类", "parent_cid": 0}],
    })
    write = ProductCategories.model_validate({
        "code": 0, "total": 0, "data": [{"id": "41", "title": "示例分类", "parent_cid": ""}],
    })
    assert type(read.data[0]) is type(write.data[0]) is ProductCategory
    assert read.data[0].model_dump() == write.data[0].model_dump()
    assert (read.response_count, read.total_count) == (1, 8)
    assert (write.response_count, write.total_count) == (1, 1)
    assert "total" not in write.model_dump()


def test_shared_category_id_prefers_cid_even_if_selected_value_is_invalid() -> None:
    row = {"cid": 42, "id": "41", "title": "示例分类", "parent_cid": 0}
    assert ProductCategory.model_validate(row).category_id == 42
    with pytest.raises(ValidationError) as caught:
        ProductCategory.model_validate(row | {"cid": None})
    assert [(error["loc"], error["type"]) for error in caught.value.errors()] == [
        (("cid",), "int_type"),
    ]


@pytest.mark.parametrize("key", ["id", "title"])
def test_shared_category_keeps_id_and_name_required(key: str) -> None:
    row = {"id": "41", "title": "示例分类", "parent_cid": 0}
    del row[key]
    with pytest.raises(ValidationError) as caught:
        ProductCategory.model_validate(row)
    missing = "cid" if key == "id" else key
    assert [(error["loc"], error["type"]) for error in caught.value.errors()] == [
        ((missing,), "missing"),
    ]


def test_edit_categories_public_method_returns_shared_item(monkeypatch: pytest.MonkeyPatch) -> None:
    send = AsyncMock(return_value={
        "code": 0, "total": 0, "data": [{"id": "41", "title": "示例分类", "parent_cid": ""}],
    })
    monkeypatch.setattr(ProductAPI, "_request_with_sign", send)
    client = API("0" * 16, "synthetic")
    result = asyncio.run(client.product.EditProductCategories({
        "category_name": "示例分类", "category_code": "EXAMPLE", "parent_category_id": 0,
    }))
    assert type(result) is ProductCategories
    assert (result.response_count, result.total_count) == (1, 1)
    assert type(result.data[0]) is ProductCategory
    assert result.data[0].category_code == "" and result.data[0].parent_category_id == 0
    send.assert_awaited_once_with(
        "POST", product_route.EDIT_PRODUCT_CATEGORIES,
        body={"data": [{"title": "示例分类", "category_code": "EXAMPLE", "parent_cid": 0}]},
    )


def test_edit_categories_docstring_uses_shared_response_with_both_counts() -> None:
    shown = validate_documentation(ProductAPI.EditProductCategories, ProductCategories)
    assert (shown["response_count"], shown["total_count"]) == (1, 1)


def test_both_category_methods_return_shared_outer_and_item_types() -> None:
    assert get_type_hints(ProductAPI.ProductCategories)["return"] is ProductCategories
    assert get_type_hints(ProductAPI.EditProductCategories)["return"] is ProductCategories


def test_edit_category_formal_fixtures_preserve_business_relations() -> None:
    from edit_product_categories_contract import validate_edit_product_categories_response
    from sample_collection import validate_fixture_inventory

    ENDPOINT = "product.EditProductCategories"
    PREFIX = "edit_product_categories"
    LABELS = ('create-single',
     'create-batch',
     'rename',
     'edit-code',
     'move-parent',
     'omit-parent',
     'omit-code',
     'restore',
     'code-length-rejected')

    folder = Path(__file__).resolve().parent / "fixtures/product/edit_product_categories"
    manifests = load_json_bytes((folder / f"{PREFIX}-manifest.json").read_bytes())
    assert tuple(row["label"] for row in manifests["samples"]) == LABELS
    raws: dict[str, dict[str, object]] = {}
    for sample in manifests["samples"]:
        contents = (folder / sample["fixture"]).read_bytes()
        assert sha256(contents).hexdigest() == sample["sha256"]
        wrap = load_json_bytes(contents)
        assert set(wrap) == {"source", "endpoint", "response"}
        assert wrap["source"] == "local_raw" and wrap["endpoint"] == ENDPOINT
        raws[sample["label"]] = wrap["response"]
        validate_edit_product_categories_response(wrap["response"], scenario=sample["scenario"])
    validate_fixture_inventory(manifests, raws, PREFIX)


def test_edit_category_examples_use_approved_fixture() -> None:
    from lingxingapi.product import param
    PREFIX = "edit_product_categories"

    folder = Path(__file__).resolve().parent / "fixtures/product/edit_product_categories"
    manifest = load_json_bytes((folder / f"{PREFIX}-manifest.json").read_bytes())
    entry = next(x for x in manifest["samples"] if x["label"] == "rename")
    request = entry["request"]
    row = request["data"][0]
    assert param.EditProductCategories.model_fields["categories"].examples == [request["data"]]
    assert param.EditProductCategories.model_validate_params({"data": request["data"]}) == request
    assert {k: v.examples[0] for k, v in param.EditProductCategory.model_fields.items()} == {
        "category_id": row["id"], "category_name": row["title"],
        "category_code": row["category_code"], "parent_category_id": row["parent_cid"],
    }
    wrapped = load_json_bytes((folder / entry["fixture"]).read_bytes())
    projected = ProductCategories.model_validate(wrapped["response"]).model_dump()
    shown = validate_documentation(ProductAPI.EditProductCategories, ProductCategories)
    assert shown == projected | {"request_id": shown["request_id"], "response_time": shown["response_time"]}


