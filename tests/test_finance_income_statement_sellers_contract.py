"""Seller 专用契约合成测试；不是实采来源或非空覆盖声明。"""
from __future__ import annotations

from copy import deepcopy

import pytest

from finance_income_statement_sellers_contract import (
    IGNORED_FIELDS, WIRE_FIELDS,
    validate_income_statement_sellers_output,
    validate_income_statement_sellers_response,
)
from lingxingapi.finance.schema import IncomeStatementSeller
from response_contract import ContractError


def complete() -> dict[str, object]:
    row = {wire: deepcopy(IncomeStatementSeller.model_fields[name].examples[0])
           for wire, name in WIRE_FIELDS.items()}
    row.update({name: None for name in IGNORED_FIELDS})
    row.update(sid=10001, storeName="合成店铺", sellerPrincipalRealname="合成人员")
    return {
        "code": 0, "msg": None,
        "data": {
            "records": [row, deepcopy(row)], "total": 2, "size": 20,
            "current": 1, "pages": 1, "orders": [], "optimizeCountSql": True,
            "hitCount": False, "countId": None, "maxLimit": None, "searchCount": True,
        },
    }


def test_all_records_full_mapping_defaults_counts_and_no_mutation() -> None:
    raw = complete()
    raw["data"]["records"][-1]["totalSalesAmount"] = 123.45  # 不强制公式等式。
    before = deepcopy(raw)
    parsed = validate_income_statement_sellers_response(raw)
    assert raw == before
    assert len(WIRE_FIELDS) == 199 and len(IGNORED_FIELDS) == 7
    assert parsed.data[-1].product_sales == 123.45
    assert parsed.message == "success" and parsed.errors == [] and parsed.request_id == ""
    assert parsed.response_count == parsed.total_count == 2
    assert list(parsed.model_dump()["data"][0]) == list(WIRE_FIELDS.values())
    validate_income_statement_sellers_output(parsed.model_dump())


@pytest.mark.parametrize("key", [key for key in WIRE_FIELDS if key != "exchangeGainLoss"] + sorted(IGNORED_FIELDS))
def test_each_last_row_wire_key_is_required_for_complete_observation(key: str) -> None:
    raw = complete()
    del raw["data"]["records"][-1][key]
    with pytest.raises(ContractError):
        validate_income_statement_sellers_response(raw)


@pytest.mark.parametrize("scope", ["root", "page", "row"])
@pytest.mark.parametrize("operation", ["missing", "unknown"])
def test_complete_structural_keys(scope: str, operation: str) -> None:
    raw = complete()
    target = {"root": raw, "page": raw["data"], "row": raw["data"]["records"][-1]}[scope]
    if operation == "missing":
        del target[next(iter(target))]
    else:
        target["synthetic_new_key"] = None
    with pytest.raises(ContractError):
        validate_income_statement_sellers_response(raw)


@pytest.mark.parametrize("key,value", [
    ("orders", [{}]), ("countId", "new"), ("maxLimit", 1),
    ("optimizeCountSql", 1), ("hitCount", None), ("searchCount", "true"),
    ("total", 1), ("size", False), ("current", -1), ("pages", "1"),
])
def test_unobserved_or_invalid_page_structure(
    key: str,
    value: bool | int | list[dict[str, object]] | str | None,
) -> None:
    raw = complete()
    raw["data"][key] = value
    with pytest.raises(ContractError):
        validate_income_statement_sellers_response(raw)


@pytest.mark.parametrize("total,size,current,pages", [(0, 0, 1, 0), (10, 2, 9, 5)])
def test_empty_pages_do_not_claim_nonempty_coverage(total: int, size: int, current: int, pages: int) -> None:
    raw = complete()
    raw["data"].update(records=[], total=total, size=size, current=current, pages=pages)
    parsed = validate_income_statement_sellers_response(raw)
    assert parsed.response_count == 0 and parsed.total_count == total


