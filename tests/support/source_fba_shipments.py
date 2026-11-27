"""Offline response and sanitized fixture checks (no collector dependencies)."""
from __future__ import annotations
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from copy import deepcopy
from hashlib import sha256
from lingxingapi.source.schema import FbaShipments, FbaShipment
from response_contract import ContractError, load_json_bytes
from .source_inventory_health import ROOT

ENDPOINT = "source.FbaShipments"

PREFIX = "source_fba_shipments"

LABELS = ("baseline-0", "page-1", "page-2", "after-end", "zero-length", "unknown-sid", "same-point", "reversed",
          "over-seven", "first-day", "second-day", "optionals-omitted", "optionals-default", "repeat",
          "unfiltered", "order-a", "order-b")

DIAGNOSTIC_LABELS = ("reversed",)

DIAGNOSTIC_CODE = 500

IDS = ("sid", "amazon_order_id", "amazon_order_item_id", "merchant_order_id", "merchant_order_item_id",
       "shipment_id", "shipment_item_id", "tracking_number", "msku", "local_sku")

NAMES = ("product_name", "local_name")

CONTACTS = ("buyer_name", "buyer_email", "buyer_phone_number", "recipient_name", "ship_phone_number",
            *(f"{prefix}_{suffix}" for prefix in ("ship", "bill") for suffix in
              ("country", "state", "city", "postal_code", "address_1", "address_2", "address_3")))

MASK = {k: 90001 if k == "sid" else "DEMO001" for k in IDS} | {k: "示例商品" for k in NAMES} | {k: "" for k in CONTACTS}

ALIASES = {k: (f.validation_alias or k) for k, f in FbaShipment.model_fields.items()}

EXTRA = "estimated_arrival_time"

ROW = frozenset(ALIASES.values()) | {EXTRA}

CHECKS = {"pagination_membership": {"status": "proved"}, "omitted_vs_explicit": {"status": "proved"},
          "order_id_array_not_effective": {"status": "observed"}}

def fail(issue: str, status: str = "difference") -> None:
    raise ContractError(status, ["Source.FbaShipments: " + issue]) from None

def rows(raw: dict) -> list[dict]:
    data = raw.get("data")
    if type(raw.get("code")) is int and raw["code"] == DIAGNOSTIC_CODE and data is None:
        return []
    if type(data) is not list or any(type(x) is not dict for x in data):
        fail("明细结构不符")
    return data

def verify_response(raw: dict) -> FbaShipments:
    if (type(raw) is not dict or set(raw) != {"code", "data", "error_details", "message", "request_id", "response_time", "total"}
            or type(raw["code"]) is not int or raw["code"] != 0 or type(raw["total"]) is not int
            or raw["total"] < len(rows(raw)) or any(set(x) != ROW for x in rows(raw))):
        fail("成功响应结构、数量或字段不符")
    for row in rows(raw):
        if (type(row["sid"]) is not int or type(row[EXTRA]) is not str
                or any(row[k] is not None and type(row[k]) is not str for k in MASK.keys() - {"sid"})):
            fail("标识或未建模字段原始类型不符")
    try:
        result = FbaShipments.model_validate(deepcopy(raw))
    except ValueError:
        fail("SDK 无法解析响应")
    if result.response_count != len(rows(raw)) or result.total_count != raw["total"]:
        fail("SDK 行数或总数变化")
    for before, item in zip(rows(raw), result.data, strict=True):
        output = item.model_dump()
        if set(output) != set(ALIASES) or output["recipient_phone"] != (before["ship_phone_number"] or ""):
            fail("公开字段或收件电话转换异常")
    return result

def validate_collection(manifest: dict, raw: Mapping[str, dict]) -> None:
    expected = tuple(n for n in LABELS if n not in DIAGNOSTIC_LABELS)
    if tuple(raw) != expected or tuple(x["label"] for x in manifest["samples"]) != expected or manifest["checks"] != CHECKS:
        fail("集合登记不符")
    req = {r["label"]: r["request"] for r in manifest["samples"]}
    targets = {r["label"]: r["arguments"] for r in manifest["targets"]}
    valid = {label: verify_response(x) for label, x in raw.items() if label not in DIAGNOSTIC_LABELS}
    if len(valid) != 16 or sum(r.response_count for r in valid.values()) != 17 or any(req[k] != targets[k] for k in req):
        fail("集合行数或目标不符")
    identities = {n: Counter((r["shipment_id"], r["shipment_item_id"], r["amazon_order_id"]) for r in rows(raw[n]))
                  for n in valid}
    baseline = identities["baseline-0"]
    if (sum(baseline.values()) != 2 or len({row[2] for row in baseline}) != 2
            or baseline != identities["page-1"] + identities["page-2"]
            or any(baseline != identities[n] for n in ("repeat", "over-seven", "unfiltered", "order-a", "order-b"))
            or identities["optionals-omitted"] != identities["optionals-default"]
            or any(identities[n] for n in ("after-end", "zero-length", "unknown-sid", "same-point", "second-day"))):
        fail("分页、复读或筛选对照不成立")
    for label in ("order-a", "order-b"):
        request = req[label].copy()
        order = request.pop("amazon_order_id")
        if (not isinstance(order, list) or len(order) != 1 or order[0] not in {r[2] for r in baseline}
                or request != req["unfiltered"]):
            fail("补测订单与基线请求不对应")
    if req["order-a"]["amazon_order_id"] == req["order-b"]["amazon_order_id"]:
        fail("两个订单号相同")
    if any(any(x.get(k) != value for k, value in ROOT.items()) for x in raw.values()):
        fail("公开根元数据未脱敏")
    if any(r[k] not in ("", None) for response in raw.values() for r in rows(response) for k in CONTACTS):
        fail("公开样本含个人资料")
