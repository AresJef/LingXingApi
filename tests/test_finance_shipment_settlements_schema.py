"""Approved ShipmentSettlement identifier and observed-null fixes; synthetic offline inputs."""

from __future__ import annotations

import asyncio
from copy import deepcopy
from types import SimpleNamespace

from pydantic import ValidationError
import pytest
from lingxingapi.finance import schema, route
from lingxingapi.finance.api import FinanceAPI

EXPECTED_FIELD_ORDER = (
    # 店铺与销售背景
    "sid",
    "seller_id",
    "seller_name",
    "country_code",
    "sales_channel",
    # 订单及订单时间
    "amazon_order_id",
    "merchant_order_id",
    "purchase_time_loc",
    "payment_time_loc",
    # 配送与物流
    "shipment_id",
    "shipment_item_id",
    "fulfillment_channel",
    "fulfillment_center_id",
    "logistics_mode",
    "tracking_number",
    "shipment_time_loc",
    # 配送目的地
    "ship_country",
    "ship_region",
    "ship_city",
    "ship_postcode",
    # 商品与数量
    "msku",
    "lsku",
    "product_name",
    "brand_name",
    "category_name",
    "quantity",
    # 币种与金额
    "currency_code",
    "sales_amt",
    "sales_tax_amt",
    "promotion_discount_amt",
    "shipping_credits_amt",
    "shipping_credits_tax_amt",
    "shipping_discount_amt",
    "giftwrap_credits_amt",
    "giftwrap_credits_tax_amt",
    # 结算与转账
    "settlement_number",
    "processing_status",
    "settlement_time_loc",
    "settlement_lag",
    "transfer_status",
    "transfer_time_loc",
    # 负责人及记录维护
    "developer_name",
    "operator_names",
    "update_time_cnt",
)

FIXED_ALIASES = {
    "settlement_number": "settlementId",
    "merchant_order_id": "merchantOrderId",
    "logistics_mode": "logisitcsMode",
    "tracking_number": "trackingNumber",
    "fulfillment_center_id": "fulfillmentCenterId",
    "ship_city": "shipCity",
    "ship_region": "region",
    "ship_postcode": "shipPostalCode",
}


def synthetic_record() -> dict[str, object]:
    """Complete synthetic wire row; never recorded as a real response/fixture."""
    return {
        "sid": 10001,
        "sellerId": "SYNTHETIC_SELLER",
        "sellerName": "合成测试店铺",
        "countryCode": "US",
        "amazonOrderId": "SYNTHETIC_ORDER",
        "merchantOrderId": "",
        "shipmentId": "SYNTHETIC_SHIPMENT",
        "shipmentItemId": "0000123",
        "salesChannel": "Amazon.com",
        "fulfillment": "FBA",
        "fulfillmentCenterId": "SYNTHETIC_CENTER",
        "logisitcsMode": "SYNTHETIC_MODE",
        "trackingNumber": "SYNTHETIC_TRACKING",
        "settlementId": "SETTLEMENT-A1",
        "processingStatus": "已结算",
        "fundTransferStatus": "Succeeded",
        "daysBetweenShipAndFiance": "00天01小时00分",
        "msku": "SYNTHETIC_MSKU",
        "localSku": None,
        "localName": None,
        "brandName": None,
        "categoryName": None,
        "productDeveloper": None,
        "listing": None,
        "quantity": 1,
        "itemPrice": 1.23,
        "itemTax": 0.0,
        "shippingPrice": 0.0,
        "shippingTax": 0.0,
        "giftWrapPrice": 0.0,
        "giftWrapTax": 0.0,
        "itemPromotionDiscount": 0.0,
        "shipPromotionDiscount": 0.0,
        "currencyCode": "USD",
        "saleCountryName": "美国",
        "shipCity": "SYNTHETIC_CITY",
        "region": "SYNTHETIC_REGION",
        "shipPostalCode": "00123",
        "purchaseDateLocale": "2026-11-01 00:00:00",
        "shipmentsDateLocale": "2026-11-02 00:00:00",
        "paymentsDateLocale": "2026-11-01 00:00:00",
        "financePostedDateLocale": None,
        "fundTransferDateLocale": None,
        "gmtModified": "2026-11-05 00:00:00",
    }


@pytest.mark.parametrize("name,wire", FIXED_ALIASES.items())
@pytest.mark.parametrize("value", [None, "", "A01", "000123"])
def test_observed_null_and_identifiers_preserve_strings(name: str, wire: str, value: str | None) -> None:
    row = synthetic_record()
    row[wire] = value
    parsed = schema.ShipmentSettlement.model_validate(row)
    output = parsed.model_dump()
    assert type(output[name]) is str
    assert output[name] == ("" if value is None else value)
    assert "settlement_id" not in output
    assert len(output) == 44


@pytest.mark.parametrize("name,wire", FIXED_ALIASES.items())
def test_null_acceptance_does_not_add_default_or_allow_missing(name: str, wire: str) -> None:
    row = synthetic_record()
    del row[wire]
    with pytest.raises(ValidationError) as caught:
        schema.ShipmentSettlement.model_validate(row)
    assert any(
        e["loc"] == (wire,) and e["type"] == "missing" for e in caught.value.errors()
    )
    assert schema.ShipmentSettlement.model_fields[name].is_required()


