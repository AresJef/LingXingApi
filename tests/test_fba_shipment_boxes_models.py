"""Existing ShipmentBoxes model semantics, exercised only with synthetic inputs."""

from __future__ import annotations

from collections.abc import Callable
from pydantic import BaseModel
from copy import deepcopy
import json
from typing import get_type_hints

import pytest
from pydantic import TypeAdapter, ValidationError
from pydantic_core import PydanticUndefined

from lingxingapi.fba import schema
from lingxingapi.fields import StrOrNone2Blank
from shipment_boxes_helpers import (
    expanded_response, synthetic_box, synthetic_item, synthetic_pallet, synthetic_shipment,
)

ITEM_FIELDS = {
    "asin": (None, StrOrNone2Blank), "parent_asin": ("parentAsin", StrOrNone2Blank),
    "msku": (None, StrOrNone2Blank), "lsku": ("sku", StrOrNone2Blank),
    "fnsku": (None, StrOrNone2Blank), "product_name": ("productName", StrOrNone2Blank),
    "title": (None, StrOrNone2Blank), "thumbnail_url": ("url", StrOrNone2Blank),
    "prep_owner": ("prepOwner", StrOrNone2Blank), "label_owner": ("labelOwner", StrOrNone2Blank),
    "expiration_date": ("expiration", StrOrNone2Blank), "item_qty": ("quantityInBox", int),
}
BOX_FIELDS = {
    "package_id": ("packageId", StrOrNone2Blank), "box_seq": ("localBoxId", int),
    "box_id": ("boxId", StrOrNone2Blank), "box_name": ("boxName", str),
    "box_item_qty": ("total", int), "weight": (None, float), "weight_unit": ("weightUnit", str),
    "length": (None, float), "width": (None, float), "height": (None, float),
    "dimension_unit": ("lengthUnit", str), "items": ("productList", list[schema.ShipmentBoxItem]),
}
PALLET_FIELDS = {
    "weight": (None, float), "weight_unit": ("weightUnit", str), "length": (None, float),
    "width": (None, float), "height": (None, float), "dimension_unit": ("lengthUnit", str),
    "pallet_qty": ("quantity", int), "stackability": (None, str),
}
PACKING_FIELDS = {
    "shipment_id": ("shipmentId", str), "boxes": ("shipmentPackingList", list[schema.ShipmentBox]),
    "pallets": ("palletList", list[schema.ShipmentPallet]),
}
MODEL_CASES = (
    (schema.ShipmentBoxItem, synthetic_item, ITEM_FIELDS),
    (schema.ShipmentBox, synthetic_box, BOX_FIELDS),
    (schema.ShipmentPallet, synthetic_pallet, PALLET_FIELDS),
    (schema.ShipmentPackings, synthetic_shipment, PACKING_FIELDS),
)
SCALAR_CASES = [
    (model, factory, name, alias or name, annotation)
    for model, factory, fields in MODEL_CASES
    for name, (alias, annotation) in fields.items()
    if annotation in (int, float, str, StrOrNone2Blank)
]


def test_product_model_uses_the_full_existing_business_parent_mro() -> None:
    assert schema.ShipmentBoxItem.__mro__[:3] == (
        schema.ShipmentBoxItem, schema.StaItem, schema.BaseItem,
    )
    assert set(schema.BaseItem.model_fields) < set(schema.StaItem.model_fields) < set(schema.ShipmentBoxItem.model_fields)


@pytest.mark.parametrize("model,factory,fields", MODEL_CASES)
def test_all_business_fields_remain_required_without_defaults_with_exact_types_and_aliases(
    model: type[BaseModel],
    factory: Callable[[], dict[str, object]],
    fields: dict[str, tuple[str | None, object]],
) -> None:
    assert set(model.model_fields) == set(fields)
    annotations = get_type_hints(model, include_extras=True)
    for name, (alias, annotation) in fields.items():
        field = model.model_fields[name]
        assert field.is_required() and field.default is PydanticUndefined
        assert field.default_factory is None
        assert field.validation_alias == alias and field.serialization_alias is None
        assert annotations[name] == annotation
    for mode in ("validation", "serialization"):
        document = model.model_json_schema(mode=mode)
        names = {(alias or name) if mode == "validation" else name for name, (alias, _) in fields.items()}
        assert set(document["properties"]) == set(document["required"]) == names
        assert all("default" not in field for field in document["properties"].values())


