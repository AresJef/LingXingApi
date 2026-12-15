"""Actual redacted detail objects and rejection summaries have independent fixture checks."""

from __future__ import annotations

from support.collections import checked_request_bindings, check_public_relationships
from support.collections.fba_sta_plan_detail import evaluate as evaluate_public

from copy import deepcopy
import hashlib
from pathlib import Path
import re

import pytest

from fba_sta_plan_detail_contract import validate_sta_plan_detail_response
from response_contract import load_json_bytes

DIAGNOSTIC_LABELS: tuple[str, ...] = ('mismatched-sid', 'sid-zero', 'unknown-plan', 'malformed-plan')

DIRECTORY = Path(__file__).parent/"fixtures/fba/sta"
SUCCESS_LABELS: tuple[str, ...] = ('known-01-active',
 'known-02-active',
 'known-03-voided',
 'known-04-shipped',
 'known-05-shipped',
 'known-06-active',
 'known-07-shipped',
 'known-08-active',
 'control-end')


def load_collection() -> tuple[dict[str, object], dict[str, object]]:
    manifest = load_json_bytes((DIRECTORY/"sta_plan_detail-manifest.json").read_bytes())
    assert manifest["format"] == "api-fixtures-v1" and manifest["source"] == "local_raw"
    assert re.fullmatch(r"[0-9a-f]{64}", manifest["source_sha256"])
    assert len(manifest["samples"]) == 9 and manifest["planned_requests"] == 13
    raws = {}
    for record in manifest["samples"]:
        assert record["fixture"] == "sta_plan_detail-"+record["label"]+".json"
        path = DIRECTORY/record["fixture"]
        assert path.is_file() and not path.is_symlink()
        payload = path.read_bytes()
        assert hashlib.sha256(payload).hexdigest() == record["sha256"]
        fixture = load_json_bytes(payload)
        assert set(fixture) == {"source", "endpoint", "response"}
        assert fixture["source"] == "local_raw" and fixture["endpoint"] == 'fba.StaPlanDetail'
        raws[record["label"]] = fixture["response"]
    return manifest, raws


def test_actual_detail_collection_keeps_fixed_identity_and_complete_repeat_relationships() -> None:
    manifest, raws = load_collection()
    bodies = checked_request_bindings(manifest, raws, "4e7cfe468dce84f346e647f66ffc83aadeb9e5a3aca095bf8c619ebd961f3169")
    checks, coverage = evaluate_public(raws, bodies, manifest["targets"], manifest["diagnostics"])
    check_public_relationships(manifest, checks, coverage)
    before = deepcopy((manifest, raws))
    assert raws["known-01-active"]["data"] == raws["control-end"]["data"]
    for sample in manifest["samples"]:
        assert raws[sample["label"]]["data"]["inboundPlanId"] == sample["request"]["inboundPlanId"]
    assert (manifest, raws) == before
    assert manifest["coverage"]["states"] == ["ACTIVE", "SHIPPED", "VOIDED"]
    assert manifest["coverage"]["position_types"] == ["1", "2"]
    assert manifest["not_run"] == ["ERRORED-nonempty"]


@pytest.mark.parametrize("label", SUCCESS_LABELS)
def test_each_real_detail_uses_the_complete_existing_schema_and_keeps_raw_types(label: str) -> None:
    _, raws = load_collection()
    raw = raws[label]
    before = deepcopy(raw)
    model = validate_sta_plan_detail_response(raw)
    assert raw == before
    assert model.response_count == model.total_count == 1
    assert model.data.inbound_plan_id == raw["data"]["inboundPlanId"]
    assert type(model.data.position_type) is str


def test_rejected_parameter_probes_remain_diagnostics_and_cannot_be_success_fixtures() -> None:
    manifest, _ = load_collection()
    assert [row["label"] for row in manifest["diagnostics"]] == list(DIAGNOSTIC_LABELS)
    assert all(type(row["code"]) is int and row["code"] == -1 and row["data_is_null"] for row in manifest["diagnostics"])
    assert all(not (DIRECTORY/("sta_plan_detail-"+label+".json")).exists() for label in DIAGNOSTIC_LABELS)
