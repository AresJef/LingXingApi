"""Complete monthly Receivables wire/output contract; no inferred balance validation."""

from __future__ import annotations

from typing import NoReturn
from copy import deepcopy
import datetime
import json

from rstimes import parse_str as parse
from pydantic import TypeAdapter

from lingxingapi import utils
from lingxingapi.finance.schema import Receivable, Receivables
from response_contract import ContractError, _validation_input, contract_issues

ENDPOINT = "finance.Receivables"
ROOT_KEYS = frozenset(
    {"code", "message", "error_details", "request_id", "response_time", "total", "data"}
)
WIRE_FIELDS = {
    field.validation_alias or name: name
    for name, field in Receivable.model_fields.items()
}
ADAPTERS = {
    name: TypeAdapter(field.rebuild_annotation())
    for name, field in Receivable.model_fields.items()
}


def fail(message: str) -> NoReturn:
    raise ContractError("difference", [message])


def same(left: object, right: object) -> bool:
    return json.dumps(
        left, sort_keys=True, ensure_ascii=False, allow_nan=False
    ) == json.dumps(right, sort_keys=True, ensure_ascii=False, allow_nan=False)


def validate_receivables_output(raw: object) -> Receivables:
    issues = contract_issues(raw, Receivables, direction="output")
    if type(raw) is dict and raw.get("data") == []:
        issues = [
            issue
            for issue in issues
            if issue != "$.data: 覆盖不足，空列表无法观察元素结构"
        ]
    if issues:
        raise ContractError("difference", issues)
    try:
        parsed = Receivables.model_validate(
            _validation_input(deepcopy(raw), Receivables)
        )
    except Exception as error:
        fail("Receivables公开输出无法还原：" + type(error).__name__)
    if not same(parsed.model_dump(), raw):
        fail("Receivables公开输出的日期、数量或字段转换不符")
    return parsed


def validate_receivables_response(
    raw: object,
    model: type[Receivables]=Receivables,
    *,
    direction: str="input",
) -> Receivables:
    if model is not Receivables:
        raise ContractError("input_error", ["Receivables登记Schema不符"])
    if direction == "output":
        return validate_receivables_output(raw)
    if direction != "input":
        raise ContractError("input_error", ["未知核验方向"])
    if type(raw) is not dict or set(raw) != ROOT_KEYS:
        fail("Receivables原始外层缺失或出现未知字段")
    if (
        type(raw["code"]) is not int
        or raw["code"] != 0
        or type(raw["data"]) is not list
    ):
        fail("Receivables不是成功列表响应")
    expected = []
    for row in raw["data"]:
        if type(row) is not dict or set(row) != set(WIRE_FIELDS):
            fail("Receivables记录缺少建模字段或含未知字段")
        values = {}
        for key, name in WIRE_FIELDS.items():
            try:
                adapter = ADAPTERS[name]
                value = adapter.validate_python(row[key])
                values[name] = adapter.dump_python(value, warnings="error")
            except Exception as error:
                fail(
                    "Receivables记录字段不符合已确认类型："
                    + name
                    + "/"
                    + type(error).__name__
                )
        try:
            values["settlement_date"] = parse(
                values["settlement_date"], default=utils.DEFAULT_DATE
            ).strftime("%Y-%m-%d")
        except Exception as error:
            fail("Receivables结算日期无法规范化：" + type(error).__name__)
        expected.append(values)
    lower = datetime.datetime.now().replace(microsecond=0)
    try:
        parsed = Receivables.model_validate(deepcopy(raw))
        dumped = parsed.model_dump()
        total = TypeAdapter(
            Receivables.model_fields["total_count"].rebuild_annotation()
        ).validate_python(raw["total"])
    except Exception as error:
        fail("Receivables完整响应无法解析：" + type(error).__name__)
    upper = datetime.datetime.now().replace(microsecond=0)
    if total < 0 or len(expected) > total:
        fail("Receivables原始total小于本页实际条数")
    if parsed.response_count != len(expected) or parsed.total_count != total:
        fail("Receivables完整分页数量不符")
    if not same(dumped["data"], expected):
        fail("Receivables完整记录字段、类型或日期转换不符")
    for public_name, wire_name, default in (
        ("message", "message", "success"),
        ("errors", "error_details", []),
        ("request_id", "request_id", ""),
    ):
        adapter = TypeAdapter(
            Receivables.model_fields[public_name].rebuild_annotation()
        )
        value = adapter.validate_python(raw[wire_name])
        if not same(getattr(parsed, public_name), default if value is None else value):
            fail("Receivables外层元信息映射不符：" + public_name)
    if raw["response_time"] is None:
        generated = datetime.datetime.strptime(
            parsed.response_time, "%Y-%m-%d %H:%M:%S"
        )
        if not min(lower, upper) <= generated <= max(lower, upper):
            fail("Receivables默认响应时间不在解析窗口")
    elif parsed.response_time != raw["response_time"]:
        fail("Receivables响应时间被意外改写")
    for by_alias in (False, True):
        for mode in ("python", "json"):
            if not same(parsed.model_dump(mode=mode, by_alias=by_alias), dumped):
                fail("Receivables不同dump模式输出不一致")
        if not same(json.loads(parsed.model_dump_json(by_alias=by_alias)), dumped):
            fail("Receivables JSON序列化输出不一致")
    validate_receivables_output(dumped)
    return parsed
