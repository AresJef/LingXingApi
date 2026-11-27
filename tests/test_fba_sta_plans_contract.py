"""StaPlans 专用契约的合成边界；不依赖私有响应、凭据或网络。"""
from __future__ import annotations

from pydantic import BaseModel
from copy import deepcopy
import importlib
import json

import pytest

from lingxingapi.fba import schema
from fba_sta_plans_contract import validate_sta_plans_response
from response_contract import ContractError, validate_response


ROOT_KEYS = ("code", "message", "errorDetails", "requestId", "responseTime", "data")
PAGE_KEYS = (
    "records", "total", "size", "current", "pages", "orders", "optimizeCountSql",
    "searchCount", "countId", "maxLimit",
)
PLAN_KEYS = (
    "sid", "inboundPlanId", "planName", "gmtCreate", "gmtModified", "status",
    "positionType", "shipmentList", "inboundPlanItemList", "planCreateTime", "planUpdateTime",
)
SHIPMENT_KEYS = ("shipmentId", "shipmentConfirmationId", "pickUpId", "freightBillNumber")
ITEM_KEYS = (
    "asin", "parentAsin", "msku", "sku", "fnsku", "productName", "title", "url",
    "prepOwner", "labelOwner", "expiration", "quantity",
)


def response() -> dict[str, object]:
    """所有标识均为明确虚构的 synthetic-only 值，不是脱敏真实样本。"""
    return {
        "code": 0,
        "message": "success",
        "errorDetails": None,
        "requestId": "synthetic-only-request",
        "request_id": "synthetic-only-request",
        "responseTime": "2001-05-07T12:35:00",
        "response_time": "2001-05-07T12:35:00",
        "data": {
            "records": [{
                "sid": 900000001,
                "inboundPlanId": "synthetic-only-plan",
                "planName": "synthetic-only-plan-name",
                "gmtCreate": "2001-05-07 12:00",
                "gmtModified": "2001-05-07 12:30",
                "status": "ACTIVE",
                "positionType": "2",
                "shipmentList": [{
                    "shipmentId": "synthetic-only-shipment",
                    "shipmentConfirmationId": "synthetic-only-confirmation",
                    "pickUpId": None,
                    "freightBillNumber": None,
                }],
                "inboundPlanItemList": [{
                    "asin": "synthetic-only-asin",
                    "parentAsin": "synthetic-only-parent-asin",
                    "msku": "synthetic-only-msku",
                    "sku": "synthetic-only-local-sku",
                    "fnsku": "synthetic-only-fnsku",
                    "productName": "synthetic-only-product",
                    "title": "synthetic-only-title",
                    "url": "https://synthetic.invalid/item.png",
                    "prepOwner": "SELLER",
                    "labelOwner": "SELLER",
                    "expiration": None,
                    "quantity": 7,
                }],
                "planCreateTime": "2001-05-07 12:01",
                "planUpdateTime": "2001-05-07 12:29",
            }],
            "total": 9,
            "size": 4,
            "current": 1,
            "pages": 3,
            "orders": [],
            "optimizeCountSql": True,
            "searchCount": True,
            "countId": None,
            "maxLimit": None,
        },
    }


def empty_response(*, total: int=0, current: int=4) -> dict[str, object]:
    raw = response()
    raw["data"].update(records=[], total=total, current=current, pages=0)
    return raw


def assert_rejected_unchanged(
    raw: dict[str, object],
    *,
    scenario: str | None=None,
    status: str="difference",
) -> ContractError:
    before = deepcopy(raw)
    encoded = json.dumps(raw, ensure_ascii=False)
    with pytest.raises(ContractError) as caught:
        validate_sta_plans_response(raw, scenario=scenario)
    assert caught.value.status == status
    assert raw == before
    assert json.dumps(raw, ensure_ascii=False) == encoded
    return caught.value


def test_complete_wire_response_uses_actual_sdk_and_preserves_raw_and_public_shape() -> None:
    raw = response()
    before = deepcopy(raw)
    encoded = json.dumps(raw, ensure_ascii=False)

    parsed = validate_sta_plans_response(raw)

    assert type(parsed) is schema.StaPlans
    assert parsed.response_count == 1
    assert parsed.total_count == 9
    assert parsed.data[0].position_type == "2"
    assert parsed.data[0].shipments[0].shipment_status == ""
    assert parsed.data[0].shipments[0].pick_up_id == ""
    assert parsed.data[0].shipments[0].freight_bill_number == ""
    assert parsed.data[0].items[0].expiration_date == ""
    dumped = parsed.model_dump(mode="json")
    assert set(dumped) == {
        "code", "message", "errors", "request_id", "response_time",
        "response_count", "total_count", "data",
    }
    assert dumped == parsed.model_dump(mode="json", by_alias=True)
    assert dumped["data"][0]["items"][0]["item_qty"] == 7
    assert "records" not in dumped
    assert raw == before
    assert json.dumps(raw, ensure_ascii=False) == encoded


