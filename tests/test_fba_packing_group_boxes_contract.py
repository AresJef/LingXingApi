"""PackingGroupBoxes synthetic-only 反例；不读取真实响应、凭据或网络。"""

from __future__ import annotations

from typing import NoReturn
from pydantic import BaseModel
from copy import deepcopy
import json

import pytest

from lingxingapi.fba import schema
from packing_group_boxes_helpers import response as synthetic_response
from response_contract import ContractError

EMPTY_SCENARIO = "empty-packing-group-boxes"
EMPTY_BOXES_SCENARIO = "empty-boxes"
WIRE_KEYS = {
    "root": ("code", "message", "errorDetails", "requestId", "responseTime", "data"),
    "data": ("inboundPlanId", "packingGroupList"),
    "group": ("packingGroupId", "shipmentPackingList"),
    "box": (
        "packageId",
        "localBoxId",
        "boxId",
        "boxName",
        "total",
        "weight",
        "weightUnit",
        "length",
        "width",
        "height",
        "lengthUnit",
        "productList",
    ),
    "product": (
        "asin",
        "parentAsin",
        "msku",
        "sku",
        "fnsku",
        "productName",
        "title",
        "url",
        "prepOwner",
        "labelOwner",
        "expiration",
        "quantityInBox",
    ),
}
PUBLIC_KEYS = {
    "root": (
        "code",
        "message",
        "errors",
        "request_id",
        "response_time",
        "response_count",
        "total_count",
        "data",
    ),
    "group": ("packing_group_id", "boxes"),
    "box": (
        "package_id",
        "box_seq",
        "box_id",
        "box_name",
        "box_item_qty",
        "weight",
        "weight_unit",
        "length",
        "width",
        "height",
        "dimension_unit",
        "items",
    ),
    "product": (
        "asin",
        "parent_asin",
        "msku",
        "lsku",
        "fnsku",
        "product_name",
        "title",
        "thumbnail_url",
        "prep_owner",
        "label_owner",
        "expiration_date",
        "item_qty",
    ),
}
WIRE_PATHS = {
    "root": (),
    "data": ("data",),
    "group": ("data", "packingGroupList", 0),
    "box": ("data", "packingGroupList", 0, "shipmentPackingList", 0),
    "product": (
        "data",
        "packingGroupList",
        0,
        "shipmentPackingList",
        0,
        "productList",
        0,
    ),
}
PUBLIC_PATHS = {
    "root": (),
    "group": ("data", 0),
    "box": ("data", 0, "boxes", 0),
    "product": ("data", 0, "boxes", 0, "items", 0),
}
ALIASES = [
    (location, wire, public)
    for location in ("group", "box", "product")
    for wire, public in zip(WIRE_KEYS[location], PUBLIC_KEYS[location], strict=True)
    if wire != public
] + [
    ("data", "inboundPlanId", "inbound_plan_id"),
    ("data", "packingGroupList", "data"),
    ("product", "quantityInBox", "quantity"),
]
NULLABLE_FIELDS = [("box", key) for key in ("packageId", "boxId")] + [
    ("product", key) for key in WIRE_KEYS["product"][:-1]
]
MEASUREMENTS = ("weight", "length", "width", "height")
ARRAYS = (
    ("data", "packingGroupList"),
    ("group", "shipmentPackingList"),
    ("box", "productList"),
)


def validate(
    raw: dict[str, object],
    model: type[schema.PackingGroupBoxes]=schema.PackingGroupBoxes,
    *,
    scenario: str | None=None,
) -> schema.PackingGroupBoxes:
    from fba_packing_group_boxes_contract import validate_packing_group_boxes_response

    return validate_packing_group_boxes_response(raw, model, scenario=scenario)


def response() -> dict[str, object]:
    """扩展明确虚构的共享 helper，供后续元素和顺序反例使用。"""
    raw = synthetic_response()
    raw.update(request_id=raw["requestId"], response_time=raw["responseTime"])
    template = raw["data"]["packingGroupList"][0]
    groups = []
    for group_index in range(2):
        group = deepcopy(template)
        group["packingGroupId"] += f"-{group_index}"
        group["shipmentPackingList"] = [
            deepcopy(template["shipmentPackingList"][0]) for _ in range(2)
        ]
        for box_index in range(2):
            box = group["shipmentPackingList"][box_index]
            box["packageId"] += f"-{group_index}-{box_index}"
            box["localBoxId"] = str(box_index + 1)
            box["productList"] = [deepcopy(box["productList"][0]) for _ in range(2)]
            for product_index, product in enumerate(box["productList"]):
                product["msku"] += f"-{group_index}-{box_index}-{product_index}"
        groups.append(group)
    raw["data"]["packingGroupList"] = groups
    return raw


