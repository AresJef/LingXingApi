"""PackingGroupBoxes 完整 wire 契约；保留 SDK 的公开 data 展平行为。

空场景只证明指定容器，不代表真实空响应或非空商品已获得覆盖。
localBoxId 的整数数字字符串按 SDK 转 int，JSON 数字尺寸按 SDK 转 float；
其余标量保持原始类型，StrOrNone2Blank 仍按已有语义将 null 转为空串。
errorDetails 仅作 opaque JSON 无损比较，公开前由工具层 fail closed。
"""

from __future__ import annotations

from collections.abc import Iterable
from copy import deepcopy
import json
import re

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
from response_contract import (
    ContractError,
    _schema_error_issues,
    contract_issues,
    parsed_value_issues,
)

EMPTY_SCENARIO = "empty-packing-group-boxes"
EMPTY_BOXES_SCENARIO = "empty-boxes"
DATA_FIELDS = ("inboundPlanId", "packingGroupList")
MEASUREMENTS = ("weight", "length", "width", "height")
INTEGER_STRING = re.compile(r"[+-]?[0-9]+")


def _check_json(value: object, *, operation: str) -> None:
    try:
        if not _is_json_value(value):
            raise TypeError
        json.dumps(value, allow_nan=False)
    except Exception as exc:
        raise ContractError(
            "difference",
            [
                f"PackingGroupBoxes {operation}不是标准 JSON：{type(exc).__name__}；未显示输入",
            ],
        ) from None


def _empty_box_indices(groups: list[dict[str, object]]) -> set[tuple[int, int]]:
    return [
        index
        for index, group in enumerate(groups)
        if type(group) is dict
        and type(group.get("shipmentPackingList")) is list
        and group["shipmentPackingList"] == []
    ]


def _approved_issues(
    issues: Iterable[str],
    raw: dict[str, object],
    *,
    direction: str,
    scenario: str | None,
) -> list[str]:
    """仅豁免显式场景里精确空容器的元素覆盖，不豁免空商品或错误字段。"""
    data = raw.get("data")
    groups = data.get("packingGroupList") if type(data) is dict else None
    allowed = set()
    if type(groups) is list:
        if scenario == EMPTY_SCENARIO and groups == []:
            allowed.add(
                ("$.data.packingGroupList" if direction == "input" else "$.data")
                + EMPTY_LIST_GAP
            )
        if scenario == EMPTY_BOXES_SCENARIO:
            for index in _empty_box_indices(groups):
                path = (
                    f"$.data.packingGroupList[{index}].shipmentPackingList"
                    if direction == "input"
                    else f"$.data[{index}].boxes"
                )
                allowed.add(path + EMPTY_LIST_GAP)
    if direction == "output" and type(raw.get("errorDetails")) is list:
        allowed.add("$.errors: 覆盖不足，模型未声明列表元素结构")
    return [issue for issue in issues if issue not in allowed]


def _wire_issues(raw: dict[str, object], scenario: str | None) -> list[str]:
    issues = _object_issues(raw, ROOT_FIELDS, "$", optional=ROOT_COPIES)
    for key in ("message", "requestId", "responseTime"):
        if key in raw and type(raw[key]) is not str:
            issues.append(f"$.{key}: JSON 类型应为 string")
    if (
        "errorDetails" in raw
        and raw["errorDetails"] is not None
        and type(raw["errorDetails"]) is not list
    ):
        issues.append("$.errorDetails: JSON 类型应为 null 或 array")
    for copy_key, primary in ROOT_COPIES.items():
        if (
            copy_key in raw
            and primary in raw
            and not _same_json(raw[copy_key], raw[primary])
        ):
            issues.append(f"$.{copy_key}: 元信息副本与主字段的类型或值不一致")
    if "data" not in raw:
        return issues
    data = raw["data"]
    issues += _object_issues(data, DATA_FIELDS, "$.data")
    if type(data) is not dict:
        return issues
    if "inboundPlanId" in data and type(data["inboundPlanId"]) is not str:
        issues.append("$.data.inboundPlanId: JSON 类型应为 string")
    if "packingGroupList" not in data:
        return issues
    groups = data["packingGroupList"]
    issues += contract_issues(
        groups, list[schema.PackingGroupWithBoxes], "$.data.packingGroupList"
    )
    if scenario == EMPTY_SCENARIO and not (type(groups) is list and groups == []):
        issues.append("$.data.packingGroupList: 显式空包装组场景必须是空数组")
    if scenario == EMPTY_BOXES_SCENARIO and not (
        type(groups) is list and _empty_box_indices(groups)
    ):
        issues.append(
            "$.data.packingGroupList: 显式空箱子场景必须存在包装组的空 shipmentPackingList 数组"
        )
    if type(groups) is list:
        for group_index, group in enumerate(groups):
            boxes = group.get("shipmentPackingList") if type(group) is dict else None
            if type(boxes) is not list:
                continue
            for box_index, box in enumerate(boxes):
                if type(box) is not dict:
                    continue
                path = f"$.data.packingGroupList[{group_index}].shipmentPackingList[{box_index}]"
                if "localBoxId" in box:
                    value = box["localBoxId"]
                    if not (
                        type(value) is int
                        or type(value) is str
                        and INTEGER_STRING.fullmatch(value)
                    ):
                        issues.append(
                            f"{path}.localBoxId: JSON 类型应为 integer 或整数数字字符串"
                        )
                for key in MEASUREMENTS:
                    if key in box and type(box[key]) not in (int, float):
                        issues.append(
                            f"{path}.{key}: JSON 类型应为 number，不能使用 bool 或字符串"
                        )
    return _approved_issues(issues, raw, direction="input", scenario=scenario)


