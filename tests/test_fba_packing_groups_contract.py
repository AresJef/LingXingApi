"""PackingGroups synthetic 契约反例；不读取真实响应、凭据或网络。"""
from __future__ import annotations

from typing import NoReturn
from pydantic import BaseModel
from copy import deepcopy
import json

import pytest

from lingxingapi.fba import schema
from fba_packing_groups_contract import validate_packing_groups_response
from response_contract import ContractError


ROOT_KEYS = ("code", "message", "errorDetails", "requestId", "responseTime", "data")
DATA_KEYS = ("inboundPlanId", "packingGroupList")
GROUP_KEYS = ("packingGroupId", "packingGroupItemList")
ITEM_KEYS = (
    "asin", "parentAsin", "msku", "sku", "fnsku", "productName", "title", "url",
    "prepOwner", "labelOwner", "expiration", "quantity",
)
ALIASES = (
    ("group", "packingGroupId", "packing_group_id"),
    ("group", "packingGroupItemList", "items"),
    ("item", "parentAsin", "parent_asin"), ("item", "sku", "lsku"),
    ("item", "productName", "product_name"), ("item", "url", "thumbnail_url"),
    ("item", "prepOwner", "prep_owner"), ("item", "labelOwner", "label_owner"),
    ("item", "expiration", "expiration_date"), ("item", "quantity", "item_qty"),
)
EMPTY_SCENARIO = "empty-packing-groups"


def response() -> dict[str, object]:
    """明确虚构的 synthetic-only 值；非脱敏真实样本，不证明真实元素覆盖。"""
    return {
        "code": 0, "message": "synthetic-only-success", "errorDetails": None,
        "requestId": "synthetic-only-request", "request_id": "synthetic-only-request",
        "responseTime": "2001-05-07T12:35:00", "response_time": "2001-05-07T12:35:00",
        "data": {
            "inboundPlanId": "synthetic-only-plan",
            "packingGroupList": [
                {
                    "packingGroupId": f"synthetic-only-group-{group_index}",
                    "packingGroupItemList": [
                        {
                            "asin": "synthetic-only-asin", "parentAsin": "synthetic-only-parent",
                            "msku": f"synthetic-only-msku-{group_index}-{item_index}",
                            "sku": "synthetic-only-local-sku", "fnsku": "synthetic-only-fnsku",
                            "productName": "synthetic-only-product", "title": "synthetic-only-title",
                            "url": "https://synthetic.invalid/item.png", "prepOwner": "SELLER",
                            "labelOwner": "SELLER", "expiration": None, "quantity": 7,
                        }
                        for item_index in range(2)
                    ],
                }
                for group_index in range(2)
            ],
        },
    }


def target(raw: dict[str, object], location: str) -> dict[str, object]:
    data = raw["data"]
    return {
        "root": raw, "data": data, "group": data["packingGroupList"][0],
        "item": data["packingGroupList"][0]["packingGroupItemList"][0],
    }[location]


def assert_rejected_unchanged(
    raw: dict[str, object],
    *,
    scenario: str | None=None,
    status: str="difference",
) -> ContractError:
    before, encoded = deepcopy(raw), json.dumps(raw, ensure_ascii=False)
    with pytest.raises(ContractError) as caught:
        validate_packing_groups_response(raw, scenario=scenario)
    assert caught.value.status == status
    assert raw == before
    assert json.dumps(raw, ensure_ascii=False) == encoded
    return caught.value


