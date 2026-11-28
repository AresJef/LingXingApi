"""PlacementOptionBoxes synthetic contracts; captured coverage is tested separately."""

from __future__ import annotations

from typing import NoReturn
from copy import deepcopy
import datetime
import json

import pytest

from lingxingapi.fba import schema
from lingxingapi import fields as response_fields
from placement_option_boxes_helpers import PRODUCT_TEXT_FIELDS, expanded_response
from response_contract import ContractError

EMPTY_SCENARIO = "empty-placement-option-boxes"
EMPTY_SHIPMENTS_SCENARIO = "empty-shipments"
EMPTY_BOXES_SCENARIO = "empty-boxes"
NULL_BOXES_SCENARIO = "null-boxes"
EMPTY_ITEMS_SCENARIO = "empty-items"
SCENARIOS = (
    EMPTY_SCENARIO, EMPTY_SHIPMENTS_SCENARIO, EMPTY_BOXES_SCENARIO,
    NULL_BOXES_SCENARIO, EMPTY_ITEMS_SCENARIO,
)
WIRE_KEYS = {
    "root": ("code", "message", "errorDetails", "requestId", "responseTime", "data"),
    "data": ("inboundPlanId", "placementOptionList"),
    "option": ("placementOptionId", "placementStatus", "shipmentInformationList"),
    "shipment": ("shipmentId", "weight", "weightUnit", "volume", "volumeUnit", "shipmentPackingList"),
    "box": ("boxName", "weight", "weightUnit", "length", "width", "height", "lengthUnit", "total", "productList"),
    "item": (*PRODUCT_TEXT_FIELDS, "quantityInBox"),
}
PUBLIC_KEYS = {
    "root": ("code", "message", "errors", "request_id", "response_time", "response_count", "total_count", "data"),
    "option": ("placement_option_id", "placement_status", "shipments"),
    "shipment": ("shipment_id", "weight", "weight_unit", "volume", "volume_unit", "boxes"),
    "box": ("box_name", "weight", "weight_unit", "length", "width", "height", "dimension_unit", "box_qty", "items"),
    "item": (*PRODUCT_TEXT_FIELDS.values(), "item_qty"),
}
WIRE_PATHS = {
    "root": (), "data": ("data",),
    "option": ("data", "placementOptionList", 1),
    "shipment": ("data", "placementOptionList", 1, "shipmentInformationList", 1),
    "box": ("data", "placementOptionList", 1, "shipmentInformationList", 1, "shipmentPackingList", 1),
    "item": ("data", "placementOptionList", 1, "shipmentInformationList", 1, "shipmentPackingList", 1, "productList", 1),
}
PUBLIC_PATHS = {
    "root": (), "option": ("data", 1), "shipment": ("data", 1, "shipments", 1),
    "box": ("data", 1, "shipments", 1, "boxes", 1),
    "item": ("data", 1, "shipments", 1, "boxes", 1, "items", 1),
}
ALIASES = [
    (location, wire, public)
    for location in ("option", "shipment", "box", "item")
    for wire, public in zip(WIRE_KEYS[location], PUBLIC_KEYS[location], strict=True)
    if wire != public
] + [("data", "inboundPlanId", "inbound_plan_id"), ("data", "placementOptionList", "data")]
ARRAYS = (("data", "placementOptionList"), ("option", "shipmentInformationList"), ("shipment", "shipmentPackingList"), ("box", "productList"))


def at(
    value: dict[str, object] | schema.PlacementOptionBoxes,
    path: tuple[str | int, ...],
) -> dict[str, str] | schema.PlacementOptionBoxes:
    for key in path:
        value = value[key] if type(value) in (dict, list) else getattr(value, key)
    return value


def wire(raw: dict[str, object], location: str) -> dict[str, str]:
    return at(raw, WIRE_PATHS[location])


