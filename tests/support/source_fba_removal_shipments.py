"""Offline response and sanitized fixture checks (no collector dependencies)."""
from __future__ import annotations
from collections.abc import Callable, Iterator, Mapping, Sequence
from copy import deepcopy
from hashlib import sha256
from lingxingapi.source.schema import (FbaRemovalShipment, FbaRemovalShipments,
    FbaRemovalShipmentProduct, FbaRemovalShipmentSeller, FbaRemovalShipmentShipToAddress)
from response_contract import ContractError, load_json_bytes
from .source_inventory_health import ROOT

ENDPOINT = "source.FbaRemovalShipments"

PREFIX = "source_fba_removal_shipments"

LABELS = ('absent', 'sid', 'same-owner-other-site', 'seller', 'both-agree', 'both-conflict', 'other-seller', 'zero-sid', 'empty-seller', 'past-end', 'zero-length', 'first', 'next', 'equal', 'reversed', 'sid-repeat')

DIAGNOSTIC_LABELS: tuple[str, ...] = ()

ROW_MODELS = {"seller_name": FbaRemovalShipmentSeller, "local_info": FbaRemovalShipmentProduct,
              "delivery_info": FbaRemovalShipmentShipToAddress}

ADDRESS_FIELDS = tuple(f.validation_alias or k for k, f in FbaRemovalShipmentShipToAddress.model_fields.items())

CHECKS = {"sid_priority": {"status": "proved"}, "pagination_first_two": {"status": "proved"},
          "repeat_page": {"status": "observed"}}

def fail(issue: str, status: str = "difference") -> None:
    raise ContractError(status, ["Source.FbaRemovalShipments: " + issue]) from None

def rows(raw: dict) -> list[dict]:
    data = raw.get("data")
    if type(data) is not list or any(type(x) is not dict for x in data):
        fail("明细结构不符")
    return data

def _expected(source: dict, model: type) -> dict:
    aliases = {name: field.validation_alias or name for name, field in model.model_fields.items()}
    top = model is FbaRemovalShipment
    if type(source) is not dict or set(source) != set(aliases.values()) | ({"uuid", "uuid_num"} if top else set()):
        fail("明细或嵌套字段不符")
    if top and (type(source["uuid"]) is not str or type(source["uuid_num"]) is not int):
        fail("旧标识原始类型不符")
    result = {}
    for name, key in aliases.items():
        value = source[key]
        if key in ROW_MODELS:
            nested = ROW_MODELS[key]
            if key == "delivery_info":
                value = _expected(value, nested)
            elif type(value) is list:
                value = [_expected(row, nested) for row in value]
            else:
                fail("嵌套列表结构不符")
        else:
            annotation = (int if key == "mid" else str) if top and key in {"mid", "marketplace"} else model.model_fields[name].annotation
            if top and value is None and key in {"mid", "marketplace"}:
                value = 0 if key == "mid" else ""
            if type(value) is not annotation:
                fail("明细原始类型不符")
        result[name] = value
    return result

def verify_response(raw: dict) -> FbaRemovalShipments:
    if (type(raw) is not dict or set(raw) != {"code", "data", "error_details", "message", "request_id", "response_time", "total"}
            or type(raw["code"]) is not int or raw["code"] != 0 or type(raw["total"]) is not int
            or raw["total"] < len(rows(raw))):
        fail("成功响应结构或数量不符")
    expected = [_expected(row, FbaRemovalShipment) for row in rows(raw)]
    try:
        result = FbaRemovalShipments.model_validate(deepcopy(raw))
    except ValueError:
        fail("SDK 无法解析响应")
    if (result.response_count != len(expected) or result.total_count != raw["total"]
            or result.model_dump()["data"] != expected):
        fail("SDK 行数、总数或公开数据变化")
    return result

def validate_collection(manifest: dict, raw: Mapping[str, dict]) -> None:
    expected = tuple(n for n in LABELS if n not in DIAGNOSTIC_LABELS)
    if tuple(raw) != expected or tuple(x["label"] for x in manifest["samples"]) != expected or manifest["checks"] != CHECKS:
        fail("集合登记不符")
    req = {r["label"]: r["request"] for r in manifest["samples"]}
    targets = {r["label"]: r["arguments"] for r in manifest["targets"]}
    valid = {label: verify_response(x) for label, x in raw.items()}
    if len(valid) != 16 or sum(x.response_count for x in valid.values()) != 32 or req != targets:
        fail("集合行数或目标不符")
    def ids(label: str) -> list[tuple[str, int]]:
        return [(row["uuid_new"], row["uuid_num_new"]) for row in rows(raw[label])]
    baseline = ids("sid")
    if (not baseline or any(ids(k) != baseline for k in ("seller", "both-agree", "both-conflict", "sid-repeat"))
            or ids("first") + ids("next") != baseline[:2]
            or not ids("other-seller") or set(baseline) & set(ids("other-seller"))
            or req["both-conflict"]["sid"] != req["sid"]["sid"]
            or req["both-conflict"]["seller_id"] != req["other-seller"]["seller_id"]
            or req["both-conflict"]["seller_id"] == req["seller"]["seller_id"]):
        fail("分页、复读或店铺优先级对照不成立")
    if any(any(x.get(k) != value for k, value in ROOT.items()) for x in raw.values()):
        fail("公开根元数据未脱敏")
    if any(r["delivery_info"][k] not in ("", None)
           for response in raw.values() for r in rows(response) for k in ADDRESS_FIELDS):
        fail("公开样本含收件信息")
