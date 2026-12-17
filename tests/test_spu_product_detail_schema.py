"""Offline contracts for the SPU-only declaration, logistics and SKC models."""

from __future__ import annotations

from support.collections import checked_request_bindings, check_public_relationships
from support.collections.spu_product_detail import public_evidence

import json
from pathlib import Path

import pytest
from pydantic import TypeAdapter, ValidationError

from lingxingapi.product import schema
from spu_product_detail_contract import validate_spu_product_detail_response
from support.json_types import JSONObject

FIXTURE: Path = Path(__file__).parent / "fixtures/product/product_details/product_details-id-single.json"
SPU_DETAIL_FIXTURE: Path = Path(__file__).parent / "fixtures/product/spu_product_detail/spu_product_detail-known-id.json"


@pytest.mark.parametrize(("extra", "expected"), [
    ({}, 0),
    ({"is_delete": None}, 0),
    ({"is_delete": ""}, 0),
    ({"is_delete": 0}, 0),
    ({"is_delete": 1}, 1),
    ({"is_delete": 7}, 7),
])
def test_spu_operator_is_delete_preserves_integers_and_defaults(
    extra: JSONObject, expected: int
) -> None:
    payload = json.loads(SPU_DETAIL_FIXTURE.read_bytes())["response"]
    duty = {"id": 123, "realname": "示例负责人", **extra}
    payload["data"]["product_duty_uids"] = [123]
    payload["data"]["product_duty_users"] = [duty]
    parsed = validate_spu_product_detail_response(payload)
    assert parsed.data.operators[0].model_dump() == {
        "user_id": 123, "user_name": "示例负责人", "is_delete": expected,
    }
    assert type(parsed.data.operators[0].is_delete) is int
    assert ("is_delete" in duty) == ("is_delete" in extra)
    assert "is_delete" not in schema.ProductOperator.model_fields


def spu_declaration_payload() -> JSONObject:
    """Synthetic data with all eleven keys observed on the SPU wire."""
    return {
        "customs_declaration_hs_code": "",
        "customs_import_price": "2.25",
        "customs_import_price_currency": "USD",
        "customs_import_price_currency_icon": "$",
        "customs_export_name": "",
        "customs_import_name": "",
        "customs_declaration_unit": "",
        "customs_declaration_spec": "",
        "customs_declaration_origin_produce": "",
        "customs_declaration_inlands_source": "",
        "customs_declaration_exempt": "",
    }


def logistics_payload() -> JSONObject:
    """Use the known SPU wire shape and approved fixture for shared clearance."""
    item = json.loads(FIXTURE.read_bytes())["response"]["data"][0]
    return {
        "base": {"special_attr": [], "bg_export_hs_code": ""},
        "declaration": spu_declaration_payload(),
        "clearance": {**item["clearance"], "customs_clearance_remark": "default clearance note"},
    }


def regional_fee(note: str | None) -> JSONObject:
    return {
        "cg_transport_costs": 12, "currency": "CNY", "clearance_price": 5,
        "clearance_price_currency": "USD", "bg_import_hs_code": "",
        "bg_tax_rate": 0.25, "clearance_remark": note,
    }


def test_spu_detail_regional_and_default_clearance_notes_are_independent() -> None:
    uk, novel_region = regional_fee("regional note"), regional_fee(None)
    # Interleave region keys so neither adjacency nor a fixed region list is assumed.
    fee = {"ZZ_currency": novel_region["currency"]}
    fee.update({f"UK_{k}": v for k, v in uk.items()})
    fee.update({f"ZZ_{k}": v for k, v in novel_region.items() if k != "currency"})
    parsed = schema.SpuProductCustomsInfo.model_validate({**logistics_payload(), "fee": fee})
    assert list(parsed.logistics_by_country) == ["ZZ", "UK"]
    assert type(parsed.logistics_by_country["UK"]) is schema.SpuProductLogistics
    assert parsed.clearance.note == "default clearance note"
    dump = parsed.model_dump()
    assert dump["clearance"]["note"] == "default clearance note"
    assert dump["logistics_by_country"]["UK"] == {
        "purchase_transport_costs": 12.0, "purchase_transport_currency_code": "CNY",
        "clearance_price": 5.0, "clearance_currency_code": "USD",
        "customs_import_hs_code": "", "customs_import_tax_rate": 0.25,
        "clearance_note": "regional note",
    }
    assert dump["logistics_by_country"]["ZZ"]["clearance_note"] == ""
    assert json.loads(parsed.model_dump_json()) == dump
    assert parsed.model_dump(by_alias=True) == dump


