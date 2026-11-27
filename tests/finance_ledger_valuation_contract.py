"""LedgerValuation 完整原文、分页、所有记录及公开输出的独立契约。

原文保留 success 和七个分页辅助项；它们不增加到公开业务模型。
空页仅证明当前包装与计数有效，不表示记录结构获得非空覆盖。
"""

from __future__ import annotations

from pydantic import BaseModel
from copy import deepcopy
import datetime
import json

from lingxingapi.finance.schema import LedgerValuation, LedgerValuationItem
from response_contract import ContractError, _validation_input, contract_issues

ENDPOINT = "finance.LedgerValuation"
ROOT_KEYS = frozenset({"code", "msg", "success", "traceId", "data"})
PAGE_KEYS = frozenset({
    "records", "total", "size", "current", "pages", "orders",
    "optimize_count_sql", "hit_count", "search_count",
})
WIRE_FIELDS = {
    "unique_key": "uid",
    "serial_number": "serial_number",
    "shop_name": "seller_name",
    "wh_name": "warehouse_name",
    "sales_platform": "sales_platform",
    "msku": "msku",
    "sku": "lsku",
    "disposition_type": "disposition",
    "business_type": "transaction_type_code",
    "business_type_desc": "transaction_type",
    "business_number": "transaction_number",
    "reason": "transaction_reason",
    "origin_account": "source_reference",
    "stream_date": "transaction_date",
    "settlement_date": "settlement_date",
    "cost_source": "cost_source",
    "change_quantity": "balance_qty_chg",
    "change_purchase_unit_price": "purchase_unit_price_chg",
    "change_purchase_amount": "purchase_amt_chg",
    "change_logistics_unit_price": "logistics_unit_price_chg",
    "change_logistics_amount": "logistics_amt_chg",
    "change_other_unit_price": "other_unit_price_chg",
    "change_other_amount": "other_amt_chg",
    "balance_quantity": "balance_qty",
    "balance_purchase_unit_price": "purchase_unit_price",
    "balance_purchase_amount": "purchase_amt",
    "balance_logistics_unit_price": "logistics_unit_price",
    "balance_logistics_amount": "logistics_amt",
    "balance_other_unit_price": "other_unit_price",
    "balance_other_amount": "other_amt",
    "source_data_time": "source_update_time",
    "data_version": "data_version",
}
BLANK_FIELDS = frozenset({"settlement_date", "sales_platform"})
CHANGE_FIELDS = frozenset(key for key in WIRE_FIELDS if key.startswith("change_"))
OPTIONAL_FIELDS = BLANK_FIELDS | CHANGE_FIELDS
REQUIRED_FIELDS = frozenset(WIRE_FIELDS) - OPTIONAL_FIELDS


def _fail(message: str) -> None:
    raise ContractError("difference", [message])


def _same(left: object, right: object) -> bool:
    """JSON 比较同时区分公开整数、布尔、浮点数与字符串。"""
    try:
        return json.dumps(left, sort_keys=True, ensure_ascii=False, allow_nan=False) == json.dumps(
            right, sort_keys=True, ensure_ascii=False, allow_nan=False,
        )
    except (TypeError, ValueError):
        return False


def _check_mapping() -> None:
    actual = {
        field.validation_alias or name: name
        for name, field in LedgerValuationItem.model_fields.items()
    }
    if actual != WIRE_FIELDS or list(actual) != list(WIRE_FIELDS):
        _fail("LedgerValuation模型偏离已确认的32字段映射或顺序")
    for key in OPTIONAL_FIELDS:
        default = LedgerValuationItem.model_fields[WIRE_FIELDS[key]].default
        expected = "" if key in BLANK_FIELDS else 0 if key == "change_quantity" else 0.0
        if not _same(default, expected):
            _fail("LedgerValuation模型默认值不符")
    if any(field.is_required() != (key in REQUIRED_FIELDS)
           for key, name in WIRE_FIELDS.items()
           for field in [LedgerValuationItem.model_fields[name]]):
        _fail("LedgerValuation模型字段必填性不符")


def _check_serialization(parsed: LedgerValuation, expected: dict[str, object]) -> None:
    try:
        for by_alias in (False, True):
            for mode in ("python", "json"):
                actual = parsed.model_dump(by_alias=by_alias, mode=mode, warnings="error")
                if not _same(actual, expected):
                    _fail("LedgerValuation不同dump模式的字段、类型或值不符")
                if any(list(row) != list(WIRE_FIELDS.values()) for row in actual["data"]):
                    _fail("LedgerValuation公开记录字段顺序不符")
            if not _same(json.loads(parsed.model_dump_json(by_alias=by_alias, warnings="error")), expected):
                _fail("LedgerValuation JSON序列化不符")
    except ContractError:
        raise
    except Exception as error:
        _fail("LedgerValuation序列化失败：" + type(error).__name__)


