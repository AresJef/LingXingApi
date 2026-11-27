"""Public sample identities and business relationships; no capture dependencies."""

from __future__ import annotations
from collections.abc import Mapping
from typing import cast
from support.json_types import JSONObject
from typing import NoReturn
from response_contract import ContractError
from product_categories_contract import validate_product_categories_response

FILTER_COUNTS: dict[str, int] = {
    "wire-child-and-absent": 2,
    "wire-disjoint-filtered-page": 2,
    "wire-disjoint-reverse": 2,
    "wire-parent": 1,
}


ROW_COUNTS: dict[str, int] = {
    "length-1001": 0,
    "length-one": 1,
    "offset-one": 2,
    "tail": 0,
    "wire-child-and-absent": 1,
    "wire-disjoint-filtered-page": 1,
    "wire-disjoint-reverse": 2,
    "wire-parent": 1,
}


def fail(message: str) -> NoReturn:
    raise ContractError("difference", [message])


def rows(raw: JSONObject) -> list[JSONObject]:
    data = raw.get("data")
    if type(data) is not list or any(type(row) is not dict for row in data):
        fail("响应列表元素不是对象")
    return cast(list[JSONObject], data)


def public_evidence(
    raw: Mapping[str, JSONObject], wires: Mapping[str, JSONObject]
) -> None:
    first = rows(raw["first-two"])
    cids = {row["cid"] for row in first}
    if len(first) != 5 or len(cids) != 5:
        fail("固定实采分类数量或身份不符")
    for label, response in raw.items():
        validate_product_categories_response(response)
        wire = wires[label]
        if label in FILTER_COUNTS:
            requested = cast(list[int], wire["ids"])
            selected = [row for row in first if row["cid"] in requested]
            offset, length = cast(int, wire["offset"]), cast(int, wire["length"])
            expected, total = selected[offset : offset + length], len(selected)
        else:
            expected = (
                first[:1]
                if label == "length-one"
                else (
                    first[1:3]
                    if label == "offset-one"
                    else [] if label == "tail" else first
                )
            )
            total = 5
        if (
            rows(response) != expected
            or response.get("total") != total
            or len(expected) != ROW_COUNTS.get(label, 5)
        ):
            fail("完整分页、筛选、复读内容或计数不符：" + label)
    parent = rows(raw["wire-parent"])[0]
    child = rows(raw["wire-child-and-absent"])[0]
    absent = set(cast(list[int], wires["wire-child-and-absent"]["ids"])) - cids
    reverse = list(reversed([row["cid"] for row in rows(raw["wire-disjoint-reverse"])]))
    if (
        child["parent_cid"] != parent["cid"]
        or len(absent) != 1
        or wires["wire-disjoint-reverse"]["ids"] != reverse
        or wires["wire-disjoint-filtered-page"]["ids"] != list(reversed(reverse))
    ):
        fail("父子、未匹配或筛选分页关联不符")
