"""Dedicated EditProductBrands acceptance; never sends a write request."""

from __future__ import annotations

import copy
import json
import re

from pydantic import ValidationError

from lingxingapi.base.api import BaseAPI
from lingxingapi.errors import InvalidParametersError
from lingxingapi.product.route import EDIT_PRODUCT_BRANDS
from lingxingapi.product.schema import ProductBrands
from response_contract import ContractError

LABELS: tuple[str, ...] = (
    "create-single", "create-batch", "reject-title-length", "rename",
    "change-code", "omit-code", "restore",
)
SCENARIOS: dict[str, str] = {label: f"EditProductBrands[{label}]" for label in LABELS}
_ROOT_KEYS: frozenset[str] = frozenset(
    ("code", "message", "error_details", "request_id", "response_time", "data", "total")
)
_ROW_KEYS: frozenset[str] = frozenset(("id", "title", "brand_code"))
_ERROR_DETAIL: str = "data[0].title => title长度不能超过 32"


def validate_edit_product_brands_response(
    raw: object, *, scenario: str
) -> ProductBrands | None:
    """Check each accepted observed shape without expanding it to other write scenarios."""
    if scenario not in SCENARIOS.values():
        raise ContractError("input_error", ["EditProductBrands 必须指定已登记的专用场景"])
    if (
        type(raw) is not dict or set(raw) != _ROOT_KEYS or type(raw["code"]) is not int
        or type(raw["total"]) is not int
        or any(type(raw[k]) is not str for k in ("message", "request_id", "response_time"))
        or type(raw["error_details"]) is not list or type(raw["data"]) is not list
    ):
        raise ContractError("difference", ["EditProductBrands 响应根字段或类型不符"])

    if scenario == SCENARIOS["reject-title-length"]:
        if (
            raw["code"] != 102 or raw["message"] != "参数不合法" or raw["total"] != 0
            or raw["data"] or raw["error_details"] != [_ERROR_DETAIL]
        ):
            raise ContractError("difference", ["EditProductBrands 标题长度拒绝不符"])
        try:
            BaseAPI._handle_response_data(None, EDIT_PRODUCT_BRANDS, json.dumps(raw).encode(), False)
        except InvalidParametersError as exc:
            if _ERROR_DETAIL not in str(exc) or "错误代码: 102" not in str(exc):
                raise ContractError("difference", ["SDK 未保留品牌标题长度错误明细"]) from None
            return None
        except Exception:
            raise ContractError("difference", ["SDK 未抛出预期品牌参数错误"]) from None
        raise ContractError("difference", ["SDK 未拒绝预期品牌标题长度错误"])

    size = 2 if scenario in (SCENARIOS["create-batch"], SCENARIOS["restore"]) else 1
    if (
        raw["code"] != 0 or raw["message"] != "success" or raw["error_details"]
        or raw["total"] != size or len(raw["data"]) != size
    ):
        raise ContractError("difference", ["EditProductBrands 成功场景结构或数量不符"])
    is_create = scenario in (SCENARIOS["create-single"], SCENARIOS["create-batch"])
    expected_rows: list[dict[str, int | str]] = []
    for i, row in enumerate(raw["data"]):
        if (
            type(row) is not dict or set(row) != _ROW_KEYS
            or type(row["title"]) is not str or type(row["brand_code"]) is not str
        ):
            raise ContractError("difference", ["EditProductBrands 成功条目字段或类型不符"])
        ident = row["id"]
        if is_create:
            if type(ident) is not str or re.fullmatch(r"[0-9]+", ident) is None:
                raise ContractError("difference", ["EditProductBrands 新增成功 ID 须为数字字符串"])
        elif type(ident) is not int:
            raise ContractError("difference", ["EditProductBrands 编辑成功 ID 须为整数"])
        if (scenario == SCENARIOS["omit-code"] or scenario == SCENARIOS["create-batch"] and i == 1) and row["brand_code"] != "":
            raise ContractError("difference", ["EditProductBrands 预期响应简码为空"])
        expected_rows.append({"brand_id": int(ident), "brand_name": row["title"], "brand_code": row["brand_code"]})

    expected = {
        "code": 0, "message": "success", "errors": [], "request_id": raw["request_id"],
        "response_time": raw["response_time"], "response_count": size, "total_count": raw["total"],
        "data": expected_rows,
    }
    try:
        parsed = ProductBrands.model_validate(copy.deepcopy(raw))
        dumped = parsed.model_dump(warnings="error")
        serialized = json.loads(parsed.model_dump_json(warnings="error"))
    except (ValidationError, ValueError, TypeError):
        raise ContractError("difference", ["品牌编辑 SDK 响应校验或序列化未通过；不显示源值"]) from None
    for result in (dumped, serialized):
        if (
            result != expected or tuple(result) != tuple(expected) or type(result["code"]) is not int
            or type(result["response_count"]) is not int or type(result["total_count"]) is not int
            or any(tuple(row) != tuple(reference) or type(row["brand_id"]) is not int
                   for row, reference in zip(result["data"], expected_rows, strict=True))
        ):
            raise ContractError("difference", ["品牌编辑 SDK 字段、类型、顺序或序列化值不符"])
    return parsed
