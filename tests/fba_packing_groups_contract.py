"""PackingGroups 完整 wire 契约；保留 SDK 公开 data 展平行为。

inboundPlanId 是必须保留并检查的外层上下文，由采集层另绑定请求目标。
显式空场景只证明包装组容器；synthetic 商品测试不构成真实元素覆盖。
errorDetails 仅按 SDK 的 null/list 语义核对，公开前仍须工具层 fail closed。
"""
from __future__ import annotations

from collections.abc import Iterable
from copy import deepcopy
import json

from pydantic import ValidationError

from lingxingapi.fba import schema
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
from response_contract import ContractError, _schema_error_issues, contract_issues, parsed_value_issues


EMPTY_SCENARIO = "empty-packing-groups"
DATA_FIELDS = ("inboundPlanId", "packingGroupList")


def _check_json(value: object, *, operation: str) -> None:
    try:
        if not _is_json_value(value):
            raise TypeError
        json.dumps(value, allow_nan=False)
    except Exception as exc:
        raise ContractError("difference", [
            f"PackingGroups {operation}不是标准 JSON：{type(exc).__name__}；未显示输入",
        ]) from None


def _approved_issues(
    issues: Iterable[str],
    raw: dict[str, object],
    *,
    direction: str,
    scenario: str | None,
) -> list[str]:
    """只豁免显式场景的精确空包装组数组，绝不豁免空商品或坏类型。"""
    data = raw.get("data")
    empty = (scenario == EMPTY_SCENARIO and type(data) is dict
             and type(data.get("packingGroupList")) is list and data["packingGroupList"] == [])
    path = "$.data.packingGroupList" if direction == "input" else "$.data"
    return [issue for issue in issues if not (
        empty and issue == path + EMPTY_LIST_GAP
        or direction == "output" and type(raw.get("errorDetails")) is list
        and issue == "$.errors: 覆盖不足，模型未声明列表元素结构"
    )]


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
    if "packingGroupList" in data:
        groups = data["packingGroupList"]
        issues += contract_issues(groups, list[schema.PackingGroup], "$.data.packingGroupList")
        if scenario == EMPTY_SCENARIO and not (type(groups) is list and groups == []):
            issues.append("$.data.packingGroupList: 显式空包装组场景必须是空数组")
    return _approved_issues(issues, raw, direction="input", scenario=scenario)


def _parsed_issues(raw: dict[str, object], parsed: object) -> list[str]:
    if type(parsed) is not schema.PackingGroups:
        return ["$: SDK 解析对象类型与 PackingGroups 不一致"]
    expected = {
        "code": raw["code"], "message": raw["message"],
        "errors": [] if raw["errorDetails"] is None else raw["errorDetails"],
        "request_id": raw["requestId"], "response_time": raw["responseTime"],
    }
    issues = [f"$.{name}: SDK 解析值或类型与原始元信息语义不一致"
              for name, value in expected.items() if not _same_json(getattr(parsed, name, None), value)]
    groups = raw["data"]["packingGroupList"]
    for name in ("response_count", "total_count"):
        if type(getattr(parsed, name, None)) is not int or getattr(parsed, name) != len(groups):
            issues.append(f"$.{name}: SDK 派生数量的类型或值与原始包装组数量不一致")
    return issues + _data_value_issues(
        groups, getattr(parsed, "data", None), list[schema.PackingGroup], "$.data.packingGroupList",
    )


def validate_packing_groups_response(
    raw: object,
    model: type[schema.PackingGroups]=schema.PackingGroups,
    *,
    scenario: str | None=None,
) -> schema.PackingGroups:
    """核验完整原文，仅精确模型与显式 empty-packing-groups 场景获准。

    非整数 0 业务码在成功 Schema 前失败；真实 SDK 始终接收完整 deepcopy，
    包括外层上下文、元信息副本、未知字段和缺失状态，不补造 wire 字段。
    """
    if model is not schema.PackingGroups:
        raise ContractError("input_error", ["PackingGroups 专用契约仅允许精确 PackingGroups Schema"])
    if scenario is not None and scenario != EMPTY_SCENARIO:
        raise ContractError("input_error", ["未知 PackingGroups 场景"])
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
        # SDK before-validator 已展平；错误定位仍使用保存的完整 wire 路径。
        schema_issues = [issue.replace("$.data[", "$.data.packingGroupList[", 1)
                         for issue in _schema_error_issues(exc, model)]
        raise ContractError("difference", sorted(set([*issues, *schema_issues]))) from None
    except Exception as exc:
        raise ContractError("difference", [
            *sorted(set(issues)), f"PackingGroups Schema 解析失败：{type(exc).__name__}；未显示输入",
        ]) from None
    _raise_issues(issues)
    _raise_issues(_parsed_issues(raw, parsed))
    for by_alias in (False, True):
        try:
            dumped = parsed.model_dump(mode="json", by_alias=by_alias, warnings="error")
        except Exception as exc:
            raise ContractError("difference", [
                f"PackingGroups JSON 序列化失败：{type(exc).__name__}；未显示输入",
            ]) from None
        _check_json(dumped, operation="序列化结果")
        # serializer 也不能就地改写 parsed，再用改写后的值掩盖 wire 信息丢失。
        _raise_issues(_parsed_issues(raw, parsed))
        output_issues = contract_issues(dumped, model, direction="output")
        structural = _approved_issues(output_issues, raw, direction="output", scenario=scenario)
        if any("覆盖不足" not in issue for issue in structural):
            _raise_issues(structural)
        output_issues += parsed_value_issues(dumped, parsed, direction="output")
        output_issues += _dump_value_issues(dumped, parsed, model)
        _raise_issues(_approved_issues(output_issues, raw, direction="output", scenario=scenario))
    return parsed
