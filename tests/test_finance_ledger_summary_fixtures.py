"""Verify the complete current formal chain separately from static documentation."""

from __future__ import annotations

from support.collections import check_finance_collection, finance_fixture_path
from support.collections.finance_ledger_summary import (
    collection_evidence,
    rows as response_rows,
)
from lingxingapi.finance import param

import hashlib
from pathlib import Path

from finance_ledger_summary_contract import validate_ledger_summary_response
from response_contract import load_json_bytes


def test_all_current_fixtures_sha_complete_contract_and_collection() -> None:
    manifest_path = (
        Path(__file__).parent
        / "fixtures/finance/ledger_summary/ledger_summary-manifest.json"
    )
    manifest = load_json_bytes(manifest_path.read_bytes())
    responses = {}
    for entry in manifest["samples"]:
        data = finance_fixture_path(manifest_path, entry).read_bytes()
        assert hashlib.sha256(data).hexdigest() == entry["sha256"]
        source = load_json_bytes(data)
        assert set(source) == {"source", "endpoint", "response"}
        assert (
            source["source"] == "local_raw"
            and source["endpoint"] == "finance.LedgerSummary"
        )
        validate_ledger_summary_response(source["response"])
        responses[entry["label"]] = source["response"]
    check_finance_collection(
        manifest,
        responses,
        collection_evidence,
        "7d9fe599bcbd7448d0f4acc409ef789f4ce9700cdb069105e7bcc9437a1bec50",
        parameter=param.LedgerSummary,
        rows=response_rows,
    )
    assert len(responses) == len(manifest["samples"])
    assert tuple(responses) == tuple(entry["label"] for entry in manifest["samples"])
    assert manifest["coverage"]["row_appearances"] == 6818
    assert manifest["coverage"]["empty_responses"] == 2
