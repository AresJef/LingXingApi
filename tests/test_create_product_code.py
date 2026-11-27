"""Offline public request and source contracts for CreateProductCode."""
from __future__ import annotations

import ast
import asyncio
import json
from hashlib import sha256
from pathlib import Path

import pytest

from create_product_code_contract import SCENARIOS, validate_create_product_code_response
from lingxingapi.base.api import BaseAPI
from lingxingapi.product.schema import CreateProductCodeResult
from lingxingapi.errors import InvalidParametersError, UnknownRequestError
from lingxingapi.product.api import ProductAPI
from lingxingapi.product.route import CREATE_PRODUCT_CODE
from response_contract import ContractError

_EXAMPLE: str = "400000000008"


class SignedBoundary:
    _code1_routes: tuple[str, ...] = ()

    def __init__(self, data: object, code: int = 0, msg: str = "成功") -> None:
        self.raw: bytes = json.dumps({"code": code, "msg": msg, "data": data, "request_id": "offline"},
                                     ensure_ascii=False).encode()
        self.calls: list[tuple[str, str, object]] = []

    async def _request_with_sign(self, method: str, url: str, *, body: object) -> object:
        self.calls.append((method, url, body))
        return BaseAPI._handle_response_data(self, url, self.raw, False)


@pytest.mark.parametrize(("kind", "codes", "wire_kind", "wire_codes"), (
    ("UPC", (), "UPC", []),
    (" UPC ", (" 012345678905 ",), "UPC", ["012345678905"]),
    ("ean", ("1234", "0012", "1234"), "ean", ["1234", "0012", "1234"]),
    ("ISBN", ("000000006X",), "ISBN", ["000000006X"]),
    ("OTHER", ("a-!",), "OTHER", ["a-!"]),
    ("UPC", ("1",) * 200, "UPC", ["1"] * 200),
    ("UPC", ("1",) * 201, "UPC", ["1"] * 201),
))
def test_create_product_code_signed_request(kind: str, codes: tuple[str, ...], wire_kind: str, wire_codes: list[str]) -> None:
    boundary = SignedBoundary(wire_codes)
    result = asyncio.run(ProductAPI.CreateProductCode(boundary, kind, *codes))
    assert type(result) is CreateProductCodeResult
    assert boundary.calls == [("POST", CREATE_PRODUCT_CODE, {"code_type": wire_kind, "commodity_codes": wire_codes})]
    assert result.data == wire_codes


@pytest.mark.parametrize("arguments", (
    ("", "001"), (" ", "001"), (None, "001"), (1, "001"),
    ("UPC", " "), ("UPC", 123), ("UPC", True), ("UPC", None), ("UPC", ["01"]), ("UPC", "01", ""),
))
def test_create_product_code_invalid_never_sends(arguments: tuple[object, ...]) -> None:
    boundary = SignedBoundary(None)
    with pytest.raises(InvalidParametersError):
        asyncio.run(ProductAPI.CreateProductCode(boundary, *arguments))
    assert not boundary.calls


@pytest.mark.parametrize(("code", "msg", "data"), (
    (11004, "code_string已存在，请勿重复添加", [_EXAMPLE]),
    (1003, "commodity_codes.0 必须是一个整数。", None),
))
def test_create_product_code_vendor_error_preserves_diagnostics(code: int, msg: str, data: object) -> None:
    boundary = SignedBoundary(data, code, msg)
    with pytest.raises(UnknownRequestError) as exc:
        asyncio.run(ProductAPI.CreateProductCode(boundary, "UPC", _EXAMPLE))
    assert msg in str(exc.value) and f"错误代码: {code}" in str(exc.value)
    assert len(boundary.calls) == 1


@pytest.mark.parametrize("patch", (
    {"data": [400000000008]}, {"data": []}, {"data": None}, {"msg": "other"}, {"extra": None}, {"code": True},
))
def test_captured_contract_rejects_unobserved_success_shapes(patch: dict[str, object]) -> None:
    raw = {"code": 0, "msg": "成功", "request_id": "offline", "data": [_EXAMPLE]} | patch
    with pytest.raises(ContractError):
        validate_create_product_code_response(raw, scenario=SCENARIOS["single"])


