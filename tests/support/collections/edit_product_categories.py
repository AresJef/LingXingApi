"""Public request and response relationships for already captured receipts."""

from __future__ import annotations
from support.json_types import JSONObject
from collections.abc import Mapping
from typing import NoReturn, cast
from edit_product_categories_contract import (
    validate_edit_product_categories_request,
    validate_edit_product_categories_response,
)
from response_contract import ContractError

LABELS: tuple[str, ...] = (
    "create-single",
    "create-batch",
    "rename",
    "edit-code",
    "move-parent",
    "omit-parent",
    "omit-code",
    "restore",
    "code-length-rejected",
)


FAIL_LABEL: str = "code-length-rejected"


def fail(reason: str) -> NoReturn:
    raise ContractError("difference", ["EditProductCategories：" + reason]) from None


def rows(raw: JSONObject) -> list[JSONObject]:
    data = raw.get("data")
    if type(data) is not list or any(type(row) is not dict for row in data):
        fail("响应列表元素不是对象")
    return cast(list[JSONObject], data)


def scenario_for(label: str, raw: JSONObject) -> str:
    return "failure" if label == FAIL_LABEL else "success"


def _wire(request: JSONObject, label: str) -> list[JSONObject]:
    validate_edit_product_categories_request(request, scenario=scenario_for(label, {}))
    return rows(request)


def _view(
    raw: JSONObject, reading: bool = False
) -> dict[int, tuple[object, object, int]]:
    def key(row: JSONObject) -> int:
        return int(cast(int | str, row["cid" if reading else "id"]))

    return {
        key(row): (
            row["title"],
            row["category_code"],
            int(cast(int | str, row["parent_cid"]) or 0),
        )
        for row in rows(raw)
    }


def validate_receipts(
    raws: Mapping[str, JSONObject], requests: Mapping[str, JSONObject]
) -> None:
    states: dict[str, dict[int, tuple[object, object, int]]] = {}
    for label in LABELS:
        raw, request = raws[label], requests[label]
        validate_edit_product_categories_response(
            raw, scenario=scenario_for(label, raw)
        )
        payload = _wire(request, label)
        expected_count = {"create-batch": 2, "restore": 3}.get(label, 1)
        if len(payload) != expected_count:
            fail("写请求记录数不符：" + label)
        if label == FAIL_LABEL:
            reported = raw["error_details"][0]["params"]
            if (
                reported
                != {
                    "title": payload[0]["title"],
                    "category_code": payload[0]["category_code"],
                    "parent_cid": "0",
                }
                or set(payload[0]) != {"title", "category_code", "parent_cid"}
                or payload[0]["parent_cid"] != 0
            ):
                fail("失败回显不匹配")
            continue
        output = rows(raw)
        if len(output) != len(payload):
            fail("请求与成功响应记录数不符：" + label)
        for wire, returned in zip(payload, output, strict=True):
            creates = label.startswith("create-")
            if (
                ("id" in wire) == creates
                or not creates
                and str(wire["id"]) != returned["id"]
                or any(wire[k] != returned[k] for k in ("title", "category_code"))
                or ("parent_cid" in wire) != (label != "omit-parent")
                or (
                    str(wire["parent_cid"]) != returned["parent_cid"]
                    if "parent_cid" in wire
                    else returned["parent_cid"] != ""
                )
            ):
                fail("逐项请求及结果关系不符：" + label)
        states[label] = _view(raw)
    (a,) = states["create-single"]
    b, c = states["create-batch"]
    base = states["create-single"] | states["create-batch"]
    if (
        len(base) != 3
        or len({v[0] for v in base.values()}) != 3
        or len({v[1] for v in base.values()}) != 3
        or any(not v[1] or v[2] for v in base.values())
    ):
        fail("独立创建记录或根分类不符")
    (rename,) = states["rename"].values()
    (change_code,) = states["edit-code"].values()
    old_a, old_b, old_c = base[a], base[b], base[c]
    if (
        states["rename"] != {a: rename}
        or rename[0] == old_a[0]
        or rename[1:] != old_a[1:]
        or states["edit-code"] != {b: change_code}
        or change_code[1] == old_b[1]
        or not change_code[1]
        or (change_code[0], change_code[2]) != (old_b[0], old_b[2])
        or states["move-parent"] != {c: (old_c[0], old_c[1], a)}
        or states["omit-parent"] != {c: old_c}
        or states["omit-code"] != {c: (old_c[0], "", 0)}
        or states["restore"] != base
    ):
        fail("单字段编辑、父级/简码省略或批量恢复关系不符")
