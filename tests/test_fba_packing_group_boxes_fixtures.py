"""Captured redacted boxes preserve identities, complete structure and business values."""

from __future__ import annotations

from support.collections import checked_request_bindings, check_public_relationships
from support.collections.fba_packing_group_boxes import evaluate as evaluate_public

from copy import deepcopy
import hashlib
from pathlib import Path
import re
from urllib.parse import urlsplit

import pytest

from fba_packing_group_boxes_contract import validate_packing_group_boxes_response
from fba_packing_groups_contract import validate_packing_groups_response
from response_contract import ContractError, load_json_bytes

DIAGNOSTIC_LABELS: tuple[str, ...] = ('empty-groups',
 'unknown-group',
 'malformed-group',
 'mismatched-sid',
 'sid-zero',
 'unknown-plan',
 'malformed-plan')
DIAGNOSTIC_CODES: dict[str, int] = {'empty-groups': 400,
 'unknown-group': -1,
 'malformed-group': -1,
 'mismatched-sid': 0,
 'sid-zero': 0,
 'unknown-plan': -1,
 'malformed-plan': -1}
NOT_RUN: list[str] = ['multiple-packing-groups',
 'multiple-boxes',
 'multiple-products',
 'empty-groups-success',
 'empty-boxes-success',
 'nonempty-expiration',
 'LB-IN-units']

DIRECTORY = Path(__file__).parent / "fixtures/fba/sta"
SUCCESS_LABELS: tuple[str, ...] = ('reference', 'duplicate-group', 'mixed-known-unknown', 'control-end')


def load_collection() -> tuple[dict[str, object], dict[str, object]]:
    manifest = load_json_bytes(
        (DIRECTORY / "packing_group_boxes-manifest.json").read_bytes()
    )
    assert manifest["format"] == "api-fixtures-v1" and manifest["source"] == "local_raw"
    assert re.fullmatch(r"[0-9a-f]{64}", manifest["source_sha256"])
    assert len(manifest["samples"]) == 4 and manifest["planned_requests"] == 11
    raws = {}
    for record in manifest["samples"]:
        assert record["fixture"] == f"packing_group_boxes-{record['label']}.json"
        path = DIRECTORY / record["fixture"]
        assert path.is_file() and not path.is_symlink()
        payload = path.read_bytes()
        assert hashlib.sha256(payload).hexdigest() == record["sha256"]
        fixture = load_json_bytes(payload)
        assert set(fixture) == {"source", "endpoint", "response"}
        assert (
            fixture["source"] == "local_raw" and fixture["endpoint"] == 'fba.PackingGroupBoxes'
        )
        raws[record["label"]] = fixture["response"]
    return manifest, raws


def test_actual_collection_preserves_bound_ids_and_full_repeat_data() -> None:
    manifest, raws = load_collection()
    bodies = checked_request_bindings(manifest, raws, "afb532f1c5ab08e16f95b030b0563bdd54fe4b9dd75fd4acf5ea33cc4f27dca3")
    checks, coverage = evaluate_public(raws, bodies, manifest["targets"], manifest["diagnostics"])
    check_public_relationships(manifest, checks, coverage)
    before = deepcopy((manifest, raws))
    data = raws["reference"]["data"]
    assert all(raw["data"] == data for raw in raws.values())
    for group in data["packingGroupList"]:
        for box in group["shipmentPackingList"]:
            assert box["total"] == sum(item["quantityInBox"] for item in box["productList"])
    assert (manifest, raws) == before
    assert manifest["not_run"] == NOT_RUN
    assert all(
        manifest["coverage"][key]
        for key in ("nonempty_groups", "nonempty_boxes", "nonempty_products")
    )
    target = manifest["targets"][0]
    raw = raws["reference"]
    assert target["inbound_plan_id"] == raw["data"]["inboundPlanId"]
    assert target["packing_group_ids"] == [
        raw["data"]["packingGroupList"][0]["packingGroupId"]
    ]


@pytest.mark.parametrize("label", SUCCESS_LABELS)
def test_real_sample_preserves_all_boxes_products_and_primitive_values(label: str) -> None:
    _, raws = load_collection()
    raw = raws[label]
    before = deepcopy(raw)
    model = validate_packing_group_boxes_response(raw)
    assert raw == before
    assert model.response_count == model.total_count == 1
    group = raw["data"]["packingGroupList"][0]
    assert set(group) == {"packingGroupId", "shipmentPackingList"}
    box = group["shipmentPackingList"][0]
    item = box["productList"][0]
    assert len(box) == len(item) == 12
    assert type(box["localBoxId"]) is str and model.data[0].boxes[0].box_seq == int(
        box["localBoxId"]
    )
    assert box["total"] == item["quantityInBox"] == 44
    assert (
        item["expiration"] is None
        and model.data[0].boxes[0].items[0].expiration_date == ""
    )
    assert [box[key] for key in ("weight", "length", "width", "height")] == [
        15.0,
        41.0,
        30.0,
        53.0,
    ]
    assert box["weightUnit"] == "KG" and box["lengthUnit"] == "CM"


