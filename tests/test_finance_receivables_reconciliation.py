"""Receivables schema contracts; synthetic offline inputs, no live calls.

Status 1 here is a local parsing/transport boundary, not a claimed real nonempty sample.
"""

from __future__ import annotations

import asyncio
import inspect
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from lingxingapi import errors
from lingxingapi.finance import param, route, schema
from lingxingapi.finance.api import FinanceAPI


def synthetic_response(status: int=0) -> dict[str, object]:
    return {
        "code": 0,
        "message": "success",
        "error_details": [],
        "request_id": "SYNTHETIC_REQUEST",
        "response_time": "2026-11-07 00:00:00",
        "total": 1,
        "data": [
            {
                "sid": 10001,
                "storeName": "SYNTHETIC_STORE",
                "country": "美国",
                "countryCode": "US",
                "archiveStatus": status,
                "archiveStatusName": "已对账" if status else "未对账",
                "remark": None,
                "beginningBalanceCurrencyAmount": 0,
                "incomeAmount": 1.25,
                "refundAmount": 0,
                "spendAmount": -0.5,
                "other": 0,
                "card": 0,
                "otherItem": 0,
                "convertedSuccessAmount": 0,
                "receivedAmount": 0,
                "convertedFailedAmount": 0,
                "endingBalance": 0.75,
                "currencyCode": "USD",
                "currencyIcon": "$",
                "settlementDate": "2026-10",
            }
        ],
    }


@pytest.mark.parametrize("status", [None, 0, 1])
def test_public_keyword_keeps_original_wire_alias_and_none_omission(status: int | None) -> None:
    calls = []

    async def send(*args: object, **kwargs: object) -> dict[str, object]:
        calls.append((args, kwargs))
        return synthetic_response(status or 0)

    result = asyncio.run(
        FinanceAPI.Receivables(
            SimpleNamespace(_request_with_sign=send),
            "2026-10",
            reconciliation_status=status,
        )
    )
    body = {"settleMonth": "2026-10"}
    if status is not None:
        body["archiveStatus"] = status
    assert calls == [(("POST", route.RECEIVABLES), {"body": body})]
    assert result.data[0].reconciliation_status == (status or 0)
    assert type(result.data[0].reconciliation_status) is int
    assert result.data[0].note == ""
    assert result.response_count == result.total_count == 1


def test_field_types_defaults_aliases_and_required_rules_are_preserved() -> None:
    field = param.Receivables.model_fields["reconciliation_status"]
    assert field.alias == field.validation_alias == "archiveStatus"
    assert field.default is None and not field.is_required()
    for value in (0, 1, 2, "0", "1"):
        p = param.Receivables.model_validate(
            {"settlement_date": "2026-10", "archiveStatus": value}
        )
        assert p.model_dump_params()["archiveStatus"] == int(value)
    fields = schema.Receivable.model_fields
    assert len(fields) == 21
    assert fields["reconciliation_status"].annotation is int
    assert fields["reconciliation_status_desc"].annotation is str
    assert fields["reconciliation_status"].validation_alias == "archiveStatus"
    assert fields["reconciliation_status_desc"].validation_alias == "archiveStatusName"
    assert all(
        fields[n].is_required()
        for n in ("reconciliation_status", "reconciliation_status_desc")
    )


@pytest.mark.parametrize("status", [0, 1])
def test_raw_aliases_parse_to_only_new_public_names_and_preserve_positions(status: int) -> None:
    row = schema.Receivables.model_validate(synthetic_response(status)).data[0]
    assert row.reconciliation_status_desc == ("已对账" if status else "未对账")
    for by_alias in (False, True):
        output = row.model_dump(by_alias=by_alias)
        assert list(output)[5:7] == [
            "reconciliation_status",
            "reconciliation_status_desc",
        ]
        assert "archive_status" not in output and "archive_status_desc" not in output
    for name in ("archive_status", "archive_status_desc"):
        with pytest.raises(AttributeError):
            getattr(row, name)


@pytest.mark.parametrize("key", ["archiveStatus", "archiveStatusName"])
@pytest.mark.parametrize("mode", ["missing", "null"])
def test_required_nonnullable_response_fields_still_reject_missing_and_null(key: str, mode: str) -> None:
    source = synthetic_response()
    if mode == "missing":
        del source["data"][0][key]
    else:
        source["data"][0][key] = None
    with pytest.raises(ValidationError):
        schema.Receivables.model_validate(source)


@pytest.mark.parametrize("value", [-1, "invalid", [], {}])
def test_invalid_reconciliation_filter_does_not_send(
    value: dict[str, object] | int | list[object] | str,
) -> None:
    calls = []

    async def send(*args: object, **kwargs: object) -> dict[str, object]:
        calls.append((args, kwargs))
        return synthetic_response()

    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(
            FinanceAPI.Receivables(
                SimpleNamespace(_request_with_sign=send),
                "2026-10",
                reconciliation_status=value,
            )
        )
    assert calls == []


