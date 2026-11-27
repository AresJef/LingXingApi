"""Public sample identities and business relationships; no capture dependencies."""

from __future__ import annotations
from collections.abc import Mapping
from typing import cast
from support.json_types import JSONObject
from typing import NoReturn
from response_contract import ContractError
from product_global_attributes_contract import (
    validate_product_global_attributes_response,
)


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
    if len(first) != 2 or len({row["pa_id"] for row in first}) != 2:
        fail("固定实采属性数量或身份不符")
    for label, response in raw.items():
        validate_product_global_attributes_response(response)
        expected = (
            first[:1]
            if label in {"length-one", "length-one-only"}
            else (
                first[1:] if label == "offset-one" else [] if label == "tail" else first
            )
        )
        if (
            rows(response) != expected
            or response.get("total") != 0
            or response["data"]["total"] != 2
        ):
            fail("完整分页、复读内容或计数不符：" + label)