def test_generic_contract_keeps_rejecting_the_original_nested_wire_shape() -> None:
    raw = response()
    before = deepcopy(raw)
    with pytest.raises(ContractError):
        validate_response(raw, schema.StaPlans)
    assert raw == before


@pytest.mark.parametrize("copy_key", ["request_id", "response_time", "both"])
def test_equal_metadata_copies_are_optional(copy_key: str) -> None:
    raw = response()
    for key in ("request_id", "response_time") if copy_key == "both" else (copy_key,):
        del raw[key]
    before = deepcopy(raw)
    assert validate_sta_plans_response(raw).total_count == raw["data"]["total"]
    assert raw == before


@pytest.mark.parametrize("copy_key,value", [
    *(("request_id", value) for value in (None, 0, False, [], {}, "synthetic-only-conflict")),
    *(("response_time", value) for value in (None, 0, False, [], {})),
])
def test_metadata_copies_keep_types_and_request_id_equality(
    copy_key: str,
    value: bool | dict[str, object] | int | list[object] | str | None,
) -> None:
    raw = response()
    raw[copy_key] = value
    error = assert_rejected_unchanged(raw)
    assert any(copy_key in issue for issue in error.issues)


@pytest.mark.parametrize("value", ["2001-05-07T12:35:00.001", "synthetic-only-distinct-time", ""])
def test_distinct_response_time_strings_preserve_primary_time_and_business_output(value: str) -> None:
    raw = response()
    expected = validate_sta_plans_response(raw).model_dump(mode="json")
    raw["response_time"] = value
    before = deepcopy(raw)
    parsed = validate_sta_plans_response(raw)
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
        raw["request_id"] = "synthetic-only-conflict"
    elif difference == "errors":
        raw["errors"] = raw["errorDetails"]
    else:
        del raw["data"]["records"][0]["inboundPlanId"]
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("module_name,validator_name,helper_name,factory_name", [
    ("fba_sta_plan_detail_contract", "validate_sta_plan_detail_response", "test_fba_sta_plan_detail_contract", "response"),
    ("fba_packing_group_boxes_contract", "validate_packing_group_boxes_response", "packing_group_boxes_helpers", "response"),
    ("fba_placement_option_boxes_contract", "validate_placement_option_boxes_response", "placement_option_boxes_helpers", "response"),
    ("fba_shipment_transports_contract", "validate_shipment_transports_response", "shipment_transports_helpers", "synthetic_response"),
])
def test_distinct_time_copy_exception_does_not_apply_to_other_interfaces(
    module_name: str,
    validator_name: str,
    helper_name: str,
    factory_name: str,
) -> None:
    validate = getattr(importlib.import_module(module_name), validator_name)
    raw = getattr(importlib.import_module(helper_name), factory_name)()
    raw["response_time"] = raw["responseTime"]
    validate(raw)
    raw["response_time"] = raw["responseTime"] + ".001"
    before = deepcopy(raw)
    with pytest.raises(ContractError) as caught:
        validate(raw)
    assert any("$.response_time: 元信息副本" in issue for issue in caught.value.issues)
    assert raw == before


@pytest.mark.parametrize("key", ROOT_KEYS)
def test_every_primary_root_field_is_required_even_with_sdk_defaults_or_a_copy(key: str) -> None:
    raw = response()
    del raw[key]
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("key,value", [
    ("code", False), ("code", True), ("code", "0"), ("code", 1), ("code", None),
    ("message", None), ("message", 1), ("message", []), ("message", {}),
    ("errorDetails", False), ("errorDetails", "synthetic-only-error"), ("errorDetails", {}),
    ("requestId", None), ("requestId", 1), ("requestId", []),
    ("responseTime", None), ("responseTime", 1), ("responseTime", {}),
    ("data", None), ("data", []), ("data", "synthetic-only-page"),
])
def test_invalid_root_types_and_nonzero_business_codes_fail(
    key: str,
    value: bool | dict[str, object] | int | list[object] | str | None,
) -> None:
    raw = response()
    raw[key] = value
    if key == "requestId":
        raw["request_id"] = value
    if key == "responseTime":
        raw["response_time"] = value
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("errors", [None, [], ["synthetic-only-error"], [{"synthetic-only-key": "synthetic-only-value"}]])
def test_error_details_retains_existing_sdk_null_or_list_semantics(errors: list[dict[str, str] | str] | None) -> None:
    raw = response()
    raw["errorDetails"] = errors
    before = deepcopy(raw)
    assert validate_sta_plans_response(raw).errors == ([] if errors is None else errors)
    assert raw == before


