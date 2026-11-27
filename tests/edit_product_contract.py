"""Strict response contract for the observed EditProduct success scenario."""
from __future__ import annotations

import json
from typing import NoReturn

from pydantic import ValidationError

from lingxingapi.product.schema import EditProductResult
from response_contract import ContractError

SUCCESS_SCENARIO: str = "EditProduct[success]"
_ROOT: frozenset[str] = frozenset(
    ("code", "message", "error_details", "request_id", "response_time", "data", "total"),
)
_DATA: frozenset[str] = frozenset(("product_id", "sku", "sku_identifier"))


def _fail(reason: str) -> NoReturn:
    raise ContractError("difference", [f"EditProduct：{reason}"]) from None


def _nonblank(value: object) -> bool:
    return type(value) is str and bool(value.strip())


def _product_id(value: object) -> int:
    if type(value) is str and value.isascii() and value.isdigit():
        try:
            value = int(value)
        except ValueError:
            _fail("data.product_id 超出支持的数字表示范围")
    if type(value) is not int or value <= 0:
        _fail("data.product_id 须为正整数或正整数数字字符串")
    return value


def validate_edit_product_response(raw: object, *, scenario: str = SUCCESS_SCENARIO) -> EditProductResult:
    """Validate observed successful wire data and its full SDK result without echoing input values."""
    if scenario != SUCCESS_SCENARIO:
        raise ContractError("input_error", ["EditProduct 必须指定已登记场景"])
    if type(raw) is not dict or set(raw) != _ROOT:
        _fail("响应根字段不符")
    if type(raw["code"]) is not int or raw["code"] != 0:
        _fail("成功响应业务码须为整数 0")
    if type(raw["message"]) is not str or raw["message"] != "success":
        _fail("成功响应提示不符")
    if type(raw["error_details"]) is not list or raw["error_details"]:
        _fail("成功响应 error_details 须为空列表")
    if type(raw["total"]) is not int or raw["total"] != 0:
        _fail("响应 total 须为整数 0")
    if not _nonblank(raw["request_id"]) or not _nonblank(raw["response_time"]):
        _fail("请求链路或响应时间须为非空字符串")
    data = raw["data"]
    if type(data) is not dict or set(data) != _DATA:
        _fail("响应 data 字段不符")
    if not _nonblank(data["sku"]) or type(data["sku_identifier"]) is not str:
        _fail("响应 SKU 或 SKU 识别码类型不符")
    identity = _product_id(data["product_id"])
    try:
        result = EditProductResult.model_validate(raw)
        python_dump = result.model_dump(warnings="error")
        json_dump = json.loads(result.model_dump_json(warnings="error"))
    except (ValidationError, TypeError, ValueError):
        _fail("SDK 响应校验或序列化失败")
    expected: dict[str, object] = {
        "code": 0,
        "message": "success",
        "errors": [],
        "request_id": raw["request_id"],
        "response_time": raw["response_time"],
        "data": {"lsku_id": identity, "lsku": data["sku"], "sku_identifier": data["sku_identifier"]},
    }
    canonical = json.dumps(expected, ensure_ascii=False, sort_keys=True)
    if (tuple(python_dump) != tuple(expected) or tuple(json_dump) != tuple(expected)
            or type(python_dump.get("data")) is not dict
            or tuple(python_dump["data"]) != ("lsku_id", "lsku", "sku_identifier")
            or json.dumps(python_dump, ensure_ascii=False, sort_keys=True) != canonical
            or json.dumps(json_dump, ensure_ascii=False, sort_keys=True) != canonical):
        _fail("SDK 公开响应的字段、类型、顺序或值不符")
    return result
