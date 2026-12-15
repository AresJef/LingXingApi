"""Replay approved read-only warehouse bin statement fixtures without network access."""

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

from documentation_contract import documentation_example, validate_output_structure
from lingxingapi import errors
from lingxingapi.warehouse import param, route, schema
from lingxingapi.warehouse.api import WarehouseAPI

FIXTURES = Path(__file__).parent / "fixtures/warehouse/seller_inventory_bin_records"
ENDPOINT = "warehouse.SellerInventoryBinRecords"
SAMPLES = {
    s["label"]: s for s in json.loads(
        (FIXTURES / "seller_inventory_bin_records-manifest.json").read_bytes()
    )["samples"]
}
EXPECTED = {"anchor-day": (6, 6), "p0": (2, 6), "p2": (2, 6), "past-end": (0, 6), "combo-hit": (2, 2)}
FIELDS = {
    "warehouse_id": "wid", "warehouse_name": "ware_house_name", "bin_id": "whb_id",
    "bin_name": "whb_name", "bin_type_desc": "whb_type_name",
    "transaction_number": "order_sn", "transaction_type": "type", "transaction_type_desc": "type_text",
    "transaction_time": "opt_time", "transaction_qty_chg": "num", "transaction_note": "remark",
    "sid": "seller_id", "lsku_id": "product_id", "lsku": "sku", "product_name": "product_name",
    "fnsku": "fnsku", "operator_id": "opt_uid", "operator_name": "opt_realname",
}


def _read(label: str) -> dict[str, Any]:
    spec = SAMPLES[label]
    file = FIXTURES / spec["fixture"]
    assert file.is_file() and not file.is_symlink()
    body = file.read_bytes()
    assert sha256(body).hexdigest() == spec["sha256"]
    envelope = json.loads(body)
    assert (envelope["source"], envelope["endpoint"]) == ("local_raw", ENDPOINT)
    return envelope["response"]


def _replay(label: str) -> schema.SellerInventoryBinRecords:
    spec = SAMPLES[label]
    calls: list[dict[str, object]] = []

    async def transport(method: str, url: str, *, body: dict[str, object]) -> object:
        assert (method, url, body) == ("POST", route.SELLER_INVENTORY_BIN_RECORDS, spec["request"])
        calls.append(body)
        return parse_response_data(url, json.dumps(_read(label), ensure_ascii=False).encode(), False,
        )

    out = asyncio.run(WarehouseAPI.SellerInventoryBinRecords(
        SimpleNamespace(_request_with_sign=transport), **spec["arguments"],
    ))
    assert calls == [spec["request"]]
    return out


@pytest.mark.parametrize("label", EXPECTED)
def test_bin_records_paired_contract(label: str) -> None:
    wire = _read(label)
    result = _replay(label)
    assert set(wire) == {"code", "message", "error_details", "request_id", "response_time", "total", "data"}
    assert (result.response_count, result.total_count) == EXPECTED[label]
    fields = schema.SellerInventoryBinRecord.model_fields
    assert list(fields) == list(FIELDS)
    assert {n: f.validation_alias or n for n, f in fields.items()} == FIELDS
    rows = []
    for raw in wire["data"]:
        assert set(raw) == set(FIELDS.values())
        row = {key: raw[value] for key, value in FIELDS.items()}
        assert type(row["sid"]) is str
        row["sid"] = int(row["sid"])
        rows.append(row)
    expected = {
        "code": wire["code"], "message": wire["message"], "errors": wire["error_details"],
        "request_id": wire["request_id"], "response_time": wire["response_time"],
        "response_count": len(rows), "total_count": wire["total"], "data": rows,
    }
    exact = json.dumps(expected, ensure_ascii=False)
    for alias in (False, True):
        for mode in ("python", "json"):
            assert json.dumps(result.model_dump(mode=mode, by_alias=alias, warnings="error"), ensure_ascii=False) == exact
        assert json.dumps(json.loads(result.model_dump_json(by_alias=alias)), ensure_ascii=False) == exact


def test_bin_records_paging_and_filters() -> None:
    original = _replay("anchor-day").data
    assert _replay("p0").data == original[:2]
    assert _replay("p2").data == original[2:4]
    assert _replay("past-end").data == []
    assert {row.transaction_type for row in original} == {22, 28}
    assert {row.transaction_qty_chg > 0 for row in original} == {True, False}
    spec = SAMPLES["combo-hit"]
    matched = _replay("combo-hit").data
    assert spec["request"]["bin_type_list"] == "1"
    assert matched == [
        row for row in original if row.warehouse_id == spec["arguments"]["warehouse_ids"]
        and row.transaction_type == spec["arguments"]["transaction_types"] and row.bin_type_desc == "待检暂存"
    ]


def test_bin_records_examples() -> None:
    spec = SAMPLES["anchor-day"]
    result = _replay("anchor-day").model_dump()
    row = result["data"][spec["example_index"]]
    assert row["transaction_qty_chg"] == 200 and row["fnsku"] and row["transaction_note"]
    method = WarehouseAPI.SellerInventoryBinRecords
    call, shown = documentation_example(method)
    validate_output_structure(shown, schema.SellerInventoryBinRecords)
    assert {k.arg: ast.literal_eval(k.value) for k in call.keywords} == spec["arguments"]
    assert shown == {**result, "data": [row]}
    assert schema.SellerInventoryBinRecords.model_fields["data"].examples == [[row]]
    for k, f in schema.SellerInventoryBinRecord.model_fields.items():
        assert f.examples == [row[k]]
    for k in ("warehouse_ids", "transaction_types", "bin_types", "start_date", "end_date"):
        assert param.SellerInventoryBinRecords.model_fields[k].examples == [SAMPLES["combo-hit"]["arguments"][k]]


@pytest.mark.parametrize("key", FIELDS.values())
@pytest.mark.parametrize("null", [False, True])
def test_bin_records_explicit_null_and_missing_leaf(key: str, null: bool) -> None:
    value = dict(_read("anchor-day")["data"][0])
    if null:
        value[key] = None
    else:
        value.pop(key)
    with pytest.raises(ValidationError) as exc:
        schema.SellerInventoryBinRecord.model_validate(value)
    entries = exc.value.errors(include_input=False)
    assert [x["loc"] for x in entries] == [(key,)]
    assert (entries[0]["type"] == "missing") is not null


@pytest.mark.parametrize("key", ["warehouse_ids", "transaction_types", "bin_types", "offset", "length"])
def test_bin_records_invalid_input_never_reaches_transport(key: str) -> None:
    async def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("transport called for invalid input")

    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(WarehouseAPI.SellerInventoryBinRecords(
            SimpleNamespace(_request_with_sign=forbidden), **{key: -1},
        ))