def test_spu_detail_clearance_note_is_not_added_to_ordinary_product_model() -> None:
    raw = regional_fee("regional note")
    assert "clearance_note" not in schema.ProductLogistics.model_validate(raw).model_dump()
    assert "clearance_note" not in schema.ProductLogistics.model_fields
    assert "clearance_note" in schema.SpuProductLogistics.model_fields
    assert schema.ProductDetail.model_fields["logistics_by_country"].annotation == dict[str, schema.ProductLogistics]


@pytest.mark.parametrize("wire", (
    {"bogus": 0}, {"_currency": "CNY"}, {"UK_unrecognized": 0},
    {0: "CNY"}, {"UK_currency": "CNY"}, [], None,
))
def test_spu_detail_rejects_invalid_flat_regional_data(wire: object) -> None:
    with pytest.raises(ValidationError) as exc:
        schema.SpuProductCustomsInfo.model_validate({**logistics_payload(), "fee": wire})
    assert all(issue["loc"][0] == "fee" for issue in exc.value.errors(include_input=False))


def test_spu_detail_empty_fee_and_required_fee_are_different() -> None:
    payload = logistics_payload()
    assert schema.SpuProductCustomsInfo.model_validate({**payload, "fee": {}}).logistics_by_country == {}
    with pytest.raises(ValidationError) as exc:
        schema.SpuProductCustomsInfo.model_validate(payload)
    assert [(e["loc"], e["type"]) for e in exc.value.errors(include_input=False)] == [(("fee",), "missing")]


def test_spu_detail_skc_item_names_and_blank_values() -> None:
    field = schema.SpuProductDetail.model_fields["attr_skcs"]
    assert field.validation_alias == "attribute_skc_list" and field.is_required()
    adapter = TypeAdapter(list[schema.SpuProductAttributeSkc])
    entries = adapter.validate_python([{"pa_id": 2, "skc": "", "can_edit": False}])
    assert adapter.dump_python(entries) == [{"attr_id": 2, "skc": "", "is_editable": False}]
    assert adapter.validate_python([]) == []


def test_spu_declaration_models_only_supported_fields_with_regular_metadata() -> None:
    declaration = schema.SpuProductCustomsDeclaration
    regular = schema.ProductCustomsDeclaration
    assert not issubclass(declaration, regular)
    expected = (
        "name_cn", "name_en", "hs_code", "declared_unit", "declared_unit_price",
        "currency_code", "currency_symbol", "specification", "country_of_origin",
        "source_from_inland", "exemption",
    )
    assert tuple(declaration.model_fields) == expected
    for name in expected:
        tested = declaration.model_fields[name]
        existing = regular.model_fields[name]
        assert (tested.annotation, tested.validation_alias, tested.description,
                tested.is_required(), tested.default) == (
                    existing.annotation, existing.validation_alias, existing.description,
                    existing.is_required(), existing.default,
        )
    assert declaration.model_fields["currency_symbol"].examples == ["$"]
    wire = spu_declaration_payload()
    result = declaration.model_validate(wire)
    assert tuple(result.model_dump()) == expected
    assert result.model_dump() == {
        "name_cn": "", "name_en": "", "hs_code": "", "declared_unit": "",
        "declared_unit_price": 2.25, "currency_code": "USD", "currency_symbol": "$",
        "specification": "", "country_of_origin": "", "source_from_inland": "", "exemption": "",
    }
    assert json.loads(result.model_dump_json()) == result.model_dump()
    with pytest.raises(ValidationError) as exc:
        regular.model_validate(wire)
    issues = exc.value.errors(include_input=False)
    assert len(issues) == 11 and all(issue["type"] == "missing" for issue in issues)
    assert "other_declared_elements" in regular.model_fields


def test_spu_declaration_requires_supported_mandatory_fields_and_is_used_only_for_spu() -> None:
    assert schema.SpuProductCustomsInfo.model_fields["declaration"].annotation is schema.SpuProductCustomsDeclaration
    assert schema.ProductDetail.model_fields["customs_declaration"].annotation is schema.ProductCustomsDeclaration
    wire = spu_declaration_payload()
    wire.pop("customs_import_price")
    with pytest.raises(ValidationError) as exc:
        schema.SpuProductCustomsDeclaration.model_validate(wire)
    assert [(e["loc"], e["type"]) for e in exc.value.errors(include_input=False)] == [(("customs_import_price",), "missing")]


