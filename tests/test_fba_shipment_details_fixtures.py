"""Eight complete redacted real successes; refusal evidence remains private raw."""

from __future__ import annotations

from support.collections import checked_request_bindings, check_public_relationships
from support.collections.fba_shipment_details import evaluate as evaluate_public

from copy import deepcopy
import json
from pathlib import Path
import re

import pytest
from pydantic import TypeAdapter

from lingxingapi.fba import schema
from fba_shipment_details_contract import validate_shipment_details_response
from shipment_details_helpers import (
    DIAGNOSTIC_LABELS, DIAGNOSTIC_MESSAGE, FIXTURE_DIRECTORY, SUCCESS_LABELS,
    load_published_collection,
)

DIAGNOSTIC_LABELS: tuple[str, ...] = ('mixed-consistent-a', 'mixed-conflict-b-a', 'mixed-conflict-a-b')
NOT_RUN: list[str] = ['new-business-requests',
 'multiple-requested-shipments',
 'nonempty-tracking-number-list',
 'nonempty-shipper-contact',
 'other-accounts-and-statuses']
RELATIONSHIPS: dict[str, object] = {'reference': 'known-sta-shipment',
 'complete_repeats': ['repeat-original-1',
                      'repeat-original-2',
                      'repeat-original-3',
                      'repeat-original-4',
                      'repeat-original-5'],
 'confirmation_lookup': 'confirmation-a',
 'different_shipment': 'original-b-control'}



def test_complete_published_collection_keeps_all_eight_successes_and_fixed_relationships() -> None:
    manifest, raws = load_published_collection()
    bodies = checked_request_bindings(manifest, raws, "236737ec50ceaea1f705d155fd5ad1a0dbccf372ad41cf890edb65092627d1ba")
    checks, coverage = evaluate_public(raws, bodies, manifest["targets"], manifest["diagnostics"])
    check_public_relationships(manifest, checks, coverage)
    before = deepcopy((manifest, raws))
    for label, raw in raws.items():
        target = manifest["targets"][int(label == "original-b-control")]
        assert raw["data"]["inboundPlanId"] == target["inbound_plan_id"]
        rows = raw["data"]["shipmentList"]
        assert [row["shipmentId"] for row in rows] == target["shipment_ids"]
        assert all(row["sid"] == target["sid"] and row["shipmentConfirmationId"] == target["shipment_confirmation_id"] for row in rows)
    assert (manifest, raws) == before
    assert tuple(raws) == SUCCESS_LABELS
    assert re.fullmatch(r"[0-9a-f]{64}", manifest["source_sha256"])
    assert manifest["planned_requests"] == manifest["imported_read_count"] == 0
    assert manifest["source_business_attempts"] == 11
    reference = raws["known-sta-shipment"]["data"]
    assert all(raws[label]["data"] == reference for label in SUCCESS_LABELS[:-1])
    assert raws["original-b-control"]["data"] != reference
    assert manifest["relationships"] == RELATIONSHIPS
    assert all(result["status"] == "proved" for result in manifest["checks"].values())