def rejected(raw: dict[str, object], *, scenario: str | None=None, status: str="difference") -> ContractError:
    before, encoded = deepcopy(raw), json.dumps(raw, ensure_ascii=False)
    with pytest.raises(ContractError) as caught:
        validate(raw, scenario=scenario)
    assert caught.value.status == status
    assert raw == before and json.dumps(raw, ensure_ascii=False) == encoded
    assert "private-value-sentinel" not in str(caught.value)
    return caught.value


def validate(
    raw: dict[str, object],
    model: type[schema.PlacementOptionBoxes]=schema.PlacementOptionBoxes,
    *,
    scenario: str | None=None,
) -> schema.PlacementOptionBoxes:
    from fba_placement_option_boxes_contract import validate_placement_option_boxes_response

    return validate_placement_option_boxes_response(raw, model, scenario=scenario)


def test_complete_wire_uses_real_sdk_and_preserves_every_nested_record() -> None:
    raw = expanded_response()
    before, encoded = deepcopy(raw), json.dumps(raw, ensure_ascii=False)
    parsed = validate(raw)
    assert type(parsed) is schema.PlacementOptionBoxes
    assert parsed.response_count == parsed.total_count == 2
    for original_option, option in zip(raw["data"]["placementOptionList"], parsed.data, strict=True):
        assert type(option) is schema.PlacementOptionWithBoxes
        assert option.placement_option_id == original_option["placementOptionId"]
        for original_ship, shipment in zip(original_option["shipmentInformationList"], option.shipments, strict=True):
            assert type(shipment) is schema.PlacementOptionShipmentBoxes
            assert shipment.shipment_id == original_ship["shipmentId"]
            assert type(shipment.weight) is type(shipment.volume) is float
            assert shipment.volume_unit == "M³"
            for original_box, box in zip(original_ship["shipmentPackingList"], shipment.boxes, strict=True):
                assert type(box) is schema.PlacementOptionShipmentBox
                assert type(box.box_qty) is int and box.box_qty == original_box["total"] == 1
                assert sum(item.item_qty for item in box.items) != box.box_qty
                for original_item, item in zip(original_box["productList"], box.items, strict=True):
                    assert type(item) is schema.PlacementOptionShipmentBoxItem
                    assert item.msku == original_item["msku"]
                    assert type(item.item_qty) is int and item.item_qty == original_item["quantityInBox"]
    assert raw == before and json.dumps(raw, ensure_ascii=False) == encoded


@pytest.mark.parametrize("mode", ["python", "json"])
@pytest.mark.parametrize("by_alias", [False, True])
def test_both_public_dump_modes_and_json_text_keep_all_public_names(mode: str, by_alias: bool) -> None:
    parsed = validate(expanded_response())
    dumped = parsed.model_dump(mode=mode, by_alias=by_alias, warnings="error")
    assert dumped == json.loads(parsed.model_dump_json(by_alias=by_alias, warnings="error"))
    for location, keys in PUBLIC_KEYS.items():
        assert set(at(dumped, PUBLIC_PATHS[location])) == set(keys)
    assert dumped["data"][1]["shipments"][1]["boxes"][1]["box_qty"] == 1


@pytest.mark.parametrize("location,key", [(location, key) for location, keys in WIRE_KEYS.items() for key in keys])
def test_every_wire_field_is_required_including_nullable_and_later_fields(location: str, key: str) -> None:
    raw = expanded_response()
    del wire(raw, location)[key]
    assert key in str(rejected(raw))


@pytest.mark.parametrize("location", WIRE_KEYS)
def test_unknown_keys_are_rejected_without_disclosing_keys_or_values(location: str) -> None:
    raw = expanded_response()
    wire(raw, location)["private-key-sentinel"] = "private-value-sentinel"
    error = rejected(raw)
    assert "响应多字段" in str(error) and "private-key-sentinel" not in str(error)


@pytest.mark.parametrize("location,wire_name,public_name", ALIASES)
@pytest.mark.parametrize("keep_wire", [False, True])
def test_public_names_cannot_replace_or_duplicate_wire_aliases(
    location: str,
    wire_name: str,
    public_name: str,
    keep_wire: bool,
) -> None:
    raw = expanded_response()
    owner = wire(raw, location)
    owner[public_name] = deepcopy(owner[wire_name])
    if not keep_wire:
        del owner[wire_name]
    rejected(raw)


