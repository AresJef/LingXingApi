"""LedgerSummary 独立完整契约的合成正例与逐字段突变；不属于真实fixture。"""

from __future__ import annotations

from pydantic import BaseModel
from copy import deepcopy
import json

import pytest

from finance_ledger_summary_contract import (
    PAGE_KEYS, ROOT_KEYS, WIRE_FIELDS, validate_ledger_summary_response,
)
from lingxingapi.finance.schema import LedgerSummary, LedgerSummaryItem
from response_contract import ContractError, validate_response

INTEGER_FIELDS = [key for key, name in WIRE_FIELDS.items() if LedgerSummaryItem.model_fields[name].annotation is int]
STRING_FIELDS = [key for key in WIRE_FIELDS if key not in INTEGER_FIELDS and key != "date"]


def complete() -> dict[str, object]:
    """两条完整且刻意不满足库存等式的合成记录。"""
    row = {
        "uniqueMd5": "SYNTHETIC_MD5", "uniqueMd5Idx": "0002",
        "sellerId": "SYNTHETIC_SELLER", "location": "US",
        "asin": "SYNTHETIC_ASIN", "msku": "SYNTHETIC_MSKU",
        "fnsku": "SYNTHETIC_FNSKU", "title": "",
        "disposition": "02", "dispositionDesc": "CUSTOMER_DAMAGED",
        "startingWarehouseBalance": 100, "receipts": -2, "customerShipments": -7,
        "customerReturns": 1, "vendorReturns": -3, "warehouseTransferInOrOut": -5,
        "inTransitBetweenWarehouses": 10, "lost": -1, "found": 2,
        "damaged": -1, "disposed": -1, "otherEvents": -2,
        "unKnownEvents": 3, "endingWareHouseBalance": 99, "date": "2026-10",
    }
    return {
        "code": 1, "msg": "操作成功", "success": True, "traceId": "SYNTHETIC_TRACE",
        "data": {
            "records": [row, row | {"uniqueMd5Idx": 3, "receipts": 2, "date": "2026-10-31"}],
            "total": 2, "size": 20, "current": 1, "pages": 1,
            "orders": [], "optimizeCountSql": True, "hitCount": False,
            "countId": None, "maxLimit": None, "searchCount": True,
        },
    }


def test_complete_conversion_all_rows_counts_serialization_order_and_no_mutation() -> None:
    raw = complete()
    before = deepcopy(raw)
    parsed = validate_ledger_summary_response(raw)
    expected = [{name: int(row[key]) if key in INTEGER_FIELDS else
                 ("2026-10-01" if row[key] == "2026-10" else row[key]) if key == "date" else row[key]
                 for key, name in WIRE_FIELDS.items()} for row in raw["data"]["records"]]
    assert raw == before
    assert parsed.model_dump()["data"] == expected
    assert parsed.response_count == parsed.total_count == 2
    assert set(parsed.model_dump()) == set(LedgerSummary.model_fields)
    assert "success" not in parsed.model_dump()
    assert len(INTEGER_FIELDS) == 15 and len(WIRE_FIELDS) == 25
    for alias in (False, True):
        assert json.loads(parsed.model_dump_json(by_alias=alias))["data"] == expected
        assert all(list(row) == list(WIRE_FIELDS.values()) for row in parsed.model_dump(by_alias=alias)["data"])
    assert parsed.data[0].closing_balance == 99 and parsed.data[0].transfer_in_transit_qty == 10


@pytest.mark.parametrize("key", list(WIRE_FIELDS))
@pytest.mark.parametrize("case", ["missing", "null", "invalid"])
def test_all_twenty_five_fields_in_last_record_are_checked(key: str, case: str) -> None:
    raw = complete()
    row = raw["data"]["records"][-1]
    if case == "missing":
        del row[key]
    else:
        row[key] = None if case == "null" else {"PRIVATE_SENTINEL": "never print me"}
    with pytest.raises(ContractError) as caught:
        validate_ledger_summary_response(raw)
    assert "PRIVATE_SENTINEL" not in str(caught.value) and "never print me" not in str(caught.value)


@pytest.mark.parametrize("location,key", [("root", k) for k in sorted(ROOT_KEYS)] + [("page", k) for k in sorted(PAGE_KEYS)])
def test_each_root_and_page_key_is_required(location: str, key: str) -> None:
    raw = complete()
    del (raw if location == "root" else raw["data"])[key]
    with pytest.raises(ContractError):
        validate_ledger_summary_response(raw)


@pytest.mark.parametrize("location", ["root", "page", "last_record"])
def test_unknown_fields_are_rejected_without_logging_private_keys_or_values(location: str) -> None:
    raw = complete()
    target = raw if location == "root" else raw["data"] if location == "page" else raw["data"]["records"][-1]
    target["UNKNOWN_PRIVATE_KEY"] = "UNKNOWN_PRIVATE_VALUE"
    with pytest.raises(ContractError) as caught:
        validate_ledger_summary_response(raw)
    assert "UNKNOWN_PRIVATE" not in str(caught.value)


