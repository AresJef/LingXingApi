"""Replays paired, anonymized SellerInventoryBatches responses without network calls."""

from __future__ import annotations
from lingxingapi.base.api import parse_response_data


import ast
import asyncio
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from pydantic import ValidationError

from documentation_contract import documentation_example, validate_public_example
from lingxingapi import errors
from lingxingapi.warehouse import param, route, schema
from lingxingapi.warehouse.api import WarehouseAPI

FIXTURES = Path(__file__).parent / "fixtures/warehouse/seller_inventory_batches"
SAMPLES = {
    entry["label"]: entry
    for entry in json.loads((FIXTURES / "seller_inventory_batches-manifest.json").read_bytes())["samples"]
}
EXPECTED = {
    "purchase-number": (2, 2), "batch-number": (1, 1), "search-miss": (0, 0),
    "batch-warehouse": (1, 1), "single-warehouse": (30, 66), "multiple-warehouses": (30, 128),
    "single-type": (35, 219), "multiple-types": (35, 2528), "include-zero": (80, 2537),
    "exclude-zero": (80, 232), "page-0": (4, 232), "page-2": (2, 232), "empty-page": (0, 232),
}
FIELDS = {
    "batch_number": "batch_no", "source_batch_numbers": "source_batch_no",
    "transaction_number": "order_sn", "transaction_type": "type", "transaction_type_desc": "type_name",
    "warehouse_id": "wid", "warehouse_name": "wh_name", "sid": "store_id", "seller_name": "store_name",
    "lsku_id": "product_id", "lsku": "sku", "product_name": "product_name", "msku": "msku", "fnsku": "fnsku",
    "fulfillable_qty": "good_num", "unsellable_qty": "bad_num", "pending_qc_qty": "qc_num",
    "ending_balance_qty": "balance_num", "fulfillable_locked_qty": "storage_used_lock_num",
    "unsellable_locked_qty": "storage_defective_lock_num", "fulfillable_in_transit_qty": "good_transit_num",
    "unsellable_in_transit_qty": "bad_transit_num", "in_transit_balance_qty": "transit_balance_num",
    "total_qty": "total", "age_days": "inventory_age", "purchase_unit_cost": "purchase_price",
    "first_mile_unit_cost": "head_stock_price", "stock_unit_cost": "stock_price", "value_amt": "amount",
    "transaction_fee": "fee", "first_leg_fee": "head_stock_cost", "stock_cost": "stock_cost",
    "purchase_plan_numbers": "plan_sn", "purchase_numbers": "purchase_order_sns",
    "receiving_numbers": "delivery_order_sns", "supplier_ids": "supplier_ids",
    "supplier_names": "supplier_names", "batch_time": "batch_time", "stock_in_time": "purchase_in_time",
    "update_time": "update_time",
}
MONEY = {
    "purchase_unit_cost", "first_mile_unit_cost", "stock_unit_cost",
    "value_amt", "transaction_fee", "first_leg_fee", "stock_cost",
}
INTEGER_TEXT = {"sid", "fulfillable_locked_qty", "unsellable_locked_qty"}


def read_response(label: str) -> dict[str, Any]:
    spec = SAMPLES[label]
    payload = (FIXTURES / spec["fixture"]).read_bytes()
    assert sha256(payload).hexdigest() == spec["sha256"]
    envelope = json.loads(payload)
    assert (envelope["endpoint"], envelope["source"]) == ("warehouse.SellerInventoryBatches", "local_raw")
    return envelope["response"]


