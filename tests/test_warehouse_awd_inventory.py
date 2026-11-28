"""Run paired AWD warehouse samples through the public SDK without network access."""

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
from lingxingapi import errors
from lingxingapi.warehourse import param, route, schema
from lingxingapi.warehourse.api import WarehouseAPI

FIXTURES = Path(__file__).parent / "fixtures/warehouse/awd_inventory"
EXPECTED = {"warehouse_positive": 1, "warehouse_negative": 0}


def samples() -> dict[str, dict[str, object]]:
    doc = json.loads((FIXTURES / "awd_inventory-manifest.json").read_bytes())
    entries = {e["label"]: e for e in doc["samples"]}
    assert entries.keys() == EXPECTED.keys()
    assert len({e["sha256"] for e in entries.values()}) == 2
    a, b = (entries[k]["arguments"] for k in EXPECTED)
    assert a["warehouse_ids"] != b["warehouse_ids"]
    assert a["search_value"] == b["search_value"]
    return entries


def read_response(entry: dict[str, object]) -> dict[str, object]:
    content = (FIXTURES / entry["fixture"]).read_bytes()
    assert sha256(content).hexdigest() == entry["sha256"]
    body = json.loads(content)
    assert (body["endpoint"], body["source"]) == ("warehouse.AwdInventory", "local_raw")
    return body["response"]


@pytest.mark.parametrize("label", EXPECTED)
def test_awd_inventory_paired_real_warehouse_requests(label: str) -> None:
    entry = samples()[label]
    raw = read_response(entry)
    args = entry["arguments"]
    assert set(raw) == {"code", "message", "error_details", "request_id", "response_time", "data", "total"}
    assert set(raw["data"]) == {"list", "total"}
    rows = raw["data"]["list"]
    count = EXPECTED[label]
    assert (raw["code"], raw["total"], raw["data"]["total"], len(rows)) == (0, 0, count, count)
    fields = schema.AwdInventoryItem.model_fields
    alias = {k: f.validation_alias or k for k, f in fields.items()}
    assert len(alias) == 39
    assert all(set(r) == set(alias.values()) for r in rows)

    observed: list[dict[str, object]] = []

    async def transport(method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        assert (method, url, body) == ("POST", route.AWD_INVENTORY, entry["request"])
        assert body == {
            "search_field": "seller_sku", "search_value": args["search_value"],
            "wids": str(args["warehouse_ids"]), "length": args["length"],
        }
        observed.append(body)
        return WarehouseAPI._handle_response_data(
            SimpleNamespace(), url, json.dumps(raw, ensure_ascii=False).encode(), False
        )

    model = asyncio.run(WarehouseAPI.AwdInventory(SimpleNamespace(_request_with_sign=transport), **args))
    assert len(observed) == 1
    assert (model.response_count, model.total_count) == (count, count)
    exported = model.model_dump()
    assert exported == json.loads(model.model_dump_json())
    for source, actual in zip(rows, exported["data"], strict=True):
        assert list(actual) == list(fields)
        assert actual["msku"] == args["search_value"]
        assert actual["warehouse_name"].startswith("示例 AWD 仓")
        assert actual["seller_name"].startswith("示例店铺")
        assert actual["asin_url"] == "https://catalog.example.invalid/dp/" + actual["asin"]
        assert actual["image_url"].startswith("https://images.example.invalid/")
        assert actual["thumbnail_url"].startswith("https://images.example.invalid/")
        assert actual["spu_attributes"] == actual["categories"] == []
        assert len(actual["operator_names"]) == 1 and actual["operator_names"][0].startswith("示例负责人")
        for k, w in alias.items():
            value = source[w]
            if fields[k].annotation in (int, float):
                expected = fields[k].annotation(value)
            else:
                expected = value
            assert type(actual[k]) is type(expected) and actual[k] == expected
        call, shown = documentation_example(WarehouseAPI.AwdInventory)
        assert {k.arg: ast.literal_eval(k.value) for k in call.keywords} == args
        validate_output_structure(shown, schema.AwdInventory)
        assert shown == exported
        assert {k: f.examples for k, f in fields.items()} == {k: [v] for k, v in actual.items()}
        assert schema.AwdInventory.model_fields["data"].examples == [[actual]]
        assert (shown["response_count"], shown["total_count"]) == (count, count)
        assert {k: param.AwdInventory.model_fields[k].examples for k in args} == {
            k: [v] for k, v in args.items()
        }


def test_awd_inventory_required_keys_and_null_policy() -> None:
    raw = read_response(samples()["warehouse_positive"])
    [item] = raw["data"]["list"]
    for k in item:
        no_key = {key: value for key, value in item.items() if key != k}
        for candidate in (no_key, {**item, k: None}):
            if k in {"sku", "product_name"} and k in candidate:
                field = "lsku" if k == "sku" else k
                assert schema.AwdInventoryItem.model_validate(candidate).model_dump()[field] == ""
                continue
            with pytest.raises(ValidationError) as raised:
                schema.AwdInventoryItem.model_validate(candidate)
            assert any(issue["loc"] == (k,) for issue in raised.value.errors(include_input=False))
    blank = schema.AwdInventoryItem.model_validate({**item, "sku": "", "product_name": ""})
    assert blank.lsku == blank.product_name == ""
    # Synthetic model shape probe, not evidence of non-empty AWD SPU attributes.
    attrs = [{"attr_id": 137, "attr_name": "尺寸", "attr_value": "S"}]
    result = schema.AwdInventoryItem.model_validate({**item, "attribute": attrs})
    assert result.model_dump()["spu_attributes"] == attrs
    for key in attrs[0]:
        for child in ({k: v for k, v in attrs[0].items() if k != key}, {**attrs[0], key: None}):
            with pytest.raises(ValidationError) as raised:
                schema.AwdInventoryItem.model_validate({**item, "attribute": [child]})
            assert any(issue["loc"] == ("attribute", 0, key) for issue in raised.value.errors(include_input=False))


def test_awd_invalid_param_stops_before_transport() -> None:
    async def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("invalid input must not reach transport")

    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(
            WarehouseAPI.AwdInventory(SimpleNamespace(_request_with_sign=forbidden), warehouse_ids="invalid")
        )

def test_awd_official_nullable_shape_through_public_api() -> None:
    # Synthetic edge derived from the official example, not a live fixture result.
    entry = samples()["warehouse_positive"]
    raw = read_response(entry)
    [row] = raw["data"]["list"]
    original = row.copy()
    row["sku"] = row["product_name"] = None

    async def transport(method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        assert (method, url, body) == ("POST", route.AWD_INVENTORY, entry["request"])
        return WarehouseAPI._handle_response_data(
            SimpleNamespace(), url, json.dumps(raw, ensure_ascii=False).encode(), False
        )

    model = asyncio.run(
        WarehouseAPI.AwdInventory(SimpleNamespace(_request_with_sign=transport), **entry["arguments"])
    )
    assert (model.response_count, model.total_count) == (1, 1)
    assert model.data[0].model_dump() == {
        **schema.AwdInventoryItem.model_validate(original).model_dump(), "lsku": "", "product_name": "",
    }
