"""Offline SDK, source contract and formal fixture checks for ProductGlobalTags."""
from __future__ import annotations

from support.collections import checked_request_bindings
from support.collections.product_global_tags import public_evidence

import ast
import asyncio
import inspect
import textwrap
from hashlib import sha256
from pathlib import Path

import pytest
from lingxingapi.product.api import ProductAPI
from lingxingapi.product.schema import ProductGlobalTag, ProductGlobalTags
from product_global_tags_contract import validate_product_global_tags_response
from response_contract import ContractError, load_json_bytes

_ROUTE: str = "/label/operation/v1/label/product/list"
_DIR: Path = Path(__file__).resolve().parent / "fixtures/product/product_global_tags"
_LABELS: tuple[str, ...] = ("initial", "stable-read-control")


def _example() -> dict[str, object]:
    return {
        "code": 0,
        "message": "success",
        "request_id": "example",
        "response_time": "2000-01-01 00:00:00",
        "data": {"total": 2, "list": [
            {"label_id": "001", "label_name": "示例一", "gmt_created": 1700000000001},
            {"label_id": "002", "label_name": "示例二", "gmt_created": 1700000000002},
        ]},
    }


class _SigningBoundary:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    async def _request_with_sign(self, method: str, url: str) -> dict[str, object]:
        self.calls.append((method, url))
        return _example()


def test_product_global_tags_signed_wire() -> None:
    stub = _SigningBoundary()
    response = asyncio.run(ProductAPI.ProductGlobalTags(stub))
    assert stub.calls == [("GET", _ROUTE)]
    assert response.model_dump() == validate_product_global_tags_response(_example()).model_dump()


@pytest.mark.parametrize("arguments", [
    {"offset": 0}, {"length": 100}, {"tag_id": 1}, {"tag_name": "example"}, {"offset": None},
])
def test_product_global_tags_unsupported_arguments_do_not_send(arguments: dict[str, object]) -> None:
    stub = _SigningBoundary()
    with pytest.raises(TypeError):
        asyncio.run(ProductAPI.ProductGlobalTags(stub, **arguments))
    assert stub.calls == []


def test_product_global_tags_unexpected_positional_argument_does_not_send() -> None:
    stub = _SigningBoundary()
    with pytest.raises(TypeError):
        asyncio.run(ProductAPI.ProductGlobalTags(stub, 0))
    assert stub.calls == []


@pytest.mark.parametrize(("level", "key"), [
    ("root", "response_time"), ("root", "extra"), ("data", "total"),
    ("data", "extra"), ("row", "label_id"), ("row", "extra"),
])
def test_product_global_tags_strict_keys(level: str, key: str) -> None:
    raw = _example()
    data = raw["data"]
    target = {"root": raw, "data": data, "row": data["list"][0]}[level]
    if key in target:
        del target[key]
    else:
        target[key] = 1
    with pytest.raises(ContractError):
        validate_product_global_tags_response(raw)


@pytest.mark.parametrize(("key", "value"), [
    ("label_id", 1), ("label_id", "not-numeric"), ("label_name", None), ("gmt_created", "1700000000001"),
])
def test_product_global_tags_source_types(key: str, value: object) -> None:
    raw = _example()
    raw["data"]["list"][0][key] = value
    with pytest.raises(ContractError):
        validate_product_global_tags_response(raw)


def test_product_global_tags_rejects_inconsistent_total() -> None:
    raw = _example()
    raw["data"]["total"] = 3
    with pytest.raises(ContractError):
        validate_product_global_tags_response(raw)


