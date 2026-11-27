"""Strict observed contracts for the two local product enable-state operations."""
from __future__ import annotations

import json

from lingxingapi.base.schema import ResponseResult
from response_contract import ContractError


OPERATIONS: dict[str, str] = {"product.EnableProducts": "Enable", "product.DisableProducts": "Disable"}
LABELS: tuple[str, ...] = ("single", "batch")
_ROOT: frozenset[str] = frozenset(("code", "message", "error_details", "request_id", "response_time", "data", "total"))


def scenario_name(endpoint: str, label: str) -> str:
    return f"{endpoint.removeprefix('product.')}[{label}]"


def validate_product_operate_response(raw: object, *, endpoint: str, scenario: str) -> ResponseResult:
    """Validate captured success precisely; a positive total is not an observed fixture."""
    if endpoint not in OPERATIONS or scenario not in {scenario_name(endpoint, label) for label in LABELS}:
        raise ContractError("input_error", ["产品启用或禁用须指定已登记场景"])
    if (type(raw) is not dict or set(raw) != _ROOT or type(raw["code"]) is not int or raw["code"] != 0
            or raw["message"] != "success" or type(raw["error_details"]) is not list or raw["error_details"]
            or raw["data"] is not None or type(raw["total"]) is not int or raw["total"] != 0
            or any(type(raw[k]) is not str or not raw[k].strip() for k in ("request_id", "response_time"))):
        raise ContractError("difference", ["产品启用或禁用成功响应的精确字段、整数 0 或 null 不符"])
    result = ResponseResult.model_validate(raw)
    expected: dict[str, object] = {"code": 0, "message": "success", "errors": [], "request_id": raw["request_id"],
                                   "response_time": raw["response_time"], "data": None}
    for value in (result.model_dump(warnings="error"), json.loads(result.model_dump_json(warnings="error"))):
        if json.dumps(value, ensure_ascii=False) != json.dumps(expected, ensure_ascii=False):
            raise ContractError("difference", ["产品启用或禁用 SDK 输出字段、顺序、类型或值不符"])
    return result
