"""LedgerValuation 独立完整契约的合成正例与逐字段突变；不属于真实fixture。"""

from __future__ import annotations

from pydantic import BaseModel
from copy import deepcopy
import json

import pytest

from finance_ledger_valuation_contract import (
    PAGE_KEYS, ROOT_KEYS, WIRE_FIELDS, REQUIRED_FIELDS, OPTIONAL_FIELDS, BLANK_FIELDS, CHANGE_FIELDS, validate_ledger_valuation_response,
)
from lingxingapi.finance.schema import LedgerValuation, LedgerValuationItem
from response_contract import ContractError, validate_response

INTEGER_FIELDS = ["balance_quantity", "change_quantity"]
FLOAT_FIELDS = [key for key in WIRE_FIELDS if "unit_price" in key or "amount" in key]
STRING_FIELDS = [key for key in WIRE_FIELDS if key not in INTEGER_FIELDS + FLOAT_FIELDS]


def complete() -> dict[str, object]:
    """Synthetic rows only; values deliberately do not enforce accounting identities."""
    row = {key: "SYNTHETIC_VALUE" for key in STRING_FIELDS}
    row.update({key: -3 for key in INTEGER_FIELDS})
    row.update({key: "-2.75" for key in FLOAT_FIELDS})
    row.update(serial_number="0000123", stream_date="2026-10-01", settlement_date="",
               source_data_time="2026-10-02 10:20:30")
    return {
        "code": 0, "msg": "操作成功", "success": True, "traceId": "SYNTHETIC_TRACE",
        "data": {
            "records": [row, row | {"balance_quantity": "7"}],
            "total": 2, "size": 20, "current": 1, "pages": 1,
            "orders": [], "optimize_count_sql": True, "hit_count": False,
            "search_count": True,
        },
    }


def test_complete_conversion_all_rows_counts_serialization_and_no_mutation() -> None:
    raw = complete()
    before = deepcopy(raw)
    parsed = validate_ledger_valuation_response(raw)
    expected = [{name: int(row[key]) if key in INTEGER_FIELDS else
                 float(row[key]) if key in FLOAT_FIELDS else row[key]
                 for key, name in WIRE_FIELDS.items()} for row in raw["data"]["records"]]
    assert raw == before
    assert parsed.model_dump()["data"] == expected
    assert parsed.response_count == parsed.total_count == 2
    assert set(parsed.model_dump()) == set(LedgerValuation.model_fields)
    assert len(WIRE_FIELDS) == 32 and len(REQUIRED_FIELDS) == 23
    assert parsed.data[0].serial_number == "0000123"
    for alias in (False, True):
        assert json.loads(parsed.model_dump_json(by_alias=alias))["data"] == expected


@pytest.mark.parametrize("key", sorted(REQUIRED_FIELDS))
@pytest.mark.parametrize("case", ["missing", "null", "invalid"])
def test_required_fields_in_last_record_are_checked(key: str, case: str) -> None:
    raw = complete()
    row = raw["data"]["records"][-1]
    if case == "missing":
        del row[key]
    else:
        row[key] = None if case == "null" else {"PRIVATE_SENTINEL": "never print me"}
    with pytest.raises(ContractError) as caught:
        validate_ledger_valuation_response(raw)
    assert "PRIVATE_SENTINEL" not in str(caught.value) and "never print me" not in str(caught.value)


@pytest.mark.parametrize("key", sorted(OPTIONAL_FIELDS))
def test_optional_missing_defaults_do_not_fill_raw(key: str) -> None:
    raw = complete()
    del raw["data"]["records"][-1][key]
    before = deepcopy(raw)
    value = getattr(validate_ledger_valuation_response(raw).data[-1], WIRE_FIELDS[key])
    expected = "" if key in BLANK_FIELDS else 0 if key == "change_quantity" else 0.0
    assert value == expected and type(value) is type(expected)
    assert raw == before


@pytest.mark.parametrize("key", sorted(OPTIONAL_FIELDS))
def test_optional_explicit_null_has_distinct_semantics(key: str) -> None:
    raw = complete()
    raw["data"]["records"][-1][key] = None
    if key in BLANK_FIELDS:
        assert getattr(validate_ledger_valuation_response(raw).data[-1], WIRE_FIELDS[key]) == ""
        assert raw["data"]["records"][-1][key] is None
    else:
        with pytest.raises(ContractError):
            validate_ledger_valuation_response(raw)


