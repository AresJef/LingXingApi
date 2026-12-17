"""Paired, anonymized SellerInventory responses replayed through the public SDK."""

from __future__ import annotations
from lingxingapi.base.api import parse_response_data


import ast
import asyncio
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
from typing import TypeAlias

import pytest
from pydantic import BaseModel, ValidationError

from documentation_contract import documentation_example, validate_public_example
from lingxingapi import errors
from lingxingapi.warehouse import param, route, schema
from lingxingapi.warehouse.api import WarehouseAPI

JsonObject: TypeAlias = dict[str, object]
FIXTURES = Path(__file__).parent / "fixtures/warehouse/seller_inventory"
SAMPLES = {x["label"]: x for x in json.loads((FIXTURES / "seller_inventory-manifest.json").read_bytes())["samples"]}
EXPECTED = {
    "local-stock": (10, 10), "overseas-stock": (8, 8), "sku-exact": (1, 1),
    "sku-unknown": (0, 0), "page-0-1": (1, 10), "page-1-1": (1, 10), "page-0-2": (2, 10),
}


def wire(label: str) -> JsonObject:
    spec = SAMPLES[label]
    source = (FIXTURES / spec["fixture"]).read_bytes()
    assert sha256(source).hexdigest() == spec["sha256"]
    envelope = json.loads(source)
    assert (envelope["endpoint"], envelope["source"]) == ("warehouse.SellerInventory", "local_raw")
    return envelope["response"]


def get_result(label: str) -> schema.SellerInventory:
    spec = SAMPLES[label]
    calls: list[JsonObject] = []

    async def transport(method: str, url: str, *, body: JsonObject) -> JsonObject:
        assert (method, url, body) == ("POST", route.SELLER_INVENTORY, spec["request"])
        calls.append(body)
        return parse_response_data(url, json.dumps(wire(label), ensure_ascii=False).encode(), False)

    res = asyncio.run(WarehouseAPI.SellerInventory(SimpleNamespace(_request_with_sign=transport), **spec["arguments"]))
    assert calls == [spec["request"]]
    return res


def aliases(model: type[BaseModel]) -> set[str]:
    return {field.validation_alias or field.alias or name for name, field in model.model_fields.items()}


def one_per_list(value: object) -> object:
    if isinstance(value, list):
        return [one_per_list(value[0])] if value else []
    if isinstance(value, dict):
        return {k: one_per_list(v) for k, v in value.items()}
    return value


@pytest.mark.parametrize("label", EXPECTED)
def test_paired_seller_inventory(label: str) -> None:
    raw = wire(label)
    assert set(raw) == {"code", "message", "error_details", "request_id", "response_time", "data", "total"}
    result = get_result(label)
    assert (result.response_count, result.total_count) == EXPECTED[label]
    assert json.loads(result.model_dump_json()) == result.model_dump()

    for original, row in zip(raw["data"], result.model_dump()["data"], strict=True):
        assert set(original) == aliases(schema.SellerInventoryItem) | {"stock_price"}
        assert "stock_price" not in row and original["stock_price"] == original["stock_cost"]
        assert list(row) == list(schema.SellerInventoryItem.model_fields)
        assert (row["warehouse_id"], row["sid"], row["lsku_id"], row["lsku"], row["fnsku"]) == (
            original["wid"], int(original["seller_id"]), original["product_id"], original["sku"], original["fnsku"]
        )
        assert type(row["box_fulfillable_qty"]) is float
        assert row["total_qty"] == (
            row["fulfillable_qty"] + row["unsellable_qty"] + row["pending_qc_qty"] + row["locked_qty"]
        )
        assert all(set(bucket) == aliases(schema.SellerInventoryItemAge) for bucket in original["stock_age_list"])
        assert row["age_buckets"] == [
            {"age_range": bucket["name"], "age_range_qty": bucket["qty"]}
            for bucket in original["stock_age_list"]
        ]
        assert all(type(bucket["age_range_qty"]) is int for bucket in row["age_buckets"])
        third = original["third_inventory"]
        assert set(third) == aliases(schema.ThirdPartyInventory)
        for comparison, parsed in zip(
            third["third_inventory_data"], row["third_party_inventory"]["inventory_comparisons"], strict=True
        ):
            assert set(comparison) == aliases(schema.ThirdPartyInventoryComparison)
            assert parsed["diff_qty"] == parsed["erp_qty"] - parsed["third_party_qty"]
            assert type(parsed["third_party_qty"]) is int and type(parsed["is_box_sync_enabled"]) is bool
            assert all(set(sku) == aliases(schema.ThirdPartyInventoryComparisonSku) for sku in comparison["children"])


