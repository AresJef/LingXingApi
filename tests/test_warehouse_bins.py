"""Replay a genuine empty WarehouseBins response through its SDK entry."""
from __future__ import annotations

import ast
import asyncio
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from documentation_contract import documentation_example, validate_output_structure
from lingxingapi.warehourse import param, route, schema
from lingxingapi.warehourse.api import WarehouseAPI

ROOT = Path(__file__).parent / "fixtures/warehouse/warehouse_bins"


def test_warehouse_bins_replays_sanitized_empty_sample() -> None:
    manifest = json.loads((ROOT / "warehouse_bins-manifest.json").read_bytes())
    [entry] = manifest["samples"]
    payload = (ROOT / entry["fixture"]).read_bytes()
    assert sha256(payload).hexdigest() == entry["sha256"]
    sample = json.loads(payload)
    assert sample["source"] == "local_raw" and sample["endpoint"] == "warehouse.WarehouseBins"
    raw = sample["response"]
    assert set(raw) == {"code", "message", "error_details", "request_id", "response_time", "data", "total"}
    assert raw["code"] == raw["total"] == 0 and raw["data"] == []
    calls: list[dict[str, object]] = []

    async def capture(method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        assert (method, url, body) == ("POST", route.WAREHOUSE_BINS, {"limit": 50})
        assert body == entry["request"]
        calls.append(body)
        return WarehouseAPI._handle_response_data(
            SimpleNamespace(), url, json.dumps(raw, ensure_ascii=False).encode(), False
        )

    model = asyncio.run(WarehouseAPI.WarehouseBins(SimpleNamespace(_request_with_sign=capture), **entry["arguments"]))
    assert len(calls) == 1
    assert model.data == [] and model.response_count == model.total_count == 0
    assert model.model_dump()["data"] == []



@pytest.mark.parametrize(("ids", "wire_id"), [(None, None), (21, "21"), ([21, 22, 21], "21,22,21")])
def test_warehouse_bins_serializes_official_bin_id_key(ids: int | list[int] | None, wire_id: str | None) -> None:
    calls: list[dict[str, object]] = []

    async def capture(method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        assert (method, url) == ("POST", route.WAREHOUSE_BINS)
        calls.append(body)
        return {"data": [], "total": 0}

    model = asyncio.run(WarehouseAPI.WarehouseBins(
        SimpleNamespace(_request_with_sign=capture),
        warehouse_ids=7, bin_ids=ids, bin_status=2, bin_type=5, offset=0, length=20,
    ))
    expected: dict[str, object] = {"wid": "7", "status": 2, "type": 5, "offset": 0, "limit": 20}
    if wire_id is not None:
        expected["id"] = wire_id
    assert calls == [expected] and model.data == []


def test_warehouse_bins_reconstructed_shape_through_public_sdk() -> None:
    """Synthetic values; keys and types follow the official successful response example."""
    warehouse_id = 990101
    bin_id = 990201
    wire_bin = {
        "wid": warehouse_id,
        "Ware_house_name": "示例仓库",
        "id": bin_id,
        "storage_bin": "A-1-3",
        "type": 5,
        "status": 2,
        "sku_fnsku": [
            {
                "store_id": "0", "seller_name": "", "product_id": 990301,
                "sku": "DEMO-LOCAL-A", "fnsku": "", "product_name": "示例商品 A",
            },
            {
                "store_id": "990401", "seller_name": "示例店铺", "product_id": 990302,
                "sku": "DEMO-LOCAL-B", "fnsku": "X0DEMO0001", "product_name": "示例商品 B",
            },
        ],
    }
    response = {
        "code": 0, "message": "success", "error_details": [],
        "request_id": "99000000-0000-4000-8000-000000000001",
        "response_time": "2001-01-01 00:00:00", "data": [wire_bin], "total": 2,
    }

    async def capture(method: str, url: str, *, body: dict[str, object]) -> object:
        assert (method, url, body) == (
            "POST", route.WAREHOUSE_BINS,
            {"wid": str(warehouse_id), "id": str(bin_id), "status": 2, "type": 5, "offset": 0, "limit": 1},
        )
        return WarehouseAPI._handle_response_data(
            SimpleNamespace(), url, json.dumps(response, ensure_ascii=False).encode(), False
        )

    model = asyncio.run(WarehouseAPI.WarehouseBins(
        SimpleNamespace(_request_with_sign=capture),
        warehouse_ids=warehouse_id, bin_ids=bin_id, bin_status=2, bin_type=5, offset=0, length=1,
    ))
    assert (model.response_count, model.total_count) == (1, 2)
    assert {f.validation_alias or k for k, f in schema.WarehouseBin.model_fields.items()} == set(wire_bin)
    assert {f.validation_alias or k for k, f in schema.WarehouseBinItem.model_fields.items()} == {
        "store_id", "seller_name", "product_id", "sku", "fnsku", "product_name",
    }
    expected = {
        "warehouse_id": warehouse_id, "warehouse_name": "示例仓库",
        "bin_id": bin_id, "bin_name": "A-1-3", "bin_type": 5, "bin_status": 2,
        "skus": [
            {
                "sid": 0, "seller_name": "", "lsku_id": 990301,
                "lsku": "DEMO-LOCAL-A", "fnsku": "", "product_name": "示例商品 A",
            },
            {
                "sid": 990401, "seller_name": "示例店铺", "lsku_id": 990302,
                "lsku": "DEMO-LOCAL-B", "fnsku": "X0DEMO0001", "product_name": "示例商品 B",
            },
        ],
    }
    assert json.dumps(model.data[0].model_dump(), ensure_ascii=False) == json.dumps(expected, ensure_ascii=False)

    representative = model.data[0].model_dump()
    item = representative["skus"][1]
    representative["skus"] = [item]
    assert "官方成功响应" in (WarehouseAPI.WarehouseBins.__doc__ or "")
    assert "官方成功响应" in (schema.WarehouseBins.__doc__ or "")
    call, shown = documentation_example(WarehouseAPI.WarehouseBins)
    validate_output_structure(shown, schema.WarehouseBins)
    assert {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords} == {
        "warehouse_ids": warehouse_id, "bin_ids": bin_id, "bin_status": 2,
        "bin_type": 5, "offset": 0, "length": 1,
    }
    expected_result = model.model_dump()
    expected_result["data"] = [representative]
    assert shown == expected_result
    assert schema.WarehouseBins.model_fields["data"].examples == [[representative]]
    assert "结构示意" in (schema.WarehouseBin.__doc__ or "")
    for k, v in representative.items():
        assert schema.WarehouseBin.model_fields[k].examples == [v]
    for k, v in item.items():
        assert schema.WarehouseBinItem.model_fields[k].examples == [v]
    assert {
        k: field.examples for k, field in param.WarehouseBins.model_fields.items()
    } == {
        "warehouse_ids": [warehouse_id], "bin_ids": [bin_id], "bin_status": [2],
        "bin_type": [5], "offset": [0], "length": [50],
    }


@pytest.mark.parametrize("wire_key", ["wid", "Ware_house_name", "id", "storage_bin", "type", "status", "sku_fnsku"])
def test_warehouse_bins_reconstruction_keeps_existing_parse_boundaries(wire_key: str) -> None:
    base: dict[str, object] = {"wid": 990101, "Ware_house_name": "示例仓库", "id": 990201,
            "storage_bin": "A-1-3", "status": 2, "type": 5, "sku_fnsku": []}
    assert schema.WarehouseBin.model_validate(base).skus == []
    with pytest.raises(ValidationError) as exc:
        schema.WarehouseBin.model_validate({k: v for k, v in base.items() if k != wire_key})
    assert [(e["loc"], e["type"]) for e in exc.value.errors(include_input=False)] == [
        ((wire_key,), "missing")
    ]
    if wire_key in {"status", "type"}:
        v = schema.WarehouseBin.model_validate({**base, wire_key: None})
        assert (v.bin_status if wire_key == "status" else v.bin_type) == 0
    else:
        with pytest.raises(ValidationError):
            schema.WarehouseBin.model_validate({**base, wire_key: None})


@pytest.mark.parametrize(("example_key", "table_key"), [("status", "whb_status"), ("sku", "SKU"), ("fnsku", "FNSKU")])
def test_warehouse_bins_does_not_invent_fallback_aliases(example_key: str, table_key: str) -> None:
    row: dict[str, object]
    model: type[schema.WarehouseBin] | type[schema.WarehouseBinItem]
    if example_key == "status":
        model = schema.WarehouseBin
        row = {"wid": 990101, "Ware_house_name": "示例仓库", "id": 990201, "storage_bin": "A-1-3",
               "status": 2, "type": 5, "sku_fnsku": []}
    else:
        model = schema.WarehouseBinItem
        row = {"store_id": "0", "seller_name": "", "product_id": 990301,
               "sku": "DEMO-LOCAL-A", "fnsku": "", "product_name": "示例商品 A"}
    row[table_key] = row.pop(example_key)
    with pytest.raises(ValidationError) as exc:
        model.model_validate(row)
    assert [(e["loc"], e["type"]) for e in exc.value.errors(include_input=False)] == [
        ((example_key,), "missing")
    ]


@pytest.mark.parametrize("wire_key", ["store_id", "seller_name", "product_id", "sku", "fnsku", "product_name"])
def test_warehouse_bins_reconstructed_item_required_and_non_null(wire_key: str) -> None:
    raw: dict[str, object] = {
        "store_id": "0", "seller_name": "", "product_id": 990301,
        "sku": "DEMO-LOCAL-A", "fnsku": "", "product_name": "示例商品 A",
    }
    with pytest.raises(ValidationError) as missing:
        schema.WarehouseBinItem.model_validate({k: v for k, v in raw.items() if k != wire_key})
    assert [(e["loc"], e["type"]) for e in missing.value.errors(include_input=False)] == [
        ((wire_key,), "missing")
    ]
    with pytest.raises(ValidationError) as null:
        schema.WarehouseBinItem.model_validate({**raw, wire_key: None})
    assert [e["loc"] for e in null.value.errors(include_input=False)] == [(wire_key,)]
