"""Public sample identities and business relationships; no capture dependencies."""

from __future__ import annotations
from collections.abc import Mapping
from typing import cast
from support.json_types import JSONObject
from typing import NoReturn
from response_contract import ContractError
from product_codes_contract import validate_product_codes_response

EMPTY_LABELS: set[str] = {"offset-one", "tail", "offset-one-only", "offset-twenty"}


def fail(message: str) -> NoReturn:
    raise ContractError("difference", [message])


def rows(raw: JSONObject) -> list[JSONObject]:
    envelope = raw.get("data")
    if type(envelope) is not dict:
        fail("响应数据不是对象")
    data = envelope.get("list")
    if type(data) is not list or any(type(row) is not dict for row in data):
        fail("响应列表元素不是对象")
    return cast(list[JSONObject], data)


def public_evidence(raw: Mapping[str, JSONObject]) -> None:
    first = rows(raw["first-two"])
    for label, response in raw.items():
        outcome = validate_product_codes_response(response)
        expected = [] if label in EMPTY_LABELS else first
        if (
            rows(response) != expected
            or outcome.total_count != 1
            or response["data"]["total"] != 1
        ):
            fail("页内容、复读或 total 不符：" + label)
    if len(first) != 1:
        fail("固定实采编码身份数量不符")
