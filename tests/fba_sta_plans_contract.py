"""StaPlans 原始包装契约；不改变 SDK、原文或其他接口的核验规则。

空 nested 列表只证明数组结构，整组采集另负责非空货件/商品覆盖。
errorDetails 沿用 SDK 的 null/list 语义，不宣称未建模错误元素有真实覆盖。
"""
from __future__ import annotations

from collections.abc import Collection
from collections.abc import Iterable
from copy import deepcopy
import json
import re
import types
from typing import Union, get_args, get_origin

from pydantic import BaseModel, ValidationError

from lingxingapi.fba import schema
from response_contract import (
    ContractError,
    _schema_error_issues,
    contract_issues,
    field_keys,
    parsed_value_issues,
)


ROOT_FIELDS = ("code", "message", "errorDetails", "requestId", "responseTime", "data")
ROOT_COPIES = {"request_id": "requestId", "response_time": "responseTime"}
PAGE_FIELDS = (
    "records", "total", "size", "current", "pages", "orders", "optimizeCountSql",
    "searchCount", "countId", "maxLimit",
)
EMPTY_LIST_GAP = ": 覆盖不足，空列表无法观察元素结构"
MISSING_SHIPMENT_STATUS = re.compile(
    r"^\$\.data\.records\[\d+\]\.shipmentList\[\d+\]\.status: 模型字段在样本中缺失$"
)
EMPTY_INPUT_NESTED = re.compile(
    r"^\$\.data\.records\[\d+\]\.(shipmentList|inboundPlanItemList)" + re.escape(EMPTY_LIST_GAP) + r"$"
)
EMPTY_OUTPUT_NESTED = re.compile(
    r"^\$\.data\[\d+\]\.(shipments|items)" + re.escape(EMPTY_LIST_GAP) + r"$"
)


def _object_issues(
    value: object,
    required: Collection[str],
    path: str,
    *,
    optional: Collection[str]=(),
) -> list[str]:
    if type(value) is not dict:
        return [f"{path}: JSON 类型应为 object"]
    issues = [f"{path}.{key}: 模型字段在样本中缺失" for key in required if key not in value]
    # 未知键也可能含私有内容；诊断只使用序号和已声明字段路径。
    extras = value.keys() - set(required) - set(optional)
    return issues + [f"{path}.<未知字段{index + 1}>: 响应多字段" for index in range(len(extras))]


def _approved_issues(issues: Iterable[str], *, direction: str, scenario: str | None) -> list[str]:
    result = []
    for issue in issues:
        if direction == "input" and (MISSING_SHIPMENT_STATUS.fullmatch(issue) or EMPTY_INPUT_NESTED.fullmatch(issue)):
            continue
        if direction == "output" and EMPTY_OUTPUT_NESTED.fullmatch(issue):
            continue
        if scenario == "empty_expected" and issue == ("$.data.records" if direction == "input" else "$.data") + EMPTY_LIST_GAP:
            continue
        # SDK 未声明错误列表的元素类型；本接口只核对 list 与实际值保持。
        if direction == "output" and issue == "$.errors: 覆盖不足，模型未声明列表元素结构":
            continue
        result.append(issue)
    return result


