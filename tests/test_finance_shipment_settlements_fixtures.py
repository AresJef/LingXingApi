"""Full formal chain and redaction invariants for saved ShipmentSettlements sources."""

from __future__ import annotations

from support.collections import check_finance_collection, finance_fixture_path
from support.collections.finance_shipment_settlements import (
    collection_evidence,
    rows as response_rows,
)
from lingxingapi.finance import param
import hashlib
import json
from pathlib import Path
from finance_shipment_settlements_contract import validate_shipment_settlements_response

R = Path(__file__).resolve().parents[1]


def test_all_current_full_fixtures_and_manifest_contract() -> None:
    manifest_path = (
        Path(__file__).parent
        / "fixtures/finance/shipment_settlements/shipment_settlements-manifest.json"
    )
    m = json.loads(manifest_path.read_bytes())
    raws = {}
    for entry in m["samples"]:
        p = finance_fixture_path(manifest_path, entry)
        b = p.read_bytes()
        assert hashlib.sha256(b).hexdigest() == entry["sha256"]
        value = json.loads(b)
        assert (
            set(value) == {"source", "endpoint", "response"}
            and value["source"] == "local_raw"
            and value["endpoint"] == "finance.ShipmentSettlements"
        )
        validate_shipment_settlements_response(value["response"])
        raws[entry["label"]] = value["response"]
    check_finance_collection(
        m,
        raws,
        collection_evidence,
        "3bfb529d1e1dbdc1a61fe421af37b990cdc3025c1b452b1b97ac78ab047fa503",
        parameter=param.ShipmentSettlement,
        rows=response_rows,
    )
    assert len(raws) == len(m["samples"])
    assert (
        sum(len(raw["data"]["records"]) for raw in raws.values())
        == m["coverage"]["row_appearances"]
    )
    assert (
        len(raws) == 67
        and m["coverage"]["row_appearances"] == 7391
        and m["coverage"]["categoryName_nonempty_rows"] == 0
    )
