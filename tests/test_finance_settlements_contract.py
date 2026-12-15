"""Independent full-row/nested wire contract negative boundaries."""

from __future__ import annotations
from copy import deepcopy
import pytest
from finance_settlements_helpers import synthetic_response
from finance_settlements_contract import validate_settlements_response
from response_contract import ContractError


def test_complete_wire_parses_without_mutation_and_keeps_two_layers() -> None:
    raw = synthetic_response()
    before = deepcopy(raw)
    out = validate_settlements_response(raw)
    assert raw == before and out.response_count == out.total_count == 1
    assert out.data[0].reconciliation_result_map["2026-11-01"].check_user == ""
    assert out.data[0].settlement_account_info.payment_id == 0
    assert out.data[0].bank_account_last_digits == "0123"


@pytest.mark.parametrize(
    "path",
    [
        ("sid",),
        ("sale", "product"),
        ("accountInfo", "id"),
        ("reconciliationResultMap", "2026-11", "checkUser"),
    ],
)
@pytest.mark.parametrize("mode", ["missing", "extra", "invalid"])
def test_every_nested_branch_rejects_missing_unknown_and_invalid(path: tuple[str, ...], mode: str) -> None:
    raw = synthetic_response()
    obj = raw["data"]["records"][0]
    for k in path[:-1]:
        obj = obj[k]
    if mode == "missing":
        del obj[path[-1]]
    elif mode == "extra":
        obj["unexpected"] = "private-marker"
    else:
        obj[path[-1]] = {"unexpected": "private-marker"}
    with pytest.raises(ContractError) as e:
        validate_settlements_response(raw)
    assert "private-marker" not in str(e.value)


@pytest.mark.parametrize(
    "present,value", [(True, "GB"), (True, ""), (True, None), (False, None)]
)
def test_only_exact_customer_country_path_is_ignored(present: bool, value: str | None) -> None:
    raw = synthetic_response()
    row = raw["data"]["records"][0]
    if present:
        row["customerCountryCode"] = value
    else:
        row.pop("customerCountryCode")
    assert (
        "customer_country_code"
        not in validate_settlements_response(raw).data[0].model_dump()
    )


@pytest.mark.parametrize(
    "mode", ["bad-total", "bad-size", "bad-pages", "nonzero-code", "extra-root"]
)
def test_page_and_envelope_are_not_weakened(mode: str) -> None:
    raw = synthetic_response()
    if mode == "bad-total":
        raw["data"]["total"] = 0
    elif mode == "bad-size":
        raw["data"]["size"] = 0
    elif mode == "bad-pages":
        raw["data"]["pages"] = 4
    elif mode == "nonzero-code":
        raw["code"] = 100
    else:
        raw["unapproved"] = None
    with pytest.raises(ContractError):
        validate_settlements_response(raw)


def test_genuine_empty_branch_and_optional_account_are_distinct() -> None:
    raw = synthetic_response()
    raw["data"]["records"][0]["accountInfo"] = None
    assert validate_settlements_response(raw).data[0].settlement_account_info is None
    raw["data"].update(records=[], total=0, pages=0)
    assert validate_settlements_response(raw).data == []


def test_zero_sized_empty_wrapper_retains_nonzero_total_without_dividing_by_zero() -> None:
    raw = synthetic_response()
    raw["data"].update(records=[], size=0, pages=0, total=1742)
    parsed = validate_settlements_response(raw)
    assert (
        parsed.data == [] and parsed.response_count == 0 and parsed.total_count == 1742
    )


@pytest.mark.parametrize(
    "msg, expected",
    [(None, "success"), ("success", "success"), ("操作成功", "操作成功"), ("", "")],
)
def test_response_message_round_trip(msg: str | None, expected: str) -> None:
    raw = synthetic_response()
    raw["msg"] = msg
    parsed = validate_settlements_response(raw)
    output = parsed.model_dump()
    assert parsed.message == output["message"] == expected
    assert validate_settlements_response(output, direction="output").message == expected


def test_reject_invalid_message_and_root_keys() -> None:
    raw = synthetic_response()
    for change in ({"msg": 123}, {"message": "success"}, {"unknown": 0}):
        with pytest.raises(ContractError):
            validate_settlements_response({**raw, **change})
    output = validate_settlements_response(raw).model_dump()
    for value in (None, 123):
        output["message"] = value
        with pytest.raises(ContractError):
            validate_settlements_response(output, direction="output")
    del raw["msg"]
    with pytest.raises(ContractError):
        validate_settlements_response(raw)
