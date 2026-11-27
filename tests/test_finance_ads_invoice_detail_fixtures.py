"""Current AdsInvoiceDetail formal chain is checked independently of static examples."""

from __future__ import annotations

from support.collections import check_finance_collection, finance_fixture_path
from support.collections.finance_ads_invoice_detail import (
    collection_evidence,
    rows as response_rows,
)
from lingxingapi.finance import param

import hashlib
from pathlib import Path

from finance_ads_invoice_detail_contract import validate_ads_invoice_detail_response
from response_contract import load_json_bytes


def test_all_current_fixtures_sha_complete_contract_and_collection() -> None:
    manifest_path = (
        Path(__file__).parent
        / "fixtures/finance/ads_invoice_detail/ads_invoice_detail-manifest.json"
    )
    manifest = load_json_bytes(manifest_path.read_bytes())
    responses = {}
    for entry in manifest["samples"]:
        content = finance_fixture_path(manifest_path, entry).read_bytes()
        assert hashlib.sha256(content).hexdigest() == entry["sha256"]
        source = load_json_bytes(content)
        assert set(source) == {"source", "endpoint", "response"}
        assert (
            source["source"] == "local_raw"
            and source["endpoint"] == "finance.AdsInvoiceDetail"
        )
        validate_ads_invoice_detail_response(source["response"])
        responses[entry["label"]] = source["response"]
    check_finance_collection(
        manifest,
        responses,
        collection_evidence,
        "302698ea67bc940e4f6de3f1831af9d92f60c72707a42ba70caca75d6b0c4d53",
        parameter=param.AdsInvoiceDetail,
        rows=response_rows,
    )
    assert len(responses) == len(manifest["samples"])
    assert tuple(responses) == tuple(entry["label"] for entry in manifest["samples"])
    assert len(responses) == 347
    rows = [value["data"] for value in responses.values()]
    empty = [row for row in rows if all(value is None for value in row.values())]
    normal = [row for row in rows if any(value is not None for value in row.values())]
    assert len(empty) == 8 and len(normal) == 339
    assert all(row["address"] is None for row in rows)
    assert sum(row["payment_method"] is None for row in normal) == 13
    assert sum(row["to_date"] is None for row in normal) == 1
    assert all(row["from_date"] is not None for row in normal)