@pytest.mark.parametrize("key", PAGE_KEYS)
def test_every_wire_pagination_field_is_required(key: str) -> None:
    raw = response()
    del raw["data"][key]
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("key", ["total", "size", "current", "pages"])
@pytest.mark.parametrize("value", [None, False, True, "4", 4.0, [], {}])
def test_pagination_counts_are_strict_json_integers_without_boolean_coercion(
    key: str,
    value: bool | dict[str, object] | float | list[object] | str | None,
) -> None:
    raw = response()
    raw["data"][key] = value
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("key", ["size", "current"])
def test_size_and_current_follow_existing_nonnegative_request_behavior(key: str) -> None:
    raw = response()
    raw["data"][key] = -1
    assert_rejected_unchanged(raw)


def test_zero_size_current_and_pages_do_not_gain_unapproved_global_pagination_rules() -> None:
    raw = response()
    raw["data"].update(size=0, current=0, pages=0)
    assert validate_sta_plans_response(raw).total_count == 9


@pytest.mark.parametrize("key,value", [
    ("orders", None), ("orders", {}), ("orders", "synthetic-only-order"),
    ("optimizeCountSql", False), ("optimizeCountSql", 1), ("optimizeCountSql", None),
    ("searchCount", False), ("searchCount", 1), ("searchCount", None),
    ("countId", ""), ("countId", 0), ("countId", False), ("countId", []),
    ("maxLimit", 0), ("maxLimit", False), ("maxLimit", ""), ("maxLimit", []),
])
def test_pagination_control_values_are_limited_to_the_exact_observed_contract(
    key: str,
    value: bool | dict[str, object] | int | list[object] | str | None,
) -> None:
    raw = response()
    raw["data"][key] = value
    assert_rejected_unchanged(raw)


def test_nonempty_orders_is_an_explicit_coverage_gap_without_ignoring_elements() -> None:
    raw = response()
    raw["data"]["orders"] = [{"synthetic-only-order-key": "synthetic-only-value"}]
    error = assert_rejected_unchanged(raw, status="coverage")
    assert any("$.data.orders" in issue for issue in error.issues)
    assert "synthetic-only-order-key" not in str(error)


@pytest.mark.parametrize("value", [None, {}, "synthetic-only-records", 1, [None], [[]]])
def test_records_requires_a_list_of_modeled_objects(
    value: dict[str, object] | int | list[list[object] | None] | str | None,
) -> None:
    raw = response()
    raw["data"]["records"] = value
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("location", ["root", "page", "plan", "shipment", "item"])
def test_unknown_fields_are_rejected_at_every_wire_level_with_safe_paths(location: str) -> None:
    raw = response()
    plan = raw["data"]["records"][0]
    target = {
        "root": raw, "page": raw["data"], "plan": plan,
        "shipment": plan["shipmentList"][0], "item": plan["inboundPlanItemList"][0],
    }[location]
    target["private-unknown-key-sentinel"] = "private-unknown-value-sentinel"
    error = assert_rejected_unchanged(raw)
    assert any("响应多字段" in issue for issue in error.issues)
    assert "private-unknown-key-sentinel" not in str(error)
    assert "private-unknown-value-sentinel" not in str(error)