def _wire_issues(raw: dict[str, object], scenario: str | None) -> list[str]:
    issues = _object_issues(raw, ROOT_FIELDS, "$", optional=ROOT_COPIES)
    if type(raw) is not dict:
        return issues
    if "code" in raw and (type(raw["code"]) is not int or raw["code"] != 0):
        issues.append("$.code: 不是整数 0 的成功业务响应")
    for key in ("message", "requestId", "responseTime", "response_time"):
        if key in raw and type(raw[key]) is not str:
            issues.append(f"$.{key}: JSON 类型应为 string")
    if "errorDetails" in raw and raw["errorDetails"] is not None and type(raw["errorDetails"]) is not list:
        issues.append("$.errorDetails: JSON 类型应为 null 或 array")
    for copy_key, primary in ROOT_COPIES.items():
        if copy_key == "response_time":
            continue
        if copy_key in raw and primary in raw and (
            type(raw[copy_key]) is not type(raw[primary]) or raw[copy_key] != raw[primary]
        ):
            issues.append(f"$.{copy_key}: 元信息副本与主字段的类型或值不一致")
    if "data" not in raw:
        return issues
    page = raw["data"]
    issues += _object_issues(page, PAGE_FIELDS, "$.data")
    if type(page) is not dict:
        return issues
    for key in ("total", "size", "current", "pages"):
        if key not in page:
            continue
        if type(page[key]) is not int:
            issues.append(f"$.data.{key}: JSON 类型应为 integer，不能使用 bool 或转换值")
        elif key in {"size", "current"} and page[key] < 0:
            issues.append(f"$.data.{key}: 数量应大于或等于 0")
    if "orders" in page:
        if type(page["orders"]) is not list:
            issues.append("$.data.orders: JSON 类型应为 array")
        elif page["orders"]:
            issues.append("$.data.orders: 覆盖不足，非空排序元素尚未确认")
    for key in ("optimizeCountSql", "searchCount"):
        if key in page and page[key] is not True:
            issues.append(f"$.data.{key}: 仅确认精确 true 控制值")
    for key in ("countId", "maxLimit"):
        if key in page and page[key] is not None:
            issues.append(f"$.data.{key}: 仅确认精确 null 控制值")
    if "records" in page:
        records = page["records"]
        issues += contract_issues(records, list[schema.StaPlan], "$.data.records")
        if scenario == "empty_expected" and not (type(records) is list and records == []):
            issues.append("$.data.records: 显式空结果场景必须是空数组")
    return _approved_issues(issues, direction="input", scenario=scenario)


def _same_json(left: object, right: object) -> bool:
    """比较类型、元素重复次数和顺序；bool 不与数值混同。"""
    if type(left) is not type(right):
        return False
    if type(left) is list:
        return len(left) == len(right) and all(_same_json(a, b) for a, b in zip(left, right, strict=True))
    if type(left) is dict:
        return left.keys() == right.keys() and all(_same_json(left[key], right[key]) for key in left)
    return left == right


def _parsed_issues(raw: dict[str, object], parsed: schema.StaPlans) -> list[str]:
    """独立于 SDK 的根 after 计数和缺失状态默认值检查。"""
    page, issues = raw["data"], []
    expected = {
        "code": raw["code"], "message": raw["message"],
        "errors": [] if raw["errorDetails"] is None else raw["errorDetails"],
        "request_id": raw["requestId"], "response_time": raw["responseTime"],
    }
    for name, value in expected.items():
        if not _same_json(getattr(parsed, name), value):
            issues.append(f"$.{name}: SDK 解析值或类型与原始元信息语义不一致")
    if type(parsed.total_count) is not int or parsed.total_count != page["total"]:
        issues.append("$.data.total: SDK 总数量类型或值与原始分页总数不一致")
    if type(parsed.response_count) is not int or parsed.response_count != len(page["records"]):
        issues.append("$.response_count: SDK 派生数量与原始 records 长度不一致")
    if len(parsed.data) != len(page["records"]):
        return [*issues, "$.data.records: SDK 解析改变记录数量"]
    for index, (before, after) in enumerate(zip(page["records"], parsed.data, strict=True)):
        path = f"$.data.records[{index}]"
        issues += parsed_value_issues(before, after, path)
        if len(before["shipmentList"]) != len(after.shipments):
            issues.append(f"{path}.shipmentList: SDK 解析改变货件数量")
            continue
        for ship_index, (wire, shipment) in enumerate(zip(before["shipmentList"], after.shipments, strict=True)):
            if "status" not in wire and (type(shipment.shipment_status) is not str or shipment.shipment_status != ""):
                issues.append(f"{path}.shipmentList[{ship_index}].status: 已确认缺失字段的 SDK 默认结果应为空字符串")
    return issues


