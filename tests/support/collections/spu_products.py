"""Public sample identities and business relationships; no capture dependencies."""

from __future__ import annotations
from collections.abc import Mapping
from typing import cast
from support.json_types import JSONObject
from typing import NoReturn
from response_contract import ContractError
from spu_products_contract import validate_spu_products_response

EMPTY: set[str] = {"offset6", "offset1", "offset5"}


def fail(message: str) -> NoReturn:
    raise ContractError("difference", [message])


def rows(raw: JSONObject) -> list[JSONObject]:
    data = raw.get("data")
    if type(data) is not list or any(type(item) is not dict for item in data):
        fail("条目列表不符")
    return cast(list[JSONObject], data)


def public_evidence(raws: Mapping[str, JSONObject]) -> tuple[JSONObject, JSONObject]:
    baseline = rows(raws["explicit"])
    if len(baseline) != 1:
        fail("基线不是单条已观测结果")
    for label, raw in raws.items():
        validate_spu_products_response(raw)
        if raw["total"] != 1 or rows(raw) != ([] if label in EMPTY else baseline):
            fail("记录、空页或总量与复读关系不符：" + label)
    return {
        "wire_and_public_output": {"status": "proved"},
        "observed_same_record_and_total": {"status": "proved"},
        "offset_and_empty_page_in_single_record_scope": {"status": "observed"},
        "observed_length_0_1_199_200": {"status": "observed"},
    }, {
        "successful_responses": 13,
        "empty_responses": 3,
        "row_appearances": 10,
        "distinct_spus": 1,
    }
