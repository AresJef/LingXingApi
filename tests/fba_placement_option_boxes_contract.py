"""Complete PlacementOptionBoxes wire and public-output contract.

Scalar validation reuses each existing Pydantic field schema, including its
conversions. Box total and product quantities retain their separate meanings.
Explicit empty/null scenarios prove only the named container. Captured evidence
and synthetic tests establish their own coverage separately. Error details
remain opaque JSON.
"""

from __future__ import annotations

from collections.abc import Iterable
from copy import deepcopy
import datetime
from functools import lru_cache
import json
from typing import get_args, get_origin

from pydantic import BaseModel, TypeAdapter, ValidationError
from pydantic_core import SchemaValidator

from lingxingapi.base.schema import ResponseV2
from lingxingapi.fba import schema
from fba_sta_plan_detail_contract import _is_json_value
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
    load_json_bytes,
    parsed_value_issues,
)

EMPTY_SCENARIO = "empty-placement-option-boxes"
EMPTY_SHIPMENTS_SCENARIO = "empty-shipments"
EMPTY_BOXES_SCENARIO = "empty-boxes"
NULL_BOXES_SCENARIO = "null-boxes"
EMPTY_ITEMS_SCENARIO = "empty-items"
SCENARIOS = {
    EMPTY_SCENARIO: ("options", False),
    EMPTY_SHIPMENTS_SCENARIO: ("shipments", False),
    EMPTY_BOXES_SCENARIO: ("boxes", False),
    NULL_BOXES_SCENARIO: ("boxes", True),
    EMPTY_ITEMS_SCENARIO: ("items", False),
}
DATA_FIELDS = ("inboundPlanId", "placementOptionList")
NULL_BOXES_GAP = ": 覆盖不足，null 装箱列表无法观察箱子结构"


def _check_json(value: object, *, operation: str) -> None:
    try:
        if not _is_json_value(value):
            raise TypeError
        json.dumps(value, allow_nan=False)
    except Exception as exc:
        raise ContractError("difference", [
            f"PlacementOptionBoxes {operation}不是标准 JSON：{type(exc).__name__}；未显示输入",
        ]) from None


def _containers(raw: dict[str, object]) -> list[tuple[str, str, str, object]]:
    """Enumerate every actual wire container and its flattened public location."""
    data = raw.get("data")
    if type(data) is not dict or "placementOptionList" not in data:
        return []
    options = data["placementOptionList"]
    result = [("options", "$.data.placementOptionList", "$.data", options)]
    if type(options) is not list:
        return result
    for option_index, option in enumerate(options):
        if type(option) is not dict or "shipmentInformationList" not in option:
            continue
        wire_path = f"$.data.placementOptionList[{option_index}]"
        public_path = f"$.data[{option_index}]"
        shipments = option["shipmentInformationList"]
        result.append(("shipments", wire_path + ".shipmentInformationList", public_path + ".shipments", shipments))
        if type(shipments) is not list:
            continue
        for shipment_index, shipment in enumerate(shipments):
            if type(shipment) is not dict or "shipmentPackingList" not in shipment:
                continue
            shipment_wire = f"{wire_path}.shipmentInformationList[{shipment_index}]"
            shipment_public = f"{public_path}.shipments[{shipment_index}]"
            boxes = shipment["shipmentPackingList"]
            result.append(("boxes", shipment_wire + ".shipmentPackingList", shipment_public + ".boxes", boxes))
            if type(boxes) is not list:
                continue
            for box_index, box in enumerate(boxes):
                if type(box) is dict and "productList" in box:
                    result.append((
                        "items", f"{shipment_wire}.shipmentPackingList[{box_index}].productList",
                        f"{shipment_public}.boxes[{box_index}].items", box["productList"],
                    ))
    return result


def _matches_scenario(container: tuple[str, str, str, object], scenario: str) -> bool:
    kind, _, _, value = container
    expected, null = SCENARIOS[scenario]
    return kind == expected and (value is None if null else type(value) is list and value == [])


def _approved_issues(
    issues: Iterable[str],
    raw: dict[str, object],
    *,
    direction: str,
    scenario: str | None,
) -> list[str]:
    allowed = set()
    if scenario is not None:
        for container in _containers(raw):
            if _matches_scenario(container, scenario):
                _, wire_path, public_path, value = container
                path = wire_path if direction == "input" else public_path
                gap = NULL_BOXES_GAP if direction == "input" and value is None else EMPTY_LIST_GAP
                allowed.add(path + gap)
    if direction == "output" and type(raw.get("errorDetails")) is list:
        allowed.add("$.errors: 覆盖不足，模型未声明列表元素结构")
    return [issue for issue in issues if issue not in allowed]


