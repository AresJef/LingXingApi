"""StaPlans 参数及实际 SDK 请求；响应均为合成数据，不作为真实 fixture。"""

from __future__ import annotations

from collections.abc import AsyncIterator
import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
from datetime import date, datetime, timezone
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from aiohttp import ClientSession
import pytest
from pydantic import ValidationError

from lingxingapi import API, errors
from lingxingapi.fba import param, route, schema
from lingxingapi.fba.api import FbaAPI

BASE = {
    "start_date": "2026-10-01",
    "end_date": "2026-10-18",
    "date_type": 1,
}
DEFAULT_BODY = {
    "dateBegin": "2026-10-01",
    "dateEnd": "2026-10-18",
    "dateType": 1,
    "page": 1,
    "length": 200,
}


def synthetic_response() -> dict[str, object]:
    """构造完整合成响应，仅验证 SDK 请求与现有 Schema 转换。"""
    return {
        "code": 0,
        "message": "success",
        "errorDetails": None,
        "requestId": "synthetic-sta-plans-request",
        "responseTime": "2026-10-18 12:00:00",
        "data": {
            "total": 3,
            "records": [
                {
                    "sid": 10001,
                    "inboundPlanId": "wf00000000-0000-0000-0000-000000000001",
                    "planName": "STA示例计划",
                    "status": "ACTIVE",
                    "positionType": "2",
                    "gmtCreate": "2026-10-01 09:00",
                    "planCreateTime": "2026-10-01 09:01",
                    "gmtModified": "2026-10-18 10:00",
                    "planUpdateTime": "2026-10-18 10:01",
                    "shipmentList": [
                        {
                            "shipmentId": "sh00000000-0000-0000-0000-000000000001",
                            "shipmentConfirmationId": "FBA000000001",
                            "status": "SHIPPED",
                            "pickUpId": None,
                            "freightBillNumber": "SYNTHETIC-WAYBILL-001",
                        }
                    ],
                    "inboundPlanItemList": [
                        {
                            "asin": "B000000001",
                            "parentAsin": "B000000002",
                            "msku": "SYNTHETIC-MSKU-001",
                            "sku": "SYNTHETIC-SKU-001",
                            "fnsku": "X000000001",
                            "productName": "示例商品",
                            "title": "Synthetic Product",
                            "url": "https://example.com/product.jpg",
                            "prepOwner": "SELLER",
                            "labelOwner": "SELLER",
                            "expiration": None,
                            "quantity": 6,
                        }
                    ],
                }
            ],
        },
    }


@pytest.mark.parametrize(
    "values",
    [
        BASE,
        {"dateBegin": "2026-10-01", "dateEnd": "2026-10-18", "dateType": 1},
        {
            **BASE,
            "plan_name": None,
            "shipment_ids": None,
            "statuses": None,
            "sids": None,
        },
    ],
)
def test_field_names_wire_aliases_defaults_and_none(values: dict[str, int | str | None]) -> None:
    before = deepcopy(values)
    actual = param.StaPlans.model_validate_params(values)
    assert actual == DEFAULT_BODY
    assert values == before


@pytest.mark.parametrize(
    "values",
    [
        {
            **BASE,
            "plan_name": "  STA示例计划  ",
            "shipment_ids": (" sh-synthetic-1 ", "FBA000000001"),
            "statuses": (" ACTIVE ", "ERRORED"),
            "sids": (10001, 10002),
            "page": 2,
            "length": 10,
        },
        {
            "dateBegin": "2026-10-01",
            "dateEnd": "2026-10-18",
            "dateType": 1,
            "planName": "  STA示例计划  ",
            "shipmentIdList": (" sh-synthetic-1 ", "FBA000000001"),
            "statusList": (" ACTIVE ", "ERRORED"),
            "sids": (10001, 10002),
            "page": 2,
            "length": 10,
        },
    ],
)
def test_all_filters_keep_their_request_aliases_and_normalization(
    values: dict[str, int | str | tuple[int | str, int | str]],
) -> None:
    before = deepcopy(values)
    assert param.StaPlans.model_validate_params(values) == {
        **DEFAULT_BODY,
        "planName": "STA示例计划",
        "shipmentIdList": ["sh-synthetic-1", "FBA000000001"],
        "statusList": ["ACTIVE", "ERRORED"],
        "sids": [10001, 10002],
        "page": 2,
        "length": 10,
    }
    assert values == before


@pytest.mark.parametrize("value", [1, 2, "1", " 02 ", 1.0, 2.0, True])
def test_date_type_keeps_existing_integer_coercion_for_supported_values(value: bool | float | int | str) -> None:
    result = param.StaPlans.model_validate({**BASE, "date_type": value})
    assert result.date_type == int(value)
    assert type(result.date_type) is int


