"""Public request and response relationships for already captured receipts."""

from __future__ import annotations
from support.json_types import JSONObject
from collections.abc import Mapping
from typing import NoReturn
from create_product_code_contract import (
    validate_create_product_code_request,
    validate_create_product_code_response,
)
from response_contract import ContractError

LABELS: tuple[str, ...] = (
    "single",
    "batch",
    "duplicate",
    "invalid-single",
    "invalid-batch",
)


SCENARIOS: dict[str, str | None] = {
    "single": "CreateProductCode[single]",
    "batch": "CreateProductCode[batch]",
    "duplicate": "CreateProductCode[duplicate]",
    "invalid-single": "CreateProductCode[invalid-single]",
    "invalid-batch": "CreateProductCode[invalid-batch]",
}


EXPECTED_CODES: dict[str, int] = {
    "single": 0,
    "batch": 0,
    "duplicate": 11004,
    "invalid-single": 1003,
    "invalid-batch": 1003,
}


def _fail(reason: str) -> NoReturn:
    raise ContractError("difference", ["CreateProductCode：" + reason]) from None


def validate_receipts(
    wires: Mapping[str, JSONObject], raw: Mapping[str, JSONObject]
) -> None:
    identities: set[str] = set()
    for label in LABELS:
        codes = validate_create_product_code_request(wires[label], label=label)
        validate_create_product_code_response(raw[label], scenario=SCENARIOS[label])
        if label != "duplicate":
            if identities.intersection(codes):
                _fail("不同请求的测试编码冲突")
            identities.update(codes)
        elif wires["single"] != wires[label]:
            _fail("重复场景不再重用单条测试编码")
        if raw[label]["data"] != (
            None if expected_code(label) == 1003 else list(codes)
        ):
            _fail("响应编码未按请求保留顺序和值")


def expected_code(label: str) -> int:
    return EXPECTED_CODES[label]
