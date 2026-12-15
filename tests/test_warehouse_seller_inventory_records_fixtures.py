"""Replay approved masked batch ledger scenarios through the SDK, offline."""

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

from documentation_contract import documentation_example, validate_documentation
from lingxingapi.warehouse import route, schema
from lingxingapi.warehouse.api import WarehouseAPI

FIXTURES = Path(__file__).parent / "fixtures/warehouse/seller_inventory_records"
MANIFEST = json.loads((FIXTURES / "seller_inventory_records-manifest.json").read_bytes())
SAMPLES = {item["label"]: item for item in MANIFEST["samples"]}
FIELDS = {
    "batch_record_number": "batch_state_id", "batch_number": "batch_no", "source_batch_numbers": "source_batch_no",
    "transaction_number": "order_sn", "source_transaction_numbers": "source_order_sn",
    "transaction_subtype": "type", "transaction_subtype_desc": "type_name",
    "warehouse_id": "wid", "warehouse_name": "wh_name", "sid": "store_id", "seller_name": "store_name",
    "lsku_id": "product_id", "lsku": "sku", "product_name": "product_name", "msku": "msku", "fnsku": "fnsku",
    "transaction_time": "batch_time", "update_time": "update_time", "operator_id": "opt_uid", "operator_name": "opt_name",
    "fulfillable_qty_chg": "good_num", "unsellable_qty_chg": "bad_num", "pending_qc_qty_chg": "qc_num",
    "ending_balance_qty": "balance_num",
    "fulfillable_in_transit_qty": "good_transit_num", "unsellable_in_transit_qty": "bad_transit_num",
    "in_transit_balance_qty": "transit_balance_num",
    "value_amt": "amount", "transaction_fee": "fee", "first_leg_fee": "head_stock_cost", "stock_cost": "stock_cost",
    "purchase_plan_numbers": "plan_sn", "purchase_numbers": "purchase_order_sns",
    "receiving_numbers": "delivery_order_sns", "supplier_ids": "supplier_ids", "supplier_names": "supplier_names",
}
OMITTED = {
    "purchase_price", "stock_price", "price", "head_stock_price", "storage_used_lock_num", "storage_defective_lock_num",
    "purchase_order_sn", "delivery_order_sn", "supplier_id", "supplier_name", "country_name", "country_id",
    "store_country", "product_pic", "sku_identifier",
}
MONEY = {"value_amt", "transaction_fee", "first_leg_fee", "stock_cost"}
COUNTS = {"purchase-number": (4, 4), "fbm-outbound": (2, 2)}


def _response(label: str) -> dict[str, Any]:
    spec = SAMPLES[label]
    file = FIXTURES / spec["fixture"]
    assert file.is_file() and not file.is_symlink()
    payload = file.read_bytes()
    assert sha256(payload).hexdigest() == spec["sha256"]
    envelope = json.loads(payload)
    assert list(envelope) == ["source", "endpoint", "response"]
    assert envelope["endpoint"] == MANIFEST["endpoint"] == "warehouse.SellerInventoryRecords"
    assert envelope["source"] == "local_raw"
    return envelope["response"]


