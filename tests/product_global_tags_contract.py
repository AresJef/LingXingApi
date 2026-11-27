"""Strict structure and SDK projection for successful ProductGlobalTags responses."""
from __future__ import annotations

import json
from copy import deepcopy
from typing import NoReturn, cast

from lingxingapi.product.schema import ProductGlobalTags
from pydantic import ValidationError
from response_contract import ContractError

_ROOT: frozenset[str] = frozenset(("code", "message", "data", "request_id", "response_time"))
_DATA: frozenset[str] = frozenset(("list", "total"))
_ROW: frozenset[str] = frozenset(("label_id", "label_name", "gmt_created"))


def _fail(path: str, reason: str) -> NoReturn:
    raise ContractError("difference", [f"产品标签 {path}：{reason}"])


def _object(value: object, keys: frozenset[str], path: str) -> dict[str, object]:
    if type(value) is not dict or set(value) != keys:
        _fail(path, "必需字段缺失或出现未登记字段")
    return cast(dict[str, object], value)


def _project_row(value: object) -> dict[str, object]:
    path = "$.data.list[*]"
    raw = _object(value, _ROW, path)
    label_id, label_name, gmt_created = raw["label_id"], raw["label_name"], raw["gmt_created"]
    if type(label_id) is not str or not label_id.isascii() or not label_id.isdecimal():
        _fail(f"{path}.label_id", "不是实采的数字字符串")
    if type(label_name) is not str or type(gmt_created) is not int:
        _fail(path, "标签名称或创建时间类型与实采不符")
    return {"tag_id": int(label_id), "tag_name": label_name, "create_time_ts": gmt_created}


def validate_product_global_tags_response(raw: object) -> ProductGlobalTags:
    """Check every wire key, its source shape and the complete public SDK output."""
    wire = _object(raw, _ROOT, "$")
    data = _object(wire["data"], _DATA, "$.data")
    rows, total = data["list"], data["total"]
    if type(rows) is not list or type(total) is not int or total != len(rows):
        _fail("$.data", "完整列表与总条数不符")
    if type(wire["code"]) is not int or wire["code"] != 0:
        _fail("$.code", "不是成功业务码")
    for key in ("message", "request_id", "response_time"):
        if type(wire[key]) is not str:
            _fail(f"$.{key}", "类型与实采不符")
    expected = {
        "code": 0,
        "message": wire["message"],
        "errors": [],
        "request_id": wire["request_id"],
        "response_time": wire["response_time"],
        "response_count": len(rows),
        "total_count": total,
        "data": [_project_row(row) for row in rows],
    }
    try:
        parsed = ProductGlobalTags.model_validate(deepcopy(wire))
    except (ValidationError, ValueError, TypeError):
        _fail("$", "SDK 解析失败")
    dump = parsed.model_dump()
    if tuple(dump) != tuple(expected) or dump != expected:
        _fail("$", "公开字段或值不符")
    for key, value in expected.items():
        if type(dump[key]) is not type(value):
            _fail(f"$.{key}", "公开字段类型不符")
    for actual, projected in zip(dump["data"], expected["data"], strict=True):
        if tuple(actual) != tuple(projected) or any(
            type(actual[key]) is not type(value) for key, value in projected.items()
        ):
            _fail("$.data[*]", "公开字段顺序或类型不符")
    if json.loads(parsed.model_dump_json()) != dump:
        _fail("$", "SDK JSON 序列化不符")
    return parsed