def _dump_value_issues(dumped: object, parsed: object, annotation: object, path: str="$") -> list[str]:
    """核对实际 JSON dump 的标量类型和值，不把公开输出伪装成展平前输入。"""
    if isinstance(parsed, BaseModel):
        if type(dumped) is not dict:
            return []  # contract_issues 提供结构诊断。
        return [issue for key, (name, child) in field_keys(type(parsed), "output").items() if key in dumped
                for issue in _dump_value_issues(dumped[key], getattr(parsed, name), child, f"{path}.{key}")]
    if type(parsed) is list:
        if type(dumped) is not list:
            return []
        if len(dumped) != len(parsed):
            return [f"{path}: 序列化改变列表数量"]
        if get_origin(annotation) in (Union, types.UnionType):
            annotation = next((arg for arg in get_args(annotation) if arg is list or get_origin(arg) is list), None)
        children = get_args(annotation)
        if children:
            return [issue for index, (before, after) in enumerate(zip(dumped, parsed, strict=True))
                    for issue in _dump_value_issues(before, after, children[0], f"{path}[{index}]")]
        return [] if _same_json(dumped, parsed) else [f"{path}: 序列化列表类型或值与解析结果不一致"]
    scalar = next((kind for kind in (bool, str, int, float)
                   if isinstance(annotation, type) and issubclass(annotation, kind)), None)
    if scalar is not None and (type(parsed) is not scalar or type(dumped) is not scalar):
        return [f"{path}: 序列化标量类型与模型声明不一致"]
    return [] if _same_json(dumped, parsed) else [f"{path}: 序列化类型或值与解析结果不一致"]


def _raise_issues(issues: Iterable[str]) -> None:
    if issues:
        unique = sorted(set(issues))
        raise ContractError("coverage" if all("覆盖不足" in issue for issue in unique) else "difference", unique)


def validate_sta_plans_response(
    raw: object,
    model: type[schema.StaPlans]=schema.StaPlans,
    *,
    scenario: str | None=None,
) -> schema.StaPlans:
    """核验完整 StaPlans wire；只在 empty_expected 场景豁免根 records 空覆盖。

    时间字段须为字符串，SDK 采用 responseTime；request_id 副本仍须同型同值。
    包装控制值只允许本轮确认的精确值。
    真实 SDK 始终接收完整原文的 deepcopy，包括两份元信息及全部分页字段。
    """
    if model is not schema.StaPlans:
        raise ContractError("input_error", ["StaPlans 专用契约仅允许精确 StaPlans Schema"])
    if scenario is not None and scenario != "empty_expected":
        raise ContractError("input_error", ["未知 StaPlans 场景"])
    issues = _wire_issues(raw, scenario)
    try:
        parsed = model.model_validate(deepcopy(raw))
    except ValidationError as exc:
        # FlattenDataRecords 的错误路径已展平；诊断还原为原始 records 路径。
        schema_issues = [issue.replace("$.data[", "$.data.records[", 1) for issue in _schema_error_issues(exc, model)]
        raise ContractError("difference", sorted(set([*issues, *schema_issues]))) from None
    except Exception as exc:
        raise ContractError("difference", [*sorted(set(issues)), f"StaPlans Schema 解析失败：{type(exc).__name__}；未显示输入"]) from None
    _raise_issues(issues)
    _raise_issues(_approved_issues(_parsed_issues(raw, parsed), direction="input", scenario=scenario))
    for by_alias in (False, True):
        try:
            dumped = parsed.model_dump(mode="json", by_alias=by_alias, warnings="error")
            json.dumps(dumped, allow_nan=False)
        except Exception as exc:
            raise ContractError("difference", [f"StaPlans JSON 序列化失败：{type(exc).__name__}；未显示输入"]) from None
        output_issues = contract_issues(dumped, model, direction="output")
        output_issues += parsed_value_issues(dumped, parsed, direction="output")
        output_issues += _dump_value_issues(dumped, parsed, model)
        _raise_issues(_approved_issues(output_issues, direction="output", scenario=scenario))
    return parsed
