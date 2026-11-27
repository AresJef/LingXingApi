"""Independent checks for the sanitized ProductDetails fixture."""

from __future__ import annotations

from collections.abc import Mapping
from typing import NoReturn, cast

from lingxingapi.product import param
from product_details_contract import validate_product_details_response
from response_contract import ContractError
from sample_collection import same_data
from support.json_types import JSONObject, JSONValue

ENDPOINT: str = "product.ProductDetails"

PREFIX: str = "product_details"

NOT_RUN: list[str] = [
    "other-new-live-requests", "nonempty-live-quotes-qc-files", "public-cross-endpoint-identity-join",
    "excluded-direct-wire-string-id-and-nonzero-responses",
]

LABELS: tuple[str, ...] = (
    "id-single", "sku-single", "ident-single", "id-multi", "sku-multi", "ident-multi",
    "ident-blank", "id-missing", "id-mixed", "id-duplicate", "sku-missing", "sku-mixed",
    "sku-duplicate", "ident-missing", "ident-mixed", "ident-duplicate", "sku-space", "ident-space",
    "sku-case", "ident-case", "id-sku-disjoint", "id-ident-disjoint", "sku-ident-disjoint",
    "all-selectors", "conflicting-matches", "matching-overlap", "empty-skus-with-id",
    "id-100", "sku-100", "ident-100", "sdk-comma-sku", "baseline-repeat", "combo-supplement",
)

EMPTY: frozenset[str] = frozenset(("id-missing", "sku-missing", "ident-missing", "sdk-comma-sku"))

WIRE: dict[str, str] = {"productIds": "lsku_ids", "skus": "lskus", "sku_identifiers": "sku_identifiers"}

def fail(message: str, status: str = "input_error") -> NoReturn:
    raise ContractError(status, ["ProductDetails：" + message]) from None

def rows(raw: JSONObject) -> list[JSONObject]:
    data = raw.get("data")
    if not isinstance(data, list) or any(type(row) is not dict for row in data):
        fail("成功响应 data 不是对象数组")
    return cast(list[JSONObject], data)

def scenario_for(label: str, raw: JSONObject) -> str | None:
    empty: bool = not rows(raw)
    if empty != (label in EMPTY):
        fail("成功空场景与冻结证据不符", "difference")
    return "empty_expected" if empty else None

def arguments(body: JSONObject) -> JSONObject:
    if type(body) is not dict or not body or body.keys() - WIRE.keys():
        fail("未登记的请求字段")
    try:
        normalized = param.ProductDetails.model_validate({WIRE[k]: v for k, v in body.items()})
    except Exception:
        fail("现有SDK无法从来源重建参数")
    if not same_data(normalized.model_dump_params(), body):
        fail("现有SDK重建改变来源请求")
    return cast(JSONObject, normalized.model_dump(exclude_none=True))

def _identifier_set(body: JSONObject, key: str) -> set[str]:
    values = body.get(key, [])
    if not isinstance(values, list) or any(type(v) is not str for v in values):
        fail("字符串过滤形状不符")
    return {cast(str, v).strip().casefold() for v in values}

