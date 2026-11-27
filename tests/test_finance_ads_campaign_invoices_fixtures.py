"""Current AdsCampaignInvoices formal chain is checked independently of static examples."""

from __future__ import annotations

from support.collections import check_finance_collection, finance_fixture_path
from support.collections.finance_ads_campaign_invoices import (
    collection_evidence,
    rows as response_rows,
)
from lingxingapi.finance import param

import hashlib
from pathlib import Path

from finance_ads_campaign_invoices_contract import (
    validate_ads_campaign_invoices_response,
)
from response_contract import load_json_bytes


def test_all_current_fixtures_sha_complete_contract_and_collection() -> None:
    manifest_path = (
        Path(__file__).parent
        / "fixtures/finance/ads_campaign_invoices/ads_campaign_invoices-manifest.json"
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
            and source["endpoint"] == "finance.AdsCampaignInvoices"
        )
        validate_ads_campaign_invoices_response(source["response"])
        responses[entry["label"]] = source["response"]
    check_finance_collection(
        manifest,
        responses,
        collection_evidence,
        "170403ab677006c3574070292dbc085873b3f8e32e99582286e952f96f9829fd",
        parameter=param.AdsCampaignInvoices,
        rows=response_rows,
    )
    assert len(responses) == len(manifest["samples"])
    assert tuple(responses) == tuple(entry["label"] for entry in manifest["samples"])
    assert len(responses) == 202
    assert sum(bool(value["data"]) for value in responses.values()) == 171
    assert sum(not value["data"] for value in responses.values()) == 31
    rows = [row for value in responses.values() for row in value["data"]]
    assert len(rows) == 17079
    assert len({row["invoice_id"] for row in rows}) == 100
    assert len({(row["invoice_id"], row["campaign_id"]) for row in rows}) == 10069
    assert sum(row["items"] == [] for row in rows) == 13
    assert sum(row["price_type"] == "vCPM" for row in rows) == 17
    from collections import Counter

    assert Counter(
        (row["price_type"], row["cost_event_count"])
        for row in rows
        if row["cost_event_count"] < 0
    ) == {
        ("CPC", -1): 10,
        ("CPC", -3): 1,
        ("vCPM", -1): 1,
    }
    assert not any(row["ads_type"] == "SPONSORED BRANDS VIDEO" for row in rows)
