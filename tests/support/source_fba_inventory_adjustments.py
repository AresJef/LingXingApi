"""Offline response and sanitized fixture checks (no collector dependencies)."""
from __future__ import annotations
from collections.abc import Callable, Iterator, Mapping, Sequence
from copy import deepcopy
from hashlib import sha256
from lingxingapi.source.schema import FbaInventoryAdjustments, FbaInventoryAdjustment
from response_contract import ContractError, load_json_bytes
from .source_inventory_health import ROOT

ENDPOINT = "source.FbaInventoryAdjustments"

PREFIX = "source_fba_inventory_adjustments"

LABELS = ('baseline', 'find-0', 'omit-all-optionals', 'omit-pagination', 'one-list', 'multi-sid', 'duplicate-sid', 'zero-sid', 'offset-far', '10000-end', 'reversed', 'first', 'second', 'repeat', 'asin-hit', 'asin-miss', 'msku-hit', 'msku-miss', 'fnsku-hit', 'fnsku-miss', 'title-hit', 'title-miss', 'transaction-item-id-hit', 'transaction-item-id-miss', 'field-alone', 'value-alone', 'unsupported', 'equal-day', 'date-1-same', 'date-1-before', 'date-1-after', 'date-1-start-bound', 'date-1-end-bound', 'date-2-same', 'date-2-before', 'date-2-after', 'date-2-start-bound', 'date-2-end-bound', 'date-3-same', 'date-3-before', 'date-3-after', 'date-3-start-bound', 'date-3-end-bound', 'date-4-same', 'date-4-before', 'date-4-after', 'date-4-start-bound', 'date-4-end-bound')

DIAGNOSTIC_LABELS: tuple[str, ...] = ()

CHECKS = {"pagination_first_two": {"status": "proved"}, "search_controls": {"status": "proved"},
          "report_date_boundaries": {"status": "proved", "requests": 20}}

def fail(issue: str, status: str = "difference") -> None:
    raise ContractError(status, ["Source.FbaInventoryAdjustments: " + issue]) from None

def rows(raw: dict) -> list[dict]:
    data = raw.get("data")
    if type(data) is not list or any(type(x) is not dict for x in data):
        fail("明细结构不符")
    return data

def verify_response(raw: dict) -> FbaInventoryAdjustments:
    if (type(raw) is not dict or set(raw) != {"code", "data", "error_details", "message", "request_id", "response_time", "total"}
            or type(raw["code"]) is not int or raw["code"] != 0 or type(raw["total"]) is not int
            or raw["total"] < len(rows(raw))):
        fail("成功响应结构或数量不符")
    aliases = {name: field.validation_alias or name for name, field in FbaInventoryAdjustment.model_fields.items()}
    expected = []
    for row in rows(raw):
        if set(row) != set(aliases.values()):
            fail("响应字段不符")
        values = {}
        for name, key in aliases.items():
            value = row[key]
            if type(value) is not FbaInventoryAdjustment.model_fields[name].annotation:
                fail("调整记录原始字段类型不符")
            values[name] = value
        expected.append(values)
    try:
        result = FbaInventoryAdjustments.model_validate(deepcopy(raw))
    except ValueError:
        fail("SDK 无法解析响应")
    if (result.response_count != len(expected) or result.total_count != raw["total"]
            or result.model_dump()["data"] != expected):
        fail("SDK 行数、总数或公开数据变化")
    return result

def validate_collection(manifest: dict, raw: Mapping[str, dict]) -> None:
    entries = manifest["samples"]
    req = {item["label"]: item["request"] for item in entries}
    targets = {item["label"]: item["arguments"] for item in manifest["targets"]}
    if tuple(raw) != LABELS or tuple(req) != LABELS or req != targets or manifest["checks"] != CHECKS:
        fail("集合登记不符")
    parsed = {label: verify_response(value) for label, value in raw.items()}
    if sum(x.response_count for x in parsed.values()) != 74:
        fail("集合条目数不符")
    base = rows(raw["repeat"])
    if not base or rows(raw["first"]) + rows(raw["second"]) != base:
        fail("分页拼接不符")
    for label in ("asin-hit", "field-alone", "value-alone", "unsupported", "one-list", "duplicate-sid"):
        if rows(raw[label]) != base:
            fail("筛选对照不符")
    for label, key in (("msku", "msku"), ("fnsku", "fnsku"), ("title", "item_name"),
                       ("transaction-item-id", "transaction_item_id")):
        hits = rows(raw[label + "-hit"])
        if rows(raw[label + "-miss"]) or base[0] not in hits or any(
                x[key] != req[label + "-hit"]["search_value"] for x in hits):
            fail("有效筛选正反对照不符")
    for i in range(1, 5):
        one = rows(raw[f"date-{i}-same"])
        if len(one) != 1:
            fail("同日报表日期筛选不符")
        for case in ("same", "before", "after", "start-bound", "end-bound"):
            label = f"date-{i}-{case}"
            records = rows(raw[label])
            if records != (one if case not in ("before", "after") else []) or any(
                    not req[label]["start_date"] <= r["report_date"] <= req[label]["end_date"]
                    or r["transaction_item_id"] != req[label]["search_value"]
                    or str(r["sid"]) != req[label]["sids"] for r in records):
                fail("闭区间日期对照不符")
    if any(any(x.get(key) != value for key, value in ROOT.items()) for x in raw.values()):
        fail("公开根元数据未脱敏")