@pytest.mark.parametrize("model,factory,name,wire,annotation", SCALAR_CASES)
@pytest.mark.parametrize("value", [None, "", "synthetic-only", " 003 ", "2.5", 0, False, True, 2, -7.5, [], {}, b"synthetic-only", b"\xff"])
def test_every_scalar_matches_its_existing_schema_conversion_or_rejection(
    model: type[BaseModel],
    factory: Callable[[], dict[str, object]],
    name: str,
    wire: str,
    annotation: type[object],
    value: object,
) -> None:
    raw = factory()
    raw[wire] = value
    adapter = TypeAdapter(annotation)
    try:
        expected = adapter.validate_python(value)
    except ValidationError:
        with pytest.raises(ValidationError) as caught:
            model.model_validate(raw)
        assert [detail["loc"] for detail in caught.value.errors()] == [(wire,)]
    else:
        parsed = model.model_validate(raw)
        actual = getattr(parsed, name)
        assert type(actual) is type(expected) and actual == expected
        for by_alias in (False, True):
            for mode in ("python", "json"):
                dumped = parsed.model_dump(mode=mode, by_alias=by_alias)
                assert set(dumped) == set(model.model_fields)
                assert dumped[name] == adapter.dump_python(expected, mode=mode)
                assert type(dumped[name]) is type(expected)
            assert json.loads(parsed.model_dump_json(by_alias=by_alias))[name] == json.loads(adapter.dump_json(expected))


@pytest.mark.parametrize("model,factory,fields", MODEL_CASES)
def test_missing_fields_are_never_filled_by_nullable_or_empty_container_defaults(
    model: type[BaseModel],
    factory: Callable[[], dict[str, object]],
    fields: dict[str, tuple[str | None, object]],
) -> None:
    for name, (alias, _) in fields.items():
        wire = alias or name
        raw = factory()
        del raw[wire]
        with pytest.raises(ValidationError) as caught:
            model.model_validate(raw)
        assert [(detail["loc"], detail["type"]) for detail in caught.value.errors()] == [((wire,), "missing")]


def test_required_response_data_annotation_retains_the_complete_packing_model() -> None:
    field = schema.ShipmentBoxes.model_fields["data"]
    assert get_type_hints(schema.ShipmentBoxes)["data"] == list[schema.ShipmentPackings]
    assert field.is_required() and field.default is PydanticUndefined
    assert field.default_factory is field.validation_alias is field.serialization_alias is None


def test_all_nullable_product_and_package_fields_convert_none_to_blank_in_complete_dumps() -> None:
    raw = expanded_response()
    for shipment in raw["data"]["shipmentList"]:
        for box in shipment["shipmentPackingList"]:
            box["packageId"] = box["boxId"] = None
            for item in box["productList"]:
                for name, (alias, annotation) in ITEM_FIELDS.items():
                    if annotation is StrOrNone2Blank:
                        item[alias or name] = None
    before = deepcopy(raw)
    parsed = schema.ShipmentBoxes.model_validate(deepcopy(raw))
    assert raw == before
    for by_alias in (False, True):
        for mode in ("python", "json"):
            dumped = parsed.model_dump(mode=mode, by_alias=by_alias)
            assert dumped["response_count"] == dumped["total_count"] == 2
            for row in dumped["data"]:
                for box in row["boxes"]:
                    assert box["package_id"] == box["box_id"] == ""
                    for item in box["items"]:
                        for name, (_, annotation) in ITEM_FIELDS.items():
                            if annotation is StrOrNone2Blank:
                                assert type(item[name]) is str and item[name] == ""
        assert json.loads(parsed.model_dump_json(by_alias=by_alias)) == parsed.model_dump(mode="json", by_alias=by_alias)


@pytest.mark.parametrize("model,factory,wire", [
    (schema.ShipmentPackings, synthetic_shipment, "shipmentPackingList"),
    (schema.ShipmentPackings, synthetic_shipment, "palletList"),
    (schema.ShipmentBox, synthetic_box, "productList"),
])
def test_actual_array_fields_allow_empty_lists_and_reject_null(
    model: type[BaseModel],
    factory: Callable[[], dict[str, object]],
    wire: str,
) -> None:
    raw = factory()
    raw[wire] = []
    aliases = {field.validation_alias or name: name for name, field in model.model_fields.items()}
    parsed = model.model_validate(raw)
    assert getattr(parsed, aliases[wire]) == []
    raw[wire] = None
    with pytest.raises(ValidationError) as caught:
        model.model_validate(raw)
    assert [detail["loc"] for detail in caught.value.errors()] == [(wire,)]


def test_item_quantity_box_total_pallet_quantity_and_response_count_keep_distinct_meanings() -> None:
    raw = expanded_response()
    parsed = schema.ShipmentBoxes.model_validate(deepcopy(raw))
    assert parsed.response_count == parsed.total_count == 2
    assert sum(len(shipment.boxes) for shipment in parsed.data) == 4
    assert sum(len(box.items) for shipment in parsed.data for box in shipment.boxes) == 8
    assert sum(box.box_item_qty for shipment in parsed.data for box in shipment.boxes) == 28
    assert sum(item.item_qty for shipment in parsed.data for box in shipment.boxes for item in box.items) == 42
    assert sum(pallet.pallet_qty for shipment in parsed.data for pallet in shipment.pallets) == 14