@pytest.mark.parametrize("value", [0, 3, 200, "0", "3", False, -1, 1.5, None])
def test_date_type_rejects_values_outside_the_two_documented_types(value: bool | float | int | str | None) -> None:
    with pytest.raises(ValidationError):
        param.StaPlans.model_validate({**BASE, "date_type": value})


@pytest.mark.parametrize("status", ["ACTIVE", "VOIDED", "SHIPPED", "ERRORED"])
def test_each_documented_status_accepts_single_string_and_trims_it(status: str) -> None:
    body = param.StaPlans.model_validate_params({**BASE, "statuses": f" {status} "})
    assert body == {**DEFAULT_BODY, "statusList": [status]}


@pytest.mark.parametrize(
    "values,expected",
    [
        (["ERRORED", " ACTIVE ", "ERRORED"], ["ERRORED", "ACTIVE", "ERRORED"]),
        (("SHIPPED", "VOIDED"), ["SHIPPED", "VOIDED"]),
        ([], []),
        ((), []),
    ],
)
def test_status_lists_keep_order_duplicates_and_empty_containers(
    values: list[str] | tuple[str, ...],
    expected: list[str],
) -> None:
    before = deepcopy(values)
    body = param.StaPlans.model_validate_params({**BASE, "statuses": values})
    assert body == {**DEFAULT_BODY, "statusList": expected}
    assert values == before


@pytest.mark.parametrize(
    "value",
    ["active", "CLOSED", "ACTIVE,SHIPPED", ["ACTIVE", "UNKNOWN"], "", [" "], [None], 1],
)
def test_statuses_reject_unknown_or_malformed_values(value: int | list[str | None] | str) -> None:
    with pytest.raises(ValidationError):
        param.StaPlans.model_validate({**BASE, "statuses": value})


@pytest.mark.parametrize(
    "value,expected",
    [
        (" FBA000000001 ", ["FBA000000001"]),
        (
            [" sh-synthetic-1 ", "FBA000000001", "sh-synthetic-1"],
            ["sh-synthetic-1", "FBA000000001", "sh-synthetic-1"],
        ),
        (("FBA000000001",), ["FBA000000001"]),
        ([], []),
        ((), []),
    ],
)
def test_shipment_filters_keep_single_multiple_and_empty_values(
    value: list[str] | str | tuple[str, ...],
    expected: list[str],
) -> None:
    before = deepcopy(value)
    body = param.StaPlans.model_validate_params({**BASE, "shipment_ids": value})
    assert body == {**DEFAULT_BODY, "shipmentIdList": expected}
    assert value == before


@pytest.mark.parametrize(
    "value,expected",
    [
        (10001, [10001]),
        (0, [0]),
        ((10002, 0, 1, 10002), [10002, 0, 1, 10002]),
    ],
)
def test_shop_ids_keep_zero_integer_types_order_and_duplicates(
    value: int | tuple[int, int, int, int],
    expected: list[int],
) -> None:
    before = deepcopy(value)
    body = param.StaPlans.model_validate_params({**BASE, "sids": value})
    assert body == {**DEFAULT_BODY, "sids": expected}
    assert [type(item) for item in body["sids"]] == [type(item) for item in expected]
    assert value == before


@pytest.mark.parametrize("field", ["start_date", "end_date"])
@pytest.mark.parametrize(
    "value,expected",
    [
        ("2026-10-01", "2026-10-01"),
        (date(2026, 10, 1), "2026-10-01"),
        (datetime(2026, 10, 1, 23, 30), "2026-10-01"),
        (datetime(2026, 10, 1, 23, 30, tzinfo=timezone.utc), "2026-10-01"),
        ("2026-10-01T23:30:00-05:00", "2026-10-01"),
        ("2026-10", "2026-10-01"),
        ("2026-02-31", "2026-02-28"),
        (1, "1970-01-01"),
    ],
)
def test_existing_date_and_timezone_normalization_is_preserved(
    field: str,
    value: date | datetime | int | str,
    expected: str,
) -> None:
    result = param.StaPlans.model_validate({**BASE, field: value})
    assert getattr(result, field) == expected


def test_no_new_rule_rejects_reversed_dates_or_a_long_date_range() -> None:
    assert param.StaPlans.model_validate_params(
        {**BASE, "start_date": "2026-10-18", "end_date": "2026-10-01"}
    ) == {**DEFAULT_BODY, "dateBegin": "2026-10-18", "dateEnd": "2026-10-01"}
    assert (
        param.StaPlans.model_validate_params({**BASE, "start_date": "2020-01-01"})[
            "dateBegin"
        ]
        == "2020-01-01"
    )


