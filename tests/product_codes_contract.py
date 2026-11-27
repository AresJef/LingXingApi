"""Independent contract for archived successful ProductCodes responses."""
from __future__ import annotations

import json
from copy import deepcopy
from datetime import datetime
from typing import NoReturn, cast

from lingxingapi.product.schema import ProductCodes
from pydantic import ValidationError
from response_contract import ContractError

ROOT_KEYS: frozenset[str] = frozenset(("code", "msg", "data", "request_id"))
DATA_KEYS: frozenset[str] = frozenset(("total", "list"))
ROW_FIELDS: dict[str, tuple[str, type]] = {
    "id": ("code_id", int), "commodity_code": ("code", str), "code_type": ("code_type", str),
    "remark": ("code_note", str), "is_used": ("status", int), "is_used_desc": ("status_desc", str),
    "created_user_id": ("creator_id", int), "gmt_create": ("create_time", str),
    "use_user_id": ("use_user_id", int), "use_time": ("use_time", str),
}
PUBLIC_KEYS: tuple[str, ...] = (
    "code", "message", "errors", "request_id", "response_time", "response_count", "total_count", "data",
)


def _fail(path: str, reason: str) -> NoReturn:
    raise ContractError("difference", [f"产品编码 {path}：{reason}"])


def _record(value: object, keys: frozenset[str], path: str) -> dict[str, object]:
    if type(value) is not dict or set(value) != keys:
        _fail(path, "必需字段缺失或出现未登记字段")
    return cast(dict[str, object], value)


def _project_row(value: object) -> dict[str, object]:
    path = "$.data.list[*]"
    row = _record(value, frozenset(ROW_FIELDS), path)
    result: dict[str, object] = {}
    for key, (public, kind) in ROW_FIELDS.items():
        if type(row[key]) is not kind:
            _fail(f"{path}.{key}", "类型与实采不符")
        result[public] = row[key]
    return result


def validate_product_codes_response(raw: object) -> ProductCodes:
    """Validate success envelopes only; error responses are separate diagnostics."""
    wire = _record(raw, ROOT_KEYS, "$")
    data = _record(wire["data"], DATA_KEYS, "$.data")
    rows = data["list"]
    total = data["total"]
    if type(rows) is not list or type(total) is not int or total < len(rows):
        _fail("$.data", "列表或总条数不符")
    if type(wire["code"]) is not int or wire["code"] != 0:
        _fail("$.code", "不是成功业务码")
    if type(wire["msg"]) is not str or type(wire["request_id"]) is not str:
        _fail("$", "提示或请求链路 ID 类型不符")
    expected_rows = [_project_row(x) for x in rows]
    try:
        before = datetime.now().replace(microsecond=0)
        parsed = ProductCodes.model_validate(deepcopy(wire))
        after = datetime.now().replace(microsecond=0)
        dump = parsed.model_dump()
        moment = datetime.strptime(dump["response_time"], "%Y-%m-%d %H:%M:%S")
    except (ValidationError, ValueError, TypeError):
        _fail("$", "SDK 解析或本地响应时间格式失败")
    if not before <= moment <= after or dump["response_time"] != moment.strftime("%Y-%m-%d %H:%M:%S"):
        _fail("$.response_time", "不是本轮 SDK 生成的本地时间")
    expected = {
        "code": 0, "message": wire["msg"], "errors": [], "request_id": wire["request_id"],
        "response_time": dump["response_time"], "response_count": len(rows), "total_count": total,
        "data": expected_rows,
    }
    if tuple(dump) != PUBLIC_KEYS or dump != expected:
        _fail("$", "公开键顺序或完整值不符")
    for key, value in expected.items():
        if type(dump[key]) is not type(value):
            _fail(f"$.{key}", "公开值类型不符")
    for item in dump["data"]:
        if tuple(item) != tuple(public for public, _ in ROW_FIELDS.values()):
            _fail("$.data[*]", "公开业务字段顺序不符")
        if any(type(item[public]) is not kind for public, kind in ROW_FIELDS.values()):
            _fail("$.data[*]", "公开业务字段类型不符")
    if json.loads(parsed.model_dump_json()) != dump:
        _fail("$", "SDK JSON 序列化不符")
    return parsed
