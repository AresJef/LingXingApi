"""Strict write receipts and the six observed business rejections."""
from __future__ import annotations

import json
from typing import NoReturn

from lingxingapi.base.api import BaseAPI
from lingxingapi.errors import InternalServerError
from lingxingapi.purchase.route import EDIT_SUPPLIER
from lingxingapi.purchase.schema import EditSupplierResult
from response_contract import ContractError

REJECTIONS: dict[str, str] = {
    "omitted-fields-and-settlement": "结算方式的取值必须包含在[7, 8]里面",
    "invalid-employee-level": "规模：员工数的取值必须包含在[1, 2, 3, 4, 5]里面",
    "invalid-rating": "level的取值必须包含在[1, 2, 3, 4, 5]里面",
    "code-change-on-edit": "供应商代码长度不能超过 20",
    "invalid-settlement-method": "结算方式的取值必须包含在[7, 8]里面",
    "invalid-payment-method": "错误：支付方式不存在",
}
_ROOT: frozenset[str] = frozenset(("code", "data", "error_details", "message", "request_id", "response_time", "total"))


def _fail(reason: str) -> NoReturn:
    raise ContractError("difference", ["EditSupplier：" + reason]) from None


def verify_edit_supplier_response(raw: object, *, scenario: str | None) -> EditSupplierResult | None:
    if not scenario or not scenario.startswith("EditSupplier/"):
        _fail("缺少登记场景")
    label = scenario.split("/", 1)[1]
    if (type(raw) is not dict or set(raw) != _ROOT or type(raw["code"]) is not int
            or type(raw["total"]) is not int or raw["total"] != 0
            or any(type(raw[k]) is not str for k in ("message", "request_id", "response_time"))):
        _fail("不符合已采集根结构")
    payload = raw["data"]
    if label in REJECTIONS:
        detail = raw["error_details"]
        if (raw["code"] != 500 or payload not in (None, []) or type(detail) is not str
                or not detail.startswith(REJECTIONS[label])):
            _fail("与领星已证实的业务拒绝不符")
        try:
            BaseAPI._handle_response_data(None, EDIT_SUPPLIER, json.dumps(raw).encode(), False)
        except InternalServerError as exc:
            if detail not in str(exc):
                _fail("SDK 未保留业务错误说明")
            return None
        _fail("未按业务拒绝抛错")
    if (raw["code"] != 0 or raw["message"] != "success" or raw["error_details"] != []
            or type(payload) is not dict or set(payload) != {"customer_supplier_id", "erp_supplier_id"}
            or payload["customer_supplier_id"] != "" or type(payload["erp_supplier_id"]) is not int
            or payload["erp_supplier_id"] <= 0):
        _fail("成功回执的 ERP 供应商或已停用旧标识不符")
    try:
        result = EditSupplierResult.model_validate(raw)
    except ValueError:
        _fail("SDK 回执解析失败")
    output = result.model_dump()
    if (output != {"code": 0, "message": raw["message"], "errors": [], "request_id": raw["request_id"],
                   "response_time": raw["response_time"], "data": {"supplier_id": payload["erp_supplier_id"]}}
            or type(result.data.supplier_id) is not int):
        _fail("SDK 回执输出不符")
    return result
