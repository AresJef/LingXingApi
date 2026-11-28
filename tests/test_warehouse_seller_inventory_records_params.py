"""Synthetic transport tests for the batch statement request parameters."""

from __future__ import annotations

import asyncio
from datetime import date, datetime, timedelta, timezone
from inspect import signature
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from lingxingapi import errors
from lingxingapi.warehourse import param, route, schema
from lingxingapi.warehourse.api import WarehouseAPI


@pytest.mark.parametrize(
    ("filters", "expected"),
    [
        ({}, {}),
        ({"date_type": None, "start_date": None, "end_date": None}, {}),
        ({"date_type": "transaction_time"}, {"time_filter_field": "operate_time"}),
        ({"date_type": "update_time"}, {"time_filter_field": "update_time"}),
        ({"start_date": date(2026, 11, 27)}, {"start_date": "2026-11-27"}),
        ({"end_date": datetime(2026, 11, 27, 19, 30)}, {"end_date": "2026-11-27"}),
        (
            {
                "date_type": "transaction_time",
                "start_date": " 2026/11/27 ",
                "end_date": datetime(2026, 11, 27, 0, 10, tzinfo=timezone(timedelta(hours=8))),
            },
            {"time_filter_field": "operate_time", "start_date": "2026-11-27", "end_date": "2026-11-27"},
        ),
        (
            {"date_type": "update_time", "start_date": date(2026, 11, 28), "end_date": "2026-11-27"},
            {"time_filter_field": "update_time", "start_date": "2026-11-28", "end_date": "2026-11-27"},
        ),
        (
            {"start_date": "2026-11-27", "end_date": "2026-12-01", "date_type": None},
            {"start_date": "2026-11-27", "end_date": "2026-12-01"},
        ),
        (
            {
                "warehouse_ids": [32, 12, 32],
                "search_field": "lsku",
                "search_value": " SKU-001 ",
                "transaction_types": [49, 22, 49],
                "offset": 20,
                "length": 20,
                "date_type": "update_time",
                "start_date": "2026-11-27",
            },
            {
                "wid_list": "32,12,32",
                "search_field": "sku",
                "search_value": "SKU-001",
                "statement_type_list": "49,22,49",
                "offset": 20,
                "length": 20,
                "time_filter_field": "update_time",
                "start_date": "2026-11-27",
            },
        ),
    ],
)
def test_statement_parameters_reach_public_sdk_transport(
    filters: dict[str, object], expected: dict[str, object]
) -> None:
    signed = AsyncMock(return_value={"code": 0, "total": 0, "data": []})
    result = asyncio.run(WarehouseAPI.SellerInventoryRecords(SimpleNamespace(_request_with_sign=signed), **filters))
    signed.assert_awaited_once_with("POST", route.SELLER_INVENTORY_RECORDS, body=expected)
    assert isinstance(result, schema.SellerInventoryRecords)
    assert not result.data


@pytest.mark.parametrize(
    "filters",
    [
        {"date_type": "operate_time"},
        {"date_type": "unknown"},
        {"date_type": 1},
        {"start_date": "not-a-date"},
        {"end_date": []},
    ],
)
def test_invalid_statement_parameters_are_rejected_before_transport(filters: dict[str, object]) -> None:
    signed = AsyncMock()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(WarehouseAPI.SellerInventoryRecords(SimpleNamespace(_request_with_sign=signed), **filters))
    signed.assert_not_awaited()


def test_statement_date_parameters_are_optional_and_keep_public_order() -> None:
    parameters = signature(WarehouseAPI.SellerInventoryRecords).parameters
    assert list(parameters)[1:] == [
        "warehouse_ids", "search_field", "search_value", "transaction_types",
        "date_type", "start_date", "end_date", "offset", "length",
    ]
    assert all(p.default is None for name, p in parameters.items() if name != "self")
    assert param.SellerInventoryRecords.model_validate({"date_type": "transaction_time"}).date_type == (
        "transaction_time"
    )


