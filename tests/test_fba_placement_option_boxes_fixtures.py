"""Published redacted PlacementOptionBoxes fixtures and their manifest links."""

from __future__ import annotations

from support.collections import checked_request_bindings, check_public_relationships
from support.collections.fba_placement_option_boxes import evaluate as evaluate_public

from copy import deepcopy
import hashlib
from pathlib import Path
import re

import pytest
from pydantic import TypeAdapter

from lingxingapi.fba import schema

from fba_placement_option_boxes_contract import validate_placement_option_boxes_response
from placement_option_boxes_helpers import PRODUCT_TEXT_FIELDS
from response_contract import load_json_bytes

DIAGNOSTIC_LABELS: tuple[str, ...] = ('mismatched-sid', 'sid-zero', 'unknown-plan', 'malformed-plan')
NOT_RUN: list[str] = ['multiple-options',
 'multiple-shipments',
 'OFFERED-EXPIRED-options',
 'empty-options',
 'empty-boxes',
 'empty-products',
 'other-volume-units']
RELATIONSHIPS: dict[str, object] = {'reference': 'reference', 'end_reference': 'control-end'}

DIRECTORY = Path(__file__).parent / "fixtures/fba/sta"
SUCCESS_LABELS: tuple[str, ...] = ('reference', 'known-active-2', 'known-voided-1', 'control-end')


def load_collection() -> tuple[dict[str, object], dict[str, object]]:
    path = DIRECTORY / "placement_option_boxes-manifest.json"
    assert path.is_file() and not path.is_symlink()
    manifest = load_json_bytes(path.read_bytes())
    assert manifest["format"] == "api-fixtures-v1" and manifest["source"] == "local_raw"
    assert manifest["endpoint"] == 'fba.PlacementOptionBoxes'
    assert re.fullmatch(r"[0-9a-f]{64}", manifest["source_sha256"])
    assert type(manifest["planned_requests"]) is int and manifest["planned_requests"] == len(SUCCESS_LABELS) + len(DIAGNOSTIC_LABELS)
    assert [record["label"] for record in manifest["samples"]] == list(SUCCESS_LABELS)
    raws = {}
    for record in manifest["samples"]:
        assert record["fixture"] == f"placement_option_boxes-{record['label']}.json"
        assert re.fullmatch(r"[0-9a-f]{64}", record["sha256"])
        fixture_path = DIRECTORY / record["fixture"]
        assert fixture_path.is_file() and not fixture_path.is_symlink()
        payload = fixture_path.read_bytes()
        assert hashlib.sha256(payload).hexdigest() == record["sha256"]
        fixture = load_json_bytes(payload)
        assert set(fixture) == {"source", "endpoint", "response"}
        assert fixture["source"] == "local_raw" and fixture["endpoint"] == 'fba.PlacementOptionBoxes'
        assert record["scenario"] == ("null-boxes" if record["label"] in {"known-active-2", "known-voided-1"} else None)
        assert record["scenario"] in (None, "null-boxes") and record["next_token_from"] is None
        assert type(record["http_status"]) is int and record["http_status"] == 200
        assert fixture["response"]["data"]["inboundPlanId"] == record["request"]["inboundPlanId"]
        raws[record["label"]] = fixture["response"]
    return manifest, raws


def test_real_collection_keeps_public_requests_three_plan_bindings_and_complete_repeat() -> None:
    manifest, raws = load_collection()
    bodies = checked_request_bindings(manifest, raws, "ecd472b83e7a318a726d474402587a6e42a9077a54ba7cdbfe876cf58fe8cf10")
    checks, coverage = evaluate_public(raws, bodies, manifest["targets"], manifest["diagnostics"])
    check_public_relationships(manifest, checks, coverage)
    before = deepcopy((manifest, raws))
    assert (manifest, raws) == before
    assert manifest["not_run"] == NOT_RUN
    assert manifest["relationships"] == RELATIONSHIPS
    assert len({target["inbound_plan_id"] for target in manifest["targets"]}) == 3
    for target in manifest["targets"]:
        assert target["inbound_plan_id"] == raws[target["label"]]["data"]["inboundPlanId"]
    assert raws["reference"]["data"] == raws["control-end"]["data"]
    assert manifest["coverage"]["source_plan_statuses"] == sorted({target["status"] for target in manifest["targets"]})


