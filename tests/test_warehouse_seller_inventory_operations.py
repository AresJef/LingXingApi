"""Offline replay of approved inventory-operation snapshots."""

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

from documentation_contract import documentation_example, has_information, validate_output_structure
from lingxingapi.warehouse import route, schema
from lingxingapi.warehouse.api import WarehouseAPI

FIXTURES = Path(__file__).parent / "fixtures/warehouse/seller_inventory_operations"
SAMPLES = {item["label"]: item for item in json.loads(
    (FIXTURES / "seller_inventory_operations-manifest.json").read_bytes()
)["samples"]}
EXPECTED = {"locking": (100, 108), "purchase-qc": (50, 548)}
FIELDS = {
    "transaction_id": "statement_id", "transaction_number": "order_sn",
    "ref_transaction_number": "ref_order_sn", "warehouse_id": "wid", "warehouse_name": "ware_house_name",
    "lsku_id": "product_id", "lsku": "sku", "product_name": "product_name",
    "brand_id": "bid", "brand_name": "brand_name", "sid": "seller_id", "fnsku": "fnsku",
    "transaction_type": "type", "transaction_type_desc": "type_text",
    "transaction_subtype": "sub_type", "transaction_subtype_desc": "sub_type_text", "transaction_time": "opt_time",
    "operator_id": "opt_uid", "operator_name": "opt_real_name", "transaction_note": "remark",
    "fulfillable_qty_chg": "product_good_num", "fulfillable_balance_qty": "good_balance_num",
    "fulfillable_locked_qty_chg": "product_lock_good_num", "fulfillable_locked_balance_qty": "good_lock_balance_num",
    "unsellable_qty_chg": "product_bad_num", "unsellable_balance_qty": "bad_balance_num",
    "unsellable_locked_qty_chg": "product_lock_bad_num", "unsellable_locked_balance_qty": "bad_lock_balance_num",
    "pending_qc_qty_chg": "product_qc_num", "pending_qc_balance_qty": "qc_balance_num",
    "fulfillable_in_transit_qty_chg": "good_transit_num", "fulfillable_in_transit_balance_qty": "good_transit_balance_num",
    "unsellable_in_transit_qty_chg": "bad_transit_num", "unsellable_in_transit_balance_qty": "bad_transit_balance_num",
    "total_qty_chg": "product_total",
    "purchase_unit_cost": "single_cg_price", "value_amt": "product_amounts",
    "transaction_unit_fee": "single_fee_cost", "transaction_fee": "fee_cost",
    "first_mile_unit_cost": "head_stock_price", "first_leg_fee": "head_stock_cost",
    "stock_unit_cost": "single_stock_price", "stock_cost": "stock_cost",
}
MONEY = {
    "purchase_unit_cost", "value_amt", "transaction_unit_fee", "transaction_fee",
    "first_mile_unit_cost", "first_leg_fee", "stock_unit_cost", "stock_cost",
}
BALANCES = {
    "fulfillable_balance_qty": "fulfillable_qty_chg",
    "fulfillable_locked_balance_qty": "fulfillable_locked_qty_chg",
    "unsellable_balance_qty": "unsellable_qty_chg",
    "unsellable_locked_balance_qty": "unsellable_locked_qty_chg",
    "pending_qc_balance_qty": "pending_qc_qty_chg",
    "fulfillable_in_transit_balance_qty": "fulfillable_in_transit_qty_chg",
    "unsellable_in_transit_balance_qty": "unsellable_in_transit_qty_chg",
}


def _read(label: str) -> dict[str, Any]:
    p = FIXTURES / SAMPLES[label]["fixture"]
    assert p.is_file() and not p.is_symlink()
    b = p.read_bytes()
    assert sha256(b).hexdigest() == SAMPLES[label]["sha256"]
    envelope = json.loads(b)
    assert (envelope["source"], envelope["endpoint"]) == ("local_raw", "warehouse.SellerInventoryOperations")
    return envelope["response"]


