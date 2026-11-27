"""Synthetic shapes and independently redacted historical PlacementOptions inputs."""

from __future__ import annotations

from copy import deepcopy
import hashlib
from pathlib import Path

from response_contract import load_json_bytes

HISTORY_DIRECTORY = Path(__file__).parent / "fixtures/fba/sta/placement_options_history"
HISTORY_LABELS = ("reference", "control-end")
PRODUCT_TEXT_FIELDS = {
    "parentAsin": "parent_asin",
    "productName": "product_name",
    "sku": "lsku",
    "title": "title",
    "url": "thumbnail_url",
}


def product_items(raw: dict[str, object]) -> list[dict[str, object]]:
    return [
        item
        for option in raw["data"]["placementOptionList"]
        for shipment in option["shipmentInformationList"]
        for item in shipment["itemList"]
    ]


def load_historical_samples() -> tuple[dict[str, object], ...]:
    """Load public regression inputs without requiring their private source files."""
    manifest = load_json_bytes((HISTORY_DIRECTORY / "manifest.json").read_bytes())
    assert manifest["format"] == "placement-options-history-v1"
    assert manifest["source"] == "local_raw"
    assert manifest["endpoint"] == "fba.PlacementOptions"
    assert manifest["source_control_stability"] == "inconclusive"
    assert [record["label"] for record in manifest["samples"]] == list(HISTORY_LABELS)
    raws = {}
    for record in manifest["samples"]:
        label = record["label"]
        assert {"source_file", "source_sha256"}.isdisjoint(record)
        assert record["fixture"] == f"{label}.json"
        path = HISTORY_DIRECTORY / record["fixture"]
        assert path.is_file() and not path.is_symlink()
        payload = path.read_bytes()
        assert hashlib.sha256(payload).hexdigest() == record["sha256"]
        fixture = load_json_bytes(payload)
        assert set(fixture) == {"source", "endpoint", "response"}
        assert fixture["source"] == "local_raw"
        assert fixture["endpoint"] == manifest["endpoint"]
        raws[label] = fixture["response"]
    return manifest, raws


def synthetic_mixed_response(complete: dict[str, object]) -> dict[str, object]:
    """Invent a cross-product null/string combination; this is not an observation."""
    raw = deepcopy(complete)
    for item, fields in zip(
        product_items(raw),
        (("parentAsin", "productName"), ("sku", "url"), ("title",)),
        strict=True,
    ):
        for field in fields:
            item[field] = None
    return raw


def response() -> dict[str, object]:
    """Build a fresh, invented example of every observed wire field and JSON type."""
    return {
        "code": 0,
        "message": "synthetic-only-success",
        "errorDetails": None,
        "requestId": "synthetic-only-request",
        "responseTime": "2001-05-07T12:35:00",
        "request_id": "synthetic-only-request",
        "response_time": "2001-05-07T12:35:00",
        "data": {
            "inboundPlanId": "synthetic-only-plan",
            "placementOptionList": [
                {
                    "placementOptionId": "synthetic-only-option",
                    "placementStatus": "ACCEPTED",
                    "expiration": {
                        "offset": {
                            "totalSeconds": 0,
                            "id": "Z",
                            "rules": {
                                "transitions": [],
                                "transitionRules": [],
                                "fixedOffset": True,
                            },
                        },
                        "dayOfYear": 127,
                        "dayOfWeek": "MONDAY",
                        "month": "MAY",
                        "dayOfMonth": 7,
                        "year": 2001,
                        "monthValue": 5,
                        "nano": 4000000,
                        "hour": 12,
                        "minute": 35,
                        "second": 0,
                    },
                    "feeCount": 0,
                    "fees": [
                        {
                            "target": "Placement Services",
                            "type": "FEE",
                            "amount": 0,
                            "code": "USD",
                        },
                    ],
                    "shipmentInformationList": [
                        {
                            "shipmentId": "synthetic-only-shipment",
                            "shipmentName": "synthetic-only-shipment-name",
                            "address": {
                                "addressLine1": "synthetic-only-address-line-1",
                                "addressLine2": None,
                                "city": "synthetic-only-city",
                                "companyName": None,
                                "countryCode": "US",
                                "name": "synthetic-only-address-name",
                                "postalCode": "synthetic-only-postcode",
                                "stateOrProvinceCode": "synthetic-only-state",
                                "phoneNumber": None,
                                "email": None,
                            },
                            "postalCodeMark": None,
                            "wareHouseId": "synthetic-only-center",
                            "itemCount": 3,
                            "itemList": [
                                {
                                    "msku": f"synthetic-only-msku-{index}",
                                    "fnsku": f"synthetic-only-fnsku-{index}",
                                    "asin": f"synthetic-only-asin-{index}",
                                    "parentAsin": f"synthetic-only-parent-{index}",
                                    "productName": f"synthetic-only-product-{index}",
                                    "sku": f"synthetic-only-local-sku-{index}",
                                    "url": f"https://synthetic.invalid/item-{index}.png",
                                    "title": f"synthetic-only-title-{index}",
                                    "quantity": index + 1,
                                }
                                for index in range(3)
                            ],
                            "quantity": 6,
                        },
                    ],
                },
            ],
        },
    }
