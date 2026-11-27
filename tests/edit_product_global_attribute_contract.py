"""Dedicated offline acceptance contract for EditProductGlobalAttribute."""

from __future__ import annotations

import copy
import json
import re
from typing import TYPE_CHECKING

from pydantic import ValidationError

from lingxingapi.base.api import BaseAPI
from lingxingapi.errors import UnknownRequestError
from lingxingapi.product.route import EDIT_PRODUCT_GLOBAL_ATTRIBUTE
from response_contract import ContractError

if TYPE_CHECKING:
    from lingxingapi.product.schema import EditProductGlobalAttributeResult

LABELS: tuple[str, ...] = ("create", "duplicate", "rename-parent", "rename-value", "append", "restore")
SCENARIOS: dict[str, str] = {label: f"EditProductGlobalAttribute[{label}]" for label in LABELS}
_ROOT: frozenset[str] = frozenset(
    ("code", "message", "error_details", "request_id", "response_time", "data", "total")
)
_ROW_KEYS: frozenset[str] = frozenset(("pa_id", "pai_id"))


def validate_edit_product_global_attribute_response(
    raw: object, *, scenario: str
) -> EditProductGlobalAttributeResult | None:
    """Check the complete observed wire response and actual SDK behavior per scenario."""
    if scenario not in SCENARIOS.values():
        raise ContractError("input_error", ["EditProductGlobalAttribute 必须指定已登记的专用场景"])
    if (
        type(raw) is not dict or set(raw) != _ROOT
        or type(raw["code"]) is not int or type(raw["total"]) is not int or raw["total"] != 0
        or any(type(raw[k]) is not str for k in ("message", "request_id", "response_time"))
    ):
        raise ContractError("difference", ["EditProductGlobalAttribute 响应根字段或类型不符"])

    if scenario == SCENARIOS["duplicate"]:
        detail = raw["error_details"]
        if (
            raw["code"] != 301000 or raw["message"] != "" or raw["data"] is not None
            or type(detail) is not str or re.fullmatch(r"错误：属性已存在 \[请求码:[0-9A-F]{6}\]", detail) is None
        ):
            raise ContractError("difference", ["EditProductGlobalAttribute 重复属性拒绝结构不符"])
        try:
            BaseAPI._handle_response_data(None, EDIT_PRODUCT_GLOBAL_ATTRIBUTE, json.dumps(raw).encode(), False)
        except UnknownRequestError as exc:
            if detail not in str(exc) or "错误代码: 301000" not in str(exc):
                raise ContractError("difference", ["SDK 未保留重复属性原始业务错误明细"]) from None
            return None
        except Exception:
            raise ContractError("difference", ["SDK 未抛出预期重复属性业务错误"]) from None
        raise ContractError("difference", ["SDK 未拒绝预期重复属性响应"])

    if raw["code"] != 0 or raw["message"] != "success" or type(raw["error_details"]) is not list or raw["error_details"]:
        raise ContractError("difference", ["EditProductGlobalAttribute 成功根字段或类型不符"])
    size = 2 if scenario == SCENARIOS["create"] else 1 if scenario == SCENARIOS["append"] else None
    source = raw["data"]
    rows: list[dict[str, int]] = []
    if size is None:
        if source is not None:
            raise ContractError("difference", ["EditProductGlobalAttribute 此成功场景要求显式 null 响应数据"])
    else:
        if type(source) is not list or len(source) != size:
            raise ContractError("difference", ["EditProductGlobalAttribute 成功条目数量或类型不符"])
        for row in source:
            if type(row) is not dict or set(row) != _ROW_KEYS or any(type(row[key]) is not int for key in _ROW_KEYS):
                raise ContractError("difference", ["EditProductGlobalAttribute 成功条目字段或类型不符"])
            rows.append({"attr_id": row["pa_id"], "attr_value_id": row["pai_id"]})

    from lingxingapi.product.schema import EditProductGlobalAttributeResult

    expected = {
        "code": 0, "message": "success", "errors": [], "request_id": raw["request_id"],
        "response_time": raw["response_time"], "data": rows,
    }
    try:
        parsed = EditProductGlobalAttributeResult.model_validate(copy.deepcopy(raw))
        dumped = parsed.model_dump(warnings="error")
        serialized = json.loads(parsed.model_dump_json(warnings="error"))
    except (ValidationError, ValueError, TypeError):
        raise ContractError("difference", ["属性编辑 SDK 响应校验或序列化未通过；不显示源值"]) from None
    for result in (dumped, serialized):
        if (
            result != expected or tuple(result) != tuple(expected) or type(result["code"]) is not int
            or type(result["data"]) is not list or any(
                tuple(row) != tuple(reference) or any(type(row[key]) is not int for key in reference)
                for row, reference in zip(result["data"], rows, strict=True)
            )
        ):
            raise ContractError("difference", ["属性编辑 SDK 字段、类型、顺序或序列化值不符"])
    return parsed
