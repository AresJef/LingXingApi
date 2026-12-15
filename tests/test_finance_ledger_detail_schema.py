"""LedgerDetail response changes, using synthetic offline inputs only."""

from __future__ import annotations

import ast
import asyncio
from copy import deepcopy
import inspect
import json
import textwrap
from types import SimpleNamespace
from typing import get_type_hints

from pydantic import ValidationError
import pytest

from documentation_contract import documentation_example, validate_output_structure
from lingxingapi.base.schema import ResponseV1TraceId
from lingxingapi.finance import route, schema
from lingxingapi.finance.api import FinanceAPI

MAPPING = {
    "uniqueMd5": "uid_md5", "uniqueMd5Idx": "uid_idx", "referenceId": "reference_id",
    "sellerId": "seller_id", "asin": "asin", "msku": "msku", "fnsku": "fnsku",
    "title": "title", "eventTypeDesc": "event_type", "eventType": "event_type_code",
    "reason": "event_reason", "date": "event_date", "location": "country_code",
    "fulfillmentCenter": "fulfillment_center_id", "dispositionDesc": "disposition",
    "disposition": "disposition_code", "quantity": "quantity",
}


def wire_row() -> dict[str, object]:
    """Not a real response or published fixture."""
    return {
        "uniqueMd5": "SYNTHETIC_MD5", "uniqueMd5Idx": "0002", "referenceId": "00123",
        "sellerId": "SYNTHETIC_SELLER", "asin": "SYNTHETIC_ASIN", "msku": "SYNTHETIC_MSKU",
        "fnsku": "SYNTHETIC_FNSKU", "title": "", "eventType": "06", "eventTypeDesc": "Adjustments",
        "reason": "D", "date": "2026-10-01", "location": "US", "fulfillmentCenter": "TEST1",
        "disposition": "02", "dispositionDesc": "WAREHOUSE_DAMAGED", "quantity": -2,
    }


def response(**changes: object) -> dict[str, object]:
    return {"code": 1, "success": True, "traceId": "SYNTHETIC_TRACE", "response_time": "2000-01-01 00:00:00",
            "data": {"total": 5, "records": [wire_row()]}} | changes


@pytest.mark.parametrize("by_alias", [False, True])
def test_original_wire_aliases_produce_only_new_public_names(by_alias: bool) -> None:
    raw = wire_row()
    model = schema.LedgerDetailItem.model_validate(raw)
    expected = {name: int(raw[key]) if key == "uniqueMd5Idx" else raw[key] for key, name in MAPPING.items()}
    assert list(schema.LedgerDetailItem.model_fields) == list(MAPPING.values())
    assert list(model.model_dump(by_alias=by_alias)) == list(MAPPING.values())
    assert list(json.loads(model.model_dump_json(by_alias=by_alias))) == list(MAPPING.values())
    assert model.model_dump(by_alias=by_alias) == expected
    assert json.loads(model.model_dump_json(by_alias=by_alias)) == expected
    assert model.uid_md5 == raw["uniqueMd5"] and model.quantity == -2 and model.uid_idx == 2
    assert not hasattr(model, "uid") and not hasattr(model, "qty")
    assert schema.LedgerDetailItem.model_config == {}
    for key, name in MAPPING.items():
        field = schema.LedgerDetailItem.model_fields[name]
        assert field.validation_alias == (key if key != name or name == "quantity" else None)
        assert field.serialization_alias is None and field.is_required()


@pytest.mark.parametrize("wire", list(MAPPING))
@pytest.mark.parametrize("case", ["missing", "null"])
def test_all_seventeen_fields_keep_required_nonnullable_behavior(wire: str, case: str) -> None:
    raw = wire_row()
    if case == "missing":
        raw.pop(wire)
    else:
        raw[wire] = None
    with pytest.raises(ValidationError):
        schema.LedgerDetailItem.model_validate(raw)


@pytest.mark.parametrize("key", ["uid", "uid_md5"])
def test_uid_rename_does_not_add_populate_by_name_or_legacy_input_alias(key: str) -> None:
    raw = wire_row()
    raw[key] = raw.pop("uniqueMd5")
    with pytest.raises(ValidationError):
        schema.LedgerDetailItem.model_validate(raw)


def test_qty_is_not_a_retained_input_or_output_alias() -> None:
    raw = wire_row()
    raw["qty"] = raw.pop("quantity")
    with pytest.raises(ValidationError):
        schema.LedgerDetailItem.model_validate(raw)


@pytest.mark.parametrize("value, expected", [(-2, -2), (0, 0), (2, 2), ("-3", -3), (2.0, 2), (False, 0)])
def test_quantity_retains_signed_int_coercion(value: bool | float | int | str, expected: int) -> None:
    model = schema.LedgerDetailItem.model_validate(wire_row() | {"quantity": value})
    assert model.quantity == expected and type(model.quantity) is int


@pytest.mark.parametrize("value", [1.5, "bad", [], {}])
def test_quantity_invalid_values_remain_invalid(value: dict[str, object] | float | list[object] | str) -> None:
    with pytest.raises(ValidationError):
        schema.LedgerDetailItem.model_validate(wire_row() | {"quantity": value})


