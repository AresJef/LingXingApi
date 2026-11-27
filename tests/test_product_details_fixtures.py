"""Offline validation of every published Batch ProductDetails fixture."""

from __future__ import annotations

from pathlib import Path

from product_details_contract import validate_product_details_response
from response_contract import load_json_bytes
from sample_collection import load_collection
from support.json_types import JSONObject
from support.product_details_batch import ENDPOINT, validate_public_collection

FIXTURE_DIR = Path(__file__).with_name("fixtures") / "product/product_details"


def test_batch_product_details_fixture_manifest_and_all_responses() -> None:
    manifest, _, responses = load_collection(
        FIXTURE_DIR / "product_details-manifest.json", ENDPOINT, format="api-fixtures-v1"
    )
    validate_public_collection(manifest, responses)


def test_batch_product_details_combo_fixture_uses_sanitized_real_shape() -> None:
    path = FIXTURE_DIR / "product_details-combo-supplement.json"
    document: JSONObject = load_json_bytes(path.read_bytes())
    model = validate_product_details_response(document["response"])
    assert len(model.data) == 5
    assert all(item.is_combo and item.combo_items for item in model.data)
    assert sum(len(item.combo_items) for item in model.data) == 9
    assert all(
        item.lsku_id >= 10001 and item.lsku.startswith("LOCAL")
        for parent in model.data for item in parent.combo_items
    )
