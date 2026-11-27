"""Offline request, strict model contract and approved ProductGlobalAttributes fixtures."""
from __future__ import annotations

from support.collections import checked_request_bindings
from support.collections.product_global_attributes import public_evidence

import ast
import asyncio
import inspect
import textwrap
from hashlib import sha256
from pathlib import Path

import pytest
from lingxingapi import errors
from lingxingapi.product.api import ProductAPI
from lingxingapi.product.schema import ProductGlobalAttribute, ProductGlobalAttributes, ProductGlobalAttributeValue
from product_global_attributes_contract import validate_product_global_attributes_response
from response_contract import ContractError, load_json_bytes

_ROUTE: str = "/erp/sc/routing/storage/attribute/attributeList"
_DIR: Path = Path(__file__).resolve().parent / "fixtures/product/product_global_attributes"
_LABELS: tuple[str, ...] = (
    "first-two", "length-one", "length-two", "offset-one", "omitted", "length-one-only", "offset-zero-only",
    "explicit-none", "length-200", "length-zero", "tail", "first-two-repeat",
)
_COUNTS: tuple[int, ...] = (2, 1, 2, 1, 2, 1, 2, 2, 2, 2, 0, 2)


def _example() -> dict[str, object]:
    return {
        "code": 0, "message": "success", "error_details": [], "request_id": "example",
        "response_time": "2000-01-01 00:00:00", "total": 0,
        "data": {"total": 2, "list": [{
            "pa_id": 101, "attr_name": "示例属性", "attr_code": "", "create_time": "2000-01-01 00:00:00",
            "item_list": [{
                "pa_id": 101, "pai_id": 201, "attr_val_code": "", "attr_value": "示例值",
                "create_time": "2000-01-02 00:00:00",
            }],
        }]},
    }