@pytest.mark.parametrize(("fields", "expected"), (
    ({"msg": "成功"}, "成功"),
    ({"message": "优先", "msg": "成功"}, "优先"),
    ({"message": None, "msg": "成功"}, "success"),
    ({"msg": None}, "success"),
    ({"msg": ""}, ""),
    ({}, "success"),
))
def test_create_product_code_message_preserves_precedence_and_fallback(fields: dict[str, object], expected: str) -> None:
    boundary = SignedBoundary(None)
    boundary.raw = json.dumps({"code": 0, "data": [400000000008, "0001"], **fields}, ensure_ascii=False).encode()
    result = asyncio.run(ProductAPI.CreateProductCode(boundary, "UPC", _EXAMPLE))
    assert type(result) is CreateProductCodeResult and result.message == expected
    assert result.data == [400000000008, "0001"] and [type(x) for x in result.data] == [int, str]


@pytest.mark.parametrize("label", tuple(SCENARIOS))
def test_create_product_code_approved_fixture_public_entrypoint(label: str) -> None:
    from create_product_code_contract import EXPECTED_CODES, MESSAGES
    from response_contract import load_json_bytes

    folder = Path(__file__).resolve().parent / "fixtures/product/create_product_code"
    manifest = load_json_bytes((folder / "create_product_code-manifest.json").read_bytes())
    entry, = (item for item in manifest["samples"] if item["label"] == label)
    fixture_bytes = (folder / entry["fixture"]).read_bytes()
    assert sha256(fixture_bytes).hexdigest() == entry["sha256"]
    fixture = load_json_bytes(fixture_bytes)
    assert fixture["source"] == "local_raw" and fixture["endpoint"] == "product.CreateProductCode"
    raw, request = fixture["response"], entry["request"]
    assert "response_time" not in raw and raw["msg"] == MESSAGES[EXPECTED_CODES[label]]
    expected = validate_create_product_code_response(raw, scenario=entry["scenario"])
    boundary = SignedBoundary(None)
    boundary.raw = json.dumps(raw, ensure_ascii=False).encode()
    if expected is None:
        with pytest.raises(UnknownRequestError) as failure:
            asyncio.run(ProductAPI.CreateProductCode(boundary, request["code_type"], *request["commodity_codes"]))
        assert raw["msg"] in str(failure.value)
        assert f"错误代码: {EXPECTED_CODES[label]}" in str(failure.value)
    else:
        actual = asyncio.run(ProductAPI.CreateProductCode(boundary, request["code_type"], *request["commodity_codes"]))
        assert type(actual) is CreateProductCodeResult
        assert actual.model_dump(exclude={"response_time"}) == expected.model_dump(exclude={"response_time"})
        assert actual.data == request["commodity_codes"]
    assert boundary.calls == [("POST", CREATE_PRODUCT_CODE, request)]


def test_create_product_code_public_collection_and_examples() -> None:
    from documentation_contract import documentation_example
    from lingxingapi.product.param import CreateProductCode
    from sample_collection import load_collection
    from response_contract import load_json_bytes

    from pathlib import Path

    path = Path(__file__).parent / "fixtures/product/create_product_code/create_product_code-manifest.json"
    _, _, responses = load_collection(path, "product.CreateProductCode", format="api-fixtures-v1")
    args, docs = documentation_example(ProductAPI.CreateProductCode)
    assert tuple(ast.literal_eval(item) for item in args.args) == ("UPC", _EXAMPLE)
    del docs["response_time"]
    assert docs == CreateProductCodeResult.model_validate(responses["single"]).model_dump(exclude={"response_time"})
    assert CreateProductCode.model_fields["codes"].examples == [[_EXAMPLE]]
    assert CreateProductCode.model_fields["code_type"].examples == ["UPC"]