@pytest.mark.parametrize(
    "page,length", [(0, 0), (1, 1), (2, 200), ("0", "200")]
)
def test_pagination_keeps_zero_and_integer_coercion_and_allows_maximum(
    page: bool | int | str,
    length: bool | int | str,
) -> None:
    body = param.StaPlans.model_validate_params(
        {**BASE, "page": page, "length": length}
    )
    assert body == {**DEFAULT_BODY, "page": int(page), "length": int(length)}
    assert type(body["page"]) is type(body["length"]) is int


@pytest.mark.parametrize("value", [201, "201", 1000])
def test_length_above_server_limit_keeps_basic_integer_conversion_and_is_forwarded(value: int | str) -> None:
    body = param.StaPlans.model_validate_params({**BASE, "length": value})
    assert body == {**DEFAULT_BODY, "length": int(value)}
    assert type(body["length"]) is int


def test_length_schema_keeps_basic_type_without_a_local_server_upper_bound() -> None:
    field = param.StaPlans.model_json_schema()["properties"]["length"]
    assert field["type"] == "integer" and field["minimum"] == 0
    assert "maximum" not in field


def test_length_over_server_limit_reaches_http_and_propagates_existing_sdk_business_error(monkeypatch: pytest.MonkeyPatch) -> None:
    # Synthetic replay of the observed HTTP200/code400 envelope; no real request or private metadata.
    payload = json.dumps({"code": 400, "message": "每页条数最大值为 200", "errorDetails": None,
                          "requestId": "synthetic-boundary-request", "responseTime": "2001-01-01T00:00:00",
                          "data": None}).encode()
    calls = []

    @asynccontextmanager
    async def request(
        session: ClientSession,
        method: str,
        url: str,
        **options: object,
    ) -> AsyncIterator[SimpleNamespace]:
        calls.append((method, url, options))
        yield SimpleNamespace(status=200, reason="synthetic", read=AsyncMock(return_value=payload))

    monkeypatch.setattr(ClientSession, "request", request)
    monkeypatch.setattr(schema.StaPlans, "model_validate", Mock(side_effect=AssertionError("Business error must precede response Schema")))

    async def run() -> None:
        async with API("0" * 16, "synthetic-boundary-secret") as client:
            client._state.access_token = "synthetic-boundary-token"
            with pytest.raises(errors.InvalidApiUrlError) as caught:
                await client.fba.StaPlans(**BASE, length=201)
            assert "每页条数最大值为 200" in str(caught.value)
            assert "错误代码: 400" in str(caught.value)
            assert not isinstance(caught.value, errors.InvalidParametersError)

    asyncio.run(run())
    assert len(calls) == 1
    method, url, options = calls[0]
    assert (method, url) == ("POST", route.STA_PLANS)
    assert options["headers"] == {"Authorization": "Bearer synthetic-boundary-token"}
    assert "access_token" not in options["params"]
    assert options["json"] == {**DEFAULT_BODY, "length": 201}
    schema.StaPlans.model_validate.assert_not_called()


@pytest.mark.parametrize(
    "changes",
    [
        {"date_type": 0},
        {"date_type": 3},
        {"date_type": "3"},
        {"date_type": None},
        {"statuses": "UNKNOWN"},
        {"statuses": ["ACTIVE", "CLOSED"]},
        {"statuses": [""]},
        {"statuses": [None]},
        {"length": True}, {"length": False}, {"page": True}, {"page": False},
        {"length": -1},
        {"length": None},
        {"page": -1},
        {"page": None},
        {"start_date": None},
        {"end_date": "not-a-date"},
        {"plan_name": " "},
        {"shipment_ids": [""]},
        {"shipment_ids": [10001]},
        {"sids": []},
        {"sids": "10001"},
        {"sids": [-1]},
        {"sids": True},
        {"sids": False},
        {"sids": (10002, 0, False, 10002)},
    ],
)
def test_invalid_parameters_raise_before_any_sdk_request(
    changes: dict[str, int | list[int | str | None] | str | None],
) -> None:
    signed = AsyncMock(return_value=synthetic_response())
    with pytest.raises(errors.InvalidParametersError) as caught:
        asyncio.run(
            FbaAPI.StaPlans(
                SimpleNamespace(_request_with_sign=signed), **{**BASE, **changes}
            )
        )
    assert isinstance(caught.value.__cause__, ValidationError)
    signed.assert_not_awaited()


