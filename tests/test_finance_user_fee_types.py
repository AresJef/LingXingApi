"""UserFeeTypes local message compatibility and exact response contract."""
from __future__ import annotations

from pydantic import BaseModel
import asyncio
from copy import deepcopy
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from lingxingapi.base.schema import BaseResponse, ResponseV1
from lingxingapi.finance.api import FinanceAPI
from lingxingapi.finance.schema import UserFeeType, UserFeeTypes
from finance_user_fee_types_contract import validate_user_fee_types_response
from response_contract import ContractError, validate_response


@pytest.fixture
def response() -> dict[str, object]:
    """Explicitly synthetic; real coverage is checked separately from the fixture."""
    return {"code": 0, "msg": "操作成功", "data": [
        {"id": 1000001, "sort": 0, "name": "示例费用类型", "fpoft_id": "300000000000000001"}]}


def test_msg_preserves_actual_success_text(response: dict[str, object]) -> None:
    assert UserFeeTypes.model_validate(response).message == "操作成功"


@pytest.mark.parametrize("values,expected", [
    ({"message": "原有消息"}, "原有消息"), ({"message": "", "msg": "操作成功"}, ""),
    ({"message": "原有消息", "msg": "新消息"}, "原有消息"),
    ({"message": None, "msg": "新消息"}, "success"), ({"msg": None}, "success"),
    ({"msg": ""}, ""), ({}, "success"),
])
def test_sdk_legacy_message_priority_and_fallback_are_preserved(
    values: dict[str, str | None],
    expected: str,
) -> None:
    assert UserFeeTypes.model_validate({"code": 0, "data": [], **values}).message == expected


@pytest.mark.parametrize("model", [BaseResponse, ResponseV1])
def test_shared_models_keep_original_unmapped_msg_behavior(model: type[BaseModel]) -> None:
    assert model.model_validate({"code": 0, "msg": "操作成功", "data": []}).message == "success"
    assert model.model_fields["message"].validation_alias is None


@pytest.mark.parametrize("key", ["id", "sort", "name", "fpoft_id"])
@pytest.mark.parametrize("boundary", ["missing", "null"])
def test_synthetic_business_required_and_null_boundaries(
    response: dict[str, object],
    key: str,
    boundary: str,
) -> None:
    row = response["data"][0]
    if boundary == "missing":
        del row[key]
    else:
        row[key] = None
    with pytest.raises(ValidationError):
        UserFeeType.model_validate(row)


def test_sdk_public_method_uses_exact_no_argument_post(response: dict[str, object]) -> None:
    calls = []

    async def send(*args: object, **kwargs: object) -> dict[str, object]:
        calls.append((args, kwargs))
        return deepcopy(response)

    parsed = asyncio.run(FinanceAPI.UserFeeTypes(SimpleNamespace(_request_with_sign=send)))
    assert calls == [(("POST", "/bd/fee/management/open/feeManagement/otherFee/type"), {})]
    assert parsed.message == "操作成功"
    assert parsed.data[0].seq == 0
    assert parsed.response_count == parsed.total_count == 1


def test_wire_contract_checks_generated_metadata_without_rewriting_source(response: dict[str, object]) -> None:
    before = deepcopy(response)
    parsed = validate_user_fee_types_response(response)
    assert response == before
    assert parsed.message == "操作成功"
    assert parsed.errors == [] and parsed.request_id == ""
    assert parsed.response_count == parsed.total_count == 1
    validate_user_fee_types_response(parsed.model_dump(), direction="output")
    with pytest.raises(ContractError):
        validate_response(response, UserFeeTypes)


@pytest.mark.parametrize("key", ["code", "msg", "data"])
def test_wire_contract_requires_each_original_outer_key(response: dict[str, object], key: str) -> None:
    del response[key]
    with pytest.raises(ContractError):
        validate_user_fee_types_response(response)


@pytest.mark.parametrize("key", ["message", "request_id", "total", "unexpected"])
def test_sdk_message_compatibility_does_not_permit_extra_wire_keys(
    response: dict[str, object],
    key: str,
) -> None:
    response[key] = "synthetic-private-marker"
    with pytest.raises(ContractError) as caught:
        validate_user_fee_types_response(response)
    assert "synthetic-private-marker" not in str(caught.value)


@pytest.mark.parametrize("boundary", ["missing_sort", "extra", "wrong_alias", "null", "wrong_id"])
def test_business_differences_still_block_publication(response: dict[str, object], boundary: str) -> None:
    row = response["data"][0]
    if boundary == "missing_sort":
        del row["sort"]
    elif boundary == "extra":
        row["unapproved"] = "synthetic-private-marker"
    elif boundary == "wrong_alias":
        row["fee_type_name"] = row.pop("name")
    elif boundary == "null":
        row["fpoft_id"] = None
    else:
        row["id"] = "synthetic-private-marker"
    with pytest.raises(ContractError) as caught:
        validate_user_fee_types_response(response)
    assert "synthetic-private-marker" not in str(caught.value)


def test_invalid_second_record_is_not_hidden_by_first_record(response: dict[str, object]) -> None:
    response["data"].append(deepcopy(response["data"][0]))
    del response["data"][1]["fpoft_id"]
    with pytest.raises(ContractError):
        validate_user_fee_types_response(response)


def test_existing_integer_conversions_are_preserved(response: dict[str, object]) -> None:
    response["data"][0].update(id="1000001", sort="0")
    parsed = validate_user_fee_types_response(response)
    assert parsed.data[0].fee_type_id == 1000001
    assert parsed.data[0].seq == 0
    assert response["data"][0]["sort"] == "0"


@pytest.mark.parametrize("value,expected", [(None, "success"), ("", "")])
def test_synthetic_message_null_and_blank_follow_existing_helper(
    response: dict[str, object],
    value: str | None,
    expected: str,
) -> None:
    response["msg"] = value
    assert validate_user_fee_types_response(response).message == expected


def test_empty_data_is_insufficient_structure_coverage(response: dict[str, object]) -> None:
    response["data"] = []
    with pytest.raises(ContractError) as caught:
        validate_user_fee_types_response(response)
    assert caught.value.status == "coverage"


def test_local_exception_rejects_foreign_models_and_business_errors(response: dict[str, object]) -> None:
    with pytest.raises(ContractError):
        validate_user_fee_types_response(response, ResponseV1)
    response["code"] = 100
    with pytest.raises(ContractError):
        validate_user_fee_types_response(response)
