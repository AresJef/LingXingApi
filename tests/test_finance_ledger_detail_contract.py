"""LedgerDetail 完整响应契约的合成离线正反例。"""

from __future__ import annotations
from pydantic import BaseModel
from copy import deepcopy
import json
import pytest
from finance_ledger_detail_contract import (
    PAGE_KEYS, WIRE_FIELDS, validate_ledger_detail_response,
)
from lingxingapi.finance.schema import LedgerDetail, LedgerDetailItem
from response_contract import ContractError


def complete() -> dict[str, object]:
    """Synthetic data only; not a collected response or published fixture."""
    row = {
        "uniqueMd5": "SYNTHETIC_MD5", "uniqueMd5Idx": "0002",
        "referenceId": "00123", "sellerId": "SYNTHETIC_SELLER",
        "asin": "SYNTHETIC_ASIN", "msku": "SYNTHETIC_MSKU",
        "fnsku": "SYNTHETIC_FNSKU", "title": "", "eventType": "06",
        "eventTypeDesc": "Adjustments", "reason": "D", "date": "2026-10-01",
        "location": "US", "fulfillmentCenter": "TEST1", "disposition": "02",
        "dispositionDesc": "WAREHOUSE_DAMAGED", "quantity": -2,
    }
    return {
        "code": 1, "msg": "操作成功", "success": True,
        "traceId": "SYNTHETIC_TRACE", "data": {
            "records": [row, row | {"uniqueMd5Idx": 3, "quantity": 2}],
            "total": 2, "size": 500, "current": 1, "pages": 1,
            "orders": [], "optimizeCountSql": True, "hitCount": False,
            "searchCount": True, "countId": None, "maxLimit": None,
        },
    }


def test_complete_conversion_serialization_all_rows_without_mutation() -> None:
    raw = complete()
    before = deepcopy(raw)
    parsed = validate_ledger_detail_response(raw)
    assert raw == before
    expected = [
        {name: int(row[key]) if name in {"uid_idx", "quantity"} else row[key]
         for key, name in WIRE_FIELDS.items()}
        for row in raw["data"]["records"]
    ]
    assert parsed.model_dump()["data"] == expected
    assert parsed.response_count == parsed.total_count == 2
    assert set(parsed.model_dump()) == set(LedgerDetail.model_fields)
    assert "success" not in parsed.model_dump()
    assert parsed.data[0].quantity == -2
    for alias in [False, True]:
        assert json.loads(parsed.model_dump_json(by_alias=alias))["data"] == expected


@pytest.mark.parametrize("key", list(WIRE_FIELDS))
@pytest.mark.parametrize("case", ["missing", "null"])
def test_all_seventeen_second_record_fields_checked(key: str, case: str) -> None:
    raw = complete()
    row = raw["data"]["records"][1]
    if case == "missing":
        del row[key]
    else:
        row[key] = None
    with pytest.raises(ContractError):
        validate_ledger_detail_response(raw)


@pytest.mark.parametrize("where,keys", [("root", list(complete())), ("page", sorted(PAGE_KEYS))])
def test_every_wrapper_key_required(where: str, keys: list[str]) -> None:
    for key in keys:
        raw = complete()
        del (raw if where == "root" else raw["data"])[key]
        with pytest.raises(ContractError):
            validate_ledger_detail_response(raw)


@pytest.mark.parametrize("where", ["root", "page", "last_record"])
def test_unknown_field_rejected(where: str) -> None:
    raw = complete()
    target = raw if where == "root" else raw["data"] if where == "page" else raw["data"]["records"][-1]
    target["UNKNOWN_PRIVATE_VALUE"] = "do not log this value"
    with pytest.raises(ContractError) as exc:
        validate_ledger_detail_response(raw)
    assert "do not log" not in str(exc.value)
    assert "UNKNOWN_PRIVATE_VALUE" not in str(exc.value)


@pytest.mark.parametrize("key,value", [
    ("size", 0), ("current", 0), ("total", -1), ("pages", 2),
    ("size", True), ("total", 1), ("orders", [{}]), ("countId", "id"),
    ("maxLimit", 100), ("hitCount", 0), ("optimizeCountSql", 1),
    ("searchCount", "true"), ("records", None),
])
def test_wrapper_differences_rejected(
    key: str,
    value: bool | int | list[dict[str, object]] | str | None,
) -> None:
    raw = complete()
    raw["data"][key] = value
    with pytest.raises(ContractError):
        validate_ledger_detail_response(raw)


@pytest.mark.parametrize("total", [0, 5])
def test_empty_records_count_does_not_claim_nonempty_coverage(total: int) -> None:
    raw = complete()
    raw["data"].update(records=[], total=total, pages=int(total > 0))
    parsed = validate_ledger_detail_response(raw)
    assert parsed.response_count == 0 and parsed.total_count == total


@pytest.mark.parametrize("key,value", [("code", 0), ("code", True), ("success", False), ("success", 1)])
def test_exact_success_boundary(key: str, value: bool | int) -> None:
    raw = complete()
    raw[key] = value
    with pytest.raises(ContractError):
        validate_ledger_detail_response(raw)


@pytest.mark.parametrize("message,expected", [(None, "success"), ("", ""), ("完成", "完成")])
def test_message_and_generated_metadata(message: str | None, expected: str) -> None:
    raw = complete()
    raw.update(msg=message, traceId=None)
    parsed = validate_ledger_detail_response(raw)
    assert parsed.message == expected and parsed.request_id == ""
    assert parsed.errors == [] and isinstance(parsed.response_time, str)


@pytest.mark.parametrize("value", [-3, 0, 2, "-3", 2.0, False])
def test_original_integer_conversions_not_restricted(value: bool | float | int | str) -> None:
    raw = complete()
    raw["data"]["records"][1]["quantity"] = value
    assert validate_ledger_detail_response(raw).data[1].quantity == int(value)


def test_existing_string_and_future_code_semantics_preserved() -> None:
    raw = complete()
    raw["data"]["records"][0].update(
        referenceId=" 00123 ", date="unparsed time +09:00", eventType="99",
        eventTypeDesc="FutureEvent", disposition="99", dispositionDesc="FUTURE_STATUS",
    )
    parsed = validate_ledger_detail_response(raw)
    assert parsed.data[0].reference_id == " 00123 "
    assert parsed.data[0].event_date == "unparsed time +09:00"
    assert parsed.data[0].event_type_code == "99"


@pytest.mark.parametrize("key,value", [("response_count", 1), ("total_count", 1), ("code", 0), ("errors", ["error"]), ("success", True)])
def test_public_output_mutations_rejected(key: str, value: bool | int | list[str]) -> None:
    output = validate_ledger_detail_response(complete()).model_dump()
    output[key] = value
    with pytest.raises(ContractError):
        validate_ledger_detail_response(output, direction="output")


@pytest.mark.parametrize("value", ["-2", -2.0, False])
def test_public_output_exact_types(value: bool | float | str) -> None:
    output = validate_ledger_detail_response(complete()).model_dump()
    output["data"][0]["quantity"] = value
    with pytest.raises(ContractError):
        validate_ledger_detail_response(output, direction="output")


@pytest.mark.parametrize("model,direction", [(LedgerDetailItem, "input"), (LedgerDetail, "unknown")])
def test_registration_and_direction_rejected(model: type[BaseModel], direction: str) -> None:
    with pytest.raises(ContractError):
        validate_ledger_detail_response(complete(), model, direction=direction)
