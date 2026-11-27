"""Strict endpoint-local contracts for the accepted EditBundleProduct captures."""
from __future__ import annotations

import json
import math
import re
from typing import NoReturn

from pydantic import ValidationError

from lingxingapi.base.api import BaseAPI
from lingxingapi.errors import InternalServerError
from lingxingapi.product.route import EDIT_BUNDLE_PRODUCT
from lingxingapi.product.schema import EditBundleProductResult
from response_contract import ContractError

SUCCESS_SCENARIO: str = "EditBundleProduct[success]"
MIXED_RATIO_SCENARIO: str = "EditBundleProduct[mixed-ratio-one-missing]"
RATIO_SUM_SCENARIO: str = "EditBundleProduct[all-explicit-sum-not-one]"
ERROR_REASONS: dict[str, str] = {
    MIXED_RATIO_SCENARIO: "错误：费用比例需分配到每个产品，请调整后重试",
    RATIO_SUM_SCENARIO: "错误：费用比例总和须为1，请调整后重试",
}
_ROOT: frozenset[str] = frozenset(("code", "message", "error_details", "request_id", "response_time", "data", "total"))
_TEXT: dict[str, str] = {
    "category": "category_name", "brand": "brand_name", "model": "product_model",
    "unit": "product_unit", "description": "product_description", "product_developer": "developer_name",
}
_INTEGERS: dict[str, str] = {
    "category_id": "category_id", "brand_id": "brand_id", "status": "status",
    "product_creator_uid": "creator_id", "product_developer_uid": "developer_id",
    "is_append_product_duty": "operator_edit_mode",
}
_ARRAYS: frozenset[str] = frozenset(("group_list", "picture_list", "product_duty_uids"))


def _fail(reason: str) -> NoReturn:
    raise ContractError("difference", ["EditBundleProduct：" + reason]) from None


def _nonempty(value: object) -> bool:
    return type(value) is str and bool(value) and value == value.strip()


def _unsigned(value: object) -> bool:
    return type(value) is int and value >= 0


def _items(raw: object) -> list[dict[str, object]]:
    if type(raw) is not list:
        _fail("group_list 必须是列表")
    out: list[dict[str, object]] = []
    for child in raw:
        if (type(child) is not dict or set(child) not in ({"sku", "quantity"}, {"sku", "quantity", "cost_ratio"})
                or not _nonempty(child["sku"]) or not _unsigned(child["quantity"])):
            _fail("已采子品请求字段或类型差异")
        item: dict[str, object] = {"lsku": child["sku"], "bundle_qty": child["quantity"]}
        if "cost_ratio" in child:
            ratio = child["cost_ratio"]
            if type(ratio) is not float or not math.isfinite(ratio) or ratio < 0:
                _fail("费用占比必须保留有限非负浮点值")
            item["cost_ratio"] = ratio
        out.append(item)
    return out


def _images(raw: object) -> list[dict[str, object]]:
    if type(raw) is not list:
        _fail("picture_list 必须是列表")
    out: list[dict[str, object]] = []
    for image in raw:
        if (type(image) is not dict or set(image) != {"pic_url", "is_primary"}
                or not _nonempty(image["pic_url"]) or not _unsigned(image["is_primary"])):
            _fail("已采图片请求字段或类型差异")
        out.append({"image_url": image["pic_url"], "is_primary": image["is_primary"]})
    return out


