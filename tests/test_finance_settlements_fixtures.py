"""Full public Settlements fixtures and current raw/pass provenance; never call remote APIs."""

from __future__ import annotations

from support.collections import check_finance_collection, finance_fixture_path
from support.collections.finance_settlements import (
    collection_evidence,
    rows as response_rows,
)
from lingxingapi.finance import param

import hashlib
from pathlib import Path

import pytest

from finance_settlements_contract import validate_settlements_response
from response_contract import load_json_bytes

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/finance/settlements"


def load_public() -> dict[str, object]:
    path = FIXTURES / "settlements-manifest.json"
    assert path.is_file() and not path.is_symlink()
    manifest = load_json_bytes(path.read_bytes())
    assert (
        manifest["source"] == "local_raw"
        and manifest["endpoint"] == "finance.Settlements"
    )
    assert manifest["format"] == "api-fixtures-v1"
    return manifest


def test_all_public_fixture_files_are_complete_valid_and_match_manifest_hashes() -> (
    None
):
    manifest = load_public()
    raws = {}
    for entry in manifest["samples"]:
        path = finance_fixture_path(FIXTURES / "settlements-manifest.json", entry)
        body = path.read_bytes()
        assert hashlib.sha256(body).hexdigest() == entry["sha256"]
        fixture = load_json_bytes(body)
        assert set(fixture) == {"source", "endpoint", "response"}
        assert (
            fixture["source"] == "local_raw"
            and fixture["endpoint"] == "finance.Settlements"
        )
        parsed = validate_settlements_response(fixture["response"])
        assert len(parsed.data) == len(fixture["response"]["data"]["records"])
        raws[entry["label"]] = fixture["response"]
    check_finance_collection(
        manifest,
        raws,
        collection_evidence,
        "e2848e687f4e2f5c772be788c36a7ce5144e7d4c0e97a4d1871816f4e84644e3",
        parameter=param.Settlements,
        rows=response_rows,
    )
    assert len(raws) == len(manifest["samples"])
    assert (
        sum(len(raw["data"]["records"]) for raw in raws.values())
        == manifest["coverage"]["row_appearances"]
    )
    assert len(raws) == 36
    assert manifest["coverage"]["successful_responses"] == 36
    assert manifest["coverage"]["complete_historical_query_rows"] == 1752
    assert manifest["coverage"]["nonempty_account_objects"] == 2
    assert manifest["coverage"]["row_appearances"] == 3251
