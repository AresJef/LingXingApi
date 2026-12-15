"""Strict nonpublishing wire/output contract for one successful SPU detail."""

from __future__ import annotations

import copy
import json
import re
from functools import lru_cache
from typing import Annotated, get_args, get_origin

from pydantic import BaseModel, TypeAdapter

from lingxingapi.product.schema import SpuProductDetailData
from response_contract import ContractError, contract_issues, field_keys
from support.json_types import JSONObject, JSONValue

_ROOT_KEYS: frozenset[str] = frozenset(
    ("code", "message", "error_details", "request_id", "response_time", "total", "data")
)
_COUNTRY_FIELDS: frozenset[str] = frozenset(
    ("cg_transport_costs", "currency", "clearance_price", "clearance_price_currency",
     "bg_import_hs_code", "bg_tax_rate", "clearance_remark")
)
_EMPTY_INPUT: frozenset[str] = frozenset((
    "$.data.product_duty_uids", "$.data.product_duty_users", "$.data.aux_relation_list",
    "$.data.attachmentFiles", "$.data.logistics.base.special_attr", "$.data.sku_list[*].pic_list",
))
_EMPTY_OUTPUT: frozenset[str] = frozenset((
    "$.data.operator_ids", "$.data.operators", "$.data.auxiliary_materials",
    "$.data.attachments", "$.data.customs_info.base_info.special_attrs", "$.data.items[*].images",
))
_EMPTY_NOTE: str = ": 覆盖不足，空列表无法观察元素结构"


def _filtered(issues: list[str], allowed: frozenset[str]) -> list[str]:
    return [
        issue for issue in issues
        if not (
            issue.endswith(_EMPTY_NOTE)
            and re.sub(r"\[\d+\]", "[*]", issue.removesuffix(_EMPTY_NOTE)) in allowed
        )
    ]


def _country_view(fee: object) -> dict[str, JSONObject]:
    """Independently split country prefixes and require each complete group."""
    if type(fee) is not dict or not fee:
        raise ContractError("difference", ["$.data.logistics.fee: 预期非空地区费用对象"])
    groups: dict[str, JSONObject] = {}
    for key, value in fee.items():
        prefix, delimiter, suffix = key.partition("_") if type(key) is str else ("", "", "")
        if not prefix or not delimiter or suffix not in _COUNTRY_FIELDS:
            raise ContractError("difference", ["$.data.logistics.fee: 地区字段格式不符"])
        groups.setdefault(prefix, {})[suffix] = value
    if any(set(group) != _COUNTRY_FIELDS for group in groups.values()):
        raise ContractError("difference", ["$.data.logistics.fee: 地区费用字段组不完整"])
    return groups


@lru_cache(maxsize=None)
def _leaf_adapter(annotation: object) -> TypeAdapter[object]:
    return TypeAdapter(annotation)


def _verify_values(source: JSONValue, parsed: object, path: str, annotation: object = None) -> None:
    """Compare leaf values after declared conversion, container size/order and every model branch."""
    if isinstance(parsed, BaseModel) and type(source) is dict:
        model = type(parsed)
        for alias, (name, _) in field_keys(model).items():
            if model is SpuProductDetailData and name == "message" and alias == "msg":
                continue  # _ROOT_KEYS requires the observed message key.
            if isinstance(parsed, SpuProductDetailData) and name in {"response_count", "total_count"}:
                continue  # Checked separately against the exact singleton and original total.
            child = model.model_fields[name].rebuild_annotation()
            _verify_values(source[alias], getattr(parsed, name), f"{path}.{alias}", child)
    elif type(source) is list and type(parsed) is list:
        if len(source) != len(parsed):
            raise ContractError("difference", [f"{path}: 列表数量不符"])
        while get_origin(annotation) is Annotated:
            annotation = get_args(annotation)[0]
        child = next(iter(get_args(annotation)), None)
        for i, (wire, model) in enumerate(zip(source, parsed, strict=True)):
            _verify_values(wire, model, f"{path}[{i}]", child)
    elif type(source) is dict and type(parsed) is dict:
        if tuple(source) != tuple(parsed):
            raise ContractError("difference", [f"{path}: 分组键或顺序不符"])
        for key in source:
            _verify_values(source[key], parsed[key], f"{path}.<地区>")
    else:
        expected = _leaf_adapter(annotation).validate_python(source) if annotation is not None else source
        if type(expected) is not type(parsed) or expected != parsed:
            raise ContractError("difference", [f"{path}: 转换值或类型不符"])