def test_product_global_tags_formal_fixtures() -> None:
    from sample_collection import validate_fixture_inventory

    ENDPOINT = "product.ProductGlobalTags"

    path = _DIR / "product_global_tags-manifest.json"
    manifest = load_json_bytes(path.read_bytes())
    assert tuple(entry["label"] for entry in manifest["samples"]) == _LABELS
    assert {f.name for f in _DIR.glob("*.json")} == {
        path.name, *(f"product_global_tags-{label}.json" for label in _LABELS),
    }
    by_label: dict[str, dict[str, object]] = {}
    lists: list[list[ProductGlobalTag]] = []
    for label, entry in zip(_LABELS, manifest["samples"], strict=True):
        assert entry["fixture"] == f"product_global_tags-{label}.json"
        body = (_DIR / entry["fixture"]).read_bytes()
        assert sha256(body).hexdigest() == entry["sha256"]
        wrapped = load_json_bytes(body)
        assert set(wrapped) == {"source", "endpoint", "response"}
        assert wrapped["source"] == "local_raw" and wrapped["endpoint"] == ENDPOINT
        raw = wrapped["response"]
        by_label[label] = raw
        parsed = validate_product_global_tags_response(raw)
        assert (parsed.response_count, parsed.total_count) == (4, 4)
        lists.append(parsed.data)
    assert by_label["initial"]["data"] == by_label["stable-read-control"]["data"]
    assert lists[0] == lists[1]
    validate_fixture_inventory(manifest, by_label, "product_global_tags")
    checked_request_bindings(manifest, by_label, "fa5526fc660c40e98fe8bfb997943bde6877315c1da80d495403a31630c3c523")
    public_evidence(by_label)


def test_product_global_tags_docs_use_first_formal_redacted_record() -> None:
    wrapped = load_json_bytes((_DIR / "product_global_tags-initial.json").read_bytes())
    expected = validate_product_global_tags_response(wrapped["response"]).model_dump()
    expected["data"] = expected["data"][:1]
    doc = inspect.getdoc(ProductAPI.ProductGlobalTags)
    assert doc
    header, call, preview = doc.split(".. code-block:: python")
    assert "Returns:" in header and "Examples:" in header and "Args:" not in header
    assert "ProductGlobalTags()" in call and ".model_dump()" in call
    shown = ast.literal_eval(textwrap.dedent(preview))
    assert tuple(shown) == tuple(expected)
    assert shown == expected
    first = shown["data"][0]
    assert all(field.examples == [first[name]] for name, field in ProductGlobalTag.model_fields.items())
    assert ProductGlobalTags.model_fields["data"].examples == [[first]]


# Creation is a distinct write endpoint; the existing read fixtures stay unchanged.
_WRITE: str = "/label/operation/v1/label/product/create"
_WRITE_DIR: Path = Path(__file__).resolve().parent / "fixtures/product/create_product_global_tag"


class _CreateBoundary:
    _code1_routes: tuple[str, ...] = ()

    def __init__(self, raw: dict[str, object]) -> None:
        self.raw = raw
        self.calls: list[tuple[str, str, object]] = []

    async def _request_with_sign(self, method: str, url: str, *, body: object) -> object:
        import json
        from lingxingapi.base.api import BaseAPI

        self.calls.append((method, url, body))
        return BaseAPI._handle_response_data(self, url, json.dumps(self.raw, ensure_ascii=False).encode(), False)


@pytest.mark.parametrize("label", ["create", "duplicate"])
def test_create_product_global_tag_formal_fixture_public_entry(label: str) -> None:
    from create_product_global_tag_contract import SCENARIOS, validate_create_product_global_tag_response
    from lingxingapi.errors import UnknownRequestError

    m = load_json_bytes((_WRITE_DIR / "create_product_global_tag-manifest.json").read_bytes())
    item, = (entry for entry in m["samples"] if entry["label"] == label)
    content = (_WRITE_DIR / item["fixture"]).read_bytes()
    assert sha256(content).hexdigest() == item["sha256"]
    fixture = load_json_bytes(content)
    assert fixture["endpoint"] == "product.CreateProductGlobalTag" and fixture["source"] == "local_raw"
    assert item["scenario"] == SCENARIOS[label]
    raw = fixture["response"]
    expected = validate_create_product_global_tag_response(raw, scenario=SCENARIOS[label])
    stub = _CreateBoundary(raw)
    name = item["request"]["label"]
    if label == "duplicate":
        assert expected is None and raw["data"] is None
        with pytest.raises(UnknownRequestError, match="系统中已存在此标签"):
            asyncio.run(ProductAPI.CreateProductGlobalTag(stub, name))
    else:
        actual = asyncio.run(ProductAPI.CreateProductGlobalTag(stub, name))
        assert actual.model_dump() == expected.model_dump()
        assert actual.model_dump_json() == expected.model_dump_json()
        assert actual.data.tag_name == name and type(actual.data.tag_id) is int
    assert stub.calls == [("POST", _WRITE, {"label": name})]


