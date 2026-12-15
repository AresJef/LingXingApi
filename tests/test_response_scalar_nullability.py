"""Response scalars have non-null public schemas, without rejecting accepted null input."""
from __future__ import annotations

from datetime import datetime

import pytest
from pydantic import BaseModel, TypeAdapter, ValidationError

from lingxingapi.ads import schema as ads
from lingxingapi.base import schema as base
from lingxingapi.fields import ListOrNone2Empty
from lingxingapi.finance import schema as finance
from lingxingapi.product import schema as product
from lingxingapi.purchase import schema as purchase
from lingxingapi.sales import schema as sales


@pytest.mark.parametrize("model,shop_key,reason", [
    (sales.EditListingPriceFailureDetail, "sid", "价格超出范围"),
    (sales.EditListingFbmFailureDetail, "storeId", "库存不足"),
])
def test_listing_failure_detail_keeps_required_message(
    model: type[sales.EditListingPriceFailureDetail | sales.EditListingFbmFailureDetail],
    shop_key: str,
    reason: str,
) -> None:
    item = {shop_key: 1, "asin": "B001", "msku": "M1"}
    result = model.model_validate({**item, "msg": reason})
    assert result.message == reason
    assert result.model_dump() == {"sid": 1, "asin": "B001", "msku": "M1", "message": reason}
    for invalid in (item, {**item, "msg": None}):
        with pytest.raises(ValidationError) as caught:
            model.model_validate(invalid)
        assert caught.value.errors()[0]["loc"] == ("msg",)


@pytest.mark.parametrize("item", [ads.SpCampaign, ads.SbCampaign, ads.SdCampaign])
def test_budget_time_is_required_but_explicit_null_becomes_blank(item: type[BaseModel]) -> None:
    field = item.model_fields["last_over_budget_at"]
    assert field.is_required() and field.validation_alias == "lastOverBudgetAt"
    assert item.model_json_schema(mode="serialization")["properties"]["last_over_budget_at"]["type"] == "string"
    validator = TypeAdapter(field.rebuild_annotation())
    assert validator.validate_python(None) == ""
    assert validator.validate_python(" 2026-10-12 22:17:35 ") == " 2026-10-12 22:17:35 "
    with pytest.raises(ValidationError):
        validator.validate_python(1)


def test_auxiliary_material_without_creator_returns_zero() -> None:
    cls = product.AuxiliaryMaterial
    example = {}
    for k, f in cls.model_fields.items():
        if f.examples:
            example[f.validation_alias or k] = f.examples[0]
    example.pop("product_creator_uid", None)
    example["aux_relation_product"] = []
    assert cls.model_validate(example).creator_id == 0
    assert cls.model_validate({**example, "product_creator_uid": None}).creator_id == 0
    assert cls.model_validate({**example, "product_creator_uid": 12}).creator_id == 12
    assert cls.model_json_schema(mode="serialization")["properties"]["creator_id"]["type"] == "integer"


@pytest.mark.parametrize("model,wire", [
    (base.BaseResponse, ("request_id", "response_time")),
    (base.ResponseV1TraceId, ("traceId", "response_time")),
    (base.ResponseV2, ("requestId", "responseTime")),
])
def test_common_metadata_keeps_missing_null_blank_and_valid_values(
    model: type[base.BaseResponse], wire: tuple[str, str],
) -> None:
    for payload in ({}, {"message": None, wire[0]: None, wire[1]: None}):
        result = model.model_validate(payload)
        assert result.message == "success" and result.request_id == ""
        datetime.strptime(result.response_time, "%Y-%m-%d %H:%M:%S")
    result = model.model_validate({"message": "", wire[0]: " trace ", wire[1]: ""})
    assert (result.message, result.request_id, result.response_time) == ("", " trace ", "")
    assert all(
        model.model_json_schema(mode="serialization")["properties"][name]["type"] == "string"
        for name in ("message", "request_id", "response_time")
    )


@pytest.mark.parametrize("model", [
    base.BaseResponse, base.ResponseV1, base.ResponseV2,
    finance.UserFeeTypes, finance.ShipmentSettlements, finance.LedgerDetail, finance.LedgerSummary,
    finance.LedgerValuation, product.ProductCodes, product.CreateProductCodeResult,
])
def test_message_overrides_share_non_null_output_contract(model: type[base.BaseResponse]) -> None:
    field = model.model_fields["message"]
    assert field.default == "success" and field.validation_alias.choices == ["message", "msg"]
    assert model.model_json_schema(mode="serialization")["properties"]["message"]["type"] == "string"
    assert TypeAdapter(field.rebuild_annotation()).validate_python(None) == "success"
    assert TypeAdapter(field.rebuild_annotation()).validate_python("") == ""


def test_purchase_plans_inherits_response_time_without_an_extra_wire_alias() -> None:
    cls = purchase.PurchasePlans
    val = "2001-05-07 05:14:42"
    assert "response_time" not in cls.__annotations__
    assert cls.model_fields["response_time"].validation_alias is None
    assert cls.model_validate({"data": [], "response_time": val, "responseTime": "ignored"}).response_time == val
    datetime.strptime(cls.model_validate({"data": [], "response_time": None}).response_time, "%Y-%m-%d %H:%M:%S")
    datetime.strptime(cls.model_validate({"data": [], "responseTime": "ignored"}).response_time, "%Y-%m-%d %H:%M:%S")
    assert cls.model_json_schema(mode="serialization")["properties"]["response_time"]["type"] == "string"


@pytest.mark.parametrize("model,alias", [(base.BaseResponse, "error_details"), (base.ResponseV2, "errorDetails")])
def test_errors_always_parse_to_a_list_without_changing_error_entries(
    model: type[base.BaseResponse], alias: str,
) -> None:
    first, second = model.model_validate({}), model.model_validate({alias: None})
    assert first.errors == second.errors == []
    assert first.errors is not second.errors
    actual = [None, "", 0, False, {"reason": "invalid", "details": ["required"]}]
    assert model.model_validate({alias: actual}).model_dump()["errors"] == actual
    assert model.model_json_schema(mode="serialization")["properties"]["errors"]["type"] == "array"
    with pytest.raises(ValidationError):
        model.model_validate({alias: {"unexpected": "object"}})


def test_list_or_none_to_empty_retains_element_validation() -> None:
    integer_list = TypeAdapter(ListOrNone2Empty[int])
    assert integer_list.validate_python(None) == []
    assert integer_list.validate_python(None) is not integer_list.validate_python(None)
    assert integer_list.validate_python(["2", 0]) == [2, 0]
    assert integer_list.json_schema(mode="serialization") == {"type": "array", "items": {"type": "integer"}}
    for invalid in ("", False, {}, ["wrong"]):
        with pytest.raises(ValidationError):
            integer_list.validate_python(invalid)