def at(
    value: dict[str, object] | schema.PackingGroupBoxes,
    path: tuple[str | int, ...],
) -> dict[str, object] | list[dict[str, object] | schema.PackingGroupWithBoxes] | schema.PackingGroupBoxes:
    for key in path:
        value = (
            value[key]
            if isinstance(key, int) or type(value) is dict
            else getattr(value, key)
        )
    return value


def wire(raw: dict[str, object], location: str) -> dict[str, object]:
    return at(raw, WIRE_PATHS[location])


def assert_rejected_unchanged(
    raw: dict[str, object],
    *,
    scenario: str | None=None,
    status: str="difference",
) -> ContractError:
    before, encoded = deepcopy(raw), json.dumps(raw, ensure_ascii=False)
    with pytest.raises(ContractError) as caught:
        validate(raw, scenario=scenario)
    assert caught.value.status == status
    assert raw == before and json.dumps(raw, ensure_ascii=False) == encoded
    return caught.value


def test_complete_wire_uses_real_sdk_and_preserves_all_nested_fields_and_raw() -> None:
    raw = response()
    before, encoded = deepcopy(raw), json.dumps(raw, ensure_ascii=False)
    parsed = validate(raw)
    assert type(parsed) is schema.PackingGroupBoxes
    assert type(parsed.response_count) is type(parsed.total_count) is int
    assert parsed.response_count == parsed.total_count == 2
    for wire_group, group in zip(raw["data"]["packingGroupList"], parsed.data, strict=True):
        assert type(group) is schema.PackingGroupWithBoxes
        assert group.packing_group_id == wire_group["packingGroupId"]
        for wire_box, box in zip(wire_group["shipmentPackingList"], group.boxes, strict=True):
            assert type(box) is schema.PackingGroupBox
            assert type(box.box_seq) is int and box.box_seq == int(
                wire_box["localBoxId"]
            )
            assert box.box_id == "" and box.box_item_qty == wire_box["total"]
            for wire_product, product in zip(wire_box["productList"], box.items, strict=True):
                assert type(product) is schema.PackingGroupBoxProduct
                assert product.msku == wire_product["msku"]
                assert (
                    type(product.item_qty) is int
                    and product.item_qty == wire_product["quantityInBox"]
                )
                assert product.expiration_date == ""
    dumped = parsed.model_dump(mode="json")
    for location, keys in PUBLIC_KEYS.items():
        assert set(at(dumped, PUBLIC_PATHS[location])) == set(keys)
    assert dumped == parsed.model_dump(mode="json", by_alias=True)
    assert raw == before and json.dumps(raw, ensure_ascii=False) == encoded


@pytest.mark.parametrize(
    "omit", [("request_id",), ("response_time",), ("request_id", "response_time")]
)
def test_matching_metadata_copies_are_optional(omit: tuple[str, ...]) -> None:
    raw = response()
    for key in omit:
        del raw[key]
    assert validate(raw).response_count == 2


@pytest.mark.parametrize("key", ["request_id", "response_time"])
@pytest.mark.parametrize("value", [None, False, 0, [], {}, "private-copy-sentinel"])
def test_metadata_copies_require_identical_type_and_value(
    key: str,
    value: bool | dict[str, object] | int | list[object] | str | None,
) -> None:
    raw = response()
    raw[key] = value
    error = assert_rejected_unchanged(raw)
    assert key in str(error) and "private-copy-sentinel" not in str(error)


@pytest.mark.parametrize(
    "location,key",
    [(location, key) for location, keys in WIRE_KEYS.items() for key in keys],
)
def test_all_wire_fields_are_required_including_nullable_fields_and_context(
    location: str, key: str
) -> None:
    raw = response()
    del wire(raw, location)[key]
    assert key in str(assert_rejected_unchanged(raw))


@pytest.mark.parametrize("location", WIRE_KEYS)
def test_unknown_fields_fail_at_every_wire_level_without_disclosing_keys_or_values(
    location: str,
) -> None:
    raw = response()
    wire(raw, location)["private-key-sentinel"] = "private-value-sentinel"
    error = assert_rejected_unchanged(raw)
    assert "响应多字段" in str(error) and "private-" not in str(error)