def test_public_old_keyword_is_a_documented_breaking_rename_not_an_implicit_alias() -> None:
    assert "archive_status" not in inspect.signature(FinanceAPI.Receivables).parameters
    with pytest.raises(TypeError):
        FinanceAPI.Receivables(SimpleNamespace(), "2026-10", archive_status=0)


def test_method_documentation_uses_reconciliation_names_and_meaning() -> None:
    doc = inspect.getdoc(FinanceAPI.Receivables)
    assert "reconciliation_status (int | None):" in doc
    assert "未对账" in doc and "已对账" in doc
    assert '"reconciliation_status_desc"' in doc
    assert "archive_status" not in doc and "归档" not in doc


FIELD_ORDER = [
    "sid",
    "seller_name",
    "country",
    "country_code",
    "settlement_date",
    "reconciliation_status",
    "reconciliation_status_desc",
    "currency_code",
    "currency_symbol",
    "opening_balance",
    "income_amt",
    "refund_amt",
    "expense_amt",
    "other_amt",
    "credit_card_deduction_amt",
    "other_item_amt",
    "transfer_success_amt",
    "transfer_failed_amt",
    "ending_balance",
    "transfer_received_amt",
    "note",
]


@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize("mode", ["validation", "serialization"])
def test_field_output_and_json_schema_order_follow_the_amount_relationships(
    by_alias: bool, mode: str
) -> None:
    row = schema.Receivables.model_validate(synthetic_response()).data[0]
    assert list(schema.Receivable.model_fields) == FIELD_ORDER
    assert list(row.model_dump(by_alias=by_alias)) == FIELD_ORDER
    expected = FIELD_ORDER
    if mode == "validation" and by_alias:
        expected = [
            schema.Receivable.model_fields[name].validation_alias or name
            for name in FIELD_ORDER
        ]
    view = schema.Receivable.model_json_schema(by_alias=by_alias, mode=mode)
    assert list(view["properties"]) == expected
    assert view["required"] == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("2026-11", "2026-11-01"),
        ("2026-12", "2026-12-01"),
        ("2027-01", "2027-01-01"),
        ("2024-02", "2024-02-01"),
        ("1900-02", "1900-02-01"),
        ("2000-02", "2000-02-01"),
        ("2026-11-01", "2026-11-01"),
        ("2024-02-29", "2024-02-29"),
        ("2026-11-20", "2026-11-20"),
        ("2026-11-01T23:30:00-04:00", "2026-11-01"),
    ],
)
def test_settlement_date_uses_default_day_and_is_idempotent_for_full_dates(
    source: str, expected: str
) -> None:
    raw = synthetic_response()
    raw["data"][0]["settlementDate"] = source
    parsed = schema.Receivables.model_validate(raw)
    assert parsed.data[0].settlement_date == expected
    assert type(parsed.data[0].settlement_date) is str
    assert raw["data"][0]["settlementDate"] == source
    assert parsed.model_dump(mode="json")["data"][0]["settlement_date"] == expected


def test_date_normalization_preserves_existing_parser_leniency() -> None:
    # The rsTimes day-clipping behavior is retained; this is not a new strict calendar rule.
    raw = synthetic_response()
    raw["data"][0]["settlementDate"] = "2026-02-30"
    assert (
        schema.Receivables.model_validate(raw).data[0].settlement_date == "2026-02-28"
    )


@pytest.mark.parametrize("value", [None, "", "not-date", 42, [], {}])
def test_invalid_date_inputs_are_rejected_without_a_default_field_value(
    value: dict[str, object] | int | list[object] | str | None,
) -> None:
    raw = synthetic_response()
    raw["data"][0]["settlementDate"] = value
    with pytest.raises(ValidationError):
        schema.Receivables.model_validate(raw)


def test_date_remains_required() -> None:
    raw = synthetic_response()
    del raw["data"][0]["settlementDate"]
    with pytest.raises(ValidationError):
        schema.Receivables.model_validate(raw)


def test_renamed_fields_preserve_original_aliases_values_and_public_types() -> None:
    raw = synthetic_response()
    row = raw["data"][0]
    row.update(
        convertedSuccessAmount=2.5, receivedAmount=1.25, convertedFailedAmount=-0.5
    )
    parsed = schema.Receivables.model_validate(raw).data[0]
    assert parsed.currency_symbol == "$"
    assert parsed.transfer_success_amt == 2.5
    assert parsed.transfer_received_amt == 1.25
    assert parsed.transfer_failed_amt == -0.5
    for name in (
        "transfer_success_amt",
        "transfer_received_amt",
        "transfer_failed_amt",
    ):
        assert type(getattr(parsed, name)) is float
    for old in (
        "currency_icon",
        "transfer_success",
        "transfer_received",
        "transfer_failed",
    ):
        assert old not in parsed.model_dump()
        with pytest.raises(AttributeError):
            getattr(parsed, old)


