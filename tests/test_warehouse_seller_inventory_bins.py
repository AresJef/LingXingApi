"""Offline tests for the paired SellerInventoryBins requests and responses."""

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

FIXTURES = Path(__file__).parent / "fixtures/warehouse/seller_inventory_bins"
SAMPLES = {
    item["label"]: item
    for item in json.loads((FIXTURES / "seller_inventory_bins-manifest.json").read_bytes())["samples"]
}
EXPECTED = {
    "baseline": (20, 20),
    "overseas": (4, 4),
    "bin-type-1": (8, 8),
    "bin-type-2": (10, 10),
    "bin-type-3": (1, 1),
    "bin-type-4": (1, 1),
    "bin-type-1-2-3-4": (20, 20),
    "page-0-1": (1, 20),
    "page-1-1": (1, 20),
    "page-0-2": (2, 20),
    "page-999999-1": (0, 20),
}
ITEM_KEYS = {
    "warehouse_id": "wid",
    "warehouse_name": "wh_name",
    "bin_id": "whb_id",
    "bin_name": "whb_name",
    "bin_type": "whb_type",
    "bin_type_desc": "whb_type_name",
    "sid": "store_id",
    "lsku_id": "product_id",
    "lsku": "sku",
    "product_name": "product_name",
    "msku": "msku",
    "fnsku": "fnsku",
    "unlocked_qty": "validNum",
    "locked_qty": "lockNum",
    "total_qty": "total",
    "third_party_inventory": "third_inventory",
}
THIRD_KEYS = {
    "fulfillable_qty": "qty_sellable",
    "pending_qty": "qty_pending",
    "reserved_qty": "qty_reserved",
    "in_transit_qty": "qty_onway",
    "box_fulfillable_qty": "box_qty_sellable",
    "box_pending_qty": "box_qty_pending",
    "box_reserved_qty": "box_qty_reserved",
    "box_in_transit_qty": "box_qty_onway",
}


def read_response(label: str) -> dict[str, Any]:
    spec = SAMPLES[label]
    content = (FIXTURES / spec["fixture"]).read_bytes()
    assert sha256(content).hexdigest() == spec["sha256"]
    envelope = json.loads(content)
    assert (envelope["endpoint"], envelope["source"]) == ("warehouse.SellerInventoryBins", "local_raw")
    response = envelope["response"]
    assert set(response) == {"code", "message", "error_details", "request_id", "response_time", "data", "total"}
    return response