def test_spu_purchase_info_preserves_wire_aliases_for_renamed_fields() -> None:
    for cls, public, wire, old in (
        (schema.SpuProductPurchaseInfo, "purchase_lead_time", "cg_delivery", "purchase_delivery_time"),
        (schema.SpuProductPurchaseInfo, "box_unit_count", "cg_box_pcs", "box_qty"),
    ):
        field = cls.model_fields[public]
        assert field.validation_alias == wire and field.is_required()
        assert old not in cls.model_fields
        assert wire in cls.model_json_schema(mode="validation", by_alias=True)["properties"]
        assert public in cls.model_json_schema(mode="serialization")["properties"]


def test_spu_auxiliary_material_inherits_existing_product_fields_without_loosening_ratios() -> None:
    parent = schema.ProductAuxiliaryMaterial
    child = schema.SpuProductAuxiliaryMaterial
    shared = ("aux_sku", "aux_name", "aux_ratio_qty", "sku_ratio_qty")
    specific = ("aux_id", "aux_note", "quantity", "unit_cost")
    assert issubclass(child, parent)
    assert tuple(parent.model_fields) == shared
    assert tuple(child.model_fields) == (*shared, *specific)
    for name in shared:
        expected = parent.model_fields[name]
        inherited = child.model_fields[name]
        assert (inherited.annotation, inherited.validation_alias, inherited.description,
                inherited.examples, inherited.is_required()) == (
                    expected.annotation, expected.validation_alias, expected.description,
                    expected.examples, expected.is_required(),
                )

    raw = {"aux_id": 1, "aux_sku": "AUX0001", "aux_name": "示例", "aux_qty": 2,
           "sku_qty": 1, "remark": "", "quantity": 3, "cg_price": "2.55"}
    model = child.model_validate(raw)
    assert model.model_dump() == {
        "aux_sku": "AUX0001", "aux_name": "示例", "aux_ratio_qty": 2, "sku_ratio_qty": 1,
        "aux_id": 1, "aux_note": "", "quantity": 3, "unit_cost": 2.55,
    }
    assert tuple(json.loads(model.model_dump_json())) == (*shared, *specific)
    assert child.model_fields["quantity"].validation_alias == "quantity"
    assert child.model_fields["unit_cost"].validation_alias == "cg_price"
    incomplete = {key: val for key, val in raw.items() if key not in {"aux_qty", "sku_qty"}}
    with pytest.raises(ValidationError) as exc_info:
        child.model_validate(incomplete)
    assert {(e["loc"], e["type"]) for e in exc_info.value.errors(include_input=False)} == {
        (("aux_qty",), "missing"), (("sku_qty",), "missing"),
    }


def test_spu_details_expose_agreed_field_order_in_both_schema_modes() -> None:
    top = (
        "spu_id", "spu", "spu_name", "category_id", "category_name", "brand_id", "brand_name",
        "image_url", "status", "status_desc", "product_model", "product_unit", "product_description",
        "creator_id", "creator_name", "developer_id", "developer_name",
        "operator_ids", "operators", "purchase_info", "auxiliary_materials", "customs_info",
        "items", "attr_skcs", "attachments",
    )
    assert tuple(schema.SpuProductDetail.model_fields) == top
    assert tuple(schema.SpuProductPurchaseInfo.model_fields)[:5] == (
        "purchase_staff_id", "purchase_staff_name", "purchase_price", "purchase_lead_time", "purchase_note",
    )
    item_fields = ("lsku_id", "lsku", "product_name", "spu_attributes", "image_url", "images")
    assert tuple(schema.SpuProductDetailItem.model_fields) == item_fields
    assert tuple(schema.SpuProductDetail.model_fields["items"].examples[0][0]) == item_fields
    assert tuple(schema.SpuProductDetailData.model_fields["data"].examples[0]["items"][0]) == item_fields
    for model in (schema.SpuProductDetail, schema.SpuProductPurchaseInfo, schema.SpuProductDetailItem):
        wire = tuple(field.validation_alias or name for name, field in model.model_fields.items())
        keys = tuple(model.model_fields)
        for mode, by_alias, expected in (("validation", True, wire), ("serialization", False, keys)):
            output = model.model_json_schema(mode=mode, by_alias=by_alias)
            assert tuple(output["properties"]) == tuple(output["required"]) == expected



