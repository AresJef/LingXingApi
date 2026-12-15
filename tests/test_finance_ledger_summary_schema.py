"""LedgerSummary response contract; all inputs here are synthetic offline data."""
from __future__ import annotations

import ast
import asyncio
from copy import deepcopy
import inspect
import json
import textwrap
from types import SimpleNamespace
from typing import get_type_hints

from rstimes import parse_str as parse
from pydantic import ValidationError
import pytest

from documentation_contract import documentation_example, validate_output_structure
from lingxingapi import utils
from lingxingapi.base.schema import ResponseV1TraceId
from lingxingapi.finance import route, schema
from lingxingapi.finance.api import FinanceAPI

MAPPING = {
    "uniqueMd5": "uid_md5",
    "uniqueMd5Idx": "uid_idx",
    "sellerId": "seller_id",
    "location": "country_code",
    "asin": "asin",
    "msku": "msku",
    "fnsku": "fnsku",
    "title": "title",
    "disposition": "disposition_code",
    "dispositionDesc": "disposition",
    "startingWarehouseBalance": "opening_balance",
    "receipts": "received_qty",
    "customerShipments": "customer_shipment_qty",
    "customerReturns": "customer_returned_qty",
    "vendorReturns": "seller_removal_qty",
    "warehouseTransferInOrOut": "transfer_net_qty",
    "inTransitBetweenWarehouses": "transfer_in_transit_qty",
    "lost": "lost_qty",
    "found": "found_qty",
    "damaged": "damaged_qty",
    "disposed": "disposed_qty",
    "otherEvents": "other_event_qty",
    "unKnownEvents": "unknown_event_qty",
    "endingWareHouseBalance": "closing_balance",
    "date": "summary_date"
}

RENAMES = {
    "uid": "uid_md5",
    "lost_events": "lost_qty",
    "found_events": "found_qty",
    "damaged_events": "damaged_qty",
    "disposed_events": "disposed_qty",
    "other_events": "other_event_qty",
    "unknown_events": "unknown_event_qty",
    "transfer_net": "transfer_net_qty",
    "transfer_in_transit": "transfer_in_transit_qty",
    "received": "received_qty",
    "customer_shipment": "customer_shipment_qty",
    "customer_returned": "customer_returned_qty",
    "seller_removal": "seller_removal_qty"
}
QUANTITIES = [wire for wire, public in MAPPING.items() if public.endswith("_qty") or public in ("opening_balance", "closing_balance")]


def wire_row() -> dict[str, object]:
    """A deliberately unbalanced synthetic row, not a captured response."""
    return {
        "uniqueMd5": "SYNTHETIC_MD5", "uniqueMd5Idx": "0002", "sellerId": "SYNTHETIC_SELLER",
        "asin": "SYNTHETIC_ASIN", "msku": "SYNTHETIC_MSKU", "fnsku": "SYNTHETIC_FNSKU", "title": "",
        "date": "2026-10", "location": "US", "disposition": "02", "dispositionDesc": "CUSTOMER_DAMAGED",
        "startingWarehouseBalance": 100, "warehouseTransferInOrOut": -5, "inTransitBetweenWarehouses": 10,
        "receipts": -2, "customerShipments": -7, "customerReturns": 1, "vendorReturns": -3,
        "lost": -1, "found": 2, "damaged": -1, "disposed": -1, "otherEvents": -2,
        "unKnownEvents": 3, "endingWareHouseBalance": 99,
    }


def response(**changes: object) -> dict[str, object]:
    return {"code": 1, "success": True, "traceId": "SYNTHETIC_TRACE", "response_time": "2000-01-01 00:00:00",
            "data": {"total": 5, "records": [wire_row()]}} | changes


