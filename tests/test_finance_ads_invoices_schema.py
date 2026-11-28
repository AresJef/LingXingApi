"""AdsInvoices response regressions using clearly synthetic, offline inputs."""
from __future__ import annotations

import asyncio
from copy import deepcopy
from typing import get_args, get_type_hints

import pytest
from pydantic import ValidationError

from lingxingapi.base.schema import ResponseV1
from lingxingapi.finance import schema
from lingxingapi.finance.api import FinanceAPI
from lingxingapi.fields import StrOrNone2Blank

FIELDS = (
    "invoice_id", "sid", "seller_name", "country", "invoice_status", "payment_method",
    "invoice_date", "billing_start_date", "billing_end_date", "currency_symbol", "cost_amt", "tax_amt",
    "other_allocation_amt", "invoice_amt",
)
WIRE = {
    "invoice_id": "SYNTHETIC-INVOICE", "sid": 1, "store_name": "Synthetic Store",
    "country": "测试国家", "status": "SYNTHETIC_STATUS", "payment_method": "SYNTHETIC_METHOD",
    "invoice_date": "unaltered-invoice-date", "from_date": "unaltered-start-date",
    "to_date": "unaltered-end-date", "currency_icon": "￡", "cost_amount": "1.5", "tax_amount": 0,
    "other_allocation_fee": -0.25, "amount": 1.25,
}
BASE = {"code": 0, "total": 0, "data": None, "response_time": "2026-11-10 00:00:00"}


def test_successful_explicit_null_becomes_empty_without_input_mutation() -> None:
    raw = deepcopy(BASE)
    before = deepcopy(raw)
    parsed = schema.AdsInvoices.model_validate(raw)
    assert raw == before
    assert parsed.data == []
    assert parsed.response_count == 0
    assert parsed.total_count == 0
    assert parsed.model_dump()["data"] == []
    assert '"data":[]' in parsed.model_dump_json()
    assert schema.AdsInvoices.model_validate_json(__import__("json").dumps(raw)).data == []


@pytest.mark.parametrize("removed", ["code", "total", "data"])
def test_missing_keys_are_not_normalized(removed: str) -> None:
    raw = deepcopy(BASE)
    raw.pop(removed)
    with pytest.raises(ValidationError):
        schema.AdsInvoices.model_validate(raw)


@pytest.mark.parametrize("patch", [
    {"code": 1}, {"code": -1}, {"code": 100}, {"code": None},
    {"total": 1}, {"total": -1}, {"total": None},
    {"data": {}}, {"data": ""}, {"data": 0}, {"data": False},
])
def test_nonempty_total_failure_and_malformed_data_not_hidden(
    patch: dict[str, bool | dict[str, object] | int | str | None],
) -> None:
    raw = deepcopy(BASE) | patch
    before = deepcopy(raw)
    with pytest.raises(ValidationError):
        schema.AdsInvoices.model_validate(raw)
    assert raw == before


@pytest.mark.parametrize("total", [0, 3, 100])
def test_existing_empty_lists_keep_total(total: int) -> None:
    parsed = schema.AdsInvoices.model_validate(BASE | {"data": [], "total": total})
    assert parsed.data == [] and parsed.response_count == 0 and parsed.total_count == total


def test_entry_model_name_type_and_confirmed_field_order() -> None:
    assert list(schema.AdsInvoice.model_fields) == list(FIELDS)
    assert get_args(get_type_hints(schema.AdsInvoices)["data"]) == (schema.AdsInvoice,)
    assert not hasattr(schema, "_AdsInvoiceEntry")
    assert schema.AdsInvoice is not schema.AdsInvoices
    schema.AdsInvoices.model_rebuild(force=True)
    for mode in ("validation", "serialization"):
        for by_alias in (False, True):
            definition = schema.AdsInvoices.model_json_schema(mode=mode, by_alias=by_alias)
            assert definition["properties"]["data"]["items"]["$ref"] == "#/$defs/AdsInvoice"
            assert definition["$defs"]["AdsInvoice"]["title"] == "AdsInvoice"