@pytest.mark.parametrize("key", ["total", "response_count", "total_count", "errors", "error_details", "sid"])
def test_derived_counts_and_public_root_names_cannot_be_added_to_wire(key: str) -> None:
    raw = expanded_response()
    raw[key] = 0
    rejected(raw)


@pytest.mark.parametrize("omit", [("request_id",), ("response_time",), ("request_id", "response_time")])
def test_exact_metadata_copies_are_optional(omit: tuple[str, ...]) -> None:
    raw = expanded_response()
    for key in omit:
        del raw[key]
    assert validate(raw).response_count == 2


@pytest.mark.parametrize("key", ["request_id", "response_time"])
@pytest.mark.parametrize("value", [None, False, 0, [], {}, "private-value-sentinel"])
def test_metadata_copies_must_preserve_both_type_and_value(
    key: str,
    value: bool | dict[str, object] | int | list[object] | str | None,
) -> None:
    raw = expanded_response()
    raw[key] = value
    assert key in str(rejected(raw))


@pytest.mark.parametrize("code", [False, True, "0", "200", None, -1, 400, 0.0])
def test_unsuccessful_business_codes_never_enter_the_success_schema(
    monkeypatch: pytest.MonkeyPatch,
    code: bool | float | int | str | None,
) -> None:
    raw, calls = expanded_response(), []
    raw.update(code=code, data=None)

    def unexpected(cls, value: object, **kwargs: object) -> NoReturn:
        calls.append(value)
        raise AssertionError("private-value-sentinel")

    monkeypatch.setattr(schema.PlacementOptionBoxes, "model_validate", classmethod(unexpected))
    assert "$.code" in str(rejected(raw)) and calls == []


@pytest.mark.parametrize("key,public", PRODUCT_TEXT_FIELDS.items())
@pytest.mark.parametrize("value", [None, "", "synthetic-only-text"])
def test_all_eight_base_item_fields_keep_null_to_blank_semantics(
    key: str,
    public: str,
    value: str | None,
) -> None:
    raw = expanded_response()
    wire(raw, "item")[key] = value
    item = at(validate(raw), PUBLIC_PATHS["item"])
    assert type(getattr(item, public)) is str
    assert getattr(item, public) == ("" if value is None else value)


@pytest.mark.parametrize("location,key,public", [("shipment", "weight", "weight"), ("shipment", "volume", "volume"), *[("box", key, key) for key in ("weight", "length", "width", "height")]])
@pytest.mark.parametrize("value", [False, True, 0, -1, 10.5, "10.5", " 10.5 "])
def test_measurements_keep_every_existing_pydantic_numeric_conversion(
    location: str,
    key: str,
    public: str,
    value: bool | float | int | str,
) -> None:
    raw = expanded_response()
    wire(raw, location)[key] = value
    result = getattr(at(validate(raw), PUBLIC_PATHS[location]), public)
    assert type(result) is float and result == float(value)


@pytest.mark.parametrize("key", ["weight", "volume"])
@pytest.mark.parametrize("value", [None, ""])
def test_shipment_optional_float_helpers_still_convert_empty_values_to_zero(
    key: str,
    value: str | None,
) -> None:
    raw = expanded_response()
    wire(raw, "shipment")[key] = value
    result = getattr(at(validate(raw), PUBLIC_PATHS["shipment"]), key)
    assert type(result) is float and result == 0.0


@pytest.mark.parametrize("location,key,public", [("box", "total", "box_qty"), ("item", "quantityInBox", "item_qty")])
@pytest.mark.parametrize("value,expected", [(False, 0), (True, 1), (0, 0), (-1, -1), (7.0, 7), ("7", 7), ("7.0", 7), (" 7 ", 7)])
def test_integer_quantities_use_existing_schema_conversion_without_cross_field_equality(
    location: str,
    key: str,
    public: str,
    value: bool | float | int | str,
    expected: int,
) -> None:
    raw = expanded_response()
    wire(raw, location)[key] = value
    actual = getattr(at(validate(raw), PUBLIC_PATHS[location]), public)
    assert type(actual) is int and actual == expected