def test_complete_wire_uses_real_sdk_preserves_raw_and_keeps_flattened_public_shape() -> None:
    raw = response()
    before, encoded = deepcopy(raw), json.dumps(raw, ensure_ascii=False)

    parsed = validate_packing_groups_response(raw)

    assert type(parsed) is schema.PackingGroups
    assert type(parsed.data) is list
    assert type(parsed.response_count) is type(parsed.total_count) is int
    assert parsed.response_count == parsed.total_count == len(raw["data"]["packingGroupList"]) == 2
    assert parsed.errors == []
    for wire_group, group in zip(raw["data"]["packingGroupList"], parsed.data, strict=True):
        assert type(group) is schema.PackingGroup
        assert group.packing_group_id == wire_group["packingGroupId"]
        for wire_item, item in zip(wire_group["packingGroupItemList"], group.items, strict=True):
            assert type(item) is schema.StaPlanItem
            assert item.msku == wire_item["msku"]
            assert type(item.item_qty) is int and item.item_qty == 7
            assert item.expiration_date == ""
    dumped = parsed.model_dump(mode="json")
    assert set(dumped) == {
        "code", "message", "errors", "request_id", "response_time", "response_count", "total_count", "data",
    }
    assert set(dumped["data"][0]) == {"packing_group_id", "items"}
    assert set(dumped["data"][0]["items"][0]) == {
        "asin", "parent_asin", "msku", "lsku", "fnsku", "product_name", "title", "thumbnail_url",
        "prep_owner", "label_owner", "expiration_date", "item_qty",
    }
    assert dumped == parsed.model_dump(mode="json", by_alias=True)
    assert raw == before and json.dumps(raw, ensure_ascii=False) == encoded


@pytest.mark.parametrize("omit", [("request_id",), ("response_time",), ("request_id", "response_time")])
def test_matching_metadata_copies_are_optional(omit: tuple[str, ...]) -> None:
    raw = response()
    for key in omit:
        del raw[key]
    assert validate_packing_groups_response(raw).response_count == 2


@pytest.mark.parametrize("key,value", [
    *(("request_id", value) for value in (None, False, 0, [], {}, "private-copy-conflict-sentinel")),
    *(("response_time", value) for value in (None, False, 0, [], {})),
])
def test_metadata_copies_keep_types_and_request_id_equality(
    key: str,
    value: bool | dict[str, object] | int | list[object] | str | None,
) -> None:
    raw = response()
    raw[key] = value
    error = assert_rejected_unchanged(raw)
    assert key in str(error) and "private-copy-conflict-sentinel" not in str(error)


@pytest.mark.parametrize("value", ["2001-05-07T12:35:00.001", "synthetic-only-distinct-time", ""])
def test_distinct_response_time_strings_preserve_primary_time_and_business_output(value: str) -> None:
    raw = response()
    expected = validate_packing_groups_response(raw).model_dump(mode="json")
    raw["response_time"] = value
    before = deepcopy(raw)
    parsed = validate_packing_groups_response(raw)
    assert parsed.response_time == raw["responseTime"]
    for by_alias in (False, True):
        assert parsed.model_dump(mode="json", by_alias=by_alias) == expected
    assert raw == before


@pytest.mark.parametrize("keys", [("responseTime",), ("response_time",), ("responseTime", "response_time")])
@pytest.mark.parametrize("value", [None, 0, False])
def test_each_time_field_rejects_nonstring_values_even_when_both_copies_match(
    keys: tuple[str, ...],
    value: bool | int | None,
) -> None:
    raw = response()
    for key in keys:
        raw[key] = value
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("difference", ["request_id", "errors", "business"])
def test_distinct_times_do_not_waive_other_metadata_or_business_differences(difference: str) -> None:
    raw = response()
    raw["response_time"] = "2001-05-07T12:35:00.001"
    if difference == "request_id":
        raw["request_id"] = "private-copy-conflict-sentinel"
    elif difference == "errors":
        raw["errors"] = raw["errorDetails"]
    else:
        del raw["data"]["packingGroupList"][0]["packingGroupId"]
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("location,keys", [
    ("root", ROOT_KEYS), ("data", DATA_KEYS), ("group", GROUP_KEYS), ("item", ITEM_KEYS),
])
def test_all_wire_fields_are_required_including_context_and_nullable_fields(
    location: str,
    keys: tuple[str, ...],
) -> None:
    for key in keys:
        raw = response()
        del target(raw, location)[key]
        assert key in str(assert_rejected_unchanged(raw))


@pytest.mark.parametrize("location", ["root", "data", "group", "item"])
def test_unknown_fields_fail_at_each_wire_level_without_showing_private_keys_or_values(location: str) -> None:
    raw = response()
    target(raw, location)["private-unknown-key-sentinel"] = "private-unknown-value-sentinel"
    error = assert_rejected_unchanged(raw)
    assert "响应多字段" in str(error)
    assert "private-unknown" not in str(error)