def test_nonempty_mapping_conversions_counts_and_serialization_preserved() -> None:
    raw = deepcopy(BASE) | {"data": [deepcopy(WIRE), deepcopy(WIRE)], "total": 1}
    saved = deepcopy(raw)
    parsed = schema.AdsInvoices.model_validate(raw)
    assert raw == saved
    assert parsed.response_count == parsed.total_count == 2
    assert all(type(item) is schema.AdsInvoice for item in parsed.data)
    out = parsed.model_dump()["data"][0]
    assert tuple(out) == FIELDS
    assert out == {
        "invoice_id": "SYNTHETIC-INVOICE", "sid": 1, "seller_name": "Synthetic Store",
        "country": "测试国家", "invoice_status": "SYNTHETIC_STATUS", "payment_method": "SYNTHETIC_METHOD",
        "invoice_date": "unaltered-invoice-date", "billing_start_date": "unaltered-start-date",
        "billing_end_date": "unaltered-end-date", "currency_symbol": "￡", "cost_amt": 1.5, "tax_amt": 0.0,
        "other_allocation_amt": -0.25, "invoice_amt": 1.25,
    }
    for field in ("cost_amt", "tax_amt", "other_allocation_amt", "invoice_amt"):
        assert type(out[field]) is float


NULLABLE_FIELDS = {
    "payment_method": "payment_method",
    "from_date": "billing_start_date",
    "to_date": "billing_end_date",
}


@pytest.mark.parametrize("field", list(WIRE))
def test_all_existing_fields_remain_required_without_defaults(field: str) -> None:
    row = deepcopy(WIRE)
    row.pop(field)
    with pytest.raises(ValidationError):
        schema.AdsInvoice.model_validate(row)
    public = NULLABLE_FIELDS.get(field, field)
    if public in NULLABLE_FIELDS.values():
        model_field = schema.AdsInvoice.model_fields[public]
        assert model_field.is_required() and model_field.default_factory is None
        assert repr(model_field.default) == "PydanticUndefined"


@pytest.mark.parametrize("field", [name for name in WIRE if name not in NULLABLE_FIELDS])
def test_other_fields_remain_nonnullable(field: str) -> None:
    with pytest.raises(ValidationError):
        schema.AdsInvoice.model_validate(WIRE | {field: None})


@pytest.mark.parametrize("wire,public", list(NULLABLE_FIELDS.items()))
@pytest.mark.parametrize("value", [None, "", "  preserved whitespace  ", "FUTURE_METHOD", "2026-99-99", "2026-01-02T03:04:05+09:00", b"bytes-preserved"])
def test_approved_nullable_fields_keep_aliases_and_string_behavior(
    wire: str,
    public: str,
    value: bytes | str | None,
) -> None:
    import json
    raw = deepcopy(BASE) | {"data": [deepcopy(WIRE) | {wire: value}], "total": 1}
    before = deepcopy(raw)
    expected = "" if value is None else value.decode() if isinstance(value, bytes) else value
    parsed = schema.AdsInvoices.model_validate(raw)
    assert raw == before
    assert get_type_hints(schema.AdsInvoice, include_extras=True)[public] == StrOrNone2Blank
    assert schema.AdsInvoice.model_fields[public].validation_alias == (None if wire == public else wire)
    assert parsed.response_count == parsed.total_count == 1
    for alias in (False, True):
        for mode in ("python", "json"):
            out = parsed.model_dump(mode=mode, by_alias=alias)
            assert type(out["data"][0][public]) is str
            assert out["data"][0][public] == expected
            assert json.loads(parsed.model_dump_json(by_alias=alias)) == out
    if not isinstance(value, bytes):
        assert schema.AdsInvoices.model_validate_json(json.dumps(raw)).model_dump() == parsed.model_dump()


@pytest.mark.parametrize("wire", list(NULLABLE_FIELDS))
@pytest.mark.parametrize("value", [0, 1.5, True, [], {}, ["value"]])
def test_nullable_fields_do_not_accept_unrelated_types(
    wire: str,
    value: bool | dict[str, object] | float | int | list[str],
) -> None:
    with pytest.raises(ValidationError):
        schema.AdsInvoice.model_validate(WIRE | {wire: value})


def test_all_three_explicit_nulls_become_blank_without_mutation() -> None:
    row = deepcopy(WIRE) | dict.fromkeys(NULLABLE_FIELDS)
    before = deepcopy(row)
    parsed = schema.AdsInvoice.model_validate(row)
    assert row == before
    for public in NULLABLE_FIELDS.values():
        assert getattr(parsed, public) == ""


@pytest.mark.parametrize("wire,public", [(wire, public) for wire, public in NULLABLE_FIELDS.items() if wire != public])
def test_billing_dates_still_require_wire_alias(wire: str, public: str) -> None:
    row = deepcopy(WIRE)
    row[public] = row.pop(wire)
    with pytest.raises(ValidationError):
        schema.AdsInvoice.model_validate(row)


