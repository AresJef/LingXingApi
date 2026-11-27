"""AdsCampaignInvoices完整原文与公开输出契约；空页不代表记录结构覆盖。"""

from __future__ import annotations

from pydantic import BaseModel
from copy import deepcopy
import datetime
import json

from pydantic import TypeAdapter

from lingxingapi.finance.schema import AdsCampaignInvoice, AdsCampaignInvoices
from response_contract import ContractError, _validation_input

ENDPOINT = "finance.AdsCampaignInvoices"
ROOT_KEYS = frozenset({
    "code", "message", "error_details", "request_id", "response_time", "total", "data",
})
WIRE_FIELDS = {
    "invoice_id": "invoice_id",
    "campaign_id": "campaign_id",
    "campaign_name": "campaign_name",
    "ads_type": "ad_type",
    "origin": "source",
    "items": "items",
    "currency_icon": "currency_symbol",
    "price_type": "price_type",
    "cost_event_count": "event_count",
    "cost_per_unit": "cost_per_event",
    "cost_amount": "cost_amt",
    "other_allocation_fee": "other_allocation_amt",
}
APPROVED_IGNORED_WIRE_FIELDS = frozenset({"line_number"})



def _fail(message: str) -> None:
    raise ContractError("difference", [message]) from None


def _same(left: object, right: object) -> bool:
    """区分JSON整数、浮点数、布尔与字符串，不显示原始值。"""
    try:
        return json.dumps(left, sort_keys=True, ensure_ascii=False, allow_nan=False) == json.dumps(
            right, sort_keys=True, ensure_ascii=False, allow_nan=False,
        )
    except (TypeError, ValueError):
        return False


def _check_mapping() -> None:
    actual = {
        field.validation_alias or name: name
        for name, field in AdsCampaignInvoice.model_fields.items()
    }
    if actual != WIRE_FIELDS or list(actual) != list(WIRE_FIELDS):
        _fail("AdsCampaignInvoices模型偏离已确认的12字段映射或顺序")
    if any(not field.is_required() for field in AdsCampaignInvoice.model_fields.values()):
        _fail("AdsCampaignInvoices记录字段必填性不符")


def _check_serialization(parsed: AdsCampaignInvoices, expected: dict[str, object]) -> None:
    try:
        for by_alias in (False, True):
            for mode in ("python", "json"):
                dumped = parsed.model_dump(mode=mode, by_alias=by_alias, warnings="error")
                if not _same(dumped, expected):
                    _fail("AdsCampaignInvoices序列化字段、类型或值不符")
                if any(list(row) != list(WIRE_FIELDS.values()) for row in dumped["data"]):
                    _fail("AdsCampaignInvoices公开记录字段顺序不符")
            if not _same(json.loads(parsed.model_dump_json(by_alias=by_alias, warnings="error")), expected):
                _fail("AdsCampaignInvoices JSON序列化不符")
    except ContractError:
        raise
    except Exception as error:
        _fail("AdsCampaignInvoices序列化失败：" + type(error).__name__)


def validate_ads_campaign_invoices_output(raw: object) -> AdsCampaignInvoices:
    """完整公开输出经输入别名还原后复验，拒绝被转换掩盖的输出类型差异。"""
    _check_mapping()
    if type(raw) is not dict or set(raw) != set(AdsCampaignInvoices.model_fields):
        _fail("AdsCampaignInvoices公开外层字段不符")
    expected_types = {
        "code": int, "message": str, "errors": list, "request_id": str,
        "response_time": str, "response_count": int, "total_count": int,
        "data": list,
    }
    for name, expected_type in expected_types.items():
        if type(raw[name]) is not expected_type:
            _fail("AdsCampaignInvoices公开元信息类型不符：" + name)
    for index, row in enumerate(raw["data"]):
        if type(row) is not dict or set(row) != set(WIRE_FIELDS.values()):
            _fail(f"AdsCampaignInvoices.data[{index}]公开字段不符")
        for name, value in row.items():
            expected_type = (
                list if name == "items" else int if name == "event_count"
                else float if name in {"cost_per_event", "cost_amt", "other_allocation_amt"}
                else str
            )
            if type(value) is not expected_type:
                _fail(f"AdsCampaignInvoices.data[{index}]公开类型不符：" + name)
            if name == "items" and any(type(item) is not str for item in value):
                _fail(f"AdsCampaignInvoices.data[{index}].items公开元素类型不符")
    if type(raw["code"]) is not int or raw["code"] != 0:
        _fail("AdsCampaignInvoices公开输出不是成功响应")
    for name in ("response_count", "total_count"):
        if type(raw[name]) is not int or raw[name] < 0:
            _fail("AdsCampaignInvoices公开数量类型或值不符：" + name)
    if raw["response_count"] != len(raw["data"]) or raw["total_count"] < len(raw["data"]):
        _fail("AdsCampaignInvoices公开数量与完整记录不符")
    try:
        parsed = AdsCampaignInvoices.model_validate(_validation_input(deepcopy(raw), AdsCampaignInvoices))
    except Exception as error:
        _fail("AdsCampaignInvoices公开输出无法还原：" + type(error).__name__)
    _check_serialization(parsed, raw)
    return parsed


