"""Real redacted placement options retain complete structure and business values."""

from __future__ import annotations

from support.collections import checked_request_bindings, check_public_relationships
from support.collections.fba_placement_options import evaluate as evaluate_public

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re

import pytest

from fba_placement_options_contract import validate_placement_options_response
from placement_options_helpers import (
    HISTORY_LABELS,
    PRODUCT_TEXT_FIELDS,
    load_historical_samples,
    product_items,
    synthetic_mixed_response,
)
from response_contract import load_json_bytes

DIAGNOSTIC_LABELS: tuple[str, ...] = ('mismatched-sid', 'sid-zero', 'unknown-plan', 'malformed-plan')
NOT_RUN: list[str] = ['multiple-options',
 'multiple-fees',
 'multiple-shipments',
 'nonzero-fees',
 'DISCOUNT-fees',
 'OFFERED-EXPIRED-options',
 'missing-shipmentName',
 'empty-options',
 'nonempty-timezone-transition-rules']

DIRECTORY = Path(__file__).parent / "fixtures/fba/sta"
SUCCESS_LABELS: tuple[str, ...] = ('reference', 'known-active-2', 'known-voided-1', 'control-end')


def load_collection() -> tuple[dict[str, object], dict[str, object]]:
    manifest = load_json_bytes(
        (DIRECTORY / "placement_options-manifest.json").read_bytes()
    )
    assert manifest["format"] == "api-fixtures-v1" and manifest["source"] == "local_raw"
    assert re.fullmatch(r"[0-9a-f]{64}", manifest["source_sha256"])
    assert len(manifest["samples"]) == 4 and manifest["planned_requests"] == 8
    raws = {}
    for record in manifest["samples"]:
        assert record["fixture"] == f"placement_options-{record['label']}.json"
        path = DIRECTORY / record["fixture"]
        assert path.is_file() and not path.is_symlink()
        payload = path.read_bytes()
        assert hashlib.sha256(payload).hexdigest() == record["sha256"]
        fixture = load_json_bytes(payload)
        assert set(fixture) == {"source", "endpoint", "response"}
        assert (
            fixture["source"] == "local_raw" and fixture["endpoint"] == 'fba.PlacementOptions'
        )
        raws[record["label"]] = fixture["response"]
    return manifest, raws


def test_real_collection_preserves_three_plan_bindings_and_complete_repeat() -> None:
    manifest, raws = load_collection()
    bodies = checked_request_bindings(manifest, raws, "437a43ff3c975a1917b0338d6ff2a821cb45fec5664f61b72d339e6cb4c908b0")
    checks, coverage = evaluate_public(raws, bodies, manifest["targets"], manifest["diagnostics"])
    check_public_relationships(manifest, checks, coverage)
    before = deepcopy((manifest, raws))
    assert (manifest, raws) == before
    assert manifest["not_run"] == NOT_RUN
    assert manifest["coverage"]["source_plan_statuses"] == [
        "ACTIVE",
        "SHIPPED",
        "VOIDED",
    ]
    assert manifest["coverage"]["placement_statuses"] == ["ACCEPTED"]
    assert manifest["coverage"]["currencies"] == ["EUR", "GBP"]
    assert raws["reference"]["data"] == raws["control-end"]["data"]
    assert len({target["inbound_plan_id"] for target in manifest["targets"]}) == 3
    for target in manifest["targets"]:
        assert (
            target["inbound_plan_id"] == raws[target["label"]]["data"]["inboundPlanId"]
        )


