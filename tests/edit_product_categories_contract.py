"""Dedicated offline acceptance contract for EditProductCategories."""

from __future__ import annotations

import copy
import json
import re

from pydantic import ValidationError

from lingxingapi.base.api import BaseAPI
from lingxingapi.errors import BusinessOperationError
from lingxingapi.product.route import EDIT_PRODUCT_CATEGORIES
from lingxingapi.product.schema import ProductCategories
from response_contract import ContractError

_ROOT_KEYS: frozenset[str] = frozenset(
    ("code", "message", "error_details", "request_id", "response_time", "total", "data")
)
_SUCCESS_ROW: frozenset[str] = frozenset(("id", "title", "category_code", "parent_cid"))
_REQUIRED_REQUEST: frozenset[str] = frozenset(("title", "category_code"))
_OPTIONAL_REQUEST: frozenset[str] = frozenset(("parent_cid", "id"))
_ERROR_DETAIL: str = "错误：分类简码最长10字，只允许数字和字母！"


def _digits(value: object) -> bool:
    return type(value) is str and re.fullmatch(r"[0-9]+", value) is not None


def validate_edit_product_categories_request(body: object, *, scenario: str = "success") -> None:
    """Verify the frozen batch wire shape without sending anything."""
    if scenario not in {"success", "failure"}:
        raise ContractError("input_error", ["EditProductCategories 请求场景不符"])
    if type(body) is not dict or set(body) != {"data"} or type(body["data"]) is not list:
        raise ContractError("difference", ["EditProductCategories 请求根结构不符"])
    items = body["data"]
    if not 1 <= len(items) <= 3 or scenario == "failure" and len(items) != 1:
        raise ContractError("difference", ["EditProductCategories 请求条目数量不符"])
    for row in items:
        if (
            type(row) is not dict or not _REQUIRED_REQUEST <= set(row) <= _REQUIRED_REQUEST | _OPTIONAL_REQUEST
            or type(row["title"]) is not str or not row["title"].strip()
            or type(row["category_code"]) is not str
            or any(type(row[key]) is not int or row[key] < 0 for key in _OPTIONAL_REQUEST if key in row)
        ):
            raise ContractError("difference", ["EditProductCategories 请求条目字段或类型不符"])
        pattern = r"[A-Za-z0-9]{11}" if scenario == "failure" else r"[A-Za-z0-9]{0,10}"
        if re.fullmatch(pattern, row["category_code"]) is None:
            raise ContractError("difference", ["EditProductCategories 请求简码不符合场景"])


def validate_edit_product_categories_response(
    raw: object, *, scenario: str
) -> ProductCategories | None:
    """Check archived success via the SDK model and archived rejection via the SDK handler."""
    if scenario not in {"success", "failure"}:
        raise ContractError("input_error", ["EditProductCategories 必须指定 success 或 failure 场景"])
    if (
        type(raw) is not dict or set(raw) != _ROOT_KEYS or type(raw["code"]) is not int
        or type(raw["total"]) is not int or raw["total"] != 0
        or any(type(raw[k]) is not str for k in ("message", "request_id", "response_time"))
        or type(raw["error_details"]) is not list or type(raw["data"]) is not list
    ):
        raise ContractError("difference", ["EditProductCategories 响应根字段或类型不符"])
    if scenario == "failure":
        details = raw["error_details"]
        if raw["code"] != 1000 or raw["message"] != "业务处理失败" or raw["data"] or len(details) != 1:
            raise ContractError("difference", ["EditProductCategories 预期业务失败结构不符"])
        detail = details[0]
        if (
            type(detail) is not dict or set(detail) != {"params", "message"}
            or detail["message"] != _ERROR_DETAIL or type(detail["params"]) is not dict
            or set(detail["params"]) != {"category_code", "title", "parent_cid"}
            or detail["params"]["parent_cid"] != "0" or type(detail["params"]["title"]) is not str
            or not detail["params"]["title"].strip() or type(detail["params"]["category_code"]) is not str
            or re.fullmatch(r"[A-Za-z0-9]{11}", detail["params"]["category_code"]) is None
        ):
            raise ContractError("difference", ["EditProductCategories 预期业务失败明细不符"])
        try:
            BaseAPI._handle_response_data(None, EDIT_PRODUCT_CATEGORIES, json.dumps(raw).encode(), False)
        except BusinessOperationError as exc:
            if repr(details) not in str(exc) or "错误代码: 1000" not in str(exc):
                raise ContractError("difference", ["SDK 未保留分类编辑业务错误明细"]) from None
            return None
        except Exception:
            raise ContractError("difference", ["SDK 未抛出预期的分类编辑业务错误"]) from None
        raise ContractError("difference", ["SDK 未拒绝预期失败响应"])

    if raw["code"] != 0 or raw["message"] != "success" or raw["error_details"] or not raw["data"]:
        raise ContractError("difference", ["EditProductCategories 成功场景结构不符"])
    expected_rows: list[dict[str, int | str]] = []
    for row in raw["data"]:
        if (
            type(row) is not dict or set(row) != _SUCCESS_ROW or not _digits(row["id"])
            or type(row["title"]) is not str or type(row["category_code"]) is not str
            or not (_digits(row["parent_cid"]) or row["parent_cid"] == "")
        ):
            raise ContractError("difference", ["EditProductCategories 成功条目字段或类型不符"])
        expected_rows.append({
            "category_id": int(row["id"]), "category_name": row["title"],
            "category_code": row["category_code"], "parent_category_id": int(row["parent_cid"] or "0"),
        })
    expected = {
        "code": 0, "message": "success", "errors": [], "request_id": raw["request_id"],
        "response_time": raw["response_time"], "response_count": len(expected_rows),
        "total_count": len(expected_rows), "data": expected_rows,
    }
    try:
        parsed = ProductCategories.model_validate(copy.deepcopy(raw))
        dumped = parsed.model_dump(warnings="error")
        serialized = json.loads(parsed.model_dump_json(warnings="error"))
    except (ValidationError, ValueError, TypeError):
        raise ContractError("difference", ["分类编辑 SDK 响应校验或序列化未通过；不显示源值"]) from None
    if (
        dumped != expected or serialized != expected or tuple(dumped) != tuple(expected)
        or tuple(serialized) != tuple(expected)
        or any(tuple(row) != tuple(reference) or any(type(row[key]) is not type(reference[key]) for key in reference)
               for rows in (dumped["data"], serialized["data"])
               for row, reference in zip(rows, expected_rows, strict=True))
        or any(type(result[key]) is not int for result in (dumped, serialized)
               for key in ("code", "response_count", "total_count"))
    ):
        raise ContractError("difference", ["分类编辑 SDK 数量、条目、类型、顺序或序列化值不符"])
    return parsed
