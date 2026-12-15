"""Settlements-specific complete page contract; preserve the original two-layer SDK output."""

from __future__ import annotations

from collections.abc import Collection
from pydantic import BaseModel
from copy import deepcopy
import datetime
import json
import re

from pydantic import TypeAdapter, ValidationError

from lingxingapi.finance.schema import Settlement, Settlements
from response_contract import ContractError, _validation_input, contract_issues, expected_response_message

ENDPOINT = "finance.Settlements"
IGNORED_RECORD_KEYS = frozenset({"customerCountryCode"})
PAGE_KEYS = frozenset(
    {
        "records",
        "total",
        "size",
        "current",
        "pages",
        "orders",
        "optimizeCountSql",
        "hitCount",
        "countId",
        "maxLimit",
        "searchCount",
    }
)
WIRE_FIELDS = {
    field.validation_alias or name: name
    for name, field in Settlement.model_fields.items()
}
ADAPTERS = {
    name: TypeAdapter(field.rebuild_annotation())
    for name, field in Settlement.model_fields.items()
}


def fail(message: str) -> None:
    raise ContractError("difference", [message])


def same(left: object, right: object) -> bool:
    """JSON form also distinguishes integer and floating-point public examples."""
    return json.dumps(
        left, sort_keys=True, ensure_ascii=False, allow_nan=False
    ) == json.dumps(right, sort_keys=True, ensure_ascii=False, allow_nan=False)


def check_object(
    value: object,
    model: type[BaseModel],
    prefix: str,
    ignored: Collection[str]=frozenset(),
) -> None:
    if type(value) is not dict:
        fail(prefix + "必须为对象")
    keys = {f.validation_alias or name for name, f in model.model_fields.items()}
    if keys - set(value) or set(value) - keys - ignored:
        fail(prefix + "建模字段缺失或出现未知字段")


def check_record(row: object, prefix: str) -> None:
    from lingxingapi.finance import schema

    check_object(row, Settlement, prefix, IGNORED_RECORD_KEYS)
    for key, model in (
        ("sale", schema.SettlementIncome),
        ("refund", schema.SettlementRefund),
        ("pay", schema.SettlementExpense),
        ("transfer", schema.SettlementTransfer),
    ):
        check_object(row[key], model, prefix + "." + key)
    if row["accountInfo"] is not None:
        check_object(
            row["accountInfo"], schema.SettlementAccountInfo, prefix + ".accountInfo"
        )
    if type(row["reconciliationResultMap"]) is not dict:
        fail(prefix + ".reconciliationResultMap必须为对象")
    for _key, value in row["reconciliationResultMap"].items():
        check_object(
            value,
            schema.SettlementReconciliation,
            prefix + ".reconciliationResultMap.<month>",
        )


def validate_settlements_output(raw: object) -> Settlements:
    """Validate public data:list[Settlement] through the unchanged flattening model."""
    if type(raw) is not dict or type(raw.get("message")) is not str:
        fail("公开输出 message 必须为字符串")
    issues = contract_issues(raw, Settlements, direction="output")
    # Required Optional accountInfo is legitimately null; its sparse object coverage is tracked separately.
    issues = [
        item
        for item in issues
        if not re.fullmatch(
            r"\$\.data\[\d+\]\.settlement_account_info: 覆盖不足，null 无法观察嵌套模型字段",
            item,
        )
    ]
    if type(raw) is dict and raw.get("data") == []:
        issues = [
            item
            for item in issues
            if item != "$.data: 覆盖不足，空列表无法观察元素结构"
        ]
    if issues:
        raise ContractError("difference", issues)
    try:
        view = _validation_input(deepcopy(raw), Settlements)
        view["data"] = {"records": view["data"], "total": raw["total_count"]}
        parsed = Settlements.model_validate(view)
    except Exception as error:
        fail("Settlements公开输出无法还原为原有展平输入：" + type(error).__name__)
    if not same(parsed.model_dump(), raw):
        fail("Settlements公开输出类型、数量或字段值不符")
    return parsed