@pytest.mark.parametrize("label", SUCCESS_LABELS)
def test_real_samples_preserve_number_types_quantities_and_expiration(label: str) -> None:
    _, raws = load_collection()
    raw = raws[label]
    before = deepcopy(raw)
    parsed = validate_placement_options_response(raw)
    assert raw == before
    assert parsed.response_count == parsed.total_count == 1
    option = raw["data"]["placementOptionList"][0]
    assert set(option) == {
        "placementOptionId",
        "placementStatus",
        "expiration",
        "feeCount",
        "fees",
        "shipmentInformationList",
    }
    assert type(option["feeCount"]) is int and option["feeCount"] == 0
    assert type(parsed.data[0].total_fee) is float and parsed.data[0].total_fee == 0.0
    assert len(option["fees"]) == len(option["shipmentInformationList"]) == 1
    assert type(option["fees"][0]["amount"]) is int and option["fees"][0]["amount"] == 0
    assert option["fees"][0]["type"] == "FEE"
    rules = option["expiration"]["offset"]["rules"]
    assert rules == {"transitions": [], "transitionRules": [], "fixedOffset": True}
    shipment = option["shipmentInformationList"][0]
    assert shipment["itemCount"] == len(shipment["itemList"])
    assert shipment["quantity"] == sum(
        item["quantity"] for item in shipment["itemList"]
    )
    assert (
        shipment["quantity"]
        == {
            "reference": 444,
            "known-active-2": 1100,
            "known-voided-1": 900,
            "control-end": 444,
        }[label]
    )
    assert (
        shipment["postalCodeMark"] is None
        and parsed.data[0].shipments[0].inbound_region == ""
    )
    assert set(shipment["address"]) == {
        "addressLine1",
        "addressLine2",
        "city",
        "companyName",
        "countryCode",
        "email",
        "name",
        "phoneNumber",
        "postalCode",
        "stateOrProvinceCode",
    }
    assert all(
        len(item) == 9 and type(item["quantity"]) is int
        for item in shipment["itemList"]
    )


def test_rejections_remain_private_and_unobserved_shapes_remain_explicit() -> None:
    manifest, _ = load_collection()
    assert [item["label"] for item in manifest["diagnostics"]] == list(
        DIAGNOSTIC_LABELS
    )
    for diagnostic in manifest["diagnostics"]:
        assert (
            diagnostic["code"] == -1
            and diagnostic["data_is_null"]
            and diagnostic["errors_is_null"]
        )
        assert not (
            DIRECTORY / f"placement_options-{diagnostic['label']}.json"
        ).exists()
    assert not any(
        manifest["coverage"][key]
        for key in (
            "multiple_options",
            "multiple_fees",
            "multiple_shipments",
            "nonzero_fees",
        )
    )


def test_historical_pair_retains_exactly_fifteen_original_null_differences() -> None:
    manifest, raws = load_historical_samples()
    assert "source_manifest" not in manifest
    before, after = (raws[label] for label in HISTORY_LABELS)
    assert len(product_items(before)) == len(product_items(after)) == 3
    restored = deepcopy(before["data"])
    restored_raw = {"data": restored}
    for original, complete, restored_item in zip(
        product_items(before),
        product_items(after),
        product_items(restored_raw),
        strict=True,
    ):
        for field in PRODUCT_TEXT_FIELDS:
            assert original[field] is None
            assert type(complete[field]) is str and complete[field]
            restored_item[field] = complete[field]
    assert restored == after["data"]
    assert before["data"] != after["data"]


@pytest.mark.parametrize("case", (*HISTORY_LABELS, "synthetic-mixed"))
def test_product_text_acceptance_follows_each_input_without_rewriting_raw(case: str) -> None:
    _, raws = load_historical_samples()
    raw = (
        synthetic_mixed_response(raws["control-end"])
        if case == "synthetic-mixed"
        else raws[case]
    )
    before = deepcopy(raw)
    encoded = json.dumps(raw, ensure_ascii=False, allow_nan=False)
    parsed = validate_placement_options_response(raw)
    wire_items = product_items(raw)
    parsed_items = [
        item
        for option in parsed.data
        for shipment in option.shipments
        for item in shipment.items
    ]
    assert len(wire_items) == len(parsed_items) == 3
    for wire, item in zip(wire_items, parsed_items, strict=True):
        for field, alias in PRODUCT_TEXT_FIELDS.items():
            value = wire[field]
            assert value is None or type(value) is str
            expected = "" if value is None else value
            assert type(getattr(item, alias)) is str
            assert getattr(item, alias) == expected
            assert item.model_dump()[alias] == expected
            assert item.model_dump(mode="json")[alias] == expected
    assert raw == before
    assert json.dumps(raw, ensure_ascii=False, allow_nan=False) == encoded
    if case == "synthetic-mixed":
        assert [
            sum(item[field] is None for field in PRODUCT_TEXT_FIELDS)
            for item in wire_items
        ] == [2, 2, 1]
        assert all(
            any(
                type(item[field]) is str and item[field]
                for field in PRODUCT_TEXT_FIELDS
            )
            for item in wire_items
        )
