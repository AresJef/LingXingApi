"""LedgerDetail 完整原文包装、记录及公开输出契约。

严格核对本接口原文包装；success 与技术分页字段不增加到公开模型。
空 records 仅核对包装，不表示记录结构获得非空覆盖。
"""

from __future__ import annotations
from typing import NoReturn
from copy import deepcopy
import datetime
import json
from pydantic import TypeAdapter, ValidationError
from lingxingapi.finance.schema import LedgerDetailItem, LedgerDetail
from response_contract import ContractError, _validation_input, contract_issues

ENDPOINT = "finance.LedgerDetail"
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
    "uniqueMd5": "uid_md5", "uniqueMd5Idx": "uid_idx",
    "referenceId": "reference_id", "sellerId": "seller_id",
    "asin": "asin", "msku": "msku", "fnsku": "fnsku", "title": "title",
    "eventTypeDesc": "event_type", "eventType": "event_type_code",
    "reason": "event_reason", "date": "event_date", "location": "country_code",
    "fulfillmentCenter": "fulfillment_center_id",
    "dispositionDesc": "disposition", "disposition": "disposition_code",
    "quantity": "quantity",
}
ADAPTERS = {
    name: TypeAdapter(field.rebuild_annotation())
    for name, field in LedgerDetailItem.model_fields.items()
}


def fail(text: str) -> NoReturn:
    raise ContractError("difference", [text])


def same(a: object, b: object) -> bool:
    return json.dumps(
        a, sort_keys=True, ensure_ascii=False, allow_nan=False
    ) == json.dumps(b, sort_keys=True, ensure_ascii=False, allow_nan=False)


def validate_ledger_detail_output(raw: object) -> LedgerDetail:
    issues = contract_issues(raw, LedgerDetail, direction="output")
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
    if (type(raw["code"]) is not int or raw["code"] != 1
            or type(raw["errors"]) is not list or raw["errors"] != []):
        fail("LedgerDetail公开输出不是成功响应")
    try:
        view = _validation_input(deepcopy(raw), LedgerDetail)
        view["data"] = {"records": view["data"], "total": raw["total_count"]}
        parsed = LedgerDetail.model_validate(view)
    except Exception as e:
        fail("LedgerDetail公开输出无法还原：" + type(e).__name__)
    if not same(parsed.model_dump(), raw):
        fail("LedgerDetail公开字段、类型或数量不符")
    return parsed


def validate_ledger_detail_response(
    raw: object, model: type[LedgerDetail]=LedgerDetail, *, direction: str="input"
) -> LedgerDetail:
    if model is not LedgerDetail:
        raise ContractError("input_error", ["LedgerDetail登记Schema不符"])
    if direction == "output":
        return validate_ledger_detail_output(raw)
    if direction != "input":
        raise ContractError("input_error", ["未知核验方向"])
    if type(raw) is not dict or set(raw) != {
        "code",
        "msg",
        "success",
        "traceId",
        "data",
    }:
        fail("LedgerDetail外层缺失或出现未知字段")
    if type(raw["code"]) is not int or raw["code"] != 1 or raw["success"] is not True:
        fail("LedgerDetail不是成功业务响应")
    if (raw["msg"] is not None and type(raw["msg"]) is not str) or (
        raw["traceId"] is not None and type(raw["traceId"]) is not str
    ):
        fail("LedgerDetail原文提示或链路标识类型不符")
    p = raw["data"]
    if type(p) is not dict or set(p) != PAGE_KEYS:
        fail("LedgerDetail分页对象缺失或出现未知字段")
    if type(p["records"]) is not list:
        fail("LedgerDetail.records必须为完整列表")
    for k in ("total", "size", "current", "pages"):
        if type(p[k]) is not int or p[k] < 0:
            fail("LedgerDetail分页整数不符：" + k)
    if p["size"] <= 0 or p["current"] <= 0:
        fail("LedgerDetail分页size/current出现未观察的零值")
    if p["pages"] != (p["total"] + p["size"] - 1) // p["size"]:
        fail("LedgerDetail分页数量关系不符")
    if len(p["records"]) > p["size"] or len(p["records"]) > p["total"]:
        fail("LedgerDetail返回数量超过包装范围")
    if type(p["orders"]) is not list or p["orders"] != []:
        fail("LedgerDetail.orders出现未验证的非空结构")
    for k in ("optimizeCountSql", "hitCount", "searchCount"):
        if type(p[k]) is not bool:
            fail("LedgerDetail分页标志类型不符：" + k)
    for k in ("countId", "maxLimit"):
        if p[k] is not None:
            fail("LedgerDetail分页辅助值出现未验证的非null结构：" + k)
    actual_mapping = {
        field.validation_alias or name: name
        for name, field in LedgerDetailItem.model_fields.items()
    }
    if actual_mapping != WIRE_FIELDS:
        fail("LedgerDetail模型字段映射偏离已确认的17字段")
    expected = []
    for row in p["records"]:
        if type(row) is not dict or set(row) != set(WIRE_FIELDS):
            fail("LedgerDetail记录字段缺失或出现未知字段")
        values = {}
        for key, name in WIRE_FIELDS.items():
            try:
                val = ADAPTERS[name].validate_python(row[key])
                values[name] = ADAPTERS[name].dump_python(val, warnings="error")
            except (ValidationError, ValueError, TypeError):
                fail("LedgerDetail记录字段不符合确认类型：" + key)
        expected.append(values)
    lower = datetime.datetime.now().replace(microsecond=0)
    try:
        parsed = LedgerDetail.model_validate(deepcopy(raw))
        dump = parsed.model_dump()
    except Exception as e:
        fail("LedgerDetail解析失败：" + type(e).__name__)
    upper = datetime.datetime.now().replace(microsecond=0)
    if not same(dump["data"], expected):
        fail("LedgerDetail完整记录转换或序列化不符")
    if (
        parsed.code != 1
        or parsed.message != ("success" if raw["msg"] is None else raw["msg"])
        or parsed.request_id != ("" if raw["traceId"] is None else raw["traceId"])
        or parsed.errors != []
        or parsed.response_count != len(expected)
        or parsed.total_count != p["total"]
    ):
        fail("LedgerDetail元信息或展平数量不符")
    try:
        generated = datetime.datetime.strptime(
            parsed.response_time, "%Y-%m-%d %H:%M:%S"
        )
    except (TypeError, ValueError):
        fail("LedgerDetail本地响应时间格式不符")
    if not min(lower, upper) <= generated <= max(lower, upper):
        fail("LedgerDetail默认时间不在本次解析窗口")
    for alias in (False, True):
        for mode in ("python", "json"):
            if not same(
                parsed.model_dump(by_alias=alias, mode=mode, warnings="error"), dump
            ):
                fail("LedgerDetail不同dump模式结果不符")
    if not same(json.loads(parsed.model_dump_json()), dump):
        fail("LedgerDetail JSON输出不符")
    validate_ledger_detail_output(dump)
    return parsed