def _expected_groups(groups: list[dict[str, object]]) -> list[dict[str, object]]:
    """只在独立比较视图中表达已确认转换，SDK 始终收到完整原文 deepcopy。"""
    expected = deepcopy(groups)
    for group in expected:
        for box in group["shipmentPackingList"]:
            box["localBoxId"] = int(box["localBoxId"])
            for key in MEASUREMENTS:
                box[key] = float(box[key])
    return expected


def _parsed_issues(raw: dict[str, object], parsed: schema.PackingGroupBoxes) -> list[str]:
    if type(parsed) is not schema.PackingGroupBoxes:
        return ["$: SDK 解析对象类型与 PackingGroupBoxes 不一致"]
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
    groups = raw["data"]["packingGroupList"]
    for name in ("response_count", "total_count"):
        if type(getattr(parsed, name, None)) is not int or getattr(parsed, name) != len(
            groups
        ):
            issues.append(f"$.{name}: SDK 派生数量的类型或值与原始包装组数量不一致")
    return issues + _data_value_issues(
        _expected_groups(groups),
        getattr(parsed, "data", None),
        list[schema.PackingGroupWithBoxes],
        "$.data.packingGroupList",
    )


def validate_packing_group_boxes_response(
    raw: object, model: type[schema.PackingGroupBoxes]=schema.PackingGroupBoxes, *, scenario: str | None=None
) -> schema.PackingGroupBoxes:
    """核验完整 wire；只接受精确模型及指定空容器场景。

    非整数 0 业务码在成功 Schema 前失败；完整 deepcopy 保留外层上下文、
    元信息副本、未知字段与原始缺失状态，绝不补造或转换 SDK 的输入。
    """
    if model is not schema.PackingGroupBoxes:
        raise ContractError(
            "input_error",
            ["PackingGroupBoxes 专用契约仅允许精确 PackingGroupBoxes Schema"],
        )
    if scenario is not None and scenario not in (EMPTY_SCENARIO, EMPTY_BOXES_SCENARIO):
        raise ContractError("input_error", ["未知 PackingGroupBoxes 场景"])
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
            issue.replace("$.data[", "$.data.packingGroupList[", 1)
            for issue in _schema_error_issues(exc, model)
        ]
        raise ContractError(
            "difference", sorted(set([*issues, *schema_issues]))
        ) from None
    except Exception as exc:
        raise ContractError(
            "difference",
            [
                *sorted(set(issues)),
                f"PackingGroupBoxes Schema 解析失败：{type(exc).__name__}；未显示输入",
            ],
        ) from None
    _raise_issues(issues)
    _raise_issues(_parsed_issues(raw, parsed))
    for by_alias in (False, True):
        try:
            dumped = parsed.model_dump(mode="json", by_alias=by_alias, warnings="error")
        except Exception as exc:
            raise ContractError(
                "difference",
                [
                    f"PackingGroupBoxes JSON 序列化失败：{type(exc).__name__}；未显示输入",
                ],
            ) from None
        _check_json(dumped, operation="序列化结果")
        _raise_issues(_parsed_issues(raw, parsed))
        output_issues = contract_issues(dumped, model, direction="output")
        structural = _approved_issues(
            output_issues, raw, direction="output", scenario=scenario
        )
        if any("覆盖不足" not in issue for issue in structural):
            _raise_issues(structural)
        output_issues += parsed_value_issues(dumped, parsed, direction="output")
        output_issues += _dump_value_issues(dumped, parsed, model)
        _raise_issues(
            _approved_issues(output_issues, raw, direction="output", scenario=scenario)
        )
    return parsed
