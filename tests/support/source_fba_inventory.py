"""Offline response and sanitized fixture checks (no collector dependencies)."""
from __future__ import annotations
from collections.abc import Callable, Iterator, Mapping, Sequence
from copy import deepcopy
from hashlib import sha256
from lingxingapi.source.schema import FbaInventory, FbaInventoryItem
from response_contract import ContractError, load_json_bytes
from .source_inventory_health import ROOT

ENDPOINT = "source.FbaInventory"

PREFIX = "source_fba_inventory"

LABELS = ('baseline', 'first', 'next', 'length-zero', 'unknown-sid', 'past-end', 'another-shop', 'repeat', 'omitted-length', 'default-length', 'above-default')

DIAGNOSTIC_LABELS: tuple[str, ...] = ()

CHECKS = {"pagination_first_two": {"status": "proved"}, "repeat_page": {"status": "observed"},
          "warehouse_samples": {"status": "observed", "rows": 394}, "total_samples": {"status": "observed", "rows": 394}}

def fail(issue: str, status: str = "difference") -> None:
    raise ContractError(status, ["Source.FbaInventory: " + issue]) from None

def rows(raw: dict) -> list[dict]:
    data = raw.get("data")
    if type(data) is not list or any(type(x) is not dict for x in data):
        fail("明细结构不符")
    return data

def verify_response(raw: dict) -> FbaInventory:
    if (type(raw) is not dict or set(raw) != {"code", "data", "error_details", "message", "request_id", "response_time", "total"}
            or type(raw["code"]) is not int or raw["code"] != 0 or type(raw["total"]) is not int
            or raw["total"] < len(rows(raw))):
        fail("成功响应结构或数量不符")
    aliases = {name: field.validation_alias or name for name, field in FbaInventoryItem.model_fields.items()}
    expected = []
    for row in rows(raw):
        if set(row) != set(aliases.values()):
            fail("响应字段不符")
        values = {}
        for name, key in aliases.items():
            value = row[key]
            if name == "cost_of_goods" and value in (None, ""):
                value = 0.0
            elif FbaInventoryItem.model_fields[name].annotation is float or key == "cg_price":
                if type(value) not in (float, int, str):
                    fail("库存金额或体积类型不符")
                value = float(value)
            elif type(value) is not FbaInventoryItem.model_fields[name].annotation:
                fail("库存原始字段类型不符")
            values[name] = value
        expected.append(values)
    try:
        result = FbaInventory.model_validate(deepcopy(raw))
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
    if sum(x.response_count for x in parsed.values()) != 418:
        fail("集合条目数不符")
    def identity(label: str) -> list[tuple[str, str, str]]:
        return [(r["asin"], r["sku"], r["fnsku"]) for r in rows(raw[label])]
    if (not identity("baseline") or identity("first") + identity("next") != identity("baseline")
            or identity("repeat") != identity("baseline") or identity("unknown-sid") or identity("past-end")
            or not identity("another-shop") or req["another-shop"]["sid"] == req["baseline"]["sid"]
            or not identity("length-zero")
            or not identity("omitted-length") == identity("default-length") == identity("above-default")):
        fail("分页或复读关系不符")
    seen = set()
    for label, response in raw.items():
        for row in rows(response):
            seen.add((req[label]["sid"], tuple(sorted(row.items()))))
            if row["afn_total_quantity"] != sum(row[k] for k in ("afn_warehouse_quantity",
                    "afn_inbound_working_quantity", "afn_inbound_shipped_quantity", "afn_inbound_receiving_quantity")):
                fail("冻结样本总库存对账不符")
            if row["afn_warehouse_quantity"] != sum(row[k] for k in ("afn_fulfillable_quantity",
                    "afn_unsellable_quantity", "afn_reserved_quantity")):
                fail("冻结样本仓内库存对账结果变化")
    if len(seen) != 394:
        fail("去重后的样本数量不符")
    if any(any(x.get(key) != value for key, value in ROOT.items()) for x in raw.values()):
        fail("公开根元数据未脱敏")