@pytest.mark.parametrize("location,key", [("shipment", "volumeUnit"), ("shipment", "weightUnit"), ("box", "weightUnit"), ("box", "lengthUnit")])
@pytest.mark.parametrize("value", ["M³", "FT³", "KG", "CM", "synthetic-only-unit", ""])
def test_units_keep_existing_strings_without_a_new_unit_enum(location: str, key: str, value: str) -> None:
    raw = expanded_response()
    wire(raw, location)[key] = value
    validate(raw)


@pytest.mark.parametrize("key,public", [("weightUnit", "weight_unit"), ("volumeUnit", "volume_unit")])
def test_shipment_unit_helpers_keep_null_to_blank_conversion(key: str, public: str) -> None:
    raw = expanded_response()
    wire(raw, "shipment")[key] = None
    assert getattr(at(validate(raw), PUBLIC_PATHS["shipment"]), public) == ""


@pytest.mark.parametrize("location,key,value", [
    (location, key, value)
    for location, key in [("shipment", "weight"), ("shipment", "volume"), ("box", "total"), ("item", "quantityInBox")]
    for value in [[], {}, "private-value-sentinel", *([1.5] if location != "shipment" else [])]
])
def test_invalid_values_are_decided_by_the_existing_schema(
    location: str,
    key: str,
    value: dict[str, object] | float | list[object] | str,
) -> None:
    raw = expanded_response()
    wire(raw, location)[key] = value
    assert key in str(rejected(raw))


@pytest.mark.parametrize("location,key", ARRAYS)
@pytest.mark.parametrize("value", [False, 0, "private-value-sentinel", {}, [None], [[]], [{}]])
def test_invalid_containers_and_elements_are_never_waived_by_synthetic_scenarios(
    location: str,
    key: str,
    value: object,
) -> None:
    raw = expanded_response()
    wire(raw, location)[key] = value
    rejected(raw)


@pytest.mark.parametrize("scenario,location,key,value", [
    (EMPTY_SCENARIO, "data", "placementOptionList", []),
    (EMPTY_SHIPMENTS_SCENARIO, "option", "shipmentInformationList", []),
    (EMPTY_BOXES_SCENARIO, "shipment", "shipmentPackingList", []),
    (NULL_BOXES_SCENARIO, "shipment", "shipmentPackingList", None),
    (EMPTY_ITEMS_SCENARIO, "box", "productList", []),
])
def test_synthetic_empty_and_null_scenarios_preserve_sdk_behavior_and_state_the_gap(
    scenario: str,
    location: str,
    key: str,
    value: list[object] | None,
) -> None:
    raw = expanded_response()
    wire(raw, location)[key] = value
    assert "覆盖不足" in str(rejected(raw, status="coverage"))
    before = deepcopy(raw)
    result = validate(raw, scenario=scenario)
    assert raw == before
    assert result.response_count == result.total_count == (0 if scenario == EMPTY_SCENARIO else 2)
    if scenario == NULL_BOXES_SCENARIO:
        assert at(result, PUBLIC_PATHS["shipment"]).boxes == []


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_synthetic_scenarios_require_their_own_exact_container(scenario: str) -> None:
    rejected(expanded_response(), scenario=scenario)


def test_an_empty_scenario_does_not_waive_another_empty_container() -> None:
    raw = expanded_response()
    wire(raw, "shipment")["shipmentPackingList"] = []
    wire(raw, "option")["shipmentInformationList"][0]["shipmentPackingList"][0]["productList"] = []
    error = rejected(raw, scenario=EMPTY_BOXES_SCENARIO, status="coverage")
    assert "productList" in str(error)