@pytest.mark.parametrize("label", SUCCESS_LABELS)
def test_each_real_response_keeps_wrapper_every_record_all_fields_types_values_and_dumps(label: str) -> None:
    manifest, raws = load_published_collection()
    raw = raws[label]
    before = deepcopy(raw)
    parsed = validate_shipment_details_response(raw)
    assert raw == before and type(parsed) is schema.ShipmentDetails
    assert set(raw["data"]) == {"inboundPlanId", "shipmentList"}
    assert type(raw["data"]["inboundPlanId"]) is str
    assert parsed.response_count == parsed.total_count == len(raw["data"]["shipmentList"]) == 1
    assert type(parsed.response_count) is type(parsed.total_count) is int
    assert type(raw["code"]) is int and raw["code"] == parsed.code == 0
    assert raw["message"] == parsed.message
    assert raw["errorDetails"] is None and parsed.errors == []
    assert raw["request_id"] == raw["requestId"] == parsed.request_id
    assert raw["response_time"] == raw["responseTime"] == parsed.response_time
    expected_quantity = 200 if label == "original-b-control" else 800
    for wire, row in zip(raw["data"]["shipmentList"], parsed.data, strict=True):
        assert type(row) is schema.ShipmentDetail
        assert wire["itemCount"] == row.item_count == 1
        assert type(wire["itemCount"]) is type(row.item_count) is int
        assert len(wire["itemList"]) == len(row.items) == 1
        assert sum(item["quantity"] for item in wire["itemList"]) == expected_quantity
        assert sum(item.item_qty for item in row.items) == expected_quantity
        assert wire["trackingNumberList"] == row.tracking_numbers == []
        assert wire["shipperContact"] == {"shipperName": None, "email": None, "phoneNumber": None}
        assert row.shipper_contact.model_dump() == {"shipper_name": "", "shipper_email": "", "shipper_phone": ""}
        assert row.shipment_status == ("READY_TO_SHIP" if label == "original-b-control" else "SHIPPED")
        for item, product in zip(wire["itemList"], row.items, strict=True):
            assert type(product) is schema.StaPlanItem
            for name, field in schema.StaPlanItem.model_fields.items():
                key = field.validation_alias or name
                expected = TypeAdapter(field.rebuild_annotation()).validate_python(item[key])
                assert type(getattr(product, name)) is type(expected)
                assert getattr(product, name) == expected
    for by_alias in (False, True):
        python_dump = parsed.model_dump(mode="python", by_alias=by_alias)
        json_dump = parsed.model_dump(mode="json", by_alias=by_alias)
        assert python_dump == json_dump == json.loads(parsed.model_dump_json(by_alias=by_alias))
        assert "inboundPlanId" not in json_dump and "shipmentList" not in json_dump
        assert len(json_dump["data"]) == 1
        assert type(json_dump["data"][0]["item_count"]) is int
        assert json_dump["data"][0]["items"][0]["item_qty"] == expected_quantity


def test_observed_coverage_is_recomputed_without_claiming_nonempty_tracking_or_contact_sources() -> None:
    manifest, raws = load_published_collection()
    bodies = {record["label"]: record["request"] for record in manifest["samples"]}
    rows = [row for raw in raws.values() for row in raw["data"]["shipmentList"]]
    coverage = {
        "successful_responses": len(raws), "rejected_responses": len(manifest["diagnostics"]),
        "shipment_rows": len(rows), "item_rows": sum(len(row["itemList"]) for row in rows),
        "item_count_values": [row["itemCount"] for row in rows],
        "item_count_sum": sum(row["itemCount"] for row in rows),
        "item_quantity_sum": sum(item["quantity"] for row in rows for item in row["itemList"]),
        "tracking_rows": sum(len(row["trackingNumberList"]) for row in rows),
        "statuses": sorted({row["status"] for row in rows}),
        "nonempty_contact_leaves": sum(value not in (None, "") for row in rows for value in row["shipperContact"].values()),
    }
    assert coverage == manifest["coverage"]
    assert coverage["successful_responses"] == 8 and coverage["rejected_responses"] == 3
    assert coverage["shipment_rows"] == coverage["item_rows"] == 8
    assert coverage["tracking_rows"] == coverage["nonempty_contact_leaves"] == 0
    assert coverage["statuses"] == ["READY_TO_SHIP", "SHIPPED"]
    rows = [row for raw in raws.values() for row in raw["data"]["shipmentList"]]
    assert sum(row["itemCount"] for row in rows) == 8
    assert sum(len(row["itemList"]) for row in rows) == 8
    assert sum(item["quantity"] for row in rows for item in row["itemList"]) == 5800
    assert manifest["not_run"] == NOT_RUN
    assert {"nonempty-tracking-number-list", "nonempty-shipper-contact"} <= set(manifest["not_run"])


def test_exact_three_refusals_only_have_diagnostic_summaries_and_no_success_fixture() -> None:
    manifest, raws = load_published_collection()
    assert [row["label"] for row in manifest["diagnostics"]] == list(DIAGNOSTIC_LABELS)
    for row in manifest["diagnostics"]:
        assert set(row) == {"label", "code", "message", "data_is_null", "errors_is_null"}
        assert type(row["code"]) is int and row["code"] == -1
        assert row["message"] == DIAGNOSTIC_MESSAGE
        assert row["data_is_null"] is row["errors_is_null"] is True
        assert row["label"] not in raws
        assert not (FIXTURE_DIRECTORY / f"shipment_details-{row['label']}.json").exists()
