"""StaPlanDetail 严格原文契约的 synthetic 反例；不读取私有响应或凭据。"""
from __future__ import annotations

from typing import NoReturn
from pydantic import BaseModel
from copy import deepcopy
import json

import pytest

from lingxingapi.fba import schema
from fba_sta_plan_detail_contract import validate_sta_plan_detail_response
from response_contract import ContractError


ROOT_KEYS = ("code", "message", "errorDetails", "requestId", "responseTime", "data")
DETAIL_KEYS = (
    "inboundPlanId", "planName", "status", "positionType", "gmtCreate", "gmtModified",
    "planCreateTime", "planUpdateTime", "shipmentList", "addressVO", "productList",
)
ADDRESS_KEYS = (
    "countryCode", "countryName", "stateOrProvinceCode", "city", "addressLine1",
    "addressLine2", "postalCode", "shipperName", "email", "phoneNumber",
)
SHIPMENT_KEYS = ("shipmentId", "shipmentConfirmationId", "status", "pickUpId", "freightBillNumber")
ITEM_KEYS = (
    "asin", "parentAsin", "msku", "sku", "fnsku", "productName", "title", "url",
    "prepOwner", "labelOwner", "expiration", "quantity",
)
ALIASES = (
    ("detail", "inboundPlanId", "inbound_plan_id"),
    ("detail", "planName", "plan_name"),
    ("detail", "positionType", "position_type"),
    ("detail", "gmtCreate", "create_time"),
    ("detail", "gmtModified", "update_time"),
    ("detail", "planCreateTime", "plan_create_time"),
    ("detail", "planUpdateTime", "plan_update_time"),
    ("detail", "shipmentList", "shipments"),
    ("detail", "addressVO", "shipment_address"),
    ("detail", "productList", "items"),
    ("address", "countryCode", "country_code"),
    ("address", "countryName", "country"),
    ("address", "stateOrProvinceCode", "state"),
    ("address", "addressLine1", "address_line1"),
    ("address", "addressLine2", "address_line2"),
    ("address", "postalCode", "postcode"),
    ("address", "shipperName", "shipper_name"),
    ("address", "phoneNumber", "phone"),
    ("shipment", "shipmentId", "shipment_id"),
    ("shipment", "shipmentConfirmationId", "shipment_confirmation_id"),
    ("shipment", "status", "shipment_status"),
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
)
NULLABLE_STRINGS = (
    ("address", "addressLine2"),
    ("shipment", "pickUpId"), ("shipment", "freightBillNumber"),
    *(("item", key) for key in ITEM_KEYS if key != "quantity"),
)


