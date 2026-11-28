"""Replay the masked Warehouse FBA inventory v1 sample without network access."""

from __future__ import annotations

import ast
import asyncio
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace

from documentation_contract import documentation_example, validate_output_structure
from lingxingapi.warehourse import param, route, schema
from lingxingapi.warehourse.api import WarehouseAPI

FIXTURES = Path(__file__).parent / "fixtures/warehouse/fba_inventory"


def test_fba_inventory_first_page_and_documentation() -> None:
    manifest = json.loads((FIXTURES / "fba_inventory-manifest.json").read_bytes())
    [entry] = [item for item in manifest["samples"] if item["label"] == "first_page"]
    fixture = (FIXTURES / entry["fixture"]).read_bytes()
    assert sha256(fixture).hexdigest() == entry["sha256"]
    sample = json.loads(fixture)
    assert sample["source"] == "local_raw"
    assert sample["endpoint"] == "warehouse.FbaInventory"
    raw = sample["response"]
    assert set(raw) == {"code", "message", "error_details", "request_id", "response_time", "data", "total"}
    assert set(raw["data"]) == {"list", "total"}
    rows = raw["data"]["list"]
    assert (raw["code"], raw["total"], raw["data"]["total"], len(rows)) == (0, 0, 7, 4)
    expected_aliases = {
        field.validation_alias or name
        for name, field in schema.FbaInventoryItem.model_fields.items()
    }
    assert len(expected_aliases) == 50
    assert all(set(row) == expected_aliases | {"name"} for row in rows)
    assert all(row["name"] == row["wname"] for row in rows)
    assert all(row["afn_fulfillable_quantity_multi"] == [] for row in rows)
    assert len({(row["sid"], row["msku"]) for row in rows}) == len(rows)
    assert all(row["sid"] == entry["arguments"]["sids"] for row in rows)
    assert all(row["product_image"].startswith("https://images.example.invalid/") for row in rows)

    requests: list[dict[str, object]] = []

    async def capture(method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        assert (method, url, body) == ("POST", route.FBA_INVENTORY, entry["request"])
        assert body == {"sid": str(entry["arguments"]["sids"]), "offset": 0, "length": 4}
        requests.append(body)
        return WarehouseAPI._handle_response_data(
            SimpleNamespace(), url, json.dumps(raw, ensure_ascii=False).encode(), False
        )

    model = asyncio.run(
        WarehouseAPI.FbaInventory(SimpleNamespace(_request_with_sign=capture), **entry["arguments"])
    )
    assert len(requests) == 1
    exported = model.model_dump()
    assert json.loads(model.model_dump_json()) == exported
    assert (model.response_count, model.total_count, len(model.data)) == (4, 7, 4)
    for raw_row, item in zip(rows, exported["data"], strict=True):
        assert len(item) == 50 and "name" not in item
        assert item["parent_asin"] == raw_row["parent_asin"]
        assert item["afn_reserved_qty"] == raw_row["afn_reserved_quantity"]
        assert item["afn_fulfillable_locals"] == []
        assert item["historical_days_of_supply"] == float(raw_row["historical_days_of_supply"])

    call, shown = documentation_example(WarehouseAPI.FbaInventory)
    assert not call.args
    assert {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords} == entry["arguments"]
    validate_output_structure(shown, schema.FbaInventory)
    assert shown == {**exported, "data": [exported["data"][0], Ellipsis]}
    field_example = {key: field.examples for key, field in schema.FbaInventoryItem.model_fields.items()}
    assert field_example == {key: [value] for key, value in exported["data"][0].items()}
    assert all(type(field_example[key][0]) is type(value) for key, value in exported["data"][0].items())
    assert (shown["response_count"], shown["total_count"]) == (4, 7)
    assert schema.FbaInventory.model_fields["data"].examples == [[exported["data"][0]]]
    assert {key: param.FbaInventory.model_fields[key].examples for key in entry["arguments"]} == {
        key: [value] for key, value in entry["arguments"].items()
    }


def test_fba_inventory_replays_real_europe_shared_entries() -> None:
    manifest = json.loads((FIXTURES / "fba_inventory-manifest.json").read_bytes())
    assert {item["label"] for item in manifest["samples"]} == {"first_page", "europe_shared"}
    assert len({item["sha256"] for item in manifest["samples"]}) == len(manifest["samples"]) == 2
    [entry] = [item for item in manifest["samples"] if item["label"] == "europe_shared"]
    fixture = (FIXTURES / entry["fixture"]).read_bytes()
    assert sha256(fixture).hexdigest() == entry["sha256"]
    sample = json.loads(fixture)
    assert sample["source"] == "local_raw"
    assert sample["endpoint"] == "warehouse.FbaInventory"
    raw = sample["response"]
    assert set(raw) == {"code", "message", "error_details", "request_id", "response_time", "data", "total"}
    assert set(raw["data"]) == {"list", "total"}
    rows = raw["data"]["list"]
    assert (raw["code"], raw["total"], raw["data"]["total"], len(rows)) == (0, 0, 118, 15)
    expected_aliases = {
        field.validation_alias or name
        for name, field in schema.FbaInventoryItem.model_fields.items()
    }
    assert len(expected_aliases) == 50 and all(set(row) == expected_aliases | {"name"} for row in rows)
    assert all(row["sid"] == entry["arguments"]["sids"] and row["share_type"] == 2 for row in rows)
    assert len({(row["sid"], row["msku"]) for row in rows}) == 15
    assert sum(bool(row["afn_fulfillable_quantity_multi"]) for row in rows) == 1

    requests: list[dict[str, object]] = []

    async def capture(method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        assert (method, url, body) == ("POST", route.FBA_INVENTORY, entry["request"])
        assert body == {"sid": str(entry["arguments"]["sids"]), "offset": 0, "length": 15}
        requests.append(body)
        return WarehouseAPI._handle_response_data(
            SimpleNamespace(), url, json.dumps(raw, ensure_ascii=False).encode(), False
        )

    model = asyncio.run(
        WarehouseAPI.FbaInventory(SimpleNamespace(_request_with_sign=capture), **entry["arguments"])
    )
    assert len(requests) == 1
    assert (model.response_count, model.total_count, len(model.data)) == (15, 118, 15)
    assert json.loads(model.model_dump_json()) == model.model_dump()
    for raw_row, item in zip(rows, model.data, strict=True):
        assert item.stock_share_type == 2 and len(item.model_dump()) == 50
        records = raw_row["afn_fulfillable_quantity_multi"]
        if not records:
            assert item.afn_fulfillable_locals == []
            continue
        assert len(item.afn_fulfillable_locals) == len(records) == 4
        for wire, entry_model in zip(records, item.afn_fulfillable_locals, strict=True):
            assert set(wire) == {"name", "quantity_for_local_fulfillment"}
            assert entry_model.seller_name == wire["name"]
            assert entry_model.seller_name.startswith("示例")
            assert type(entry_model.afn_fulfillable_qty) is int
            assert entry_model.afn_fulfillable_qty == int(wire["quantity_for_local_fulfillment"]) > 0
        first = item.afn_fulfillable_locals[0]
        examples = {
            name: field.examples for name, field in schema.FbaInventoryFulfillableLocal.model_fields.items()
        }
        assert examples == {name: [value] for name, value in first.model_dump().items()}
