"""Complete ShipmentTransports wire, model and serialization contract.

The SDK receives a deepcopy of the untouched response. Its complete schemas
determine scalar conversions; independent checks reject missing or ignored keys.
Both context identifiers are checked before the SDK flattens transportVOList.
No empty-option or missing-field coverage exceptions are granted.
"""

from __future__ import annotations

from copy import deepcopy
import datetime
import json

from pydantic import BaseModel, TypeAdapter, ValidationError

from lingxingapi.base.schema import ResponseV2
from lingxingapi.fba import schema
from fba_sta_plan_detail_contract import _is_json_value
from fba_sta_plans_contract import ROOT_COPIES, ROOT_FIELDS, _object_issues, _raise_issues, _same_json
from response_contract import ContractError, _schema_error_issues, contract_issues, load_json_bytes

DATA_FIELDS = ("inboundPlanId", "shipmentId", "transportVOList")
_MISSING = object()


def _check_json(value: object, operation: str) -> None:
    try:
        if not _is_json_value(value):
            raise TypeError
        json.dumps(value, allow_nan=False)
    except Exception as exc:
        raise ContractError("difference", [
            f"ShipmentTransports {operation}不是标准 JSON：{type(exc).__name__}；未显示输入",
        ]) from None


def _wire_issues(raw: dict[str, object]) -> list[str]:
    issues = _object_issues(raw, ROOT_FIELDS, "$", optional=ROOT_COPIES)
    for copy_key, primary in ROOT_COPIES.items():
        if copy_key in raw and primary in raw and not _same_json(raw[copy_key], raw[primary]):
            issues.append(f"$.{copy_key}: 元信息副本与主字段的类型或值不一致")
    if "data" not in raw:
        return issues
    data = raw["data"]
    issues += _object_issues(data, DATA_FIELDS, "$.data")
    if type(data) is dict:
        for key in ("inboundPlanId", "shipmentId"):
            if key in data:
                try:
                    TypeAdapter(str).validate_python(data[key])
                except ValidationError:
                    issues.append(f"$.data.{key}: 上下文标识的字符串 Schema 验证失败")
        if "transportVOList" in data:
            issues += contract_issues(data["transportVOList"], list[schema.ShipmentTransport], "$.data.transportVOList")
    return issues


def _value_issues(expected: object, actual: object, path: str="$") -> list[str]:
    if type(expected) is not type(actual):
        return [f"{path}: SDK 对象或值的精确类型与实际 Schema 不一致"]
    if isinstance(expected, BaseModel):
        return [issue for name in type(expected).model_fields
                for issue in _value_issues(getattr(expected, name), getattr(actual, name, _MISSING), f"{path}.{name}")]
    if type(expected) is list:
        if len(expected) != len(actual):
            return [f"{path}: SDK 解析改变元素数量"]
        return [issue for index, (before, after) in enumerate(zip(expected, actual, strict=True))
                for issue in _value_issues(before, after, f"{path}[{index}]")]
    return [] if _same_json(expected, actual) else [f"{path}: SDK 解析类型或值与实际 Schema 不一致"]


def _reference(raw: dict[str, object]) -> schema.ShipmentTransports:
    """Use the real response MRO and all real row validators independently."""
    try:
        metadata = TypeAdapter(ResponseV2).validate_python(deepcopy(raw))
        rows = TypeAdapter(list[schema.ShipmentTransport]).validate_python(deepcopy(raw["data"]["transportVOList"]))
        return schema.ShipmentTransports.model_construct(
            **{name: getattr(metadata, name) for name in ("code", "message", "errors", "request_id", "response_time")},
            data=rows, response_count=len(rows), total_count=len(rows),
        )
    except ValidationError as exc:
        raise ContractError("difference", _schema_error_issues(exc, schema.ShipmentTransports)) from None
    except Exception as exc:
        raise ContractError("difference", [
            f"ShipmentTransports 对照 Schema 解析失败：{type(exc).__name__}；未显示输入",
        ]) from None