def test_approved_amount_relationships_are_documentation_not_validators() -> None:
    raw = synthetic_response()
    raw["data"][0].update(other=123, card=5, otherItem=6, endingBalance=999)
    parsed = schema.Receivables.model_validate(raw).data[0]
    assert parsed.other_amt == 123 and parsed.ending_balance == 999
    assert parsed.credit_card_deduction_amt + parsed.other_item_amt == 11
    doc = inspect.getdoc(schema.Receivable)
    assert "other_amt = credit_card_deduction_amt + other_item_amt" in doc
    assert "transfer_success_amt" in doc and "transfer_failed_amt" in doc
    assert "transfer_received_amt 不参与" in doc
    settlement_doc = inspect.getdoc(schema.Settlement)
    assert (
        "income.total_income + refund.total_refunds + expense.total_expense"
        in settlement_doc
    )
    assert "transfer.returned_reserve_amt" in settlement_doc
    assert "transfer.current_reserve_amt" in settlement_doc


def test_all_own_descriptions_are_single_line_and_aliases_and_required_are_retained() -> None:
    for field in schema.Receivable.model_fields.values():
        assert (
            field.description
            and "\n" not in field.description
            and "\\n" not in field.description
        )
        assert field.is_required()
    assert schema.Receivables.model_fields["data"].description
    assert schema.Receivables.model_fields["data"].is_required()
    assert "YYYY-MM-DD" in schema.Receivable.model_fields["settlement_date"].description
    doc = inspect.getdoc(FinanceAPI.Receivables)
    assert '"settlement_date": "2026-10-01"' in doc
    assert '"currency_symbol"' in doc and '"transfer_success_amt"' in doc


AMOUNT_RENAMES = (
    ("income", "income_amt", "incomeAmount"),
    ("refund", "refund_amt", "refundAmount"),
    ("expense", "expense_amt", "spendAmount"),
    ("other", "other_amt", "other"),
    ("other_credit_card_deduction", "credit_card_deduction_amt", "card"),
    ("other_item", "other_item_amt", "otherItem"),
)


@pytest.mark.parametrize("old, public, wire", AMOUNT_RENAMES)
@pytest.mark.parametrize("value", [0, -11.75, "3.125"])
def test_amount_names_keep_wire_aliases_float_conversion_and_all_serializations(
    old: str, public: str, wire: str, value: float | int | str
) -> None:
    import json

    raw = synthetic_response()
    raw["data"][0][wire] = value
    row = schema.Receivables.model_validate(raw).data[0]
    field = schema.Receivable.model_fields[public]
    assert field.annotation is float and field.is_required()
    assert field.validation_alias == wire
    assert field.serialization_alias is None and field.alias is None
    assert getattr(row, public) == float(value)
    assert type(getattr(row, public)) is float
    with pytest.raises(AttributeError):
        getattr(row, old)
    for by_alias in (False, True):
        for mode in ("python", "json"):
            output = row.model_dump(mode=mode, by_alias=by_alias)
            assert list(output) == FIELD_ORDER
            assert output[public] == float(value) and type(output[public]) is float
            assert all(legacy not in output for legacy, _, _ in AMOUNT_RENAMES)
        assert json.loads(row.model_dump_json(by_alias=by_alias)) == output


@pytest.mark.parametrize("old, public, wire", AMOUNT_RENAMES)
@pytest.mark.parametrize("mode", ["missing", "null"])
def test_amount_names_do_not_add_defaults_or_nullable_inputs(
    old: str,
    public: str,
    wire: str,
    mode: str,
) -> None:
    raw = synthetic_response()
    if mode == "missing":
        del raw["data"][0][wire]
    else:
        raw["data"][0][wire] = None
    with pytest.raises(ValidationError):
        schema.Receivables.model_validate(raw)


def test_amount_aliases_keep_wire_precedence_without_public_name_population() -> None:
    raw = synthetic_response()["data"][0]
    for _, public, wire in AMOUNT_RENAMES:
        raw[wire] = 7.25
        raw[public] = 99.5
    row = schema.Receivable.model_validate(raw)
    assert all(getattr(row, public) == 7.25 for _, public, _ in AMOUNT_RENAMES)
    assert schema.Receivable.model_config == {}
    for name in ("opening_balance", "ending_balance", "transfer_success_amt",
                 "transfer_failed_amt", "transfer_received_amt"):
        assert name in row.model_dump()