@pytest.mark.parametrize("location,wire_name,public_name", ALIASES)
@pytest.mark.parametrize("keep_wire", [False, True])
def test_public_names_cannot_replace_or_duplicate_wire_aliases(
    location: str, wire_name: str, public_name: str, keep_wire: bool
) -> None:
    raw = response()
    owner = wire(raw, location)
    owner[public_name] = deepcopy(owner[wire_name])
    if not keep_wire:
        del owner[wire_name]
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize(
    "key", ["total", "response_count", "total_count", "errors", "error_details", "sid"]
)
def test_public_counts_and_names_are_not_extra_root_wire_fields(key: str) -> None:
    raw = response()
    raw[key] = 0
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize(
    "key,values",
    [
        ("message", [None, False, 0, [], {}]),
        ("errorDetails", [False, 0, "private-error-sentinel", {}]),
        ("requestId", [None, False, 0, [], {}]),
        ("responseTime", [None, False, 0, [], {}]),
        ("data", [None, False, 0, "private-data-sentinel", []]),
    ],
)
def test_root_fields_keep_exact_json_types(
    key: str,
    values: list[bool | dict[str, object] | int | list[object] | str | None],
) -> None:
    for value in values:
        raw = response()
        raw[key] = value
        if key in {"requestId", "responseTime"}:
            raw["request_id" if key == "requestId" else "response_time"] = value
        assert_rejected_unchanged(raw)


@pytest.mark.parametrize(
    "location,key",
    [("data", "inboundPlanId"), ("group", "packingGroupId")]
    + [("box", key) for key in ("boxName", "weightUnit", "lengthUnit")],
)
@pytest.mark.parametrize("value", [None, False, 0, 1.0, [], {}])
def test_nonnullable_strings_reject_coerced_scalars_and_containers(
    location: str, key: str, value: bool | dict[str, object] | float | int | list[object] | None
) -> None:
    raw = response()
    wire(raw, location)[key] = value
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("location,key", NULLABLE_FIELDS)
@pytest.mark.parametrize("value", [None, "", "synthetic-only-value"])
def test_existing_nullable_string_semantics_are_preserved(location: str, key: str, value: str | None) -> None:
    raw = response()
    wire(raw, location)[key] = value
    assert validate(raw).response_count == 2


@pytest.mark.parametrize("location,key", NULLABLE_FIELDS)
@pytest.mark.parametrize("value", [False, 0, 1.0, [], {}])
def test_nullable_strings_reject_other_scalars_and_containers(
    location: str,
    key: str,
    value: bool | dict[str, object] | float | int | list[object],
) -> None:
    raw = response()
    wire(raw, location)[key] = value
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("location,key", ARRAYS)
@pytest.mark.parametrize(
    "value", [None, False, 0, "private-list-sentinel", {}, [None], [[]], [{}]]
)
@pytest.mark.parametrize("scenario", [None, EMPTY_SCENARIO, EMPTY_BOXES_SCENARIO])
def test_empty_scenarios_never_waive_invalid_arrays_or_elements(
    location: str, key: str, value: object, scenario: str | None
) -> None:
    raw = response()
    wire(raw, location)[key] = value
    assert_rejected_unchanged(raw, scenario=scenario)


@pytest.mark.parametrize(
    "value,expected", [(1, 1), (0, 0), (-1, -1), ("1", 1), ("001", 1), ("-1", -1)]
)
def test_local_box_id_preserves_confirmed_integer_string_to_integer_conversion(
    value: int | str, expected: int
) -> None:
    raw = response()
    wire(raw, "box")["localBoxId"] = value
    box = validate(raw).data[0].boxes[0]
    assert type(box.box_seq) is int and box.box_seq == expected


@pytest.mark.parametrize(
    "value",
    [False, True, 1.0, 1.5, None, [], {}, "", "1.0", " 1 ", "private-number-sentinel"],
)
def test_local_box_id_rejects_other_wire_types_and_noninteger_strings(
    value: bool | dict[str, object] | float | list[object] | str | None,
) -> None:
    raw = response()
    wire(raw, "box")["localBoxId"] = value
    assert "localBoxId" in str(assert_rejected_unchanged(raw))


@pytest.mark.parametrize(
    "location,key", [("box", "total"), ("product", "quantityInBox")]
)
@pytest.mark.parametrize("value", [False, True, "85", 85.0, 85.5, None, [], {}])
def test_quantities_require_true_integers_without_boolean_or_numeric_conversion(
    location: str, key: str, value: bool | dict[str, object] | float | list[object] | str | None
) -> None:
    raw = response()
    wire(raw, location)[key] = value
    assert key in str(assert_rejected_unchanged(raw))


@pytest.mark.parametrize("value", [0, -1, 91])
def test_integer_quantities_keep_existing_sdk_value_semantics(value: int) -> None:
    raw = response()
    wire(raw, "box")["total"] = wire(raw, "product")["quantityInBox"] = value
    box = validate(raw).data[0].boxes[0]
    assert type(box.box_item_qty) is type(box.items[0].item_qty) is int
    assert box.box_item_qty == box.items[0].item_qty == value