def _public_tree(value: object) -> JSONValue:
    if isinstance(value, BaseModel):
        return {name: _public_tree(getattr(value, name)) for name in type(value).model_fields}
    if isinstance(value, dict):
        return {key: _public_tree(child) for key, child in value.items()}
    if isinstance(value, list):
        return [_public_tree(child) for child in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise ContractError("difference", ["SPU 详情公开对象包含非 JSON 值"])


def _same_payload(before: JSONValue, after: JSONValue) -> bool:
    if type(before) is not type(after):
        return False
    if type(before) is dict and type(after) is dict:
        return tuple(before) == tuple(after) and all(_same_payload(before[k], after[k]) for k in before)
    if type(before) is list and type(after) is list:
        return len(before) == len(after) and all(_same_payload(a, b) for a, b in zip(before, after, strict=True))
    return before == after


def validate_spu_product_detail_response(raw: object) -> SpuProductDetailData:
    """Require complete observed wire shape, actual SDK parse and both dump modes.

    Exact observed empty branches remain valid but do not prove nonempty upstream shape.
    Frozen-case sampling geometry is checked separately, not enforced as an SDK invariant.
    """
    if type(raw) is not dict or set(raw) != _ROOT_KEYS:
        raise ContractError("difference", ["SPU 详情外层字段不符"])
    if (
        type(raw["code"]) is not int or raw["code"] != 0 or raw["error_details"] != []
        or type(raw["total"]) is not int or raw["total"] < 0
        or any(type(raw[k]) is not str for k in ("message", "request_id", "response_time"))
        or type(raw["data"]) is not dict or type(raw["data"].get("logistics")) is not dict
    ):
        raise ContractError("difference", ["SPU 详情不是成功单对象响应，或根字段类型不符"])
    data = raw["data"]
    logistics = data["logistics"]
    data_view = {**data, "logistics": {**logistics, "fee": _country_view(logistics.get("fee"))}}
    operators = data.get("product_duty_users")
    if type(operators) is list:
        # Only this historically absent, explicitly defaulted wire key is filled in the comparison view.
        data_view["product_duty_users"] = [
            {**operator, "is_delete": 0}
            if type(operator) is dict and "is_delete" not in operator
            else operator
            for operator in operators
        ]
    view = {**raw, "data": data_view}
    issues = _filtered(contract_issues(view, SpuProductDetailData), _EMPTY_INPUT)
    if issues:
        raise ContractError("difference", issues)
    try:
        parsed = SpuProductDetailData.model_validate(copy.deepcopy(raw))
        _verify_values(view, parsed, "$")
        dumped = parsed.model_dump(warnings="error")
        serialized = json.loads(parsed.model_dump_json(warnings="error"))
    except ContractError:
        raise
    except Exception:
        raise ContractError("difference", ["SPU 详情完整 Schema 校验、值转换或序列化失败；未显示输入值"]) from None
    if (type(parsed.response_count) is not int or parsed.response_count != 1
            or type(parsed.total_count) is not int or parsed.total_count != max(raw["total"], 1)):
        raise ContractError("difference", ["SPU 详情公开计数不符"])
    if not _same_payload(_public_tree(parsed), dumped) or not _same_payload(dumped, serialized):
        raise ContractError("difference", ["SPU 详情 Python/JSON 输出顺序、类型或值不符"])
    issues = _filtered(contract_issues(dumped, SpuProductDetailData, direction="output"), _EMPTY_OUTPUT)
    if issues:
        raise ContractError("difference", issues)
    return parsed