def test_diagnostics_are_explained_without_publishing_depleted_or_rejected_responses() -> None:
    manifest, _ = load_collection()
    assert [item["label"] for item in manifest["diagnostics"]] == list(
        DIAGNOSTIC_LABELS
    )
    for diagnostic in manifest["diagnostics"]:
        assert diagnostic["code"] == DIAGNOSTIC_CODES[diagnostic["label"]]
        assert not (
            DIRECTORY / f"packing_group_boxes-{diagnostic['label']}.json"
        ).exists()
    assert all(
        item["product_metadata_absent"]
        for item in manifest["diagnostics"]
        if item["code"] == 0
    )


def test_group_and_product_identities_match_the_prior_packing_groups_sample() -> None:
    from test_fba_packing_groups_fixtures import load_collection as load_groups

    _, groups = load_groups()
    _, raws = load_collection()
    _assert_same_group_product(groups["coverage-nonempty-group"], raws["reference"])


def _assert_same_group_product(prior_raw: dict[str, object], current_raw: dict[str, object]) -> None:
    prior = prior_raw["data"]
    current = current_raw["data"]
    assert current["inboundPlanId"] == prior["inboundPlanId"]
    assert (
        current["packingGroupList"][0]["packingGroupId"]
        == prior["packingGroupList"][0]["packingGroupId"]
    )
    expected = prior["packingGroupList"][0]["packingGroupItemList"][0]
    actual = current["packingGroupList"][0]["shipmentPackingList"][0]["productList"][0]
    identity_fields = (
        "asin",
        "parentAsin",
        "msku",
        "sku",
        "fnsku",
        "productName",
        "title",
    )
    assert {key: actual[key] for key in identity_fields} == {
        key: expected[key] for key in identity_fields
    }
    # The saved server responses contain different thumbnail resources for the
    # same product. Validate each full interface and its own image value instead
    # of treating changing image metadata as a cross-interface identity key.
    group_model = validate_packing_groups_response(prior_raw)
    box_model = validate_packing_group_boxes_response(current_raw)
    assert group_model.data[0].items[0].thumbnail_url == expected["url"]
    assert box_model.data[0].boxes[0].items[0].thumbnail_url == actual["url"]
    for value in (expected["url"], actual["url"]):
        parsed = urlsplit(value)
        assert parsed.scheme in {"http", "https"} and parsed.netloc and parsed.path
    assert actual["expiration"] == expected["expiration"] is None
    assert actual["quantityInBox"] == expected["quantity"]
    # 箱内处理方与包装组层级不同：保留服务端各自原值，不用SELLER补齐箱内空值。
    assert actual["prepOwner"] == actual["labelOwner"] == ""
    assert expected["prepOwner"] == expected["labelOwner"] == "SELLER"


def test_same_product_accepts_another_valid_thumbnail_without_changing_identity() -> None:
    from test_fba_packing_groups_fixtures import load_collection as load_groups

    _, groups = load_groups()
    _, raws = load_collection()
    synthetic = deepcopy(raws["reference"])
    synthetic["data"]["packingGroupList"][0]["shipmentPackingList"][0]["productList"][
        0
    ]["url"] = "https://example.invalid/another-thumbnail.jpg"
    _assert_same_group_product(groups["coverage-nonempty-group"], synthetic)


@pytest.mark.parametrize("field", ["msku", "quantityInBox", "url"])
def test_group_product_binding_still_rejects_wrong_identity_quantity_or_image(field: str) -> None:
    from test_fba_packing_groups_fixtures import load_collection as load_groups

    _, groups = load_groups()
    _, raws = load_collection()
    synthetic = deepcopy(raws["reference"])
    item = synthetic["data"]["packingGroupList"][0]["shipmentPackingList"][0][
        "productList"
    ][0]
    item[field] = (
        item[field] + 1
        if field == "quantityInBox"
        else "synthetic-different-msku" if field == "msku" else "not-a-url"
    )
    with pytest.raises((AssertionError, ContractError)):
        _assert_same_group_product(groups["coverage-nonempty-group"], synthetic)
