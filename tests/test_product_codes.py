"""Offline public SDK and redacted fixture acceptance for ProductCodes."""
from __future__ import annotations
from lingxingapi.base.api import parse_response_data


from support.collections import checked_request_bindings
from support.collections.product_codes import public_evidence

import ast
import asyncio
import inspect
import textwrap
from collections.abc import Mapping
from hashlib import sha256
from pathlib import Path

import pytest
from lingxingapi import errors
from lingxingapi.product.api import ProductAPI
from lingxingapi.product.schema import ProductCode, ProductCodes
from product_codes_contract import validate_product_codes_response
from response_contract import ContractError, load_json_bytes

_ROUTE: str = "/listing/publish/api/upc/upcList"
_DIR: Path = Path(__file__).resolve().parent / "fixtures/product/product_codes"
_LABELS: tuple[str, ...] = (
    "first-two", "offset-one", "offset-twenty", "omitted", "length-200",
    "tail", "offset-one-only", "explicit-none", "first-two-repeat",
)


def _example() -> dict[str, object]:
    return {
        "code": 0, "msg": "示例成功", "request_id": "example",
        "data": {"total": 3, "list": [{
            "id": 101, "commodity_code": "0000000000001", "code_type": "UPC", "remark": "",
            "is_used": 0, "is_used_desc": "未使用", "created_user_id": 201,
            "gmt_create": "2000-01-01 00:00:00", "use_user_id": 0, "use_time": "",
        }]},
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
    ({}, {}), ({"offset": None, "length": None}, {}),
    ({"offset": None}, {}), ({"length": None}, {}),
    ({"offset": 0}, {"offset": 0}), ({"length": 0}, {"length": 0}),
    ({"offset": 0, "length": 0}, {"offset": 0, "length": 0}),
    ({"length": 1}, {"length": 1}), ({"length": 199}, {"length": 199}),
    ({"length": 200}, {"length": 200}), ({"length": 201}, {"length": 201}),
    ({"offset": 2, "length": 20}, {"offset": 2, "length": 20}),
    ({"offset": 2**63}, {"offset": 2**63}),
    ({"offset": " 002 ", "length": "020"}, {"offset": 2, "length": 20}),
    ({"offset": 2.0, "length": 20.0}, {"offset": 2, "length": 20}),
    ({"offset": False, "length": True}, {"offset": 0, "length": 1}),
))
def test_product_codes_signed_wire(arguments: dict[str, object], wire: dict[str, object]) -> None:
    stub = SignedStub()
    result = asyncio.run(ProductAPI.ProductCodes(stub, **arguments))
    assert stub.calls == [("POST", _ROUTE, wire)]
    assert (result.response_count, result.total_count, result.message) == (1, 3, "示例成功")
    assert result.data[0].code == "0000000000001"


@pytest.mark.parametrize("key", ["offset", "length"])
@pytest.mark.parametrize("value", [-1, 0.5, "", " ", "bad", [], {}])
def test_product_codes_invalid_parameter_does_not_send(key: str, value: object) -> None:
    stub = SignedStub()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(ProductAPI.ProductCodes(stub, **{key: value}))
    assert not stub.calls


def test_product_codes_unexpected_keyword_does_not_send() -> None:
    stub = SignedStub()
    with pytest.raises(TypeError):
        asyncio.run(ProductAPI.ProductCodes(stub, sku="example"))
    assert not stub.calls


def test_product_codes_vendor_invalid_length_remains_an_error() -> None:
    body = b'{"code":1003,"msg":"length","data":null,"request_id":"example"}'
    with pytest.raises(errors.UnknownRequestError):
        parse_response_data(_ROUTE, body, False)


@pytest.mark.parametrize(("additional", "expected"), [
    ({"msg": "备用提示"}, "备用提示"), ({"message": "主提示", "msg": "备用提示"}, "主提示"),
    ({"message": None, "msg": "备用提示"}, "success"),
    ({"msg": None}, "success"), ({}, "success"), ({"message": "", "msg": "备用提示"}, ""),
])
def test_product_codes_local_message_alias(additional: dict[str, object], expected: str) -> None:
    raw = _example()
    del raw["msg"]
    assert ProductCodes.model_validate({**raw, **additional}).message == expected


