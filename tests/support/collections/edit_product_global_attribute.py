"""Public request and response relationships for already captured receipts."""

from __future__ import annotations
from support.json_types import JSONObject
from collections.abc import Mapping
from typing import NoReturn, cast
from edit_product_global_attribute_contract import (
    validate_edit_product_global_attribute_response,
)
from response_contract import ContractError

LABELS: tuple[str, ...] = (
    "create",
    "duplicate",
    "rename-parent",
    "rename-value",
    "append",
    "restore",
)


SCENARIOS: dict[str, str | None] = {
    "create": "EditProductGlobalAttribute[create]",
    "duplicate": "EditProductGlobalAttribute[duplicate]",
    "rename-parent": "EditProductGlobalAttribute[rename-parent]",
    "rename-value": "EditProductGlobalAttribute[rename-value]",
    "append": "EditProductGlobalAttribute[append]",
    "restore": "EditProductGlobalAttribute[restore]",
}


def fail(reason: str) -> NoReturn:
    raise ContractError(
        "difference", ["EditProductGlobalAttribute：" + reason]
    ) from None


def _object(value: object) -> JSONObject:
    if type(value) is not dict:
        fail("归档对象结构不符")
    return cast(JSONObject, value)


def _wire(label: str, obj: object) -> JSONObject:
    wire = _object(obj)
    creating = label in {"create", "duplicate"}
    if set(wire) != {"attr_name", "attr_values"} | (set() if creating else {"pa_id"}):
        fail("写请求字段不符：" + label)
    if type(wire["attr_name"]) is not str or not wire["attr_name"]:
        fail("写请求字段类型不符：" + label)
    if not creating and (type(wire["pa_id"]) is not int or wire["pa_id"] <= 0):
        fail("写请求父 ID 类型不符：" + label)
    values = wire["attr_values"]
    if type(values) is not list or len(values) != (
        3 if label in {"append", "restore"} else 2
    ):
        fail("写请求值数量不符：" + label)
    for index, value in enumerate(values):
        item = _object(value)
        with_id = not creating and not (label == "append" and index == 2)
        if set(item) != {"attr_value"} | ({"pai_id"} if with_id else set()):
            fail("写请求值字段不符：" + label)
        if type(item["attr_value"]) is not str or not item["attr_value"]:
            fail("写请求值类型不符：" + label)
        if with_id and (type(item["pai_id"]) is not int or item["pai_id"] <= 0):
            fail("写请求子 ID 类型不符：" + label)
    return wire


def validate_receipts(
    raw: Mapping[str, JSONObject], wires: Mapping[str, JSONObject]
) -> None:
    for label, response in raw.items():
        _wire(label, wires[label])
        validate_edit_product_global_attribute_response(
            response, scenario=SCENARIOS[label]
        )
    created = rows(raw["create"])
    appended = rows(raw["append"])
    if wires["create"] != wires["duplicate"] or len(created) != 2 or len(appended) != 1:
        fail("重复请求或成功列表计数不符")
    parent = created[0]["pa_id"]
    before = {item["pai_id"] for item in created}
    extra = appended[0]["pai_id"]
    if (
        created[1]["pa_id"] != parent
        or appended[0]["pa_id"] != parent
        or len(before) != 2
        or extra in before
    ):
        fail("返回父子身份关系不符")
    for label in LABELS[2:]:
        wire = wires[label]
        ids = {
            item["pai_id"]
            for item in cast(list[JSONObject], wire["attr_values"])
            if "pai_id" in item
        }
        if wire["pa_id"] != parent or ids != (
            before | {extra} if label == "restore" else before
        ):
            fail("请求和返回父子身份关系不符：" + label)


def rows(raw: JSONObject) -> list[JSONObject]:
    data = raw.get("data")
    if data is None:
        return []
    if type(data) is not list or any(type(row) is not dict for row in data):
        fail("响应列表元素不是对象")
    return cast(list[JSONObject], data)
