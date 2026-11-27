"""Offline response and sanitized fixture checks (no collector dependencies)."""
from __future__ import annotations
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from lingxingapi.source.schema import FbaInventoryHealth, FbaInventoryHealthItem
from response_contract import ContractError, load_json_bytes

ENDPOINT = "source.FbaInventoryHealth"

PREFIX = "fba_inventory_health"

LABELS = ("baseline", "first", "next", "length-zero", "past-end", "another-shop", "repeat",
          "omitted-length", "default-length", "above-default", "single-a", "single-b-default",
          "single-b-20", "single-b-30", "both")

DIAGNOSTIC_LABELS = ()

ROOT = {"request_id": "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85", "response_time": "2001-05-07 05:14:42"}

MASK = {"sid": "90001", "asin": "A000000001", "sku": "DEMO001", "fnsku": "X000000001",
        "product_name": "示例商品"}

EXTRA = tuple("inv_age_" + name + "_days_quantity" for name in
              ("0_to_30", "31_to_60", "61_to_90", "91_to_180", "181_to_270", "331_to_365", "365_plus"))

WIRE_ALIASES = {k: (f.validation_alias or k) for k, f in FbaInventoryHealthItem.model_fields.items()}

EXPECTED_ROW = frozenset(WIRE_ALIASES.values()) | frozenset(EXTRA)

CHECKS = {"wire": {"status": "proved"}, "default_page": {"status": "proved"},
          "multi_shop": {"status": "proved"}}

def fail(reason, status="difference"):
    raise ContractError(status, ["FbaInventoryHealth: " + reason]) from None

def rows(raw):
    data = raw.get("data")
    if type(data) is not dict or type(data.get("list")) is not list:
        fail("明细结构不符")
    return data["list"]

def verify_response(raw):
    if (set(raw) != {"code", "data", "error_details", "message", "request_id", "response_time", "total"}
            or type(raw["code"]) is not int or raw["code"] != 0 or set(raw["data"]) != {"list", "total"}):
        fail("响应外层键不符")
    items = rows(raw)
    if any(type(x) is not dict or set(x) != EXPECTED_ROW for x in items):
        fail("响应行缺键或出现未批准键")
    if any(row[k] != row[k.removesuffix("_quantity")] for row in items for k in EXTRA):
        fail("同库龄原始字段有差异")
    if any(type(row[k]) is not str for row in items for k in MASK):
        fail("标识原始 JSON 类型不符")
    result = FbaInventoryHealth.model_validate(deepcopy(raw))
    if (result.response_count != len(items) or result.total_count != max(raw["total"], raw["data"]["total"], len(items))
            or any(row.storage_volume != float(src["storage_volume"] or 0)
                   for src, row in zip(items, result.data, strict=True))):
        fail("SDK 行数、总数或体积转换变化")
    return result

def _row_id(row):
    return tuple(row[k] for k in ("sid", "asin", "sku", "fnsku", "snapshot_date"))

def validate_collection(manifest, raw):
    if tuple(raw) != LABELS or tuple(x["label"] for x in manifest["samples"]) != LABELS or manifest["checks"] != CHECKS:
        fail("集合登记不符")
    result = {label: verify_response(x) for label, x in raw.items()}
    records = {r["label"]: r["request"] for r in manifest["samples"]}
    if sum(r.response_count for r in result.values()) != 218:
        fail("集合行数变化")
    a = str(records["single-a"]["sid"]); b = str(records["single-b-20"]["sid"])
    ids = {n: list(map(_row_id, rows(raw[n]))) for n in LABELS}
    if (a == b or records["both"]["sid"] != f"{a},{b}" or ids["repeat"] != ids["baseline"]
            or ids["first"] + ids["next"] != ids["baseline"] or ids["past-end"]
            or ids["single-b-default"] != ids["single-b-20"] or ids["single-b-20"] != ids["single-b-30"][:20]
            or tuple(map(lambda n: len(ids[n]), ("single-a", "single-b-default", "single-b-30", "both"))) != (5, 20, 30, 110)
            or not Counter(ids["both"]) >= Counter(ids["single-a"] + ids["single-b-30"])
            or Counter(row[0] for row in ids["both"]) != {a: 5, b: 105}):
        fail("分页或双店筛选证据不一致")
    if any(any(x.get(k) != value for k, value in ROOT.items()) for x in raw.values()):
        fail("公开根元数据未脱敏")
    return ()