@pytest.mark.parametrize("count", [23, 30, 31, 32])
def test_observed_raw_key_counts_remain_unmodified(count: int) -> None:
    raw = complete()
    row = raw["data"]["records"][-1]
    remove = OPTIONAL_FIELDS if count == 23 else BLANK_FIELDS if count == 30 else {"settlement_date"} if count == 31 else set()
    for key in remove:
        del row[key]
    before = deepcopy(raw)
    assert len(row) == count
    parsed = validate_ledger_valuation_response(raw)
    assert len(parsed.data[-1].model_dump()) == 32 and raw == before


@pytest.mark.parametrize("location,key", [("root", k) for k in sorted(ROOT_KEYS)] + [("page", k) for k in sorted(PAGE_KEYS)])
def test_each_root_and_page_key_is_required(location: str, key: str) -> None:
    raw = complete()
    del (raw if location == "root" else raw["data"])[key]
    with pytest.raises(ContractError):
        validate_ledger_valuation_response(raw)


@pytest.mark.parametrize("location", ["root", "page", "last_record"])
def test_unknown_fields_are_rejected_without_logging_private_keys_or_values(location: str) -> None:
    raw = complete()
    target = raw if location == "root" else raw["data"] if location == "page" else raw["data"]["records"][-1]
    target["UNKNOWN_PRIVATE_KEY"] = "UNKNOWN_PRIVATE_VALUE"
    with pytest.raises(ContractError) as caught:
        validate_ledger_valuation_response(raw)
    assert "UNKNOWN_PRIVATE" not in str(caught.value)


@pytest.mark.parametrize("key,value", [
    ("total", -1), ("total", True), ("total", "2"), ("total", 1),
    ("size", 0), ("size", -1), ("size", 1), ("size", "20"),
    ("current", 0), ("current", -1), ("current", False),
    ("pages", 2), ("pages", -1), ("pages", 1.0),
    ("records", None), ("records", {}), ("records", ()),
    ("orders", [{}]), ("orders", None), ("orders", ()),
    ("optimize_count_sql", 1), ("hit_count", 0), ("search_count", "true"),
])
def test_all_pagination_fields_and_count_relationships(key: str, value: object) -> None:
    raw = complete()
    raw["data"][key] = value
    with pytest.raises(ContractError):
        validate_ledger_valuation_response(raw)