@pytest.mark.parametrize("name", ["", "  ", None, 3, True])
def test_create_product_global_tag_invalid_does_not_send(name: object) -> None:
    from lingxingapi.errors import InvalidParametersError

    stub = _CreateBoundary({})
    with pytest.raises(InvalidParametersError):
        asyncio.run(ProductAPI.CreateProductGlobalTag(stub, name))
    assert stub.calls == []


@pytest.mark.parametrize(("source", "wire"), [
    ("  测试标签  ", "测试标签"), ("SDK Tag", "SDK Tag"), ("X" * 16, "X" * 16), (b"SDKTag", "SDKTag"),
])
def test_create_product_global_tag_existing_sdk_validation(source: object, wire: str) -> None:
    raw = {"code": 0, "message": "success", "request_id": "demo", "response_time": "2001-05-07 05:14:42",
           "data": {"label_name": wire, "label_id": "780000000000000101"}}
    stub = _CreateBoundary(raw)
    result = asyncio.run(ProductAPI.CreateProductGlobalTag(stub, source))
    assert stub.calls == [("POST", _WRITE, {"label": wire})]
    assert result.data.tag_name == wire


def test_create_product_global_tag_formal_collection_examples() -> None:
    import re

    from lingxingapi.product.param import CreateProductGlobalTag as Request
    from lingxingapi.product.schema import CreateProductGlobalTag, CreateProductGlobalTagResult
    ENDPOINT = "product.ProductGlobalTags"

    manifest = load_json_bytes((_WRITE_DIR / "create_product_global_tag-manifest.json").read_bytes())
    raws: dict[str, dict[str, object]] = {}
    for e in manifest["samples"]:
        raws[e["label"]] = load_json_bytes((_WRITE_DIR / e["fixture"]).read_bytes())["response"]
    assert set(raws) == {"create", "duplicate"}
    created = CreateProductGlobalTagResult.model_validate(raws["create"]).model_dump()
    doc = inspect.getdoc(ProductAPI.CreateProductGlobalTag)
    assert doc is not None
    blocks = [textwrap.dedent(x).strip() for x in re.split(r"^\s*\.\. code-block:: python\n\n", doc, flags=re.M)[1:]]
    assert len(blocks) == 2
    compile(blocks[0], "creation example", "exec", ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    assert ast.literal_eval(blocks[1]) == created
    assert Request.model_fields["tag_name"].examples == [created["data"]["tag_name"]]
    assert CreateProductGlobalTagResult.model_fields["data"].examples == [created["data"]]
    assert {k: f.examples for k, f in CreateProductGlobalTag.model_fields.items()} == {k: [v] for k, v in created["data"].items()}


_MUTATION_FIXTURES: Path = Path(__file__).resolve().parent / "fixtures/product"


@pytest.mark.parametrize(("endpoint","prefix","label"), [
    ("SetProductTag","set_product_tag",x) for x in ("set-1x1","set-1x2","set-2x1","set-mixed","set-3x3","set-type2-p1")
] + [
    ("UnsetProductTag","unset_product_tag",x) for x in
    ("unset-1x1","unset-1x2","unset-2x1","unset-mixed","unset-3x3","unset-type2-single","unset-type2-two")
])
def test_product_tag_mutation_public_fixture(endpoint: str,prefix: str,label: str)->None:
    from lingxingapi.base.schema import ResponseResult
    from product_tag_mutation_contract import validate_product_tag_response

    folder=_MUTATION_FIXTURES/prefix
    manifest=load_json_bytes((folder/(prefix+"-manifest.json")).read_bytes())
    entry,=(x for x in manifest["samples"] if x["label"]==label)
    body=(folder/entry["fixture"]).read_bytes()
    assert sha256(body).hexdigest()==entry["sha256"]
    fixture=load_json_bytes(body)
    assert fixture["source"]=="local_raw" and fixture["endpoint"]=="product."+endpoint
    raw=fixture["response"]
    expected=validate_product_tag_response(raw,endpoint="product."+endpoint,scenario=entry["scenario"])
    request=entry["request"]
    stub=_CreateBoundary(raw)
    result=asyncio.run(getattr(ProductAPI,endpoint)(stub,request["type"],*(
        {"lsku":r["sku"],"tag_names":r["label_list"]} for r in request["detail_list"])))
    assert type(result) is ResponseResult and result.data is None
    assert result.model_dump()==expected.model_dump() and result.model_dump_json()==expected.model_dump_json()
    route="/label/operation/v1/label/product/"+("mark" if endpoint=="SetProductTag" else "unmarkLabel")
    assert stub.calls==[("POST",route,request)]


@pytest.mark.parametrize("endpoint",["SetProductTag","UnsetProductTag"])
@pytest.mark.parametrize("input_",[
    {"lsku":" ","tag_names":["X"]},{"tag_names":["X"]},{"lsku":"SKU","tag_names":[3]},
])
def test_product_tag_mutation_invalid_has_no_request(endpoint: str,input_: dict[str,object])->None:
    from lingxingapi.errors import InvalidParametersError

    stub=_CreateBoundary({})
    with pytest.raises(InvalidParametersError):
        asyncio.run(getattr(ProductAPI,endpoint)(stub,1,input_))
    assert not stub.calls


@pytest.mark.parametrize(("endpoint","name"),[
    ("SetProductTag","set_product_tag"),("UnsetProductTag","unset_product_tag"),
])
def test_product_tag_mutation_public_examples(endpoint: str,name: str)->None:
    from documentation_contract import documentation_example

    folder=_MUTATION_FIXTURES/name
    manifest=load_json_bytes((folder/(name+"-manifest.json")).read_bytes())
    raws={line["label"]:load_json_bytes((folder/line["fixture"]).read_bytes())["response"] for line in manifest["samples"]}
    _,shown=documentation_example(getattr(ProductAPI,endpoint))
    from lingxingapi.base.schema import ResponseResult

    assert shown == ResponseResult.model_validate(next(iter(raws.values()))).model_dump()



@pytest.mark.parametrize("endpoint", ["SetProductTag", "UnsetProductTag"])
def test_product_tag_mutation_new_sdk_name_and_wire_alias(endpoint: str) -> None:
    from lingxingapi.errors import InvalidParametersError
    from lingxingapi.product.param import MapOfProductAndTags

    model = MapOfProductAndTags.model_validate({"lsku": " DEMO ", "tag_names": " 示例标签 "})
    assert model.tag_names == ["示例标签"]
    assert set(MapOfProductAndTags.model_fields) == {"lsku", "tag_names"}
    assert model.model_dump_params() == {"sku": "DEMO", "label_list": ["示例标签"]}
    stub = _CreateBoundary({"code": 0, "message": "success", "data": None})
    call = getattr(ProductAPI, endpoint)
    with pytest.raises(InvalidParametersError, match="label_list"):
        asyncio.run(call(stub, 1, {"lsku": "DEMO", "tags": ["示例标签"]}))
    assert stub.calls == []
    asyncio.run(call(stub, 1, {"lsku": " DEMO ", "tag_names": " 示例标签 "}))
    asyncio.run(call(stub, 1, {"sku": "DEMO", "label_list": ["示例标签"]}))
    route = "/label/operation/v1/label/product/" + ("mark" if endpoint == "SetProductTag" else "unmarkLabel")
    expected = {"type": 1, "detail_list": [{"sku": "DEMO", "label_list": ["示例标签"]}]}
    assert stub.calls == [("POST", route, expected), ("POST", route, expected)]