@pytest.mark.parametrize("key", MEASUREMENTS)
@pytest.mark.parametrize("value", [0, -1, 10, 10.2])
def test_json_number_measurements_keep_sdk_float_conversion(key: str, value: float | int) -> None:
    raw = response()
    wire(raw, "box")[key] = value
    result = getattr(validate(raw).data[0].boxes[0], key)
    assert type(result) is float and result == float(value)


@pytest.mark.parametrize("key", MEASUREMENTS)
@pytest.mark.parametrize("value", [False, True, "10.2", None, [], {}])
def test_measurements_reject_boolean_numeric_string_and_null_wire_values(
    key: str,
    value: bool | dict[str, object] | list[object] | str | None,
) -> None:
    raw = response()
    wire(raw, "box")[key] = value
    assert key in str(assert_rejected_unchanged(raw))


@pytest.mark.parametrize("code", [False, True, "0", "200", None, -1, 400, 0.0])
def test_nonzero_or_coerced_business_codes_do_not_enter_success_schema(
    monkeypatch: pytest.MonkeyPatch, code: bool | float | int | str | None
) -> None:
    raw, calls = response(), []
    raw.update(code=code, data=None)

    def unexpected_parse(cls, value: object, **kwargs: object) -> NoReturn:
        calls.append(value)
        raise AssertionError("private-success-schema-sentinel")

    monkeypatch.setattr(
        schema.PackingGroupBoxes, "model_validate", classmethod(unexpected_parse)
    )
    error = assert_rejected_unchanged(raw)
    assert "$.code" in str(error) and "$.data" not in str(error) and calls == []


@pytest.mark.parametrize(
    "errors",
    [
        None,
        [],
        ["synthetic-only-error"],
        [{"synthetic-only-key": [False, 0, None, "synthetic-only-value"]}],
    ],
)
def test_error_details_preserve_complete_opaque_json_without_claiming_public_redaction(
    errors: list[dict[str, list[bool | int | str | None]] | str] | None,
) -> None:
    raw = response()
    raw["errorDetails"] = errors
    assert validate(raw).errors == ([] if errors is None else errors)


def test_default_empty_groups_report_only_container_coverage_gap() -> None:
    raw = response()
    raw["data"]["packingGroupList"] = []
    error = assert_rejected_unchanged(raw, status="coverage")
    assert error.issues == (
        "$.data.packingGroupList: 覆盖不足，空列表无法观察元素结构",
    )


def test_explicit_empty_groups_keep_zero_counts_without_changing_raw() -> None:
    raw = response()
    raw["data"]["packingGroupList"] = []
    before = deepcopy(raw)
    parsed = validate(raw, scenario=EMPTY_SCENARIO)
    assert (
        parsed.data == []
        and type(parsed.response_count) is type(parsed.total_count) is int
    )
    assert parsed.response_count == parsed.total_count == 0 and raw == before


def test_default_empty_boxes_report_the_exact_container_gap() -> None:
    raw = response()
    wire(raw, "group")["shipmentPackingList"] = []
    error = assert_rejected_unchanged(raw, status="coverage")
    assert error.issues == (
        "$.data.packingGroupList[0].shipmentPackingList: 覆盖不足，空列表无法观察元素结构",
    )


def test_explicit_empty_boxes_waives_only_actual_empty_box_lists_and_keeps_group_counts() -> None:
    raw = response()
    wire(raw, "group")["shipmentPackingList"] = []
    parsed = validate(raw, scenario=EMPTY_BOXES_SCENARIO)
    assert parsed.data[0].boxes == [] and parsed.data[1].boxes
    assert parsed.response_count == parsed.total_count == 2


@pytest.mark.parametrize("scenario", [EMPTY_SCENARIO, EMPTY_BOXES_SCENARIO])
def test_empty_scenarios_require_the_requested_empty_container(scenario: str) -> None:
    assert_rejected_unchanged(response(), scenario=scenario)


def test_empty_boxes_scenario_does_not_waive_empty_group_coverage() -> None:
    raw = response()
    raw["data"]["packingGroupList"] = []
    assert_rejected_unchanged(raw, scenario=EMPTY_BOXES_SCENARIO)


@pytest.mark.parametrize("scenario", [None, EMPTY_SCENARIO, EMPTY_BOXES_SCENARIO])
def test_empty_products_never_receive_a_container_exception(scenario: str | None) -> None:
    raw = response()
    wire(raw, "box")["productList"] = []
    if scenario == EMPTY_BOXES_SCENARIO:
        raw["data"]["packingGroupList"][1]["shipmentPackingList"] = []
    error = assert_rejected_unchanged(
        raw,
        scenario=scenario,
        status="difference" if scenario == EMPTY_SCENARIO else "coverage",
    )
    assert "$.data.packingGroupList[0].shipmentPackingList[0].productList" in str(error)


