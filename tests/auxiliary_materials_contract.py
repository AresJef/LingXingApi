"""Independent wire and public-output contract for the frozen auxiliary materials survey."""

from __future__ import annotations

import json
from collections.abc import Callable
from copy import deepcopy
from math import isfinite
from typing import NoReturn, cast

from lingxingapi.product.schema import AuxiliaryMaterials
from pydantic import ValidationError
from response_contract import ContractError

Row = dict[str, object]
_ROOT: tuple[str, ...] = (
    "code", "message", "errors", "request_id", "response_time", "response_count", "total_count", "data",
)
_ROOT_WIRE: frozenset[str] = frozenset(
    ("code", "message", "error_details", "request_id", "response_time", "data", "total")
)
_PARENT: dict[str, str] = {
    "cid": "category_id", "id": "aux_id", "sku": "aux_sku", "product_name": "aux_name",
    "remark": "aux_note", "cg_product_length": "aux_length", "cg_product_width": "aux_width",
    "cg_product_height": "aux_height", "cg_product_net_weight": "aux_net_weight",
    "product_creator_uid": "creator_id", "product_creator_realname": "creator_name",
    "product_duty_uids": "operator_ids", "permission_user_info": "operator_names",
    "cg_price": "purchase_price", "supplier_quote": "supplier_quotes",
    "purchase_supplier_quote": "aux_quote", "aux_relation_product": "associated_products",
}
_CHILD: dict[str, str] = {
    "pid": "lsku_id", "sku": "lsku", "product_name": "product_name", "sku_qty": "sku_ratio_qty",
    "aux_qty": "aux_ratio_qty", "quantity": "aux_qty",
}
_METRICS: frozenset[str] = frozenset(
    ("cg_product_length", "cg_product_width", "cg_product_height", "cg_product_net_weight", "cg_price")
)


def _fail(path: str, reason: str) -> NoReturn:
    raise ContractError("difference", [f"辅料列表 {path}：{reason}"])


def _record(value: object, keys: set[str] | frozenset[str], path: str) -> Row:
    if type(value) is not dict or set(value) != keys:
        _fail(path, "缺字段或出现额外字段")
    return cast(Row, value)


def _list(value: object, path: str) -> list[object]:
    if type(value) is not list:
        _fail(path, "必须为列表")
    return cast(list[object], value)


def _integer(value: object, path: str) -> int:
    if type(value) is not int:
        _fail(path, "实测字段必须为整数")
    return value


def _string(value: object, path: str) -> str:
    if type(value) is not str:
        _fail(path, "实测字段必须为字符串")
    return value


def _numeric_string(value: object, path: str) -> float:
    parsed = float(_string(value, path))
    if not isfinite(parsed):
        _fail(path, "数值不是有限值")
    return parsed


def _typed_list(value: object, path: str, item: Callable[[object, str], object]) -> list[object]:
    return [item(x, path + "[*]") for x in _list(value, path)]


def _project_child(value: object) -> Row:
    path = "$.data[*].aux_relation_product[*]"
    raw = _record(value, set(_CHILD), path)
    return {
        out: (_string(raw[key], f"{path}.{key}") if key in ("sku", "product_name")
              else _integer(raw[key], f"{path}.{key}"))
        for key, out in _CHILD.items()
    }


def _project_parent(value: object) -> Row:
    path = "$.data[*]"
    raw = _record(value, set(_PARENT) | {"is_aux"}, path)
    # is_aux was explicitly excluded from this SDK response, but remains in the frozen wire contract.
    _integer(raw["is_aux"], path + ".is_aux")
    result: Row = {}
    for key, out in _PARENT.items():
        field = f"{path}.{key}"
        val = raw[key]
        if key in _METRICS:
            result[out] = _numeric_string(val, field)
        elif key in ("id", "cid", "product_creator_uid"):
            result[out] = _integer(val, field)
        elif key in ("sku", "product_name", "remark", "product_creator_realname"):
            result[out] = _string(val, field)
        elif key == "product_duty_uids":
            result[out] = _typed_list(val, field, _integer)
        elif key == "permission_user_info":
            result[out] = _typed_list(val, field, _string)
        elif key == "aux_relation_product":
            result[out] = [_project_child(x) for x in _list(val, field)]
        elif key in ("supplier_quote", "purchase_supplier_quote"):
            if _list(val, field):
                _fail(field, "当前实采仅覆盖空报价数组；非空需单独验收")
            result[out] = [] if key == "supplier_quote" else None
        else:
            _fail(field, "未登记字段")
    return result


def _same(actual: object, expected: object) -> bool:
    """Compare types, values, dict insertion order, and all list contents."""
    if type(actual) is not type(expected):
        return False
    if isinstance(actual, dict) and isinstance(expected, dict):
        return tuple(actual) == tuple(expected) and all(_same(actual[k], expected[k]) for k in expected)
    if isinstance(actual, list) and isinstance(expected, list):
        return len(actual) == len(expected) and all(_same(x, y) for x, y in zip(actual, expected, strict=True))
    return actual == expected


def validate_auxiliary_materials_response(raw: object) -> AuxiliaryMaterials:
    """Check the complete observed wire shape and the independently projected SDK output."""
    root = _record(raw, _ROOT_WIRE, "$")
    try:
        # Run the actual SDK model first; the following restrictions describe frozen source coverage.
        model = AuxiliaryMaterials.model_validate(deepcopy(root))
        if _integer(root["code"], "$.code") != 0 or _list(root["error_details"], "$.error_details"):
            _fail("$", "非空错误或非成功状态码")
        rows = _list(root["data"], "$.data")
        total = _integer(root["total"], "$.total")
        if total < len(rows):
            _fail("$.total", "不得小于本页数据条数")
        expected: Row = {
            "code": 0, "message": _string(root["message"], "$.message"), "errors": [],
            "request_id": _string(root["request_id"], "$.request_id"),
            "response_time": _string(root["response_time"], "$.response_time"),
            "response_count": len(rows), "total_count": total,
            "data": [_project_parent(row) for row in rows],
        }
        dumped = model.model_dump()
        if tuple(dumped) != _ROOT or not _same(dumped, expected):
            _fail("$", "SDK输出类型、顺序、值或映射与实测契约不符")
        if not _same(json.loads(model.model_dump_json()), expected):
            _fail("$", "SDK JSON输出不符")
    except (ValidationError, ValueError, TypeError):
        _fail("$", "无法按实采形状验证或序列化")
    return model
