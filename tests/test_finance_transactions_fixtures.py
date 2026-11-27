"""Full public Transactions fixtures and current raw/pass provenance; never call remote APIs."""

from __future__ import annotations

from support.collections import check_finance_collection, finance_fixture_path
from support.collections.finance_transactions import (
    collection_evidence,
    rows as response_rows,
)
from lingxingapi.finance import param

import hashlib
from pathlib import Path

import pytest

from finance_transactions_contract import validate_transactions_response
from response_contract import load_json_bytes

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/finance/transactions"


def load_public() -> dict[str, object]:
    path = FIXTURES / "transactions-manifest.json"
    assert path.is_file() and not path.is_symlink()
    manifest = load_json_bytes(path.read_bytes())
    assert (
        manifest["source"] == "local_raw"
        and manifest["endpoint"] == "finance.Transactions"
    )
    assert manifest["format"] == "api-fixtures-v1"
    return manifest


def test_all_public_fixture_files_are_complete_valid_and_match_manifest_hashes() -> (
    None
):
    manifest = load_public()
    raws = {}
    for entry in manifest["samples"]:
        path = finance_fixture_path(FIXTURES / "transactions-manifest.json", entry)
        body = path.read_bytes()
        assert hashlib.sha256(body).hexdigest() == entry["sha256"]
        fixture = load_json_bytes(body)
        assert set(fixture) == {"source", "endpoint", "response"}
        assert (
            fixture["source"] == "local_raw"
            and fixture["endpoint"] == "finance.Transactions"
        )
        parsed = validate_transactions_response(fixture["response"])
        assert len(parsed.data) == len(fixture["response"]["data"]["records"])
        raws[entry["label"]] = fixture["response"]
    check_finance_collection(
        manifest,
        raws,
        collection_evidence,
        "f09b04fd6eb851296d8fd18a31c878ccf0ac2399176c6c1e2f17d0fcb9e1c562",
        parameter=param.Transactions,
        rows=response_rows,
    )
    assert len(raws) == len(manifest["samples"])
    assert (
        sum(len(raw["data"]["records"]) for raw in raws.values())
        == manifest["coverage"]["row_appearances"]
    )
    assert len(raws) == 28
    assert manifest["coverage"]["successful_responses"] == 28
    assert len(manifest["coverage"]["event_types"]) == 11
    assert manifest["coverage"]["row_appearances"] == 1201


def test_real_short_pages_and_end_reread_preserve_complete_records() -> None:
    manifest = load_public()

    def response(entry: dict[str, object]) -> dict[str, object]:
        return load_json_bytes((FIXTURES / entry["fixture"]).read_bytes())["response"]

    pages = [
        entry
        for entry in manifest["samples"]
        if entry["label"].startswith("live-")
        and "closed-shipment-pages" in entry["label"]
    ]
    repeat = next(
        entry
        for entry in manifest["samples"]
        if "closed-shipment-end-reread" in entry["label"]
    )
    assert [len(response(entry)["data"]["records"]) for entry in pages] == [2, 2, 1]
    assert response(pages[0])["data"] == response(repeat)["data"]
    assert sum(len(response(entry)["data"]["records"]) for entry in pages) == 5
    recent = next(
        entry
        for entry in manifest["samples"]
        if "recent-bounded-sample" in entry["label"]
    )
    assert len(response(recent)["data"]["records"]) == 2
    assert response(recent)["data"]["total"] == 930