@pytest.mark.parametrize("label", SUCCESS_LABELS)
def test_every_real_nested_record_retains_mappings_conversions_separate_quantities_and_units(label: str) -> None:
    manifest, raws = load_collection()
    raw = raws[label]
    before = deepcopy(raw)
    record = next(record for record in manifest["samples"] if record["label"] == label)
    parsed = validate_placement_option_boxes_response(raw, scenario=record["scenario"])
    assert raw == before and type(parsed) is schema.PlacementOptionBoxes
    assert type(parsed.response_count) is type(parsed.total_count) is int
    assert parsed.response_count == parsed.total_count == len(raw["data"]["placementOptionList"])
    for original_option, option in zip(raw["data"]["placementOptionList"], parsed.data, strict=True):
        assert set(original_option) == {"placementOptionId", "placementStatus", "shipmentInformationList"}
        assert option.placement_option_id == original_option["placementOptionId"]
        assert option.placement_status == original_option["placementStatus"]
        for original_ship, shipment in zip(original_option["shipmentInformationList"], option.shipments, strict=True):
            assert type(shipment) is schema.PlacementOptionShipmentBoxes
            assert shipment.shipment_id == original_ship["shipmentId"]
            assert type(shipment.weight) is type(shipment.volume) is float
            for key in ("weight", "volume"):
                value = original_ship[key]
                expected = 0.0 if value is None or value == "" else float(value)
                assert getattr(shipment, key) == expected
            assert shipment.weight_unit == (original_ship["weightUnit"] or "")
            assert shipment.volume_unit == (original_ship["volumeUnit"] or "")
            for original_box, box in zip(original_ship["shipmentPackingList"] or [], shipment.boxes, strict=True):
                assert type(box) is schema.PlacementOptionShipmentBox
                assert type(box.box_qty) is int and box.box_qty == TypeAdapter(int).validate_python(original_box["total"])
                assert box.box_name == original_box["boxName"]
                assert box.weight_unit == original_box["weightUnit"]
                assert box.dimension_unit == original_box["lengthUnit"]
                for key in ("weight", "length", "width", "height"):
                    assert type(getattr(box, key)) is float and getattr(box, key) == float(original_box[key])
                for original_item, item in zip(original_box["productList"], box.items, strict=True):
                    assert type(item) is schema.PlacementOptionShipmentBoxItem
                    assert type(item.item_qty) is int and item.item_qty == TypeAdapter(int).validate_python(original_item["quantityInBox"])
                    for key, public in PRODUCT_TEXT_FIELDS.items():
                        value = original_item[key]
                        assert getattr(item, public) == ("" if value is None else value)
                        assert type(getattr(item, public)) is str


def test_coverage_recomputes_item_rows_item_quantities_and_box_totals_independently() -> None:
    manifest, raws = load_collection()
    options = [option for target in manifest["targets"] for option in raws[target["label"]]["data"]["placementOptionList"]]
    shipments = [shipment for option in options for shipment in option["shipmentInformationList"]]
    actual_boxes = [box for shipment in shipments for box in shipment["shipmentPackingList"] or []]
    products = [item for box in actual_boxes for item in box["productList"]]
    coverage = manifest["coverage"]
    assert coverage["product_rows"] == len(products)
    assert coverage["product_quantity_sum"] == sum(item["quantityInBox"] for item in products)
    assert coverage["box_total_sum"] == sum(box["total"] for box in actual_boxes)
    assert coverage["volume_units"] == sorted({shipment["volumeUnit"] for shipment in shipments if shipment["volumeUnit"] is not None})
    assert coverage["weight_units"] == sorted({box["weightUnit"] for box in actual_boxes})
    assert coverage["placement_statuses"] == sorted({option["placementStatus"] for option in options})


@pytest.mark.parametrize("label", SUCCESS_LABELS)
def test_observed_null_box_scenarios_preserve_full_wire_nulls_and_existing_model_conversions(label: str) -> None:
    manifest, raws = load_collection()
    raw = raws[label]
    record = next(record for record in manifest["samples"] if record["label"] == label)
    before = deepcopy(raw)
    model = validate_placement_option_boxes_response(raw, scenario=record["scenario"])
    null_shipments = [
        (original, shipment)
        for wire_option, option in zip(raw["data"]["placementOptionList"], model.data, strict=True)
        for original, shipment in zip(wire_option["shipmentInformationList"], option.shipments, strict=True)
        if original["shipmentPackingList"] is None
    ]
    assert (record["scenario"] == "null-boxes") == bool(null_shipments)
    for original, shipment in null_shipments:
        assert all(original[key] is None for key in ("shipmentPackingList", "weight", "weightUnit", "volume", "volumeUnit"))
        assert shipment.boxes == []
        assert type(shipment.weight) is type(shipment.volume) is float
        assert shipment.weight == shipment.volume == 0.0
        assert shipment.weight_unit == shipment.volume_unit == ""
        for mode in ("python", "json"):
            dumped = shipment.model_dump(mode=mode)
            assert dumped["boxes"] == [] and dumped["weight"] == dumped["volume"] == 0.0
            assert dumped["weight_unit"] == dumped["volume_unit"] == ""
    assert raw == before


def test_private_diagnostics_are_summarized_without_publishing_error_responses() -> None:
    manifest, _ = load_collection()
    assert [record["label"] for record in manifest["diagnostics"]] == list(DIAGNOSTIC_LABELS)
    for record in manifest["diagnostics"]:
        assert set(record) == {"label", "code", "data_is_null", "errors_is_null"}
        assert record["code"] == -1
        assert record["data_is_null"] is True and record["errors_is_null"] is True
        assert not (DIRECTORY / f"placement_option_boxes-{record['label']}.json").exists()
