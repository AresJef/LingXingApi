"""Complete formal ShipmentDeliveryAddress fixture checks; real and synthetic cases are separate."""

from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path

import pytest

from lingxingapi.fba.schema import ShipmentDeliveryAddressData
from response_contract import ContractError, validate_response

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "tests/fixtures/fba/sta/shipment_delivery_address-manifest.json"


def source() -> tuple[dict[str, object], dict[str, object]]:
    manifest = json.loads(MANIFEST.read_bytes())
    sample, = manifest["samples"]
    path = MANIFEST.parent / sample["fixture"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == sample["sha256"]
    return manifest, json.loads(path.read_bytes())["response"]


def test_formal_complete_real_shape_and_existing_counts() -> None:
    manifest, raw = source()
    parsed = validate_response(deepcopy(raw), ShipmentDeliveryAddressData)
    assert len(raw["data"]) == len(type(parsed.data).model_fields) == 6
    assert all(type(value) is str and value for value in raw["data"].values())
    assert raw["total"] == 0 and parsed.response_count == parsed.total_count == 1
    assert manifest["coverage"] == {"successful_responses": 1, "address_objects": 1}
    assert manifest["source_business_attempts"] == 1 and manifest["planned_requests"] == 0


@pytest.mark.parametrize("direction", ["input", "output"])
def test_unknown_fields_remain_blocked_synthetic(direction: str) -> None:
    _, raw = source()
    if direction == "output":
        raw = ShipmentDeliveryAddressData.model_validate(raw).model_dump()
    raw["data"]["unapproved"] = "synthetic"
    with pytest.raises(ContractError):
        validate_response(raw, ShipmentDeliveryAddressData, direction=direction)


def test_formal_request_identity_relationship_and_no_fabricated_coverage() -> None:
    manifest, _ = source()
    assert manifest["targets"][0]["id"] == manifest["samples"][0]["request"]["id"]
    assert manifest["not_run"] == ["new-business-requests", "other-shipment-records", "real-null-or-missing-address-fields"]