def response() -> dict[str, object]:
    """所有内容均为明确虚构的 synthetic-only 值，不是脱敏后的真实样本。"""
    return {
        "code": 0,
        "message": "synthetic-only-success",
        "errorDetails": None,
        "requestId": "synthetic-only-request",
        "request_id": "synthetic-only-request",
        "responseTime": "2001-05-07T12:35:00",
        "response_time": "2001-05-07T12:35:00",
        "data": {
            "inboundPlanId": "synthetic-only-plan",
            "planName": "synthetic-only-plan-name",
            "status": "ACTIVE",
            "positionType": "2",
            "gmtCreate": "2001-05-07 12:00",
            "gmtModified": "2001-05-07 12:30",
            "planCreateTime": "2001-05-07 12:01",
            "planUpdateTime": "2001-05-07 12:29",
            "shipmentList": [{
                "shipmentId": "synthetic-only-shipment",
                "shipmentConfirmationId": "synthetic-only-confirmation",
                "status": "synthetic-only-shipment-status",
                "pickUpId": None,
                "freightBillNumber": None,
            }],
            "addressVO": {
                "countryCode": "SY",
                "countryName": "synthetic-only-country",
                "stateOrProvinceCode": "synthetic-only-state",
                "city": "synthetic-only-city",
                "addressLine1": "synthetic-only-address-line-1",
                "addressLine2": "synthetic-only-address-line-2",
                "postalCode": "synthetic-only-postcode",
                "shipperName": "synthetic-only-shipper",
                "email": "synthetic-only@example.invalid",
                "phoneNumber": "synthetic-only-phone",
            },
            "productList": [{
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
        },
    }


def target(raw: dict[str, object], location: str) -> dict[str, str]:
    detail = raw["data"]
    return {
        "root": raw, "detail": detail, "address": detail["addressVO"],
        "shipment": detail["shipmentList"][0], "item": detail["productList"][0],
    }[location]


def assert_rejected_unchanged(
    raw: dict[str, object],
    *,
    scenario: str | None=None,
    status: str="difference",
) -> ContractError:
    before = deepcopy(raw)
    encoded = json.dumps(raw, ensure_ascii=False)
    with pytest.raises(ContractError) as caught:
        validate_sta_plan_detail_response(raw, scenario=scenario)
    assert caught.value.status == status
    assert raw == before
    assert json.dumps(raw, ensure_ascii=False) == encoded
    return caught.value


@pytest.mark.parametrize("position_type", ["1", "2"])
def test_complete_wire_uses_the_real_sdk_and_preserves_raw_and_public_shape(position_type: str) -> None:
    raw = response()
    raw["data"]["positionType"] = position_type
    before = deepcopy(raw)
    encoded = json.dumps(raw, ensure_ascii=False)

    parsed = validate_sta_plan_detail_response(raw)

    assert type(parsed) is schema.StaPlanDetailData
    assert type(parsed.data) is schema.StaPlanDetail
    assert type(parsed.data.shipment_address) is schema.StaPlanAddress
    assert type(parsed.data.shipments[0]) is schema.StaPlanShipment
    assert type(parsed.data.items[0]) is schema.StaPlanItem
    assert type(parsed.response_count) is type(parsed.total_count) is int
    assert parsed.response_count == parsed.total_count == 1
    assert type(parsed.data.position_type) is str
    assert parsed.data.position_type == position_type
    assert parsed.errors == []
    assert parsed.data.shipments[0].pick_up_id == ""
    assert parsed.data.items[0].expiration_date == ""
    dumped = parsed.model_dump(mode="json")
    assert set(dumped) == {
        "code", "message", "errors", "request_id", "response_time",
        "response_count", "total_count", "data",
    }
    assert dumped == parsed.model_dump(mode="json", by_alias=True)
    assert dumped["data"]["items"][0]["item_qty"] == 7
    assert raw == before
    assert json.dumps(raw, ensure_ascii=False) == encoded


@pytest.mark.parametrize("copy_key", ["request_id", "response_time", "both"])
def test_equal_metadata_copies_are_optional(copy_key: str) -> None:
    raw = response()
    for key in ("request_id", "response_time") if copy_key == "both" else (copy_key,):
        del raw[key]
    assert validate_sta_plan_detail_response(raw).response_count == 1


@pytest.mark.parametrize("copy_key", ["request_id", "response_time"])
@pytest.mark.parametrize("value", [None, 0, False, [], {}, "synthetic-only-conflict"])
def test_metadata_copy_types_and_values_must_match_the_primary(
    copy_key: str,
    value: bool | dict[str, object] | int | list[object] | str | None,
) -> None:
    raw = response()
    raw[copy_key] = value
    assert copy_key in str(assert_rejected_unchanged(raw))


@pytest.mark.parametrize("key", ROOT_KEYS)
def test_every_primary_root_field_is_required_even_with_sdk_defaults_or_a_copy(key: str) -> None:
    raw = response()
    del raw[key]
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("key,value", [
    ("message", None), ("message", 1), ("message", False), ("message", []), ("message", {}),
    ("errorDetails", False), ("errorDetails", 0), ("errorDetails", "synthetic-only-error"), ("errorDetails", {}),
    ("requestId", None), ("requestId", 1), ("requestId", []),
    ("responseTime", None), ("responseTime", 1), ("responseTime", {}),
    ("data", None), ("data", []), ("data", "synthetic-only-detail"), ("data", False),
])
def test_invalid_root_types_are_rejected(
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


@pytest.mark.parametrize("code", [False, True, "0", "200", None, -1, 400, 0.0])
def test_non_success_or_coerced_business_codes_never_enter_the_success_schema(
    monkeypatch: pytest.MonkeyPatch,
    code: bool | float | int | str | None,
) -> None:
    raw = response()
    raw.update(code=code, data=None)
    calls = []

    def unexpected_parse(cls, value: object, **kwargs: object) -> NoReturn:
        calls.append(value)
        raise AssertionError("synthetic-only-success-schema-must-not-run")

    monkeypatch.setattr(schema.StaPlanDetailData, "model_validate", classmethod(unexpected_parse))
    error = assert_rejected_unchanged(raw)
    assert "$.code" in str(error)
    assert "$.data" not in str(error)
    assert calls == []


@pytest.mark.parametrize("errors", [None, [], ["synthetic-only-error"], [{"synthetic-only-key": [False, 0, None, "synthetic-only-value"]}]])
def test_synthetic_error_lists_only_prove_opaque_json_preservation(
    errors: list[dict[str, list[bool | int | str | None]] | str] | None,
) -> None:
    raw = response()
    raw["errorDetails"] = errors
    before = deepcopy(raw)
    parsed = validate_sta_plan_detail_response(raw)
    assert parsed.errors == ([] if errors is None else errors)
    assert raw == before


@pytest.mark.parametrize("location", ["root", "detail", "address", "shipment", "item"])
def test_unknown_fields_fail_at_every_wire_level_with_safe_paths(location: str) -> None:
    raw = response()
    target(raw, location)["private-unknown-key-sentinel"] = "private-unknown-value-sentinel"
    error = assert_rejected_unchanged(raw)
    assert "响应多字段" in str(error)
    assert "private-unknown-key-sentinel" not in str(error)
    assert "private-unknown-value-sentinel" not in str(error)


@pytest.mark.parametrize("location,wire_name,public_name", ALIASES)
@pytest.mark.parametrize("keep_wire_name", [False, True])
def test_public_dump_names_cannot_replace_or_duplicate_wire_aliases(
    location: str,
    wire_name: str,
    public_name: str,
    keep_wire_name: bool,
) -> None:
    raw = response()
    value = target(raw, location)
    value[public_name] = deepcopy(value[wire_name])
    if not keep_wire_name:
        del value[wire_name]
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("key", ["sid", "total", "total_count", "response_count", "errors", "error_details"])
def test_counts_and_other_public_names_are_not_extra_wire_fields(key: str) -> None:
    raw = response()
    raw[key] = 1
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("location,keys", [
    ("detail", DETAIL_KEYS), ("address", ADDRESS_KEYS),
    ("shipment", SHIPMENT_KEYS), ("item", ITEM_KEYS),
])
def test_every_field_is_required_including_nullable_fields_and_shipment_status(
    location: str,
    keys: tuple[str, ...],
) -> None:
    for key in keys:
        raw = response()
        del target(raw, location)[key]
        error = assert_rejected_unchanged(raw)
        assert key in str(error)


@pytest.mark.parametrize("location,keys", [
    ("detail", DETAIL_KEYS), ("address", ADDRESS_KEYS),
    ("shipment", SHIPMENT_KEYS), ("item", ITEM_KEYS),
])
def test_wrong_field_types_never_receive_empty_shipment_exceptions(
    location: str,
    keys: tuple[str, ...],
) -> None:
    for key in keys:
        raw = response()
        target(raw, location)[key] = {}
        assert_rejected_unchanged(raw)


@pytest.mark.parametrize("location,key", NULLABLE_STRINGS)
@pytest.mark.parametrize("value", [None, "", "synthetic-only-nonempty-value"])
def test_only_existing_sdk_nullable_string_semantics_are_retained(
    location: str,
    key: str,
    value: str | None,
) -> None:
    raw = response()
    target(raw, location)[key] = value
    before = deepcopy(raw)
    parsed = validate_sta_plan_detail_response(raw)
    assert parsed.response_count == 1
    assert raw == before


@pytest.mark.parametrize("location,key", NULLABLE_STRINGS)
@pytest.mark.parametrize("value", [False, 0, 1, 1.0, [], {}])
def test_nullable_strings_do_not_accept_other_scalar_or_container_types(
    location: str,
    key: str,
    value: bool | dict[str, object] | float | int | list[object],
) -> None:
    raw = response()
    target(raw, location)[key] = value
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("location,keys", [
    ("detail", DETAIL_KEYS[:8]),
    ("address", tuple(key for key in ADDRESS_KEYS if key != "addressLine2")),
    ("shipment", ("shipmentId", "shipmentConfirmationId", "status")),
])
def test_ordinary_strings_cannot_become_null(location: str, keys: tuple[str, ...]) -> None:
    for key in keys:
        raw = response()
        target(raw, location)[key] = None
        assert_rejected_unchanged(raw)


@pytest.mark.parametrize("value", [False, True, "7", "007", 7.0, 7.5, None, [], {}])
def test_product_quantity_is_a_strict_integer_without_boolean_or_numeric_conversion(
    value: bool | dict[str, object] | float | list[object] | str | None,
) -> None:
    raw = response()
    target(raw, "item")["quantity"] = value
    error = assert_rejected_unchanged(raw)
    assert "$.data.productList[0].quantity" in str(error)


@pytest.mark.parametrize("value", [0, -1, 9])
def test_integer_quantities_keep_the_existing_sdk_value_semantics(value: int) -> None:
    raw = response()
    target(raw, "item")["quantity"] = value
    assert validate_sta_plan_detail_response(raw).data.items[0].item_qty == value


def test_empty_shipment_list_retains_structure_and_does_not_claim_element_coverage() -> None:
    raw = response()
    raw["data"]["shipmentList"] = []
    before = deepcopy(raw)
    parsed = validate_sta_plan_detail_response(raw)
    assert parsed.data.shipments == []
    assert parsed.response_count == parsed.total_count == 1
    assert raw == before


@pytest.mark.parametrize("key", ["shipmentList", "productList"])
@pytest.mark.parametrize("value", [None, {}, "synthetic-only-list", False, 0, [None], [[]], [{}]])
def test_empty_shipment_allowance_never_covers_null_nonlists_or_unmodeled_elements(
    key: str,
    value: object,
) -> None:
    raw = response()
    raw["data"][key] = value
    assert_rejected_unchanged(raw)


@pytest.mark.parametrize("empty_shipments", [False, True])
def test_empty_products_are_an_explicit_coverage_gap(empty_shipments: bool) -> None:
    raw = response()
    raw["data"]["productList"] = []
    if empty_shipments:
        raw["data"]["shipmentList"] = []
    error = assert_rejected_unchanged(raw, status="coverage")
    assert "$.data.productList" in str(error)


def test_multiple_items_and_shipments_keep_order_and_duplicate_multiplicity() -> None:
    raw = response()
    for key in ("productList", "shipmentList"):
        raw["data"][key] *= 2
    parsed = validate_sta_plan_detail_response(raw)
    assert len(parsed.data.items) == len(parsed.data.shipments) == 2
    assert parsed.data.items[0] == parsed.data.items[1]
    assert parsed.data.shipments[0] == parsed.data.shipments[1]


@pytest.mark.parametrize("extra", [False, True])
def test_sdk_receives_a_complete_deep_copy_even_when_unknown_fields_fail(
    monkeypatch: pytest.MonkeyPatch,
    extra: bool,
) -> None:
    raw = response()
    if extra:
        raw["private-unknown-key-sentinel"] = "private-unknown-value-sentinel"
    before = deepcopy(raw)
    original_validate = schema.StaPlanDetailData.model_validate
    seen = []

    def inspect_copy(cls, value: dict[str, object], **kwargs: object) -> schema.StaPlanDetailData:
        assert value == before
        assert value is not raw
        assert value["data"] is not raw["data"]
        assert value["data"]["productList"] is not raw["data"]["productList"]
        seen.append(deepcopy(value))
        parsed = original_validate(value, **kwargs)
        value["data"]["productList"][0]["quantity"] = 99
        return parsed

    monkeypatch.setattr(schema.StaPlanDetailData, "model_validate", classmethod(inspect_copy))
    if extra:
        assert_rejected_unchanged(raw)
    else:
        validate_sta_plan_detail_response(raw)
    assert seen == [before]
    assert raw == before


def test_missing_wire_fields_are_never_fabricated_for_the_sdk(monkeypatch: pytest.MonkeyPatch) -> None:
    raw = response()
    del raw["data"]["shipmentList"][0]["status"]
    original_validate = schema.StaPlanDetailData.model_validate
    seen = []

    def inspect_missing(cls, value: dict[str, object], **kwargs: object) -> schema.PlacementOptions:
        seen.append("status" in value["data"]["shipmentList"][0])
        return original_validate(value, **kwargs)

    monkeypatch.setattr(schema.StaPlanDetailData, "model_validate", classmethod(inspect_missing))
    assert_rejected_unchanged(raw)
    assert seen == [False]


@pytest.mark.parametrize("corruption", [
    "code", "metadata", "errors", "count", "total", "count_bool", "total_bool", "detail_type",
    "quantity_value", "quantity_type", "position_type", "address_value", "nullable_default",
    "shipments_empty", "products_empty", "shipment_status", "item_order", "item_tuple",
])
def test_sdk_parse_changes_to_types_values_and_counts_require_contract_review(
    monkeypatch: pytest.MonkeyPatch,
    corruption: str,
) -> None:
    raw = response()
    raw["data"]["productList"].append({**deepcopy(target(raw, "item")), "msku": "synthetic-only-second-msku"})
    original_validate = schema.StaPlanDetailData.model_validate

    def corrupt_parse(cls, value: object, **kwargs: object) -> schema.StaPlanDetailData:
        parsed = original_validate(value, **kwargs)
        if corruption == "code":
            parsed.code = False
        elif corruption == "metadata":
            parsed.request_id = "private-invented-request-sentinel"
        elif corruption == "errors":
            parsed.errors = ["private-invented-error-sentinel"]
        elif corruption in {"count", "total", "count_bool", "total_bool"}:
            setattr(parsed, "total_count" if corruption.startswith("total") else "response_count", True if corruption.endswith("bool") else 2)
        elif corruption == "detail_type":
            parsed.data = {}
        elif corruption == "quantity_value":
            parsed.data.items[0].item_qty = 8
        elif corruption == "quantity_type":
            parsed.data.items[0].item_qty = "7"
        elif corruption == "position_type":
            parsed.data.position_type = 2
        elif corruption == "address_value":
            parsed.data.shipment_address.city = "private-invented-city-sentinel"
        elif corruption == "nullable_default":
            parsed.data.shipments[0].pick_up_id = None
        elif corruption == "shipments_empty":
            parsed.data.shipments = []
        elif corruption == "products_empty":
            parsed.data.items = []
        elif corruption == "shipment_status":
            parsed.data.shipments[0].shipment_status = "private-invented-status-sentinel"
        elif corruption == "item_order":
            parsed.data.items.reverse()
        elif corruption == "item_tuple":
            parsed.data.items = tuple(parsed.data.items)
        return parsed

    monkeypatch.setattr(schema.StaPlanDetailData, "model_validate", classmethod(corrupt_parse))
    error = assert_rejected_unchanged(raw)
    assert "private-invented" not in str(error)


@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize("corruption", [
    "missing", "unknown", "wire_alias", "count", "total_bool", "quantity_type", "quantity_value",
    "position_type", "address", "shipment_status", "metadata", "errors", "shipments_empty", "products_empty", "nan",
])
def test_both_json_dumps_are_checked_for_fields_types_values_and_json_compatibility(
    monkeypatch: pytest.MonkeyPatch,
    by_alias: bool,
    corruption: str,
) -> None:
    original_dump = schema.StaPlanDetailData.model_dump

    def corrupt_dump(self, **kwargs: object) -> dict[str, object]:
        value = original_dump(self, **kwargs)
        if kwargs.get("by_alias", False) == by_alias:
            if corruption == "missing":
                del value["data"]["items"][0]["asin"]
            elif corruption == "unknown":
                value["private-output-key-sentinel"] = "private-output-value-sentinel"
            elif corruption == "wire_alias":
                value["data"]["positionType"] = value["data"].pop("position_type")
            elif corruption == "count":
                value["response_count"] = 2
            elif corruption == "total_bool":
                value["total_count"] = True
            elif corruption == "quantity_type":
                value["data"]["items"][0]["item_qty"] = "7"
            elif corruption == "quantity_value":
                value["data"]["items"][0]["item_qty"] = 8
            elif corruption == "position_type":
                value["data"]["position_type"] = 2
            elif corruption == "address":
                value["data"]["shipment_address"]["city"] = "private-output-value-sentinel"
            elif corruption == "shipment_status":
                value["data"]["shipments"][0]["shipment_status"] = "private-output-value-sentinel"
            elif corruption == "metadata":
                value["request_id"] = "private-output-value-sentinel"
            elif corruption == "errors":
                value["errors"] = ["private-output-value-sentinel"]
            elif corruption == "shipments_empty":
                value["data"]["shipments"] = []
            elif corruption == "products_empty":
                value["data"]["items"] = []
            elif corruption == "nan":
                value["errors"] = [float("nan")]
        return value

    monkeypatch.setattr(schema.StaPlanDetailData, "model_dump", corrupt_dump)
    error = assert_rejected_unchanged(response())
    assert "private-output-key-sentinel" not in str(error)
    assert "private-output-value-sentinel" not in str(error)


@pytest.mark.parametrize("value", [float("inf"), float("-inf"), float("nan")])
def test_opaque_errors_cannot_hide_nonstandard_json_numbers(value: float) -> None:
    raw = response()
    raw["errorDetails"] = [value]
    with pytest.raises(ContractError) as caught:
        validate_sta_plan_detail_response(raw)
    assert caught.value.status == "difference"


@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize("corruption", ["root_null", "root_array", "detail_null", "address_null", "shipment_null", "item_null"])
def test_malformed_json_dump_shapes_raise_safe_contract_errors(
    monkeypatch: pytest.MonkeyPatch,
    by_alias: bool,
    corruption: str,
) -> None:
    original_dump = schema.StaPlanDetailData.model_dump

    def corrupt_dump(self, **kwargs: object) -> object:
        value = original_dump(self, **kwargs)
        if kwargs.get("by_alias", False) == by_alias:
            if corruption == "root_null":
                return None
            if corruption == "root_array":
                return []
            if corruption == "detail_null":
                value["data"] = None
            elif corruption == "address_null":
                value["data"]["shipment_address"] = None
            elif corruption == "shipment_null":
                value["data"]["shipments"] = [None]
            elif corruption == "item_null":
                value["data"]["items"] = [None]
        return value

    monkeypatch.setattr(schema.StaPlanDetailData, "model_dump", corrupt_dump)
    assert_rejected_unchanged(response())


@pytest.mark.parametrize("location,name", [("root", "request_id"), ("root", "data"), ("address", "address_line2"), ("item", "item_qty")])
def test_sdk_parse_cannot_remove_modeled_attributes_without_a_safe_contract_error(
    monkeypatch: pytest.MonkeyPatch,
    location: str,
    name: str,
) -> None:
    original_validate = schema.StaPlanDetailData.model_validate

    def remove_field(cls, value: dict[str, object], **kwargs: object) -> schema.StaPlanDetailData:
        parsed = original_validate(value, **kwargs)
        owner = {"root": parsed, "address": parsed.data.shipment_address, "item": parsed.data.items[0]}[location]
        delattr(owner, name)
        return parsed

    monkeypatch.setattr(schema.StaPlanDetailData, "model_validate", classmethod(remove_field))
    assert_rejected_unchanged(response())


def test_validation_error_paths_are_safe_and_do_not_include_invalid_values() -> None:
    raw = response()
    target(raw, "item")["quantity"] = "private-invalid-quantity-sentinel"
    error = assert_rejected_unchanged(raw)
    assert "$.data.productList[0].quantity" in str(error)
    assert "private-invalid-quantity-sentinel" not in str(error)


@pytest.mark.parametrize("operation", ["parse", "dump"])
def test_unexpected_sdk_exceptions_have_safe_diagnostics_without_inputs(
    monkeypatch: pytest.MonkeyPatch,
    operation: str,
) -> None:
    def fail(*args: object, **kwargs: object) -> NoReturn:
        raise RuntimeError("private-sdk-exception-sentinel")

    monkeypatch.setattr(schema.StaPlanDetailData, "model_validate" if operation == "parse" else "model_dump", fail)
    error = assert_rejected_unchanged(response())
    assert "RuntimeError" in str(error)
    assert "private-sdk-exception-sentinel" not in str(error)


@pytest.mark.parametrize("model", [schema.StaPlans, schema.StaPlanDetail, None])
def test_entrypoint_only_accepts_the_exact_detail_response_model(model: type[BaseModel] | None) -> None:
    with pytest.raises(ContractError) as caught:
        validate_sta_plan_detail_response(response(), model)
    assert caught.value.status == "input_error"


def test_subclasses_cannot_extend_the_approved_response_contract() -> None:
    class SyntheticOnlyDetail(schema.StaPlanDetailData):
        pass

    with pytest.raises(ContractError) as caught:
        validate_sta_plan_detail_response(response(), SyntheticOnlyDetail)
    assert caught.value.status == "input_error"


@pytest.mark.parametrize("scenario", ["empty_expected", "synthetic-only-unknown", "", False, 0])
def test_scenarios_cannot_grant_detail_contract_exceptions(scenario: bool | int | str) -> None:
    assert_rejected_unchanged(response(), scenario=scenario, status="input_error")


@pytest.mark.parametrize("raw", [None, [], "synthetic-only-nonobject", False, 0])
def test_nonobject_inputs_raise_safe_contract_errors(raw: bool | int | list[object] | str | None) -> None:
    assert_rejected_unchanged(raw)
