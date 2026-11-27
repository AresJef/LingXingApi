"""Strict local wire contract, with every record key checked independently."""

from __future__ import annotations
from copy import deepcopy
import pytest
from finance_shipment_settlements_contract import validate_shipment_settlements_response
from response_contract import ContractError
from test_finance_shipment_settlements_schema import synthetic_record


def complete() -> dict[str, object]:
    return {
        "code": 1,
        "msg": "操作成功",
        "success": True,
        "traceId": "SYNTHETIC_TRACE",
        "data": {
            "records": [synthetic_record()],
            "total": 1,
            "size": 20,
            "current": 1,
            "pages": 1,
            "orders": [],
            "optimizeCountSql": True,
            "hitCount": False,
            "searchCount": True,
            "countId": None,
            "maxLimit": None,
        },
    }


def test_complete_every_field_values_and_input_unchanged() -> None:
    raw = complete()
    before = deepcopy(raw)
    p = validate_shipment_settlements_response(raw)
    assert (
        raw == before
        and p.code == 1
        and p.message == "操作成功"
        and p.response_count == 1
    )


@pytest.mark.parametrize("key", list(synthetic_record()))
def test_every_record_missing_key_rejected(key: str) -> None:
    raw = complete()
    del raw["data"]["records"][0][key]
    with pytest.raises(ContractError):
        validate_shipment_settlements_response(raw)


@pytest.mark.parametrize("where", ["root", "page", "record"])
def test_unknown_keys_block_even_when_pydantic_would_ignore(where: str) -> None:
    raw = complete()
    target = (
        raw
        if where == "root"
        else raw["data"] if where == "page" else raw["data"]["records"][0]
    )
    target["unknown"] = None
    with pytest.raises(ContractError):
        validate_shipment_settlements_response(raw)


@pytest.mark.parametrize("key", ["countId", "maxLimit", "orders"])
def test_unobserved_wrapper_nonempty_is_not_silently_accepted(key: str) -> None:
    raw = complete()
    raw["data"][key] = [{}] if key == "orders" else "unknown"
    with pytest.raises(ContractError):
        validate_shipment_settlements_response(raw)


@pytest.mark.parametrize("code,flag", [(0, True), (1, False), (True, True)])
def test_only_exact_endpoint_success(raw_unused: object=None, *, code: bool | int, flag: bool) -> None:
    raw = complete()
    raw.update(code=code, success=flag)
    with pytest.raises(ContractError):
        validate_shipment_settlements_response(raw)


@pytest.mark.parametrize("total,current", [(0, 0), (10, 11)])
def test_observed_empty_forms_and_nonzero_total_preserved(total: int, current: int) -> None:
    raw = complete()
    raw["data"].update(records=[], total=total, size=1, current=current, pages=total)
    p = validate_shipment_settlements_response(raw)
    assert p.data == [] and p.total_count == total


@pytest.mark.parametrize("keys", [("msg",), ("traceId",), ("msg", "traceId")])
def test_nullable_root_metadata_keeps_existing_sdk_fallbacks(keys: tuple[str, ...]) -> None:
    raw = complete()
    for key in keys:
        raw[key] = None
    parsed = validate_shipment_settlements_response(raw)
    assert parsed.message == ("success" if "msg" in keys else "操作成功")
    assert parsed.request_id == ("" if "traceId" in keys else "SYNTHETIC_TRACE")
