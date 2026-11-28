"""Verify Products formal sanitized fixtures via the registered contract."""

from __future__ import annotations

import hashlib
from pathlib import Path

from lingxingapi.product import param

from products_contract import validate_products_response
from response_contract import load_json_bytes
from sample_collection import load_collection, same_data

ENDPOINT = "product.Products"
MANIFEST = Path(__file__).with_name("fixtures") / "product/products/products-manifest.json"


LABELS = ()
NOT_RUN = ["new-live-requests", "public-fixture-identity-or-filter-matching", "nonempty-live-quotes-and-qc-file-content"]
WIRE = {f.alias or k: k for k, f in param.Products.model_fields.items()}
REPLACEMENTS = {
    **{(k,): 10001 for k in ("id", "bid", "product_developer_uid", "cg_opt_uid", "ps_id")},
    ("sku",): "LOCAL0001", ("sku_identifier",): "示例", ("spu",): "示例",
    ("purchase_remark",): "示例", ("product_name",): "示例商品",
    ("pic_url",): "https://example.test/image.jpg", ("brand_name",): "品牌名称",
    ("product_developer",): "白小白", ("cg_opt_username",): "黑小黑",
    ("aux_relation_list", "*", "aux_sku"): "AUX-001",
    ("aux_relation_list", "*", "aux_name"): "示例辅料",
    ("attribute", "*", "attr_id"): 10001, ("attribute", "*", "attr_name"): "示例",
    ("attribute", "*", "attr_value"): "示例",
    ("new_qc_standard", "custom_qc_template", "pqt_id"): "10001",
    ("new_qc_standard", "custom_qc_template", "name"): "示例",
    ("global_tags", "*", "global_tag_id"): "10001",
    ("global_tags", "*", "tag_name"): "示例",
    **{("br_invoice_list", "*", k): 10001 for k in ("pbi_id", "vid", "zid", "company_id", "product_id")},
    ("br_invoice_list", "*", "br_account_id"): "1",
    ("br_invoice_list", "*", "br_company_name"): "示例",
    ("br_invoice_list", "*", "v_uuid"): "00000000-0000-4000-8000-000000000001",
}
LABELS = (
    "baseline", "defaults", "explicit-none", "page-offset1", "page-offset5", "page0-repeat",
    "length1", "length0", "far-page", "sku-single", "sku-list", "sku-two", "sku-duplicate",
    "sku-whitespace", "sku-empty-list", "sku-no-match", "sku-mixed", "sku-lower", "sku-upper",
    "sku-prefix", "sku-comma", "length1000-empty", "create-start-only", "create-end-only",
    "create-boundary-include", "create-boundary-exclude", "create-equal", "create-reversed",
    "create-zero", "update-start-only", "update-end-only", "update-boundary-include",
    "update-boundary-exclude", "update-equal", "update-reversed", "update-zero", "both-time-ranges",
    "baseline-final",
)


def test_products_fixture_batch() -> None:
    manifest, samples, responses = load_collection(MANIFEST, ENDPOINT, format="api-fixtures-v1")
    assert tuple(samples) == LABELS
    targets = {record["label"]: record["arguments"] for record in manifest["targets"]}
    assert tuple(targets) == LABELS
    wire_keys = {f.alias or name: name for name, f in param.Products.model_fields.items()}
    for label, raw in responses.items():
        validate_products_response(raw)
        sample = samples[label]
        assert sample["next_token_from"] is None
        assert sample["fixture"] == f"products-{label}.json"
        assert sample["scenario"] == (None if raw["data"] else "empty_expected")
        body = sample["request"]
        request = param.Products.model_validate({wire_keys[key]: value for key, value in body.items()})
        assert same_data(request.model_dump_params(), body)
        assert same_data(request.model_dump(exclude_none=True), targets[label])
    base = responses["length0"]["data"]
    for label in (
        "baseline", "defaults", "explicit-none", "page-offset1", "page-offset5",
        "page0-repeat", "length1", "far-page", "baseline-final",
    ):
        body = samples[label]["request"]
        start, length = body.get("offset", 0), body.get("length", 1000)
        assert same_data(responses[label]["data"], base[start:start + length])
    assert manifest["coverage"] == {
        "successful_responses": len(responses),
        "empty_responses": sum(not value["data"] for value in responses.values()),
        "row_appearances": sum(len(value["data"]) for value in responses.values()),
    }