@pytest.mark.parametrize("location,wire_name,public_name", [
    ("plan", "inboundPlanId", "inbound_plan_id"),
    ("plan", "planName", "plan_name"),
    ("plan", "gmtCreate", "create_time"),
    ("plan", "gmtModified", "update_time"),
    ("plan", "positionType", "position_type"),
    ("plan", "planCreateTime", "plan_create_time"),
    ("plan", "planUpdateTime", "plan_update_time"),
    ("plan", "shipmentList", "shipments"),
    ("plan", "inboundPlanItemList", "items"),
    ("shipment", "shipmentId", "shipment_id"),
    ("shipment", "shipmentConfirmationId", "shipment_confirmation_id"),
    ("shipment", "pickUpId", "pick_up_id"),
    ("shipment", "freightBillNumber", "freight_bill_number"),
    ("item", "parentAsin", "parent_asin"),
    ("item", "sku", "lsku"),
    ("item", "productName", "product_name"),
    ("item", "url", "thumbnail_url"),
    ("item", "prepOwner", "prep_owner"),
    ("item", "labelOwner", "label_owner"),
    ("item", "expiration", "expiration_date"),
    ("item", "quantity", "item_qty"),
])
@pytest.mark.parametrize("keep_wire_name", [False, True])
def test_public_dump_names_cannot_replace_or_duplicate_wire_aliases(
    location: str,
    wire_name: str,
    public_name: str,
    keep_wire_name: bool,
) -> None:
    raw = response()
    plan = raw["data"]["records"][0]
    target = {"plan": plan, "shipment": plan["shipmentList"][0], "item": plan["inboundPlanItemList"][0]}[location]
    target[public_name] = deepcopy(target[wire_name])
    if not keep_wire_name:
        del target[wire_name]
    assert_rejected_unchanged(raw)


def test_public_shipment_status_name_does_not_receive_the_missing_wire_status_exception() -> None:
    raw = response()
    raw["data"]["records"][0]["shipmentList"][0]["shipment_status"] = ""
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("key", ["total", "total_count", "response_count", "errors", "error_details"])
def test_public_count_and_error_names_are_not_additional_wire_root_fields(key: str) -> None:
    raw = response()
    raw[key] = 1
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("key", PLAN_KEYS)
def test_every_plan_wire_field_is_required(key: str) -> None:
    raw = response()
    del raw["data"]["records"][0][key]
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("key", SHIPMENT_KEYS)
def test_every_shipment_wire_field_except_the_approved_missing_status_is_required(key: str) -> None:
    raw = response()
    del raw["data"]["records"][0]["shipmentList"][0][key]
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("key", ITEM_KEYS)
def test_every_item_wire_field_is_required_including_nullable_fields(key: str) -> None:
    raw = response()
    del raw["data"]["records"][0]["inboundPlanItemList"][0][key]
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("key", PLAN_KEYS)
def test_invalid_plan_field_types_are_not_hidden_by_wrapper_exceptions(key: str) -> None:
    raw = response()
    raw["data"]["records"][0][key] = {}
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("key", SHIPMENT_KEYS)
def test_invalid_shipment_field_types_are_not_hidden_by_missing_status_exception(key: str) -> None:
    raw = response()
    raw["data"]["records"][0]["shipmentList"][0][key] = {}
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("key", ITEM_KEYS)
def test_invalid_item_field_types_are_rejected(key: str) -> None:
    raw = response()
    raw["data"]["records"][0]["inboundPlanItemList"][0][key] = {}
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("status", ["", "SYNTHETIC_ONLY_STATUS"])
def test_an_explicit_string_shipment_status_is_validated_and_retained(status: str) -> None:
    raw = response()
    raw["data"]["records"][0]["shipmentList"][0]["status"] = status
    parsed = validate_sta_plans_response(raw)
    assert parsed.data[0].shipments[0].shipment_status == status


@pytest.mark.parametrize("value", [None, False, 1, [], {}])
def test_an_explicit_invalid_shipment_status_does_not_receive_the_missing_field_exception(
    value: bool | dict[str, object] | int | list[object] | None,
) -> None:
    raw = response()
    raw["data"]["records"][0]["shipmentList"][0]["status"] = value
    error = assert_rejected_unchanged(raw)
    assert "$.data.records[0].shipmentList[0].status" in str(error)


def test_mixed_present_and_missing_shipment_statuses_are_checked_per_shipment() -> None:
    raw = response()
    shipments = raw["data"]["records"][0]["shipmentList"]
    shipments.append({**deepcopy(shipments[0]), "status": "SYNTHETIC_ONLY_STATUS"})
    before = deepcopy(raw)
    parsed = validate_sta_plans_response(raw)
    assert [shipment.shipment_status for shipment in parsed.data[0].shipments] == ["", "SYNTHETIC_ONLY_STATUS"]
    assert raw == before


