"""Strict contract for the observed EditSpuProduct success object."""
from __future__ import annotations

import json
from typing import NoReturn

from pydantic import ValidationError

from lingxingapi.product.schema import EditSpuProductResult
from response_contract import ContractError

SUCCESS_SCENARIO: str = "EditSpuProduct[success]"
_ROOT: frozenset[str] = frozenset(("code", "message", "error_details", "request_id", "response_time", "data", "total"))
_DATA: frozenset[str] = frozenset(("ps_id", "sku_list"))
_ITEM: frozenset[str] = frozenset(("product_id", "sku"))


def _fail(reason: str) -> NoReturn:
    raise ContractError("difference", ["EditSpuProduct：" + reason]) from None


def _positive_int(value: object) -> bool:
    return type(value) is int and value > 0


def _nonblank(value: object) -> bool:
    return type(value) is str and bool(value.strip())


def validate_edit_spu_product_response(raw: object, *, scenario: str = SUCCESS_SCENARIO) -> EditSpuProductResult:
    """Match the complete wire and SDK results; never log a payload on failure."""
    if scenario != SUCCESS_SCENARIO:
        raise ContractError("input_error", ["EditSpuProduct 必须指定已登记场景"])
    if type(raw) is not dict or set(raw) != _ROOT:
        _fail("响应根字段不符")
    if type(raw["code"]) is not int or raw["code"] != 0 or raw["message"] != "success":
        _fail("成功响应状态不符")
    if type(raw["error_details"]) is not list or raw["error_details"]:
        _fail("成功响应错误详情须为 []")
    if type(raw["total"]) is not int or raw["total"] != 0:
        _fail("响应 total 须为整数 0")
    if not _nonblank(raw["request_id"]) or not _nonblank(raw["response_time"]):
        _fail("请求链路或响应时间须为非空字符串")
    data = raw["data"]
    if type(data) is not dict or set(data) != _DATA or not _positive_int(data["ps_id"]):
        _fail("响应 data 字段或 SPU ID 不符")
    rows = data["sku_list"]
    if type(rows) is not list or not rows:
        _fail("此成功样本的 sku_list 须为非空列表")
    if any(type(row) is not dict or set(row) != _ITEM or
           not _positive_int(row["product_id"]) or not _nonblank(row["sku"]) for row in rows):
        _fail("子项字段或类型不符")
    if len({row["product_id"] for row in rows}) != len(rows) or len({row["sku"] for row in rows}) != len(rows):
        _fail("子项身份重复")
    try:
        result = EditSpuProductResult.model_validate(raw)
        python_dump = result.model_dump(warnings="error")
        json_dump = result.model_dump_json(warnings="error")
    except (ValidationError, TypeError, ValueError):
        _fail("SDK 响应校验或序列化失败")
    expected: dict[str, object] = {
        "code": 0, "message": "success", "errors": [],
        "request_id": raw["request_id"], "response_time": raw["response_time"],
        "data": {
            "spu_id": data["ps_id"],
            "items": [{"lsku_id": row["product_id"], "lsku": row["sku"]} for row in rows],
        },
    }
    if (json.dumps(python_dump, ensure_ascii=False) != json.dumps(expected, ensure_ascii=False)
            or json.dumps(json.loads(json_dump), ensure_ascii=False) != json.dumps(expected, ensure_ascii=False)):
        _fail("SDK 公开响应的字段、类型、顺序或值不符")
    return result
