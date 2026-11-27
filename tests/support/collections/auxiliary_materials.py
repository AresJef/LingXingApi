"""Public sample identities and business relationships; no capture dependencies."""

from __future__ import annotations
from collections import Counter
from collections.abc import Mapping
from typing import cast
from support.json_types import JSONObject, JSONValue
from sample_collection import same_data
import json
from typing import NoReturn
from response_contract import ContractError
from auxiliary_materials_contract import validate_auxiliary_materials_response

PAGE_COUNTS: dict[str, int] = {
    "explicit-none": 269,
    "first-two": 2,
    "length-one-only": 1,
    "offset-one-two": 2,
    "offset-two-two": 2,
    "omitted": 269,
}


def fail(message: str) -> NoReturn:
    raise ContractError("difference", [message])


def rows(raw: JSONObject) -> list[JSONObject]:
    data = raw.get("data")
    if type(data) is not list or any(type(row) is not dict for row in data):
        fail("响应数据不是对象列表")
    return cast(list[JSONObject], data)


def public_evidence(
    raw: Mapping[str, JSONObject], bodies: Mapping[str, JSONObject]
) -> None:

    full = rows(raw["omitted"])
    if not same_data(full, rows(raw["explicit-none"])):
        fail("省略参数与显式 None 的结果不一致")
    if len(full) != 269 or any(
        len({row[k] for row in full}) != 269 for k in ("id", "sku")
    ):
        fail("完整页辅料身份与冻结证据不同")
    parts = [
        child
        for row in full
        for child in cast(list[JSONObject], row["aux_relation_product"])
    ]
    if len(parts) != 3809 or len({(x["pid"], x["sku"]) for x in parts}) != 2562:
        fail("关联商品规模与冻结证据不同")
    if sum(bool(r["aux_relation_product"]) for r in full) != 220:
        fail("关联商品非空覆盖与冻结证据不同")
    count = 0
    for label, response in raw.items():
        outcome = validate_auxiliary_materials_response(response)
        observed = rows(response)
        if (
            len(observed) != PAGE_COUNTS[label]
            or outcome.total_count != 269
            or response["total"] != 269
        ):
            fail("分页行数或 total 不符：" + label)
        offset = cast(int, bodies[label].get("offset", 0))
        expected = full[offset : offset + PAGE_COUNTS[label]]
        for item, target in zip(observed, expected, strict=True):
            if not same_data(
                {k: v for k, v in item.items() if k != "aux_relation_product"},
                {k: v for k, v in target.items() if k != "aux_relation_product"},
            ):
                fail("分页 ID、顺序或父行内容不符：" + label)

            # Published items preserve the wire sequence; comparison across separate
            # paging requests tolerates only different order of the same child multiset.
            def child_signature(value: JSONValue) -> Counter[str]:
                return Counter(
                    json.dumps(
                        child, ensure_ascii=True, sort_keys=True, allow_nan=False
                    )
                    for child in cast(list[JSONObject], value)
                )

            if child_signature(item["aux_relation_product"]) != child_signature(
                target["aux_relation_product"]
            ):
                fail("分页关联行内容或重复数不符：" + label)
        count += sum(
            len(cast(list[JSONObject], row["aux_relation_product"])) for row in observed
        )
    if count != 7799:
        fail("样本集合总关联行数与冻结证据不同")