def _replay(label: str) -> schema.SellerInventoryRecords:
    spec = SAMPLES[label]
    calls: list[dict[str, object]] = []

    async def transport(method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        assert (method, url, body) == ("POST", route.SELLER_INVENTORY_RECORDS, spec["request"])
        calls.append(body)
        return parse_response_data(url, json.dumps(_response(label), ensure_ascii=False).encode(), False,
        )

    result = asyncio.run(WarehouseAPI.SellerInventoryRecords(
        SimpleNamespace(_request_with_sign=transport), **spec["arguments"],
    ))
    assert calls == [spec["request"]]
    return result


@pytest.mark.parametrize("label", COUNTS)
def test_records_paired_wire_and_public_contract(label: str) -> None:
    raw = _response(label)
    parsed = _replay(label)
    assert set(raw) == {"code", "message", "error_details", "request_id", "response_time", "data", "total"}
    assert (parsed.response_count, parsed.total_count) == COUNTS[label]
    fields = schema.SellerInventoryRecord.model_fields
    assert {name: field.validation_alias or name for name, field in fields.items()} == FIELDS
    rows = []
    for wire in raw["data"]:
        assert set(wire) == set(FIELDS.values()) | OMITTED
        row = {name: wire[key] for name, key in FIELDS.items()}
        for name in MONEY:
            row[name] = float(row[name])
        for name in ("sid", "transaction_subtype"):
            row[name] = int(row[name])
        row["supplier_ids"] = list(map(int, row["supplier_ids"]))
        rows.append(row)
    expected = {
        "code": raw["code"], "message": raw["message"], "errors": raw["error_details"],
        "request_id": raw["request_id"], "response_time": raw["response_time"],
        "response_count": len(rows), "total_count": raw["total"], "data": rows,
    }
    exact = json.dumps(expected, ensure_ascii=False)
    for alias in (False, True):
        for mode in ("python", "json"):
            result = parsed.model_dump(mode=mode, by_alias=alias, warnings="error")
            assert json.dumps(result, ensure_ascii=False) == exact
        assert json.dumps(json.loads(parsed.model_dump_json(by_alias=alias)), ensure_ascii=False) == exact


def test_records_pairs_preserve_purchase_and_fbm_behavior() -> None:
    assert set(SAMPLES) == set(COUNTS)
    assert len({v["sha256"] for v in SAMPLES.values()}) == len(SAMPLES)
    purchase = _replay("purchase-number")
    out = _replay("fbm-outbound")
    p = SAMPLES["purchase-number"]["arguments"]["search_value"]
    o = SAMPLES["fbm-outbound"]["arguments"]["search_value"]
    assert all(item.purchase_numbers == [p] for item in purchase.data)
    assert any(item.operator_id and item.operator_name and item.supplier_ids for item in purchase.data)
    assert any(item.pending_qc_qty_chg < 0 < item.fulfillable_qty_chg for item in purchase.data)
    assert all(item.transaction_number == o and item.transaction_subtype == 3801 for item in out.data)
    assert all(item.fulfillable_qty_chg < 0 and item.pending_qc_qty_chg == 0 for item in out.data)
    assert all(item.operator_id == 0 and item.operator_name == "" for item in out.data)


def test_records_runnable_documentation_matches_paired_response() -> None:
    method = WarehouseAPI.SellerInventoryRecords
    shown = validate_documentation(method, schema.SellerInventoryRecords)
    call, parsed_example = documentation_example(method)
    assert shown == parsed_example
    assert {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords} == SAMPLES["purchase-number"]["arguments"]
    entire = _replay("purchase-number").model_dump()
    row = {k: v[:1] if isinstance(v, list) else v for k, v in entire["data"][0].items()}
    assert shown == {**entire, "data": [row, Ellipsis]}
    assert schema.SellerInventoryRecords.model_fields["data"].examples == [[row]]
    fields = schema.SellerInventoryRecord.model_fields
    for name, value in row.items():
        if name == "fulfillable_qty_chg":
            value = _replay("fbm-outbound").data[0].fulfillable_qty_chg
        elif name == "pending_qc_qty_chg":
            value = next(x["pending_qc_qty_chg"] for x in entire["data"] if x["pending_qc_qty_chg"] < 0)
        assert fields[name].examples == [value]
    assert "对账" in fields["ending_balance_qty"].description
    assert "transaction_fee +" not in fields["stock_cost"].description


@pytest.mark.parametrize("key", FIELDS.values())
def test_records_each_business_field_rejects_missing_and_null(key: str) -> None:
    row = _response("purchase-number")["data"][0]
    for raw, missing in [({k: v for k, v in row.items() if k != key}, True), ({**row, key: None}, False)]:
        with pytest.raises(ValidationError) as exc:
            schema.SellerInventoryRecord.model_validate(raw)
        [error] = exc.value.errors(include_input=False)
        assert error["loc"] == (key,)
        assert (error["type"] == "missing") is missing