def test_identifier_public_name_alias_schema_and_position() -> None:
    names = list(schema.ShipmentSettlement.model_fields)
    assert names[35:41] == [
        "settlement_number",
        "processing_status",
        "settlement_time_loc",
        "settlement_lag",
        "transfer_status",
        "transfer_time_loc",
    ]
    assert "settlement_id" not in names
    input_schema = schema.ShipmentSettlement.model_json_schema(mode="validation")
    output_schema = schema.ShipmentSettlement.model_json_schema(mode="serialization")
    assert input_schema["properties"]["settlementId"]["type"] == "string"
    assert output_schema["properties"]["settlement_number"]["type"] == "string"
    assert "settlement_id" not in output_schema["properties"]
    # This raw key has different semantics/types in the other already confirmed APIs.
    assert "settlement_id" in schema.Settlement.model_fields
    assert "settlement_id" in schema.Transaction.model_fields


def test_public_method_keeps_request_and_two_layer_output() -> None:
    calls = []
    row = synthetic_record()
    for wire in FIXED_ALIASES.values():
        row[wire] = None
    raw = {
        "code": 1,
        "msg": "操作成功",
        "success": True,
        "traceId": "SYNTHETIC_TRACE",
        "data": {"records": [row], "total": 1},
    }

    async def send(*args: object, **kwargs: object) -> dict[str, object]:
        calls.append((args, kwargs))
        return deepcopy(raw)

    response = asyncio.run(
        FinanceAPI.ShipmentSettlements(
            SimpleNamespace(_request_with_sign=send),
            10001,
            "SYNTHETIC_SELLER",
            "2026-11-01",
            "2026-11-05",
            3,
            offset=0,
            length=20,
        )
    )
    assert calls == [
        (
            ("POST", route.SHIPMENT_SETTLEMENT),
            {
                "body": {
                    "amazonSellerIds": ["SYNTHETIC_SELLER"],
                    "filterBeginDate": "2026-11-01",
                    "filterEndDate": "2026-11-05",
                    "length": 20,
                    "offset": 0,
                    "sids": [10001],
                    "timeType": "03",
                }
            },
        )
    ]
    assert response.code == 1
    # This response model preserves msg without changing the shared default.
    assert response.message == "操作成功"
    assert response.request_id == "SYNTHETIC_TRACE"
    assert response.response_count == response.total_count == 1
    assert isinstance(response.data, list)
    assert response.data[0].settlement_number == ""
    assert len(response.data[0].model_dump()) == 44


@pytest.mark.parametrize(
    "old_name,new_name,wire",
    [
        ("settlement_status", "processing_status", "processingStatus"),
        ("order_qty", "quantity", "quantity"),
        ("buyer_country", "ship_country", "saleCountryName"),
        ("buyer_city", "ship_city", "shipCity"),
        ("buyer_district", "ship_region", "region"),
        ("buyer_postcode", "ship_postcode", "shipPostalCode"),
    ],
)
def test_approved_public_names_preserve_wire_aliases(old_name: str, new_name: str, wire: str) -> None:
    row = synthetic_record()
    parsed = schema.ShipmentSettlement.model_validate(row)
    for by_alias in [False, True]:
        output = parsed.model_dump(by_alias=by_alias)
        assert new_name in output
        assert old_name not in output
        assert output[new_name] == row[wire]
    assert schema.ShipmentSettlement.model_fields[new_name].validation_alias == wire


def test_all_detail_descriptions_are_single_line_and_keep_required_fields() -> None:
    fields = schema.ShipmentSettlement.model_fields
    assert len(fields) == 44
    for name, field in fields.items():
        assert field.description and "\n" not in field.description
        assert "\\n" not in field.description
        assert field.is_required(), name
    assert "零间隔不代表已有结算时间" in fields["settlement_lag"].description
    assert "不代表整单总数量" in fields["quantity"].description
    assert "不额外取反" in fields["promotion_discount_amt"].description
    assert "不限定为区县" in fields["ship_region"].description
    assert schema.ShipmentSettlements.model_fields[
        "message"
    ].validation_alias.choices == [
        "message",
        "msg",
    ]


def test_static_output_example_uses_current_public_field_names() -> None:
    import ast
    import inspect

    doc = inspect.getdoc(FinanceAPI.ShipmentSettlements)
    from documentation_contract import documentation_example

    _, displayed = documentation_example(FinanceAPI.ShipmentSettlements)
    row = displayed["data"][0]
    assert list(row) == list(EXPECTED_FIELD_ORDER)
    assert list(schema.ShipmentSettlement.model_fields) == list(EXPECTED_FIELD_ORDER)
    assert displayed["code"] == 1
    assert displayed["message"] == "操作成功"