def validate_settlements_response(
    raw: object,
    model: type[Settlements]=Settlements,
    *,
    direction: str="input",
) -> Settlements:
    """Check every page/record without changing raw or borrowing another endpoint's exceptions."""
    if model is not Settlements:
        raise ContractError("input_error", ["Settlements登记Schema不符"])
    if direction == "output":
        return validate_settlements_output(raw)
    if direction != "input":
        raise ContractError("input_error", ["未知核验方向"])
    if type(raw) is not dict or set(raw) != {"code", "msg", "data"}:
        fail("Settlements原文外层必须为code、msg、data")
    if type(raw["code"]) is not int or raw["code"] != 0:
        fail("Settlements不是成功业务响应")
    expected_message = expected_response_message(raw["msg"])
    page = raw["data"]
    if type(page) is not dict or set(page) != PAGE_KEYS:
        fail("Settlements.data分页对象缺失或出现未知字段")
    if type(page["records"]) is not list:
        fail("Settlements.data.records必须为完整列表")
    for key in ("total", "size", "current", "pages"):
        if type(page[key]) is not int or page[key] < 0:
            fail("Settlements.data." + key + "类型或数值不符")
    if page["current"] == 0:
        fail("Settlements包装页号必须大于0")
    if page["size"] == 0:
        if page["records"] != [] or page["pages"] != 0:
            fail("Settlements零size仅限已观察的空列表、零pages结构")
    elif page["pages"] != (page["total"] + page["size"] - 1) // page["size"]:
        fail("Settlements包装pages与total/size不符")
    if len(page["records"]) > page["size"] or len(page["records"]) > page["total"]:
        fail("Settlements包装条数不符")
    if page["orders"] != [] or type(page["orders"]) is not list:
        fail("Settlements.orders出现尚未验证的非空结构")
    for key in ("optimizeCountSql", "hitCount", "searchCount"):
        if type(page[key]) is not bool:
            fail("Settlements.data." + key + "必须为布尔值")
    for key in ("countId", "maxLimit"):
        if page[key] is not None:
            fail("Settlements.data." + key + "出现尚未验证的非null结构")
    expected = []
    for index, row in enumerate(page["records"]):
        prefix = "$.data.records[" + str(index) + "]"
        check_record(row, prefix)
        values = {}
        for key, name in WIRE_FIELDS.items():
            try:
                value = ADAPTERS[name].validate_python(row[key])
                values[name] = ADAPTERS[name].dump_python(value, warnings="error")
            except (ValidationError, TypeError, ValueError):
                fail(prefix + "." + key + "不符合已确认字段类型")
        # Independently check the approved month-key normalization; do not change wire.
        from rstimes import parse_str as parse
        from lingxingapi import utils

        normalized = {}
        for key, value in values["reconciliation_result_map"].items():
            target = parse(key, default=utils.DEFAULT_DATE).strftime("%Y-%m-%d")
            if target in normalized:
                fail(prefix + ".reconciliationResultMap月份规范化冲突")
            normalized[target] = value
        values["reconciliation_result_map"] = normalized
        expected.append(values)
    lower = datetime.datetime.now().replace(microsecond=0)
    try:
        parsed = Settlements.model_validate(deepcopy(raw))
        dumped = parsed.model_dump()
    except Exception as error:
        fail("Settlements解析失败：" + type(error).__name__)
    upper = datetime.datetime.now().replace(microsecond=0)
    if not same(dumped["data"], expected):
        fail("Settlements完整记录的字段转换或序列化不符")
    if (
        parsed.code != 0
        or parsed.message != expected_message
        or dumped["message"] != expected_message
        or parsed.errors != []
        or parsed.request_id != ""
        or parsed.response_count != len(expected)
        or parsed.total_count != page["total"]
    ):
        fail("Settlements原有默认元信息或展平数量行为不符")
    try:
        generated = datetime.datetime.strptime(
            parsed.response_time, "%Y-%m-%d %H:%M:%S"
        )
    except (TypeError, ValueError):
        fail("Settlements默认生成响应时间格式不符")
    if not min(lower, upper) <= generated <= max(lower, upper):
        fail("Settlements默认响应时间不在本次解析窗口")
    for alias in (False, True):
        for mode in ("python", "json"):
            view = parsed.model_dump(mode=mode, by_alias=alias, warnings="error")
            if not same(view, dumped):
                fail("Settlements不同dump模式的公开值不一致")
    if not same(json.loads(parsed.model_dump_json()), dumped):
        fail("Settlements JSON输出不一致")
    validate_settlements_output(dumped)
    return parsed