@pytest.mark.parametrize("location,wire_name,public_name", ALIASES)
@pytest.mark.parametrize("keep_wire", [False, True])
def test_public_names_cannot_replace_or_duplicate_wire_aliases(
    location: str,
    wire_name: str,
    public_name: str,
    keep_wire: bool,
) -> None:
    raw = response()
    value = target(raw, location)
    value[public_name] = deepcopy(value[wire_name])
    if not keep_wire:
        del value[wire_name]
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("key", ["total", "total_count", "response_count", "errors", "error_details", "sid"])
def test_derived_counts_and_other_public_names_are_not_extra_root_wire_fields(key: str) -> None:
    raw = response()
    raw[key] = 0
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("key,value", [
    ("message", None), ("message", 0), ("message", False), ("message", []), ("message", {}),
    ("errorDetails", False), ("errorDetails", 0), ("errorDetails", "private-error-sentinel"), ("errorDetails", {}),
    ("requestId", None), ("requestId", 0), ("requestId", []),
    ("responseTime", None), ("responseTime", False), ("responseTime", {}),
    ("data", None), ("data", []), ("data", False), ("data", 0), ("data", "private-data-sentinel"),
])
def test_root_fields_keep_exact_json_types(
    key: str,
    value: bool | dict[str, object] | int | list[object] | str | None,
) -> None:
    raw = response()
    raw[key] = value
    if key in {"requestId", "responseTime"}:
        raw["request_id" if key == "requestId" else "response_time"] = value
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("location,key", [("data", "inboundPlanId"), ("group", "packingGroupId")])
@pytest.mark.parametrize("value", [None, False, 0, 1.0, [], {}])
def test_context_and_group_identifiers_are_strings_without_coercion(
    location: str,
    key: str,
    value: bool | dict[str, object] | float | int | list[object] | None,
) -> None:
    raw = response()
    target(raw, location)[key] = value
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("location,key", [("data", "packingGroupList"), ("group", "packingGroupItemList")])
@pytest.mark.parametrize("value", [None, False, 0, "private-list-sentinel", {}, [None], [[]], [{}]])
@pytest.mark.parametrize("scenario", [None, EMPTY_SCENARIO])
def test_empty_scenario_never_waives_invalid_arrays_or_elements(
    location: str,
    key: str,
    value: object,
    scenario: str | None,
) -> None:
    raw = response()
    target(raw, location)[key] = value
    assert_rejected_unchanged(raw, scenario=scenario)


@pytest.mark.parametrize("key", ITEM_KEYS[:-1])
@pytest.mark.parametrize("value", [None, "", "synthetic-only-value"])
def test_existing_nullable_item_string_semantics_are_preserved(key: str, value: str | None) -> None:
    raw = response()
    target(raw, "item")[key] = value
    assert validate_packing_groups_response(raw).response_count == 2


@pytest.mark.parametrize("key", ITEM_KEYS[:-1])
@pytest.mark.parametrize("value", [False, 0, 1, 1.0, [], {}])
def test_nullable_strings_reject_other_scalars_and_containers(
    key: str,
    value: bool | dict[str, object] | float | int | list[object],
) -> None:
    raw = response()
    target(raw, "item")[key] = value
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("value", [False, True, "7", "007", 7.0, 7.5, None, [], {}])
def test_quantity_requires_true_integer_without_boolean_or_numeric_conversion(
    value: bool | dict[str, object] | float | list[object] | str | None,
) -> None:
    raw = response()
    target(raw, "item")["quantity"] = value
    assert "$.data.packingGroupList[0].packingGroupItemList[0].quantity" in str(assert_rejected_unchanged(raw))


@pytest.mark.parametrize("value", [0, -1, 9])
def test_integer_quantities_keep_existing_sdk_value_semantics(value: int) -> None:
    raw = response()
    target(raw, "item")["quantity"] = value
    assert validate_packing_groups_response(raw).data[0].items[0].item_qty == value