def test_products_documentation_and_field_examples_are_model_outputs() -> None:
    import ast
    import asyncio
    import json
    from types import SimpleNamespace

    from documentation_contract import documentation_example, validate_output_structure
    from lingxingapi.product.api import ProductAPI
    from lingxingapi.product.schema import (
        Product, ProductQuotePriceTier, ProductQuotePricing, ProductSupplierQuote, Products,
    )

    call, shown = documentation_example(ProductAPI.Products)
    assert not call.args
    assert {kw.arg for kw in call.keywords} == {"lskus", "update_start_time", "update_end_time", "length"}
    _, samples, responses = load_collection(MANIFEST, ENDPOINT, format="api-fixtures-v1")
    label = "update-boundary-include"
    calls = []

    async def signing_boundary(method: str, path: str, *, body: dict[str, object]) -> dict[str, object]:
        calls.append((method, path, body))
        return responses[label]

    kwargs = {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords}
    parsed = asyncio.run(ProductAPI.Products(SimpleNamespace(_request_with_sign=signing_boundary), **kwargs))
    assert calls == [("POST", "/erp/sc/routing/data/local_inventory/productList", samples[label]["request"])]
    sample = parsed.model_dump()

    def representative(value):
        if isinstance(value, dict):
            return {key: representative(item) for key, item in value.items()}
        if isinstance(value, list):
            return [representative(value[0])] if value else []
        return value

    assert (shown["response_count"], shown["total_count"]) == (1, 1)
    assert shown == {**sample, "data": [representative(sample["data"][0])]}

    # The independently approved Schema example retains the richer default-page row.
    schema_example = Products.model_fields["data"].examples[0]
    defaults = Products.model_validate(responses["defaults"]).model_dump()
    assert schema_example == [representative(defaults["data"][118])]
    assert schema_example[0]["image_url"]
    assert schema_example[0]["tags"][0].keys() == {"tag_id", "tag_name", "tag_color"}
    field_order = (
        "lsku_id", "lsku", "sku_identifier", "spu_id",
        "spu", "spu_attributes", "is_combo", "category_id", "category_name",
        "brand_id", "brand_name", "image_url", "product_name",
        "product_note", "is_enabled", "status", "status_desc",
        "developer_id", "developer_name", "purchase_staff_id", "purchase_staff_name",
        "purchase_price", "purchase_transport_costs", "purchase_lead_time", "purchase_note",
        "purchase_1688_note", "supplier_quotes", "auxiliary_materials", "qc_standard",
        "tags", "custom_fields", "create_time_ts",
        "update_time_ts",
    )
    assert tuple(Product.__annotations__) == tuple(Product.model_fields) == field_order
    assert tuple(shown["data"][0]) == field_order
    assert tuple(Products.model_fields["data"].examples[0][0]) == field_order
    wire = validate_output_structure(shown, Products, require_information=False)
    parsed = Products.model_validate(wire).model_dump()
    assert tuple(parsed["data"][0]) == field_order
    # Only one row is fed back to the model; the actual response count was
    # already verified above against the unabridged page.
    assert parsed["response_count"] == len(shown["data"]) == 1
    assert json.dumps(parsed, sort_keys=True) == json.dumps(
        {**shown, "response_count": 1}, sort_keys=True,
    )

    for model in (Product, ProductQuotePriceTier, ProductQuotePricing, ProductSupplierQuote):
        sample = {key: field.examples[0] for key, field in model.model_fields.items()}
        wire = validate_output_structure(sample, model, require_information=False)
        assert json.dumps(model.model_validate(wire).model_dump(), sort_keys=True) == json.dumps(
            sample, sort_keys=True,
        )
