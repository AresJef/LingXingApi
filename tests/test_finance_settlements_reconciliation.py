"""Synthetic Settlement cases, with approved field examples checked explicitly."""

from __future__ import annotations

from datetime import date
import datetime
from copy import deepcopy
import json

import pytest
from pydantic import ValidationError

from lingxingapi import fields, utils
from lingxingapi.finance import schema
from lingxingapi.finance.schema import (
    Settlement,
    SettlementAccountInfo,
    SettlementReconciliation,
    Settlements,
)


def month_values(**changes: object) -> dict[str, object]:
    return {"checkStatus": "未对账", "checkUser": None, "checkDate": None, **changes}


def settlement_values(months: object) -> dict[str, object]:
    """Supply unrelated required fields without using private raw evidence as a fixture."""
    return {
        "sid": 1,
        "sellerId": "SYNTHETIC_SELLER",
        "storeName": "示例店铺",
        "countryCode": "US",
        "traceId": "",
        "settlementId": "",
        "id": "SYNTHETIC_SETTLEMENT",
        "comment": None,
        "processingStatus": "Closed",
        "fundTransferStatus": "Unknown",
        "accountType": "Standard",
        "originalTotalCurrencyCode": "USD",
        "originalTotalCurrencyAmount": 0,
        "convertedTotalCurrencyCode": "USD",
        "convertedTotalCurrencyAmount": 0,
        "convertedTotalCurrencyAmountToOrigin": 0,
        "financialEventGroupId": "",
        "financialEventsAmount": 0,
        "reconciliationResult": "未对账",
        "reconciliationResultMap": months,
        "remittanceRate": 0,
        "accountInfo": None,
        "accountTail": None,
        "sale": dict.fromkeys(
            ("product", "freight", "packing", "other", "tax", "sale"), 0
        ),
        "refund": dict.fromkeys(("saleRefund", "feeRefund", "tax", "refund"), 0),
        "pay": dict.fromkeys(
            ("amazon", "storage", "ad", "promotion", "other", "pay"), 0
        ),
        "transfer": dict.fromkeys(
            (
                "beginningBalanceCurrencyAmount",
                "originalTotalCurrencyAmount",
                "creditCardDeduction",
                "previousReserveAmount",
                "currentReserveAmount",
                "convertedTotalCurrencyAmount",
            ),
            0,
        ),
        "financialEventGroupStartLocale": "2026-11-01T00:00:00+00:00",
        "financialEventGroupEndLocale": "2026-11-05T00:00:00+00:00",
        "fundTransferDateLocale": "",
        "fundTransferDate": "",
        "bucket": "",
        "s3FileKey": "",
        "originCurrencyIcon": "$",
        "convertCurrencyIcon": "$",
    }


@pytest.mark.parametrize(
    "source,expected",
    [
        ("2026-11", "2026-11-01"),
        ("2026-01", "2026-01-01"),
        ("2026-12", "2026-12-01"),
        ("2024-02", "2024-02-01"),
        ("2024-02-29", "2024-02-29"),
        ("2026-11-15", "2026-11-15"),
        ("2026-02-30", "2026-02-28"),
    ],
)
def test_month_keys_use_the_existing_date_parser(source: str, expected: str) -> None:
    raw = settlement_values({source: month_values()})
    before = deepcopy(raw)
    parsed = Settlement.model_validate(raw)
    assert list(parsed.reconciliation_result_map) == [expected]
    assert type(next(iter(parsed.reconciliation_result_map))) is str
    expected_item = {"check_status": "未对账", "check_user": "", "check_date": ""}
    assert parsed.model_dump()["reconciliation_result_map"] == {expected: expected_item}
    assert json.loads(parsed.model_dump_json())["reconciliation_result_map"] == {
        expected: expected_item
    }
    assert raw == before