@pytest.mark.parametrize("location,key", [pair for pair in ARRAYS if pair != ("shipment", "shipmentPackingList")])
def test_only_the_existing_boxes_validator_accepts_null_lists(location: str, key: str) -> None:
    raw = expanded_response()
    wire(raw, location)[key] = None
    rejected(raw)


@pytest.mark.parametrize("location,key", [("root", "requestId"), ("data", "inboundPlanId"), ("option", "placementOptionId"), ("shipment", "weight"), ("item", "url")])
def test_explicit_empty_box_scene_still_requires_all_other_fields(location: str, key: str) -> None:
    raw = expanded_response()
    raw["data"]["placementOptionList"][0]["shipmentInformationList"][0]["shipmentPackingList"] = []
    del wire(raw, location)[key]
    assert key in str(rejected(raw, scenario=EMPTY_BOXES_SCENARIO))


def test_duplicate_options_boxes_and_products_keep_order_and_multiplicity() -> None:
    raw = expanded_response()
    wire(raw, "box")["productList"] *= 2
    wire(raw, "shipment")["shipmentPackingList"] *= 2
    raw["data"]["placementOptionList"] *= 2
    parsed = validate(raw)
    assert parsed.response_count == parsed.total_count == 4
    assert parsed.data[1] == parsed.data[3]
    assert len(parsed.data[1].shipments[1].boxes) == 4
    assert parsed.data[1].shipments[1].boxes[1] == parsed.data[1].shipments[1].boxes[3]
    assert len(parsed.data[1].shipments[1].boxes[1].items) == 4


@pytest.mark.parametrize("key,public,expected", [("message", "message", "success"), ("requestId", "request_id", ""), ("errorDetails", "errors", [])])
def test_existing_root_adjustments_are_not_restricted_by_scalar_prevalidation(
    key: str,
    public: str,
    expected: list[object] | str,
) -> None:
    raw = expanded_response()
    raw[key] = None
    if key == "requestId":
        raw["request_id"] = None
    assert getattr(validate(raw), public) == expected


def test_null_response_time_keeps_sdk_generated_time_across_later_clock_ticks(monkeypatch: pytest.MonkeyPatch) -> None:
    original = datetime.datetime
    ticks = []

    class AdvancingClock(original):
        @classmethod
        def now(cls, tz: datetime.tzinfo | None=None) -> datetime.datetime:
            value = original(2001, 5, 7, 12, 35) + datetime.timedelta(seconds=len(ticks))
            ticks.append(value)
            return value

    monkeypatch.setattr(response_fields.datetime, "datetime", AdvancingClock)
    raw = expanded_response()
    raw["responseTime"] = raw["response_time"] = None
    before = deepcopy(raw)
    parsed = validate(raw)
    assert type(parsed.response_time) is str
    assert parsed.response_time in {value.strftime("%Y-%m-%d %H:%M:%S") for value in ticks}
    assert raw == before


@pytest.mark.parametrize("value", [True, "private-value-sentinel", "1900-01-01 00:00:00", "9999-12-31 23:59:59"])
def test_null_response_time_still_rejects_corrupt_generated_values(
    monkeypatch: pytest.MonkeyPatch,
    value: bool | str,
) -> None:
    original = schema.PlacementOptionBoxes.model_validate

    def corrupt(cls, raw: dict[str, object], **kwargs: object) -> schema.PlacementOptionBoxes:
        parsed = original(raw, **kwargs)
        parsed.response_time = value
        return parsed

    monkeypatch.setattr(schema.PlacementOptionBoxes, "model_validate", classmethod(corrupt))
    raw = expanded_response()
    raw["responseTime"] = raw["response_time"] = None
    assert "$.response_time" in str(rejected(raw))


@pytest.mark.parametrize("details", [None, [], ["synthetic-only-error"], [{"synthetic-only-key": [False, 0, None, "synthetic-only-value"]}]])
def test_error_details_are_compared_as_complete_opaque_json(
    details: list[dict[str, list[bool | int | str | None]] | str] | None,
) -> None:
    raw = expanded_response()
    raw["errorDetails"] = details
    assert validate(raw).errors == ([] if details is None else details)


