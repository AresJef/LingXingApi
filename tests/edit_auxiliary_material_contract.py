"""Endpoint-only contracts for the sixteen captured EditAuxiliaryMaterial writes."""
from __future__ import annotations

import json
import re
from typing import NoReturn

from pydantic import ValidationError

from lingxingapi.base.api import BaseAPI
from lingxingapi.errors import InternalServerError
from lingxingapi.product.route import EDIT_AUXILIARY_MATERIAL
from lingxingapi.product.schema import EditAuxiliaryMaterialResult
from response_contract import ContractError

LABELS: tuple[str, ...] = (
    "A-create-full", "A-omit-optionals", "A-restore-nonzero", "A-explicit-zero-empty",
    "B-create-full-quote", "B-create-without-product-urls", "B-create-tax-two-decimals-no-urls",
    "B-nested-omit-url-note-tax", "B-omit-all-quotes", "B-restore-known-quote",
    "B-explicit-clear-quotes", "A-positive-edit", "A-raw-one-duty", "A-public-omits-duty",
    "C-minimal-same-name", "A-raw-clear-duty",
)
SCENARIOS: dict[str, str] = {label: f"EditAuxiliaryMaterial[{label}]" for label in LABELS}
_DETAILS: dict[str, str] = {
    "B-create-full-quote": "采购链接错误，请检查链接是否正确",
    "B-create-without-product-urls": "5.125 不是两位小数",
}
EXPECTED_CODES: dict[str, int] = {label: 500 if label in _DETAILS else 0 for label in LABELS}
CREATES: frozenset[str] = frozenset(("A-create-full", "B-create-tax-two-decimals-no-urls", "C-minimal-same-name"))
_ROOT: frozenset[str] = frozenset(("code", "message", "error_details", "request_id", "response_time", "data", "total"))
_SCALARS: dict[str, str] = {
    "cg_price": "purchase_price", "cg_product_height": "aux_height", "cg_product_length": "aux_length",
    "cg_product_net_weight": "aux_net_weight", "cg_product_width": "aux_width",
}
_INITIAL: tuple[float, ...] = (5.4, 4.3, 2.1, 12.5, 3.2)
_UPDATED: tuple[float, ...] = (9.6, 8.3, 6.1, 21.75, 7.2)
_SCALAR_SCENARIOS: dict[str, tuple[float, ...]] = {
    **dict.fromkeys(("A-create-full", "A-restore-nonzero"), _INITIAL),
    "A-explicit-zero-empty": (0.0,) * 5,
    **dict.fromkeys(("A-positive-edit", "A-raw-one-duty", "A-public-omits-duty", "A-raw-clear-duty"), _UPDATED),
}
_EMPTY_QUOTES: frozenset[str] = frozenset((
    "A-explicit-zero-empty", "B-explicit-clear-quotes", "A-positive-edit", "A-raw-one-duty",
    "A-public-omits-duty", "A-raw-clear-duty",
))
_NONEMPTY_QUOTES: frozenset[str] = frozenset((
    *_DETAILS, "B-create-tax-two-decimals-no-urls", "B-nested-omit-url-note-tax", "B-restore-known-quote",
))
_CNY_TIERS: list[dict[str, int | float]] = [{"moq": 1, "price_with_tax": 1.23}, {"moq": 10, "price_with_tax": 0.97}]
_USD_TIERS: list[dict[str, int | float]] = [{"moq": 2, "price_with_tax": 2.7}]


def _fail(reason: str) -> NoReturn:
    raise ContractError("difference", ["EditAuxiliaryMaterial：" + reason]) from None


def _nonempty(value: object) -> bool:
    return type(value) is str and bool(value) and value == value.strip()


def _integer(value: object) -> bool:
    return type(value) is int and value > 0


def _quote_arguments(items: object, label: str) -> list[dict[str, object]]:
    if label in _EMPTY_QUOTES:
        if type(items) is not list or items:
            _fail("应为显式空报价列表")
        return []
    if type(items) is not list or len(items) != 1 or type(quote := items[0]) is not dict:
        _fail("单供应商报价条数结构不符")
    short = label == "B-nested-omit-url-note-tax"
    has_urls = label == "B-create-full-quote"
    keys = {"erp_supplier_id", "is_primary", "quotes"}
    if not short:
        keys.add("quote_remark")
    if has_urls:
        keys.add("supplier_product_url")
    if (set(quote) != keys or not _integer(quote["erp_supplier_id"])
            or type(quote["is_primary"]) is not int or quote["is_primary"] != 1
            or (not short and not _nonempty(quote["quote_remark"]))):
        _fail("供应商报价字段、权限或备注类型不符")
    prices = quote["quotes"]
    rate = 0 if short else 5.125 if label in _DETAILS else 5.12
    expected = [{"currency": "CNY", "is_tax": 1, "step_prices": _CNY_TIERS, "tax_rate": rate}]
    if not short:
        expected.append({"currency": "USD", "is_tax": 0, "step_prices": _USD_TIERS, "tax_rate": 0})
    if type(prices) is not list or prices != expected:
        _fail("币种、税率或阶梯报价差异")
    if any(type(row["is_tax"]) is not int or type(row["tax_rate"]) is not type(reference["tax_rate"])
           or any(type(tier["moq"]) is not int or type(tier["price_with_tax"]) is not float for tier in row["step_prices"])
           for row, reference in zip(prices, expected, strict=True)):
        _fail("币种、税率或阶梯报价字段类型差异")
    args: dict[str, object] = {"supplier_id": quote["erp_supplier_id"], "is_primary": quote["is_primary"]}
    args["quotes"] = [{"currency_code": row["currency"], "is_tax_inclusive": row["is_tax"],
                       "price_tiers": row["step_prices"], **({"tax_rate": row["tax_rate"]} if row["tax_rate"] else {})}
                      for row in prices]
    if not short:
        args["quote_note"] = quote["quote_remark"]
    if has_urls:
        urls = quote["supplier_product_url"]
        if type(urls) is not list or len(urls) != 2 or any(
            not _nonempty(url) or not url.startswith("https://") or ".invalid/" not in url
            for url in urls
        ):
            _fail("拒绝案例应仅保留原合成采购链接")
        args["product_urls"] = urls
    return [args]


