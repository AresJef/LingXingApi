"""Complete ShipmentDetails wire, parsed-model and serialization contract.

The SDK receives the untouched full response through deepcopy. Its actual field
schemas decide conversions; a separate check rejects missing/extra wire fields.
Observed empty tracking arrays prove only the container, with no live element
coverage. ItemCount, item rows and item quantities retain independent meanings.
"""

from __future__ import annotations

from collections.abc import Iterable
from copy import deepcopy
import json

from pydantic import BaseModel, TypeAdapter, ValidationError

from lingxingapi.base.schema import ResponseV2
from lingxingapi.fba import schema
from fba_sta_plan_detail_contract import _is_json_value
from fba_sta_plans_contract import (
    EMPTY_LIST_GAP, ROOT_COPIES, ROOT_FIELDS, _dump_value_issues, _object_issues,
    _raise_issues, _same_json,
)
from response_contract import (
    ContractError, _schema_error_issues, contract_issues, load_json_bytes,
    parsed_value_issues,
)

DATA_FIELDS = ("inboundPlanId", "shipmentList")
DIAGNOSTIC_MESSAGE = "shipmentConfirmationId与inboundPlanId、货件id不支持同时传入"
_MISSING = object()


def _check_json(value: object, *, operation: str) -> None:
    try:
        if not _is_json_value(value):
            raise TypeError
        json.dumps(value, allow_nan=False)
    except Exception as exc:
        raise ContractError("difference", [
            f"ShipmentDetails {operation}不是标准 JSON：{type(exc).__name__}；未显示输入",
        ]) from None


def _envelope_issues(raw: dict[str, object]) -> list[str]:
    issues = _object_issues(raw, ROOT_FIELDS, "$", optional=ROOT_COPIES)
    for key in ("responseTime", "response_time"):
        if key in raw and type(raw[key]) is not str:
            issues.append(f"$.{key}: JSON 类型应为 string")
    for copy_key, primary in ROOT_COPIES.items():
        if copy_key == "response_time":
            continue
        if copy_key in raw and primary in raw and not _same_json(raw[copy_key], raw[primary]):
            issues.append(f"$.{copy_key}: 元信息副本与主字段的类型或值不一致")
    return issues


def _approved_issues(issues: Iterable[str], raw: dict[str, object], *, direction: str) -> list[str]:
    """Only exact empty tracking containers have the observed coverage exception."""
    allowed = set()
    data = raw.get("data")
    rows = data.get("shipmentList") if type(data) is dict else None
    if type(rows) is list:
        for index, row in enumerate(rows):
            if type(row) is dict and type(row.get("trackingNumberList")) is list and row["trackingNumberList"] == []:
                path = (f"$.data.shipmentList[{index}].trackingNumberList" if direction == "input"
                        else f"$.data[{index}].tracking_numbers")
                allowed.add(path + EMPTY_LIST_GAP)
    # ResponseV2 declares opaque errors; retain their complete standard JSON value.
    if direction == "output" and type(raw.get("errorDetails")) is list:
        allowed.add("$.errors: 覆盖不足，模型未声明列表元素结构")
    return [issue for issue in issues if issue not in allowed]


def _wire_issues(raw: dict[str, object]) -> list[str]:
    issues = _envelope_issues(raw)
    if "data" not in raw:
        return issues
    data = raw["data"]
    issues += _object_issues(data, DATA_FIELDS, "$.data")
    if type(data) is not dict:
        return issues
    # This context is outside the flattened public model and is checked separately.
    if "inboundPlanId" in data and type(data["inboundPlanId"]) is not str:
        issues.append("$.data.inboundPlanId: JSON 类型应为 string")
    if "shipmentList" in data:
        issues += contract_issues(data["shipmentList"], list[schema.ShipmentDetail], "$.data.shipmentList")
    return _approved_issues(issues, raw, direction="input")


def _value_issues(expected: object, actual: object, path: str) -> list[str]:
    """Compare every selected model branch, field, list position and exact value type."""
    if type(expected) is not type(actual):
        return [f"{path}: SDK 解析对象或值的精确类型与实际字段 Schema 不一致"]
    if isinstance(expected, BaseModel):
        return [
            issue
            for name in type(expected).model_fields
            for issue in _value_issues(getattr(expected, name), getattr(actual, name, _MISSING), f"{path}.{name}")
        ]
    if type(expected) is list:
        if len(expected) != len(actual):
            return [f"{path}: SDK 解析改变元素数量"]
        return [issue for index, (before, after) in enumerate(zip(expected, actual, strict=True))
                for issue in _value_issues(before, after, f"{path}[{index}]")]
    return [] if _same_json(expected, actual) else [f"{path}: SDK 解析类型或值与实际字段 Schema 不一致"]


def _reference(raw: dict[str, object]) -> tuple[ResponseV2, list[schema.ShipmentDetail]]:
    """Use complete real field schemas without the response-specific flattening step."""
    try:
        metadata = TypeAdapter(ResponseV2).validate_python(deepcopy(raw))
        rows = TypeAdapter(list[schema.ShipmentDetail]).validate_python(deepcopy(raw["data"]["shipmentList"]))
    except ValidationError as exc:
        raise ContractError("difference", _schema_error_issues(exc, schema.ShipmentDetails)) from None
    except Exception as exc:
        raise ContractError("difference", [
            f"ShipmentDetails 对照 Schema 解析失败：{type(exc).__name__}；未显示输入",
        ]) from None
    return metadata, rows