@pytest.mark.parametrize("key,value", [
    ("total", -1), ("total", True), ("total", "2"), ("total", 1),
    ("size", 0), ("size", -1), ("size", 1), ("size", "20"),
    ("current", 0), ("current", -1), ("current", False),
    ("pages", 2), ("pages", -1), ("pages", 1.0),
    ("records", None), ("records", {}), ("records", ()),
    ("orders", [{}]), ("orders", None), ("orders", ()),
    ("optimizeCountSql", 1), ("hitCount", 0), ("searchCount", "true"),
    ("countId", "id"), ("countId", 0), ("maxLimit", 100), ("maxLimit", False),
])
def test_all_pagination_fields_and_count_relationships(key: str, value: object) -> None:
    raw = complete()
    raw["data"][key] = value
    with pytest.raises(ContractError):
        validate_ledger_summary_response(raw)


@pytest.mark.parametrize("key,value", [
    ("code", 0), ("code", 200), ("code", True), ("code", "1"),
    ("success", False), ("success", 1), ("success", "true"),
    ("msg", []), ("traceId", {}), ("data", None), ("data", []),
])
def test_root_success_and_metadata_constraints(
    key: str,
    value: bool | dict[str, object] | int | list[object] | str | None,
) -> None:
    raw = complete()
    raw[key] = value
    with pytest.raises(ContractError):
        validate_ledger_summary_response(raw)