@pytest.mark.parametrize(("level", "key"), [
    ("root", "msg"), ("root", "extra"), ("data", "list"),
    ("data", "extra"), ("entry", "remark"), ("entry", "extra"),
])
def test_product_codes_contract_rejects_missing_or_extra(level: str, key: str) -> None:
    raw = _example()
    data = raw["data"]
    target = {"root": raw, "data": data, "entry": data["list"][0]}[level]
    if key in target:
        del target[key]
    else:
        target[key] = 1
    with pytest.raises(ContractError):
        validate_product_codes_response(raw)


def test_product_codes_empty_keeps_source_total() -> None:
    raw = _example()
    raw["data"]["list"] = []
    parsed = validate_product_codes_response(raw)
    assert parsed.data == [] and (parsed.response_count, parsed.total_count) == (0, 3)


def test_product_codes_formal_fixtures() -> None:
    """Check formally published fixture bytes without touching raw or pass files."""
    from sample_collection import validate_fixture_inventory

    ENDPOINT = "product.ProductCodes"

    path = _DIR / "product_codes-manifest.json"
    manifest = load_json_bytes(path.read_bytes())
    assert tuple(entry["label"] for entry in manifest["samples"]) == _LABELS
    names = {f"product_codes-{label}.json" for label in _LABELS}
    assert {f.name for f in _DIR.glob("*.json")} == names | {path.name}
    by_label: dict[str, dict[str, object]] = {}
    counts: list[int] = []
    for label, entry in zip(_LABELS, manifest["samples"], strict=True):
        assert entry["fixture"] == f"product_codes-{label}.json"
        body = (_DIR / entry["fixture"]).read_bytes()
        assert sha256(body).hexdigest() == entry["sha256"]
        wrapped = load_json_bytes(body)
        assert set(wrapped) == {"source", "endpoint", "response"}
        assert wrapped["source"] == "local_raw" and wrapped["endpoint"] == ENDPOINT
        raw = wrapped["response"]
        by_label[label] = raw
        parsed = validate_product_codes_response(raw)
        assert parsed.total_count == 1
        counts.append(parsed.response_count)
        for row in parsed.data:
            assert (row.code_id, row.code, row.creator_id) == (10001, "0000000000001", 94000001)
            assert (row.use_user_id, row.code_note, row.use_time) == (0, "", "")
    assert counts == [1, 0, 0, 1, 1, 0, 0, 1, 1]
    validate_fixture_inventory(manifest, by_label, "product_codes")
    checked_request_bindings(manifest, by_label, "5bbb9b2daf6737a6b6a6b5ba22117ac2e669a30ee2225eb7ea9b767f90960ae6")
    public_evidence(by_label)


def test_product_codes_docs_use_the_formal_redacted_record() -> None:
    wrapped = load_json_bytes((_DIR / "product_codes-first-two.json").read_bytes())
    expected = validate_product_codes_response(wrapped["response"]).model_dump()
    doc = inspect.getdoc(ProductAPI.ProductCodes)
    assert doc
    header, call, preview = doc.split(".. code-block:: python")
    assert all(section in header for section in ("Args:", "Returns:", "Examples:"))
    assert "ProductCodes(" in call and ".model_dump()" in call
    shown = ast.literal_eval(textwrap.dedent(preview))
    assert tuple(shown) == tuple(expected)
    static_response_time = shown["response_time"]
    assert type(static_response_time) is str
    assert expected | {"response_time": static_response_time} == shown
    record = shown["data"][0]
    assert all(field.examples == [record[name]] for name, field in ProductCode.model_fields.items())
    assert ProductCodes.model_fields["data"].examples == [[record]]
    assert ProductCodes.model_fields["message"].examples == [shown["message"]]