@pytest.mark.parametrize(
    "location,key",
    [("root", "requestId"), ("data", "inboundPlanId"), ("group", "packingGroupId")],
)
def test_empty_box_exception_never_allows_missing_context_or_metadata(location: str, key: str) -> None:
    raw = response()
    wire(raw, "group")["shipmentPackingList"] = []
    del wire(raw, location)[key]
    assert_rejected_unchanged(raw, scenario=EMPTY_BOXES_SCENARIO)


def test_all_nested_arrays_preserve_order_and_duplicate_multiplicity() -> None:
    raw = response()
    wire(raw, "box")["productList"] *= 2
    wire(raw, "group")["shipmentPackingList"] *= 2
    raw["data"]["packingGroupList"] *= 2
    parsed = validate(raw)
    assert parsed.response_count == parsed.total_count == 4
    assert parsed.data[0] == parsed.data[2]
    assert (
        len(parsed.data[0].boxes) == 4
        and parsed.data[0].boxes[0] == parsed.data[0].boxes[2]
    )
    assert len(parsed.data[0].boxes[0].items) == 4
    assert parsed.data[0].boxes[0].items[0] == parsed.data[0].boxes[0].items[2]


@pytest.mark.parametrize("mutation", [None, *WIRE_KEYS, "missing-context"])
def test_sdk_receives_complete_recursive_deepcopy_even_for_rejected_wire(
    monkeypatch: pytest.MonkeyPatch, mutation: str | None
) -> None:
    raw = response()
    raw["errorDetails"] = [{"synthetic-only-key": ["synthetic-only-value"]}]
    if mutation == "missing-context":
        del raw["data"]["inboundPlanId"]
    elif mutation is not None:
        wire(raw, mutation)["private-key-sentinel"] = "private-value-sentinel"
    before, seen = deepcopy(raw), []
    original_validate = schema.PackingGroupBoxes.model_validate

    def assert_copy(
        left: dict[str, object] | float | int | list[dict[str, object] | str] | str | None,
        right: dict[str, object] | float | int | list[dict[str, object] | str] | str | None,
    ) -> None:
        assert type(left) is type(right) and left == right
        if type(left) is dict:
            assert left is not right
            for key in left:
                assert_copy(left[key], right[key])
        elif type(left) is list:
            assert left is not right
            for a, b in zip(left, right, strict=True):
                assert_copy(a, b)

    def inspect_copy(cls, value: dict[str, object], **kwargs: object) -> schema.PackingGroupBoxes:
        assert_copy(value, raw)
        seen.append(deepcopy(value))
        products = wire(value, "box")["productList"]
        parsed = original_validate(value, **kwargs)
        products[0]["quantityInBox"] = 99
        return parsed

    monkeypatch.setattr(
        schema.PackingGroupBoxes, "model_validate", classmethod(inspect_copy)
    )
    if mutation is None:
        validate(raw)
    else:
        assert_rejected_unchanged(raw)
    assert seen == [before] and raw == before


SCALAR_MUTATIONS = [
    (
        location,
        key,
        (
            True
            if key
            in {
                "code",
                "response_count",
                "total_count",
                "box_seq",
                "box_item_qty",
                "item_qty",
            }
            else (
                None
                if key in {"box_id", "expiration_date"}
                else "private-value-sentinel"
            )
        ),
    )
    for location, keys in PUBLIC_KEYS.items()
    for key in keys
    if key not in {"data", "boxes", "items"}
]
CONTAINER_MUTATIONS = [
    ((), "data", None),
    ((), "data", ()),
    ((), "data", []),
    ((), "data", [{}]),
    (("data", 0), "boxes", []),
    (("data", 0), "boxes", ()),
    (("data", 0), "boxes", [{}]),
    (("data", 0, "boxes", 0), "items", []),
    (("data", 0, "boxes", 0), "items", ()),
    (("data", 0, "boxes", 0), "items", [{}]),
]
ORDER_PATHS = [("data",), ("data", 1, "boxes"), ("data", 1, "boxes", 1, "items")]


@pytest.mark.parametrize("value", [None, {}, []])
def test_wrong_parsed_root_types_raise_safe_contract_errors(
    monkeypatch: pytest.MonkeyPatch,
    value: dict[str, object] | list[object] | None,
) -> None:
    monkeypatch.setattr(
        schema.PackingGroupBoxes,
        "model_validate",
        classmethod(lambda cls, raw, **kwargs: value),
    )
    assert_rejected_unchanged(response())


