"""Offline response and sanitized fixture checks (no collector dependencies)."""
from __future__ import annotations
from collections.abc import Callable, Mapping, Sequence
from copy import deepcopy
from hashlib import sha256
from lingxingapi.source.schema import FbaRemovalOrders, FbaRemovalOrder
from response_contract import ContractError, load_json_bytes
from .source_inventory_health import ROOT

ENDPOINT = "source.FbaRemovalOrders"

PREFIX = "source_fba_removal_orders"

LABELS = (
    "01-baseline", "02-find-nonempty", "03-find-nonempty",
    "same-owner-other-site", "04-explicit-date-type-1", "05-date-type-2",
    "06-second-page", "07-one-row-overlap", "08-past-end-page",
    "09-upper-half", "10-adjacent-day", "11-zero-length",
    "12-unknown-type", "13-zero-type", "14-equal-window",
    "15-reverse-window", "16-no-optional-fields", "17-default-explicit",
    "18-length-above-default", "19-unknown-shop", "20-stable-repeat",
    "created-request-date", "created-update-date", "updated-request-date",
    "updated-update-date",
)

DIAGNOSTIC_LABELS = ("19-unknown-shop",)

DIAGNOSTIC_CODE = 500

CONTACTS = ("address_detail",)

ALIASES = {k: (f.validation_alias or k) for k, f in FbaRemovalOrder.model_fields.items()}

ROW = frozenset(ALIASES.values())

QUANTITY = frozenset({"requested_quantity", "cancelled_quantity", "in_process_quantity", "disposed_quantity", "shipped_quantity"})

CHECKS = {"date_dimensions": {"status": "proved"}, "same_owner_cross_site": {"status": "observed"},
          "omitted_vs_explicit": {"status": "observed"}}

def fail(issue: str, status: str = "difference") -> None:
    raise ContractError(status, ["Source.FbaRemovalOrders: " + issue]) from None

def rows(raw: dict) -> list[dict]:
    data = raw.get("data")
    if type(raw.get("code")) is int and raw["code"] == DIAGNOSTIC_CODE and data is None:
        return []
    if type(data) is not list or any(type(x) is not dict for x in data):
        fail("明细结构不符")
    return data

def verify_response(raw: dict) -> FbaRemovalOrders:
    if (type(raw) is not dict or set(raw) != {"code", "data", "error_details", "message", "request_id", "response_time", "total"}
            or type(raw["code"]) is not int or raw["code"] != 0 or type(raw["total"]) is not int
            or raw["total"] < len(rows(raw)) or any(set(x) != ROW for x in rows(raw))):
        fail("成功响应结构、数量或字段不符")
    for row in rows(raw):
        if any(type(row[k]) is not (int if k in QUANTITY or k == "sid" else str) for k in ROW):
            fail("明细原始类型不符")
    try:
        result = FbaRemovalOrders.model_validate(deepcopy(raw))
    except ValueError:
        fail("SDK 无法解析响应")
    if result.response_count != len(rows(raw)) or result.total_count != raw["total"]:
        fail("SDK 行数或总数变化")
    for before, item in zip(rows(raw), result.data, strict=True):
        output = item.model_dump()
        expected = {name: float(before[key]) if name == "removal_fee" else before[key] for name, key in ALIASES.items()}
        if output != expected or any(type(output[k]) is not type(expected[k]) for k in expected):
            fail("公开字段、类型或数值异常")
    return result

def validate_collection(manifest: dict, raw: Mapping[str, dict]) -> None:
    expected = tuple(n for n in LABELS if n not in DIAGNOSTIC_LABELS)
    if tuple(raw) != expected or tuple(x["label"] for x in manifest["samples"]) != expected or manifest["checks"] != CHECKS:
        fail("集合登记不符")
    req = {r["label"]: r["request"] for r in manifest["samples"]}
    targets = {r["label"]: r["arguments"] for r in manifest["targets"]}
    valid = {label: verify_response(x) for label, x in raw.items() if label not in DIAGNOSTIC_LABELS}
    if len(valid) != 24 or sum(r.response_count for r in valid.values()) != 15 or any(req[k] != targets[k] for k in req):
        fail("集合行数或目标不符")
    count_checks = {"created-request-date": 2, "created-update-date": 0,
                    "updated-request-date": 0, "updated-update-date": 1}
    matches = rows(raw["updated-update-date"])
    if (any(valid[label].response_count != count for label, count in count_checks.items())
            or matches[0] not in rows(raw["created-request-date"])
            or rows(raw["01-baseline"]) != rows(raw["same-owner-other-site"])
            or req["01-baseline"]["sid"] == req["same-owner-other-site"]["sid"]
            or rows(raw["16-no-optional-fields"]) != rows(raw["17-default-explicit"])
            or rows(raw["04-explicit-date-type-1"]) != rows(raw["20-stable-repeat"])):
        fail("日期维度、跨站点或复读证据不符")
    if any(any(x.get(k) != value for k, value in ROOT.items()) for x in raw.values()):
        fail("公开根元数据未脱敏")
    if any(r[k] != "" for response in raw.values() for r in rows(response) for k in CONTACTS):
        fail("公开样本含收件地址")
