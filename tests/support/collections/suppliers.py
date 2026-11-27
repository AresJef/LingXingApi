"""Public sample identities and business relationships; no capture dependencies."""

from __future__ import annotations
from collections.abc import Mapping
from typing import cast
from support.json_types import JSONObject
from typing import NoReturn
from response_contract import ContractError
from suppliers_contract import validate_suppliers_response

COUNTS: dict[str, int] = {
    "above-5000-far": 0,
    "above-5000-first": 4,
    "at-end": 0,
    "baseline": 2,
    "baseline-repeat": 2,
    "beyond-end": 0,
    "defaults": 4,
    "first-one": 1,
    "last": 1,
    "length-0": 4,
    "length-1000": 4,
    "length-only": 1,
    "max-candidate-5000-far": 0,
    "max-candidate-5000-first": 4,
    "offset-1-length-2": 2,
    "offset-only": 3,
    "second-one": 1,
}


def fail(message: str) -> NoReturn:
    raise ContractError("difference", [message])


def rows(raw: JSONObject) -> list[JSONObject]:
    data = raw.get("data")
    if type(data) is not list or any(type(row) is not dict for row in data):
        fail("响应列表元素不是对象")
    return cast(list[JSONObject], data)


def public_evidence(
    raw: Mapping[str, JSONObject], bodies: Mapping[str, JSONObject]
) -> None:
    first = rows(raw["defaults"])
    if len(first) != 4 or len({row["supplier_id"] for row in first}) != 4:
        fail("固定实采供应商数量或身份不符")
    for label, response in raw.items():
        validate_suppliers_response(response)
        offset = cast(int, bodies[label].get("offset", 0))
        observed = COUNTS[label]
        if (
            rows(response) != first[offset : offset + observed]
            or response.get("total") != 4
        ):
            fail("完整分页、复读内容或计数不符：" + label)