def validate_edit_auxiliary_material_request(raw: object, *, label: str) -> dict[str, object]:
    """Validate the exact captured request shape and project it to public SDK kwargs."""
    if label not in LABELS or type(raw) is not dict:
        _fail("需要明确请求场景和业务对象")
    keys = {"sku", "product_name"}
    scalar = _SCALAR_SCENARIOS.get(label)
    if scalar is not None:
        keys.update((*_SCALARS, "remark"))
    if label in _EMPTY_QUOTES or label in _NONEMPTY_QUOTES:
        keys.add("supplier_quote")
    if label in {"A-raw-one-duty", "A-raw-clear-duty"}:
        keys.add("product_duty_uids")
    if set(raw) != keys or not all(_nonempty(raw[key]) for key in ("sku", "product_name")):
        _fail("请求 wire 字段或类型不符")
    args: dict[str, object] = {"aux_sku": raw["sku"], "aux_name": raw["product_name"]}
    if scalar is not None:
        for (wire, name), value in zip(_SCALARS.items(), scalar, strict=True):
            if type(raw[wire]) is not float or raw[wire] != value:
                _fail("尺寸、净重或采购成本与已确认场景不符")
            args[name] = raw[wire]
        if (raw["remark"] != "" if label == "A-explicit-zero-empty" else not _nonempty(raw["remark"])):
            _fail("备注的空值或非空保持不符")
        args["aux_note"] = raw["remark"]
    if "supplier_quote" in keys:
        args["supplier_quotes"] = _quote_arguments(raw["supplier_quote"], label)
    if "product_duty_uids" in keys:
        ids = raw["product_duty_uids"]
        if type(ids) is not list or len(ids) != int(label == "A-raw-one-duty") or not all(_integer(i) for i in ids):
            _fail("负责人 ID 的空列表或赋值形状不符")
        args["operator_ids"] = ids
    return args


class _ResponseBoundary:
    _code1_routes: tuple[str, ...] = ()


def validate_edit_auxiliary_material_response(raw: object, *, scenario: str) -> EditAuxiliaryMaterialResult | None:
    """Verify the complete observed response and its real public SDK result or exception."""
    label = next((key for key, name in SCENARIOS.items() if name == scenario), None)
    if label is None:
        raise ContractError("input_error", ["EditAuxiliaryMaterial 必须指定已登记场景"])
    if (type(raw) is not dict or set(raw) != _ROOT or type(raw["code"]) is not int
            or raw["code"] != EXPECTED_CODES[label] or type(raw["total"]) is not int or raw["total"] != 0
            or not _nonempty(raw["request_id"]) or not _nonempty(raw["response_time"])
            or type(data := raw["data"]) is not dict or not _nonempty(data.get("sku"))):
        _fail("响应根字段、类型、业务码或数量不符")

    if label in _DETAILS:
        detail = raw["error_details"]
        if (set(data) != {"product_id", "sku"} or type(data["product_id"]) is not int or data["product_id"] != 0
                or raw["message"] != "内部错误" or type(detail) is not str
                or re.fullmatch(re.escape(_DETAILS[label]) + r" \[请求码:[0-9A-F]{6}\]", detail) is None):
            _fail("真实 URL/税率拒绝的原始明细或结构不符")
        try:
            BaseAPI._handle_response_data(_ResponseBoundary(), EDIT_AUXILIARY_MATERIAL,
                                          json.dumps(raw, ensure_ascii=False).encode(), False)
        except InternalServerError as exc:
            if detail in str(exc) and "错误代码: 500" in str(exc):
                return None
        _fail("预期 SDK 内部错误未保留领星业务码与明细")

    if (raw["message"] != "success" or type(raw["error_details"]) is not list or raw["error_details"]
            or set(data) != {"product_id", "sku", "sku_identifier"} or data["sku_identifier"] != ""):
        _fail("成功响应字段、提示或原始空识别码不符")
    identity = data["product_id"]
    if label in CREATES:
        if type(identity) is not str or not identity.isascii() or not identity.isdigit() or int(identity) <= 0:
            _fail("新增原文应保留正整数数字字符串 ID")
    elif not _integer(identity):
        _fail("编辑原文应保留正整数 ID")
    try:
        model = EditAuxiliaryMaterialResult.model_validate(raw)
        dumped = model.model_dump(warnings="error")
        serialized = json.loads(model.model_dump_json(warnings="error"))
    except (ValidationError, TypeError, ValueError):
        _fail("SDK 响应校验或序列化失败（不输出原值）")
    expected = {
        "code": 0, "message": "success", "errors": [], "request_id": raw["request_id"],
        "response_time": raw["response_time"],
        "data": {"aux_id": int(identity), "aux_sku": data["sku"], "sku_identifier": ""},
    }
    if (dumped != expected or serialized != expected or tuple(dumped) != tuple(expected)
            or tuple(dumped["data"]) != tuple(expected["data"]) or type(model.data.aux_id) is not int):
        _fail("SDK 字段、顺序、类型或序列化值不符")
    return model
