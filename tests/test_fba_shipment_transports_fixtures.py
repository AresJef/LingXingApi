"""The single complete published real response; no private source dependency."""

from __future__ import annotations

from support.collections import checked_request_bindings, check_public_relationships
from support.collections.fba_shipment_transports import collection_evidence as evaluate_public

from copy import deepcopy
import json
from pathlib import Path
import re
from typing import get_type_hints

from pydantic import TypeAdapter

from lingxingapi.fba import schema
from fba_shipment_transports_contract import validate_shipment_transports_response
from shipment_transports_helpers import FIELD_PAIRS, SUCCESS_LABELS, load_published_collection



def test_complete_public_collection_is_self_contained_and_has_no_new_business_attempts() -> None:
    manifest, raws = load_published_collection()
    bodies = checked_request_bindings(manifest, raws, "7d091ce5f63215aa6e48eae82483eadcd153a5f900deb75d3faf298f1f1bd481")
    checks, coverage = evaluate_public(next(iter(raws.values())), manifest["targets"][0])
    check_public_relationships(manifest, checks, coverage)
    before = deepcopy((manifest, raws))
    assert (manifest, raws) == before and tuple(raws) == SUCCESS_LABELS
    assert re.fullmatch(r"[0-9a-f]{64}", manifest["source_sha256"])
    assert manifest["planned_requests"] == manifest["imported_read_count"] == 0
    assert manifest["source_business_attempts"] == 1
    assert manifest["relationships"] == {} and manifest["diagnostics"] == []
    assert manifest["checks"] == {"known-sta-shipment": {"status": "proved"}}
    target, = manifest["targets"]
    sample, = manifest["samples"]
    raw = raws[SUCCESS_LABELS[0]]
    assert target["label"] == sample["label"] == SUCCESS_LABELS[0]
    assert sample["request"] == {
        "sid": target["sid"], "inboundPlanId": target["inbound_plan_id"],
        "shipmentId": target["shipment_id"],
    }
    assert type(target["sid"]) is int
    assert raw["data"]["inboundPlanId"] == sample["request"]["inboundPlanId"]
    assert raw["data"]["shipmentId"] == sample["request"]["shipmentId"]
    assert sample["http_status"] == 200 and sample["scenario"] is None
    assert sample["next_token_from"] is None


def test_full_real_response_preserves_wrapper_all_fields_exact_types_values_and_four_dumps() -> None:
    _, raws = load_published_collection()
    raw = raws[SUCCESS_LABELS[0]]
    before = deepcopy(raw)
    parsed = validate_shipment_transports_response(raw)
    assert raw == before and type(parsed) is schema.ShipmentTransports
    assert set(raw["data"]) == {"inboundPlanId", "shipmentId", "transportVOList"}
    assert type(raw["data"]["inboundPlanId"]) is type(raw["data"]["shipmentId"]) is str
    rows = raw["data"]["transportVOList"]
    assert type(parsed.response_count) is type(parsed.total_count) is int
    assert parsed.response_count == parsed.total_count == len(rows) == len(parsed.data) == 1
    assert type(raw["code"]) is int and raw["code"] == parsed.code == 0
    assert raw["message"] == parsed.message
    assert raw["errorDetails"] is None and parsed.errors == []
    assert raw["request_id"] == raw["requestId"] == parsed.request_id
    assert raw["response_time"] == raw["responseTime"] == parsed.response_time
    expected_rows = []
    hints = get_type_hints(schema.ShipmentTransport)
    for wire, row in zip(rows, parsed.data, strict=True):
        assert type(row) is schema.ShipmentTransport
        assert set(wire) == {name for _, name in FIELD_PAIRS}
        expected = {}
        for public, key in FIELD_PAIRS:
            value = TypeAdapter(hints[public]).validate_python(deepcopy(wire[key]))
            assert type(wire[key]) is type(value) is type(getattr(row, public)) is str
            assert getattr(row, public) == value
            expected[public] = value
        expected_rows.append(expected)
    expected_output = {
        "code": 0, "message": raw["message"], "errors": [],
        "request_id": raw["requestId"], "response_time": raw["responseTime"],
        "response_count": len(rows), "total_count": len(rows), "data": expected_rows,
    }
    for by_alias in (False, True):
        for mode in ("python", "json"):
            output = parsed.model_dump(mode=mode, by_alias=by_alias)
            assert output == expected_output
            assert len(output["data"]) == len(rows)
            for row in output["data"]:
                assert set(row) == {public for public, _ in FIELD_PAIRS}
                assert all(type(value) is str for value in row.values())
        assert json.loads(parsed.model_dump_json(by_alias=by_alias)) == expected_output


def test_real_coverage_keeps_only_the_observed_nonempty_alias_and_transport_option() -> None:
    manifest, raws = load_published_collection()
    raw = raws[SUCCESS_LABELS[0]]
    row, = raw["data"]["transportVOList"]
    assert row["alphaName"] == row["alphaCode"] == "Other"
    assert row["alphaAliasName"] == "其他" and type(row["alphaAliasName"]) is str
    assert row["shippingMode"] == "GROUND_SMALL_PARCEL"
    assert row["shippingSolution"] == "USE_YOUR_OWN_CARRIER"
    assert manifest["coverage"] == {
        "successful_responses": len(raws),
        "transport_option_rows": sum(len(value["data"]["transportVOList"]) for value in raws.values()),
    } == {"successful_responses": 1, "transport_option_rows": 1}
    assert manifest["not_run"] == [
        "new-business-requests", "other-accounts-and-shipments", "other-carriers-and-shipping-modes",
    ]