@pytest.mark.parametrize("mutation", [None, *WIRE_KEYS, "missing-context"])
def test_sdk_receives_a_complete_deepcopy_even_when_wire_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
    mutation: str | None,
) -> None:
    raw, seen = expanded_response(), []
    if mutation == "missing-context":
        del raw["data"]["inboundPlanId"]
    elif mutation is not None:
        wire(raw, mutation)["private-key-sentinel"] = "private-value-sentinel"
    before = deepcopy(raw)
    original = schema.PlacementOptionBoxes.model_validate

    def inspect(cls, value: dict[str, object], **kwargs: object) -> schema.PlacementOptionBoxes:
        def assert_copy(
            left: dict[str, object] | float | int | list[dict[str, object]] | str | None,
            right: dict[str, object] | float | int | list[dict[str, object]] | str | None,
        ) -> None:
            assert type(left) is type(right) and left == right
            if type(left) in (dict, list):
                assert left is not right
                for key in left if type(left) is dict else range(len(left)):
                    assert_copy(left[key], right[key])
        assert_copy(value, raw)
        seen.append(deepcopy(value))
        parsed = original(value, **kwargs)
        return parsed

    monkeypatch.setattr(schema.PlacementOptionBoxes, "model_validate", classmethod(inspect))
    if mutation is None:
        validate(raw)
    else:
        rejected(raw)
    assert seen == [before] and raw == before


SCALAR_MUTATIONS = [
    (location, key, True if key in {"code", "response_count", "total_count", "box_qty", "item_qty"} else "private-value-sentinel")
    for location, keys in PUBLIC_KEYS.items()
    for key in keys if key not in {"data", "shipments", "boxes", "items"}
]


@pytest.mark.parametrize("location,key,value", SCALAR_MUTATIONS)
def test_every_parsed_scalar_mapping_type_value_and_count_is_independently_checked(
    monkeypatch: pytest.MonkeyPatch,
    location: str,
    key: str,
    value: bool | str,
) -> None:
    original = schema.PlacementOptionBoxes.model_validate

    def corrupt(cls, raw: dict[str, object], **kwargs: object) -> schema.PlacementOptionBoxes:
        parsed = original(raw, **kwargs)
        setattr(at(parsed, PUBLIC_PATHS[location]), key, value)
        return parsed

    monkeypatch.setattr(schema.PlacementOptionBoxes, "model_validate", classmethod(corrupt))
    rejected(expanded_response())


LIST_PATHS = [("data",), ("data", 1, "shipments"), ("data", 1, "shipments", 1, "boxes"), ("data", 1, "shipments", 1, "boxes", 1, "items")]


@pytest.mark.parametrize("path", LIST_PATHS)
@pytest.mark.parametrize("mutation", ["reverse", "truncate", "replace", "tuple"])
def test_every_nested_parsed_array_preserves_records_order_and_container_type(
    monkeypatch: pytest.MonkeyPatch,
    path: tuple[int | str, ...],
    mutation: str,
) -> None:
    original = schema.PlacementOptionBoxes.model_validate

    def corrupt(cls, raw: dict[str, object], **kwargs: object) -> schema.PlacementOptionBoxes:
        parsed = original(raw, **kwargs)
        owner, key = at(parsed, path[:-1]), path[-1]
        values = getattr(owner, key)
        if mutation == "reverse":
            values.reverse()
        else:
            setattr(owner, key, values[:-1] if mutation == "truncate" else [{}] if mutation == "replace" else tuple(values))
        return parsed

    monkeypatch.setattr(schema.PlacementOptionBoxes, "model_validate", classmethod(corrupt))
    rejected(expanded_response())