def test_record_outputs_and_complete_schemas_preserve_approved_order() -> None:
    import json

    model = schema.ShipmentSettlement
    parsed = model.model_validate(synthetic_record())
    expected = list(EXPECTED_FIELD_ORDER)
    assert len(expected) == len(set(expected)) == 44
    assert list(model.model_fields) == expected
    for alias in [False, True]:
        for mode in ["python", "json"]:
            assert list(parsed.model_dump(mode=mode, by_alias=alias)) == expected
        assert list(json.loads(parsed.model_dump_json(by_alias=alias))) == expected
        for mode in ["validation", "serialization"]:
            ordered = (
                [model.model_fields[n].validation_alias or n for n in expected]
                if mode == "validation" and alias
                else expected
            )
            document = model.model_json_schema(mode=mode, by_alias=alias)
            assert list(document["properties"]) == ordered
            assert document["required"] == ordered


@pytest.mark.parametrize(
    "values,expected",
    [
        ({"message": "原有提示"}, "原有提示"),
        ({"msg": "操作成功"}, "操作成功"),
        ({"message": "原有提示", "msg": "原始提示"}, "原有提示"),
        ({"message": None, "msg": "原始提示"}, "success"),
        ({"message": "", "msg": "原始提示"}, ""),
        ({"message": "原有提示", "msg": None}, "原有提示"),
        ({"message": "原有提示", "msg": ""}, "原有提示"),
        ({"message": None, "msg": None}, "success"),
        ({"message": None}, "success"),
        ({"msg": None}, "success"),
        ({"message": ""}, ""),
        ({"msg": ""}, ""),
        ({}, "success"),
    ],
)
def test_local_message_priority_null_blank_and_missing(values: dict[str, str | None], expected: str) -> None:
    raw = {"code": 1, "data": {"records": [], "total": 0}, **values}
    parsed = schema.ShipmentSettlements.model_validate(raw)
    assert parsed.message == expected
    assert parsed.model_dump()["message"] == expected
    assert parsed.response_count == parsed.total_count == 0


@pytest.mark.parametrize("value", [42, False, {}, []])
@pytest.mark.parametrize("key", ["message", "msg"])
def test_selected_message_keeps_string_validation(
    key: str,
    value: bool | dict[str, object] | int | list[object],
) -> None:
    raw = {"code": 1, "data": {"records": [], "total": 0}, key: value}
    with pytest.raises(ValidationError) as caught:
        schema.ShipmentSettlements.model_validate(raw)
    assert any(e["type"] == "string_type" for e in caught.value.errors())


def test_valid_message_does_not_validate_unselected_msg_or_add_raw_output_key() -> None:
    parsed = schema.ShipmentSettlements.model_validate(
        {
            "code": 1,
            "message": "优先提示",
            "msg": {},
            "data": {"records": [], "total": 0},
        }
    )
    assert parsed.message == "优先提示"
    assert "msg" not in parsed.model_dump()
    assert len(parsed.model_dump()) == 8


def test_message_override_preserves_type_default_order_and_other_interfaces() -> None:
    from lingxingapi.base.schema import BaseResponse, ResponseV1, ResponseV1TraceId

    original = ResponseV1TraceId.model_fields["message"]
    local = schema.ShipmentSettlements.model_fields["message"]
    assert local.rebuild_annotation() == original.rebuild_annotation()
    assert local.default == original.default == "success"
    assert not local.is_required()
    assert list(schema.ShipmentSettlements.model_fields)[1] == "message"
    for model in [
        BaseResponse,
        ResponseV1,
        ResponseV1TraceId,
        schema.Settlements,
        schema.Transactions,
    ]:
        assert model.model_fields["message"].validation_alias is None
        raw = {"code": 0, "msg": "操作成功", "data": {"records": [], "total": 0}}
        assert model.model_validate(raw).message == "success"
    assert (
        schema.UserFeeTypes.model_validate(
            {"code": 0, "msg": "操作成功", "data": []}
        ).message
        == "操作成功"
    )


@pytest.mark.parametrize(
    "raw,error_name",
    [
        (
            {
                "code": 1,
                "msg": "服务内部错误",
                "message": "不能掩盖错误",
                "success": True,
            },
            "InternalServerError",
        ),
        ({"code": 1, "msg": "操作失败", "success": False}, "UnknownRequestError"),
        ({"code": 0, "msg": "操作失败", "success": False}, "InvalidParametersError"),
        ({"code": 100, "msg": "操作失败"}, "InternalServerError"),
        ({"msg": "操作成功"}, "ResponseDataError"),
    ],
)
def test_request_error_handling_is_not_hidden_by_message_alias(
    raw: dict[str, bool | int | str],
    error_name: str,
) -> None:
    import json
    from lingxingapi import errors
    from lingxingapi.base.api import BaseAPI

    context = SimpleNamespace(_code1_routes={route.SHIPMENT_SETTLEMENT})
    with pytest.raises(getattr(errors, error_name)):
        BaseAPI._handle_response_data(
            context,
            route.SHIPMENT_SETTLEMENT,
            json.dumps(raw, ensure_ascii=False).encode(),
            False,
        )