@pytest.mark.parametrize("code", [False, True, "0", "200", None, -1, 400, 0.0])
def test_nonzero_or_coerced_business_codes_do_not_enter_success_schema(
    monkeypatch: pytest.MonkeyPatch,
    code: bool | float | int | str | None,
) -> None:
    raw, calls = response(), []
    raw.update(code=code, data=None)

    def unexpected_parse(cls, value: object, **kwargs: object) -> NoReturn:
        calls.append(value)
        raise AssertionError("private-success-schema-must-not-run")

    monkeypatch.setattr(schema.PackingGroups, "model_validate", classmethod(unexpected_parse))
    error = assert_rejected_unchanged(raw)
    assert "$.code" in str(error) and "$.data" not in str(error)
    assert calls == []


@pytest.mark.parametrize("errors", [None, [], ["synthetic-only-error"], [{"synthetic-only-key": [False, 0, None, "synthetic-only-value"]}]])
def test_error_details_keep_opaque_null_or_list_semantics_without_claiming_public_redaction(
    errors: list[dict[str, list[bool | int | str | None]] | str] | None,
) -> None:
    raw = response()
    raw["errorDetails"] = errors
    assert validate_packing_groups_response(raw).errors == ([] if errors is None else errors)


def test_default_empty_groups_report_only_container_coverage_gap() -> None:
    raw = response()
    raw["data"]["packingGroupList"] = []
    error = assert_rejected_unchanged(raw, status="coverage")
    assert error.issues == ("$.data.packingGroupList: 覆盖不足，空列表无法观察元素结构",)


def test_explicit_empty_groups_scenario_accepts_exact_empty_array_and_keeps_zero_counts() -> None:
    raw = response()
    raw["data"]["packingGroupList"] = []
    before = deepcopy(raw)
    parsed = validate_packing_groups_response(raw, scenario=EMPTY_SCENARIO)
    assert parsed.data == []
    assert type(parsed.response_count) is type(parsed.total_count) is int
    assert parsed.response_count == parsed.total_count == 0
    assert raw == before


def test_explicit_empty_groups_scenario_requires_the_raw_group_list_to_be_empty() -> None:
    error = assert_rejected_unchanged(response(), scenario=EMPTY_SCENARIO)
    assert "$.data.packingGroupList" in str(error)


@pytest.mark.parametrize("scenario", [None, EMPTY_SCENARIO])
def test_empty_items_cannot_use_empty_group_coverage_exception(scenario: str | None) -> None:
    raw = response()
    raw["data"]["packingGroupList"][1]["packingGroupItemList"] = []
    error = assert_rejected_unchanged(raw, scenario=scenario, status="coverage" if scenario is None else "difference")
    assert "$.data.packingGroupList[1].packingGroupItemList" in str(error)


@pytest.mark.parametrize("location,key", [("data", "inboundPlanId"), ("root", "requestId")])
def test_empty_group_exception_never_allows_missing_context_or_metadata(location: str, key: str) -> None:
    raw = response()
    raw["data"]["packingGroupList"] = []
    del (raw["data"] if location == "data" else raw)[key]
    assert_rejected_unchanged(raw, scenario=EMPTY_SCENARIO)


def test_groups_and_items_preserve_order_and_duplicate_multiplicity() -> None:
    raw = response()
    raw["data"]["packingGroupList"] *= 2
    raw["data"]["packingGroupList"][0]["packingGroupItemList"] *= 2
    parsed = validate_packing_groups_response(raw)
    assert parsed.response_count == parsed.total_count == 4
    assert parsed.data[0] == parsed.data[2]
    assert len(parsed.data[0].items) == 4
    assert parsed.data[0].items[0] == parsed.data[0].items[2]


