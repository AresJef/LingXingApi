"""PlacementOptions full wire contract without changing SDK flattening or coercion.

Only JSON numbers may become float amounts, and existing StrOrNone2Blank fields
retain null-to-blank behavior. The two exact empty timezone arrays prove their
containers only; nonempty untyped rules remain a coverage gap. The explicit
empty-placement-options scenario is synthetic support, not captured evidence.
errorDetails is compared as opaque JSON; public redaction belongs to tools.
"""

from __future__ import annotations

from collections.abc import Iterable
from copy import deepcopy
import json
from typing import get_args, get_origin

from pydantic import BaseModel, ValidationError

from lingxingapi.fba import schema
from lingxingapi.fields import StrOrNone2Blank
from fba_sta_plan_detail_contract import _data_value_issues, _is_json_value
from fba_sta_plans_contract import (
    EMPTY_LIST_GAP,
    ROOT_COPIES,
    ROOT_FIELDS,
    _dump_value_issues,
    _object_issues,
    _raise_issues,
    _same_json,
)
from response_contract import (
    ContractError,
    _schema_error_issues,
    contract_issues,
    field_keys,
    parsed_value_issues,
)

EMPTY_SCENARIO = "empty-placement-options"
DATA_FIELDS = ("inboundPlanId", "placementOptionList")
TIMEZONE_ARRAYS = {"transitions": "transitions", "transitionRules": "transition_rules"}


def _check_json(value: object, *, operation: str) -> None:
    try:
        if not _is_json_value(value):
            raise TypeError
        json.dumps(value, allow_nan=False)
    except Exception as exc:
        raise ContractError(
            "difference",
            [f"PlacementOptions {operation}不是标准 JSON：{type(exc).__name__}；未显示输入"],
        ) from None


def _options(raw: object) -> object:
    data = raw.get("data")
    return data.get("placementOptionList") if type(data) is dict else None


def _timezone_rules(option: object) -> object:
    expiration = option.get("expiration") if type(option) is dict else None
    offset = expiration.get("offset") if type(expiration) is dict else None
    return offset.get("rules") if type(offset) is dict else None


def _approved_issues(
    issues: Iterable[str],
    raw: dict[str, object],
    *,
    direction: str,
    scenario: str | None,
) -> list[str]:
    """Waive only observed exact empty timezone containers and explicit empty options."""
    allowed = set()
    options = _options(raw)
    if type(options) is list:
        if scenario == EMPTY_SCENARIO and options == []:
            path = "$.data.placementOptionList" if direction == "input" else "$.data"
            allowed.add(path + EMPTY_LIST_GAP)
        for index, option in enumerate(options):
            rules = _timezone_rules(option)
            if type(rules) is not dict:
                continue
            for wire_name, public_name in TIMEZONE_ARRAYS.items():
                if type(rules.get(wire_name)) is list and rules[wire_name] == []:
                    path = (
                        f"$.data.placementOptionList[{index}].expiration.offset.rules.{wire_name}"
                        if direction == "input"
                        else f"$.data[{index}].expiration.offset.rules.{public_name}"
                    )
                    allowed.add(path + EMPTY_LIST_GAP)
    if direction == "output" and type(raw.get("errorDetails")) is list:
        allowed.add("$.errors: 覆盖不足，模型未声明列表元素结构")
    return [issue for issue in issues if issue not in allowed]


def _scalar_wire_issues(value: object, annotation: object, path: str) -> list[str]:
    """Check scalar JSON types independently of Pydantic's permissive conversions."""
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        if type(value) is not dict:
            return []  # contract_issues reports container differences.
        return [
            issue
            for key, (name, child) in field_keys(annotation).items()
            if key in value
            for issue in _scalar_wire_issues(
                value[key], StrOrNone2Blank if annotation.model_fields[name].rebuild_annotation() == StrOrNone2Blank else child,
                f"{path}.{key}",
            )
        ]
    if get_origin(annotation) is list:
        if type(value) is not list:
            return []
        child = get_args(annotation)[0]
        return [
            issue
            for index, item in enumerate(value)
            for issue in _scalar_wire_issues(item, child, f"{path}[{index}]")
        ]
    if annotation == StrOrNone2Blank:
        if value is None:
            return []
        annotation = str
    scalar = next(
        (kind for kind in (bool, str, int, float)
         if isinstance(annotation, type) and issubclass(annotation, kind)),
        None,
    )
    if scalar is float:
        return [] if type(value) in (int, float) else [
            f"{path}: JSON 类型应为 number，不能使用 bool 或字符串"
        ]
    if scalar is not None and type(value) is not scalar:
        expected = {bool: "boolean", str: "string", int: "integer"}[scalar]
        return [f"{path}: JSON 类型应为 {expected}，不能静默转换"]
    return []


