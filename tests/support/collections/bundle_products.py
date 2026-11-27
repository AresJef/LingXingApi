"""Public sample identities and business relationships; no capture dependencies."""

from __future__ import annotations
from collections.abc import Mapping
from typing import cast
from support.json_types import JSONObject
from typing import NoReturn
from response_contract import ContractError
from bundle_products_contract import validate_bundle_products_response

EMPTY_LABELS: set[str] = {"offset-two-two", "tail", "offset-one-two"}


def fail(message: str) -> NoReturn:
    raise ContractError("difference", [message])


def rows(raw: JSONObject) -> list[JSONObject]:
    data = raw.get("data")
    if type(data) is not list or any(type(row) is not dict for row in data):
        fail("响应数据不是对象列表")
    return cast(list[JSONObject], data)


def public_evidence(raw: Mapping[str, JSONObject]) -> None:
    first = rows(raw["first-two"])
    for label, response in raw.items():
        outcome = validate_bundle_products_response(response)
        expected = [] if label in EMPTY_LABELS else first
        if (
            rows(response) != expected
            or outcome.total_count != 1
            or response["total"] != 1
        ):
            fail("页内容、复读或 total 不符：" + label)
    parts = first[0].get("bundled_products") if len(first) == 1 else None
    if (
        type(parts) is not list
        or len(parts) != 2
        or any(type(part) is not dict for part in parts)
    ):
        fail("固定实采的一个父项和两个子项不符")
    if any(len({part[key] for part in parts}) != 2 for key in ("productId", "sku")):
        fail("固定实采的子项身份未保持区分")
