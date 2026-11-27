"""Only this endpoint's input data.*.new_source is approved for model omission."""
from __future__ import annotations

from collections.abc import Iterable
from copy import deepcopy

from lingxingapi.fba import schema
from pydantic import ValidationError
from response_contract import (ContractError, _schema_error_issues, _successful_response,
                               _validation_input, contract_issues, load_json_bytes, parsed_value_issues)
from fba_sta_plans_contract import _dump_value_issues, _raise_issues, _same_json

IGNORED_WIRE_PATHS = (("data", "*", "new_source"),)
CONTRACT_NOTICE = "仅 fba.ShipmentReceiptRecords 输入 data.*.new_source 忽略建模；原文及正式样本保留，其他未知字段仍阻断。"


def validate_shipment_receipt_records_response(
    raw: object,
    model: type[schema.ShipmentReceiptRecords]=schema.ShipmentReceiptRecords,
    *,
    direction: str="input",
    scenario: str | None=None,
) -> schema.ShipmentReceiptRecords:
    """Check complete wire/output; only the declared empty scenario waives row coverage."""
    if (model is not schema.ShipmentReceiptRecords or direction not in {"input", "output"}
            or scenario not in (None, "empty_expected")):
        raise ContractError("input_error", ["ShipmentReceiptRecords 专用契约仅接受本接口模型及已知方向"])
    if not _successful_response(raw):
        raise ContractError("difference", ["$.code: 不是成功业务响应"])
    view = deepcopy(raw)
    if direction == "input" and type(view) is dict and type(view.get("data")) is list:
        for row in view["data"]:
            if type(row) is dict:
                row.pop("new_source", None)

    def approved(issues: Iterable[str]) -> list[str]:
        return [issue for issue in issues if not (scenario == "empty_expected"
                and issue == "$.data: 覆盖不足，空列表无法观察元素结构")]

    issues = contract_issues(view, model, direction=direction)
    try:
        # One actual SDK parse of the untouched wire avoids comparing two clocks.
        value = raw if direction == "input" else _validation_input(raw, model)
        parsed = model.model_validate(deepcopy(value))
    except ValidationError as error:
        raise ContractError("difference", [*issues, *_schema_error_issues(error, model)]) from None
    except Exception as error:
        raise ContractError("difference", [f"Schema解析失败：{type(error).__name__}；未显示输入"]) from None
    if scenario == "empty_expected" and (raw.get("data") != [] or parsed.response_count != 0 or parsed.total_count != 0):
        issues.append("$.data: 预期空场景须为完整空列表和零总数")
    _raise_issues(approved(issues))
    _raise_issues(approved(parsed_value_issues(view, parsed, direction=direction)))
    for alias in (False, True):
        for mode in ("python", "json"):
            try:
                dumped = parsed.model_dump(mode=mode, by_alias=alias, warnings="error")
            except Exception as error:
                raise ContractError("difference", [f"序列化失败：{type(error).__name__}；未显示输入"]) from None
            _raise_issues(approved(contract_issues(dumped, model, direction="output")))
            _raise_issues(approved(parsed_value_issues(dumped, parsed, direction="output")))
            _raise_issues(_dump_value_issues(dumped, parsed, model))
        serialized = load_json_bytes(parsed.model_dump_json(by_alias=alias, warnings="error").encode())
        if not _same_json(serialized, dumped):
            raise ContractError("difference", ["model_dump_json与完整JSON输出类型或值不一致"])
    return parsed
