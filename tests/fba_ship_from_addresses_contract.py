"""Only ShipFromAddresses input data.*.type is explicitly omitted from modeling."""
from __future__ import annotations

from copy import deepcopy

from lingxingapi.fba import schema
from pydantic import ValidationError
from response_contract import (ContractError, _schema_error_issues, _successful_response,
                               _validation_input, contract_issues, load_json_bytes, parsed_value_issues)
from fba_sta_plans_contract import _dump_value_issues, _raise_issues, _same_json

IGNORED_WIRE_PATHS = (("data", "*", "type"),)
CONTRACT_NOTICE = "仅 fba.ShipFromAddresses 输入 data.*.type 忽略建模；原文和完整样本保留，其余未知字段仍阻断。"


def validate_ship_from_addresses_response(
    raw: object,
    model: type[schema.ShipFromAddresses]=schema.ShipFromAddresses,
    *,
    direction: str="input",
    scenario: str | None=None,
) -> schema.ShipFromAddresses:
    """Validate all records and dumps while preserving the untouched input."""
    if model is not schema.ShipFromAddresses or direction not in {"input", "output"} or scenario is not None:
        raise ContractError("input_error", ["ShipFromAddresses 专用契约仅接受本接口模型、已知方向及非空成功场景"])
    if not _successful_response(raw):
        raise ContractError("difference", ["$.code: 不是成功业务响应"])
    view = deepcopy(raw)
    if direction == "input" and type(view) is dict and type(view.get("data")) is list:
        for row in view["data"]:
            if type(row) is dict:
                row.pop("type", None)
    issues = contract_issues(view, model, direction=direction)
    try:
        value = raw if direction == "input" else _validation_input(raw, model)
        parsed = model.model_validate(deepcopy(value))
    except ValidationError as error:
        raise ContractError("difference", [*issues, *_schema_error_issues(error, model)]) from None
    except Exception as error:
        raise ContractError("difference", [f"Schema解析失败：{type(error).__name__}；未显示输入"]) from None
    _raise_issues(issues)
    _raise_issues(parsed_value_issues(view, parsed, direction=direction))
    for alias in (False, True):
        for mode in ("python", "json"):
            try:
                dumped = parsed.model_dump(mode=mode, by_alias=alias, warnings="error")
            except Exception as error:
                raise ContractError("difference", [f"序列化失败：{type(error).__name__}；未显示输入"]) from None
            _raise_issues(contract_issues(dumped, model, direction="output"))
            _raise_issues(parsed_value_issues(dumped, parsed, direction="output"))
            _raise_issues(_dump_value_issues(dumped, parsed, model))
        serialized = load_json_bytes(parsed.model_dump_json(by_alias=alias, warnings="error").encode())
        if not _same_json(serialized, dumped):
            raise ContractError("difference", ["model_dump_json与完整JSON输出类型或值不一致"])
    return parsed
