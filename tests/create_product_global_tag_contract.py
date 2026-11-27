"""Exact observed wire and SDK contract for product global-tag creation."""
from __future__ import annotations

import json

from pydantic import ValidationError

from lingxingapi.base.api import BaseAPI
from lingxingapi.errors import UnknownRequestError
from lingxingapi.product.route import CREATE_PRODUCT_GLOBAL_TAG
from lingxingapi.product.schema import CreateProductGlobalTagResult
from response_contract import ContractError

LABELS: tuple[str, ...] = ("create", "duplicate")
SCENARIOS: dict[str, str] = {label: f"CreateProductGlobalTag[{label}]" for label in LABELS}
DUPLICATE_MESSAGE: str = "系统中已存在此标签"
_ROOT: frozenset[str] = frozenset(("code", "message", "request_id", "response_time", "data"))


class _ResponseBoundary:
    _code1_routes: tuple[str, ...] = ()


def validate_create_product_global_tag_response(raw: object, *, scenario: str) -> CreateProductGlobalTagResult | None:
    if scenario not in SCENARIOS.values():
        raise ContractError("input_error", ["CreateProductGlobalTag 需要明确场景"])
    if (type(raw) is not dict or set(raw) != _ROOT or type(raw["code"]) is not int
            or any(type(raw[key]) is not str or not raw[key] for key in ("message", "request_id", "response_time"))):
        raise ContractError("difference", ["CreateProductGlobalTag 响应根键或类型不符"])
    if scenario == SCENARIOS["duplicate"]:
        if raw["code"] != 1 or raw["message"] != DUPLICATE_MESSAGE or raw["data"] is not None:
            raise ContractError("difference", ["重复标签响应业务码、原文或空结构不符"])
        try:
            BaseAPI._handle_response_data(_ResponseBoundary(), CREATE_PRODUCT_GLOBAL_TAG,
                                          json.dumps(raw, ensure_ascii=False).encode(), False)
        except UnknownRequestError as exc:
            if DUPLICATE_MESSAGE in str(exc) and "错误代码: 1" in str(exc):
                return None
        raise ContractError("difference", ["SDK 未保留重复创建原错误"])
    record = raw["data"]
    if (raw["code"] != 0 or raw["message"] != "success" or type(record) is not dict
            or set(record) != {"label_id", "label_name"} or type(record["label_id"]) is not str
            or not record["label_id"].isascii() or not record["label_id"].isdigit() or int(record["label_id"]) <= 0
            or type(record["label_name"]) is not str or not record["label_name"]):
        raise ContractError("difference", ["标签创建成功结构或业务字段类型不符"])
    expected = {
        "code": 0, "message": raw["message"], "errors": [], "request_id": raw["request_id"],
        "response_time": raw["response_time"], "data": {"tag_id": int(record["label_id"]), "tag_name": record["label_name"]},
    }
    try:
        result = CreateProductGlobalTagResult.model_validate(raw)
        python = result.model_dump(warnings="error")
        serialized = json.loads(result.model_dump_json(warnings="error"))
    except (ValidationError, ValueError, TypeError):
        raise ContractError("difference", ["创建标签 SDK 验证或序列化失败"]) from None
    for output in (python, serialized):
        if (output != expected or tuple(output) != tuple(expected) or tuple(output["data"]) != tuple(expected["data"])
                or type(output["data"]["tag_id"]) is not int):
            raise ContractError("difference", ["创建标签 SDK 公开字段或类型不符"])
    return result
