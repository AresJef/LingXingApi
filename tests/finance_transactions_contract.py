"""Transactions-specific complete page contract; preserve the original two-layer SDK output."""

from __future__ import annotations

from copy import deepcopy
import datetime
import json

from pydantic import TypeAdapter, ValidationError

from lingxingapi.finance.schema import Transaction, Transactions
from response_contract import ContractError, _validation_input, contract_issues, expected_response_message

ENDPOINT = "finance.Transactions"
IGNORED_RECORD_KEYS = frozenset(
    {
        "level1Index",
        "level2Index",
        "groupBeginDate",
        "groupEndDate",
        "taxWithholdingPeriodStartDate",
        "taxWithholdingPeriodEndDate",
    }
)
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
    for name, field in Transaction.model_fields.items()
}
ADAPTERS = {
    name: TypeAdapter(field.rebuild_annotation())
    for name, field in Transaction.model_fields.items()
}


def fail(message: str) -> None:
    raise ContractError("difference", [message])


def same(left: object, right: object) -> bool:
    """JSON form also distinguishes integer and floating-point public examples."""
    return json.dumps(
        left, sort_keys=True, ensure_ascii=False, allow_nan=False
    ) == json.dumps(right, sort_keys=True, ensure_ascii=False, allow_nan=False)


def validate_transactions_output(raw: object) -> Transactions:
    """Validate public data:list[Transaction] through the unchanged flattening model."""
    if type(raw) is not dict or type(raw.get("message")) is not str:
        fail("公开输出 message 必须为字符串")
    issues = contract_issues(raw, Transactions, direction="output")
    if type(raw) is dict and raw.get("data") == []:
        issues = [
            item
            for item in issues
            if item != "$.data: 覆盖不足，空列表无法观察元素结构"
        ]
    if issues:
        raise ContractError("difference", issues)
    try:
        view = _validation_input(deepcopy(raw), Transactions)
        view["data"] = {"records": view["data"], "total": raw["total_count"]}
        parsed = Transactions.model_validate(view)
    except Exception as error:
        fail("Transactions公开输出无法还原为原有展平输入：" + type(error).__name__)
    if not same(parsed.model_dump(), raw):
        fail("Transactions公开输出类型、数量或字段值不符")
    return parsed


def validate_transactions_response(
    raw: object,
    model: type[Transactions]=Transactions,
    *,
    direction: str="input",
) -> Transactions:
    """Check every page/record without changing raw or borrowing another endpoint's exceptions."""
    if model is not Transactions:
        raise ContractError("input_error", ["Transactions登记Schema不符"])
    if direction == "output":
        return validate_transactions_output(raw)
    if direction != "input":
        raise ContractError("input_error", ["未知核验方向"])
    if type(raw) is not dict or set(raw) != {"code", "msg", "data"}:
        fail("Transactions原文外层必须为code、msg、data")
    if type(raw["code"]) is not int or raw["code"] != 0:
        fail("Transactions不是成功业务响应")
    expected_message = expected_response_message(raw["msg"])
    page = raw["data"]
    if type(page) is not dict or set(page) != PAGE_KEYS:
        fail("Transactions.data分页对象缺失或出现未知字段")
    if type(page["records"]) is not list:
        fail("Transactions.data.records必须为完整列表")
    for key in ("total", "size", "current", "pages"):
        if type(page[key]) is not int or page[key] < 0:
            fail("Transactions.data." + key + "类型或数值不符")
    if page["size"] == 0 or page["current"] == 0:
        fail("Transactions分页长度和页号须大于0")
    if len(page["records"]) > page["size"] or len(page["records"]) > page["total"]:
        fail("Transactions分页数量不符")
    if page["pages"] != (page["total"] + page["size"] - 1) // page["size"]:
        fail("Transactions总页数与total/size不符")
    if page["orders"] != [] or type(page["orders"]) is not list:
        fail("Transactions.orders出现尚未验证的非空结构")
    for key in ("optimizeCountSql", "hitCount", "searchCount"):
        if type(page[key]) is not bool:
            fail("Transactions.data." + key + "必须为布尔值")
    for key in ("countId", "maxLimit"):
        if page[key] is not None:
            fail("Transactions.data." + key + "出现尚未验证的非null结构")
    expected = []
    for index, row in enumerate(page["records"]):
        prefix = "$.data.records[" + str(index) + "]"
        if type(row) is not dict:
            fail(prefix + "不是对象")
        if (
            set(WIRE_FIELDS) - set(row)
            or set(row) - set(WIRE_FIELDS) - IGNORED_RECORD_KEYS
        ):
            fail(prefix + "建模字段缺失或出现未知字段")
        values = {}
        for key, name in WIRE_FIELDS.items():
            try:
                values[name] = ADAPTERS[name].validate_python(row[key])
            except (ValidationError, TypeError, ValueError):
                fail(prefix + "." + key + "不符合已确认字段类型")
        expected.append(values)
    lower = datetime.datetime.now().replace(microsecond=0)
    try:
        parsed = Transactions.model_validate(deepcopy(raw))
        dumped = parsed.model_dump()
    except Exception as error:
        fail("Transactions解析失败：" + type(error).__name__)
    upper = datetime.datetime.now().replace(microsecond=0)
    if not same(dumped["data"], expected):
        fail("Transactions完整记录的字段转换或序列化不符")
    if (
        parsed.code != 0
        or parsed.message != expected_message
        or dumped["message"] != expected_message
        or parsed.errors != []
        or parsed.request_id != ""
        or parsed.response_count != len(expected)
        or parsed.total_count != page["total"]
    ):
        fail("Transactions原有默认元信息或展平数量行为不符")
    try:
        generated = datetime.datetime.strptime(
            parsed.response_time, "%Y-%m-%d %H:%M:%S"
        )
    except (TypeError, ValueError):
        fail("Transactions默认生成响应时间格式不符")
    if not min(lower, upper) <= generated <= max(lower, upper):
        fail("Transactions默认响应时间不在本次解析窗口")
    for alias in (False, True):
        for mode in ("python", "json"):
            view = parsed.model_dump(mode=mode, by_alias=alias, warnings="error")
            if not same(view, dumped):
                fail("Transactions不同dump模式的公开值不一致")
    if not same(json.loads(parsed.model_dump_json()), dumped):
        fail("Transactions JSON输出不一致")
    validate_transactions_output(dumped)
    return parsed