@pytest.mark.parametrize("by_alias", [False, True])
def test_original_wire_aliases_produce_only_approved_public_names(by_alias: bool) -> None:
    raw = wire_row()
    model = schema.LedgerSummaryItem.model_validate(raw)
    expected = {name: int(raw[key]) if key == "uniqueMd5Idx" else "2026-10-01" if key == "date" else raw[key] for key, name in MAPPING.items()}
    assert list(schema.LedgerSummaryItem.model_fields) == list(MAPPING.values())
    assert model.model_dump(by_alias=by_alias) == expected
    assert json.loads(model.model_dump_json(by_alias=by_alias)) == expected
    assert list(model.model_dump(by_alias=by_alias)) == list(MAPPING.values())
    assert model.uid_idx == 2 and model.received_qty == -2
    assert schema.LedgerSummaryItem.model_config == {}
    for key, name in MAPPING.items():
        field = schema.LedgerSummaryItem.model_fields[name]
        assert field.validation_alias == (key if key != name else None)
        assert field.serialization_alias is None and field.is_required()
    for old in RENAMES:
        assert not hasattr(model, old) and old not in model.model_dump()


@pytest.mark.parametrize("wire", list(MAPPING))
@pytest.mark.parametrize("case", ["missing", "null"])
def test_all_twenty_five_fields_remain_required_nonnullable(wire: str, case: str) -> None:
    raw = wire_row()
    if case == "missing":
        raw.pop(wire)
    else:
        raw[wire] = None
    with pytest.raises(ValidationError):
        schema.LedgerSummaryItem.model_validate(raw)


@pytest.mark.parametrize("old,new", RENAMES.items())
@pytest.mark.parametrize("use_new", [False, True])
def test_rename_does_not_add_public_name_or_legacy_input_alias(old: str, new: str, use_new: bool) -> None:
    wire = next(k for k, v in MAPPING.items() if v == new)
    raw = wire_row()
    raw[new if use_new else old] = raw.pop(wire)
    with pytest.raises(ValidationError):
        schema.LedgerSummaryItem.model_validate(raw)


@pytest.mark.parametrize("key", QUANTITIES)
@pytest.mark.parametrize("value,expected", [(-2, -2), (0, 0), (2, 2), ("-3", -3), (2.0, 2), (False, 0)])
def test_all_fourteen_quantities_keep_signed_int_coercion(
    key: str,
    value: bool | float | int | str,
    expected: int,
) -> None:
    actual = getattr(schema.LedgerSummaryItem.model_validate(wire_row() | {key: value}), MAPPING[key])
    assert actual == expected and type(actual) is int


@pytest.mark.parametrize("key", QUANTITIES)
@pytest.mark.parametrize("value", [1.5, "bad", [], {}])
def test_all_quantity_invalid_values_still_rejected(
    key: str,
    value: dict[str, object] | float | list[object] | str,
) -> None:
    with pytest.raises(ValidationError):
        schema.LedgerSummaryItem.model_validate(wire_row() | {key: value})


@pytest.mark.parametrize("value,expected", [
    ("2026-10", "2026-10-01"), ("2024-02", "2024-02-01"),
    ("2026-10-31", "2026-10-31"), ("2024-02-29", "2024-02-29"),
    ("2026-2", "2026-02-01"), ("2026-13-40", "2026-12-31"), ("February 2026", "2026-02-01"),
    ("2026", "2026-01-01"), ("2026-10-31T23:59:58+09:00", "2026-10-31"),
])
def test_summary_date_uses_rstimes_and_project_default(value: str, expected: str) -> None:
    model = schema.LedgerSummaryItem.model_validate(wire_row() | {"date": value})
    assert model.summary_date == parse(value, default=utils.DEFAULT_DATE).strftime("%Y-%m-%d") == expected
    assert type(model.summary_date) is str
    assert model.model_dump()["summary_date"] == expected
    assert json.loads(model.model_dump_json())["summary_date"] == expected


@pytest.mark.parametrize("value", ["", "not-a-date", "2026-00-12", None, 123, [], {}])
def test_invalid_summary_dates_are_rejected(
    value: dict[str, object] | int | list[object] | str | None,
) -> None:
    with pytest.raises(ValidationError):
        schema.LedgerSummaryItem.model_validate(wire_row() | {"date": value})