def test_pagination_and_fuzzy_controls_preserved() -> None:
    assert set(SAMPLES) == set(EXPECTED)
    assert len({i["sha256"] for i in SAMPLES.values()}) == len(SAMPLES)
    assert get_result("page-0-2").data == get_result("page-0-1").data + get_result("page-1-1").data
    assert get_result("sku-exact").data[0].lsku == SAMPLES["sku-exact"]["arguments"]["lsku"]
    assert SAMPLES["sku-exact"]["arguments"]["lsku"] != SAMPLES["sku-unknown"]["arguments"]["lsku"]
    assert get_result("sku-unknown").data == []


def test_seller_inventory_documentation_matches_the_paired_output() -> None:
    call, shown = documentation_example(WarehouseAPI.SellerInventory)
    validate_public_example(shown, schema.SellerInventory)
    assert {k.arg: ast.literal_eval(k.value) for k in call.keywords} == SAMPLES["overseas-stock"]["arguments"]
    complete = get_result("overseas-stock").model_dump()
    assert shown == {**complete, "data": [one_per_list(complete["data"][1]), Ellipsis]}
    assert schema.SellerInventory.model_fields["data"].examples == [[shown["data"][0]]]
    assert {k: param.SellerInventory.model_fields[k].examples for k in ("warehouse_ids", "lsku")} == {
        "warehouse_ids": [SAMPLES["overseas-stock"]["arguments"]["warehouse_ids"]],
        "lsku": [SAMPLES["sku-exact"]["arguments"]["lsku"]],
    }


def test_model_missing_null_and_normalization_semantics() -> None:
    sample = wire("overseas-stock")["data"][1]
    monetary = {"purchase_price", "price", "head_stock_price", "stock_cost", "stock_cost_total"}
    top = {field.validation_alias or name: name for name, field in schema.SellerInventoryItem.model_fields.items()}
    for key, sdk_name in top.items():
        missing = {k: v for k, v in sample.items() if k != key}
        with pytest.raises(ValidationError) as no_key:
            schema.SellerInventoryItem.model_validate(missing)
        assert any(e["loc"] == (key,) for e in no_key.value.errors(include_input=False))
        null = {**sample, key: None}
        if key in monetary:
            assert schema.SellerInventoryItem.model_validate(null).model_dump()[sdk_name] == 0.0
        elif key == "third_inventory":
            shared = schema.SellerInventoryItem.model_validate(null).third_party_inventory.model_dump()
            assert shared.pop("inventory_comparisons") == [] and set(shared.values()) == {0}
        else:
            with pytest.raises(ValidationError) as explicit_null:
                schema.SellerInventoryItem.model_validate(null)
            assert any(e["loc"] == (key,) for e in explicit_null.value.errors(include_input=False))
    for invalid in (False, 0, "", [1]):
        with pytest.raises(ValidationError) as error:
            schema.SellerInventoryItem.model_validate({**sample, "third_inventory": invalid})
        assert error.value.errors()[0]["loc"] == ("third_inventory",)
    for empty in ({}, []):
        assert schema.SellerInventoryItem.model_validate({**sample, "third_inventory": empty}).third_party_inventory.inventory_comparisons == []
    nested = deepcopy(sample["third_inventory"])
    nested["third_inventory_data"] = None
    with pytest.raises(ValidationError):
        schema.SellerInventoryItem.model_validate({**sample, "third_inventory": nested})


@pytest.mark.parametrize("args", [{"warehouse_ids": []}, {"lsku": " "}, {"offset": -1}, {"length": -1}])
def test_invalid_parameters_stop_before_request(args: JsonObject) -> None:
    async def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("不应发包")
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(WarehouseAPI.SellerInventory(SimpleNamespace(_request_with_sign=forbidden), **args))


def test_nested_wire_missing_and_null_by_model() -> None:
    row = wire("overseas-stock")["data"][1]
    nested = row["third_inventory"]
    comparison = nested["third_inventory_data"][0]
    for model, source in (
        (schema.SellerInventoryItemAge, row["stock_age_list"][0]),
        (schema.ThirdPartyInventoryComparison, comparison),
        (schema.ThirdPartyInventoryComparisonSku, comparison["children"][0]),
    ):
        for key in source:
            with pytest.raises(ValidationError) as missing:
                model.model_validate({k: v for k, v in source.items() if k != key})
            assert any(e["loc"] == (key,) for e in missing.value.errors(include_input=False))
            with pytest.raises(ValidationError) as explicit_null:
                model.model_validate({**source, key: None})
            assert any(e["loc"] == (key,) for e in explicit_null.value.errors(include_input=False))
    for key in set(nested) - {"third_inventory_data"}:
        absent = schema.ThirdPartyInventory.model_validate({k: v for k, v in nested.items() if k != key})
        explicit = schema.ThirdPartyInventory.model_validate({**nested, key: None})
        name = next(k for k, f in schema.ThirdPartyInventory.model_fields.items() if f.validation_alias == key)
        assert getattr(absent, name) == getattr(explicit, name) == 0
    absent = schema.ThirdPartyInventory.model_validate({k: v for k, v in nested.items() if k != "third_inventory_data"})
    assert absent.inventory_comparisons == []
