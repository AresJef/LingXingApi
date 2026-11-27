"""Public ShipmentSettlements exact transport and local-validation tests; no network."""

from __future__ import annotations
from datetime import date
from datetime import datetime
import asyncio
from copy import deepcopy
import datetime as dt
import json
from types import SimpleNamespace
import pytest
from pydantic import ValidationError
from lingxingapi import errors
from lingxingapi.finance import param, route
from lingxingapi.finance.api import FinanceAPI
from test_finance_shipment_settlements_schema import synthetic_record

BASE = {
    "sids": 10001,
    "seller_ids": "SYNTHETIC_SELLER",
    "start_date": "2026-10-01",
    "end_date": "2026-10-31",
    "date_type": 3,
}
FILTERS = {
    "mskus": "mskus",
    "lskus": "skus",
    "product_names": "productNames",
    "amazon_order_ids": "orderNumbers",
    "shipment_ids": "shipmentNumbers",
    "custom_numbers": "customNumbers",
    "tracking_numbers": "trackCodes",
    "country_codes": "countryCodes",
}


def response() -> dict[str, object]:
    return {
        "code": 1,
        "msg": "操作成功",
        "success": True,
        "traceId": "SYNTHETIC_TRACE",
        "data": {"records": [synthetic_record()], "total": 1},
    }


@pytest.mark.parametrize(
    "patch",
    [
        {},
        {
            "sids": [10001, 10002],
            "seller_ids": ["SYNTHETIC_A", "SYNTHETIC_B"],
            "offset": 0,
            "length": 1000,
        },
        {
            "start_date": dt.date(2026, 10, 1),
            "end_date": dt.datetime(
                2026, 10, 31, 23, 45, tzinfo=dt.timezone(dt.timedelta(hours=-10))
            ),
        },
        {"sids": None, "offset": None, "length": None},
        {"length": 0},
        {"length": 1001},
        {"fulfillment_type": "fba"},
        {"fulfillment_type": "FBA"},
        {"fulfillment_type": "FBM"},
        {"fulfillment_type": None},
        {"custom_numbers": ["000123", "A-002"], "fulfillment_type": "FBA"},
        {"start_date": "2026-10-31", "end_date": "2026-10-01"},
        *[{"date_type": v} for v in range(1, 7)],
        *[
            {k: v}
            for k in FILTERS
            for v in ("SYNTHETIC_A", ["SYNTHETIC_A", "SYNTHETIC_B"], [], None)
        ],
    ],
)
def test_exact_public_transport_and_two_layer_output(
    patch: dict[str, date | datetime | int | list[int | str] | str | None],
) -> None:
    args = BASE | patch
    expected = param.ShipmentSettlement.model_validate_params(args)
    calls = []

    async def send(*pos: object, **kw: object) -> dict[str, object]:
        calls.append((pos, kw))
        return response()

    parsed = asyncio.run(
        FinanceAPI.ShipmentSettlements(SimpleNamespace(_request_with_sign=send), **args)
    )
    assert calls == [(("POST", route.SHIPMENT_SETTLEMENT), {"body": expected})]
    assert isinstance(parsed.data, list) and len(parsed.data) == 1
    assert (
        parsed.response_count == parsed.total_count == 1
        and len(parsed.data[0].model_dump()) == 44
    )
    assert parsed.message == "操作成功"
    assert "mids" not in expected


@pytest.mark.parametrize(
    "patch",
    [
        {"sids": []},
        {"seller_ids": None},
        {"start_date": None},
        {"end_date": None},
        {"date_type": None},
        {"start_date": "bad-date"},
        {"offset": -1},
        {"length": -1},
        {"fulfillment_type": ""},
        {"fulfillment_type": 1},
        {"fulfillment_type": ["01"]},
        *[{k: v} for k in FILTERS for v in ("", [None], [1])],
    ],
)
def test_invalid_parameters_do_not_send(patch: dict[str, int | list[int | str | None] | str | None]) -> None:
    calls = []

    async def send(*args: object, **kw: object) -> dict[str, object]:
        calls.append((args, kw))
        return response()

    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(
            FinanceAPI.ShipmentSettlements(
                SimpleNamespace(_request_with_sign=send), **(BASE | patch)
            )
        )
    assert calls == []


@pytest.mark.parametrize(
    "key", ["sids", "seller_ids", "start_date", "end_date", "date_type"]
)
def test_missing_public_required_parameter(key: str) -> None:
    args = BASE.copy()
    del args[key]
    with pytest.raises(TypeError):
        FinanceAPI.ShipmentSettlements(SimpleNamespace(), **args)


