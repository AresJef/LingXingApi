"""UserFeeTypes-only three-key wire envelope; shared contracts remain strict."""
from __future__ import annotations

from copy import deepcopy
import datetime

from pydantic import ValidationError
from lingxingapi.base.schema import BaseResponse
from lingxingapi.finance.schema import UserFeeTypes
from response_contract import (ContractError, _schema_error_issues, _successful_response,
    contract_issues, parsed_value_issues, validate_response)

ENDPOINT = "finance.UserFeeTypes"


def validate_user_fee_types_response(
    raw: object,
    model: type[UserFeeTypes]=UserFeeTypes,
    *,
    direction: str="input",
) -> UserFeeTypes:
    """Validate every record and the SDK's existing generated metadata, without editing raw."""
    if model is not UserFeeTypes:
        raise ContractError("input_error", ["UserFeeTypes的登记Schema不符"])
    if direction == "output":
        return validate_response(raw, model, direction="output")
    if direction != "input":
        raise ContractError("input_error", ["未知核验方向"])
    if type(raw) is not dict or set(raw) != {"code", "msg", "data"}:
        raise ContractError("difference", ["UserFeeTypes原始外层必须恰好为code、msg、data"])
    if not _successful_response(raw):
        raise ContractError("difference", ["$.code: 不是成功业务响应"])
    # Exact root omissions approved for this endpoint, not nested fields or arbitrary defaults.
    omissions = {f"$.{key}: 模型字段在样本中缺失"
        for key in ("error_details", "request_id", "response_time", "total")}

    def retained(items: list[object]) -> list[dict[str, object]]:
        return [item for item in items if item not in omissions]

    issues = retained(contract_issues(raw, model))
    lower = datetime.datetime.now().replace(microsecond=0)
    try:
        parsed = model.model_validate(deepcopy(raw))
    except ValidationError as error:
        raise ContractError("difference", [*issues, *_schema_error_issues(error, model)]) from None
    except Exception as error:
        raise ContractError("difference", ["UserFeeTypes解析失败：" + type(error).__name__]) from None
    upper = datetime.datetime.now().replace(microsecond=0)
    issues += retained(parsed_value_issues(raw, parsed))
    if issues:
        status = "coverage" if all("覆盖不足" in item for item in issues) else "difference"
        raise ContractError(status, sorted(set(issues)))
    expected_message = BaseResponse.model_validate({"message": raw["msg"]}).message
    if (parsed.message != expected_message or parsed.errors != [] or parsed.request_id != ""
            or parsed.response_count != len(parsed.data) or parsed.total_count != len(parsed.data)):
        raise ContractError("difference", ["UserFeeTypes消息、默认元信息或派生数量不一致"])
    try:
        generated = datetime.datetime.strptime(parsed.response_time, "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        raise ContractError("difference", ["UserFeeTypes缺失响应时间未按SDK默认生成"]) from None
    if not min(lower, upper) <= generated <= max(lower, upper):
        raise ContractError("difference", ["UserFeeTypes默认响应时间不在本次解析窗口"])
    # The full public model retains every normal output key and all business checks.
    serialized = parsed.model_dump(mode="json", by_alias=True, warnings="error")
    validate_response(serialized, model, direction="output")
    return parsed
