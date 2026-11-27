"""Current AdsInvoices formal chain is checked independently of static examples."""

from __future__ import annotations

from support.collections import check_finance_collection, finance_fixture_path
from support.collections.finance_ads_invoices import (
    collection_evidence,
    rows as response_rows,
)
from lingxingapi.finance import param

import json
import hashlib

import pytest
from pathlib import Path

from finance_ads_invoices_contract import validate_ads_invoices_response
from response_contract import load_json_bytes


def test_all_current_fixtures_sha_complete_contract_and_collection() -> None:
    manifest_path = (
        Path(__file__).parent
        / "fixtures/finance/ads_invoices/ads_invoices-manifest.json"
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
            and source["endpoint"] == "finance.AdsInvoices"
        )
        validate_ads_invoices_response(source["response"])
        responses[entry["label"]] = source["response"]
    check_finance_collection(
        manifest,
        responses,
        collection_evidence,
        "d52ad9793cb7bd4e2933bef1a2df421fb3b5369d2a013037edd6d68d40111ca7",
        parameter=param.AdsInvoices,
        rows=response_rows,
    )
    assert len(responses) == len(manifest["samples"])
    assert tuple(responses) == tuple(entry["label"] for entry in manifest["samples"])
    assert len(responses) == 74
    rows = [row for value in responses.values() for row in value["data"] or []]
    assert len(rows) == 2685
    assert sum(value["data"] == [] for value in responses.values()) == 14
    assert sum(value["data"] is None for value in responses.values()) == 2
    assert {row["currency_icon"] for row in rows} == {"$", "CA$", "kr", "€", "￡"}
    assert {row["status"] for row in rows} == {"ISSUED", "PAID_IN_FULL"}
    assert {row["payment_method"] for row in rows} == {"CREDIT_CARD", "UNIFIED_BILLING"}
    unbalanced = {
        (row["sid"], row["invoice_id"])
        for row in rows
        if row["cost_amount"] == row["tax_amount"] == row["other_allocation_fee"] == 0
        and row["amount"] != 0
    }
    assert len(unbalanced) == 4


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ("request-offset", "查询目标与实际请求不符"),
        ("page-order", "fixed-pages-complete-order"),
        ("target-offset", "查询目标与实际请求不符"),
        ("http-status", "HTTP 200"),
        ("fake-cursor", "不使用游标"),
        ("invalid-scenario", "场景与响应不符"),
        ("wrong-fixture", "文件名与标签不符"),
        ("diagnostic-drift", "证据元数据与冻结矩阵不符"),
    ],
)
def test_collection_rejects_invalid_requests_metadata_or_row_order(
    monkeypatch: pytest.MonkeyPatch, change: str, reason: str
) -> None:
    from response_contract import ContractError

    manifest_path = (
        Path(__file__).parent
        / "fixtures/finance/ads_invoices/ads_invoices-manifest.json"
    )
    manifest = load_json_bytes(manifest_path.read_bytes())
    sample = next(entry for entry in manifest["samples"] if entry["label"] == "page-20")
    path = manifest_path.parent / sample["fixture"]
    payload = path.read_bytes()
    if change == "request-offset":
        assert sample["request"]["offset"] == 20
        sample["request"]["offset"] = 0
    elif change == "target-offset":
        target = next(
            entry for entry in manifest["targets"] if entry["label"] == "page-20"
        )
        assert target["arguments"]["offset"] == sample["request"]["offset"] == 20
        target["arguments"]["offset"] = 0
    elif change == "http-status":
        sample["http_status"] = 503
    elif change == "fake-cursor":
        sample["next_token_from"] = "page-0"
    elif change == "invalid-scenario":
        sample["scenario"] = "synthetic-invalid-case"
    elif change == "wrong-fixture":
        sample["fixture"] = "../ads_invoices-page-20.json"
    elif change == "diagnostic-drift":
        manifest["diagnostics"] = [{"label": "synthetic-unapproved-diagnostic"}]
    else:
        assert change == "page-order"
        document = load_json_bytes(payload)
        rows = document["response"]["data"]
        assert rows[0] != rows[1]
        rows[0], rows[1] = rows[1], rows[0]
        payload = json.dumps(document, ensure_ascii=False).encode()
        sample["sha256"] = hashlib.sha256(payload).hexdigest()
    replacements = {manifest_path: json.dumps(manifest).encode(), path: payload}
    original = Path.read_bytes

    def read_copy(selected: Path) -> bytes:
        return (
            replacements[selected] if selected in replacements else original(selected)
        )

    monkeypatch.setattr(Path, "read_bytes", read_copy)
    with pytest.raises(ContractError, match=reason):
        test_all_current_fixtures_sha_complete_contract_and_collection()