def _statement_row() -> dict[str, object]:
    return {
        "wid": 12, "wh_name": "示例仓库", "batch_state_id": "synthetic-record", "batch_no": "synthetic-batch",
        "source_batch_no": [], "order_sn": "synthetic-order", "source_order_sn": [],
        "type": "2202", "type_name": "采购入库", "store_id": 0, "store_name": "", "msku": "", "fnsku": "",
        "product_id": 1, "sku": "synthetic-sku", "product_name": "示例商品", "balance_num": 2,
        "transit_balance_num": 0, "good_transit_num": 0, "bad_transit_num": 0, "good_num": 2,
        "bad_num": 0, "qc_num": 0, "stock_cost": "10.00", "head_stock_cost": "0.00",
        "fee": "0.00", "amount": "10.00", "plan_sn": [], "purchase_order_sns": [],
        "delivery_order_sns": [], "supplier_ids": [], "supplier_names": [],
        "batch_time": "2026-11-27 10:01", "update_time": "2026-11-28 12:02",
        "opt_uid": 17, "opt_name": "示例操作员",
    }


def test_statement_main_type_filter_returns_subtype_fields() -> None:
    row = _statement_row()
    signed = AsyncMock(return_value={"code": 0, "total": 1, "data": [row]})
    result = asyncio.run(
        WarehouseAPI.SellerInventoryRecords(SimpleNamespace(_request_with_sign=signed), transaction_types=22)
    )
    signed.assert_awaited_once_with("POST", route.SELLER_INVENTORY_RECORDS, body={"statement_type_list": "22"})
    [record] = result.data
    assert (record.transaction_subtype, record.transaction_subtype_desc) == (2202, "采购入库")
    for by_alias in (False, True):
        [output] = result.model_dump(by_alias=by_alias)["data"]
        assert output["transaction_subtype"] == 2202
        assert output["transaction_subtype_desc"] == "采购入库"
        assert {"transaction_type", "transaction_type_desc", "type", "type_name"}.isdisjoint(output)
        assert tuple(output) == (
            "batch_record_number", "batch_number", "source_batch_numbers", "transaction_number", "source_transaction_numbers", "transaction_subtype", "transaction_subtype_desc",
            "warehouse_id", "warehouse_name", "sid", "seller_name", "lsku_id", "lsku", "product_name", "msku", "fnsku",
            "transaction_time", "update_time", "operator_id", "operator_name",
            "fulfillable_qty_chg", "unsellable_qty_chg", "pending_qc_qty_chg", "ending_balance_qty",
            "fulfillable_in_transit_qty", "unsellable_in_transit_qty", "in_transit_balance_qty",
            "value_amt", "transaction_fee", "first_leg_fee", "stock_cost",
            "purchase_plan_numbers", "purchase_numbers", "receiving_numbers", "supplier_ids", "supplier_names",
        )
        assert output["fulfillable_qty_chg"] == 2
        assert output["pending_qc_qty_chg"] == 0
        assert {"fulfillable_qty", "pending_qc_qty", "good_num", "qc_num"}.isdisjoint(output)
    signed.return_value = {"code": 0, "total": 1, "data": [{**row, "good_num": -1, "qc_num": -3}]}
    [changed] = asyncio.run(
        WarehouseAPI.SellerInventoryRecords(SimpleNamespace(_request_with_sign=signed))
    ).data
    assert (changed.fulfillable_qty_chg, changed.pending_qc_qty_chg) == (-1, -3)


def test_statement_operation_fields_preserve_wire_values_and_empty_operator() -> None:
    raw = _statement_row()
    parsed = schema.SellerInventoryRecord.model_validate(raw)
    assert (parsed.transaction_time, parsed.update_time) == (raw["batch_time"], raw["update_time"])
    assert (parsed.operator_id, parsed.operator_name) == (17, "示例操作员")
    empty_operator = schema.SellerInventoryRecord.model_validate({**raw, "opt_uid": 0, "opt_name": ""})
    assert (empty_operator.operator_id, empty_operator.operator_name) == (0, "")


@pytest.mark.parametrize("wire_key", ["batch_time", "update_time", "opt_uid", "opt_name"])
@pytest.mark.parametrize("missing", [True, False])
def test_statement_operation_fields_reject_missing_and_null(wire_key: str, missing: bool) -> None:
    raw = _statement_row()
    if missing:
        del raw[wire_key]
    else:
        raw[wire_key] = None
    with pytest.raises(ValidationError) as exc:
        schema.SellerInventoryRecord.model_validate(raw)
    [error] = exc.value.errors()
    assert error["loc"] == (wire_key,)
    assert (error["type"] == "missing") is missing
