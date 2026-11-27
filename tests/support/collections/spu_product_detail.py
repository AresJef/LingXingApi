"""Public sample identities and business relationships; no capture dependencies."""

from __future__ import annotations
from collections.abc import Mapping
from support.json_types import JSONObject
from typing import NoReturn
from response_contract import ContractError
from spu_product_detail_contract import validate_spu_product_detail_response


def fail(message: str) -> NoReturn:
    raise ContractError("difference", [message])


def public_evidence(
    responses: Mapping[str, JSONObject], requests: Mapping[str, JSONObject]
) -> tuple[JSONObject, JSONObject]:
    data = responses["known-id"].get("data")
    if not isinstance(data, dict):
        fail("成功详情不是对象")
    sid, code = data.get("ps_id"), data.get("spu")
    if type(sid) is not int or sid < 1 or type(code) is not str or not code:
        fail("成功详情没有有效 SPU 身份")
    unknown = requests["unknown-id-valid-code"].get("ps_id")
    variant = requests["code-case"].get("spu")
    if (
        type(unknown) is not int
        or unknown < 1
        or unknown == sid
        or type(variant) is not str
        or variant == code
        or variant.casefold() != code.casefold()
    ):
        fail("不同大小写或冲突参数对照不符")
    expected: dict[str, JSONObject] = {
        "known-id": {"ps_id": sid},
        "known-code": {"spu": code},
        "both-match": {"ps_id": sid, "spu": code},
        "padded-known-code": {"spu": code},
        "code-case": {"spu": variant},
        "unknown-id-valid-code": {"ps_id": unknown, "spu": code},
    }
    if requests != expected:
        fail("请求没有保留冻结选择器关系")
    for raw in responses.values():
        validate_spu_product_detail_response(raw)
        if raw.get("data") != data or raw.get("total") != 0:
            fail("复读对象或源 total 不一致")
    source = validate_spu_product_detail_response(responses["known-id"]).data
    if (
        len(source.items) != 2
        or len({item.lsku_id for item in source.items}) != 2
        or len(source.customs_info.logistics_by_country) != 43
        or len(source.attr_skcs) != 1
    ):
        fail("冻结的 SKU、地区或 SKC 证据数量不符")
    return {
        "wire_and_complete_public_output": {"status": "proved"},
        "same_spu_on_all_successful_selectors": {"status": "proved"},
        "selector_case_and_precedence_on_frozen_spu": {"status": "observed"},
    }, {
        "successful_responses": 6,
        "distinct_spus": 1,
        "sku_occurrences": 12,
        "distinct_skus": 2,
        "regional_occurrences": 258,
        "distinct_regions": 43,
        "skc_occurrences": 6,
    }