def test_parser_receives_the_shared_default_date(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []
    original = fields.parse_str

    def tracked(value: str, *, default: date) -> datetime:
        calls.append((value, default))
        return original(value, default=default)

    monkeypatch.setattr(fields, "parse_str", tracked)
    Settlement.model_validate(settlement_values({"2026-11": month_values()}))
    assert calls == [("2026-11", utils.DEFAULT_DATE)]
    assert utils.DEFAULT_DATE.day == 1


def test_multiple_months_keep_each_independent_item_and_order() -> None:
    raw = settlement_values(
        {
            "2026-10": month_values(),
            "2026-11": month_values(
                checkStatus="示例其他状态",
                checkUser="示例对账人",
                checkDate="2026-11-05",
            ),
        }
    )
    parsed = Settlement.model_validate(raw)
    assert list(parsed.reconciliation_result_map) == ["2026-10-01", "2026-11-01"]
    assert parsed.reconciliation_result_map["2026-10-01"].check_user == ""
    assert parsed.reconciliation_result_map["2026-11-01"].model_dump() == {
        "check_status": "示例其他状态",
        "check_user": "示例对账人",
        "check_date": "2026-11-05",
    }


@pytest.mark.parametrize("value", [None, "", "示例文本"])
def test_nullable_strings_keep_the_existing_converter_behavior(value: str | None) -> None:
    item = SettlementReconciliation.model_validate(
        month_values(checkUser=value, checkDate=value)
    )
    expected = "" if value is None else value
    assert item.check_user == item.check_date == expected


@pytest.mark.parametrize("key", ["checkStatus", "checkUser", "checkDate"])
def test_month_child_fields_remain_required(key: str) -> None:
    raw = month_values()
    del raw[key]
    with pytest.raises(ValidationError) as caught:
        SettlementReconciliation.model_validate(raw)
    assert caught.value.errors(include_input=False)[0]["type"] == "missing"


def test_status_null_does_not_gain_a_default_or_converter() -> None:
    with pytest.raises(ValidationError):
        SettlementReconciliation.model_validate(month_values(checkStatus=None))


def test_missing_map_is_rejected_and_empty_map_is_preserved() -> None:
    raw = settlement_values({})
    assert Settlement.model_validate(raw).reconciliation_result_map == {}
    del raw["reconciliationResultMap"]
    with pytest.raises(ValidationError) as caught:
        Settlement.model_validate(raw)
    assert any(e["type"] == "missing" for e in caught.value.errors(include_input=False))


@pytest.mark.parametrize("value", [None, [], "", 0])
def test_non_mapping_inputs_are_rejected(value: int | list[object] | str | None) -> None:
    with pytest.raises(ValidationError):
        Settlement.model_validate(settlement_values(value))


@pytest.mark.parametrize("value", [None, [], "", 0])
def test_non_object_month_items_are_rejected(value: int | list[object] | str | None) -> None:
    with pytest.raises(ValidationError):
        Settlement.model_validate(settlement_values({"2026-11": value}))


def test_reconciliation_month_overflow_uses_rstimes_date() -> None:
    raw = settlement_values({"2026-13": month_values()})
    before = deepcopy(raw)
    assert list(Settlement.model_validate(raw).reconciliation_result_map) == ["2026-12-01"]
    assert raw == before


@pytest.mark.parametrize("key", ["", "not-a-date", "2026-00", None])
def test_unparseable_or_null_keys_are_rejected(key: str | None) -> None:
    raw = settlement_values({key: month_values()})
    before = deepcopy(raw)
    with pytest.raises(ValidationError):
        Settlement.model_validate(raw)
    assert raw == before


@pytest.mark.parametrize("same_values", [True, False])
def test_different_keys_that_normalize_to_one_date_never_overwrite(same_values: bool) -> None:
    second = month_values() if same_values else month_values(checkStatus="示例其他状态")
    raw = settlement_values({"2026-11": month_values(), "2026-11-01": second})
    before = deepcopy(raw)
    with pytest.raises(ValidationError) as caught:
        Settlement.model_validate(raw)
    issue = caught.value.errors(include_input=False)[0]
    assert issue["loc"] == ("reconciliationResultMap",)
    assert issue["type"] == "value_error" and "重复" in issue["msg"]
    assert raw == before


def test_full_date_keys_are_idempotent_and_response_stays_two_layers() -> None:
    row = settlement_values({"2026-11-01": month_values()})
    raw = {"code": 0, "msg": None, "data": {"total": 1, "records": [row]}}
    before = deepcopy(raw)
    parsed = Settlements.model_validate(deepcopy(raw))
    assert isinstance(parsed.data, list) and len(parsed.data) == 1
    assert parsed.response_count == parsed.total_count == 1
    assert list(parsed.data[0].reconciliation_result_map) == ["2026-11-01"]
    assert raw == before


def test_declared_examples_and_schema_keep_required_aliases() -> None:
    child = SettlementReconciliation.model_json_schema()
    assert set(child["required"]) == {"checkStatus", "checkUser", "checkDate"}
    assert child["properties"]["checkStatus"]["type"] == "string"
    field = Settlement.model_fields["reconciliation_result_map"]
    assert field.is_required() and field.validation_alias == "reconciliationResultMap"
    (example,) = field.examples
    assert example and all(len(k) == 10 for k in example)
    wire_map = {
        k: {
            field.validation_alias or name: item[name]
            for name, field in SettlementReconciliation.model_fields.items()
        }
        for k, item in example.items()
    }
    parsed = Settlement.model_validate(settlement_values(wire_map))
    assert parsed.model_dump()["reconciliation_result_map"] == example
    assert "reconciliationResultMap" in Settlement.model_json_schema()["required"]
    assert (
        "reconciliation_result_map"
        in Settlement.model_json_schema(mode="serialization", by_alias=False)[
            "properties"
        ]
    )


@pytest.mark.parametrize(
    "present,value", [(True, "US"), (True, ""), (True, None), (False, None)]
)
def test_explicitly_ignored_customer_country_code_never_becomes_a_field(
    present: bool,
    value: str | None,
) -> None:
    raw = settlement_values({"2026-11": month_values()})
    expected = Settlement.model_validate(deepcopy(raw)).model_dump()
    if present:
        raw["customerCountryCode"] = value
    original = deepcopy(raw)
    parsed = Settlement.model_validate(raw)
    assert parsed.model_dump() == expected
    assert parsed.model_dump(by_alias=True) == expected
    assert json.loads(parsed.model_dump_json()) == expected
    assert raw == original
    assert "customer_country_code" not in Settlement.model_fields
    assert all(
        (field.validation_alias or name) != "customerCountryCode"
        for name, field in Settlement.model_fields.items()
    )
    assert not hasattr(parsed, "customer_country_code")
    assert not hasattr(parsed, "customerCountryCode")
    assert "customerCountryCode" not in Settlement.model_json_schema()["properties"]


@pytest.mark.parametrize(
    "name,alias",
    [
        ("settlement_file_bucket", "bucket"),
        ("settlement_file_key", "s3FileKey"),
    ],
)
def test_file_locator_alias_examples_and_empty_values(name: str, alias: str) -> None:
    field = Settlement.model_fields[name]
    assert field.is_required() and field.annotation is str
    assert field.validation_alias == alias and len(field.examples) == 1
    (example,) = field.examples
    assert isinstance(example, str) and example
    for value in (example, ""):
        raw = settlement_values({})
        raw[alias] = value
        original = deepcopy(raw)
        parsed = Settlement.model_validate(raw)
        assert getattr(parsed, name) == value
        assert parsed.model_dump()[name] == value
        assert parsed.model_dump(by_alias=True)[name] == value
        assert json.loads(parsed.model_dump_json())[name] == value
        assert alias not in parsed.model_dump()
        assert raw == original
    assert alias in Settlement.model_json_schema()["required"]


@pytest.mark.parametrize("alias", ["bucket", "s3FileKey"])
@pytest.mark.parametrize("present", [True, False])
def test_file_locator_null_or_missing_does_not_gain_a_default(
    alias: str, present: bool
) -> None:
    raw = settlement_values({})
    if present:
        raw[alias] = None
    else:
        del raw[alias]
    with pytest.raises(ValidationError) as caught:
        Settlement.model_validate(raw)
    assert [
        (e["loc"], e["type"]) for e in caught.value.errors(include_input=False)
    ] == [((alias,), "string_type" if present else "missing")]


def test_file_locator_values_are_opaque_and_response_remains_flat() -> None:
    row = settlement_values({})
    row.update(bucket="SYNTHETIC_BUCKET", s3FileKey="folder/a b%2F文件.txt?opaque")
    raw = {"code": 0, "data": {"total": 1, "records": [row]}}
    original = deepcopy(raw)
    parsed = Settlements.model_validate(deepcopy(raw))
    assert isinstance(parsed.data, list) and len(parsed.data) == 1
    assert parsed.data[0].settlement_file_bucket == row["bucket"]
    assert parsed.data[0].settlement_file_key == row["s3FileKey"]
    assert parsed.response_count == parsed.total_count == 1
    assert raw == original


@pytest.mark.parametrize(
    "name,alias",
    [
        ("settlement_currency_symbol", "originCurrencyIcon"),
        ("transfer_currency_symbol", "convertCurrencyIcon"),
    ],
)
def test_currency_symbol_alias_examples_and_required_schema(name: str, alias: str) -> None:
    field = Settlement.model_fields[name]
    assert field.is_required() and field.validation_alias == alias
    assert len(field.examples) == 1 and field.examples[0]
    for value in (*field.examples, "", "CA$", "JP¥", "￡"):
        raw = settlement_values({})
        raw[alias] = value
        original = deepcopy(raw)
        parsed = Settlement.model_validate(raw)
        assert type(getattr(parsed, name)) is str
        assert getattr(parsed, name) == value
        for aliases in (False, True):
            assert parsed.model_dump(by_alias=aliases)[name] == value
            assert json.loads(parsed.model_dump_json(by_alias=aliases))[name] == value
        assert raw == original
    assert alias in Settlement.model_json_schema()["required"]
    assert Settlement.model_json_schema()["properties"][alias]["type"] == "string"


@pytest.mark.parametrize("alias", ["originCurrencyIcon", "convertCurrencyIcon"])
def test_currency_symbols_remain_required_without_defaults(alias: str) -> None:
    raw = settlement_values({})
    del raw[alias]
    with pytest.raises(ValidationError) as caught:
        Settlement.model_validate(raw)
    assert [
        (e["loc"], e["type"]) for e in caught.value.errors(include_input=False)
    ] == [((alias,), "missing")]


def test_transfer_symbol_null_converts_without_filling_the_currency_code() -> None:
    raw = settlement_values({})
    raw.update(convertCurrencyIcon=None, convertedTotalCurrencyCode="")
    original = deepcopy(raw)
    parsed = Settlement.model_validate(raw)
    assert type(parsed.transfer_currency_symbol) is str
    assert parsed.transfer_currency_symbol == parsed.transfer_currency_code == ""
    assert parsed.model_dump()["transfer_currency_symbol"] == ""
    assert json.loads(parsed.model_dump_json())["transfer_currency_symbol"] == ""
    assert raw == original


def test_settlement_symbol_null_does_not_gain_a_converter() -> None:
    raw = settlement_values({})
    raw["originCurrencyIcon"] = None
    with pytest.raises(ValidationError) as caught:
        Settlement.model_validate(raw)
    assert [
        (e["loc"], e["type"]) for e in caught.value.errors(include_input=False)
    ] == [(("originCurrencyIcon",), "string_type")]


def test_currency_symbols_keep_complete_response_flattening() -> None:
    row = settlement_values({})
    row.update(originCurrencyIcon="￡", convertCurrencyIcon=None)
    parsed = Settlements.model_validate(
        {"code": 0, "data": {"total": 1, "records": [row]}}
    )
    assert isinstance(parsed.data, list) and len(parsed.data) == 1
    assert parsed.data[0].settlement_currency_symbol == "￡"
    assert parsed.data[0].transfer_currency_symbol == ""
    assert parsed.response_count == parsed.total_count == 1


def account_info_values(**changes: object) -> dict[str, object]:
    """Shape also observed in two saved objects; this helper builds test inputs."""
    return {
        "id": 1,
        "paymentId": None,
        "isManual": 1,
        "isReceived": 1,
        "platform": None,
        "receivedTime": None,
        **changes,
    }


@pytest.mark.parametrize("account_id", [1, 2])
def test_account_info_observed_object_shapes_and_normalized_examples(account_id: int) -> None:
    raw = account_info_values(id=account_id)
    original = deepcopy(raw)
    parsed = SettlementAccountInfo.model_validate(raw)
    expected = {
        "account_id": account_id,
        "payment_id": 0,
        "is_manual": 1,
        "is_received": 1,
        "platform": "",
        "received_time": "",
    }
    assert parsed.model_dump() == expected
    assert json.loads(parsed.model_dump_json()) == expected
    assert list(SettlementAccountInfo.model_fields) == list(expected)
    for name, value in expected.items():
        assert type(getattr(parsed, name)) is type(value)
    assert raw == original
    row = settlement_values({})
    row["accountInfo"] = raw
    nested = Settlement.model_validate(row)
    assert nested.settlement_account_info == parsed
    assert not hasattr(nested, "banck_account_info")
    for aliases in (False, True):
        assert (
            nested.model_dump(by_alias=aliases)["settlement_account_info"] == expected
        )
        assert (
            json.loads(nested.model_dump_json(by_alias=aliases))[
                "settlement_account_info"
            ]
            == expected
        )
    shown = Settlement.model_fields["settlement_account_info"].examples[0]
    replay = SettlementAccountInfo.model_validate(
        shown, by_name=True, by_alias=False
    ).model_dump()
    assert replay == shown and shown["payment_id"] == 0
    for name, field in SettlementAccountInfo.model_fields.items():
        assert len(field.examples) == 1
        assert type(field.examples[0]) is type(expected[name])


def test_account_info_null_is_none_and_the_parent_key_is_still_required() -> None:
    raw = settlement_values({})
    parsed = Settlement.model_validate(raw)
    assert parsed.settlement_account_info is None
    assert parsed.model_dump()["settlement_account_info"] is None
    assert json.loads(parsed.model_dump_json())["settlement_account_info"] is None
    del raw["accountInfo"]
    with pytest.raises(ValidationError) as caught:
        Settlement.model_validate(raw)
    assert [
        (e["loc"], e["type"]) for e in caught.value.errors(include_input=False)
    ] == [(("accountInfo",), "missing")]


@pytest.mark.parametrize("value", [{}, "", [], 0])
def test_account_info_does_not_replace_invalid_objects_with_defaults(
    value: dict[str, object] | int | list[object] | str,
) -> None:
    raw = settlement_values({})
    raw["accountInfo"] = value
    with pytest.raises(ValidationError):
        Settlement.model_validate(raw)


@pytest.mark.parametrize(
    "key", ["id", "paymentId", "isManual", "isReceived", "platform", "receivedTime"]
)
def test_account_info_children_remain_required_even_when_nullable(key: str) -> None:
    raw = account_info_values()
    del raw[key]
    with pytest.raises(ValidationError) as caught:
        SettlementAccountInfo.model_validate(raw)
    assert [
        (e["loc"], e["type"]) for e in caught.value.errors(include_input=False)
    ] == [((key,), "missing")]


@pytest.mark.parametrize("value,expected", [(None, 0), ("", 0), ("123", 123), (0, 0)])
def test_account_payment_id_uses_the_existing_integer_converter(
    value: int | str | None,
    expected: int,
) -> None:
    parsed = SettlementAccountInfo.model_validate(account_info_values(paymentId=value))
    assert type(parsed.payment_id) is int and parsed.payment_id == expected


@pytest.mark.parametrize(
    "key,name", [("platform", "platform"), ("receivedTime", "received_time")]
)
@pytest.mark.parametrize("value", [None, "", "synthetic-string"])
def test_account_strings_use_existing_converter_without_date_parsing(
    key: str, name: str, value: str | None
) -> None:
    parsed = SettlementAccountInfo.model_validate(account_info_values(**{key: value}))
    assert type(getattr(parsed, name)) is str
    assert getattr(parsed, name) == ("" if value is None else value)


@pytest.mark.parametrize("key", ["id", "isManual", "isReceived"])
def test_account_plain_integer_fields_do_not_gain_null_conversion(key: str) -> None:
    with pytest.raises(ValidationError):
        SettlementAccountInfo.model_validate(account_info_values(**{key: None}))


@pytest.mark.parametrize("value", [None, account_info_values()])
def test_account_info_keeps_two_layer_complete_response_output(value: dict[str, int | None] | None) -> None:
    row = settlement_values({})
    row["accountInfo"] = value
    parsed = Settlements.model_validate(
        {"code": 0, "data": {"total": 1, "records": [row]}}
    )
    assert isinstance(parsed.data, list) and len(parsed.data) == 1
    expected = (
        None
        if value is None
        else SettlementAccountInfo.model_validate(value).model_dump()
    )
    assert parsed.model_dump()["data"][0]["settlement_account_info"] == expected
    assert parsed.response_count == parsed.total_count == 1


def test_account_schema_keeps_aliases_nullable_parent_and_no_defaults() -> None:
    field = Settlement.model_fields["settlement_account_info"]
    assert field.is_required() and field.validation_alias == "accountInfo"
    child = SettlementAccountInfo.model_json_schema()
    assert set(child["required"]) == {
        "id",
        "paymentId",
        "isManual",
        "isReceived",
        "platform",
        "receivedTime",
    }
    assert all(f.is_required() for f in SettlementAccountInfo.model_fields.values())
    parent = Settlement.model_json_schema()
    assert "accountInfo" in parent["required"]
    assert {tuple(x) for x in parent["properties"]["accountInfo"]["anyOf"]} == {
        ("$ref",),
        ("type",),
    }
    assert any(
        x.get("type") == "null" for x in parent["properties"]["accountInfo"]["anyOf"]
    )


SETTLEMENT_FIELD_ORDER = (
    "sid",
    "seller_id",
    "seller_name",
    "country_code",
    "settlement_id",
    "settlement_number",
    "financial_event_group_id",
    "account_type",
    "settlement_note",
    "settlement_start_time_loc",
    "settlement_end_time_loc",
    "processing_status",
    "settlement_currency_code",
    "settlement_currency_symbol",
    "settlement_amt",
    "settlement_events_amt",
    "income",
    "refund",
    "expense",
    "transfer",
    "transfer_status",
    "transfer_currency_code",
    "transfer_currency_symbol",
    "transfer_amt",
    "transfer_to_settlement_amt",
    "remittance_rate",
    "transfer_time_utc",
    "transfer_time_loc",
    "trace_number",
    "bank_account_last_digits",
    "reconciliation_result",
    "reconciliation_result_map",
    "settlement_account_info",
    "settlement_file_bucket",
    "settlement_file_key",
)


FIRST_NINE = {
    "sid": "sid",
    "seller_id": "sellerId",
    "seller_name": "storeName",
    "country_code": "countryCode",
    "trace_number": "traceId",
    "settlement_id": "settlementId",
    "settlement_number": "id",
    "settlement_note": "comment",
    "processing_status": "processingStatus",
}


def test_confirmed_settlement_fields_keep_order_aliases_and_single_examples() -> None:
    assert list(Settlement.model_fields) == list(SETTLEMENT_FIELD_ORDER)
    assert len(Settlement.model_fields) == 35
    assert "settlement_status" not in Settlement.model_fields
    for name, alias in FIRST_NINE.items():
        field = Settlement.model_fields[name]
        assert (field.validation_alias or name) == alias
        assert field.is_required() and len(field.examples) == 1
        assert field.description and "\n" not in field.description
        assert "\\n" not in field.description
        json.dumps(field.examples)


@pytest.mark.parametrize("alias", FIRST_NINE.values())
def test_first_nine_documentation_does_not_make_missing_fields_optional(alias: str) -> None:
    raw = settlement_values({})
    del raw[alias]
    with pytest.raises(ValidationError) as caught:
        Settlement.model_validate(raw)
    assert [
        (e["loc"], e["type"]) for e in caught.value.errors(include_input=False)
    ] == [((alias,), "missing")]


@pytest.mark.parametrize("value", [None, ""])
def test_first_nine_keep_id_and_note_converters(value: str | None) -> None:
    raw = settlement_values({})
    raw.update(settlementId=value, comment=value)
    parsed = Settlement.model_validate(raw)
    assert type(parsed.settlement_id) is int and parsed.settlement_id == 0
    assert type(parsed.settlement_note) is str and parsed.settlement_note == ""


@pytest.mark.parametrize(
    "status", ["Open", "Pending", "Closed", "Reconciled", "SYNTHETIC_OTHER"]
)
def test_processing_status_rename_does_not_add_an_enum(status: str) -> None:
    raw = settlement_values({})
    raw["processingStatus"] = status
    parsed = Settlement.model_validate(raw)
    assert parsed.processing_status == status
    assert not hasattr(parsed, "settlement_status")
    for aliases in (False, True):
        assert parsed.model_dump(by_alias=aliases)["processing_status"] == status
        assert (
            json.loads(parsed.model_dump_json(by_alias=aliases))["processing_status"]
            == status
        )
        assert "settlement_status" not in parsed.model_dump(by_alias=aliases)


def test_processing_status_schema_keeps_wire_alias_and_renames_public_output() -> None:
    validation = Settlement.model_json_schema()
    assert "processingStatus" in validation["required"]
    assert validation["properties"]["processingStatus"]["type"] == "string"
    serialization = Settlement.model_json_schema(mode="serialization", by_alias=False)
    assert "processing_status" in serialization["required"]
    assert "settlement_status" not in serialization["properties"]


RENAMED_SETTLEMENT_FIELDS = (
    (None, "", "fund_transfer_status", "transfer_status", "fundTransferStatus"),
    (
        None,
        "",
        "settlement_event_group_id",
        "financial_event_group_id",
        "financialEventGroupId",
    ),
    ("refund", "refund", "other_refunds", "fee_refunds", "feeRefund"),
    ("pay", "expense", "inventory_fees", "storage_fees", "storage"),
    ("pay", "expense", "promotion_rebates", "promotion_amt", "promotion"),
    (
        "transfer",
        "transfer",
        "receivable",
        "current_settlement_amt",
        "originalTotalCurrencyAmount",
    ),
    (
        "transfer",
        "transfer",
        "prior_reserve_balance",
        "returned_reserve_amt",
        "previousReserveAmount",
    ),
    (
        "transfer",
        "transfer",
        "current_reserve_balance",
        "current_reserve_amt",
        "currentReserveAmount",
    ),
    (
        "transfer",
        "transfer",
        "settlement",
        "receivable_amt",
        "convertedTotalCurrencyAmount",
    ),
)


@pytest.mark.parametrize("value", [-12.5, 0.0, 12.5])
def test_renamed_summary_values_keep_signs_wire_input_and_public_output(value: float) -> None:
    row = settlement_values({})
    row.update(
        fundTransferStatus="SYNTHETIC_FUTURE_STATUS",
        financialEventGroupId="SYNTHETIC_EVENT_GROUP",
    )
    for wire_parent, _, _, _, wire in RENAMED_SETTLEMENT_FIELDS:
        if wire_parent:
            row[wire_parent][wire] = value
    raw = {"code": 0, "data": {"total": 1, "records": [row]}}
    original = deepcopy(raw)
    parsed = Settlements.model_validate(deepcopy(raw))
    assert isinstance(parsed.data, list) and len(parsed.data) == 1
    assert parsed.response_count == parsed.total_count == 1
    for aliases in (False, True):
        dump = parsed.model_dump(by_alias=aliases)["data"][0]
        json_dump = json.loads(parsed.model_dump_json(by_alias=aliases))["data"][0]
        for wire_parent, public_parent, old, new, wire in RENAMED_SETTLEMENT_FIELDS:
            expected = row[wire_parent][wire] if wire_parent else row[wire]
            for output in (dump, json_dump):
                item = output[public_parent] if public_parent else output
                assert item[new] == expected and type(item[new]) is type(expected)
                assert old not in item and wire not in item
    assert raw == original


@pytest.mark.parametrize("entry", RENAMED_SETTLEMENT_FIELDS)
@pytest.mark.parametrize("present", [True, False])
def test_renamed_summary_fields_keep_null_rejection_and_required_keys(
    entry: tuple[str | None, str, str, str, str],
    present: bool,
) -> None:
    wire_parent, _, _, _, wire = entry
    raw = settlement_values({})
    item = raw[wire_parent] if wire_parent else raw
    if present:
        item[wire] = None
    else:
        del item[wire]
    with pytest.raises(ValidationError) as caught:
        Settlement.model_validate(raw)
    loc = (wire_parent, wire) if wire_parent else (wire,)
    assert [
        (e["loc"], e["type"]) for e in caught.value.errors(include_input=False)
    ] == [
        (
            loc,
            ("float_type" if wire_parent else "string_type") if present else "missing",
        )
    ]


@pytest.mark.parametrize("currencies", [("USD", "USD"), ("SEK", "EUR")])
def test_accounting_components_remain_separate_from_actual_transfer(currencies: tuple[str, str]) -> None:
    raw = settlement_values({})
    raw.update(
        originalTotalCurrencyCode=currencies[0],
        convertedTotalCurrencyCode=currencies[1],
        originalTotalCurrencyAmount=31.25,
        convertedTotalCurrencyAmount=8.25,
    )
    raw["transfer"].update(
        originalTotalCurrencyAmount=-2.5,
        previousReserveAmount=12.0,
        currentReserveAmount=21.75,
        convertedTotalCurrencyAmount=31.25,
    )
    parsed = Settlement.model_validate(raw)
    assert parsed.transfer.current_settlement_amt == -2.5
    assert parsed.transfer.returned_reserve_amt == 12.0
    assert parsed.transfer.current_reserve_amt == 21.75
    assert parsed.transfer.receivable_amt == 31.25
    assert parsed.transfer_amt == 8.25
    # The descriptions explain accounting relationships without enforcing them.
    assert parsed.transfer.current_settlement_amt != (
        parsed.income.total_income
        + parsed.refund.total_refunds
        + parsed.expense.total_expense
    )


def test_renamed_summary_schema_keeps_wire_aliases_and_one_typed_example() -> None:
    models = {
        None: Settlement,
        "refund": schema.SettlementRefund,
        "pay": schema.SettlementExpense,
        "transfer": schema.SettlementTransfer,
    }
    for wire_parent, _, old, new, wire in RENAMED_SETTLEMENT_FIELDS:
        model = models[wire_parent]
        assert old not in model.model_fields
        field = model.model_fields[new]
        assert field.validation_alias == wire and field.is_required()
        assert field.annotation is (float if wire_parent else str)
        assert len(field.examples) == 1 and type(field.examples[0]) is field.annotation
        assert field.description and "\n" not in field.description
        assert "\\n" not in field.description
        assert wire in model.model_json_schema()["required"]
        public = model.model_json_schema(mode="serialization", by_alias=False)
        assert new in public["required"] and old not in public["properties"]


SETTLEMENT_SCHEMA_MODELS = (
    "SettlementIncome",
    "SettlementRefund",
    "SettlementExpense",
    "SettlementTransfer",
    "SettlementReconciliation",
    "SettlementAccountInfo",
    "Settlement",
    "Settlements",
)


def assert_single_list_representatives(value: object) -> None:
    if isinstance(value, dict):
        for item in value.values():
            assert_single_list_representatives(item)
    elif isinstance(value, list):
        assert len(value) <= 1
        for item in value:
            assert_single_list_representatives(item)


@pytest.mark.parametrize("model_name", SETTLEMENT_SCHEMA_MODELS)
def test_complete_settlements_schema_documents_every_owned_field(model_name: str) -> None:
    model = getattr(schema, model_name)
    for name in model.__annotations__:
        field = model.model_fields[name]
        assert field.is_required()
        assert field.description and "\n" not in field.description
        assert "\\n" not in field.description
        assert len(field.examples) == 1
        json.dumps(field.examples, ensure_ascii=False, allow_nan=False)
        assert_single_list_representatives(field.examples[0])


def test_settlements_data_example_is_one_complete_public_record() -> None:
    (example,) = Settlements.model_fields["data"].examples
    assert isinstance(example, list) and len(example) == 1
    assert set(example[0]) == set(Settlement.model_fields)
    original = deepcopy(example)
    parsed = Settlement.model_validate(
        deepcopy(example[0]), by_name=True, by_alias=False
    )
    assert parsed.model_dump() == example[0]
    assert json.loads(parsed.model_dump_json()) == example[0]
    assert example == original


@pytest.mark.parametrize("mode", ["validation", "serialization"])
@pytest.mark.parametrize("aliases", [False, True])
def test_settlement_schema_properties_and_required_follow_approved_order(mode: str, aliases: bool) -> None:
    expected = list(SETTLEMENT_FIELD_ORDER)
    if mode == "validation" and aliases:
        expected = [
            str(Settlement.model_fields[n].validation_alias or n) for n in expected
        ]
    document = Settlement.model_json_schema(mode=mode, by_alias=aliases)
    assert list(document["properties"]) == expected
    assert document["required"] == expected


def test_settlement_public_and_example_order_and_amt_names() -> None:
    raw = settlement_values({})
    parsed = Settlement.model_validate(raw)
    for aliases in (False, True):
        assert list(parsed.model_dump(by_alias=aliases)) == list(SETTLEMENT_FIELD_ORDER)
        assert list(json.loads(parsed.model_dump_json(by_alias=aliases))) == list(
            SETTLEMENT_FIELD_ORDER
        )
    with pytest.raises(ValidationError) as caught:
        Settlement.model_validate({})
    assert [e["loc"] for e in caught.value.errors(include_input=False)] == [
        (str(Settlement.model_fields[n].validation_alias or n),)
        for n in SETTLEMENT_FIELD_ORDER
    ]
    (example,) = Settlements.model_fields["data"].examples
    assert list(example[0]) == list(SETTLEMENT_FIELD_ORDER)
    for parent, model in (
        ("expense", schema.SettlementExpense),
        ("transfer", schema.SettlementTransfer),
    ):
        assert list(Settlement.model_fields[parent].examples[0]) == list(
            model.model_fields
        )
        assert list(example[0][parent]) == list(model.model_fields)
    for name in SETTLEMENT_SCHEMA_MODELS:
        assert all("_amount" not in n for n in getattr(schema, name).__annotations__)