def test_alias_body_and_omission_preserve_the_current_contract() -> None:
    b = param.ShipmentSettlement.model_validate_params(BASE)
    assert b == {
        "sids": [10001],
        "amazonSellerIds": ["SYNTHETIC_SELLER"],
        "filterBeginDate": "2026-10-01",
        "filterEndDate": "2026-10-31",
        "timeType": "03",
    }
    assert (
        param.ShipmentSettlement.model_validate_params(BASE | {"seller_ids": []})[
            "amazonSellerIds"
        ]
        == []
    )
    assert (
        param.ShipmentSettlement.model_validate_params(BASE | {"date_type": "07"})[
            "timeType"
        ]
        == "07"
    )


@pytest.mark.parametrize(
    "value,expected",
    [
        ("000123", ["000123"]),
        (["000123", "A-002", "000123"], ["000123", "A-002", "000123"]),
        ("  A-002  ", ["A-002"]),
        ([], []),
    ],
)
def test_custom_number_wire_values_preserve_identifier_strings(
    value: list[str] | str,
    expected: list[str],
) -> None:
    body = param.ShipmentSettlement.model_validate_params(
        BASE | {"custom_numbers": value, "fulfillment_type": "FBA"}
    )
    assert body["customNumbers"] == expected
    assert body["fulfillmentType"] == "01"
    assert "custom_numbers" not in body and "fulfillment_type" not in body


def test_new_filters_none_omission_and_raw_code_rejection() -> None:
    before = param.ShipmentSettlement.model_validate_params(BASE)
    assert (
        param.ShipmentSettlement.model_validate_params(
            BASE | {"custom_numbers": None, "fulfillment_type": None}
        )
        == before
    )
    with pytest.raises(ValidationError):
        param.ShipmentSettlement.model_validate_params(
            BASE | {"fulfillment_type": "UNLISTED_CODE"}
        )




@pytest.mark.parametrize(
    "value,wire",
    [
        ("FBA", "01"),
        ("FBM", "02"),
        ("fba", "01"),
        ("fbm", "02"),
        (" fBa ", "01"),
        (" FbM ", "02"),
    ],
)
def test_public_fulfillment_name_mapping_to_exact_wire_codes(value: str, wire: str) -> None:
    calls = []

    async def send(method: str, url: str, **kwargs: object) -> dict[str, object]:
        calls.append((method, url, kwargs["body"]))
        return response()

    parsed = asyncio.run(
        FinanceAPI.ShipmentSettlements(
            SimpleNamespace(_request_with_sign=send),
            **(BASE | {"fulfillment_type": value}),
        )
    )
    assert calls == [
        (
            "POST",
            route.SHIPMENT_SETTLEMENT,
            {
                "sids": [10001],
                "amazonSellerIds": ["SYNTHETIC_SELLER"],
                "filterBeginDate": "2026-10-01",
                "filterEndDate": "2026-10-31",
                "timeType": "03",
                "fulfillmentType": wire,
            },
        )
    ]
    assert type(calls[0][2]["fulfillmentType"]) is str
    assert len(parsed.data) == 1


@pytest.mark.parametrize(
    "value",
    [
        " ",
        "\t",
        True,
        {},
        0,
        ["FBA"],
        [],
        b"FBA",
        "00",
        "01",
        "02",
        "03",
        "UNLISTED_CODE",
        "AFN",
    ],
)
def test_fulfillment_invalid_inputs_still_fail_before_http(
    value: bool | bytes | dict[str, object] | int | list[str] | str,
) -> None:
    calls = []

    async def send(*args: object, **kwargs: object) -> dict[str, object]:
        calls.append((args, kwargs))
        return response()

    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(
            FinanceAPI.ShipmentSettlements(
                SimpleNamespace(_request_with_sign=send),
                **(BASE | {"fulfillment_type": value}),
            )
        )
    assert calls == []


def test_fulfillment_normalized_dump_is_idempotent_for_saved_request_imports() -> None:
    for value in ("FBA", "FBM", "fba", "fbm", None):
        model = param.ShipmentSettlement.model_validate(
            BASE | {"fulfillment_type": value}
        )
        body = model.model_dump_params()
        assert (
            param.ShipmentSettlement.model_validate_params(model.model_dump()) == body
        )
        if value is None:
            assert "fulfillmentType" not in body
        else:
            assert model.model_dump()["fulfillment_type"] == value.upper()
            assert body["fulfillmentType"] == {"FBA": "01", "FBM": "02"}[value.upper()]


@pytest.mark.parametrize("value,wire", [("FBA", "01"), ("FBM", "02"), (None, None)])
def test_fulfillment_default_and_alias_serialization_are_explicit(value: str | None, wire: str | None) -> None:
    model = param.ShipmentSettlement.model_validate(BASE | {"fulfillment_type": value})
    assert model.model_dump()["fulfillment_type"] == value
    assert json.loads(model.model_dump_json())["fulfillment_type"] == value
    assert model.model_dump(by_alias=True)["fulfillmentType"] == wire
    assert json.loads(model.model_dump_json(by_alias=True))["fulfillmentType"] == wire
    assert (
        param.ShipmentSettlement.model_validate(BASE | {"fulfillmentType": value})
        == model
    )
    if value is None:
        assert "fulfillmentType" not in model.model_dump_params()