@pytest.mark.parametrize("total,current", [(0, 1), (1, 3), (41, 4)])
def test_empty_page_preserves_nonzero_total_without_current_offset_assumption(
    total: int,
    current: int,
) -> None:
    raw = complete()
    raw["data"].update(records=[], total=total, current=current, pages=(total + 19) // 20)
    parsed = validate_ledger_summary_response(raw)
    assert parsed.data == [] and parsed.response_count == 0 and parsed.total_count == total


def test_duplicate_rows_and_technical_boolean_values_are_not_business_enums() -> None:
    raw = complete()
    raw["data"]["records"][1] = deepcopy(raw["data"]["records"][0])
    raw["data"].update(optimizeCountSql=False, hitCount=True, searchCount=False)
    before = deepcopy(raw)
    parsed = validate_ledger_summary_response(raw)
    assert parsed.response_count == 2 and parsed.data[0] == parsed.data[1]
    assert raw == before


@pytest.mark.parametrize("key", INTEGER_FIELDS)
@pytest.mark.parametrize("value,expected", [(-3, -3), (0, 0), ("-3", -3), (2.0, 2), (False, 0)])
def test_full_schema_integer_conversion_is_not_narrowed(
    key: str,
    value: bool | float | int | str,
    expected: int,
) -> None:
    raw = complete()
    raw["data"]["records"][-1][key] = value
    actual = getattr(validate_ledger_summary_response(raw).data[-1], WIRE_FIELDS[key])
    assert actual == expected and type(actual) is int


@pytest.mark.parametrize("key", STRING_FIELDS)
@pytest.mark.parametrize("value", ["", "  UNCHANGED  ", b"VALID_UTF8"])
def test_string_domain_is_defined_by_schema_not_extra_business_rules(key: str, value: bytes | str) -> None:
    raw = complete()
    raw["data"]["records"][-1][key] = value
    assert getattr(validate_ledger_summary_response(raw).data[-1], WIRE_FIELDS[key]) == (value.decode() if isinstance(value, bytes) else value)


@pytest.mark.parametrize("value,expected", [
    ("2026-10", "2026-10-01"), ("2026-10-31", "2026-10-31"),
    ("2024-02-29", "2024-02-29"), ("2026-2", "2026-02-01"),
    ("February 2026", "2026-02-01"), ("2026", "2026-01-01"), ("2026-13-40", "2026-12-31"),
    ("2026-10-31T23:59:58+09:00", "2026-10-31"), (b"2026-10", "2026-10-01"),
])
def test_date_expectation_includes_approved_field_validator(value: bytes | str, expected: str) -> None:
    raw = complete()
    raw["data"]["records"][-1]["date"] = value
    assert validate_ledger_summary_response(raw).data[-1].summary_date == expected


@pytest.mark.parametrize("value", ["", "not-a-date", "2026-00-12", 123, [], {}])
def test_invalid_dates_fail_complete_model_validation(
    value: dict[str, object] | int | list[object] | str,
) -> None:
    raw = complete()
    raw["data"]["records"][-1]["date"] = value
    with pytest.raises(ContractError):
        validate_ledger_summary_response(raw)


@pytest.mark.parametrize("message,expected", [(None, "success"), ("", ""), ("完成", "完成"), (b"valid", "valid")])
def test_message_and_trace_metadata_follow_existing_schema(message: bytes | str | None, expected: str) -> None:
    raw = complete()
    raw.update(msg=message, traceId=None)
    parsed = validate_ledger_summary_response(raw)
    assert parsed.message == expected and parsed.request_id == "" and parsed.errors == []


@pytest.mark.parametrize("extra", [{"message": "primary"}, {"response_time": "2000-01-01 00:00:00"}, {"total": 2}])
def test_model_alias_compatibility_does_not_expand_collected_root_contract(extra: dict[str, int | str]) -> None:
    raw = complete() | extra
    LedgerSummary.model_validate(deepcopy(raw))
    with pytest.raises(ContractError):
        validate_ledger_summary_response(raw)


@pytest.mark.parametrize("key", list(LedgerSummary.model_fields))
def test_every_public_root_field_is_required(key: str) -> None:
    output = validate_ledger_summary_response(complete()).model_dump()
    del output[key]
    with pytest.raises(ContractError):
        validate_ledger_summary_response(output, direction="output")


@pytest.mark.parametrize("key", list(WIRE_FIELDS.values()))
def test_every_public_last_record_field_is_required(key: str) -> None:
    output = validate_ledger_summary_response(complete()).model_dump()
    del output["data"][-1][key]
    with pytest.raises(ContractError):
        validate_ledger_summary_response(output, direction="output")


@pytest.mark.parametrize("key,value", [
    ("response_count", 1), ("response_count", 2.0), ("total_count", 1),
    ("total_count", -1), ("total_count", "2"), ("code", 0), ("code", True),
    ("errors", ["error"]), ("success", True), ("message", None),
    ("request_id", None), ("response_time", None),
])
def test_public_metadata_and_exact_counts(
    key: str,
    value: bool | float | int | list[str] | str | None,
) -> None:
    output = validate_ledger_summary_response(complete()).model_dump()
    output[key] = value
    with pytest.raises(ContractError):
        validate_ledger_summary_response(output, direction="output")


@pytest.mark.parametrize("key", INTEGER_FIELDS)
@pytest.mark.parametrize("value", ["-2", -2.0, False])
def test_public_integer_types_are_exact(key: str, value: bool | float | str) -> None:
    output = validate_ledger_summary_response(complete()).model_dump()
    output["data"][-1][WIRE_FIELDS[key]] = value
    with pytest.raises(ContractError):
        validate_ledger_summary_response(output, direction="output")


@pytest.mark.parametrize("location", ["root", "last_record"])
def test_public_unknown_fields_remain_rejected(location: str) -> None:
    output = validate_ledger_summary_response(complete()).model_dump()
    (output if location == "root" else output["data"][-1])["UNKNOWN_PRIVATE_KEY"] = "PRIVATE_VALUE"
    with pytest.raises(ContractError) as caught:
        validate_ledger_summary_response(output, direction="output")
    assert "UNKNOWN_PRIVATE_KEY" not in str(caught.value) and "PRIVATE_VALUE" not in str(caught.value)


def test_public_date_must_already_be_normalized_and_legacy_names_stay_absent() -> None:
    output = validate_ledger_summary_response(complete()).model_dump()
    for key in ("uid", "received", "transfer_net", "lost_events"):
        assert key not in output["data"][0]
    output["data"][-1]["summary_date"] = "2026-10"
    with pytest.raises(ContractError):
        validate_ledger_summary_response(output, direction="output")


@pytest.mark.parametrize("model,direction", [(LedgerSummaryItem, "input"), (LedgerSummary, "unknown")])
def test_wrong_registration_and_direction_rejected(model: type[BaseModel], direction: str) -> None:
    with pytest.raises(ContractError):
        validate_ledger_summary_response(complete(), model, direction=direction)


def test_generic_contract_is_not_relaxed_for_summary_wrapper() -> None:
    with pytest.raises(ContractError):
        validate_response(complete(), LedgerSummary)


@pytest.mark.parametrize("kind", ["complete", "empty", "wrong_model", "unknown_field"])
def test_formal_api_contract_dispatch_uses_summary_contract(kind: str) -> None:
    from test_contract import test_api_contract as run_contract

    raw = complete()
    model = LedgerSummary
    if kind == "empty":
        raw["data"].update(records=[], total=7)
    elif kind == "wrong_model":
        model = LedgerSummaryItem
    elif kind == "unknown_field":
        raw["data"]["records"][-1]["UNKNOWN_PRIVATE_KEY"] = "PRIVATE_VALUE"
    case = {"snapshot": json.dumps(raw).encode(), "schema": model, "endpoint": "finance.LedgerSummary"}
    if kind in {"wrong_model", "unknown_field"}:
        with pytest.raises(ContractError):
            run_contract(case)
    else:
        run_contract(case)
