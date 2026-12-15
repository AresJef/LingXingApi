"""Complete published receipt samples; no private source or credential dependency."""

from __future__ import annotations

from support.collections import checked_request_bindings, check_public_relationships
from support.collections.fba_shipment_receipt_records import collection_evidence as evaluate_public

from copy import deepcopy
import hashlib
import json
from pathlib import Path

import pytest
from lingxingapi.fba import schema
from fba_shipment_receipt_records_contract import validate_shipment_receipt_records_response as validate
from response_contract import load_json_bytes

FIXTURE_LABELS: tuple[str, ...] = ('one-day-reference', '01-aug-a-shipment-only', 'control-first-nonempty')


DIRECTORY = Path(__file__).parent / "fixtures/fba/receipt_records"


def published() -> tuple[dict[str, object], dict[str, object]]:
    manifest = load_json_bytes((DIRECTORY / "shipment_receipt_records-manifest.json").read_bytes())
    raws = {}
    for record in manifest["samples"]:
        path = DIRECTORY / record["fixture"]
        assert path.name == f"shipment_receipt_records-{record['label']}.json"
        assert path.is_file() and not path.is_symlink()
        body = path.read_bytes()
        assert hashlib.sha256(body).hexdigest() == record["sha256"]
        fixture = load_json_bytes(body)
        assert set(fixture) == {"source", "endpoint", "response"}
        assert fixture["source"] == "local_raw" and fixture["endpoint"] == 'fba.ShipmentReceiptRecords'
        raws[record["label"]] = fixture["response"]
    return manifest, raws


def test_full_public_collection_is_self_contained_and_zero_new_requests() -> None:
    manifest, raws = published()
    bodies = checked_request_bindings(manifest, raws, "f3ca80406fc69b10a9cee70f354c3eded47f6c042d68685b2e0fca39167268c7")
    checks, coverage = evaluate_public(raws, bodies)
    check_public_relationships(manifest, checks, coverage)
    assert manifest["source_business_attempts"] == 3
    assert manifest["planned_requests"] == manifest["imported_read_count"] == 0
    assert tuple(raws) == FIXTURE_LABELS
    assert manifest["samples"][0]["scenario"] == "empty_expected"
    assert all(item["scenario"] is None for item in manifest["samples"][1:])
    assert "pagination" in manifest["not_run"] and "same-query-end-reread" in manifest["not_run"]


def test_all_real_rows_keys_values_types_and_dump_modes_are_kept() -> None:
    manifest, raws = published()
    for label, raw in raws.items():
        before = deepcopy(raw)
        parsed = validate(raw, scenario="empty_expected" if label == FIXTURE_LABELS[0] else None)
        assert raw == before 
        assert parsed.response_count == parsed.total_count == len(raw["data"])
        _assert_wire_total(raw)
        reference = schema.ShipmentReceiptRecords.model_validate(deepcopy(raw))
        for wire, row in zip(raw["data"], parsed.data, strict=True):
            assert len(wire) == 15 and len(row.model_dump()) == 14
            assert type(wire["new_source"]) is int and wire["new_source"] == 1
            assert row.uid_idx == wire["unique_index"] == 0
            assert row.received_time_local == wire["received_date_locale"] == "2026-09-03T00:00:00+00:00"
            assert row.received_time_utc == wire["received_date"] == "2026-09-03T00:00:00+00:00"
            assert type(row.received_time_ts) is int and row.received_time_ts == wire["received_date_timestamp"] == 1788364800
            assert list(row.model_dump())[:2] == ["uid_md5", "uid_idx"]
            assert "new_source" not in row.model_dump()
        for alias in (False, True):
            for mode in ("python", "json"):
                assert parsed.model_dump(mode=mode, by_alias=alias, warnings="error") == reference.model_dump(mode=mode, by_alias=alias, warnings="error")
            assert json.loads(parsed.model_dump_json(by_alias=alias)) == reference.model_dump(mode="json", by_alias=alias)


def test_actual_query_comparison_covers_one_independent_record_and_preserves_id_links() -> None:
    manifest, raws = published()
    assert raws[FIXTURE_LABELS[0]]["data"] == []
    assert raws[FIXTURE_LABELS[1]]["data"] == raws[FIXTURE_LABELS[2]]["data"]
    assert manifest["coverage"] == {"successful_responses": 3, "empty_responses": 1,
        "nonempty_responses": 2, "receipt_rows_with_duplicates": 2, "independent_receipt_records": 1}
    for target, record in zip(manifest["targets"], manifest["samples"], strict=True):
        args, body = target["arguments"], record["request"]
        assert type(args["sid"]) is int and body["sid"] == args["sid"]
        for row in raws[record["label"]]["data"]:
            assert row["sid"] == args["sid"]
            assert row["fba_shipment_id"] in args["shipment_ids"] == body["fba_shipment_id"]
            assert type(row["unique_md5"]) is str and len(row["unique_md5"]) == 32
    assert "date" not in manifest["targets"][1]["arguments"]
    assert manifest["targets"][2]["arguments"]["date"] == "2026-09-03"


def _assert_wire_total(raw: dict[str, object]) -> None:
    rows = raw["data"]
    assert isinstance(rows, list)
    assert type(raw["total"]) is int and raw["total"] == len(rows)


def test_synthetic_total_mutation_cannot_be_hidden_by_sdk_max_count_adjustment() -> None:
    manifest, raws = published()
    mutated = deepcopy(raws)
    for label in FIXTURE_LABELS[1:]:
        mutated[label]["total"] = 0  # Explicit synthetic mutation of real-source copies.
        assert schema.ShipmentReceiptRecords.model_validate(mutated[label]).total_count == 1
    with pytest.raises(AssertionError):
        _assert_wire_total(mutated[FIXTURE_LABELS[1]])
