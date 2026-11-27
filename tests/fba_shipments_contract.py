"""Shipments 完整原始包装契约；仅商品准确路径的 zid 获准忽略。"""
from __future__ import annotations

from collections.abc import Iterable
from copy import deepcopy
import json
import re

from pydantic import ValidationError
from lingxingapi.fba import schema
from response_contract import ContractError, _schema_error_issues, contract_issues, parsed_value_issues
from fba_sta_plans_contract import _dump_value_issues, _object_issues, _raise_issues, _same_json

ROOT_FIELDS = ("code", "message", "error_details", "request_id", "response_time", "data", "total")
IGNORED_WIRE_PATHS = (("data", "list", "*", "item_list", "*", "zid"),)
CONTRACT_NOTICE = "仅 fba.Shipments 的 data.list.*.item_list.*.zid 按用户决定忽略建模；原文和脱敏 fixture 完整保留该键。"
EMPTY_GAP = ": 覆盖不足，空列表无法观察元素结构"
EMPTY_NESTED = re.compile(
    r"^\$\.data(?:\.list)?\[\d+\]\.(?:tracking_number_list|tracking_numbers|"
    r"(?:item_list|items)(?:\[\d+\]\.(?:shipment_plan_list|shipment_plan_numbers))?)"
    + re.escape(EMPTY_GAP) + "$"
)


def _approved(issues: Iterable[str], scenario: str | None) -> list[str]:
    return [issue for issue in issues if not EMPTY_NESTED.fullmatch(issue)
            and not (scenario == "empty_expected" and issue in {
                "$.data.list" + EMPTY_GAP, "$.data" + EMPTY_GAP})]


def _row_view(row: object) -> object:
    """仅检查副本移除已批准的准确叶键；既有地址缺键默认显式复核。"""
    view = deepcopy(row)
    if type(view) is not dict:
        return view
    items = view.get("item_list")
    if type(items) is list:
        for item in items:
            if type(item) is dict:
                item.pop("zid", None)
    for name in ("ship_from_address", "ship_to_address"):
        address = view.get(name)
        if type(address) is dict:
            for key in ("doorplate", "phone"):
                address.setdefault(key, "")
    return view


def validate_shipments_response(
    raw: object,
    model: type[schema.Shipments]=schema.Shipments,
    *,
    scenario: str | None=None,
) -> schema.Shipments:
    """真实 SDK 接收完整原文；检查视图不用于保存或改写响应。"""
    if model is not schema.Shipments or scenario not in (None, "empty_expected"):
        raise ContractError("input_error", ["Shipments 专用模型或场景不符"])
    issues = _object_issues(raw, ROOT_FIELDS, "$")
    if type(raw) is not dict:
        _raise_issues(issues)
    if type(raw.get("code")) is not int or raw["code"] != 0:
        issues.append("$.code: 不是整数0的成功业务响应")
    page = raw.get("data")
    issues += _object_issues(page, ("list",), "$.data")
    if type(raw.get("total")) is not int or raw["total"] < 0:
        issues.append("$.total: 分页总数须为非负整数")
    rows = page.get("list") if type(page) is dict else None
    view = [_row_view(row) for row in rows] if type(rows) is list else rows
    issues += contract_issues(view, list[schema.Shipment], "$.data.list")
    if scenario == "empty_expected" and rows != []:
        issues.append("$.data.list: 空结果场景必须为空数组")
    try:
        parsed = model.model_validate(deepcopy(raw))
    except ValidationError as exc:
        _raise_issues([*issues, *_schema_error_issues(exc, model)])
    except Exception as exc:
        raise ContractError("difference", [*issues, f"Shipments解析失败：{type(exc).__name__}；未显示输入"]) from None
    _raise_issues(_approved(issues, scenario))
    for key, public in (("code", "code"), ("message", "message"), ("error_details", "errors"),
                        ("request_id", "request_id"), ("response_time", "response_time")):
        if not _same_json(raw[key], getattr(parsed, public)):
            issues.append(f"$.{key}: 元信息类型或值改变")
    if raw["error_details"] != []:
        issues.append("$.error_details: 非空成功错误明细尚无覆盖或公开策略")
    if parsed.response_count != len(rows) or type(parsed.response_count) is not int:
        issues.append("$.response_count: 与全部原始记录数量不符")
    if parsed.total_count != max(raw["total"], len(rows)) or type(parsed.total_count) is not int:
        issues.append("$.total: SDK总数计算与原始总数不符")
    issues += parsed_value_issues(view, parsed.data, "$.data.list", annotation=list[schema.Shipment])
    _raise_issues(_approved(issues, scenario))
    for by_alias in (False, True):
        try:
            dumped = parsed.model_dump(mode="json", by_alias=by_alias, warnings="error")
            json.dumps(dumped, allow_nan=False)
        except Exception as exc:
            raise ContractError("difference", [f"Shipments序列化失败：{type(exc).__name__}；未显示输入"]) from None
        output_issues = contract_issues(dumped, model, direction="output")
        output_issues += parsed_value_issues(dumped, parsed, direction="output")
        output_issues += _dump_value_issues(dumped, parsed, model)
        _raise_issues(_approved(output_issues, scenario))
    return parsed
