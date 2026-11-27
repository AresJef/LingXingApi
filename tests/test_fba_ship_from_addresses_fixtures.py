"""Full real fixtures keep the ignored wire field; synthetic boundaries live in contract tests."""
from __future__ import annotations

from lingxingapi.base.api import _JSONValue
import hashlib
import json
from pathlib import Path

from fba_ship_from_addresses_contract import validate_ship_from_addresses_response
from lingxingapi.fba.schema import ShipFromAddress

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "tests/fixtures/fba/sta/ship_from_addresses-manifest.json"
LABELS = ("unfiltered-first-page", "unfiltered-repeat-start", "observed-sid-first-page",
          "observed-alias-search", "observed-sender-search", "unfiltered-length-one", "unfiltered-repeat-end")


def collection() -> tuple[_JSONValue, dict[str, object]]:
    manifest = json.loads(MANIFEST.read_bytes())
    raws = {}
    for sample in manifest["samples"]:
        path = MANIFEST.parent / sample["fixture"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == sample["sha256"]
        raws[sample["label"]] = json.loads(path.read_bytes())["response"]
    assert tuple(raws) == LABELS
    return manifest, raws


def test_all_seven_complete_real_responses_keep_type_and_eighteen_fields() -> None:
    _, raws = collection()
    for raw in raws.values():
        parsed = validate_ship_from_addresses_response(raw)
        assert len(raw["data"]) == parsed.response_count == parsed.total_count == raw["total"] == 1
        assert len(raw["data"][0]) == 19 and len(ShipFromAddress.model_fields) == 18
        assert type(raw["data"][0]["type"]) is int and raw["data"][0]["type"] == 0
        assert raw["data"][0]["is_default"] == 0
        assert all(value is not None and value != "" for value in raw["data"][0].values())
        assert "address_type" not in parsed.model_dump()["data"][0]


def test_coverage_has_one_independent_address_and_private_empty_diagnostic() -> None:
    manifest, raws = collection()
    assert manifest["coverage"] == {"successful_responses": 7, "empty_diagnostic_responses": 1,
                                    "address_observations": 7, "independent_addresses": 1}
    assert manifest["source_business_attempts"] == 8
    assert manifest["planned_requests"] == manifest["imported_read_count"] == 0
    assert manifest["diagnostics"] == [{"label": "known-sid-first-page", "code": 0, "total": 0, "data_is_empty": True}]
    assert len({(r["data"][0]["sid"], r["data"][0]["id"]) for r in raws.values()}) == 1
    assert all(r["data"] == raws[LABELS[0]]["data"] for r in raws.values())
    assert manifest["not_run"] == ["new-business-requests", "other-independent-addresses", "real-null-or-missing-fields", "pagination-second-page"]


def test_redacted_request_targets_keep_identity_and_search_relationships() -> None:
    manifest, raws = collection()
    target, = manifest["targets"]
    sample = {s["label"]: s for s in manifest["samples"]}
    row, = raws[LABELS[0]]["data"]
    assert target["sid"] == row["sid"] == sample["observed-sid-first-page"]["request"]["sid"][0]
    assert target["address_id"] == row["id"]
    assert target["address_alias"] == row["alias_name"] == sample["observed-alias-search"]["request"]["search_value"]
    assert target["shipper_name"] == row["sender_name"] == sample["observed-sender-search"]["request"]["search_value"]
    assert all(s["request"].get("offset") == 0 for s in sample.values())