@pytest.mark.parametrize("extra", [False, True])
def test_sdk_receives_complete_deepcopy_even_when_unknown_fields_fail(
    monkeypatch: pytest.MonkeyPatch,
    extra: bool,
) -> None:
    raw = response()
    raw["errorDetails"] = [{"synthetic-only-key": ["synthetic-only-value"]}]
    if extra:
        raw["private-unknown-key-sentinel"] = "private-unknown-value-sentinel"
    before, seen = deepcopy(raw), []
    original_validate = schema.PackingGroups.model_validate

    def inspect_copy(cls, value: dict[str, object], **kwargs: object) -> schema.PackingGroups:
        assert value == before and value is not raw
        assert value["data"] is not raw["data"]
        groups, errors = value["data"]["packingGroupList"], value["errorDetails"]
        assert groups is not raw["data"]["packingGroupList"]
        assert groups[0] is not raw["data"]["packingGroupList"][0]
        assert groups[0]["packingGroupItemList"] is not target(raw, "group")["packingGroupItemList"]
        assert groups[0]["packingGroupItemList"][0] is not target(raw, "item")
        assert errors is not raw["errorDetails"] and errors[0] is not raw["errorDetails"][0]
        seen.append(deepcopy(value))
        parsed = original_validate(value, **kwargs)
        groups[0]["packingGroupItemList"][0]["quantity"] = 99
        return parsed

    monkeypatch.setattr(schema.PackingGroups, "model_validate", classmethod(inspect_copy))
    if extra:
        assert_rejected_unchanged(raw)
    else:
        validate_packing_groups_response(raw)
    assert seen == [before] and raw == before


def test_missing_wire_context_is_not_fabricated_before_sdk_validation(monkeypatch: pytest.MonkeyPatch) -> None:
    raw, seen = response(), []
    del raw["data"]["inboundPlanId"]
    original_validate = schema.PackingGroups.model_validate

    def inspect_missing(cls, value: dict[str, object], **kwargs: object) -> schema.PlacementOptions:
        seen.append("inboundPlanId" in value["data"])
        return original_validate(value, **kwargs)

    monkeypatch.setattr(schema.PackingGroups, "model_validate", classmethod(inspect_missing))
    assert_rejected_unchanged(raw)
    assert seen == [False]


@pytest.mark.parametrize("corruption", [
    "root_type", "code", "message", "request_id", "response_time", "errors", "count", "total",
    "count_bool", "total_bool", "data_null", "data_tuple", "groups_empty", "group_type", "group_id",
    "group_order", "items_empty", "items_tuple", "item_type", "item_order", "quantity_value",
    "quantity_type", "quantity_bool", "nullable_default", "later_item_value",
])
def test_parsed_types_values_order_and_derived_counts_are_independently_checked(
    monkeypatch: pytest.MonkeyPatch,
    corruption: str,
) -> None:
    original_validate = schema.PackingGroups.model_validate

    def corrupt_parse(cls, value: object, **kwargs: object) -> schema.PackingGroups | None:
        parsed = original_validate(value, **kwargs)
        if corruption == "root_type":
            return None
        if corruption in {"code", "message", "request_id", "response_time", "errors"}:
            setattr(parsed, corruption, False if corruption == "code" else "private-parse-sentinel")
        elif corruption in {"count", "total", "count_bool", "total_bool"}:
            setattr(parsed, "total_count" if corruption.startswith("total") else "response_count", True if corruption.endswith("bool") else 3)
        elif corruption in {"data_null", "data_tuple", "groups_empty"}:
            parsed.data = {"data_null": None, "data_tuple": tuple(parsed.data), "groups_empty": []}[corruption]
        elif corruption == "group_type":
            parsed.data[0] = {}
        elif corruption == "group_id":
            parsed.data[0].packing_group_id = 0
        elif corruption == "group_order":
            parsed.data.reverse()
        elif corruption == "items_empty":
            parsed.data[0].items = []
        elif corruption == "items_tuple":
            parsed.data[0].items = tuple(parsed.data[0].items)
        elif corruption == "item_type":
            parsed.data[0].items[0] = {}
        elif corruption == "item_order":
            parsed.data[0].items.reverse()
        elif corruption.startswith("quantity"):
            parsed.data[0].items[0].item_qty = {"quantity_value": 8, "quantity_type": "7", "quantity_bool": True}[corruption]
        elif corruption == "nullable_default":
            parsed.data[0].items[0].expiration_date = None
        elif corruption == "later_item_value":
            parsed.data[1].items[1].msku = "private-parse-sentinel"
        return parsed

    monkeypatch.setattr(schema.PackingGroups, "model_validate", classmethod(corrupt_parse))
    assert "private-parse-sentinel" not in str(assert_rejected_unchanged(response()))