@pytest.mark.parametrize("mode", ["python", "json"])
@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize("mutation", ["missing", "extra", "value", "count"])
def test_both_dump_modes_are_checked_for_later_deep_field_loss_extra_keys_values_and_counts(
    monkeypatch: pytest.MonkeyPatch,
    mode: str,
    by_alias: bool,
    mutation: str,
) -> None:
    original = schema.PlacementOptionBoxes.model_dump

    def corrupt(self, **kwargs: object) -> dict[str, object]:
        dumped = original(self, **kwargs)
        if kwargs.get("mode", "python") == mode and kwargs.get("by_alias", False) == by_alias:
            item = at(dumped, PUBLIC_PATHS["item"])
            if mutation == "missing":
                del item["thumbnail_url"]
            elif mutation == "extra":
                item["private-key-sentinel"] = "private-value-sentinel"
            elif mutation == "value":
                item["item_qty"] = True
            else:
                dumped["response_count"] = True
        return dumped

    monkeypatch.setattr(schema.PlacementOptionBoxes, "model_dump", corrupt)
    rejected(expanded_response())


@pytest.mark.parametrize("by_alias", [False, True])
def test_json_text_serialization_is_also_checked_independently(
    monkeypatch: pytest.MonkeyPatch,
    by_alias: bool,
) -> None:
    original = schema.PlacementOptionBoxes.model_dump_json

    def corrupt(self, **kwargs: object) -> str:
        text = original(self, **kwargs)
        if kwargs.get("by_alias", False) == by_alias:
            dumped = json.loads(text)
            del at(dumped, PUBLIC_PATHS["item"])["item_qty"]
            return json.dumps(dumped)
        return text

    monkeypatch.setattr(schema.PlacementOptionBoxes, "model_dump_json", corrupt)
    rejected(expanded_response())


@pytest.mark.parametrize("value", [None, {}, []])
def test_wrong_parsed_root_types_have_safe_contract_errors(
    monkeypatch: pytest.MonkeyPatch,
    value: dict[str, object] | list[object] | None,
) -> None:
    monkeypatch.setattr(schema.PlacementOptionBoxes, "model_validate", classmethod(lambda cls, raw: value))
    rejected(expanded_response())


def test_wrong_model_and_unknown_scenarios_are_input_errors() -> None:
    class Child(schema.PlacementOptionBoxes):
        pass

    for model, scenario in [(Child, None), (schema.PlacementOptionBoxes, "unknown-synthetic-scenario")]:
        with pytest.raises(ContractError) as caught:
            validate(expanded_response(), model=model, scenario=scenario)
        assert caught.value.status == "input_error"


@pytest.mark.parametrize("value", [None, [], "private-value-sentinel", False])
def test_nonobject_responses_raise_safe_contract_errors(value: bool | list[object] | str | None) -> None:
    with pytest.raises(ContractError) as caught:
        validate(value)
    assert caught.value.status == "difference" and "private-value-sentinel" not in str(caught.value)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf"), object(), (1, 2)])
def test_nonstandard_json_values_are_rejected_before_schema_parse(
    monkeypatch: pytest.MonkeyPatch,
    value: object,
) -> None:
    raw, calls = expanded_response(), []
    wire(raw, "item")["quantityInBox"] = value

    def unexpected(cls, raw: object) -> NoReturn:
        calls.append(raw)
        raise AssertionError("private-value-sentinel")

    monkeypatch.setattr(schema.PlacementOptionBoxes, "model_validate", classmethod(unexpected))
    with pytest.raises(ContractError) as caught:
        validate(raw)
    assert caught.value.status == "difference" and calls == []
    assert "private-value-sentinel" not in str(caught.value)


@pytest.mark.parametrize("method", ["model_validate", "model_dump", "model_dump_json"])
def test_schema_and_serialization_exceptions_have_safe_diagnostics(
    monkeypatch: pytest.MonkeyPatch,
    method: str,
) -> None:
    def fail(*args: object, **kwargs: object) -> NoReturn:
        raise RuntimeError("private-value-sentinel")

    monkeypatch.setattr(schema.PlacementOptionBoxes, method, fail)
    assert "RuntimeError" in str(rejected(expanded_response()))