def replay(label: str) -> schema.SellerInventoryBatches:
    spec = SAMPLES[label]
    calls: list[dict[str, object]] = []

    async def transport(method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        assert (method, url, body) == ("POST", route.SELLER_INVENTORY_BATCHES, spec["request"])
        calls.append(body)
        return parse_response_data(url, json.dumps(read_response(label), ensure_ascii=False).encode(), False,
        )

    result = asyncio.run(WarehouseAPI.SellerInventoryBatches(
        SimpleNamespace(_request_with_sign=transport), **spec["arguments"],
    ))
    assert calls == [spec["request"]]
    return result


@pytest.mark.parametrize("label", EXPECTED)
def test_batches_paired_wire_and_public_contract(label: str) -> None:
    raw = read_response(label)
    result = replay(label)
    assert set(raw) == {"code", "message", "error_details", "request_id", "response_time", "data", "total"}
    assert (result.response_count, result.total_count) == EXPECTED[label]
    public = result.model_dump()
    assert json.loads(result.model_dump_json()) == public
    assert (public["code"], public["message"], public["errors"], public["request_id"], public["response_time"]) == (
        raw["code"], raw["message"], raw["error_details"], raw["request_id"], raw["response_time"],
    )
    for origin, row in zip(raw["data"], public["data"], strict=True):
        assert set(origin) == set(FIELDS.values()) | {"price"}
        assert list(row) == list(FIELDS)
        assert "price" not in row and "inventory_unit_fee" not in row
        expected = {name: origin[alias] for name, alias in FIELDS.items()}
        for name in MONEY:
            expected[name] = float(expected[name])
        for name in INTEGER_TEXT:
            expected[name] = int(expected[name])
        expected["age_days"] = 0 if expected["age_days"] is None else int(expected["age_days"])
        expected["supplier_ids"] = [int(i) for i in expected["supplier_ids"]]
        assert json.dumps(row, ensure_ascii=False) == json.dumps(expected, ensure_ascii=False)


def test_batches_preserved_filter_search_and_page_pairs() -> None:
    assert set(SAMPLES) == set(EXPECTED)
    assert len({entry["sha256"] for entry in SAMPLES.values()}) == len(SAMPLES)
    po = SAMPLES["purchase-number"]["arguments"]["search_value"]
    assert all(po in item.purchase_numbers for item in replay("purchase-number").data)
    batch = SAMPLES["batch-number"]["arguments"]["search_value"]
    assert replay("batch-number").data[0].batch_number == batch
    assert replay("batch-warehouse").data == replay("batch-number").data
    assert not replay("search-miss").data and SAMPLES["search-miss"]["arguments"]["search_value"] != batch
    for label in ("single-warehouse", "multiple-warehouses", "batch-warehouse"):
        ids = set(map(int, SAMPLES[label]["request"]["wids"].split(",")))
        assert all(item.warehouse_id in ids for item in replay(label).data)
    for label in ("single-type", "multiple-types"):
        types = set(map(int, SAMPLES[label]["request"]["stock_in_type_list"].split(",")))
        assert all(item.transaction_type // 100 in types for item in replay(label).data)
    zero_stock = replay("include-zero")
    empty_age = [
        idx for idx, row in enumerate(read_response("include-zero")["data"])
        if row["inventory_age"] is None
    ]
    assert empty_age
    assert all(zero_stock.data[idx].age_days == 0 for idx in empty_age)
    assert all(item.total_qty > 0 for item in replay("exclude-zero").data)
    assert replay("page-0").data[2:] == replay("page-2").data
    assert not replay("empty-page").data


def test_batches_static_examples_follow_the_same_paired_response() -> None:
    call, shown = documentation_example(WarehouseAPI.SellerInventoryBatches)
    validate_public_example(shown, schema.SellerInventoryBatches)
    assert {item.arg: ast.literal_eval(item.value) for item in call.keywords} == SAMPLES["purchase-number"]["arguments"]
    full = replay("purchase-number").model_dump()
    row = {k: v[:1] if isinstance(v, list) else v for k, v in full["data"][0].items()}
    assert shown == {**full, "data": [row, Ellipsis]}
    assert schema.SellerInventoryBatches.model_fields["data"].examples == [[row]]
    assert {k: f.examples for k, f in schema.SellerInventoryBatch.model_fields.items()} == {
        k: [v] for k, v in row.items()
    }
    for field, sample in {
        "warehouse_ids": "single-warehouse", "search_field": "purchase-number",
        "search_value": "purchase-number", "transaction_types": "single-type", "exclude_zero_stock": "purchase-number",
    }.items():
        assert param.SellerInventoryBatches.model_fields[field].examples == [SAMPLES[sample]["arguments"][field]]
    descriptions = {k: f.description or "" for k, f in schema.SellerInventoryBatch.model_fields.items()}
    assert "ending_balance_qty = fulfillable_qty + unsellable_qty + pending_qc_qty" in descriptions["ending_balance_qty"]
    assert "in_transit_balance_qty = fulfillable_in_transit_qty + unsellable_in_transit_qty" in descriptions["in_transit_balance_qty"]
    assert "total_qty = ending_balance_qty + in_transit_balance_qty" in descriptions["total_qty"]
    assert "stock_cost ≈ stock_unit_cost × total_qty" in descriptions["stock_cost"]
    assert "value_amt + transaction_fee" not in descriptions["stock_cost"]
    assert "purchase_unit_cost × total_qty" not in descriptions["value_amt"]


def test_batches_null_and_missing_response_fields() -> None:
    row = read_response("purchase-number")["data"][0]
    for key in FIELDS.values():
        with pytest.raises(ValidationError) as missing:
            schema.SellerInventoryBatch.model_validate({k: v for k, v in row.items() if k != key})
        assert any(e["loc"] == (key,) for e in missing.value.errors(include_input=False))
        if key == "inventory_age":
            assert schema.SellerInventoryBatch.model_validate({**row, key: None}).age_days == 0
            assert schema.SellerInventoryBatch.model_validate({**row, key: "0"}).age_days == 0
        else:
            with pytest.raises(ValidationError) as null:
                schema.SellerInventoryBatch.model_validate({**row, key: None})
            assert any(e["loc"] == (key,) for e in null.value.errors(include_input=False))


def test_batches_public_age_is_integer_and_still_required() -> None:
    model = schema.SellerInventoryBatch
    public = model.model_json_schema(mode="serialization")
    assert public["properties"]["age_days"]["type"] == "integer"
    assert "age_days" in public["required"]
    assert model.model_fields["age_days"].is_required()


@pytest.mark.parametrize("args", [
    {"warehouse_ids": []}, {"transaction_types": []}, {"search_value": " "},
    {"offset": -1}, {"length": -1}, {"exclude_zero_stock": 2},
])
def test_batches_invalid_parameters_stop_before_transport(args: dict[str, object]) -> None:
    async def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("invalid parameters must stop before transport")

    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(WarehouseAPI.SellerInventoryBatches(SimpleNamespace(_request_with_sign=forbidden), **args))