@pytest.mark.parametrize("status", ["ACTIVE", "VOIDED"])
@pytest.mark.parametrize("key", ["shipmentList", "inboundPlanItemList"])
def test_empty_nested_lists_preserve_structure_while_collection_gate_owns_nonempty_coverage(
    status: str,
    key: str,
) -> None:
    raw = response()
    raw["data"]["records"][0]["status"] = status
    raw["data"]["records"][0][key] = []
    before = deepcopy(raw)
    parsed = validate_sta_plans_response(raw)
    assert parsed.data[0].shipments == [] if key == "shipmentList" else parsed.data[0].items == []
    assert raw == before


@pytest.mark.parametrize("key", ["shipmentList", "inboundPlanItemList"])
def test_null_nested_lists_are_invalid_even_when_empty_lists_are_allowed(key: str) -> None:
    raw = response()
    raw["data"]["records"][0][key] = None
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("key", ["inboundPlanId", "planName", "status", "positionType", "gmtCreate", "gmtModified", "planCreateTime", "planUpdateTime"])
def test_null_is_rejected_for_ordinary_plan_strings(key: str) -> None:
    raw = response()
    raw["data"]["records"][0][key] = None
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("key", ["shipmentId", "shipmentConfirmationId"])
def test_null_is_rejected_for_required_shipment_identifiers(key: str) -> None:
    raw = response()
    raw["data"]["records"][0]["shipmentList"][0][key] = None
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("value", [None, "", "synthetic-only-nonempty-value"])
def test_nullable_shipment_fields_and_expiration_follow_existing_sdk_string_conversion(value: str | None) -> None:
    raw = response()
    shipment = raw["data"]["records"][0]["shipmentList"][0]
    shipment["pickUpId"] = shipment["freightBillNumber"] = value
    raw["data"]["records"][0]["inboundPlanItemList"][0]["expiration"] = value
    before = deepcopy(raw)
    parsed = validate_sta_plans_response(raw).data[0]
    expected = "" if value is None else value
    assert parsed.shipments[0].pick_up_id == expected
    assert parsed.shipments[0].freight_bill_number == expected
    assert parsed.items[0].expiration_date == expected
    assert raw == before


def test_existing_business_integer_conversions_run_through_the_real_schema() -> None:
    raw = response()
    raw["data"]["records"][0]["sid"] = "900000001"
    raw["data"]["records"][0]["inboundPlanItemList"][0]["quantity"] = "007"
    before = deepcopy(raw)
    parsed = validate_sta_plans_response(raw).data[0]
    assert type(parsed.sid) is type(parsed.items[0].item_qty) is int
    assert parsed.sid == 900000001
    assert parsed.items[0].item_qty == 7
    assert raw == before


@pytest.mark.parametrize("value", [None, "synthetic-only-invalid-count", 7.5, []])
def test_invalid_business_quantities_fail_without_mutating_raw(value: float | list[object] | str | None) -> None:
    raw = response()
    raw["data"]["records"][0]["inboundPlanItemList"][0]["quantity"] = value
    assert_rejected_unchanged(raw)


def test_outer_total_is_independent_of_response_count_and_must_survive_sdk_count_adjustment() -> None:
    raw = response()
    raw["data"]["total"] = 0
    error = assert_rejected_unchanged(raw)
    assert "$.data.total" in str(error)


def test_multiple_records_keep_order_multiplicity_and_derive_count_from_raw_length() -> None:
    raw = response()
    raw["data"]["records"] *= 2
    before = deepcopy(raw)
    parsed = validate_sta_plans_response(raw)
    assert parsed.response_count == 2
    assert parsed.total_count == 9
    assert parsed.data[0] == parsed.data[1]
    assert raw == before


@pytest.mark.parametrize("total", [0, 9])
def test_only_explicit_empty_scenario_accepts_empty_root_records_without_rewriting_total(total: int) -> None:
    raw = empty_response(total=total)
    assert_rejected_unchanged(raw, status="coverage")
    before = deepcopy(raw)
    parsed = validate_sta_plans_response(raw, scenario="empty_expected")
    assert parsed.response_count == 0
    assert parsed.total_count == total
    assert parsed.data == []
    assert raw == before


def test_empty_expected_must_actually_be_empty() -> None:
    assert_rejected_unchanged(response(), scenario="empty_expected")


@pytest.mark.parametrize("scenario", ["synthetic-only-unknown", "", False])
def test_unknown_scenarios_do_not_grant_contract_exceptions(scenario: bool | str) -> None:
    assert_rejected_unchanged(response(), scenario=scenario, status="input_error")