def replay(label: str) -> schema.SellerInventoryBins:
    spec = SAMPLES[label]
    calls: list[dict[str, object]] = []

    async def transport(method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        assert (method, url, body) == ("POST", route.SELLER_INVENTORY_BINS, spec["request"])
        calls.append(body)
        return parse_response_data(url, json.dumps(read_response(label), ensure_ascii=False).encode(), False,
        )

    result = asyncio.run(WarehouseAPI.SellerInventoryBins(
        SimpleNamespace(_request_with_sign=transport), **spec["arguments"],
    ))
    assert calls == [spec["request"]]
    return result


@pytest.mark.parametrize("label", EXPECTED)
def test_seller_inventory_bins_paired_contract(label: str) -> None:
    raw = read_response(label)
    result = replay(label)
    out = result.model_dump()
    assert (result.response_count, result.total_count) == EXPECTED[label]
    assert json.loads(result.model_dump_json()) == out
    assert (out["code"], out["message"], out["errors"], out["request_id"], out["response_time"]) == (
        raw["code"], raw["message"], raw["error_details"], raw["request_id"], raw["response_time"],
    )
    for wire, public in zip(raw["data"], out["data"], strict=True):
        assert set(wire) == set(ITEM_KEYS.values())
        assert list(public) == list(ITEM_KEYS)
        assert type(wire["store_id"]) is str
        expected = {name: wire[key] for name, key in ITEM_KEYS.items()}
        expected["sid"] = int(wire["store_id"])
        third = wire["third_inventory"]
        assert set(third) == set(THIRD_KEYS.values())
        expected["third_party_inventory"] = {
            **{name: third[key] for name, key in THIRD_KEYS.items()}, "inventory_comparisons": [],
        }
        assert json.dumps(public, sort_keys=True) == json.dumps(expected, sort_keys=True)


def test_bins_filters_pagination_and_pairing() -> None:
    assert set(SAMPLES) == set(EXPECTED)
    assert len({case["sha256"] for case in SAMPLES.values()}) == len(SAMPLES)
    pieces = [replay(f"bin-type-{idx}").data for idx in range(1, 5)]
    assert all(part and all(row.bin_type == idx for row in part) for idx, part in enumerate(pieces, 1))
    merged = replay("bin-type-1-2-3-4").data
    assert sorted(row.model_dump_json() for row in merged) == sorted(
        row.model_dump_json() for part in pieces for row in part
    )
    assert replay("page-0-2").data == replay("page-0-1").data + replay("page-1-1").data
    assert replay("page-0-2").data == replay("baseline").data[:2]
    assert not replay("page-999999-1").data
    for label in EXPECTED:
        ids = set(map(int, SAMPLES[label]["request"].get("wid", "").split(",")))
        assert all(row.warehouse_id in ids for row in replay(label).data)


def test_bins_doc_examples_use_paired_public_sdk_output() -> None:
    call, shown = documentation_example(WarehouseAPI.SellerInventoryBins)
    validate_output_structure(shown, schema.SellerInventoryBins)
    assert {item.arg: ast.literal_eval(item.value) for item in call.keywords} == SAMPLES["baseline"]["arguments"]
    complete = replay("baseline").model_dump()
    row = complete["data"][0]
    assert shown == {**complete, "data": [row, Ellipsis]}
    assert schema.SellerInventoryBins.model_fields["data"].examples == [[row]]
    assert {key: field.examples for key, field in schema.SellerInventoryBinItem.model_fields.items()} == {
        key: [value] for key, value in row.items()
    }
    assert param.SellerInventoryBins.model_fields["warehouse_ids"].examples == [
        SAMPLES["baseline"]["arguments"]["warehouse_ids"]
    ]
    assert param.SellerInventoryBins.model_fields["bin_types"].examples == [
        SAMPLES["bin-type-1-2-3-4"]["arguments"]["bin_types"][:1]
    ]


@pytest.mark.parametrize("args", [{"warehouse_ids": []}, {"bin_types": []}, {"length": -1}, {"offset": -1}])
def test_bins_bad_parameters_do_not_send(args: dict[str, object]) -> None:
    async def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("invalid parameters must stop before transport")

    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(WarehouseAPI.SellerInventoryBins(SimpleNamespace(_request_with_sign=forbidden), **args))


def test_bins_missing_and_explicit_null() -> None:
    sample = read_response("baseline")["data"][0]
    for key in ITEM_KEYS.values():
        with pytest.raises(ValidationError) as missing:
            schema.SellerInventoryBinItem.model_validate({k: v for k, v in sample.items() if k != key})
        assert any(e["loc"] == (key,) for e in missing.value.errors(include_input=False))
        if key != "third_inventory":
            with pytest.raises(ValidationError) as null:
                schema.SellerInventoryBinItem.model_validate({**sample, key: None})
            assert any(e["loc"] == (key,) for e in null.value.errors(include_input=False))
    for invalid in (False, 0, "", [1]):
        with pytest.raises(ValidationError) as error:
            schema.SellerInventoryBinItem.model_validate({**sample, "third_inventory": invalid})
        assert error.value.errors()[0]["loc"] == ("third_inventory",)
    for value in (None, [], {}):
        model = schema.SellerInventoryBinItem.model_validate({**sample, "third_inventory": value})
        assert model.third_party_inventory.model_dump() == {
            **dict.fromkeys(THIRD_KEYS, 0), "inventory_comparisons": [],
        }
    third = sample["third_inventory"]
    for name, key in THIRD_KEYS.items():
        for value in ({**third, key: None}, {k: v for k, v in third.items() if k != key}):
            standalone = schema.SellerInventoryBinItem.model_validate({**sample, "third_inventory": value})
            assert getattr(standalone.third_party_inventory, name) == 0
    with pytest.raises(ValidationError):
        schema.SellerInventoryBinItem.model_validate({
            **sample, "third_inventory": {**third, "third_inventory_data": None},
        })
    raw = read_response("baseline")
    for altered in ({k: v for k, v in raw.items() if k != "data"}, {**raw, "data": None}):
        with pytest.raises(ValidationError):
            schema.SellerInventoryBins.model_validate(altered)
