"""AdsInvoiceDetail完整原文、精确无匹配占位及公开输出契约。"""
from __future__ import annotations

from pydantic import BaseModel
from copy import deepcopy
import datetime
import json

from pydantic import TypeAdapter
from lingxingapi.finance.schema import AdsInvoiceDetail, AdsInvoiceDetailData
from response_contract import ContractError

ENDPOINT = "finance.AdsInvoiceDetail"
ROOT_KEYS = frozenset({"code", "message", "error_details", "request_id", "response_time", "total", "data"})
WIRE_FIELDS = {
    "invoice_id": "invoice_id", "payment_method": "payment_method", "amount": "invoice_amt",
    "currency_code": "currency_code", "currency_icon": "currency_symbol", "address": "billing_address",
    "from_date": "billing_start_date", "to_date": "billing_end_date", "invoice_date": "invoice_date",
}


def _fail(message: str) -> None:
    raise ContractError("difference", ["AdsInvoiceDetail " + message]) from None


def _same(left: object, right: object) -> bool:
    try:
        return json.dumps(left, ensure_ascii=False, sort_keys=True, allow_nan=False) == json.dumps(right, ensure_ascii=False, sort_keys=True, allow_nan=False)
    except (ValueError, TypeError):
        return False


def _check_mapping() -> None:
    actual = {field.validation_alias or name: name for name, field in AdsInvoiceDetailData.model_fields.items()}
    if actual != WIRE_FIELDS or list(actual) != list(WIRE_FIELDS):
        _fail("模型偏离九字段映射或顺序")
    if any(not field.is_required() for field in AdsInvoiceDetailData.model_fields.values()) or not AdsInvoiceDetail.model_fields["data"].is_required():
        _fail("字段必填性不符")


def _check_serialization(parsed: AdsInvoiceDetail, expected: dict[str, object]) -> None:
    try:
        for alias in (False, True):
            for mode in ("python", "json"):
                output = parsed.model_dump(by_alias=alias, mode=mode, warnings="error")
                if not _same(output, expected):
                    _fail("序列化字段、类型或值不符")
                if output["data"] is not None and list(output["data"]) != list(WIRE_FIELDS.values()):
                    _fail("公开字段顺序不符")
            if not _same(json.loads(parsed.model_dump_json(by_alias=alias, warnings="error")), expected):
                _fail("JSON序列化不符")
    except ContractError:
        raise
    except Exception as error:
        _fail("序列化失败：" + type(error).__name__)


def validate_ads_invoice_detail_output(raw: object) -> AdsInvoiceDetail:
    """公开None通过精确占位还原复验；不将公开None作为合法原始data。"""
    _check_mapping()
    if type(raw) is not dict or set(raw) != set(AdsInvoiceDetail.model_fields):
        _fail("公开外层字段不符")
    for name, expected in {"code": int, "message": str, "errors": list, "request_id": str, "response_time": str, "response_count": int, "total_count": int}.items():
        if type(raw[name]) is not expected:
            _fail("公开元信息类型不符：" + name)
    if raw["code"] != 0:
        _fail("公开输出不是成功响应")
    empty = raw["data"] is None
    if raw["response_count"] != (0 if empty else 1) or (raw["total_count"] != 0 if empty else raw["total_count"] < 1):
        _fail("公开数量不符")
    if not empty:
        if type(raw["data"]) is not dict or set(raw["data"]) != set(WIRE_FIELDS.values()):
            _fail("公开业务字段不符")
        for name, value in raw["data"].items():
            if type(value) is not (float if name == "invoice_amt" else str):
                _fail("公开业务类型不符：" + name)
    source = {"code": raw["code"], "message": raw["message"], "error_details": deepcopy(raw["errors"]), "request_id": raw["request_id"], "response_time": raw["response_time"], "total": raw["total_count"], "data": {wire: None if empty else raw["data"][name] for wire, name in WIRE_FIELDS.items()}}
    try:
        parsed = AdsInvoiceDetail.model_validate(source)
    except Exception as error:
        _fail("公开输出无法还原：" + type(error).__name__)
    _check_serialization(parsed, raw)
    return parsed


def validate_ads_invoice_detail_response(
    raw: object,
    model: type[BaseModel] = AdsInvoiceDetail,
    *,
    direction: str = "input",
) -> AdsInvoiceDetail:
    """以完整Schema转换输入，独立核对所有键、映射、计数及默认序列化。"""
    if model is not AdsInvoiceDetail or direction not in {"input", "output"}:
        raise ContractError("input_error", ["AdsInvoiceDetail登记Schema或核验方向不符"])
    if direction == "output":
        return validate_ads_invoice_detail_output(raw)
    _check_mapping()
    if type(raw) is not dict or set(raw) != ROOT_KEYS:
        _fail("原始外层缺失或出现未知字段")
    row = raw["data"]
    if type(row) is not dict or set(row) != set(WIRE_FIELDS):
        _fail("原始业务对象缺失或出现未知字段")
    empty = all(value is None for value in row.values())
    lower = datetime.datetime.now().replace(microsecond=0)
    try:
        expected_data = None if empty else AdsInvoiceDetailData.model_validate(deepcopy(row)).model_dump(warnings="error")
        parsed = AdsInvoiceDetail.model_validate(deepcopy(raw))
        dumped = parsed.model_dump(warnings="error")
        total = TypeAdapter(AdsInvoiceDetail.model_fields["total_count"].rebuild_annotation()).validate_python(raw["total"])
    except Exception as error:
        _fail("完整响应无法解析：" + type(error).__name__)
    upper = datetime.datetime.now().replace(microsecond=0)
    if parsed.code != 0 or total < 0:
        _fail("成功业务状态或总数量不符")
    if parsed.response_count != (0 if empty else 1) or parsed.total_count != (0 if empty else max(total, 1)):
        _fail("完整响应数量不符")
    if not _same(dumped["data"], expected_data):
        _fail("完整记录映射或转换不符")
    for name, wire_name, default in (("message", "message", "success"), ("errors", "error_details", []), ("request_id", "request_id", "")):
        try:
            value = TypeAdapter(AdsInvoiceDetail.model_fields[name].rebuild_annotation()).validate_python(raw[wire_name])
        except Exception as error:
            _fail("元信息无法解析：" + name + "/" + type(error).__name__)
        if not _same(dumped[name], default if value is None else value):
            _fail("元信息映射不符：" + name)
    if raw["response_time"] is None:
        try:
            value = datetime.datetime.strptime(parsed.response_time, "%Y-%m-%d %H:%M:%S")
        except (TypeError, ValueError):
            _fail("默认响应时间格式不符")
        if not min(lower, upper) <= value <= max(lower, upper):
            _fail("默认响应时间不在解析窗口")
    else:
        value = TypeAdapter(AdsInvoiceDetail.model_fields["response_time"].rebuild_annotation()).validate_python(raw["response_time"])
        if not _same(value, dumped["response_time"]):
            _fail("响应时间映射不符")
    _check_serialization(parsed, dumped)
    validate_ads_invoice_detail_output(dumped)
    return parsed