def _wire_issues(raw: dict[str, object], scenario: str | None) -> list[str]:
    issues = _object_issues(raw, ROOT_FIELDS, "$", optional=ROOT_COPIES)
    for copy_key, primary in ROOT_COPIES.items():
        if copy_key in raw and primary in raw and not _same_json(raw[copy_key], raw[primary]):
            issues.append(f"$.{copy_key}: 元信息副本与主字段的类型或值不一致")
    if "data" in raw:
        data = raw["data"]
        issues += _object_issues(data, DATA_FIELDS, "$.data")
        if type(data) is dict:
            if "inboundPlanId" in data:
                try:
                    TypeAdapter(str).validate_python(data["inboundPlanId"])
                except ValidationError:
                    issues.append("$.data.inboundPlanId: 上下文标识的字符串 Schema 验证失败")
            if "placementOptionList" in data:
                issues += contract_issues(
                    data["placementOptionList"], list[schema.PlacementOptionWithBoxes],
                    "$.data.placementOptionList",
                )
    # The existing boxes validator accepts null as []; retain that conversion
    # while reporting the exact unobserved container unless explicitly named.
    for kind, path, _, value in _containers(raw):
        if kind == "boxes" and value is None:
            wrong_container = path + ": JSON 类型应为 array，实际 NoneType"
            issues = [path + NULL_BOXES_GAP if issue == wrong_container else issue for issue in issues]
    if scenario is not None and not any(_matches_scenario(container, scenario) for container in _containers(raw)):
        issues.append("$.data.placementOptionList: 显式场景未包含指定的精确空容器或 null 装箱列表")
    return _approved_issues(issues, raw, direction="input", scenario=scenario)


@lru_cache(maxsize=None)
def _scalar_validator(model: type[BaseModel], name: str) -> SchemaValidator:
    """Use the full field core schema, preserving validators and constraints."""
    node = model.__pydantic_core_schema__
    while node["type"] != "model-fields":
        node = node["schema"]
    return SchemaValidator(node["fields"][name]["schema"])


def _value_issues(
    wire: object,
    parsed: object,
    annotation: object,
    path: str,
    *,
    scalar_validator: SchemaValidator | None=None,
) -> list[str]:
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        if type(parsed) is not annotation:
            return [f"{path}: SDK 解析对象类型与模型声明不一致"]
        issues = []
        for key, (name, child) in field_keys(annotation).items():
            value = wire[key]
            if annotation is schema.PlacementOptionShipmentBoxes and name == "boxes" and value is None:
                value = []  # Existing _validate_boxes semantics, comparison only.
            issues += _value_issues(
                value, getattr(parsed, name, None), child, f"{path}.{key}",
                scalar_validator=_scalar_validator(annotation, name) if get_origin(child) is not list else None,
            )
        return issues
    if get_origin(annotation) is list:
        if type(parsed) is not list:
            return [f"{path}: SDK 解析数组类型与模型声明不一致"]
        if len(wire) != len(parsed):
            return [f"{path}: SDK 解析改变元素数量"]
        return [
            issue for index, (before, after) in enumerate(zip(wire, parsed, strict=True))
            for issue in _value_issues(before, after, get_args(annotation)[0], f"{path}[{index}]")
        ]
    expected = scalar_validator.validate_python(deepcopy(wire))
    return [] if _same_json(expected, parsed) else [f"{path}: SDK 解析类型或值与现有字段 Schema 语义不一致"]


def _metadata_reference(
    raw: dict[str, object],
    parsed: schema.PlacementOptionBoxes,
    started: datetime.datetime | None,
    finished: datetime.datetime | None,
) -> ResponseV2:
    """Freeze base adjustments once; bound generated timestamps to SDK parsing."""
    metadata = ResponseV2.model_validate(deepcopy({key: raw[key] for key in ROOT_FIELDS if key != "data"}))
    if raw["responseTime"] is None:
        actual = getattr(parsed, "response_time", None)
        try:
            generated = datetime.datetime.strptime(actual, "%Y-%m-%d %H:%M:%S")
            valid = (
                type(actual) is str
                and generated.strftime("%Y-%m-%d %H:%M:%S") == actual
                and started.replace(microsecond=0) <= generated <= finished.replace(microsecond=0)
            )
        except (TypeError, ValueError):
            valid = False
        if not valid:
            raise ContractError("difference", ["$.response_time: SDK 生成时间的类型、格式或解析时窗不一致"])
        metadata.response_time = actual
    return metadata