def validate_ledger_valuation_output(raw: object) -> LedgerValuation:
    """核验完整公开字典；将展平列表还原包装后经完整模型再次验证。"""
    _check_mapping()
    if type(raw) is dict and type(raw.get("data")) is list:
        for row in raw["data"]:
            if type(row) is not dict or set(row) != set(WIRE_FIELDS.values()):
                _fail("LedgerValuation公开记录字段缺失或出现未知字段")
    issues = contract_issues(raw, LedgerValuation, direction="output")
    if type(raw) is dict:
        if type(raw.get("code")) is int and raw["code"] == 0 and raw.get("errors") == []:
            issues = [issue for issue in issues if issue != "$.errors: 覆盖不足，空列表无法观察元素结构"]
        if raw.get("data") == []:
            issues = [issue for issue in issues if issue != "$.data: 覆盖不足，空列表无法观察元素结构"]
    if issues:
        raise ContractError("difference", issues)
    if type(raw["code"]) is not int or raw["code"] != 0 or type(raw["errors"]) is not list or raw["errors"] != []:
        _fail("LedgerValuation公开输出不是成功响应")
    for name in ("response_count", "total_count"):
        if type(raw[name]) is not int or raw[name] < 0:
            _fail("LedgerValuation公开数量类型或值不符：" + name)
    if raw["response_count"] != len(raw["data"]) or raw["total_count"] < len(raw["data"]):
        _fail("LedgerValuation公开数量与完整记录不符")
    try:
        view = _validation_input(deepcopy(raw), LedgerValuation)
        view["data"] = {"records": view["data"], "total": raw["total_count"]}
        parsed = LedgerValuation.model_validate(view)
    except Exception as error:
        _fail("LedgerValuation公开输出无法还原：" + type(error).__name__)
    _check_serialization(parsed, raw)
    return parsed


def validate_ledger_valuation_response(
    raw: object, model: type[BaseModel] = LedgerValuation, *, direction: str = "input",
) -> LedgerValuation:
    """核验本接口原文，不借通用Schema成功放宽缺键、未知键或技术包装。"""
    if model is not LedgerValuation:
        raise ContractError("input_error", ["LedgerValuation登记Schema不符"])
    if direction == "output":
        return validate_ledger_valuation_output(raw)
    if direction != "input":
        raise ContractError("input_error", ["未知核验方向"])
    if type(raw) is not dict or set(raw) != ROOT_KEYS:
        _fail("LedgerValuation外层缺失或出现未知字段")
    if type(raw["code"]) is not int or raw["code"] != 0 or raw["success"] is not True:
        _fail("LedgerValuation不是成功业务响应")
    page = raw["data"]
    if type(page) is not dict or set(page) != PAGE_KEYS:
        _fail("LedgerValuation分页对象缺失或出现未知字段")
    if type(page["records"]) is not list:
        _fail("LedgerValuation.records必须为完整列表")
    for key in ("total", "size", "current", "pages"):
        if type(page[key]) is not int or page[key] < 0:
            _fail("LedgerValuation分页整数不符：" + key)
    if page["size"] <= 0 or page["current"] <= 0:
        _fail("LedgerValuation分页size/current出现未验证的零值")
    if page["pages"] != (page["total"] + page["size"] - 1) // page["size"]:
        _fail("LedgerValuation分页数量关系不符")
    if len(page["records"]) > page["size"] or len(page["records"]) > page["total"]:
        _fail("LedgerValuation返回数量超过分页包装范围")
    if type(page["orders"]) is not list or page["orders"] != []:
        _fail("LedgerValuation.orders出现未验证的非空结构")
    for key in ("optimize_count_sql", "hit_count", "search_count"):
        if type(page[key]) is not bool:
            _fail("LedgerValuation分页标志类型不符：" + key)
    _check_mapping()
    expected_rows = []
    for index, row in enumerate(page["records"]):
        if type(row) is not dict or not REQUIRED_FIELDS <= set(row) or not set(row) <= set(WIRE_FIELDS):
            _fail(f"LedgerValuation.records[{index}]字段缺失或出现未知字段")
        try:
            # 使用完整记录模型，保留所有 field/model validators，包括缺字段默认值与显式null转换。
            # 不在原文业务值前置精确Python类型、枚举或库存平衡约束。
            expected_rows.append(LedgerValuationItem.model_validate(deepcopy(row)).model_dump(warnings="error"))
        except Exception as error:
            _fail(f"LedgerValuation.records[{index}]不符合完整Schema：" + type(error).__name__)
    lower = datetime.datetime.now().replace(microsecond=0)
    try:
        parsed = LedgerValuation.model_validate(deepcopy(raw))
        dump = parsed.model_dump(warnings="error")
    except Exception as error:
        _fail("LedgerValuation解析失败：" + type(error).__name__)
    upper = datetime.datetime.now().replace(microsecond=0)
    if not _same(dump["data"], expected_rows):
        _fail("LedgerValuation完整记录转换或序列化不符")
    # 元信息同样沿完整Schema允许域转换；单独解析只提供已确认的空包装。
    try:
        metadata = LedgerValuation.model_validate({
            "code": raw["code"], "msg": deepcopy(raw["msg"]),
            "traceId": deepcopy(raw["traceId"]), "data": {"records": [], "total": 0},
        })
    except Exception as error:
        _fail("LedgerValuation原文元信息不符合完整Schema：" + type(error).__name__)
    if (
        parsed.code != 0 or parsed.message != metadata.message
        or parsed.request_id != metadata.request_id or parsed.errors != []
        or type(parsed.response_count) is not int or parsed.response_count != len(expected_rows)
        or type(parsed.total_count) is not int or parsed.total_count != page["total"]
    ):
        _fail("LedgerValuation元信息或展平数量不符")
    try:
        generated = datetime.datetime.strptime(parsed.response_time, "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        _fail("LedgerValuation默认响应时间格式不符")
    if not min(lower, upper) <= generated <= max(lower, upper):
        _fail("LedgerValuation默认响应时间不在本次解析窗口")
    _check_serialization(parsed, dump)
    validate_ledger_valuation_output(dump)
    return parsed
