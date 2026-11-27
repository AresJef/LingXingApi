"""Complete synthetic ShipmentBoxes inputs; never captured source fixtures."""

from __future__ import annotations

import hashlib
from pathlib import Path

from response_contract import load_json_bytes


SUCCESS_LABELS = ("known-sta-shipment", "confirmation-only")
DIAGNOSTIC_LABELS = ("mixed-same-shipment",)
DIAGNOSTIC_MESSAGE = "shipmentConfirmationId与inboundPlanId、货件id不支持同时传入"
FIXTURE_DIRECTORY = Path(__file__).parent / "fixtures/fba/sta"


def load_published_collection() -> tuple[dict[str, object], dict[str, dict[str, object]]]:
    """Read both complete public responses, without needing private evidence."""
    path = FIXTURE_DIRECTORY / "shipment_boxes-manifest.json"
    assert path.is_file() and not path.is_symlink()
    manifest = load_json_bytes(path.read_bytes())
    assert manifest["format"] == "api-fixtures-v1" and manifest["source"] == "local_raw"
    assert manifest["endpoint"] == "fba.ShipmentBoxes"
    assert [record["label"] for record in manifest["samples"]] == list(SUCCESS_LABELS)
    raws = {}
    for record in manifest["samples"]:
        assert record["fixture"] == f"shipment_boxes-{record['label']}.json"
        path = FIXTURE_DIRECTORY / record["fixture"]
        assert path.parent == FIXTURE_DIRECTORY and path.is_file() and not path.is_symlink()
        payload = path.read_bytes()
        assert hashlib.sha256(payload).hexdigest() == record["sha256"]
        fixture = load_json_bytes(payload)
        assert set(fixture) == {"source", "endpoint", "response"}
        assert fixture["source"] == "local_raw" and fixture["endpoint"] == "fba.ShipmentBoxes"
        raws[record["label"]] = fixture["response"]
    return manifest, raws


def synthetic_item(index: int = 1) -> dict[str, object]:
    """Include every BaseItem → StaItem → ShipmentBoxItem wire field."""
    return {
        "asin": f"synthetic-only-asin-{index}", "parentAsin": None,
        "msku": f"synthetic-only-msku-{index}", "sku": f"synthetic-only-sku-{index}",
        "fnsku": f"synthetic-only-fnsku-{index}", "productName": f"synthetic-only-product-{index}",
        "title": f"synthetic-only-title-{index}", "url": f"https://example.invalid/{index}.png",
        "prepOwner": "SELLER", "labelOwner": "SELLER", "expiration": None,
        "quantityInBox": 0 if index == 1 else index + 1,
    }


def synthetic_box(index: int = 1) -> dict[str, object]:
    """Keep numeric-string localBoxId and independent total/product quantities."""
    return {
        "packageId": None if index == 1 else f"synthetic-only-package-{index}",
        "localBoxId": str(index), "boxId": f"synthetic-only-box-id-{index}",
        "boxName": f"synthetic-only-box-name-{index}", "total": 7,
        "weight": 12.5 + index, "weightUnit": "KG", "length": 41.0,
        "width": 30.0 + index, "height": 53.0, "lengthUnit": "CM",
        "productList": [synthetic_item(index * 2 - 1), synthetic_item(index * 2)],
    }


def synthetic_pallet(index: int = 1) -> dict[str, object]:
    """Invent complete pallet elements solely for offline branch validation."""
    return {
        "weight": 10.5 + index, "weightUnit": "KG", "length": 60.0,
        "width": 40.0 + index, "height": 50.0, "lengthUnit": "CM",
        "quantity": index + 1, "stackability": f"synthetic-only-stackability-{index}",
    }


def synthetic_shipment(index: int = 1) -> dict[str, object]:
    return {
        "shipmentId": f"sh00000000-0000-0000-0000-{index:012d}",
        "shipmentPackingList": [synthetic_box(index * 2 - 1), synthetic_box(index * 2)],
        "palletList": [synthetic_pallet(index * 2 - 1), synthetic_pallet(index * 2)],
    }


def synthetic_response(label: str = "known-sta-shipment") -> dict[str, object]:
    """Return a complete invented success or the exact invented refusal shape."""
    if label not in (*SUCCESS_LABELS, *DIAGNOSTIC_LABELS):
        raise ValueError("Unknown synthetic ShipmentBoxes label")
    rejected = label in DIAGNOSTIC_LABELS
    return {
        "code": -1 if rejected else 0,
        "message": DIAGNOSTIC_MESSAGE if rejected else "synthetic-only-success",
        "errorDetails": None,
        "requestId": f"synthetic-only-request-{label}", "responseTime": "2001-05-07T12:35:00",
        "request_id": f"synthetic-only-request-{label}", "response_time": "2001-05-07T12:35:00",
        "data": None if rejected else {
            "inboundPlanId": "wf00000000-0000-0000-0000-000000000001",
            "shipmentList": [synthetic_shipment()],
        },
    }


def expanded_response() -> dict[str, object]:
    """Use different values in later records to expose omission and reordering."""
    raw = synthetic_response()
    raw["data"]["shipmentList"].append(synthetic_shipment(2))
    return raw


def synthetic_responses() -> dict[str, dict[str, object]]:
    return {label: synthetic_response(label) for label in (*SUCCESS_LABELS, *DIAGNOSTIC_LABELS)}
