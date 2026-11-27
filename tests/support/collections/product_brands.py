"""Public sample identities and business relationships; no capture dependencies."""

from __future__ import annotations
from collections.abc import Mapping
from typing import cast
from support.json_types import JSONObject
from typing import NoReturn
from response_contract import ContractError
from product_brands_contract import validate_product_brands_response


def fail(message: str) -> NoReturn:
    raise ContractError("difference", [message])


def rows(raw: JSONObject) -> list[JSONObject]:
    data = raw.get("data")
    if type(data) is not list or any(type(row) is not dict for row in data):
        fail("响应列表元素不是对象")
    return cast(list[JSONObject], data)


def public_evidence(raw: Mapping[str, JSONObject]) -> None:
    first = rows(raw["first-two"])
    if len(first) != 16 or len({row["bid"] for row in first}) != 16:
        fail("固定实采品牌数量或身份不符")
    for label, response in raw.items():
        validate_product_brands_response(response)
        expected = (
            first[:1]
            if label in {"length-one", "length-one-only"}
            else (
                first[:2]
                if label == "length-two"
                else (
                    first[1:3]
                    if label == "offset-one"
                    else [] if label == "tail" else first
                )
            )
        )
        if rows(response) != expected or response.get("total") != 16:
            fail("完整分页、复读内容或计数不符：" + label)
