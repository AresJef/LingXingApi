"""Independent wire and public-output contract for the bundle product list."""

from __future__ import annotations

import json
from copy import deepcopy

from lingxingapi.product.schema import BundleProducts
from pydantic import ValidationError
from response_contract import ContractError

ROOT_KEYS: frozenset[str] = frozenset(
    ("code", "message", "error_details", "request_id", "response_time", "total", "data")
)
ITEM_MAP: dict[str, str] = {
    "id": "bundle_id", "sku": "bundle_sku", "product_name": "bundle_name",
    "status_text": "status_desc", "cg_price": "purchase_price", "bundled_products": "items",
}
CHILD_MAP: dict[str, str] = {
    "productId": "lsku_id", "sku": "lsku", "bundledQty": "bundle_qty", "cost_ratio": "cost_ratio",
}
PUBLIC_ROOT: tuple[str, ...] = (
    "code", "message", "errors", "request_id", "response_time", "response_count", "total_count", "data",
)


def _require_keys(raw: object, keys: frozenset[str], path: str) -> None:
    if type(raw) is not dict or set(raw) != keys:
        raise ContractError("difference", [f"捆绑产品 {path} 缺键或含未知键"])


def _require_wire_match(raw: dict[str, object], dumped: dict[str, object],
                        mapping: dict[str, str], float_key: str, skip: str = "") -> None:
    if tuple(dumped) != tuple(mapping.values()):
        raise ContractError("difference", ["捆绑产品 SDK 字段或顺序不符"])
    for key, public in mapping.items():
        if key == skip:
            continue
        value = raw[key]
        if key == float_key:
            value = float(value)
        if type(dumped[public]) is not type(value) or dumped[public] != value:
            raise ContractError("difference", [f"捆绑产品字段类型或值不符: {key}"])


def validate_bundle_products_response(raw: object) -> BundleProducts:
    """Verify the successful raw envelope, every record, and SDK output independently."""
    _require_keys(raw, ROOT_KEYS, "外层")
    assert isinstance(raw, dict)
    if type(raw["code"]) is not int or raw["code"] != 0 or raw["error_details"] != []:
        raise ContractError("difference", ["捆绑产品不是成功响应"])
    rows = raw["data"]
    total = raw["total"]
    if type(total) is not int or total < 0 or type(rows) is not list:
        raise ContractError("difference", ["捆绑产品总数或列表结构不符"])
    if any(type(raw[key]) is not str for key in ("message", "request_id", "response_time")):
        raise ContractError("difference", ["捆绑产品外层文本类型不符"])
    for row in rows:
        _require_keys(row, frozenset(ITEM_MAP), "data.*")
        children = row["bundled_products"]
        if type(children) is not list:
            raise ContractError("difference", ["捆绑产品子商品不是列表"])
        for child in children:
            _require_keys(child, frozenset(CHILD_MAP), "data.*.bundled_products.*")
    try:
        parsed = BundleProducts.model_validate(deepcopy(raw))
        output = parsed.model_dump()
        for row, item in zip(rows, output["data"], strict=True):
            _require_wire_match(row, item, ITEM_MAP, "cg_price", "bundled_products")
            for child, public in zip(row["bundled_products"], item["items"], strict=True):
                _require_wire_match(child, public, CHILD_MAP, "cost_ratio")
        if tuple(output) != PUBLIC_ROOT or json.loads(parsed.model_dump_json()) != output:
            raise ContractError("difference", ["捆绑产品封装键顺序或 JSON 序列化不符"])
        for k, v in (
            ("code", raw["code"]), ("message", raw["message"]), ("errors", raw["error_details"]),
            ("request_id", raw["request_id"]), ("response_time", raw["response_time"]),
            ("response_count", len(rows)), ("total_count", max(total, len(rows))),
        ):
            if type(output[k]) is not type(v) or output[k] != v:
                raise ContractError("difference", [f"捆绑产品封装字段不符: {k}"])
    except (ValidationError, ValueError, TypeError):
        raise ContractError("difference", ["捆绑产品模型不能解析或记录数量不符"]) from None
    return parsed
