"""Complete Transactions wire/page checks and approved ignored-field boundaries."""

from __future__ import annotations

from copy import deepcopy

import pytest

from lingxingapi.finance.schema import Transaction
from finance_transactions_contract import (
    IGNORED_RECORD_KEYS,
    WIRE_FIELDS,
    validate_transactions_response,
)
from finance_transactions_helpers import synthetic_response
from response_contract import ContractError


def test_complete_contract_keeps_raw_and_original_two_layer_output() -> None:
    raw = synthetic_response()
    before = deepcopy(raw)
    result = validate_transactions_response(raw)
    assert raw == before
    assert len(result.data) == result.response_count == 1
    assert len(result.data[0].model_dump()) == 64
    assert result.message == "success"


@pytest.mark.parametrize("key", sorted(WIRE_FIELDS))
def test_missing_modeled_record_keys_remain_rejected(key: str) -> None:
    raw = synthetic_response()
    del raw["data"]["records"][0][key]
    with pytest.raises(ContractError):
        validate_transactions_response(raw)


@pytest.mark.parametrize("key", sorted(IGNORED_RECORD_KEYS))
@pytest.mark.parametrize(
    "value", [None, "", "historical-nonempty", 0, {"unknown": "ignored"}]
)
def test_only_six_explicit_record_keys_are_ignored(key: str, value: dict[str, str] | int | str | None) -> None:
    raw = synthetic_response()
    raw["data"]["records"][0][key] = value
    parsed = validate_transactions_response(raw)
    assert key not in parsed.data[0].model_dump()
    del raw["data"]["records"][0][key]
    validate_transactions_response(raw)


@pytest.mark.parametrize("location", ["root", "page", "record"])
def test_unexpected_keys_block_the_independent_contract(location: str) -> None:
    raw = synthetic_response()
    target = (
        raw
        if location == "root"
        else raw["data"] if location == "page" else raw["data"]["records"][0]
    )
    target["unapproved"] = "synthetic-marker"
    with pytest.raises(ContractError) as caught:
        validate_transactions_response(raw)
    assert "synthetic-marker" not in str(caught.value)


@pytest.mark.parametrize(
    "name,expected",
    [
        ("business_reference_id", ""),
        ("seller_order_id", ""),
        ("merchant_order_id", ""),
        ("event_order_id", ""),
        ("msku", ""),
        ("lsku", ""),
        ("fnsku", ""),
        ("product_name", ""),
        ("settlement_id", 0),
        ("order_item_id", 0),
        ("removal_shipment_item_id", 0),
    ],
)
def test_explicit_null_conversion_is_preserved(name: str, expected: int | str) -> None:
    raw = synthetic_response()
    field = Transaction.model_fields[name]
    raw["data"]["records"][0][field.validation_alias or name] = None
    assert validate_transactions_response(raw).data[0].model_dump()[name] == expected


@pytest.mark.parametrize(
    "name", ["record_id", "event_type", "amount", "quantity", "company_id"]
)
def test_precise_types_do_not_gain_null_defaults(name: str) -> None:
    raw = synthetic_response()
    field = Transaction.model_fields[name]
    raw["data"]["records"][0][field.validation_alias or name] = None
    with pytest.raises(ContractError):
        validate_transactions_response(raw)


def test_empty_records_are_preserved_without_claiming_nonempty_coverage() -> None:
    raw = synthetic_response()
    raw["data"].update(records=[], total=0, pages=0)
    parsed = validate_transactions_response(raw)
    assert parsed.data == [] and parsed.response_count == parsed.total_count == 0


@pytest.mark.parametrize(
    "key,value",
    [
        ("total", "1"),
        ("size", 0),
        ("current", 0),
        ("pages", 2),
        ("orders", [{}]),
        ("maxLimit", 100),
        ("countId", "unobserved"),
        ("hitCount", 0),
    ],
)
def test_unverified_page_shapes_and_wrong_types_are_rejected(
    key: str,
    value: int | list[dict[str, object]] | str,
) -> None:
    raw = synthetic_response()
    raw["data"][key] = value
    with pytest.raises(ContractError):
        validate_transactions_response(raw)


def test_invalid_second_record_cannot_hide_behind_first() -> None:
    raw = synthetic_response()
    raw["data"]["records"] *= 2
    raw["data"]["total"] = 2
    raw["data"]["records"][1] = deepcopy(raw["data"]["records"][1])
    del raw["data"]["records"][1]["id"]
    with pytest.raises(ContractError):
        validate_transactions_response(raw)


@pytest.mark.parametrize(
    "msg, expected",
    [(None, "success"), ("success", "success"), ("操作成功", "操作成功"), ("", "")],
)
def test_response_message_round_trip(msg: str | None, expected: str) -> None:
    raw = synthetic_response()
    raw["msg"] = msg
    parsed = validate_transactions_response(raw)
    output = parsed.model_dump()
    assert parsed.message == output["message"] == expected
    assert validate_transactions_response(output, direction="output").message == expected


def test_reject_invalid_message_and_root_keys() -> None:
    raw = synthetic_response()
    for change in ({"msg": 123}, {"message": "success"}, {"unknown": 0}):
        with pytest.raises(ContractError):
            validate_transactions_response({**raw, **change})
    output = validate_transactions_response(raw).model_dump()
    for value in (None, 123):
        output["message"] = value
        with pytest.raises(ContractError):
            validate_transactions_response(output, direction="output")
    del raw["msg"]
    with pytest.raises(ContractError):
        validate_transactions_response(raw)
