"""ShipmentSettlements complete wire/page/record and public-output contract."""

from __future__ import annotations
from typing import NoReturn
from copy import deepcopy
import datetime
import json
from pydantic import TypeAdapter, ValidationError
from lingxingapi.finance.schema import ShipmentSettlement, ShipmentSettlements
from response_contract import ContractError, _validation_input, contract_issues

ENDPOINT = "finance.ShipmentSettlements"
PAGE_KEYS = frozenset(
    {
        "records",
        "total",
        "size",
        "current",
        "pages",
        "orders",
        "optimizeCountSql",
        "hitCount",
        "searchCount",
        "countId",
        "maxLimit",
    }
)
WIRE_FIELDS = {
    field.validation_alias or name: name
    for name, field in ShipmentSettlement.model_fields.items()
}
ADAPTERS = {
    name: TypeAdapter(field.rebuild_annotation())
    for name, field in ShipmentSettlement.model_fields.items()
}


def fail(text: str) -> NoReturn:
    raise ContractError("difference", [text])


def same(a: object, b: object) -> bool:
    return json.dumps(
        a, sort_keys=True, ensure_ascii=False, allow_nan=False
    ) == json.dumps(b, sort_keys=True, ensure_ascii=False, allow_nan=False)


def validate_shipment_settlements_output(raw: object) -> ShipmentSettlements:
    issues = contract_issues(raw, ShipmentSettlements, direction="output")
    if (
        type(raw) is dict
        and type(raw.get("code")) is int
        and raw["code"] == 1
        and raw.get("errors") == []
    ):
        issues = [
            x for x in issues if x != "$.errors: 覆盖不足，空列表无法观察元素结构"
        ]
    if type(raw) is dict and raw.get("data") == []:
        issues = [x for x in issues if x != "$.data: 覆盖不足，空列表无法观察元素结构"]
    if issues:
        raise ContractError("difference", issues)
    try:
        view = _validation_input(deepcopy(raw), ShipmentSettlements)
        view["data"] = {"records": view["data"], "total": raw["total_count"]}
        parsed = ShipmentSettlements.model_validate(view)
    except Exception as e:
        fail("ShipmentSettlements公开输出无法还原：" + type(e).__name__)
    if not same(parsed.model_dump(), raw):
        fail("ShipmentSettlements公开字段、类型或数量不符")
    return parsed


def validate_shipment_settlements_response(
    raw: object, model: type[ShipmentSettlements]=ShipmentSettlements, *, direction: str="input"
) -> ShipmentSettlements:
    if model is not ShipmentSettlements:
        raise ContractError("input_error", ["ShipmentSettlements登记Schema不符"])
    if direction == "output":
        return validate_shipment_settlements_output(raw)
    if direction != "input":
        raise ContractError("input_error", ["未知核验方向"])
    if type(raw) is not dict or set(raw) != {
        "code",
        "msg",
        "success",
        "traceId",
        "data",
    }:
        fail("ShipmentSettlements外层缺失或出现未知字段")
    if type(raw["code"]) is not int or raw["code"] != 1 or raw["success"] is not True:
        fail("ShipmentSettlements不是成功业务响应")
    if (raw["msg"] is not None and type(raw["msg"]) is not str) or (
        raw["traceId"] is not None and type(raw["traceId"]) is not str
    ):
        fail("ShipmentSettlements原文提示或链路标识类型不符")
    p = raw["data"]
    if type(p) is not dict or set(p) != PAGE_KEYS:
        fail("ShipmentSettlements分页对象缺失或出现未知字段")
    if type(p["records"]) is not list:
        fail("ShipmentSettlements.records必须为完整列表")
    for k in ("total", "size", "current", "pages"):
        if type(p[k]) is not int or p[k] < 0:
            fail("ShipmentSettlements分页整数不符：" + k)
    if p["size"] == 0:
        if p["records"] or p["pages"]:
            fail("ShipmentSettlements零size包装不符")
    elif p["pages"] != (p["total"] + p["size"] - 1) // p["size"]:
        fail("ShipmentSettlements分页数量关系不符")
    if len(p["records"]) > p["size"] or len(p["records"]) > p["total"]:
        fail("ShipmentSettlements返回数量超过包装范围")
    if p["current"] == 0 and p["records"]:
        fail("ShipmentSettlements零页号仅见于空结果")
    if type(p["orders"]) is not list or p["orders"] != []:
        fail("ShipmentSettlements.orders出现未验证的非空结构")
    for k in ("optimizeCountSql", "hitCount", "searchCount"):
        if type(p[k]) is not bool:
            fail("ShipmentSettlements分页标志类型不符：" + k)
    for k in ("countId", "maxLimit"):
        if p[k] is not None:
            fail("ShipmentSettlements分页辅助值出现未验证的非null结构：" + k)
    expected = []
    for _index, row in enumerate(p["records"]):
        if type(row) is not dict or set(row) != set(WIRE_FIELDS):
            fail("ShipmentSettlements记录字段缺失或出现未知字段")
        values = {}
        for key, name in WIRE_FIELDS.items():
            try:
                val = ADAPTERS[name].validate_python(row[key])
                values[name] = ADAPTERS[name].dump_python(val, warnings="error")
            except (ValidationError, ValueError, TypeError):
                fail("ShipmentSettlements记录字段不符合确认类型：" + key)
        expected.append(values)
    lower = datetime.datetime.now().replace(microsecond=0)
    try:
        parsed = ShipmentSettlements.model_validate(deepcopy(raw))
        dump = parsed.model_dump()
    except Exception as e:
        fail("ShipmentSettlements解析失败：" + type(e).__name__)
    upper = datetime.datetime.now().replace(microsecond=0)
    if not same(dump["data"], expected):
        fail("ShipmentSettlements完整记录转换或序列化不符")
    if (
        parsed.code != 1
        or parsed.message != ("success" if raw["msg"] is None else raw["msg"])
        or parsed.request_id != ("" if raw["traceId"] is None else raw["traceId"])
        or parsed.errors != []
        or parsed.response_count != len(expected)
        or parsed.total_count != p["total"]
    ):
        fail("ShipmentSettlements元信息或展平数量不符")
    try:
        generated = datetime.datetime.strptime(
            parsed.response_time, "%Y-%m-%d %H:%M:%S"
        )
    except (TypeError, ValueError):
        fail("ShipmentSettlements本地响应时间格式不符")
    if not min(lower, upper) <= generated <= max(lower, upper):
        fail("ShipmentSettlements默认时间不在本次解析窗口")
    for alias in (False, True):
        for mode in ("python", "json"):
            if not same(
                parsed.model_dump(by_alias=alias, mode=mode, warnings="error"), dump
            ):
                fail("ShipmentSettlements不同dump模式结果不符")
    if not same(json.loads(parsed.model_dump_json()), dump):
        fail("ShipmentSettlements JSON输出不符")
    validate_shipment_settlements_output(dump)
    return parsed