def _parsed_issues(
    raw: dict[str, object],
    parsed: schema.PlacementOptionBoxes,
    metadata: ResponseV2,
) -> list[str]:
    if type(parsed) is not schema.PlacementOptionBoxes:
        return ["$: SDK 解析对象类型与 PlacementOptionBoxes 不一致"]
    issues = [
        f"$.{name}: SDK 解析元信息类型或值与现有 Schema 语义不一致"
        for name in ("code", "message", "errors", "request_id", "response_time")
        if not _same_json(getattr(parsed, name, None), getattr(metadata, name))
    ]
    options = raw["data"]["placementOptionList"]
    for name in ("response_count", "total_count"):
        if type(getattr(parsed, name, None)) is not int or getattr(parsed, name) != len(options):
            issues.append(f"$.{name}: SDK 派生数量类型或值与原始分仓方案数量不一致")
    return issues + _value_issues(
        options, getattr(parsed, "data", None), list[schema.PlacementOptionWithBoxes],
        "$.data.placementOptionList",
    )


def _check_dump(
    raw: dict[str, object],
    parsed: schema.PlacementOptionBoxes,
    dumped: dict[str, object],
    scenario: str | None,
    metadata: ResponseV2,
) -> None:
    _check_json(dumped, operation="序列化结果")
    _raise_issues(_parsed_issues(raw, parsed, metadata))
    structural = _approved_issues(
        contract_issues(dumped, schema.PlacementOptionBoxes, direction="output"),
        raw, direction="output", scenario=scenario,
    )
    if any("覆盖不足" not in issue for issue in structural):
        _raise_issues(structural)
    issues = [
        *structural,
        *parsed_value_issues(dumped, parsed, direction="output"),
        *_dump_value_issues(dumped, parsed, schema.PlacementOptionBoxes),
    ]
    _raise_issues(_approved_issues(issues, raw, direction="output", scenario=scenario))


def validate_placement_option_boxes_response(
    raw: object, model: type[schema.PlacementOptionBoxes]=schema.PlacementOptionBoxes, *, scenario: str | None=None
) -> schema.PlacementOptionBoxes:
    """Validate full wire, every selected model record, and all public dumps.

    The SDK receives an unchanged complete deepcopy, including metadata copies,
    context, unknown fields and missing-field state. No scalar prevalidation
    narrows the existing Pydantic conversions or introduces unit constraints.
    """
    if model is not schema.PlacementOptionBoxes:
        raise ContractError("input_error", ["PlacementOptionBoxes 专用契约仅允许精确 PlacementOptionBoxes Schema"])
    if scenario is not None and scenario not in SCENARIOS:
        raise ContractError("input_error", ["未知 PlacementOptionBoxes 场景"])
    if type(raw) is not dict:
        raise ContractError("difference", ["$: JSON 类型应为 object"])
    if "code" not in raw:
        raise ContractError("difference", ["$.code: 模型字段在样本中缺失"])
    if type(raw["code"]) is not int or raw["code"] != 0:
        raise ContractError("difference", ["$.code: 不是整数 0 的成功业务响应"])
    _check_json(raw, operation="原文")
    issues = _wire_issues(raw, scenario)
    started = datetime.datetime.now() if raw.get("responseTime") is None else None
    try:
        parsed = model.model_validate(deepcopy(raw))
        finished = datetime.datetime.now() if started is not None else None
    except ValidationError as exc:
        schema_issues = [
            issue.replace("$.data[", "$.data.placementOptionList[", 1)
            for issue in _schema_error_issues(exc, model)
        ]
        raise ContractError("difference", sorted(set([*issues, *schema_issues]))) from None
    except Exception as exc:
        raise ContractError("difference", [
            *sorted(set(issues)),
            f"PlacementOptionBoxes Schema 解析失败：{type(exc).__name__}；未显示输入",
        ]) from None
    _raise_issues(issues)
    metadata = _metadata_reference(raw, parsed, started, finished)
    _raise_issues(_parsed_issues(raw, parsed, metadata))
    for by_alias in (False, True):
        for mode in ("python", "json"):
            try:
                dumped = parsed.model_dump(mode=mode, by_alias=by_alias, warnings="error")
            except Exception as exc:
                raise ContractError("difference", [
                    f"PlacementOptionBoxes {mode} 序列化失败：{type(exc).__name__}；未显示输入",
                ]) from None
            _check_dump(raw, parsed, dumped, scenario, metadata)
        try:
            text = parsed.model_dump_json(by_alias=by_alias, warnings="error")
            if type(text) is not str:
                raise TypeError
            dumped = load_json_bytes(text.encode("utf-8"))
        except Exception as exc:
            raise ContractError("difference", [
                f"PlacementOptionBoxes JSON 文本序列化失败：{type(exc).__name__}；未显示输入",
            ]) from None
        _check_dump(raw, parsed, dumped, scenario, metadata)
    return parsed
