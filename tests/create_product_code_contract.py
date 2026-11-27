"""Strict contracts for captured CreateProductCode scenarios."""
from __future__ import annotations

import json
from typing import NoReturn

from lingxingapi.base.api import BaseAPI
from lingxingapi.product.schema import CreateProductCodeResult
from lingxingapi.errors import UnknownRequestError
from lingxingapi.product.route import CREATE_PRODUCT_CODE
from response_contract import ContractError

LABELS: tuple[str, ...] = ("single", "batch", "duplicate", "invalid-single", "invalid-batch")
SCENARIOS: dict[str, str] = {label: f"CreateProductCode[{label}]" for label in LABELS}
EXPECTED_CODES: dict[str, int] = {"single": 0, "batch": 0, "duplicate": 11004, "invalid-single": 1003, "invalid-batch": 1003}
EXPECTED_COUNTS: dict[str, int] = {"single": 1, "batch": 2, "duplicate": 1, "invalid-single": 1, "invalid-batch": 2}
MESSAGES: dict[int, str] = {0: "成功", 11004: "code_string已存在，请勿重复添加", 1003: "commodity_codes.0 必须是一个整数。"}
_ROOT: frozenset[str] = frozenset(("code", "msg", "request_id", "data"))


def _fail(reason: str) -> NoReturn:
    raise ContractError("difference", ["CreateProductCode：" + reason]) from None


def is_internal_upc(value: str) -> bool:
    """Verify the observed twelve-digit, check-digit-valid restricted circulation samples."""
    if len(value) != 12 or not value.isascii() or not value.isdigit() or not value.startswith("4"):
        return False
    return (sum(int(digit) * (3 if index % 2 == 0 else 1) for index, digit in enumerate(value[:-1]))
            + int(value[-1])) % 10 == 0


def validate_create_product_code_request(raw: object, *, label: str) -> tuple[str, ...]:
    if (label not in LABELS or type(raw) is not dict or set(raw) != {"code_type", "commodity_codes"}
            or raw["code_type"] != "UPC" or type(codes := raw["commodity_codes"]) is not list
            or len(codes) != EXPECTED_COUNTS[label] or len(set(x for x in codes if type(x) is str)) != len(codes)):
        _fail("请求字段、类型、条数或唯一性不符")
    if label.startswith("invalid-"):
        if any(type(x) is not str or len(x) != 16 or not x[:12].isascii()
               or not x[:12].isdigit() or not x.endswith("TEST") for x in codes):
            _fail("无效场景未保留 12 位数字加 TEST 的格式")
    elif not all(type(x) is str and is_internal_upc(x) for x in codes):
        _fail("有效场景未保留受限流通 UPC 的格式")
    return tuple(codes)


class _ResponseBoundary:
    _code1_routes: tuple[str, ...] = ()


def validate_create_product_code_response(raw: object, *, scenario: str) -> CreateProductCodeResult | None:
    label = next((candidate for candidate, name in SCENARIOS.items() if name == scenario), None)
    if label is None:
        raise ContractError("input_error", ["CreateProductCode 需要明确场景"])
    expected = EXPECTED_CODES[label]
    if (type(raw) is not dict or set(raw) != _ROOT or type(raw["code"]) is not int or raw["code"] != expected
            or raw["msg"] != MESSAGES[expected] or type(raw["request_id"]) is not str or not raw["request_id"]):
        _fail("响应根键、业务码、提示或类型不符")
    items = raw["data"]
    if expected == 1003:
        if items is not None:
            _fail("编码格式拒绝响应应保留原始 null")
    elif (type(items) is not list or len(items) != EXPECTED_COUNTS[label]
          or not all(type(x) is str and is_internal_upc(x) for x in items) or len(set(items)) != len(items)):
        _fail("新增或重复响应未保留完整编码字符串列表")
    if expected:
        try:
            BaseAPI._handle_response_data(_ResponseBoundary(), CREATE_PRODUCT_CODE,
                                          json.dumps(raw, ensure_ascii=False).encode(), False)
        except UnknownRequestError as exc:
            if MESSAGES[expected] in str(exc) and f"错误代码: {expected}" in str(exc):
                return None
        _fail("未知请求异常未保留原业务码及提示")
    result = CreateProductCodeResult.model_validate(raw)
    dumped = result.model_dump(warnings="error")
    serialized = json.loads(result.model_dump_json(warnings="error"))
    if (dumped != serialized or tuple(dumped) != ("code", "message", "errors", "request_id", "response_time", "data")
            or result.code != 0 or result.message != raw["msg"] or result.errors != [] or result.request_id != raw["request_id"]
            or not isinstance(result.response_time, str) or not result.response_time or result.data != items):
        _fail("SDK 公开结果与成功原文不符")
    return result
