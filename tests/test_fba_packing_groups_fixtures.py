"""Actual redacted detail objects and rejection summaries have independent fixture checks."""

from __future__ import annotations

from support.collections import checked_request_bindings, check_public_relationships
from support.collections.fba_packing_groups import evaluate as evaluate_public

from copy import deepcopy
import hashlib
from pathlib import Path
import re

import pytest

from fba_packing_groups_contract import validate_packing_groups_response
from response_contract import load_json_bytes

DIAGNOSTIC_LABELS: tuple[str, ...] = ('mismatched-sid', 'sid-zero', 'unknown-plan', 'malformed-plan')
NOT_RUN: list[str] = ['multiple-packing-groups', 'multiple-group-items', 'nonempty-expiration']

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
    manifest = load_json_bytes((DIRECTORY/"packing_groups-manifest.json").read_bytes())
    assert manifest["format"] == "api-fixtures-v1" and manifest["source"] == "local_raw"
    assert re.fullmatch(r"[0-9a-f]{64}", manifest["source_sha256"])
    assert len(manifest["samples"]) == 10 and manifest["planned_requests"] == 13
    assert re.fullmatch(r"[0-9a-f]{64}", manifest["fba_supplemental_source_sha256"])
    raws = {}
    for record in manifest["samples"]:
        assert record["fixture"] == "packing_groups-"+record["label"]+".json"
        path = DIRECTORY/record["fixture"]
        assert path.is_file() and not path.is_symlink()
        payload = path.read_bytes()
        assert hashlib.sha256(payload).hexdigest() == record["sha256"]
        fixture = load_json_bytes(payload)
        assert set(fixture) == {"source", "endpoint", "response"}
        assert fixture["source"] == "local_raw" and fixture["endpoint"] == 'fba.PackingGroups'
        raws[record["label"]] = fixture["response"]
    return manifest, raws


def test_actual_detail_collection_keeps_fixed_identity_and_complete_repeat_relationships() -> None:
    manifest, raws = load_collection()
    bodies = checked_request_bindings(manifest, raws, "9f2a60258ed3aa59d36168ba2064fdd6337d1689ea0350261061d8714bf45d3b")
    checks, coverage = evaluate_public(raws, bodies, manifest["targets"], manifest["diagnostics"])
    check_public_relationships(manifest, checks, coverage)
    before = deepcopy((manifest, raws))
    assert raws["known-01-active"]["data"] == raws["control-end"]["data"]
    for sample in manifest["samples"]:
        assert raws[sample["label"]]["data"]["inboundPlanId"] == sample["request"]["inboundPlanId"]
    assert (manifest, raws) == before
    assert manifest["coverage"]["empty_groups"] and manifest["coverage"]["nonempty_groups"]
    assert manifest["not_run"] == NOT_RUN


@pytest.mark.parametrize("label", SUCCESS_LABELS)
def test_each_real_detail_uses_the_complete_existing_schema_and_keeps_raw_types(label: str) -> None:
    _, raws = load_collection()
    raw = raws[label]
    before = deepcopy(raw)
    model = validate_packing_groups_response(raw, scenario="empty-packing-groups")
    assert raw == before
    assert model.response_count == model.total_count == 0
    assert model.data == raw["data"]["packingGroupList"] == []


def test_rejected_parameter_probes_remain_diagnostics_and_cannot_be_success_fixtures() -> None:
    manifest, _ = load_collection()
    assert [row["label"] for row in manifest["diagnostics"]] == list(DIAGNOSTIC_LABELS)
    assert all(type(row["code"]) is int and row["code"] == 0 and row["empty_groups"] for row in manifest["diagnostics"])
    assert all(not (DIRECTORY/("packing_groups-"+label+".json")).exists() for label in DIAGNOSTIC_LABELS)


def test_actual_nonempty_group_keeps_all_twelve_fields_and_real_quantity() -> None:
    manifest, raws = load_collection()
    raw = raws['coverage-nonempty-group']
    before = deepcopy(raw)
    model = validate_packing_groups_response(raw)
    assert raw == before
    assert model.response_count == model.total_count == 1
    assert len(model.data[0].items) == 1 and model.data[0].items[0].item_qty == 44
    item = raw['data']['packingGroupList'][0]['packingGroupItemList'][0]
    assert len(item) == 12 and item['expiration'] is None
    assert model.data[0].items[0].expiration_date == ''
    record = next(r for r in manifest['samples'] if r['label'] == 'coverage-nonempty-group')
    assert record['scenario'] is None
    assert record['request']['sid'] == manifest['targets'][0]['sid']
    assert record['request']['inboundPlanId'] == raw['data']['inboundPlanId']