def validate_ads_campaign_invoices_response(
    raw: object, model: type[BaseModel] = AdsCampaignInvoices, *, direction: str = "input",
) -> AdsCampaignInvoices:
    """按完整Schema转换值，独立检查所有wire键、记录、数量与输出。"""
    if model is not AdsCampaignInvoices:
        raise ContractError("input_error", ["AdsCampaignInvoices登记Schema不符"])
    if direction == "output":
        return validate_ads_campaign_invoices_output(raw)
    if direction != "input":
        raise ContractError("input_error", ["未知核验方向"])
    if type(raw) is not dict or set(raw) != ROOT_KEYS:
        _fail("AdsCampaignInvoices原始外层缺失或出现未知字段")
    _check_mapping()
    if type(raw["data"]) is not list:
        _fail("AdsCampaignInvoices原始data不是列表")
    expected_rows = []
    for index, row in enumerate(raw["data"]):
        if type(row) is not dict or set(row) != set(WIRE_FIELDS) | APPROVED_IGNORED_WIRE_FIELDS:
            _fail(f"AdsCampaignInvoices.data[{index}]字段缺失或出现未知字段")
        try:
            expected_rows.append(AdsCampaignInvoice.model_validate(deepcopy(row)).model_dump(warnings="error"))
        except Exception as error:
            _fail(f"AdsCampaignInvoices.data[{index}]不符合完整Schema：" + type(error).__name__)
    lower = datetime.datetime.now().replace(microsecond=0)
    try:
        parsed = AdsCampaignInvoices.model_validate(deepcopy(raw))
        dumped = parsed.model_dump(warnings="error")
        total = TypeAdapter(AdsCampaignInvoices.model_fields["total_count"].rebuild_annotation()).validate_python(raw["total"])
    except Exception as error:
        _fail("AdsCampaignInvoices完整响应无法解析：" + type(error).__name__)
    upper = datetime.datetime.now().replace(microsecond=0)
    if parsed.code != 0:
        _fail("AdsCampaignInvoices不是成功业务响应")
    if total < 0 or total < len(expected_rows):
        _fail("AdsCampaignInvoices原始total为负数或小于本页条数")
    if parsed.total_count != total or parsed.response_count != len(expected_rows):
        _fail("AdsCampaignInvoices完整分页数量不符")
    if not _same(dumped["data"], expected_rows):
        _fail("AdsCampaignInvoices完整记录映射或转换不符")
    for name, wire_name, default in (
        ("message", "message", "success"),
        ("errors", "error_details", []),
        ("request_id", "request_id", ""),
    ):
        try:
            value = TypeAdapter(AdsCampaignInvoices.model_fields[name].rebuild_annotation()).validate_python(raw[wire_name])
        except Exception as error:
            _fail("AdsCampaignInvoices元信息无法解析：" + name + "/" + type(error).__name__)
        if not _same(dumped[name], default if value is None else value):
            _fail("AdsCampaignInvoices元信息映射不符：" + name)
    if raw["response_time"] is None:
        try:
            generated = datetime.datetime.strptime(parsed.response_time, "%Y-%m-%d %H:%M:%S")
        except (TypeError, ValueError):
            _fail("AdsCampaignInvoices默认响应时间格式不符")
        if not min(lower, upper) <= generated <= max(lower, upper):
            _fail("AdsCampaignInvoices默认响应时间不在解析窗口")
    else:
        value = TypeAdapter(AdsCampaignInvoices.model_fields["response_time"].rebuild_annotation()).validate_python(raw["response_time"])
        if not _same(parsed.response_time, value):
            _fail("AdsCampaignInvoices响应时间转换不符")
    _check_serialization(parsed, dumped)
    validate_ads_campaign_invoices_output(dumped)
    return parsed