@pytest.mark.parametrize("location,name", [("root", "data"), ("root", "request_id"), ("group", "items"), ("item", "item_qty")])
def test_removed_parsed_attributes_raise_safe_contract_errors(
    monkeypatch: pytest.MonkeyPatch,
    location: str,
    name: str,
) -> None:
    original_validate = schema.PackingGroups.model_validate

    def remove_field(cls, value: dict[str, object], **kwargs: object) -> schema.PackingGroups:
        parsed = original_validate(value, **kwargs)
        owner = {"root": parsed, "group": parsed.data[0], "item": parsed.data[0].items[0]}[location]
        delattr(owner, name)
        return parsed

    monkeypatch.setattr(schema.PackingGroups, "model_validate", classmethod(remove_field))
    assert_rejected_unchanged(response())


@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize("corruption", [
    "root_null", "root_array", "data_null", "data_object", "group_null", "item_null", "unknown",
    "missing", "wire_alias", "code_bool", "count", "total_bool", "metadata", "errors", "groups_empty",
    "group_id", "group_order", "items_empty", "item_order", "quantity_value", "quantity_type",
    "quantity_bool", "later_item_value", "nan", "tuple",
])
def test_both_json_dumps_preserve_complete_fields_types_values_and_standard_json(
    monkeypatch: pytest.MonkeyPatch,
    by_alias: bool,
    corruption: str,
) -> None:
    original_dump = schema.PackingGroups.model_dump

    def corrupt_dump(self, **kwargs: object) -> object:
        value = original_dump(self, **kwargs)
        if kwargs.get("by_alias", False) != by_alias:
            return value
        if corruption == "root_null":
            return None
        if corruption == "root_array":
            return []
        if corruption in {"data_null", "data_object", "groups_empty"}:
            value["data"] = {"data_null": None, "data_object": {}, "groups_empty": []}[corruption]
        elif corruption == "group_null":
            value["data"][0] = None
        elif corruption == "item_null":
            value["data"][0]["items"][0] = None
        elif corruption == "unknown":
            value["private-output-key-sentinel"] = "private-output-value-sentinel"
        elif corruption == "missing":
            del value["data"][0]["items"][0]["asin"]
        elif corruption == "wire_alias":
            value["data"][0]["packingGroupId"] = value["data"][0].pop("packing_group_id")
        elif corruption in {"code_bool", "count", "total_bool", "metadata", "errors"}:
            key = {"code_bool": "code", "count": "response_count", "total_bool": "total_count", "metadata": "request_id", "errors": "errors"}[corruption]
            value[key] = {"code_bool": False, "count": 3, "total_bool": True, "metadata": "private-output-value-sentinel", "errors": ["private-output-value-sentinel"]}[corruption]
        elif corruption == "group_id":
            value["data"][0]["packing_group_id"] = "private-output-value-sentinel"
        elif corruption == "group_order":
            value["data"].reverse()
        elif corruption == "items_empty":
            value["data"][0]["items"] = []
        elif corruption == "item_order":
            value["data"][0]["items"].reverse()
        elif corruption.startswith("quantity"):
            value["data"][0]["items"][0]["item_qty"] = {"quantity_value": 8, "quantity_type": "7", "quantity_bool": True}[corruption]
        elif corruption == "later_item_value":
            value["data"][1]["items"][1]["msku"] = "private-output-value-sentinel"
        elif corruption in {"nan", "tuple"}:
            value["errors"] = [float("nan")] if corruption == "nan" else ("private-output-value-sentinel",)
        return value

    monkeypatch.setattr(schema.PackingGroups, "model_dump", corrupt_dump)
    assert "private-output" not in str(assert_rejected_unchanged(response()))