def _replay(label: str) -> schema.SellerInventoryOperations:
    spec = SAMPLES[label]
    calls: list[dict[str, object]] = []

    async def transport(method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        assert (method, url, body) == ("POST", route.SELLER_INVENTORY_OPERATIONS, spec["request"])
        calls.append(body)
        return parse_response_data(url, json.dumps(_read(label), ensure_ascii=False).encode(), False,
        )

    response = asyncio.run(WarehouseAPI.SellerInventoryOperations(
        SimpleNamespace(_request_with_sign=transport), **spec["arguments"],
    ))
    assert calls == [spec["request"]]
    return response


@pytest.mark.parametrize("label", EXPECTED)
def test_operations_paired_contract(label: str) -> None:
    wire = _read(label)
    assert set(wire) == {"code", "message", "error_details", "request_id", "response_time", "total", "data"}
    result = _replay(label)
    assert (result.response_count, result.total_count) == EXPECTED[label]
    fields = schema.SellerInventoryOperation.model_fields
    assert list(fields) == list(FIELDS)
    assert {name: field.validation_alias or name for name, field in fields.items()} == FIELDS
    records = []
    for raw in wire["data"]:
        assert set(raw) == set(FIELDS.values())
        row = {name: raw[alias] for name, alias in FIELDS.items()}
        row["sid"] = int(row["sid"])
        for name in MONEY:
            row[name] = 0.0 if row[name] in ("", None) else float(row[name])
        records.append(row)
    expected = {
        "code": wire["code"], "message": wire["message"], "errors": wire["error_details"],
        "request_id": wire["request_id"], "response_time": wire["response_time"],
        "response_count": len(records), "total_count": wire["total"], "data": records,
    }
    exact = json.dumps(expected, ensure_ascii=False)
    for alias in (False, True):
        for mode in ("python", "json"):
            assert json.dumps(result.model_dump(mode=mode, by_alias=alias, warnings="error"), ensure_ascii=False) == exact
        assert json.dumps(json.loads(result.model_dump_json(by_alias=alias)), ensure_ascii=False) == exact


def test_operations_examples_and_business_boundaries() -> None:
    assert set(SAMPLES) == set(EXPECTED)
    locking = _replay("locking").model_dump()
    lrow = locking["data"][SAMPLES["locking"]["example_index"]]
    qc = _replay("purchase-qc").model_dump()["data"][SAMPLES["purchase-qc"]["example_index"]]
    assert lrow["fulfillable_qty_chg"] == -1 and lrow["fulfillable_locked_qty_chg"] == 1 and lrow["total_qty_chg"] == 0
    assert qc["pending_qc_qty_chg"] < 0 and qc["total_qty_chg"] == 0 and qc["stock_cost"] > 0
    assert qc["fnsku"] and qc["ref_transaction_number"]
    method = WarehouseAPI.SellerInventoryOperations
    call, shown = documentation_example(method)
    # The intact locking row has no FNSKU or related order. Those two
    # nonempty examples are verified against the separate approved QC row.
    validate_output_structure(shown, schema.SellerInventoryOperations, require_information=False)
    fields = schema.SellerInventoryOperation.model_fields
    assert {k for k, v in lrow.items() if has_information(fields[k].examples[0]) and not has_information(v)} == {
        "fnsku", "ref_transaction_number",
    }
    assert {k.arg: ast.literal_eval(k.value) for k in call.keywords} == SAMPLES["locking"]["arguments"]
    assert shown == {**locking, "data": [lrow, Ellipsis]}
    assert schema.SellerInventoryOperations.model_fields["data"].examples == [[lrow]]
    for k, v in lrow.items():
        if k in {"ref_transaction_number", "fnsku", "pending_qc_qty_chg", "purchase_unit_cost", "value_amt", "stock_unit_cost", "stock_cost"}:
            v = qc[k]
        assert fields[k].examples == [v]
    for balance, delta in BALANCES.items():
        assert f"上一笔 {balance} + 本笔 {delta}" in fields[balance].description
    assert "本笔没有可用或次品在途变动时" in fields["total_qty_chg"].description
    assert "value_amt +" not in fields["stock_cost"].description


@pytest.mark.parametrize("name,wire", FIELDS.items())
def test_operations_response_field_missing_and_null(name: str, wire: str) -> None:
    row = _read("locking")["data"][0]
    with pytest.raises(ValidationError) as exc:
        schema.SellerInventoryOperation.model_validate({k: v for k, v in row.items() if k != wire})
    assert [(e["loc"], e["type"]) for e in exc.value.errors(include_input=False)] == [((wire,), "missing")]
    if name in MONEY:
        assert getattr(schema.SellerInventoryOperation.model_validate({**row, wire: None}), name) == 0.0
    else:
        with pytest.raises(ValidationError) as exc:
            schema.SellerInventoryOperation.model_validate({**row, wire: None})
        assert [e["loc"] for e in exc.value.errors(include_input=False)] == [(wire,)]