def _generated_time_issues(value: object, before: datetime.datetime, after: datetime.datetime) -> list[str]:
    """Bound a null default by real ResponseV2 parses, then freeze its exact value."""
    try:
        exact_format = (type(value) is str and
                        datetime.datetime.fromisoformat(value).isoformat(sep=" ", timespec="seconds") == value)
        lower, upper = sorted((before, after))
        if exact_format and lower <= value <= upper:
            return []
    except (TypeError, ValueError):
        pass
    return ["$.response_time: SDK 生成时间的类型、格式或值不在实际 Schema 时钟窗口内"]


def _output_issues(
    dumped: dict[str, object],
    reference: schema.ShipmentTransports,
    *,
    mode: str,
    by_alias: bool,
) -> list[str]:
    issues = _object_issues(dumped, schema.ShipmentTransports.model_fields, "$")
    if type(dumped) is dict and "data" in dumped:
        issues += contract_issues(dumped["data"], list[schema.ShipmentTransport], "$.data", direction="output")
    _raise_issues(issues)
    try:
        expected = TypeAdapter(schema.ShipmentTransports).dump_python(
            reference, mode=mode, by_alias=by_alias, warnings="error",
        )
    except Exception as exc:
        raise ContractError("difference", [
            f"ShipmentTransports 对照 Schema 序列化失败：{type(exc).__name__}；未显示输入",
        ]) from None
    if not _same_json(expected, dumped):
        raise ContractError("difference", ["$: 序列化完整类型或值与已核验 Schema 结果不一致"])


def validate_shipment_transports_response(
    raw: object, model: type[schema.ShipmentTransports]=schema.ShipmentTransports, *, scenario: str | None=None,
) -> schema.ShipmentTransports:
    """Validate exact integer-zero successes without changing the caller input."""
    if model is not schema.ShipmentTransports or scenario is not None:
        raise ContractError("input_error", ["ShipmentTransports 专用契约仅接受精确 Schema 和默认场景"])
    if type(raw) is not dict:
        raise ContractError("difference", ["$: JSON 类型应为 object"])
    if "code" not in raw:
        raise ContractError("difference", ["$.code: 模型字段在样本中缺失"])
    if type(raw["code"]) is not int or raw["code"] != 0:
        raise ContractError("difference", ["$.code: 不是整数 0 的成功业务响应"])
    _check_json(raw, "原文")
    issues = _wire_issues(raw)
    try:
        before = (TypeAdapter(ResponseV2).validate_python(deepcopy(raw))
                  if raw.get("responseTime", _MISSING) is None else None)
        parsed = model.model_validate(deepcopy(raw))
    except ValidationError as exc:
        schema_issues = [issue.replace("$.data[", "$.data.transportVOList[", 1)
                         for issue in _schema_error_issues(exc, model)]
        raise ContractError("difference", sorted(set([*issues, *schema_issues]))) from None
    except Exception as exc:
        raise ContractError("difference", [
            *sorted(set(issues)), f"ShipmentTransports Schema 解析失败：{type(exc).__name__}；未显示输入",
        ]) from None
    _raise_issues(issues)
    reference = _reference(raw)
    if before is not None:
        generated = getattr(parsed, "response_time", _MISSING)
        _raise_issues(_generated_time_issues(generated, before.response_time, reference.response_time))
        reference.response_time = generated
    _raise_issues(_value_issues(reference, parsed))
    for by_alias in (False, True):
        for mode in ("python", "json"):
            try:
                dumped = parsed.model_dump(mode=mode, by_alias=by_alias, warnings="error")
            except Exception as exc:
                raise ContractError("difference", [
                    f"ShipmentTransports 序列化失败：{type(exc).__name__}；未显示输入",
                ]) from None
            _check_json(dumped, "序列化结果")
            _raise_issues(_value_issues(reference, parsed))
            _output_issues(dumped, reference, mode=mode, by_alias=by_alias)
        try:
            text_dump = load_json_bytes(parsed.model_dump_json(by_alias=by_alias, warnings="error").encode("utf-8"))
        except Exception as exc:
            raise ContractError("difference", [
                f"ShipmentTransports JSON 文本序列化失败：{type(exc).__name__}；未显示输入",
            ]) from None
        _raise_issues(_value_issues(reference, parsed))
        _output_issues(text_dump, reference, mode="json", by_alias=by_alias)
        if not _same_json(dumped, text_dump):
            raise ContractError("difference", ["$: model_dump_json 与完整 JSON dump 类型或值不一致"])
    return parsed