def evidence(
    raw: Mapping[str, JSONObject], bodies: Mapping[str, JSONObject],
) -> tuple[dict[str, dict[str, str]], dict[str, int]]:
    if tuple(raw) != LABELS or tuple(bodies) != LABELS:
        fail("缺失、额外或乱序响应")
    entities: dict[int, JSONObject] = {}
    for label, envelope in raw.items():
        validate_product_details_response(envelope)
        scenario_for(label, envelope)
        for row in rows(envelope):
            key = row["id"]
            if type(key) is not int:
                fail("原始身份类型不符", "difference")
            if key in entities and not same_data(entities[key], row):
                fail("同一商品的完整原文在冻结查询间不一致", "difference")
            entities[key] = row
    for label, body in bodies.items():
        ids = body.get("productIds", [])
        if not isinstance(ids, list) or any(type(v) is not int for v in ids):
            fail("商品 ID 过滤形状不符")
        sku: set[str] = _identifier_set(body, "skus")
        ident: set[str] = _identifier_set(body, "sku_identifiers")
        want: set[int] = {
            key for key, row in entities.items() if key in ids
            or cast(str, row["sku"]).strip().casefold() in sku
            or cast(str, row["sku_identifier"]).strip().casefold() in ident
        }
        row_items: list[JSONObject] = rows(raw[label])
        got: set[JSONValue] = {item["id"] for item in row_items}
        if len(got) != len(row_items):
            fail("联合查询未去重", "difference")
        if label == "ident-blank":
            # Empty identifiers produced one matching tested record; do not
            # infer that they enumerate the whole 100-known-products subset.
            if len(got) != 1 or got - want:
                fail("空识别码观察与来源不符", "difference")
        elif got != want:
            fail("冻结范围内的过滤并集/复读不符：" + label, "difference")
        if label == "combo-supplement":
            combinations = [row.get("combo_product_list") for row in row_items]
            if (len(combinations) != 5 or any(type(items) is not list or not items for items in combinations)
                    or sum(len(items) for items in combinations if isinstance(items, list)) != 9
                    or any(type(row.get("is_combo")) is not int or row["is_combo"] != 1 for row in row_items)):
                fail("补采组合商品行或组件数量不符", "difference")
    checks: dict[str, dict[str, str]] = {
        "complete_wire_and_output": {"status": "proved"},
        "sdk_filter_union_within_frozen_rows": {"status": "proved"},
        "empty_identifier_observation": {"status": "observed"},
        "nonempty_combo_items": {"status": "proved"},
    }
    coverage: dict[str, int] = {
        "successful_responses": len(raw), "empty_responses": sum(not rows(e) for e in raw.values()),
        "row_appearances": sum(len(rows(e)) for e in raw.values()), "distinct_products": len(entities),
        "combo_parent_rows": 5, "combo_items": 9,
    }
    if coverage != {"successful_responses": 33, "empty_responses": 4, "row_appearances": 242,
                    "distinct_products": 107, "combo_parent_rows": 5, "combo_items": 9}:
        fail("覆盖计数与冻结证据不符", "difference")
    return checks, coverage

def validate_public_collection(manifest: JSONObject, raw: Mapping[str, JSONObject]) -> None:
    from re import fullmatch

    fixed: JSONObject = {
        "format": "api-fixtures-v1", "source": "local_raw", "endpoint": ENDPOINT,
        "relationships": {}, "not_run": NOT_RUN, "planned_requests": 0,
        "source_business_attempts": len(LABELS), "imported_read_count": 0, "diagnostics": [],
    }
    keys: set[str] = {*fixed, "source_sha256", "checks", "coverage", "targets", "samples"}
    if type(manifest) is not dict or manifest.keys() != keys or any(
        not same_data(manifest[key], v) for key, v in fixed.items()
    ):
        fail("脱敏清单固定字段不符")
    sha = manifest["source_sha256"]
    if type(sha) is not str or not fullmatch(r"[a-f0-9]{64}", sha):
        fail("脱敏清单的原始来源指纹无效")
    samples, targets = manifest["samples"], manifest["targets"]
    if type(samples) is not list or type(targets) is not list or len(samples) != len(LABELS) or len(targets) != len(LABELS):
        fail("脱敏清单样本数不符")
    requests: dict[str, JSONObject] = {}
    for label, item, target in zip(LABELS, samples, targets, strict=True):
        if type(item) is not dict or set(item) != {
            "label", "request", "next_token_from", "http_status", "scenario", "fixture", "sha256",
        } or type(item["request"]) is not dict:
            fail("脱敏样本清单形状不符：" + label)
        file_sha = item["sha256"]
        if (type(file_sha) is not str or not fullmatch(r"[a-f0-9]{64}", file_sha)
                or item["label"] != label or item["fixture"] != f"{PREFIX}-{label}.json"
                or item["next_token_from"] is not None or type(item["http_status"]) is not int or item["http_status"] != 200
                or label not in raw or item["scenario"] != scenario_for(label, raw[label])):
            fail("脱敏样本固定元数据不符：" + label)
        requests[label] = item["request"]
        if not same_data(target, {"label": label, "arguments": arguments(requests[label])}):
            fail("脱敏后请求不能用公开 SDK 原样重建：" + label)
    checks, coverage = evidence(raw, requests)
    if not same_data(manifest["checks"], checks) or not same_data(manifest["coverage"], coverage):
        fail("脱敏后关系或覆盖统计不符")
