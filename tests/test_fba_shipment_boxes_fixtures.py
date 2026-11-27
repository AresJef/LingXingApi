"""Two complete redacted real successes; exact refusal evidence stays private."""

from __future__ import annotations

from support.collections import checked_request_bindings, check_public_relationships
from support.collections.fba_shipment_boxes import evaluate as evaluate_public

from copy import deepcopy
import json
from pathlib import Path
import re

import pytest
from pydantic import BaseModel, TypeAdapter

from lingxingapi.fba import schema
from fba_shipment_boxes_contract import validate_shipment_boxes_response
from shipment_boxes_helpers import (
    DIAGNOSTIC_LABELS, DIAGNOSTIC_MESSAGE, FIXTURE_DIRECTORY, SUCCESS_LABELS,
    load_published_collection,
)

DIAGNOSTIC_LABELS: tuple[str, ...] = ('mixed-same-shipment',)
NOT_RUN: list[str] = ['new-business-requests',
 'multiple-requested-shipments',
 'nonempty-pallet-list',
 'other-accounts-and-statuses']
RELATIONSHIPS: dict[str, object] = {'reference': 'known-sta-shipment', 'confirmation_lookup': 'confirmation-only'}



def assert_values(expected: object, actual: object) -> None:
    """Check all selected model fields, exact scalar types and ordered list values."""
    assert type(actual) is type(expected)
    if isinstance(expected, BaseModel):
        for name in type(expected).model_fields:
            assert_values(getattr(expected, name), getattr(actual, name))
    elif type(expected) is list:
        assert len(actual) == len(expected)
        for before, after in zip(expected, actual, strict=True):
            assert_values(before, after)
    else:
        assert actual == expected


def assert_wire_model(wire: object, parsed: object) -> None:
    aliases = {field.validation_alias or name: (name, field.annotation)
               for name, field in type(parsed).model_fields.items()}
    assert set(wire) == set(aliases)
    for key, (name, annotation) in aliases.items():
        expected = TypeAdapter(annotation).validate_python(deepcopy(wire[key]))
        assert_values(expected, getattr(parsed, name))


def test_complete_collection_preserves_both_successes_and_full_confirmation_lookup_equality() -> None:
    manifest, raws = load_published_collection()
    bodies = checked_request_bindings(manifest, raws, "c929fab48ee56dc65ce7fc07d61a0c2447deaaa7c66e651433f71dde25a5e5ec")
    checks, coverage = evaluate_public(raws, manifest["targets"], manifest["diagnostics"])
    check_public_relationships(manifest, checks, coverage)
    before = deepcopy((manifest, raws))
    target, = manifest["targets"]
    for raw in raws.values():
        assert raw["data"]["inboundPlanId"] == target["inbound_plan_id"]
        assert [row["shipmentId"] for row in raw["data"]["shipmentList"]] == target["shipment_ids"]
    assert (manifest, raws) == before and tuple(raws) == SUCCESS_LABELS
    assert re.fullmatch(r"[0-9a-f]{64}", manifest["source_sha256"])
    assert manifest["planned_requests"] == manifest["imported_read_count"] == 0
    assert manifest["source_business_attempts"] == 3
    assert raws["known-sta-shipment"]["data"] == raws["confirmation-only"]["data"]
    assert manifest["relationships"] == RELATIONSHIPS
    assert all(result["status"] == "proved" for result in manifest["checks"].values())
    records = {record["label"]: record for record in manifest["samples"]}
    target, = manifest["targets"]
    assert records["known-sta-shipment"]["request"] == {
        "sid": target["sid"], "inboundPlanId": target["inbound_plan_id"],
        "shipmentIdList": target["shipment_ids"],
    }
    assert records["confirmation-only"]["request"] == {
        "sid": target["sid"], "shipmentConfirmationId": target["shipment_confirmation_id"],
    }