@pytest.mark.parametrize("key", ROOT_KEYS)
def test_empty_scenario_does_not_hide_missing_root_fields(key: str) -> None:
    raw = empty_response()
    del raw[key]
    assert_rejected_unchanged(raw, scenario="empty_expected")


@pytest.mark.parametrize("key", PAGE_KEYS)
def test_empty_scenario_does_not_hide_missing_pagination_fields(key: str) -> None:
    raw = empty_response()
    del raw["data"][key]
    assert_rejected_unchanged(raw, scenario="empty_expected")


@pytest.mark.parametrize("corruption", ["code", "message", "metadata_copy", "total", "size", "records", "unknown"])
def test_empty_scenario_does_not_suppress_wrong_types_or_unknown_fields(corruption: str) -> None:
    raw = empty_response()
    if corruption == "code":
        raw["code"] = False
    elif corruption == "message":
        raw["message"] = None
    elif corruption == "metadata_copy":
        raw["request_id"] = "synthetic-only-conflict"
    elif corruption == "total":
        raw["data"]["total"] = "0"
    elif corruption == "size":
        raw["data"]["size"] = False
    elif corruption == "records":
        raw["data"]["records"] = None
    elif corruption == "unknown":
        raw["data"]["synthetic-only-extra"] = None
    assert_rejected_unchanged(raw, scenario="empty_expected")


@pytest.mark.parametrize("model", [schema.StaPlan, schema.StaPlanDetailData, None])
def test_entrypoint_accepts_only_the_exact_sta_plans_response_model(model: type[BaseModel] | None) -> None:
    raw = response()
    before = deepcopy(raw)
    with pytest.raises(ContractError) as caught:
        validate_sta_plans_response(raw, model)
    assert caught.value.status == "input_error"
    assert raw == before


@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize("corruption", ["missing", "unknown", "count", "quantity_type", "blank_status", "metadata"])
def test_both_default_and_alias_json_dumps_are_checked_for_complete_fields_types_and_values(
    monkeypatch: pytest.MonkeyPatch,
    by_alias: bool,
    corruption: str,
) -> None:
    original_dump = schema.StaPlans.model_dump

    def corrupt_dump(self, **kwargs: object) -> dict[str, object]:
        value = original_dump(self, **kwargs)
        if kwargs.get("by_alias", False) == by_alias:
            if corruption == "missing":
                del value["data"][0]["items"][0]["asin"]
            elif corruption == "unknown":
                value["private-output-key-sentinel"] = "private-output-value-sentinel"
            elif corruption == "count":
                value["response_count"] = 2
            elif corruption == "quantity_type":
                value["data"][0]["items"][0]["item_qty"] = "7"
            elif corruption == "blank_status":
                value["data"][0]["shipments"][0]["shipment_status"] = "synthetic-only-invented-status"
            elif corruption == "metadata":
                value["request_id"] = "synthetic-only-invented-request"
        return value

    monkeypatch.setattr(schema.StaPlans, "model_dump", corrupt_dump)
    error = assert_rejected_unchanged(response())
    assert "private-output-key-sentinel" not in str(error)
    assert "private-output-value-sentinel" not in str(error)


def test_schema_failure_diagnostic_does_not_include_invalid_business_values() -> None:
    raw = response()
    raw["data"]["records"][0]["inboundPlanItemList"][0]["quantity"] = "private-input-value-sentinel"
    error = assert_rejected_unchanged(raw)
    assert "private-input-value-sentinel" not in str(error)
    assert "$.data.records[0].inboundPlanItemList[0].quantity" in str(error)


def test_changed_sdk_default_for_missing_status_requires_contract_review(monkeypatch: pytest.MonkeyPatch) -> None:
    original_validate = schema.StaPlans.model_validate

    def changed_default(cls, value: dict[str, object], **kwargs: object) -> schema.StaPlans:
        parsed = original_validate(value, **kwargs)
        parsed.data[0].shipments[0].shipment_status = "synthetic-only-changed-default"
        return parsed

    monkeypatch.setattr(schema.StaPlans, "model_validate", classmethod(changed_default))
    error = assert_rejected_unchanged(response())
    assert "$.data.records[0].shipmentList[0].status" in str(error)


@pytest.mark.parametrize("raw", [None, [], "synthetic-only-nonobject", False, 0])
def test_nonobject_raw_inputs_raise_safe_contract_errors(raw: bool | int | list[object] | str | None) -> None:
    assert_rejected_unchanged(raw)
