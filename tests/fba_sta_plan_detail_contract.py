"""StaPlanDetail 完整原文契约；不改变 SDK、原始响应或共享 checker。

shipmentList 的精确空数组只证明容器结构；productList 仍需非空元素覆盖。
errorDetails 沿 ResponseV2 的 null/list 语义，列表内容仅作 opaque JSON 无损核对。
"""
from __future__ import annotations

from collections.abc import Iterable
from copy import deepcopy
import json
from typing import get_args, get_origin

from pydantic import BaseModel, ValidationError

from lingxingapi.fba import schema
from lingxingapi.fields import StrOrNone2Blank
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


def _is_json_value(value: object) -> bool:
    if type(value) is dict:
        return all(type(key) is str and _is_json_value(child) for key, child in value.items())
    if type(value) is list:
        return all(_is_json_value(child) for child in value)
    return value is None or type(value) in (str, int, float, bool)


def _check_json(value: object, *, operation: str) -> None:
    try:
        if not _is_json_value(value):
            raise TypeError
        json.dumps(value, allow_nan=False)
    except Exception as exc:
        raise ContractError("difference", [
            f"StaPlanDetail {operation}不是标准 JSON：{type(exc).__name__}；未显示输入",
        ]) from None


def _approved_issues(issues: Iterable[str], raw: dict[str, object], *, direction: str) -> list[str]:
    """只按精确路径豁免已确认的空货件容器，不豁免其余空结构。"""
    path = "$.data.shipmentList" if direction == "input" else "$.data.shipments"
    empty_shipments = type(raw["data"].get("shipmentList")) is list and raw["data"]["shipmentList"] == []
    return [issue for issue in issues if not (
        empty_shipments and issue == path + EMPTY_LIST_GAP
        or direction == "output" and type(raw["errorDetails"]) is list
        and issue == "$.errors: 覆盖不足，模型未声明列表元素结构"
    )]


def _wire_issues(raw: dict[str, object]) -> list[str]:
    issues = _object_issues(raw, ROOT_FIELDS, "$", optional=ROOT_COPIES)
    for key in ("message", "requestId", "responseTime"):
        if key in raw and type(raw[key]) is not str:
            issues.append(f"$.{key}: JSON 类型应为 string")
    if "errorDetails" in raw and raw["errorDetails"] is not None and type(raw["errorDetails"]) is not list:
        issues.append("$.errorDetails: JSON 类型应为 null 或 array")
    for copy_key, primary in ROOT_COPIES.items():
        if copy_key in raw and primary in raw and not _same_json(raw[copy_key], raw[primary]):
            issues.append(f"$.{copy_key}: 元信息副本与主字段的类型或值不一致")
    if "data" in raw:
        issues += contract_issues(raw["data"], schema.StaPlanDetail, "$.data")
    if type(raw.get("data")) is dict and "errorDetails" in raw:
        return _approved_issues(issues, raw, direction="input")
    return issues


def _data_value_issues(wire: object, parsed: object, annotation: object, path: str="$.data") -> list[str]:
    """原文和真实解析结果逐字段比较；仅保留已有 StrOrNone2Blank 转换。"""
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        if type(parsed) is not annotation:
            return [f"{path}: SDK 解析对象类型与模型声明不一致"]
        return [issue for key, (name, child) in field_keys(annotation).items()
                for issue in _data_value_issues(
                    wire[key], getattr(parsed, name, None),
                    StrOrNone2Blank if annotation.model_fields[name].rebuild_annotation() == StrOrNone2Blank else child,
                    f"{path}.{key}",
                )]
    if get_origin(annotation) is list:
        if type(parsed) is not list:
            return [f"{path}: SDK 解析数组类型与原始字段不一致"]
        if len(wire) != len(parsed):
            return [f"{path}: SDK 解析改变元素数量"]
        return [issue for index, (before, after) in enumerate(zip(wire, parsed, strict=True))
                for issue in _data_value_issues(before, after, get_args(annotation)[0], f"{path}[{index}]")]
    expected = wire
    if annotation == StrOrNone2Blank:
        expected = "" if wire is None else wire
        annotation = str
    scalar = next((kind for kind in (bool, str, int, float)
                   if isinstance(annotation, type) and issubclass(annotation, kind)), None)
    if scalar is not None and (type(expected) is not scalar or type(parsed) is not scalar):
        return [f"{path}: SDK 解析标量类型或原始类型与模型声明不一致，不能静默转换"]
    return [] if _same_json(expected, parsed) else [f"{path}: SDK 解析类型或值与原始字段语义不一致"]


def _parsed_issues(raw: dict[str, object], parsed: schema.StaPlanDetailData) -> list[str]:
    if type(parsed) is not schema.StaPlanDetailData:
        return ["$: SDK 解析对象类型与 StaPlanDetailData 不一致"]
    issues = []
    expected = {
        "code": raw["code"], "message": raw["message"],
        "errors": [] if raw["errorDetails"] is None else raw["errorDetails"],
        "request_id": raw["requestId"], "response_time": raw["responseTime"],
    }
    for name, value in expected.items():
        if not _same_json(getattr(parsed, name, None), value):
            issues.append(f"$.{name}: SDK 解析值或类型与原始元信息语义不一致")
    for name in ("response_count", "total_count"):
        if type(getattr(parsed, name, None)) is not int or getattr(parsed, name) != 1:
            issues.append(f"$.{name}: SDK 单对象派生数量的类型或值应为整数 1")
    return issues + _data_value_issues(raw["data"], getattr(parsed, "data", None), schema.StaPlanDetail)


def validate_sta_plan_detail_response(
    raw: object,
    model: type[schema.StaPlanDetailData]=schema.StaPlanDetailData,
    *,
    scenario: str | None=None,
) -> schema.StaPlanDetailData:
    """完整原文的专用入口；只接受精确模型和默认场景。

    错误业务码只保留诊断，不套成功 Schema。成功响应始终将完整 deepcopy
    交给真实 SDK，保留元信息副本、未知字段及原始缺失状态供独立核验。
    """
    if model is not schema.StaPlanDetailData:
        raise ContractError("input_error", ["StaPlanDetail 专用契约仅允许精确 StaPlanDetailData Schema"])
    if scenario is not None:
        raise ContractError("input_error", ["StaPlanDetail 专用契约不接受额外场景"])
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
        raise ContractError("difference", sorted(set([*issues, *_schema_error_issues(exc, model)]))) from None
    except Exception as exc:
        raise ContractError("difference", [
            *sorted(set(issues)), f"StaPlanDetail Schema 解析失败：{type(exc).__name__}；未显示输入",
        ]) from None
    _raise_issues(issues)
    _raise_issues(_parsed_issues(raw, parsed))
    for by_alias in (False, True):
        try:
            dumped = parsed.model_dump(mode="json", by_alias=by_alias, warnings="error")
        except Exception as exc:
            raise ContractError("difference", [
                f"StaPlanDetail JSON 序列化失败：{type(exc).__name__}；未显示输入",
            ]) from None
        _check_json(dumped, operation="序列化结果")
        output_issues = contract_issues(dumped, model, direction="output")
        structural = _approved_issues(output_issues, raw, direction="output")
        if any("覆盖不足" not in issue for issue in structural):
            _raise_issues(structural)
        output_issues += parsed_value_issues(dumped, parsed, direction="output")
        output_issues += _dump_value_issues(dumped, parsed, model)
        _raise_issues(_approved_issues(output_issues, raw, direction="output"))
    return parsed