def validate_edit_bundle_product_request(raw: object) -> dict[str, object]:
    """Project captured wire keys to public kwargs without changing absent or zero values."""
    required = {"sku", "product_name"}
    if (type(raw) is not dict or not required <= set(raw)
            or set(raw) - required - _TEXT.keys() - _INTEGERS.keys() - _ARRAYS
            or not all(_nonempty(raw[key]) for key in required)):
        _fail("请求根字段或名称类型差异")
    args: dict[str, object] = {"bundle_sku": raw["sku"], "bundle_name": raw["product_name"]}
    for key in raw:
        if key in _TEXT:
            if type(raw[key]) is not str:
                _fail("可选文本需省略或保留字符串（含空字符串）")
            args[_TEXT[key]] = raw[key]
        elif key in _INTEGERS:
            if not _unsigned(raw[key]):
                _fail("可选整数需省略或保留原非负整数（含 0）")
            args[_INTEGERS[key]] = raw[key]
    if "group_list" in raw:
        args["items"] = _items(raw["group_list"])
    if "picture_list" in raw:
        args["product_images"] = _images(raw["picture_list"])
    if "product_duty_uids" in raw:
        owners = raw["product_duty_uids"]
        if type(owners) is not list or not all(_unsigned(value) for value in owners):
            _fail("负责人列表需保留非负整数及显式空列表")
        args["operator_ids"] = owners
    return args


class _ResponseBoundary:
    _code1_routes: tuple[str, ...] = ()


def validate_edit_bundle_product_response(raw: object, *, scenario: str) -> EditBundleProductResult | None:
    """Check complete wire structure, SDK output and both cost-ratio failure reasons."""
    if scenario != SUCCESS_SCENARIO and scenario not in ERROR_REASONS:
        raise ContractError("input_error", ["EditBundleProduct 必须指定已登记场景"])
    code = 0 if scenario == SUCCESS_SCENARIO else 500
    if (type(raw) is not dict or set(raw) != _ROOT or type(raw["code"]) is not int or raw["code"] != code
            or type(raw["total"]) is not int or raw["total"] != 0
            or not _nonempty(raw["request_id"]) or not _nonempty(raw["response_time"])
            or type(data := raw["data"]) is not dict or not _nonempty(data.get("sku"))):
        _fail("响应根字段、类型、业务码或数量不符")
    if code:
        detail = raw["error_details"]
        reason = ERROR_REASONS[scenario]
        if (set(data) != {"product_id", "sku"} or not _unsigned(data["product_id"]) or data["product_id"] == 0
                or raw["message"] != "内部错误" or type(detail) is not str
                or re.fullmatch(re.escape(reason) + r" \[请求码:[0-9A-F]{6}\]", detail) is None):
            _fail("真实费用比例拒绝的原始明细或结构不符")
        try:
            BaseAPI._handle_response_data(_ResponseBoundary(), EDIT_BUNDLE_PRODUCT,
                                          json.dumps(raw, ensure_ascii=False).encode(), False)
        except InternalServerError as exc:
            if detail in str(exc) and "错误代码: 500" in str(exc):
                return None
        _fail("SDK 未原样保留费用比例错误业务码与详细原因")
    if (set(data) != {"product_id", "sku", "sku_identifier"} or data["sku_identifier"] != ""
            or raw["message"] != "success" or type(raw["error_details"]) is not list or raw["error_details"]):
        _fail("成功响应字段、提示或原始空识别码不符")
    identity = data["product_id"]
    if type(identity) is str and identity.isascii() and identity.isdigit():
        identity = int(identity)
    if not _unsigned(identity) or identity == 0:
        _fail("成功响应产品 ID 需为正整数或正整数数字字符串")
    try:
        model = EditBundleProductResult.model_validate(raw)
        dumped = model.model_dump(warnings="error")
        serialized = json.loads(model.model_dump_json(warnings="error"))
    except (ValidationError, TypeError, ValueError):
        _fail("SDK 响应校验或序列化失败（不输出原值）")
    expected = {
        "code": 0, "message": "success", "errors": [], "request_id": raw["request_id"],
        "response_time": raw["response_time"],
        "data": {"bundle_id": identity, "bundle_sku": data["sku"], "sku_identifier": ""},
    }
    if (dumped != expected or serialized != expected or tuple(dumped) != tuple(expected)
            or tuple(dumped["data"]) != tuple(expected["data"]) or type(model.data.bundle_id) is not int):
        _fail("SDK 字段、顺序、类型或序列化值不符")
    return model