def test_spu_details_formal_fixture_collection_matches_manifest() -> None:
    from sample_collection import validate_fixture_inventory

    from hashlib import sha256

    ENDPOINT = "product.SpuProductDetail"
    LABELS = ('known-id',
     'known-code',
     'both-match',
     'padded-known-code',
     'code-case',
     'unknown-id-valid-code')
    from response_contract import load_json_bytes

    folder = FIXTURE.parent.parent / "spu_product_detail"
    manifest = load_json_bytes((folder / "spu_product_detail-manifest.json").read_bytes())
    raw: dict[str, JSONObject] = {}
    assert type(manifest) is dict
    assert tuple(item["label"] for item in manifest["samples"]) == LABELS
    for item in manifest["samples"]:
        payload = (folder / item["fixture"]).read_bytes()
        assert sha256(payload).hexdigest() == item["sha256"]
        specimen = load_json_bytes(payload)
        assert type(specimen) is dict and specimen["endpoint"] == ENDPOINT
        assert specimen["source"] == "local_raw" and type(specimen["response"]) is dict
        validate_spu_product_detail_response(specimen["response"])
        raw[item["label"]] = specimen["response"]
    validate_fixture_inventory(manifest, raw, "spu_product_detail")
    bodies = checked_request_bindings(manifest, raw, "c3b6946e4979d10c09d5fa58cac5a23b1fe1a40fa5578287f168c20c4204f259")
    checks, coverage = public_evidence(raw, bodies)
    check_public_relationships(manifest, checks, coverage)


@pytest.mark.parametrize(("arguments", "wire"), (
    ({"spu_id": 10001}, {"ps_id": 10001}),
    ({"spu": "SPU0001"}, {"spu": "SPU0001"}),
    ({"spu_id": 10001, "spu": "SPU0001"}, {"ps_id": 10001, "spu": "SPU0001"}),
    ({"spu_id": None, "spu": " SPU0001 "}, {"spu": "SPU0001"}),
    ({"spu_id": " 10001 ", "spu": None}, {"ps_id": 10001}),
    ({"spu_id": 0}, {"ps_id": 0}),
    ({"spu_id": False}, None), ({"spu_id": True}, None),
    ({"spu_id": 10001.0}, {"ps_id": 10001}),
    ({}, None), ({"spu_id": None, "spu": None}, None),
    ({"spu_id": -1, "spu": "SPU0001"}, None),
    ({"spu_id": 10001, "spu": " "}, None),
    ({"spu_id": 1.5}, None), ({"spu": 123}, None),
))
def test_spu_details_signed_route_and_local_input_boundaries(
    arguments: dict[str, object], wire: dict[str, object] | None,
) -> None:
    import asyncio

    from lingxingapi import errors
    from pydantic import ValidationError

    from lingxingapi.product.api import ProductAPI
    from lingxingapi.product.param import SpuProductDetail

    class SignRecorder:
        def __init__(self) -> None:
            self.requests: list[tuple[str, str, dict[str, object]]] = []

        async def _request_with_sign(self, method: str, url: str, *, body: dict[str, object]) -> JSONObject:
            self.requests.append((method, url, body))
            sample = FIXTURE.parent.parent / "spu_product_detail/spu_product_detail-known-id.json"
            return json.loads(sample.read_bytes())["response"]

    helper = SignRecorder()
    if wire is None:
        with pytest.raises(ValidationError):
            SpuProductDetail.model_validate(arguments)
        with pytest.raises(errors.InvalidParametersError) as captured:
            asyncio.run(ProductAPI.SpuProductDetail(helper, **arguments))
        assert "/erp/sc/routing/storage/spu/info" in str(captured.value)
        assert isinstance(captured.value.__cause__, ValidationError)
        if not arguments or all(value is None for value in arguments.values()):
            assert "'spu_id' 和 'spu' 参数需要至少传入其中一个" in str(captured.value.__cause__)
        assert helper.requests == []
    else:
        assert SpuProductDetail.model_validate(arguments).model_dump_params() == wire
        reply = asyncio.run(ProductAPI.SpuProductDetail(helper, **arguments))
        assert helper.requests == [("POST", "/erp/sc/routing/storage/spu/info", wire)]
        assert type(reply) is schema.SpuProductDetailData and reply.response_count == 1