def _parsed_issues(
    parsed: schema.ShipmentDetails,
    reference: tuple[ResponseV2, list[schema.ShipmentDetail]],
) -> list[str]:
    if type(parsed) is not schema.ShipmentDetails:
        return ["$: SDK 解析对象类型与 ShipmentDetails 不一致"]
    metadata, rows = reference
    issues = [
        issue for name in ("code", "message", "errors", "request_id", "response_time")
        for issue in _value_issues(getattr(metadata, name), getattr(parsed, name, _MISSING), f"$.{name}")
    ]
    for name in ("response_count", "total_count"):
        if type(getattr(parsed, name, None)) is not int or getattr(parsed, name) != len(rows):
            issues.append(f"$.{name}: SDK 派生数量的类型或值与完整货件列表长度不一致")
    return issues + _value_issues(rows, getattr(parsed, "data", _MISSING), "$.data.shipmentList")


def _output_issues(
    dumped: dict[str, object],
    parsed: schema.ShipmentDetails,
    raw: dict[str, object],
    *,
    mode: str,
    by_alias: bool,
) -> list[str]:
    issues = contract_issues(dumped, schema.ShipmentDetails, direction="output")
    structural = _approved_issues(issues, raw, direction="output")
    if any("覆盖不足" not in issue for issue in structural):
        _raise_issues(structural)
    issues += parsed_value_issues(dumped, parsed, direction="output")
    issues += _dump_value_issues(dumped, parsed, schema.ShipmentDetails)
    # Optional containers can still satisfy output shape after losing their value.
    # The actual serializer is the reference, independently of model_dump overrides.
    try:
        expected = TypeAdapter(schema.ShipmentDetails).dump_python(
            parsed, mode=mode, by_alias=by_alias, warnings="error",
        )
    except Exception as exc:
        raise ContractError("difference", [
            f"ShipmentDetails 对照 Schema 序列化失败：{type(exc).__name__}；未显示输入",
        ]) from None
    if not _same_json(dumped, expected):
        issues.append("$: 序列化完整类型或值与已核验对象的实际 Schema 序列化不一致")
    return _approved_issues(issues, raw, direction="output")


def validate_shipment_details_response(
    raw: object, model: type[schema.ShipmentDetails]=schema.ShipmentDetails, *, scenario: str | None=None,
) -> schema.ShipmentDetails:
    """Validate only exact integer-zero successes, preserving the complete caller input."""
    if model is not schema.ShipmentDetails or scenario is not None:
        raise ContractError("input_error", ["ShipmentDetails 专用契约仅接受精确 Schema 和默认场景"])
    if type(raw) is not dict:
        raise ContractError("difference", ["$: JSON 类型应为 object"])
    if "code" not in raw:
        raise ContractError("difference", ["$.code: 模型字段在样本中缺失"])
    if type(raw["code"]) is not int or raw["code"] != 0:
        raise ContractError("difference", ["$.code: 不是整数 0 的成功业务响应"])
    _check_json(raw, operation="原文")
    issues = _wire_issues(raw)
    try:
        parsed = model.model_validate(deepcopy(raw))
    except ValidationError as exc:
        schema_issues = [issue.replace("$.data[", "$.data.shipmentList[", 1)
                         for issue in _schema_error_issues(exc, model)]
        raise ContractError("difference", sorted(set([*issues, *schema_issues]))) from None
    except Exception as exc:
        raise ContractError("difference", [
            *sorted(set(issues)), f"ShipmentDetails Schema 解析失败：{type(exc).__name__}；未显示输入",
        ]) from None
    _raise_issues(issues)
    reference = _reference(raw)
    _raise_issues(_parsed_issues(parsed, reference))
    for by_alias in (False, True):
        for mode in ("python", "json"):
            try:
                dumped = parsed.model_dump(mode=mode, by_alias=by_alias, warnings="error")
            except Exception as exc:
                raise ContractError("difference", [
                    f"ShipmentDetails 序列化失败：{type(exc).__name__}；未显示输入",
                ]) from None
            _check_json(dumped, operation="序列化结果")
            _raise_issues(_parsed_issues(parsed, reference))
            _raise_issues(_output_issues(dumped, parsed, raw, mode=mode, by_alias=by_alias))
        try:
            text_dump = load_json_bytes(parsed.model_dump_json(by_alias=by_alias, warnings="error").encode("utf-8"))
        except Exception as exc:
            raise ContractError("difference", [
                f"ShipmentDetails JSON 文本序列化失败：{type(exc).__name__}；未显示输入",
            ]) from None
        _raise_issues(_parsed_issues(parsed, reference))
        _raise_issues(_output_issues(text_dump, parsed, raw, mode="json", by_alias=by_alias))
        if not _same_json(dumped, text_dump):
            raise ContractError("difference", ["$: model_dump_json 与完整 JSON dump 类型或值不一致"])
    return parsed


def validate_diagnostic(raw: object) -> tuple[()]:
    """Recognize only the saved mixed-identifier refusal shape, never a success fixture."""
    if type(raw) is not dict:
        raise ContractError("difference", ["$: JSON 类型应为 object"])
    _check_json(raw, operation="诊断原文")
    issues = _envelope_issues(raw)
    if type(raw.get("code")) is not int or raw["code"] != -1:
        issues.append("$.code: 诊断必须为精确整数 -1")
    if raw.get("message") != DIAGNOSTIC_MESSAGE:
        issues.append("$.message: 不是已确认的混传拒绝信息")
    for key in ("data", "errorDetails"):
        if raw.get(key, _MISSING) is not None:
            issues.append(f"$.{key}: 已确认的混传拒绝必须为 null")
    for key in ("requestId", "responseTime"):
        if key in raw and type(raw[key]) is not str:
            issues.append(f"$.{key}: 诊断元信息必须为 string")
    _raise_issues(issues)
    return ()
