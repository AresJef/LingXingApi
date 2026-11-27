"""Complete synthetic ShipmentDetails inputs; these are never source fixtures."""

from __future__ import annotations

from copy import deepcopy
import hashlib
from pathlib import Path

from response_contract import load_json_bytes


SUCCESS_LABELS = (
    "known-sta-shipment", *(f"repeat-original-{index}" for index in range(1, 6)),
    "confirmation-a", "original-b-control",
)
DIAGNOSTIC_LABELS = ("mixed-consistent-a", "mixed-conflict-b-a", "mixed-conflict-a-b")
DIAGNOSTIC_MESSAGE = "shipmentConfirmationId与inboundPlanId、货件id不支持同时传入"
FIXTURE_DIRECTORY = Path(__file__).parent / "fixtures/fba/sta"


def _synthetic_ids(suffix: str) -> dict[str, object]:
    number = {"a": 1, "b": 2, "second": 3}[suffix]
    return {
        "inbound_plan_id": f"wf00000000-0000-0000-0000-{number:012d}",
        "shipment_ids": [f"sh00000000-0000-0000-0000-{number:012d}"],
        "shipment_confirmation_id": f"FBA00A{number:06d}",
    }


def load_published_collection() -> tuple[dict[str, object], dict[str, dict[str, object]]]:
    """Read all eight full public fixtures without requiring private source files."""
    path = FIXTURE_DIRECTORY / "shipment_details-manifest.json"
    assert path.is_file() and not path.is_symlink()
    manifest = load_json_bytes(path.read_bytes())
    assert manifest["format"] == "api-fixtures-v1" and manifest["source"] == "local_raw"
    assert manifest["endpoint"] == "fba.ShipmentDetails"
    assert [record["label"] for record in manifest["samples"]] == list(SUCCESS_LABELS)
    raws = {}
    for record in manifest["samples"]:
        assert record["fixture"] == f"shipment_details-{record['label']}.json"
        path = FIXTURE_DIRECTORY / record["fixture"]
        assert path.parent == FIXTURE_DIRECTORY and path.is_file() and not path.is_symlink()
        payload = path.read_bytes()
        assert hashlib.sha256(payload).hexdigest() == record["sha256"]
        fixture = load_json_bytes(payload)
        assert set(fixture) == {"source", "endpoint", "response"}
        assert fixture["source"] == "local_raw" and fixture["endpoint"] == "fba.ShipmentDetails"
        raws[record["label"]] = fixture["response"]
    return manifest, raws


def synthetic_targets() -> list[dict[str, object]]:
    """Return invented A/B identities for offline workflow tests."""
    return [
        {
            "label": label, "sid": 10001, **_synthetic_ids(suffix),
        }
        for label, suffix in (("known-sta-shipment", "a"), ("original-b-control", "b"))
    ]


def synthetic_address(kind: str = "from") -> dict[str, object]:
    """Return every address wire field, including nullable strings."""
    return {
        "countryCode": "US", "country": "synthetic-only-country",
        "stateOrProvinceCode": "synthetic-only-state", "city": f"synthetic-only-{kind}-city",
        "addressLine1": f"synthetic-only-{kind}-address", "addressLine2": None,
        "addressName": f"synthetic-only-{kind}-name", "postalCode": "00000",
        "email": f"synthetic-only-{kind}@example.invalid", "phoneNumber": "0000000000",
    }


def synthetic_shipper_contact() -> dict[str, object]:
    return {
        "shipperName": "synthetic-only-shipper",
        "email": "synthetic-only-shipper@example.invalid", "phoneNumber": "0000000000",
    }


def synthetic_item(index: int = 1) -> dict[str, object]:
    """Include the full BaseItem → StaItem → StaPlanItem wire contract."""
    return {
        "asin": f"synthetic-only-asin-{index}", "parentAsin": None,
        "msku": f"synthetic-only-msku-{index}", "sku": f"synthetic-only-sku-{index}",
        "fnsku": f"synthetic-only-fnsku-{index}", "productName": f"synthetic-only-product-{index}",
        "title": f"synthetic-only-title-{index}", "url": f"https://example.invalid/{index}.png",
        "prepOwner": "SELLER", "labelOwner": "SELLER", "expiration": None,
        "quantity": 0 if index == 1 else index + 1,
    }


def synthetic_shipment(suffix: str = "a") -> dict[str, object]:
    identifiers = _synthetic_ids(suffix)
    return {
        "sid": 10001, "shipmentId": identifiers["shipment_ids"][0],
        "shipmentName": f"synthetic-only-shipment-name-{suffix}",
        "shipmentConfirmationId": identifiers["shipment_confirmation_id"],
        "status": "SYNTHETIC-STATE", "alphaCode": "synthetic-only-carrier",
        "shippingMode": "SYNTHETIC-MODE", "shippingSolution": "SYNTHETIC-SOLUTION",
        "shipingTime": None, "startDate": "2001-05-07", "endDate": "2001-05-09",
        "pickUpId": None, "amazonReferenceId": f"synthetic-only-reference-{suffix}",
        "warehouseId": "SYN1", "inboundRegion": "synthetic-only-region",
        "sendAddress": synthetic_address("from"), "shippingAddress": synthetic_address("to"),
        "shipperContact": synthetic_shipper_contact(), "trackingNumber": None,
        "trackingNumberList": [
            {"boxId": f"FBA00A000001U{index:06d}", "trackingNumber": f"synthetic-only-tracking-{index}"}
            for index in (1, 2)
        ],
        "itemCount": 7, "itemList": [synthetic_item(1), synthetic_item(2)],
    }


def synthetic_response(label: str = "known-sta-shipment") -> dict[str, object]:
    """Return a complete synthetic success or the exact synthetic refusal shape."""
    if label not in (*SUCCESS_LABELS, *DIAGNOSTIC_LABELS):
        raise ValueError("Unknown synthetic ShipmentDetails label")
    suffix = "b" if label == "original-b-control" else "a"
    rejected = label in DIAGNOSTIC_LABELS
    return {
        "code": -1 if rejected else 0,
        "message": DIAGNOSTIC_MESSAGE if rejected else "synthetic-only-success",
        "errorDetails": None,
        "requestId": f"synthetic-only-request-{label}",
        "responseTime": "2001-05-07T12:35:00",
        "request_id": f"synthetic-only-request-{label}",
        "response_time": "2001-05-07T12:35:00",
        "data": None if rejected else {
            "inboundPlanId": _synthetic_ids(suffix)["inbound_plan_id"],
            "shipmentList": [synthetic_shipment(suffix)],
        },
    }


def synthetic_responses() -> dict[str, dict[str, object]]:
    return {label: synthetic_response(label) for label in (*SUCCESS_LABELS, *DIAGNOSTIC_LABELS)}