class _SigningBoundary:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, dict[str, object]]] = []

    async def _request_with_sign(self, method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        self.calls.append((method, url, body))
        return _example()


@pytest.mark.parametrize(("arguments", "wire"), [
    ({}, {}), ({"offset": None, "length": None}, {}), ({"offset": None, "length": 1}, {"length": 1}),
    ({"offset": 0}, {"offset": 0}), ({"length": 0}, {"length": 0}), ({"length": 200}, {"length": 200}),
    ({"length": 201}, {"length": 201}), ({"offset": 1, "length": 2}, {"offset": 1, "length": 2}),
    ({"offset": " 002 ", "length": "020"}, {"offset": 2, "length": 20}),
    ({"offset": 2.0, "length": 20.0}, {"offset": 2, "length": 20}),
    ({"offset": False, "length": True}, {"offset": 0, "length": 1}),
])
def test_product_global_attributes_signed_wire(arguments: dict[str, object], wire: dict[str, object]) -> None:
    stub = _SigningBoundary()
    model = asyncio.run(ProductAPI.ProductGlobalAttributes(stub, **arguments))
    assert stub.calls == [("POST", _ROUTE, wire)]
    assert model.model_dump() == validate_product_global_attributes_response(_example()).model_dump()


@pytest.mark.parametrize("key", ["offset", "length"])
@pytest.mark.parametrize("value", [-1, 0.5, "", "invalid", [], {}])
def test_product_global_attributes_invalid_parameter_does_not_send(key: str, value: object) -> None:
    stub = _SigningBoundary()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(ProductAPI.ProductGlobalAttributes(stub, **{key: value}))
    assert stub.calls == []


def test_product_global_attributes_unrecognized_keyword_does_not_send() -> None:
    stub = _SigningBoundary()
    with pytest.raises(TypeError):
        asyncio.run(ProductAPI.ProductGlobalAttributes(stub, attr_id=1))
    assert stub.calls == []


@pytest.mark.parametrize(("level", "key"), [
    ("root", "total"), ("root", "extra"), ("page", "list"), ("page", "extra"),
    ("attr", "attr_code"), ("attr", "extra"), ("value", "attr_val_code"), ("value", "extra"),
])
def test_product_global_attributes_strict_keys(level: str, key: str) -> None:
    raw = _example()
    page = raw["data"]
    row = page["list"][0]
    target = {"root": raw, "page": page, "attr": row, "value": row["item_list"][0]}[level]
    if key in target:
        del target[key]
    else:
        target[key] = 1
    with pytest.raises(ContractError):
        validate_product_global_attributes_response(raw)


@pytest.mark.parametrize(("key", "value"), [
    ("pa_id", 102), ("pai_id", "201"), ("attr_value", None), ("create_time", "2000-01-02T00:00:00Z"),
])
def test_product_global_attributes_strict_value_relationship_and_types(key: str, value: object) -> None:
    raw = _example()
    raw["data"]["list"][0]["item_list"][0][key] = value
    with pytest.raises(ContractError):
        validate_product_global_attributes_response(raw)


def test_product_global_attributes_empty_page_preserves_nested_total() -> None:
    raw = _example()
    raw["data"]["list"] = []
    parsed = validate_product_global_attributes_response(raw)
    assert parsed.data == [] and (parsed.response_count, parsed.total_count) == (0, 2)


def test_product_global_attributes_formal_fixtures() -> None:
    from sample_collection import validate_fixture_inventory

    ENDPOINT = "product.ProductGlobalAttributes"

    manifest_name = "product_global_attributes-manifest.json"
    manifest = load_json_bytes((_DIR / manifest_name).read_bytes())
    assert tuple(entry["label"] for entry in manifest["samples"]) == _LABELS
    assert {path.name for path in _DIR.glob("*.json")} == {
        manifest_name, *(f"product_global_attributes-{label}.json" for label in _LABELS),
    }
    by_label: dict[str, dict[str, object]] = {}
    dumps: dict[str, list[dict[str, object]]] = {}
    for label, entry, count in zip(_LABELS, manifest["samples"], _COUNTS, strict=True):
        assert entry["fixture"] == f"product_global_attributes-{label}.json"
        fixture = (_DIR / entry["fixture"]).read_bytes()
        assert sha256(fixture).hexdigest() == entry["sha256"]
        wrapped = load_json_bytes(fixture)
        assert set(wrapped) == {"source", "endpoint", "response"}
        assert wrapped["source"] == "local_raw" and wrapped["endpoint"] == ENDPOINT
        raw = wrapped["response"]
        by_label[label] = raw
        parsed = validate_product_global_attributes_response(raw)
        assert (parsed.response_count, parsed.total_count) == (count, 2)
        dumps[label] = parsed.model_dump()["data"]
        assert all(not row.attr_code and all(not val.attr_value_code for val in row.attr_values) for row in parsed.data)
    first = dumps["first-two"]
    assert [len(row["attr_values"]) for row in first] == [2, 5]
    for label in _LABELS:
        expected = {"length-one": first[:1], "length-one-only": first[:1], "offset-one": first[1:], "tail": []}
        assert dumps[label] == expected.get(label, first)
    validate_fixture_inventory(manifest, by_label, "product_global_attributes")
    checked_request_bindings(manifest, by_label, "7d7aac2d10033c8e8d020c5ac4ad794eb8560fdee90fec22acb386e1deb9b1ba")
    public_evidence(by_label)


def test_product_global_attributes_docs_use_formal_redacted_record() -> None:
    wrapped = load_json_bytes((_DIR / "product_global_attributes-first-two.json").read_bytes())
    expected = validate_product_global_attributes_response(wrapped["response"]).model_dump()
    expected["data"] = expected["data"][:1]
    expected["data"][0]["attr_values"] = expected["data"][0]["attr_values"][:1]
    doc = inspect.getdoc(ProductAPI.ProductGlobalAttributes)
    assert doc
    header, call, preview = doc.split(".. code-block:: python")
    assert all(part in header for part in ("Args:", "Returns:", "Examples:"))
    assert "ProductGlobalAttributes(" in call and ".model_dump()" in call
    shown = ast.literal_eval(textwrap.dedent(preview))
    assert tuple(shown) == tuple(expected)
    assert shown == expected | {"request_id": shown["request_id"], "response_time": shown["response_time"]}
    parent = shown["data"][0]
    child = parent["attr_values"][0]
    assert all(field.examples == [parent[key]] for key, field in ProductGlobalAttribute.model_fields.items())
    assert all(field.examples == [child[key]] for key, field in ProductGlobalAttributeValue.model_fields.items())
    assert ProductGlobalAttributes.model_fields["data"].examples == [[parent]]

_WRITE_ROUTE: str = "/erp/sc/routing/storage/attribute/set"
_WRITE_DIR: Path = _DIR.with_name("edit_product_global_attribute")
_WRITE_LABELS: tuple[str, ...] = ("create", "duplicate", "rename-parent", "rename-value", "append", "restore")


def _attr_write_manifest() -> dict[str, object]:
    return load_json_bytes((_WRITE_DIR / "edit_product_global_attribute-manifest.json").read_bytes())


def _attr_write_fixture(label: str) -> tuple[dict[str, object], dict[str, object]]:
    row = next(r for r in _attr_write_manifest()["samples"] if r["label"] == label)
    content = (_WRITE_DIR / row["fixture"]).read_bytes()
    assert sha256(content).hexdigest() == row["sha256"]
    fixture = load_json_bytes(content)
    assert set(fixture) == {"source", "endpoint", "response"}
    assert fixture["endpoint"] == "product.EditProductGlobalAttribute" and fixture["source"] == "local_raw"
    return row, fixture["response"]


@pytest.mark.parametrize(("label", "n"), [("create", 2), ("duplicate", None), ("rename-parent", None),
                                         ("rename-value", None), ("append", 1), ("restore", None)])
def test_edit_product_global_attribute_formal_sdk_replay(label: str, n: int | None) -> None:
    import json
    from edit_product_global_attribute_contract import validate_edit_product_global_attribute_response
    from lingxingapi.base.api import BaseAPI
    from lingxingapi.product.schema import EditProductGlobalAttributeResult, EditProductGlobalAttribute

    sample, raw = _attr_write_fixture(label)
    calls: list[tuple[str, str, object]] = []

    class Boundary:
        async def _request_with_sign(self, method: str, url: str, *, body: object) -> object:
            calls.append((method, url, body))
            return BaseAPI._handle_response_data(self, url, json.dumps(raw, ensure_ascii=False).encode(), False)

    wire = sample["request"]
    previous = [{"attr_value": v["attr_value"], "attr_value_id": v["pai_id"]} if "pai_id" in v else v["attr_value"]
                for v in wire["attr_values"]]
    expected = validate_edit_product_global_attribute_response(raw, scenario=sample["scenario"])
    boundary = Boundary()
    if label == "duplicate":
        assert expected is None
        with pytest.raises(errors.UnknownRequestError, match="301000") as thrown:
            asyncio.run(ProductAPI.EditProductGlobalAttribute(boundary, wire["attr_name"], previous, attr_id=wire.get("pa_id")))
        assert raw["error_details"] in str(thrown.value)
    else:
        result = asyncio.run(ProductAPI.EditProductGlobalAttribute(boundary, wire["attr_name"], previous, attr_id=wire.get("pa_id")))
        assert type(result) is EditProductGlobalAttributeResult and expected is not None
        assert result.model_dump() == expected.model_dump() and result.model_dump_json() == expected.model_dump_json()
        assert tuple(result.model_dump()) == ("code", "message", "errors", "request_id", "response_time", "data")
        if n is None:
            assert raw["data"] is None
            assert result.data == [] and "data" in result.model_fields_set
        else:
            assert len(result.data) == n and all(type(x) is EditProductGlobalAttribute for x in result.data)
    assert calls == [("POST", _WRITE_ROUTE, wire)]


def test_edit_product_global_attribute_omitted_data_preserves_default() -> None:
    from lingxingapi.product.schema import EditProductGlobalAttributeResult

    missing = EditProductGlobalAttributeResult.model_validate({"code": 0})
    assert "data" not in missing.model_fields_set
    null = EditProductGlobalAttributeResult.model_validate({"code": 0, "data": None})
    empty = EditProductGlobalAttributeResult.model_validate({"code": 0, "data": []})
    for result in (null, empty):
        assert "data" in result.model_fields_set
    for result in (missing, null, empty):
        assert result.model_dump()["data"] == []
        assert '"data":[]' in result.model_dump_json()
    assert len({id(result.data) for result in (missing, null, empty)}) == 3
    assert missing.data is not EditProductGlobalAttributeResult.model_validate({"code": 0}).data


@pytest.mark.parametrize("data", [{}, "", 0, [None], [{"pa_id": 1}]])
def test_edit_product_global_attribute_rejects_malformed_response_data(data: object) -> None:
    from pydantic import ValidationError
    from lingxingapi.product.schema import EditProductGlobalAttributeResult

    with pytest.raises(ValidationError) as error:
        EditProductGlobalAttributeResult.model_validate({"code": 0, "data": data})
    assert error.value.errors()[0]["loc"][0] == "data"


@pytest.mark.parametrize("values", [None, [" "], [{}], [{"attr_value": "A", "attr_value_id": -1}]])
def test_edit_product_global_attribute_invalid_input_does_not_send(values: object) -> None:
    boundary = _SigningBoundary()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(ProductAPI.EditProductGlobalAttribute(boundary, "示例", values))
    assert boundary.calls == []


def test_edit_product_global_attribute_public_fixture_index() -> None:
    published = _attr_write_manifest()
    assert tuple(r["label"] for r in published["samples"]) == _WRITE_LABELS
    for label in _WRITE_LABELS:
        _attr_write_fixture(label)