@pytest.mark.parametrize(
    "options,expected",
    [
        ({}, DEFAULT_BODY),
        (
            {"plan_name": None, "shipment_ids": None, "statuses": None, "sids": None},
            DEFAULT_BODY,
        ),
        (
            {
                "shipment_ids": [],
                "statuses": [],
                "sids": [0, 1],
                "page": 0,
                "length": 0,
            },
            {
                **DEFAULT_BODY,
                "shipmentIdList": [],
                "statusList": [],
                "sids": [0, 1],
                "page": 0,
                "length": 0,
            },
        ),
        (
            {
                "plan_name": " STA示例计划 ",
                "shipment_ids": " FBA000000001 ",
                "statuses": " ACTIVE ",
                "sids": 10001,
            },
            {
                **DEFAULT_BODY,
                "planName": "STA示例计划",
                "shipmentIdList": ["FBA000000001"],
                "statusList": ["ACTIVE"],
                "sids": [10001],
            },
        ),
    ],
)
def test_sdk_uses_sta_route_exact_body_and_its_existing_header_default(
    options: dict[str, int | list[bool | int] | str | None], expected: dict[str, int | list[bool | int | str] | str]
) -> None:
    signed = AsyncMock(return_value=synthetic_response())
    result = asyncio.run(
        FbaAPI.StaPlans(SimpleNamespace(_request_with_sign=signed), **BASE, **options)
    )
    assert route.STA_PLANS == "/amzStaServer/openapi/inbound-plan/page"
    signed.assert_awaited_once_with("POST", route.STA_PLANS, body=expected)
    assert type(result) is schema.StaPlans
    assert result.response_count == len(result.data) == 1
    assert result.total_count == 3
    assert type(result.data[0]) is schema.StaPlan
    assert type(result.data[0].shipments[0]) is schema.StaPlanShipment
    assert type(result.data[0].items[0]) is schema.StaPlanItem


def test_public_sdk_http_replay_parses_full_synthetic_schema_without_v2_header(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []
    payload = json.dumps(synthetic_response()).encode()

    @asynccontextmanager
    async def request(
        session: ClientSession,
        method: str,
        url: str,
        **options: object,
    ) -> AsyncIterator[SimpleNamespace]:
        calls.append((method, url, options))
        yield SimpleNamespace(
            status=200, reason="synthetic", read=AsyncMock(return_value=payload)
        )

    monkeypatch.setattr(ClientSession, "request", request)

    async def run() -> None:
        async with API("0" * 16, "synthetic-sta-plans-secret") as client:
            client._state.access_token = "synthetic-sta-plans-token"
            result = await client.fba.StaPlans(
                date(2026, 10, 1),
                datetime(2026, 10, 18, 23, 30, tzinfo=timezone.utc),
                2,
                statuses=["ACTIVE", "ERRORED"],
                sids=[10001],
                length=200,
            )
        assert type(result) is schema.StaPlans
        assert result.model_dump() == {
            "code": 0,
            "message": "success",
            "errors": [],
            "request_id": "synthetic-sta-plans-request",
            "response_time": "2026-10-18 12:00:00",
            "response_count": 1,
            "total_count": 3,
            "data": [
                {
                    "sid": 10001,
                    "inbound_plan_id": "wf00000000-0000-0000-0000-000000000001",
                    "plan_name": "STA示例计划",
                    "status": "ACTIVE",
                    "position_type": "2",
                    "create_time": "2026-10-01 09:00",
                    "plan_create_time": "2026-10-01 09:01",
                    "update_time": "2026-10-18 10:00",
                    "plan_update_time": "2026-10-18 10:01",
                    "shipments": [
                        {
                            "shipment_id": "sh00000000-0000-0000-0000-000000000001",
                            "shipment_confirmation_id": "FBA000000001",
                            "shipment_status": "SHIPPED",
                            "pick_up_id": "",
                            "freight_bill_number": "SYNTHETIC-WAYBILL-001",
                        }
                    ],
                    "items": [
                        {
                            "asin": "B000000001",
                            "parent_asin": "B000000002",
                            "msku": "SYNTHETIC-MSKU-001",
                            "lsku": "SYNTHETIC-SKU-001",
                            "fnsku": "X000000001",
                            "product_name": "示例商品",
                            "title": "Synthetic Product",
                            "thumbnail_url": "https://example.com/product.jpg",
                            "prep_owner": "SELLER",
                            "label_owner": "SELLER",
                            "expiration_date": "",
                            "item_qty": 6,
                        }
                    ],
                }
            ],
        }

    asyncio.run(run())
    assert len(calls) == 1
    method, url, options = calls[0]
    assert (method, url) == ("POST", "/amzStaServer/openapi/inbound-plan/page")
    assert options["headers"] == {"Authorization": "Bearer synthetic-sta-plans-token"}
    assert "access_token" not in options["params"]
    assert options["json"] == {
        **DEFAULT_BODY,
        "dateType": 2,
        "statusList": ["ACTIVE", "ERRORED"],
        "sids": [10001],
    }
