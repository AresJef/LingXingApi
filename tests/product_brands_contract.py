"""Strict original-response and SDK-output contract for ProductBrands."""
from __future__ import annotations

import json
from copy import deepcopy
from typing import NoReturn, cast

from lingxingapi.product.schema import ProductBrands
from pydantic import ValidationError
from response_contract import ContractError

_ROOT: frozenset[str] = frozenset(("code", "message", "error_details", "request_id", "response_time", "total", "data"))
_ROW: frozenset[str] = frozenset(("bid", "title", "brand_code"))


def _fail(path: str, reason: str) -> NoReturn:
    raise ContractError("difference", [f"产品品牌 {path}：{reason}"])


def _record(raw: object, keys: frozenset[str], path: str) -> dict[str, object]:
    if type(raw) is not dict or set(raw) != keys:
        _fail(path, "必需字段缺失或出现未登记字段")
    return cast(dict[str, object], raw)


def _project(raw: object) -> dict[str, object]:
    path = "$.data[*]"
    row = _record(raw, _ROW, path)
    if type(row["bid"]) is not int or type(row["title"]) is not str or type(row["brand_code"]) is not str:
        _fail(path, "品牌 ID、名称或编码类型与原文不符")
    return {"brand_id": row["bid"], "brand_name": row["title"], "brand_code": row["brand_code"]}


def _matches(actual: object, expected: object) -> bool:
    if type(actual) is not type(expected):
        return False
    if isinstance(actual, dict) and isinstance(expected, dict):
        return tuple(actual) == tuple(expected) and all(
            _matches(actual[key], value) for key, value in expected.items()
        )
    if isinstance(actual, list) and isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _matches(item, value) for item, value in zip(actual, expected, strict=True)
        )
    return actual == expected


def validate_product_brands_response(raw: object) -> ProductBrands:
    """Validate all original and public fields for a successful collected response."""
    wire = _record(raw, _ROOT, "$")
    if type(wire["code"]) is not int or wire["code"] != 0:
        _fail("$.code", "不是成功业务码")
    if type(wire["error_details"]) is not list or wire["error_details"] != []:
        _fail("$.error_details", "成功响应应返回空错误列表")
    for key in ("message", "request_id", "response_time"):
        if type(wire[key]) is not str:
            _fail(f"$.{key}", "类型与原文不符")
    rows, total = wire["data"], wire["total"]
    if type(rows) is not list or type(total) is not int or total < len(rows):
        _fail("$", "品牌列表或总条数不符")
    expected = {
        "code": 0, "message": wire["message"], "errors": [], "request_id": wire["request_id"],
        "response_time": wire["response_time"], "response_count": len(rows), "total_count": total,
        "data": [_project(row) for row in rows],
    }
    try:
        parsed = ProductBrands.model_validate(deepcopy(wire))
    except (ValidationError, ValueError, TypeError):
        _fail("$", "SDK 解析失败")
    if not _matches(parsed.model_dump(), expected) or not _matches(json.loads(parsed.model_dump_json()), expected):
        _fail("$", "公开字段、值、类型、顺序或序列化不符")
    return parsed