@pytest.mark.parametrize("date,expected", [("2026-10", "2026-10-01"), ("2024-02-29", "2024-02-29")])
def test_existing_date_and_null_normalization(date: str, expected: str) -> None:
    raw = complete()
    row = raw["data"]["records"][-1]
    row.update(postedDateLocale=date, postedDateDayLocale=None,
               minPostedDateDayLocale=None, maxPostedDateDayLocale=None,
               sellerPrincipalRealname=None, otherFeeStr=None)
    parsed = validate_income_statement_sellers_response(raw).data[-1]
    assert parsed.report_date_loc == expected
    assert parsed.report_time_loc == parsed.report_start_time_loc == parsed.report_end_time_loc == ""
    assert parsed.operator_names == "" and parsed.custom_other_fees == []


@pytest.mark.parametrize("value", [None, "not-a-date"])
def test_report_date_rejection_keeps_existing_model_contract(value: str | None) -> None:
    raw = complete()
    raw["data"]["records"][-1]["postedDateLocale"] = value
    with pytest.raises(ContractError):
        validate_income_statement_sellers_response(raw)


def test_nested_wire_keys_and_public_output_roundtrip_without_changing_values() -> None:
    raw = complete()
    raw["data"]["records"][-1]["otherFeeStr"] = [
        {"otherFeeTypeId": 1170, "otherFeeName": "测试费7+8", "feeAllocation": -8.01},
    ]
    dumped = validate_income_statement_sellers_response(raw).model_dump()
    assert dumped["data"][-1]["custom_other_fees"] == [
        {"fee_id": 1170, "fee_name": "测试费7+8", "fee_amt": -8.01},
    ]
    assert validate_income_statement_sellers_output(dumped).model_dump() == dumped


@pytest.mark.parametrize("nested", [
    {"otherFeeTypeId": 1170, "otherFeeName": "合成", "feeAllocation": -1, "unknown": None},
    {"otherFeeTypeId": 1170, "otherFeeName": "合成"},
    {"fee_id": 1170, "fee_name": "合成", "fee_amt": -8.01},
    {"otherFeeTypeId": 1170, "fee_name": "合成", "feeAllocation": -8.01},
])
def test_nested_unknown_or_missing_keys_fail(nested: dict[str, float | int | str | None]) -> None:
    raw = complete()
    raw["data"]["records"][-1]["otherFeeStr"] = [nested]
    with pytest.raises(ContractError):
        validate_income_statement_sellers_response(raw)


@pytest.mark.parametrize("case", ["missing", "unknown", "coercible", "count", "alias", "nested"])
def test_public_output_rejects_hidden_mutations(case: str) -> None:
    out = validate_income_statement_sellers_response(complete()).model_dump()
    row = out["data"][-1]
    if case == "missing":
        del row["product_sales"]
    elif case == "unknown":
        row["unknown"] = None
    elif case == "coercible":
        row["product_sales"] = str(row["product_sales"])
    elif case == "count":
        out["response_count"] = 1
    elif case == "alias":
        row["currencyIcon"] = row.pop("currency_symbol")
    else:
        row["custom_other_fees"] = [{"fee_id": 1, "fee_name": "合成", "fee_amt": -1.0, "unknown": None}]
    with pytest.raises(ContractError):
        validate_income_statement_sellers_output(out)


@pytest.mark.parametrize(
    "msg, expected",
    [(None, "success"), ("success", "success"), ("操作成功", "操作成功"), ("", "")],
)
def test_response_message_round_trip(msg: str | None, expected: str) -> None:
    raw = complete()
    raw["msg"] = msg
    parsed = validate_income_statement_sellers_response(raw)
    output = parsed.model_dump()
    assert parsed.message == output["message"] == expected
    assert validate_income_statement_sellers_response(output, direction="output").message == expected


def test_reject_invalid_message_and_root_keys() -> None:
    raw = complete()
    for change in ({"msg": 123}, {"message": "success"}, {"unknown": 0}):
        with pytest.raises(ContractError):
            validate_income_statement_sellers_response({**raw, **change})
    output = validate_income_statement_sellers_response(raw).model_dump()
    for value in (None, 123):
        output["message"] = value
        with pytest.raises(ContractError):
            validate_income_statement_sellers_response(output, direction="output")
    del raw["msg"]
    with pytest.raises(ContractError):
        validate_income_statement_sellers_response(raw)