def _wire_issues(raw: dict[str, object], scenario: str | None) -> list[str]:
    issues = _object_issues(raw, ROOT_FIELDS, "$", optional=ROOT_COPIES)
    for key in ("message", "requestId", "responseTime", "response_time"):
        if key in raw and type(raw[key]) is not str:
            issues.append(f"$.{key}: JSON 类型应为 string")
    if "errorDetails" in raw and raw["errorDetails"] is not None and type(raw["errorDetails"]) is not list:
        issues.append("$.errorDetails: JSON 类型应为 null 或 array")
    for copy_key, primary in ROOT_COPIES.items():
        if copy_key == "response_time":
            continue
        if copy_key in raw and primary in raw and not _same_json(raw[copy_key], raw[primary]):
            issues.append(f"$.{copy_key}: 元信息副本与主字段的类型或值不一致")
    if "data" not in raw:
        return issues
    data = raw["data"]
    issues += _object_issues(data, DATA_FIELDS, "$.data")
    if type(data) is not dict:
        return issues
    if "inboundPlanId" in data and type(data["inboundPlanId"]) is not str:
        issues.append("$.data.inboundPlanId: JSON 类型应为 string")
    if "placementOptionList" not in data:
        return issues
    options = data["placementOptionList"]
    annotation = list[schema.PlacementOption]
    issues += contract_issues(options, annotation, "$.data.placementOptionList")
    issues += _scalar_wire_issues(options, annotation, "$.data.placementOptionList")
    if scenario == EMPTY_SCENARIO and not (type(options) is list and options == []):
        issues.append("$.data.placementOptionList: 显式空分仓方案场景必须是空数组")
    if type(options) is list:
        for index, option in enumerate(options):
            rules = _timezone_rules(option)
            if type(rules) is dict:
                for key in TIMEZONE_ARRAYS:
                    if type(rules.get(key)) is list and rules[key]:
                        issues.append(
                            f"$.data.placementOptionList[{index}].expiration.offset.rules.{key}"
                            ": 覆盖不足，非空时区规则元素尚未确认"
                        )
    return _approved_issues(issues, raw, direction="input", scenario=scenario)


def _expected_options(options: list[dict[str, object]]) -> list[dict[str, object]]:
    """Normalize only an independent comparison view; the SDK receives full raw JSON."""
    expected = deepcopy(options)
    for option in expected:
        option["feeCount"] = float(option["feeCount"])
        for fee in option["fees"]:
            fee["amount"] = float(fee["amount"])
    return expected


def _parsed_issues(raw: dict[str, object], parsed: schema.PlacementOptions) -> list[str]:
    if type(parsed) is not schema.PlacementOptions:
        return ["$: SDK 解析对象类型与 PlacementOptions 不一致"]
    expected = {
        "code": raw["code"],
        "message": raw["message"],
        "errors": [] if raw["errorDetails"] is None else raw["errorDetails"],
        "request_id": raw["requestId"],
        "response_time": raw["responseTime"],
    }
    issues = [
        f"$.{name}: SDK 解析值或类型与原始元信息语义不一致"
        for name, value in expected.items()
        if not _same_json(getattr(parsed, name, None), value)
    ]
    options = raw["data"]["placementOptionList"]
    for name in ("response_count", "total_count"):
        if type(getattr(parsed, name, None)) is not int or getattr(parsed, name) != len(options):
            issues.append(f"$.{name}: SDK 派生数量的类型或值与原始分仓方案数量不一致")
    return issues + _data_value_issues(
        _expected_options(options), getattr(parsed, "data", None),
        list[schema.PlacementOption], "$.data.placementOptionList",
    )


def validate_placement_options_response(
    raw: object, model: type[schema.PlacementOptions]=schema.PlacementOptions, *, scenario: str | None=None
) -> schema.PlacementOptions:
    """Validate full wire, real parsed values, and both public JSON dump modes.

    Only an exact integer-zero business response reaches the success schema.
    Complete deepcopy preserves metadata copies, unknown fields and missing fields
    for the SDK; no wire values or containers are fabricated or normalized first.
    """
    if model is not schema.PlacementOptions:
        raise ContractError("input_error", ["PlacementOptions 专用契约仅允许精确 PlacementOptions Schema"])
    if scenario is not None and scenario != EMPTY_SCENARIO:
        raise ContractError("input_error", ["未知 PlacementOptions 场景"])
    if type(raw) is not dict:
        raise ContractError("difference", ["$: JSON 类型应为 object"])
    if "code" not in raw:
        raise ContractError("difference", ["$.code: 模型字段在样本中缺失"])
    if type(raw["code"]) is not int or raw["code"] != 0:
        raise ContractError("difference", ["$.code: 不是整数 0 的成功业务响应"])
    _check_json(raw, operation="原文")
    issues = _wire_issues(raw, scenario)
    try:
        parsed = model.model_validate(deepcopy(raw))
    except ValidationError as exc:
        schema_issues = [
            issue.replace("$.data[", "$.data.placementOptionList[", 1)
            for issue in _schema_error_issues(exc, model)
        ]
        raise ContractError("difference", sorted(set([*issues, *schema_issues]))) from None
    except Exception as exc:
        raise ContractError("difference", [
            *sorted(set(issues)),
            f"PlacementOptions Schema 解析失败：{type(exc).__name__}；未显示输入",
        ]) from None
    _raise_issues(issues)
    _raise_issues(_parsed_issues(raw, parsed))
    for by_alias in (False, True):
        try:
            dumped = parsed.model_dump(mode="json", by_alias=by_alias, warnings="error")
        except Exception as exc:
            raise ContractError("difference", [
                f"PlacementOptions JSON 序列化失败：{type(exc).__name__}；未显示输入",
            ]) from None
        _check_json(dumped, operation="序列化结果")
        _raise_issues(_parsed_issues(raw, parsed))
        output_issues = contract_issues(dumped, model, direction="output")
        structural = _approved_issues(output_issues, raw, direction="output", scenario=scenario)
        if any("覆盖不足" not in issue for issue in structural):
            _raise_issues(structural)
        output_issues += parsed_value_issues(dumped, parsed, direction="output")
        output_issues += _dump_value_issues(dumped, parsed, model)
        _raise_issues(_approved_issues(output_issues, raw, direction="output", scenario=scenario))
    return parsed
