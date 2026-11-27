"""Safe synthetic ShipmentTransports values; these never claim live coverage."""

from __future__ import annotations

import hashlib
from pathlib import Path

from response_contract import load_json_bytes


SUCCESS_LABELS = ("known-sta-shipment",)
FIXTURE_DIRECTORY = Path(__file__).parent / "fixtures/fba/sta"
FIELD_PAIRS = (
    ("transport_option_id", "transportationOptionId"),
    ("transport_name", "alphaName"),
    ("transport_alias", "alphaAliasName"),
    ("transport_code", "alphaCode"),
    ("shipping_mode", "shippingMode"),
    ("shipping_solution", "shippingSolution"),
)


def synthetic_transport(index: int = 1) -> dict[str, object]:
    return {
        "transportationOptionId": f"synthetic-only-option-{index}",
        "alphaName": f"synthetic-only-name-{index}",
        "alphaAliasName": f"synthetic-only-alias-{index}",
        "alphaCode": f"synthetic-only-code-{index}",
        "shippingMode": f"SYNTHETIC-MODE-{index}",
        "shippingSolution": f"SYNTHETIC-SOLUTION-{index}",
    }


def synthetic_response(count: int = 2) -> dict[str, object]:
    return {
        "code": 0, "message": "synthetic-only-success", "errorDetails": None,
        "requestId": "synthetic-only-request", "responseTime": "2001-05-07T12:35:00",
        "request_id": "synthetic-only-request", "response_time": "2001-05-07T12:35:00",
        "data": {
            "inboundPlanId": "wf00000000-0000-0000-0000-000000000001",
            "shipmentId": "sh00000000-0000-0000-0000-000000000001",
            "transportVOList": [synthetic_transport(index) for index in range(1, count + 1)],
        },
    }


def load_published_collection() -> tuple[dict[str, object], dict[str, dict[str, object]]]:
    """Read the complete public collection, independently of private source access."""
    path = FIXTURE_DIRECTORY / "shipment_transports-manifest.json"
    assert path.is_file() and not path.is_symlink()
    manifest = load_json_bytes(path.read_bytes())
    assert manifest["format"] == "api-fixtures-v1" and manifest["source"] == "local_raw"
    assert manifest["endpoint"] == "fba.ShipmentTransports"
    assert [record["label"] for record in manifest["samples"]] == list(SUCCESS_LABELS)
    raws = {}
    for record in manifest["samples"]:
        assert record["fixture"] == f"shipment_transports-{record['label']}.json"
        fixture_path = FIXTURE_DIRECTORY / record["fixture"]
        assert fixture_path.parent == FIXTURE_DIRECTORY
        assert fixture_path.is_file() and not fixture_path.is_symlink()
        payload = fixture_path.read_bytes()
        assert hashlib.sha256(payload).hexdigest() == record["sha256"]
        fixture = load_json_bytes(payload)
        assert set(fixture) == {"source", "endpoint", "response"}
        assert fixture["source"] == "local_raw" and fixture["endpoint"] == "fba.ShipmentTransports"
        raws[record["label"]] = fixture["response"]
    return manifest, raws