@pytest.mark.parametrize("fields", [
    {"title": ""}, {"uniqueMd5": " 0001 ", "msku": "  SKU  "},
    {"disposition": "99", "dispositionDesc": "FUTURE_STATUS", "location": "FUTURE_LOCATION"},
    {"disposition": "02", "dispositionDesc": "WAREHOUSE_DAMAGED"},
])
def test_no_new_identity_trimming_enum_or_status_rewrites(fields: dict[str, str]) -> None:
    model = schema.LedgerSummaryItem.model_validate(wire_row() | fields)
    for key, value in fields.items():
        assert getattr(model, MAPPING[key]) == value


def test_formula_is_documentation_without_recalculation_or_balance_validation() -> None:
    raw = wire_row()
    model = schema.LedgerSummaryItem.model_validate(raw)
    assert model.closing_balance == 99
    assert model.transfer_in_transit_qty == 10
    assert model.opening_balance + sum(raw[k] for k in QUANTITIES if k not in ("startingWarehouseBalance", "inTransitBetweenWarehouses", "endingWareHouseBalance")) != model.closing_balance
    assert "期末仓内库存按期初库存与有符号变动相加" in inspect.getdoc(schema.LedgerSummaryItem)
    assert "transfer_in_transit_qty 独立列示" in inspect.getdoc(schema.LedgerSummaryItem)


@pytest.mark.parametrize("supplied,expected", [
    ({}, "success"), ({"msg": "operation complete"}, "operation complete"),
    ({"message": "primary", "msg": "secondary"}, "primary"),
    ({"message": "", "msg": "secondary"}, ""),
    ({"message": None, "msg": "secondary"}, "success"),
    ({"msg": None}, "success"), ({"msg": ""}, ""),
    ({"message": "primary"}, "primary"), ({"message": None}, "success"),
])
def test_local_message_priority_null_missing_blank_and_serialization(
    supplied: dict[str, str | None],
    expected: str,
) -> None:
    raw = response(**supplied)
    model = schema.LedgerSummary.model_validate(deepcopy(raw))
    precedent = schema.LedgerDetail.model_validate(response(data={"total": 0, "records": []}, **supplied))
    assert model.message == precedent.message == expected
    for alias in (False, True):
        assert model.model_dump(by_alias=alias)["message"] == expected
        assert "msg" not in model.model_dump(by_alias=alias)
        assert json.loads(model.model_dump_json(by_alias=alias)) == model.model_dump(by_alias=alias)
    assert model.request_id == "SYNTHETIC_TRACE" and model.response_count == 1 and model.total_count == 5
    assert model.errors == [] and model.code == 1 and isinstance(raw["data"], dict)


def test_empty_page_and_shared_message_alias() -> None:
    raw = response(msg="wire message", data={"total": 9, "records": []})
    model = schema.LedgerSummary.model_validate(deepcopy(raw))
    base = ResponseV1TraceId.model_validate({"msg": "wire message", "data": []})
    assert model.message == "wire message" and model.data == []
    assert model.response_count == 0 and model.total_count == 9
    assert base.message == "wire message" and ResponseV1TraceId.model_fields["message"].validation_alias.choices == ["message", "msg"]


def test_public_method_preserves_complete_request_and_uses_new_response() -> None:
    calls = []
    raw = response(msg="wire message")

    async def send(*args: object, **kwargs: object) -> dict[str, object]:
        calls.append((args, kwargs))
        return deepcopy(raw)

    model = asyncio.run(FinanceAPI.LedgerSummary(SimpleNamespace(_request_with_sign=send), "SELLER", 1, "2026-10-02", "2026-10-31", asins="ASIN", mskus=["MSKU"], fnskus="FNSKU", country_codes=["US"], disposition="UNSELLABLE", offset=0, length=20))
    assert calls == [(("POST", route.LEDGER_SUMMARY), {"body": {"sellerIds": ["SELLER"], "queryType": 1, "startDate": "2026-10", "endDate": "2026-10", "asins": ["ASIN"], "mskus": ["MSKU"], "fnskus": ["FNSKU"], "locations": ["US"], "disposition": "02", "offset": 0, "length": 20}})]
    assert model.message == "wire message" and model.data[0].summary_date == "2026-10-01"
    assert model.data[0].uid_md5 == "SYNTHETIC_MD5" and model.data[0].lost_qty == -1
    assert raw["data"]["records"][0]["date"] == "2026-10"


