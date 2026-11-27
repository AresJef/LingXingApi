"""Independent wire and public-output contract for the SPU product list."""

from __future__ import annotations

import json
from copy import deepcopy

from lingxingapi.product.schema import SpuProduct, SpuProducts
from pydantic import ValidationError
from response_contract import ContractError

ROOT_KEYS: frozenset[str] = frozenset(
    ("code", "message", "error_details", "request_id", "response_time", "total", "data")
)
ITEM_MAP: dict[str, str] = {
    "ps_id": "spu_id", "spu": "spu", "spu_name": "spu_name", "cid": "category_id",
    "bid": "brand_id", "status": "status", "model": "product_model",
    "developer_uid": "developer_id", "cg_uid": "purchase_staff_id",
    "cg_price": "purchase_price", "cg_delivery": "purchase_lead_time",
    "purchase_remark": "purchase_note", "create_uid": "creator_id",
    "create_time": "create_time",
}
PUBLIC_ROOT: tuple[str, ...] = (
    "code", "message", "errors", "request_id", "response_time", "response_count", "total_count", "data",
)


def validate_spu_products_response(raw: object) -> SpuProducts:
    """Check all fields of a captured successful business response."""
    if type(raw) is not dict or set(raw) != ROOT_KEYS:
        raise ContractError("difference", ["SPU 列表外层字段不符"])
    if type(raw["code"]) is not int or raw["code"] != 0 or raw["error_details"] != []:
        raise ContractError("difference", ["SPU 列表不是成功响应"])
    if type(raw["total"]) is not int or raw["total"] < 0 or type(raw["data"]) is not list:
        raise ContractError("difference", ["SPU 列表总数或列表结构不符"])
    if any(type(raw[k]) is not str for k in ("message", "request_id", "response_time")):
        raise ContractError("difference", ["SPU 列表外层文本类型不符"])
    for row in raw["data"]:
        if type(row) is not dict or set(row) != set(ITEM_MAP):
            raise ContractError("difference", ["SPU 列表条目缺键或含未知键"])
    try:
        parsed = SpuProducts.model_validate(deepcopy(raw))
        expected = []
        for row in raw["data"]:
            item = SpuProduct.model_validate(row)
            item_data = item.model_dump()
            if tuple(item_data) != tuple(ITEM_MAP.values()):
                raise ContractError("difference", ["SPU 列表条目 SDK 字段或顺序不符"])
            for name, mapped in ITEM_MAP.items():
                value = row[name]
                if name == "cg_price":
                    value = float(value)
                elif type(item_data[mapped]) is int and type(value) is str:
                    value = int(value)
                if type(item_data[mapped]) is not type(value) or item_data[mapped] != value:
                    raise ContractError("difference", ["SPU 列表值或类型不符: " + name])
            expected.append(item_data)
    except (ValidationError, ValueError, TypeError) as err:
        raise ContractError("difference", ["SPU 列表模型不能解析"]) from None
    output = parsed.model_dump()
    expected_count = len(expected)
    if tuple(output) != PUBLIC_ROOT or output["data"] != expected:
        raise ContractError("difference", ["SPU 列表公开封装不符"])
    if (output["code"], output["message"], output["errors"], output["request_id"], output["response_time"],
        output["response_count"], output["total_count"]) != (
            raw["code"], raw["message"], raw["error_details"], raw["request_id"], raw["response_time"],
            expected_count, max(raw["total"], expected_count),
    ):
        raise ContractError("difference", ["SPU 列表公开封装值或数量不符"])
    if json.loads(parsed.model_dump_json()) != output:
        raise ContractError("difference", ["SPU 列表 JSON 序列化结果不符"])
    return parsed
