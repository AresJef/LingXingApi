"""Replay the three masked Warehouse inventory v2 scenarios through the public method."""

from __future__ import annotations

import ast
import asyncio
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from documentation_contract import documentation_example, validate_output_structure
from lingxingapi.warehourse import route, schema
from lingxingapi.warehourse.api import WarehouseAPI

FIXTURES = Path(__file__).parent / "fixtures/warehouse/fba_inventory_details"
SCENES = {"nonshared": 1, "europe_shared": 6, "advanced_or": 3}


def single_items(value: object) -> object:
    if isinstance(value, list):
        return [single_items(value[0])] if value else []
    if isinstance(value, dict):
        return {key: single_items(item) for key, item in value.items()}
    return value


@pytest.mark.parametrize("scene", SCENES)
def test_warehouse_fba_inventory_details_masked_raw_replay(scene: str) -> None:
    manifest = json.loads((FIXTURES / "fba_inventory_details-manifest.json").read_bytes())
    assert {item["label"] for item in manifest["samples"]} == SCENES.keys()
    assert len({item["sha256"] for item in manifest["samples"]}) == len(SCENES)
    [entry] = [item for item in manifest["samples"] if item["label"] == scene]
    body = (FIXTURES / entry["fixture"]).read_bytes()
    assert sha256(body).hexdigest() == entry["sha256"]
    fixture = json.loads(body)
    assert (fixture["endpoint"], fixture["source"]) == ("warehouse.FbaInventoryDetails", "local_raw")
    raw = fixture["response"]
    assert set(raw) == {"code", "message", "error_details", "request_id", "response_time", "data", "total"}
    assert (raw["code"], raw["total"], len(raw["data"])) == (0, SCENES[scene], SCENES[scene])
    fields = schema.FbaInventoryDetailItem.model_fields
    aliases = {key: field.validation_alias or key for key, field in fields.items()}
    assert len(aliases) == 86
    assert all(set(row) == set(aliases.values()) for row in raw["data"])

    requests: list[dict[str, object]] = []

    async def capture(method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        assert (method, url, body) == ("POST", route.FBA_INVENTORY_DETAILS, entry["request"])
        requests.append(body)
        return WarehouseAPI._handle_response_data(
            SimpleNamespace(), url, json.dumps(raw, ensure_ascii=False).encode(), False
        )

    response = asyncio.run(
        WarehouseAPI.FbaInventoryDetails(SimpleNamespace(_request_with_sign=capture), **entry["arguments"])
    )
    assert len(requests) == 1
    exported = response.model_dump()
    assert json.loads(response.model_dump_json()) == exported
    assert (response.response_count, response.total_count) == (SCENES[scene], SCENES[scene])
    for wire, row in zip(raw["data"], exported["data"], strict=True):
        assert list(row) == list(aliases)
        assert wire["name"].startswith("示例仓库")
        assert not wire["small_image_url"] or wire["small_image_url"].startswith("https://images.example.invalid/")
        for key, alias in aliases.items():
            val = wire[alias]
            if key == "afn_fulfillable_locals":
                assert all(set(x) == {"sid", "name", "quantity_for_local_fulfillment"} for x in val or [])
                assert row[key] == [
                    {"sid": x["sid"], "seller_name": x["name"], "afn_fulfillable_qty": int(x["quantity_for_local_fulfillment"])}
                    for x in val or []
                ]
            else:
                annotation = fields[key].annotation
                expected = annotation(val) if annotation in (int, float) else val
                assert row[key] == expected and type(row[key]) is type(expected)

    if scene == "nonshared":
        [row] = raw["data"]
        assert row["sid"] == entry["arguments"]["sids"] and row["share_type"] == 0
        assert row["seller_sku"] == entry["arguments"]["search_value"]
        assert row["fba_storage_quantity_list"] is None
    elif scene == "advanced_or":
        [criterion] = json.loads(requests[0]["senior_search_list"])
        assert criterion["search_field"] == "sku"
        requested = entry["arguments"]["advanced_search"]["lsku"]
        assert criterion["search_value"] == requested and len(requested) == 2
        assert {row["sku"] for row in raw["data"]} == set(requested)
    else:
        assert sum(bool(row["parent_asin_arr"]) for row in raw["data"]) == 1
        shared = [row for row in exported["data"] if row["afn_fulfillable_locals"]]
        assert len(shared) == 3 and all(row["sid"] == 0 and row["stock_share_type"] == 2 for row in shared)
        call, shown = documentation_example(WarehouseAPI.FbaInventoryDetails)
        assert {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords} == entry["arguments"]
        validate_output_structure(shown, schema.FbaInventoryDetails)
        assert shown == {**exported, "data": [single_items(shared[0]), Ellipsis]}
        assert schema.FbaInventoryDetails.model_fields["data"].examples == [[shown["data"][0]]]
        first_local = shared[0]["afn_fulfillable_locals"][0]
        assert {k: f.examples for k, f in schema.FbaInventoryDetailFulfillableLocal.model_fields.items()} == {
            k: [v] for k, v in first_local.items()
        }


def test_warehouse_fba_inventory_details_required_keys_and_null_policy() -> None:
    from pydantic import ValidationError

    fixture = json.loads((FIXTURES / "fba_inventory_details-europe_shared.json").read_bytes())
    [wire, *_] = [item for item in fixture["response"]["data"] if item["fba_storage_quantity_list"]]
    model = schema.FbaInventoryDetailItem
    for field, info in model.model_fields.items():
        key = info.validation_alias or field
        missing = {k: v for k, v in wire.items() if k != key}
        with pytest.raises(ValidationError) as error:
            model.model_validate(missing)
        assert any(issue["loc"] == (key,) for issue in error.value.errors(include_input=False))
        if field == "afn_fulfillable_locals":
            assert model.model_validate({**wire, key: None}).afn_fulfillable_locals == []
        else:
            with pytest.raises(ValidationError) as error:
                model.model_validate({**wire, key: None})
            assert any(issue["loc"] == (key,) for issue in error.value.errors(include_input=False))

    local = wire["fba_storage_quantity_list"][0]
    for key in local:
        for malformed in ({k: v for k, v in local.items() if k != key}, {**local, key: None}):
            with pytest.raises(ValidationError) as error:
                model.model_validate({**wire, "fba_storage_quantity_list": [malformed]})
            assert any(
                issue["loc"] == ("fba_storage_quantity_list", 0, key)
                for issue in error.value.errors(include_input=False)
            )


@pytest.mark.parametrize("arguments", [{"sids": "not-an-id"}, {"advanced_search": {"asin": None}}])
def test_warehouse_fba_inventory_details_invalid_input_never_sends(arguments: dict[str, object]) -> None:
    from lingxingapi.warehourse.api import errors

    async def fail(*args: object, **kwargs: object) -> None:
        pytest.fail("invalid parameters must not reach transport")

    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(WarehouseAPI.FbaInventoryDetails(SimpleNamespace(_request_with_sign=fail), **arguments))
