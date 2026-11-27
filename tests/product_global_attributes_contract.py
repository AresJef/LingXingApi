"""Strict reviewed wire and SDK projection for ProductGlobalAttributes."""
from __future__ import annotations

import json
from copy import deepcopy
from datetime import datetime
from typing import NoReturn, cast

from lingxingapi.product.schema import ProductGlobalAttributes
from pydantic import ValidationError
from response_contract import ContractError

_ROOT: frozenset[str] = frozenset(("code", "message", "error_details", "request_id", "response_time", "data", "total"))
_PAGE: frozenset[str] = frozenset(("total", "list"))
_ATTR: frozenset[str] = frozenset(("pa_id", "attr_name", "attr_code", "item_list", "create_time"))
_VALUE: frozenset[str] = frozenset(("pa_id", "pai_id", "attr_val_code", "attr_value", "create_time"))


def _fail(path: str, reason: str) -> NoReturn:
    raise ContractError("difference", [f"产品属性 {path}：{reason}"])


def _object(raw: object, expected: frozenset[str], path: str) -> dict[str, object]:
    if type(raw) is not dict or set(raw) != expected:
        _fail(path, "必需字段缺失或出现未登记字段")
    return cast(dict[str, object], raw)


def _field(row: dict[str, object], key: str, kind: type, path: str) -> object:
    value = row[key]
    if type(value) is not kind:
        _fail(f"{path}.{key}", "类型与实采不符")
    return value


def _time(row: dict[str, object], path: str) -> str:
    value = cast(str, _field(row, "create_time", str, path))
    try:
        observed = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        _fail(f"{path}.create_time", "创建时间不是实采的无偏移字符串格式")
    if observed.strftime("%Y-%m-%d %H:%M:%S") != value:
        _fail(f"{path}.create_time", "创建时间格式与实采不符")
    return value


def _project_value(raw: object, parent_id: int) -> dict[str, object]:
    path = "$.data.list[*].item_list[*]"
    value = _object(raw, _VALUE, path)
    if _field(value, "pa_id", int, path) != parent_id:
        _fail(f"{path}.pa_id", "与所属属性 ID 不符")
    return {
        "attr_id": parent_id,
        "attr_value_id": _field(value, "pai_id", int, path),
        "attr_value_code": _field(value, "attr_val_code", str, path),
        "attr_value": _field(value, "attr_value", str, path),
        "create_time": _time(value, path),
    }


def _project_attr(raw: object) -> dict[str, object]:
    path = "$.data.list[*]"
    attr = _object(raw, _ATTR, path)
    attr_id = cast(int, _field(attr, "pa_id", int, path))
    items = cast(list[object], _field(attr, "item_list", list, path))
    return {
        "attr_id": attr_id,
        "attr_name": _field(attr, "attr_name", str, path),
        "attr_code": _field(attr, "attr_code", str, path),
        "attr_values": [_project_value(value, attr_id) for value in items],
        "create_time": _time(attr, path),
    }


def _same(actual: object, expected: object) -> bool:
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict) and isinstance(actual, dict):
        return tuple(actual) == tuple(expected) and all(_same(actual[key], value) for key, value in expected.items())
    if isinstance(expected, list) and isinstance(actual, list):
        return len(actual) == len(expected) and all(
            _same(item, value) for item, value in zip(actual, expected, strict=True)
        )
    return actual == expected


def validate_product_global_attributes_response(raw: object) -> ProductGlobalAttributes:
    """Verify exact wire shape and every value of the default SDK dump."""
    wire = _object(raw, _ROOT, "$")
    if _field(wire, "code", int, "$") != 0:
        _fail("$.code", "不是成功业务码")
    if _field(wire, "total", int, "$") != 0 or _field(wire, "error_details", list, "$") != []:
        _fail("$", "外层 total 或 error_details 与实采不符")
    data = _object(wire["data"], _PAGE, "$.data")
    rows = cast(list[object], _field(data, "list", list, "$.data"))
    total = cast(int, _field(data, "total", int, "$.data"))
    if total < len(rows):
        _fail("$.data.total", "小于返回行数")
    expected = {
        "code": 0,
        "message": _field(wire, "message", str, "$"),
        "errors": [],
        "request_id": _field(wire, "request_id", str, "$"),
        "response_time": _field(wire, "response_time", str, "$"),
        "response_count": len(rows),
        "total_count": total,
        "data": [_project_attr(attr) for attr in rows],
    }
    try:
        model = ProductGlobalAttributes.model_validate(deepcopy(wire))
    except (ValidationError, ValueError, TypeError):
        _fail("$", "SDK 解析失败")
    if not _same(model.model_dump(), expected) or not _same(json.loads(model.model_dump_json()), expected):
        _fail("$", "公开字段、值、类型、顺序或序列化不符")
    return model