@pytest.mark.parametrize("location,key,value", SCALAR_MUTATIONS)
def test_parsed_scalar_types_values_and_counts_are_independently_checked(
    monkeypatch: pytest.MonkeyPatch, location: str, key: str, value: bool | str | None
) -> None:
    original_validate = schema.PackingGroupBoxes.model_validate

    def corrupt_parse(cls, raw: object, **kwargs: object) -> schema.PackingGroupBoxes:
        parsed = original_validate(raw, **kwargs)
        setattr(at(parsed, PUBLIC_PATHS[location]), key, value)
        return parsed

    monkeypatch.setattr(
        schema.PackingGroupBoxes, "model_validate", classmethod(corrupt_parse)
    )
    assert "private-value-sentinel" not in str(assert_rejected_unchanged(response()))


@pytest.mark.parametrize("path,key,value", CONTAINER_MUTATIONS)
def test_parsed_container_types_and_element_coverage_are_independently_checked(
    monkeypatch: pytest.MonkeyPatch, path: tuple[int | str, ...], key: str, value: list[dict[str, object]] | tuple[()] | None
) -> None:
    original_validate = schema.PackingGroupBoxes.model_validate

    def corrupt_parse(cls, raw: object, **kwargs: object) -> schema.PackingGroupBoxes:
        parsed = original_validate(raw, **kwargs)
        setattr(at(parsed, path), key, value)
        return parsed

    monkeypatch.setattr(
        schema.PackingGroupBoxes, "model_validate", classmethod(corrupt_parse)
    )
    assert_rejected_unchanged(response())


@pytest.mark.parametrize("path", ORDER_PATHS)
def test_parsed_order_is_independently_checked_at_all_array_levels(
    monkeypatch: pytest.MonkeyPatch,
    path: tuple[int | str, ...],
) -> None:
    original_validate = schema.PackingGroupBoxes.model_validate

    def corrupt_parse(cls, raw: object, **kwargs: object) -> schema.PackingGroupBoxes:
        parsed = original_validate(raw, **kwargs)
        at(parsed, path).reverse()
        return parsed

    monkeypatch.setattr(
        schema.PackingGroupBoxes, "model_validate", classmethod(corrupt_parse)
    )
    assert_rejected_unchanged(response())


@pytest.mark.parametrize(
    "location,key",
    [(location, key) for location, keys in PUBLIC_KEYS.items() for key in keys],
)
def test_missing_parsed_attributes_raise_safe_contract_errors(
    monkeypatch: pytest.MonkeyPatch, location: str, key: str
) -> None:
    original_validate = schema.PackingGroupBoxes.model_validate

    def remove_field(cls, raw: dict[str, object], **kwargs: object) -> schema.PackingGroupBoxes:
        parsed = original_validate(raw, **kwargs)
        delattr(at(parsed, PUBLIC_PATHS[location]), key)
        return parsed

    monkeypatch.setattr(
        schema.PackingGroupBoxes, "model_validate", classmethod(remove_field)
    )
    assert_rejected_unchanged(response())


@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize(
    "location,key",
    [(location, key) for location, keys in PUBLIC_KEYS.items() for key in keys],
)
def test_both_json_dumps_require_every_public_field(
    monkeypatch: pytest.MonkeyPatch, by_alias: bool, location: str, key: str
) -> None:
    original_dump = schema.PackingGroupBoxes.model_dump

    def remove_field(self, **kwargs: object) -> dict[str, object]:
        value = original_dump(self, **kwargs)
        if kwargs.get("by_alias", False) == by_alias:
            del at(value, PUBLIC_PATHS[location])[key]
        return value

    monkeypatch.setattr(schema.PackingGroupBoxes, "model_dump", remove_field)
    assert_rejected_unchanged(response())


@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize("location,key,value", SCALAR_MUTATIONS)
def test_both_json_dumps_preserve_every_scalar_type_and_value(
    monkeypatch: pytest.MonkeyPatch, by_alias: bool, location: str, key: str, value: bool | str | None
) -> None:
    original_dump = schema.PackingGroupBoxes.model_dump

    def corrupt_dump(self, **kwargs: object) -> dict[str, object]:
        result = original_dump(self, **kwargs)
        if kwargs.get("by_alias", False) == by_alias:
            at(result, PUBLIC_PATHS[location])[key] = value
        return result

    monkeypatch.setattr(schema.PackingGroupBoxes, "model_dump", corrupt_dump)
    assert "private-value-sentinel" not in str(assert_rejected_unchanged(response()))