def test_descriptions_examples_schemas_and_annotations_are_consistent() -> None:
    assert schema.LedgerSummaryItem.model_rebuild(force=True)
    assert schema.LedgerSummary.model_rebuild(force=True)
    hints = get_type_hints(schema.LedgerSummaryItem)
    assert hints["uid_md5"] is str and hints["lost_qty"] is int and hints["summary_date"] is str
    _, shown = documentation_example(FinanceAPI.LedgerSummary)
    validate_output_structure(shown, schema.LedgerSummary)
    row = shown["data"][0]
    assert list(row) == list(MAPPING.values())
    assert shown["response_count"] == shown["total_count"] == 1  # Full sampled intersection result, not a display count.
    assert row["summary_date"] == "2026-10-01"
    assert schema.LedgerSummaryItem.model_validate({k: row[v] for k, v in MAPPING.items()}).model_dump() == row
    assert schema.LedgerSummary.model_fields["data"].examples == [[row]]
    for name, field in schema.LedgerSummaryItem.model_fields.items():
        assert field.description and "\n" not in field.description and "\\n" not in field.description
        assert field.examples == [row[name]]
    for mode in ("validation", "serialization"):
        for alias in (False, True):
            item = schema.LedgerSummaryItem.model_json_schema(mode=mode, by_alias=alias)
            expected = list(MAPPING) if mode == "validation" and alias else list(MAPPING.values())
            assert list(item["properties"]) == expected and item["required"] == expected
            outer = schema.LedgerSummary.model_json_schema(mode=mode, by_alias=alias)
            assert "message" in outer["properties"] and "msg" not in outer["properties"]
    source = textwrap.dedent(inspect.getsource(schema.LedgerSummaryItem))
    tree = ast.parse(source)
    for field in (n for n in tree.body[0].body if isinstance(n, ast.AnnAssign)):
        assert [kw.arg for kw in field.value.keywords][:2] == ["description", "examples"]
    assert [line.strip() for line in source.splitlines() if line.lstrip().startswith("#") and line.strip() != "# - - - - - - - - - -"] == ["# " + title + " " + "-" * 48 for title in ['联合索引', '卖家与库存位置', '商品标识', '库存状况', '期初仓内库存', '入库、客户交易与移除', '仓间调拨', '期间库存调整', '期末仓内库存', '汇总日期']]


def test_confirmed_order_keeps_transfer_fields_adjacent_and_date_last() -> None:
    names = list(schema.LedgerSummaryItem.model_fields)
    expected = ["opening_balance", "received_qty", "customer_shipment_qty", "customer_returned_qty", "seller_removal_qty", "transfer_net_qty", "transfer_in_transit_qty", "lost_qty", "found_qty", "damaged_qty", "disposed_qty", "other_event_qty", "unknown_event_qty", "closing_balance"]
    assert names[10:24] == expected
    assert names[-1] == "summary_date"
    assert names[:10] == ["uid_md5", "uid_idx", "seller_id", "country_code", "asin", "msku", "fnsku", "title", "disposition_code", "disposition"]
    assert len(QUANTITIES) == 14 and "date" not in QUANTITIES
    doc = inspect.getdoc(schema.LedgerSummaryItem)
    formula = doc.split("closing_balance = ", 1)[1].split("\n\n", 1)[0]
    assert [term.strip() for term in formula.replace("\n", " ").split("+")] == [name for name in expected[:-1] if name != "transfer_in_transit_qty"]
    model = schema.LedgerSummaryItem.model_validate(wire_row())
    for alias in (False, True):
        assert list(model.model_dump(by_alias=alias)) == names
        assert list(json.loads(model.model_dump_json(by_alias=alias))) == names