def test_base_and_sibling_null_handling_unchanged() -> None:
    assert ResponseV1.model_validate(BASE).data is None
    for sibling in (schema.AdsCampaignInvoices, schema.AdsInvoiceDetail):
        with pytest.raises(ValidationError):
            sibling.model_validate(BASE)


def test_public_method_uses_local_response_normalization() -> None:
    class Spy:
        def __init__(self) -> None:
            self.calls: list[tuple[tuple[object, ...], dict[str, object]]] = []

        async def _request_with_sign(self, *args: object, **kwargs: object) -> dict[str, int | str | None]:
            self.calls.append((args, kwargs))
            return deepcopy(BASE)

    spy = Spy()
    result = asyncio.run(FinanceAPI.AdsInvoices(spy, "2026-10-01", "2026-10-31"))
    assert type(result) is schema.AdsInvoices and result.data == []
    assert spy.calls == [(("POST", "/bd/profit/report/open/report/ads/invoice/list"), {
        "body": {"invoice_start_time": "2026-10-01", "invoice_end_time": "2026-10-31"},
    })]


@pytest.mark.parametrize("symbol", ["￡", "£", "$", "kr", "", "FUTURE-SYMBOL"])
def test_currency_symbol_is_required_plain_string_with_wire_alias(symbol: str) -> None:
    entry = schema.AdsInvoice.model_validate(WIRE | {"currency_icon": symbol})
    assert entry.currency_symbol == symbol
    assert "currency_icon" not in entry.model_dump()
    assert schema.AdsInvoice.model_fields["currency_symbol"].validation_alias == "currency_icon"
    assert schema.AdsInvoice.model_fields["currency_symbol"].is_required()


def test_approved_allocation_name_and_campaign_wire_alias() -> None:
    entry = schema.AdsInvoice.model_validate(WIRE)
    assert not hasattr(entry, "allocation_amt")
    assert "allocation_amt" not in entry.model_dump()
    assert entry.other_allocation_amt == -0.25
    assert schema.AdsInvoice.model_fields["other_allocation_amt"].validation_alias == "other_allocation_fee"
    # Campaign invoice renaming was approved separately on 2026-11-11.
    assert "allocation_amt" not in schema.AdsCampaignInvoice.model_fields
    assert schema.AdsCampaignInvoice.model_fields["other_allocation_amt"].validation_alias == "other_allocation_fee"


def test_amounts_are_not_rebalanced_rounded_or_recalculated() -> None:
    entry = schema.AdsInvoice.model_validate(WIRE | {
        "cost_amount": 0, "tax_amount": 0, "other_allocation_fee": 0, "amount": 500.6,
    })
    assert (entry.cost_amt, entry.tax_amt, entry.other_allocation_amt, entry.invoice_amt) == (0.0, 0.0, 0.0, 500.6)
    entry = schema.AdsInvoice.model_validate(WIRE | {"other_allocation_fee": 0.0123456789})
    assert entry.other_allocation_amt == 0.0123456789


def test_target_model_descriptions_examples_and_source_format() -> None:
    from pathlib import Path
    from support.source_checks import model_source_issues
    from documentation_contract import validate_field_examples
    example = validate_field_examples(schema.AdsInvoice)
    assert list(example) == list(FIELDS)
    assert example == schema.AdsInvoices.model_fields["data"].examples[0][0]
    assert "total=0" in schema.AdsInvoices.model_fields["data"].description
    assert schema.AdsInvoices.model_fields["data"].is_required()
    root = Path(__file__).resolve().parents[1]
    assert model_source_issues((root / "src/lingxingapi/finance/schema.py").read_text(), {"AdsInvoice", "AdsInvoices"}) == []


def test_static_example_is_complete_and_matches_approved_sanitized_record() -> None:
    from documentation_contract import documentation_example, validate_public_example
    _, shown = documentation_example(FinanceAPI.AdsInvoices)
    validate_public_example(shown, schema.AdsInvoices)
    row = shown["data"][0]
    assert list(row) == list(FIELDS)
    assert row == {name: field.examples[0] for name, field in schema.AdsInvoice.model_fields.items()}
    assert row["sid"] == 10001 and row["seller_name"] == "示例店铺-001"
    assert row["invoice_id"] == "1111111A1AA11"
    assert row["tax_amt"] != 0 and row["other_allocation_amt"] != 0
    assert shown["response_count"] == 200 and shown["total_count"] == 1523
    assert len(shown["data"]) == 2 and shown["data"][-1] is Ellipsis
