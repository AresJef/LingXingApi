"""Verify the complete current formal chain separately from static documentation."""

from __future__ import annotations

from support.collections import check_finance_collection, finance_fixture_path
from support.collections.finance_ledger_valuation import (
    collection_evidence,
    rows as response_rows,
)
from lingxingapi.finance import param

import hashlib
from pathlib import Path

from finance_ledger_valuation_contract import validate_ledger_valuation_response
from response_contract import load_json_bytes


def test_all_current_fixtures_sha_complete_contract_and_collection() -> None:
    manifest_path = (
        Path(__file__).parent
        / "fixtures/finance/ledger_valuation/ledger_valuation-manifest.json"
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
            and source["endpoint"] == "finance.LedgerValuation"
        )
        validate_ledger_valuation_response(source["response"])
        responses[entry["label"]] = source["response"]
    check_finance_collection(
        manifest,
        responses,
        collection_evidence,
        "24fc290b63bf66835a3ccd0bdc049113a6961c692e815959d6261aacc82d9d21",
        parameter=param.LedgerValuation,
        rows=response_rows,
    )
    assert len(responses) == len(manifest["samples"])
    assert tuple(responses) == tuple(entry["label"] for entry in manifest["samples"])
    assert manifest["coverage"]["row_appearances"] == 2617
    assert manifest["coverage"]["empty_responses"] == 4
