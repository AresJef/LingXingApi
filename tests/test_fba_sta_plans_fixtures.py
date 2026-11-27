"""Real redacted StaPlans fixtures, exact wire contract and collection relationships."""
from __future__ import annotations

from support.collections import checked_request_bindings, check_public_relationships
from support.collections.fba_sta_plans import evaluate as evaluate_public, supplemental_checks

from copy import deepcopy
import hashlib
from pathlib import Path
import re

import pytest

from fba_sta_plans_contract import validate_sta_plans_response
from response_contract import load_json_bytes

FIXTURE_LABELS: tuple[str, ...] = ('reference-direct',
 'page-first',
 'page-second',
 'reference-end',
 'page-last',
 'page-beyond',
 'updated-reference',
 'sid-A',
 'sid-B',
 'sids-AB',
 'status-active',
 'status-voided',
 'status-shipped',
 'status-errored',
 'status-active-shipped',
 'shipment-id',
 'shipment-confirmation-id',
 'shipment-id-partial',
 'combined-positive',
 'combined-conflicting-sid',
 'created-same-day',
 'updated-same-day',
 'updated-local-day',
 'plan-name-none',
 'coverage-nonempty-pickup-a',
 'coverage-nonempty-pickup-b',
 'coverage-nonempty-expiration-a',
 'coverage-nonempty-expiration-b',
 'coverage-name-baseline',
 'coverage-name-full',
 'coverage-name-partial',
 'coverage-name-negative')
COVERAGE: dict[str, object] = {'name_positive': 'proved',
 'pick_up_id_nonempty': 'proved',
 'freight_bill_number_nonempty': 'proved',
 'expiration_nonempty': 'proved',
 'errored_nonempty': 'not_observed_2024-01-01_to_2026-10-18'}

DIRECTORY = Path(__file__).parent / "fixtures/fba/sta"


def load_collection() -> tuple[dict[str, object], dict[str, object]]:
    manifest = load_json_bytes((DIRECTORY / "sta_plans-manifest.json").read_bytes())
    assert manifest["format"] == "api-fixtures-v1" and manifest["source"] == "local_raw"
    assert manifest["endpoint"] == "fba.StaPlans" and len(manifest["samples"]) == 32
    assert re.fullmatch(r"[0-9a-f]{64}", manifest["source_sha256"])
    raws = {}
    for record in manifest["samples"]:
        path = DIRECTORY / record["fixture"]
        assert path.parent == DIRECTORY and not path.is_symlink() and path.is_file()
        data = path.read_bytes()
        assert hashlib.sha256(data).hexdigest() == record["sha256"]
        fixture = load_json_bytes(data)
        assert set(fixture) == {"source", "endpoint", "response"}
        assert fixture["source"] == "local_raw" and fixture["endpoint"] == "fba.StaPlans"
        raws[record["label"]] = fixture["response"]
    return manifest, raws


def test_real_fixed_matrix_and_supplements_keep_full_relationships() -> None:
    manifest, raws = load_collection()
    bodies = checked_request_bindings(manifest, raws, "1cffe635c50a30f45c3411fb78b10c8f2fca67406d6a009cf73f6416e48ace28")
    supplemental_checks(manifest, raws)
    check_public_relationships(manifest, evaluate_public(raws, bodies), None)
    before = deepcopy((manifest, raws))
    records = {sample["label"]: sample for sample in manifest["samples"]}
    assert set(records) == set(raws) == set(FIXTURE_LABELS)
    for label, raw in raws.items():
        validate_sta_plans_response(raw, scenario=records[label]["scenario"])
    assert (manifest, raws) == before
    data = {label: raw["data"] for label, raw in raws.items()}
    ref = data["reference-direct"]
    assert ref == data["reference-end"]
    assert ref["records"] == data["page-first"]["records"] + data["page-second"]["records"]
    total = ref["total"]
    assert len(data["page-last"]["records"]) == (total % 4 or 4)
    assert all(data[label]["total"] == total for label in ("page-first", "page-second", "page-last"))
    assert data["shipment-id"]["records"] == data["shipment-confirmation-id"]["records"]
    assert data["sids-AB"]["total"] == data["sid-A"]["total"] + data["sid-B"]["total"]
    assert data["status-active-shipped"]["total"] == data["status-active"]["total"] + data["status-shipped"]["total"]
    assert sum(data[f"status-{state}"]["total"] for state in ("active", "voided", "shipped", "errored")) == total
    assert manifest["coverage"] == COVERAGE
    assert manifest["not_run"] == ["ERRORED-nonempty"]


@pytest.mark.parametrize("label", FIXTURE_LABELS)
def test_each_real_response_uses_complete_schema_and_preserves_wire(label: str) -> None:
    manifest, raws = load_collection()
    raw = raws[label]
    before = deepcopy(raw)
    record = next(r for r in manifest["samples"] if r["label"] == label)
    model = validate_sta_plans_response(raw, scenario=record["scenario"])
    assert raw == before
    assert model.response_count == len(raw["data"]["records"])
    assert model.total_count == raw["data"]["total"]
    assert model.model_dump(mode="json") == model.model_dump(mode="json", by_alias=True)


def test_real_nonempty_supplements_include_strings_and_business_dates() -> None:
    _, raws = load_collection()
    for suffix in ("a", "b"):
        pickup = raws["coverage-nonempty-pickup-" + suffix]["data"]["records"]
        assert any(type(s["pickUpId"]) is str and s["pickUpId"]
                   and type(s["freightBillNumber"]) is str and s["freightBillNumber"]
                   for row in pickup for s in row["shipmentList"])
        expiration = raws["coverage-nonempty-expiration-" + suffix]["data"]["records"]
        assert any(type(item["expiration"]) is str and re.fullmatch(r"\d{4}-\d\d-\d\d", item["expiration"])
                   for row in expiration for item in row["inboundPlanItemList"])
    assert raws["coverage-name-full"]["data"]["records"][0]["planName"]
    assert not raws["coverage-name-negative"]["data"]["records"]