@pytest.mark.parametrize("fields", [
    {"referenceId": "", "reason": "", "title": ""},
    {"referenceId": " 00123 ", "date": "unparsed time +09:00"},
    {"eventType": "99", "eventTypeDesc": "FutureEvent", "disposition": "99", "dispositionDesc": "FUTURE_STATUS"},
    {"disposition": "02", "dispositionDesc": "CUSTOMER_DAMAGED"},
])
def test_no_new_format_enum_trimming_or_status_rewrites(fields: dict[str, str]) -> None:
    model = schema.LedgerDetailItem.model_validate(wire_row() | fields)
    for key, value in fields.items():
        assert getattr(model, MAPPING[key]) == value


@pytest.mark.parametrize("supplied, expected", [
    ({}, "success"), ({"msg": "operation complete"}, "operation complete"),
    ({"message": "primary", "msg": "secondary"}, "primary"),
    ({"message": "", "msg": "secondary"}, ""),
    ({"message": None, "msg": "secondary"}, "success"),
    ({"msg": None}, "success"), ({"msg": ""}, ""),
    ({"message": "primary"}, "primary"), ({"message": None}, "success"),
])
def test_message_alias_priority_null_missing_and_blank_match_local_precedent(
    supplied: dict[str, str | None],
    expected: str,
) -> None:
    raw = response(**supplied)
    model = schema.LedgerDetail.model_validate(deepcopy(raw))
    precedent = schema.ShipmentSettlements.model_validate(response(data={"total": 0, "records": []}, **supplied))
    assert model.message == precedent.message == expected
    assert model.model_dump()["message"] == expected
    assert "msg" not in model.model_dump() and "msg" not in model.model_dump(by_alias=True)
    assert model.request_id == "SYNTHETIC_TRACE" and model.response_count == 1 and model.total_count == 5
    assert model.errors == [] and model.code == 1 and len(raw["data"]["records"]) == 1


def test_empty_page_and_shared_message_alias() -> None:
    raw = response(msg="wire message", data={"total": 9, "records": []})
    detail = schema.LedgerDetail.model_validate(deepcopy(raw))
    summary = schema.LedgerSummary.model_validate(deepcopy(raw))
    base = ResponseV1TraceId.model_validate({"msg": "wire message", "data": []})
    assert detail.message == "wire message" and detail.data == []
    assert detail.response_count == 0 and detail.total_count == 9
    assert summary.message == "wire message" and base.message == "wire message"
    assert "uid_md5" in schema.LedgerSummaryItem.model_fields and "uid" not in schema.LedgerSummaryItem.model_fields
    assert ResponseV1TraceId.model_fields["message"].validation_alias.choices == ["message", "msg"]


def test_public_method_uses_new_response_names_without_request_changes() -> None:
    calls = []
    raw = response(msg="wire message")

    async def send(*args: object, **kwargs: object) -> dict[str, object]:
        calls.append((args, kwargs))
        return deepcopy(raw)

    model = asyncio.run(FinanceAPI.LedgerDetail(SimpleNamespace(_request_with_sign=send), "SELLER", "2026-10-01", "2026-10-31"))
    assert calls == [(("POST", route.LEDGER_DETAIL), {"body": {"sellerIds": ["SELLER"], "startDate": "2026-10-01", "endDate": "2026-10-31"}})]
    assert model.message == "wire message" and model.data[0].quantity == -2
    assert model.data[0].uid_md5 == "SYNTHETIC_MD5"


def test_descriptions_examples_schemas_and_annotations_are_consistent() -> None:
    assert schema.LedgerDetailItem.model_rebuild(force=True)
    assert schema.LedgerDetail.model_rebuild(force=True)
    hints = get_type_hints(schema.LedgerDetailItem)
    assert hints["uid_md5"] is str and hints["quantity"] is int
    _, shown = documentation_example(FinanceAPI.LedgerDetail)
    validate_output_structure(shown, schema.LedgerDetail)
    row = shown["data"][0]
    assert list(row) == list(MAPPING.values())
    assert list(schema.LedgerDetail.model_fields["data"].examples[0][0]) == list(MAPPING.values())
    assert shown["response_count"] == shown["total_count"] == 1
    wire = {key: row[name] for key, name in MAPPING.items()}
    assert schema.LedgerDetailItem.model_validate(wire).model_dump() == row
    for name, field in schema.LedgerDetailItem.model_fields.items():
        assert field.description and "\n" not in field.description and "\\n" not in field.description
        assert len(field.examples) == 1 and field.examples[0] == row[name]
    assert schema.LedgerDetail.model_fields["data"].examples == [[row]]
    for mode in ("validation", "serialization"):
        for by_alias in (False, True):
            item = schema.LedgerDetailItem.model_json_schema(mode=mode, by_alias=by_alias)
            expected = list(MAPPING) if mode == "validation" and by_alias else list(MAPPING.values())
            assert list(item["properties"]) == expected and item["required"] == expected
            outer = schema.LedgerDetail.model_json_schema(mode=mode, by_alias=by_alias)
            assert "message" in outer["properties"] and "msg" not in outer["properties"]
    source = textwrap.dedent(inspect.getsource(schema.LedgerDetailItem))
    tree = ast.parse(source)
    for field in (n for n in tree.body[0].body if isinstance(n, ast.AnnAssign)):
        keywords = [kw.arg for kw in field.value.keywords]
        assert keywords[:2] == ["description", "examples"]
    assert all(line.strip() == "# - - - - - - - - - -" for line in source.splitlines() if line.lstrip().startswith("#"))