def test_fulfillment_validation_schema_advertises_only_public_names() -> None:
    field = param.ShipmentSettlement.model_json_schema()["properties"][
        "fulfillmentType"
    ]
    assert field["anyOf"] == [
        {"enum": ["FBA", "FBM"], "type": "string"},
        {"type": "null"},
    ]
    assert field["examples"] == ["FBA"]


@pytest.mark.parametrize("wire,name", [("01", "FBA"), ("02", "FBM")])
def test_public_fulfillment_rejects_wire_codes(wire: str, name: str) -> None:
    assert name in {"FBA", "FBM"}
    with pytest.raises(ValidationError):
        param.ShipmentSettlement.model_validate(BASE | {"fulfillmentType": wire})


def test_all_sixteen_public_arguments_reach_an_independent_exact_wire_body() -> None:
    calls = []

    async def send(*args: object, **kwargs: object) -> dict[str, object]:
        calls.append((args, kwargs))
        return response()

    asyncio.run(
        FinanceAPI.ShipmentSettlements(
            SimpleNamespace(_request_with_sign=send),
            sids=[10001, 10002],
            seller_ids=[" SELLER_A ", "SELLER_B"],
            start_date=dt.date(2026, 10, 1),
            end_date=dt.datetime(
                2026, 10, 31, 23, tzinfo=dt.timezone(dt.timedelta(hours=-10))
            ),
            date_type="03",
            mskus=" MSKU_A ",
            lskus=[" LSKU_A "],
            product_names=" PRODUCT_A ",
            amazon_order_ids=" ORDER_A ",
            shipment_ids=" SHIPMENT_A ",
            custom_numbers=[" 000123 ", "CUSTOM_B", "000123"],
            tracking_numbers=" TRACKING_A ",
            country_codes=["US", "UK"],
            fulfillment_type=" fBa ",
            offset=0,
            length=20,
        )
    )
    assert calls == [
        (
            ("POST", route.SHIPMENT_SETTLEMENT),
            {
                "body": {
                    "sids": [10001, 10002],
                    "amazonSellerIds": ["SELLER_A", "SELLER_B"],
                    "filterBeginDate": "2026-10-01",
                    "filterEndDate": "2026-10-31",
                    "timeType": "03",
                    "mskus": ["MSKU_A"],
                    "skus": ["LSKU_A"],
                    "productNames": ["PRODUCT_A"],
                    "orderNumbers": ["ORDER_A"],
                    "shipmentNumbers": ["SHIPMENT_A"],
                    "customNumbers": ["000123", "CUSTOM_B", "000123"],
                    "trackCodes": ["TRACKING_A"],
                    "countryCodes": ["US", "UK"],
                    "fulfillmentType": "01",
                    "offset": 0,
                    "length": 20,
                }
            },
        )
    ]


@pytest.mark.parametrize("name,wire", FILTERS.items())
@pytest.mark.parametrize(
    "value,expected",
    [
        ([" 000123 ", "A-002", "000123"], ["000123", "A-002", "000123"]),
        ([], []),
        (None, None),
    ],
)
def test_filter_normalization_preserves_documented_identifier_and_empty_rules(
    name: str, wire: str, value: list[str] | None, expected: list[str] | None
) -> None:
    body = param.ShipmentSettlement.model_validate_params(BASE | {name: value})
    if expected is None:
        assert wire not in body
    else:
        assert body[wire] == expected


@pytest.mark.parametrize(
    "patch,wire,expected",
    [
        ({"seller_ids": []}, "amazonSellerIds", []),
        ({"date_type": " 07 "}, "timeType", "07"),
        ({"length": 0}, "length", 0),
        ({"length": 1001}, "length", 1001),
    ],
)
def test_documented_server_constraints_remain_deferred_to_the_request(
    patch: dict[str, int | list[object] | str], wire: str, expected: int | list[object] | str
) -> None:
    calls = []

    async def send(method: str, url: str, **kwargs: object) -> dict[str, object]:
        calls.append((method, url, kwargs["body"]))
        return response()

    asyncio.run(
        FinanceAPI.ShipmentSettlements(
            SimpleNamespace(_request_with_sign=send), **(BASE | patch)
        )
    )
    assert len(calls) == 1 and calls[0][:2] == ("POST", route.SHIPMENT_SETTLEMENT)
    assert calls[0][2][wire] == expected