@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize("location", PUBLIC_KEYS)
def test_unknown_serialized_fields_are_rejected_without_disclosing_values(
    monkeypatch: pytest.MonkeyPatch, by_alias: bool, location: str
) -> None:
    original_dump = schema.PackingGroupBoxes.model_dump

    def corrupt_dump(self, **kwargs: object) -> dict[str, object]:
        result = original_dump(self, **kwargs)
        if kwargs.get("by_alias", False) == by_alias:
            at(result, PUBLIC_PATHS[location])[
                "private-key-sentinel"
            ] = "private-value-sentinel"
        return result

    monkeypatch.setattr(schema.PackingGroupBoxes, "model_dump", corrupt_dump)
    assert "private-" not in str(assert_rejected_unchanged(response()))


@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize(
    "location,wire_name,public_name",
    [row for row in ALIASES if row[0] in PUBLIC_PATHS and row[2] != "quantity"],
)
@pytest.mark.parametrize("keep_public", [False, True])
def test_both_json_dumps_cannot_replace_or_duplicate_public_fields_with_wire_aliases(
    monkeypatch: pytest.MonkeyPatch, by_alias: bool, location: str, wire_name: str, public_name: str, keep_public: bool
) -> None:
    original_dump = schema.PackingGroupBoxes.model_dump

    def corrupt_dump(self, **kwargs: object) -> dict[str, object]:
        result = original_dump(self, **kwargs)
        if kwargs.get("by_alias", False) == by_alias:
            owner = at(result, PUBLIC_PATHS[location])
            owner[wire_name] = deepcopy(owner[public_name])
            if not keep_public:
                del owner[public_name]
        return result

    monkeypatch.setattr(schema.PackingGroupBoxes, "model_dump", corrupt_dump)
    assert_rejected_unchanged(response())


@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize("value", [None, [], False, "private-root-sentinel"])
def test_both_json_dumps_reject_nonobject_roots(
    monkeypatch: pytest.MonkeyPatch,
    by_alias: bool,
    value: bool | list[object] | str | None,
) -> None:
    original_dump = schema.PackingGroupBoxes.model_dump

    def corrupt_dump(self, **kwargs: object) -> object:
        return (
            value
            if kwargs.get("by_alias", False) == by_alias
            else original_dump(self, **kwargs)
        )

    monkeypatch.setattr(schema.PackingGroupBoxes, "model_dump", corrupt_dump)
    assert "private-root-sentinel" not in str(assert_rejected_unchanged(response()))


@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize("path,key,value", CONTAINER_MUTATIONS)
def test_both_json_dumps_preserve_containers_and_element_coverage(
    monkeypatch: pytest.MonkeyPatch, by_alias: bool, path: tuple[int | str, ...], key: str, value: list[dict[str, object]] | tuple[()] | None
) -> None:
    original_dump = schema.PackingGroupBoxes.model_dump

    def corrupt_dump(self, **kwargs: object) -> dict[str, object]:
        result = original_dump(self, **kwargs)
        if kwargs.get("by_alias", False) == by_alias:
            at(result, path)[key] = value
        return result

    monkeypatch.setattr(schema.PackingGroupBoxes, "model_dump", corrupt_dump)
    assert_rejected_unchanged(response())


@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize("path", ORDER_PATHS)
@pytest.mark.parametrize("mutate_state", [False, True])
def test_serialized_order_cannot_change_or_be_masked_by_mutating_parsed_state(
    monkeypatch: pytest.MonkeyPatch, by_alias: bool, path: tuple[int | str, ...], mutate_state: bool
) -> None:
    original_dump = schema.PackingGroupBoxes.model_dump

    def corrupt_dump(self, **kwargs: object) -> dict[str, object]:
        if kwargs.get("by_alias", False) == by_alias and mutate_state:
            at(self, path).reverse()
        result = original_dump(self, **kwargs)
        if kwargs.get("by_alias", False) == by_alias and not mutate_state:
            at(result, path).reverse()
        return result

    monkeypatch.setattr(schema.PackingGroupBoxes, "model_dump", corrupt_dump)
    assert_rejected_unchanged(response())


@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize("location,key,value", SCALAR_MUTATIONS)
def test_serializers_cannot_mutate_parsed_fields_to_mask_loss(
    monkeypatch: pytest.MonkeyPatch, by_alias: bool, location: str, key: str, value: bool | str | None
) -> None:
    original_dump = schema.PackingGroupBoxes.model_dump

    def corrupt_dump(self, **kwargs: object) -> dict[str, object]:
        if kwargs.get("by_alias", False) == by_alias:
            setattr(at(self, PUBLIC_PATHS[location]), key, value)
        return original_dump(self, **kwargs)

    monkeypatch.setattr(schema.PackingGroupBoxes, "model_dump", corrupt_dump)
    assert "private-value-sentinel" not in str(assert_rejected_unchanged(response()))


