"""Public sample identities and business relationships; no capture dependencies."""

from __future__ import annotations
from collections.abc import Mapping
from typing import cast
from support.json_types import JSONObject
from typing import NoReturn
from response_contract import ContractError
from product_global_tags_contract import validate_product_global_tags_response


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
    first = rows(raw["initial"])
    if len(first) != 4 or len({row["label_id"] for row in first}) != 4:
        fail("固定实采标签数量不符")
    for label, response in raw.items():
        validate_product_global_tags_response(response)
        if rows(response) != first:
            fail("完整标签复读内容不符：" + label)