@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize("corruption", ["metadata", "count", "errors", "quantity", "group_order", "item_order"])
def test_serialization_cannot_change_the_parsed_state_and_mask_loss(
    monkeypatch: pytest.MonkeyPatch,
    by_alias: bool,
    corruption: str,
) -> None:
    original_dump = schema.PackingGroups.model_dump

    def mutate_then_dump(self, **kwargs: object) -> dict[str, object]:
        if kwargs.get("by_alias", False) == by_alias:
            if corruption == "metadata":
                self.request_id = "private-serializer-state-sentinel"
            elif corruption == "count":
                self.response_count = True
            elif corruption == "errors":
                self.errors = ["private-serializer-state-sentinel"]
            elif corruption == "quantity":
                self.data[1].items[1].item_qty = 8
            elif corruption == "group_order":
                self.data.reverse()
            elif corruption == "item_order":
                self.data[1].items.reverse()
        return original_dump(self, **kwargs)

    monkeypatch.setattr(schema.PackingGroups, "model_dump", mutate_then_dump)
    assert "private-serializer-state-sentinel" not in str(assert_rejected_unchanged(response()))


@pytest.mark.parametrize("value", [float("inf"), float("-inf"), float("nan"), ("private-json-sentinel",), {1: "private-json-sentinel"}, {"private-json-sentinel"}])
def test_opaque_error_lists_cannot_hide_nonstandard_json(
    value: dict[int, str] | float | set[str] | tuple[str],
) -> None:
    raw = response()
    raw["errorDetails"] = [value]
    with pytest.raises(ContractError) as caught:
        validate_packing_groups_response(raw)
    assert caught.value.status == "difference" and "private-json-sentinel" not in str(caught.value)


def test_schema_validation_errors_use_original_wire_paths_and_never_show_invalid_values() -> None:
    raw = response()
    target(raw, "item")["quantity"] = "private-invalid-quantity-sentinel"
    error = assert_rejected_unchanged(raw)
    assert "$.data.packingGroupList[0].packingGroupItemList[0].quantity" in str(error)
    assert "private-invalid-quantity-sentinel" not in str(error)


@pytest.mark.parametrize("operation", ["parse", "dump"])
def test_unexpected_sdk_exceptions_are_safe_without_original_inputs(
    monkeypatch: pytest.MonkeyPatch,
    operation: str,
) -> None:
    def fail(*args: object, **kwargs: object) -> NoReturn:
        raise RuntimeError("private-sdk-exception-sentinel")

    monkeypatch.setattr(schema.PackingGroups, "model_validate" if operation == "parse" else "model_dump", fail)
    error = assert_rejected_unchanged(response())
    assert "RuntimeError" in str(error) and "private-sdk-exception-sentinel" not in str(error)


@pytest.mark.parametrize("model", [schema.StaPlans, schema.PackingGroup, None])
def test_entrypoint_accepts_only_exact_packing_groups_response_model(model: type[BaseModel] | None) -> None:
    with pytest.raises(ContractError) as caught:
        validate_packing_groups_response(response(), model)
    assert caught.value.status == "input_error"


def test_subclasses_cannot_extend_the_approved_response_contract() -> None:
    class SyntheticOnlyPackingGroups(schema.PackingGroups):
        pass

    with pytest.raises(ContractError) as caught:
        validate_packing_groups_response(response(), SyntheticOnlyPackingGroups)
    assert caught.value.status == "input_error"


@pytest.mark.parametrize("scenario", ["empty_expected", "private-scenario-sentinel", "", False, 0, [], {}])
def test_unknown_scenarios_raise_safe_input_errors(
    scenario: bool | dict[str, object] | int | list[object] | str,
) -> None:
    error = assert_rejected_unchanged(response(), scenario=scenario, status="input_error")
    assert "private-scenario-sentinel" not in str(error)


@pytest.mark.parametrize("raw", [None, [], "private-nonobject-sentinel", False, 0])
def test_nonobject_responses_raise_safe_contract_errors(raw: bool | int | list[object] | str | None) -> None:
    assert "private-nonobject-sentinel" not in str(assert_rejected_unchanged(raw))