@pytest.mark.parametrize("operation", ["parse", "dump", "mutate-state"])
def test_later_products_are_compared_even_when_array_lengths_are_unchanged(
    monkeypatch: pytest.MonkeyPatch, operation: str
) -> None:
    original_validate = schema.PackingGroupBoxes.model_validate
    original_dump = schema.PackingGroupBoxes.model_dump
    path = ("data", 1, "boxes", 1, "items", 1)

    def corrupt_parse(cls, raw: object, **kwargs: object) -> schema.PackingGroupBoxes:
        parsed = original_validate(raw, **kwargs)
        at(parsed, path).msku = "private-later-sentinel"
        return parsed

    def corrupt_dump(self, **kwargs: object) -> dict[str, object]:
        if operation == "mutate-state":
            at(self, path).msku = "private-later-sentinel"
        result = original_dump(self, **kwargs)
        at(result, path)["msku"] = "private-later-sentinel"
        return result

    monkeypatch.setattr(
        schema.PackingGroupBoxes,
        "model_validate" if operation == "parse" else "model_dump",
        classmethod(corrupt_parse) if operation == "parse" else corrupt_dump,
    )
    assert "private-later-sentinel" not in str(assert_rejected_unchanged(response()))


@pytest.mark.parametrize(
    "value",
    [
        float("inf"),
        float("-inf"),
        float("nan"),
        ("private-json-sentinel",),
        {1: "private-json-sentinel"},
        {"private-json-sentinel"},
    ],
)
@pytest.mark.parametrize("operation", ["wire", "dump"])
def test_opaque_error_lists_cannot_hide_nonstandard_json(
    monkeypatch: pytest.MonkeyPatch,
    operation: str,
    value: dict[int, str] | float | set[str] | tuple[str],
) -> None:
    raw = response()
    if operation == "wire":
        raw["errorDetails"] = [value]
    else:
        original_dump = schema.PackingGroupBoxes.model_dump

        def corrupt_dump(self, **kwargs: object) -> dict[str, object]:
            result = original_dump(self, **kwargs)
            result["errors"] = [value]
            return result

        monkeypatch.setattr(schema.PackingGroupBoxes, "model_dump", corrupt_dump)
    with pytest.raises(ContractError) as caught:
        validate(raw)
    assert caught.value.status == "difference" and "private-json-sentinel" not in str(
        caught.value
    )


def test_schema_validation_errors_use_complete_original_wire_paths_and_hide_values() -> None:
    raw = response()
    wire(raw, "product")["quantityInBox"] = "private-quantity-sentinel"
    error = assert_rejected_unchanged(raw)
    assert (
        "$.data.packingGroupList[0].shipmentPackingList[0].productList[0].quantityInBox"
        in str(error)
    )
    assert "private-quantity-sentinel" not in str(error)


@pytest.mark.parametrize("operation", ["parse", "dump"])
def test_unexpected_sdk_exceptions_are_safe_without_original_inputs(
    monkeypatch: pytest.MonkeyPatch, operation: str
) -> None:
    def fail(*args: object, **kwargs: object) -> NoReturn:
        raise RuntimeError("private-sdk-sentinel")

    monkeypatch.setattr(
        schema.PackingGroupBoxes,
        "model_validate" if operation == "parse" else "model_dump",
        fail,
    )
    error = assert_rejected_unchanged(response())
    assert "RuntimeError" in str(error) and "private-sdk-sentinel" not in str(error)


@pytest.mark.parametrize("model", [schema.PackingGroups, schema.PackingGroupWithBoxes, None])
def test_entrypoint_accepts_only_the_exact_response_model(model: type[BaseModel] | None) -> None:
    with pytest.raises(ContractError) as caught:
        validate(response(), model)
    assert caught.value.status == "input_error"


def test_subclasses_cannot_extend_the_approved_response_contract() -> None:
    class SyntheticOnlyPackingGroupBoxes(schema.PackingGroupBoxes):
        pass

    with pytest.raises(ContractError) as caught:
        validate(response(), SyntheticOnlyPackingGroupBoxes)
    assert caught.value.status == "input_error"


@pytest.mark.parametrize(
    "scenario", ["empty_expected", "private-scenario-sentinel", "", False, 0, [], {}]
)
def test_unknown_scenarios_raise_safe_input_errors(
    scenario: bool | dict[str, object] | int | list[object] | str,
) -> None:
    error = assert_rejected_unchanged(
        response(), scenario=scenario, status="input_error"
    )
    assert "private-scenario-sentinel" not in str(error)


@pytest.mark.parametrize("raw", [None, [], "private-nonobject-sentinel", False, 0])
def test_nonobject_responses_raise_safe_contract_errors(raw: bool | int | list[object] | str | None) -> None:
    assert "private-nonobject-sentinel" not in str(assert_rejected_unchanged(raw))