@pytest.mark.parametrize("label", SUCCESS_LABELS)
def test_each_complete_real_response_keeps_wrapper_all_records_fields_types_values_and_dumps(label: str) -> None:
    _, raws = load_published_collection()
    raw = raws[label]
    before = deepcopy(raw)
    parsed = validate_shipment_boxes_response(raw)
    assert raw == before and type(parsed) is schema.ShipmentBoxes
    assert set(raw["data"]) == {"inboundPlanId", "shipmentList"}
    assert type(raw["data"]["inboundPlanId"]) is str
    assert parsed.response_count == parsed.total_count == len(raw["data"]["shipmentList"]) == 1
    assert type(parsed.response_count) is type(parsed.total_count) is int
    assert type(raw["code"]) is int and raw["code"] == parsed.code == 0
    assert raw["message"] == parsed.message
    assert raw["errorDetails"] is None and parsed.errors == []
    assert raw["request_id"] == raw["requestId"] == parsed.request_id
    assert raw["response_time"] == raw["responseTime"] == parsed.response_time
    for wire, shipment in zip(raw["data"]["shipmentList"], parsed.data, strict=True):
        assert type(shipment) is schema.ShipmentPackings
        assert_wire_model(wire, shipment)
        assert wire["palletList"] == shipment.pallets == []
        assert len(wire["shipmentPackingList"]) == len(shipment.boxes) == 8
        for index, (box_wire, box) in enumerate(zip(wire["shipmentPackingList"], shipment.boxes, strict=True), 1):
            assert type(box) is schema.ShipmentBox
            assert_wire_model(box_wire, box)
            assert type(box_wire["localBoxId"]) is str and box_wire["localBoxId"] == str(index)
            assert type(box.box_seq) is int and box.box_seq == index
            assert type(box_wire["total"]) is type(box.box_item_qty) is int
            assert box_wire["total"] == box.box_item_qty == 100
            assert len(box_wire["productList"]) == len(box.items) == 1
            for item_wire, item in zip(box_wire["productList"], box.items, strict=True):
                assert type(item) is schema.ShipmentBoxItem
                assert_wire_model(item_wire, item)
                assert type(item_wire["quantityInBox"]) is type(item.item_qty) is int
                assert item_wire["quantityInBox"] == item.item_qty == 100
        assert sum(box.box_item_qty for box in shipment.boxes) == 800
        assert sum(item.item_qty for box in shipment.boxes for item in box.items) == 800
    for by_alias in (False, True):
        python_dump = parsed.model_dump(mode="python", by_alias=by_alias)
        json_dump = parsed.model_dump(mode="json", by_alias=by_alias)
        assert python_dump == json_dump == json.loads(parsed.model_dump_json(by_alias=by_alias))
        assert set(json_dump) == {"code", "message", "errors", "request_id", "response_time", "response_count", "total_count", "data"}
        assert len(json_dump["data"]) == 1
        assert set(json_dump["data"][0]) == {"shipment_id", "boxes", "pallets"}
        assert len(json_dump["data"][0]["boxes"]) == 8
        assert json_dump["data"][0]["pallets"] == []
        assert all(type(box["box_seq"]) is int for box in json_dump["data"][0]["boxes"])


def test_coverage_recomputes_all_counts_and_keeps_the_precise_empty_pallet_boundary() -> None:
    manifest, raws = load_published_collection()
    shipments = [row for raw in raws.values() for row in raw["data"]["shipmentList"]]
    boxes = [box for row in shipments for box in row["shipmentPackingList"]]
    items = [item for box in boxes for item in box["productList"]]
    coverage = {
        "successful_responses": len(raws), "rejected_responses": len(manifest["diagnostics"]),
        "shipment_rows": len(shipments), "box_rows": len(boxes), "item_rows": len(items),
        "box_total_values": [box["total"] for box in boxes],
        "box_total_sum": sum(box["total"] for box in boxes),
        "item_quantity_sum": sum(item["quantityInBox"] for item in items),
        "pallet_rows": sum(len(row["palletList"]) for row in shipments),
    }
    assert coverage == manifest["coverage"]
    assert coverage == {
        "successful_responses": 2, "rejected_responses": 1, "shipment_rows": 2,
        "box_rows": 16, "item_rows": 16, "box_total_values": [100] * 16,
        "box_total_sum": 1600, "item_quantity_sum": 1600, "pallet_rows": 0,
    }
    assert manifest["not_run"] == NOT_RUN
    assert "nonempty-pallet-list" in manifest["not_run"]
    assert "multiple-requested-shipments" in manifest["not_run"]
    assert "other-accounts-and-statuses" in manifest["not_run"]


def test_exact_mixed_identifier_refusal_has_only_a_summary_and_no_public_response_fixture() -> None:
    manifest, raws = load_published_collection()
    assert [row["label"] for row in manifest["diagnostics"]] == list(DIAGNOSTIC_LABELS)
    diagnostic, = manifest["diagnostics"]
    assert set(diagnostic) == {"label", "code", "message", "data_is_null", "errors_is_null"}
    assert type(diagnostic["code"]) is int and diagnostic["code"] == -1
    assert diagnostic["message"] == DIAGNOSTIC_MESSAGE
    assert diagnostic["data_is_null"] is diagnostic["errors_is_null"] is True
    assert diagnostic["label"] not in raws
    assert not (FIXTURE_DIRECTORY / f"shipment_boxes-{diagnostic['label']}.json").exists()