@pytest.mark.parametrize("key,value", [
    ("code", 1), ("code", 200), ("code", True), ("code", "0"),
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
        validate_ledger_valuation_response(raw)


@pytest.mark.parametrize("total,current", [(0, 1), (1, 3), (41, 4)])
def test_empty_page_preserves_nonzero_total_without_current_offset_assumption(
    total: int,
    current: int,
) -> None:
    raw = complete()
    raw["data"].update(records=[], total=total, current=current, pages=(total + 19) // 20)
    parsed = validate_ledger_valuation_response(raw)
    assert parsed.data == [] and parsed.response_count == 0 and parsed.total_count == total


def test_duplicate_rows_and_technical_boolean_values_are_not_business_enums() -> None:
    raw = complete()
    raw["data"]["records"][1] = deepcopy(raw["data"]["records"][0])
    raw["data"].update(optimize_count_sql=False, hit_count=True, search_count=False)
    before = deepcopy(raw)
    parsed = validate_ledger_valuation_response(raw)
    assert parsed.response_count == 2 and parsed.data[0] == parsed.data[1]
    assert raw == before


@pytest.mark.parametrize("message,expected", [(None, "success"), ("", ""), ("完成", "完成"), (b"valid", "valid")])
def test_message_and_trace_metadata_follow_existing_schema(message: bytes | str | None, expected: str) -> None:
    raw = complete()
    raw.update(msg=message, traceId=None)
    parsed = validate_ledger_valuation_response(raw)
    assert parsed.message == expected and parsed.request_id == "" and parsed.errors == []


@pytest.mark.parametrize("extra", [{"message": "primary"}, {"response_time": "2000-01-01 00:00:00"}, {"total": 2}])
def test_model_alias_compatibility_does_not_expand_collected_root_contract(extra: dict[str, int | str]) -> None:
    raw = complete() | extra
    LedgerValuation.model_validate(deepcopy(raw))
    with pytest.raises(ContractError):
        validate_ledger_valuation_response(raw)


@pytest.mark.parametrize("key", list(LedgerValuation.model_fields))
def test_every_public_root_field_is_required(key: str) -> None:
    output = validate_ledger_valuation_response(complete()).model_dump()
    del output[key]
    with pytest.raises(ContractError):
        validate_ledger_valuation_response(output, direction="output")


@pytest.mark.parametrize("key", list(WIRE_FIELDS.values()))
def test_every_public_last_record_field_is_required(key: str) -> None:
    output = validate_ledger_valuation_response(complete()).model_dump()
    del output["data"][-1][key]
    with pytest.raises(ContractError):
        validate_ledger_valuation_response(output, direction="output")


@pytest.mark.parametrize("key,value", [
    ("response_count", 1), ("response_count", 2.0), ("total_count", 1),
    ("total_count", -1), ("total_count", "2"), ("code", 1), ("code", True),
    ("errors", ["error"]), ("success", True), ("message", None),
    ("request_id", None), ("response_time", None),
])
def test_public_metadata_and_exact_counts(
    key: str,
    value: bool | float | int | list[str] | str | None,
) -> None:
    output = validate_ledger_valuation_response(complete()).model_dump()
    output[key] = value
    with pytest.raises(ContractError):
        validate_ledger_valuation_response(output, direction="output")


@pytest.mark.parametrize("key", INTEGER_FIELDS)
@pytest.mark.parametrize("value", ["-2", -2.0, False])
def test_public_integer_types_are_exact(key: str, value: bool | float | str) -> None:
    output = validate_ledger_valuation_response(complete()).model_dump()
    output["data"][-1][WIRE_FIELDS[key]] = value
    with pytest.raises(ContractError):
        validate_ledger_valuation_response(output, direction="output")


@pytest.mark.parametrize("location", ["root", "last_record"])
def test_public_unknown_fields_remain_rejected(location: str) -> None:
    output = validate_ledger_valuation_response(complete()).model_dump()
    (output if location == "root" else output["data"][-1])["UNKNOWN_PRIVATE_KEY"] = "PRIVATE_VALUE"
    with pytest.raises(ContractError) as caught:
        validate_ledger_valuation_response(output, direction="output")
    assert "UNKNOWN_PRIVATE_KEY" not in str(caught.value) and "PRIVATE_VALUE" not in str(caught.value)


@pytest.mark.parametrize("model,direction", [(LedgerValuationItem, "input"), (LedgerValuation, "unknown")])
def test_wrong_registration_and_direction_rejected(model: type[BaseModel], direction: str) -> None:
    with pytest.raises(ContractError):
        validate_ledger_valuation_response(complete(), model, direction=direction)


def test_generic_contract_is_not_relaxed_for_valuation_wrapper() -> None:
    with pytest.raises(ContractError):
        validate_response(complete(), LedgerValuation)



@pytest.mark.parametrize("key", FLOAT_FIELDS)
@pytest.mark.parametrize("value,expected", [(0, 0.0), ("-2.5", -2.5), (False, 0.0)])
def test_float_conversion_and_exact_public_type(key: str, value: bool | int | str, expected: float) -> None:
    raw = complete()
    raw["data"]["records"][-1][key] = value
    parsed = validate_ledger_valuation_response(raw)
    actual = getattr(parsed.data[-1], WIRE_FIELDS[key])
    assert actual == expected and type(actual) is float
    output = parsed.model_dump()
    output["data"][-1][WIRE_FIELDS[key]] = str(expected)
    with pytest.raises(ContractError):
        validate_ledger_valuation_response(output, direction="output")


@pytest.mark.parametrize("key", sorted(OPTIONAL_FIELDS))
def test_optional_invalid_objects_are_rejected_safely(key: str) -> None:
    raw = complete()
    raw["data"]["records"][-1][key] = {"PRIVATE_SENTINEL": "never print me"}
    with pytest.raises(ContractError) as caught:
        validate_ledger_valuation_response(raw)
    assert "PRIVATE_SENTINEL" not in str(caught.value) and "never print me" not in str(caught.value)


@pytest.mark.parametrize("key", INTEGER_FIELDS)
@pytest.mark.parametrize("value,expected", [(-3, -3), (0, 0), ("-3", -3), (2.0, 2), (False, 0)])
def test_full_schema_integer_conversion_is_not_narrowed(
    key: str,
    value: bool | float | int | str,
    expected: int,
) -> None:
    raw = complete()
    raw["data"]["records"][-1][key] = value
    actual = getattr(validate_ledger_valuation_response(raw).data[-1], WIRE_FIELDS[key])
    assert actual == expected and type(actual) is int


@pytest.mark.parametrize("key", STRING_FIELDS)
@pytest.mark.parametrize("value", ["", "  UNCHANGED  ", b"VALID_UTF8"])
def test_string_domain_is_defined_by_schema_not_extra_business_rules(key: str, value: bytes | str) -> None:
    raw = complete()
    raw["data"]["records"][-1][key] = value
    assert getattr(validate_ledger_valuation_response(raw).data[-1], WIRE_FIELDS[key]) == (value.decode() if isinstance(value, bytes) else value)
