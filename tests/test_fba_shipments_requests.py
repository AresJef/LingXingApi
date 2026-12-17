"""Shipments parameters and SDK transport; every replayed response is synthetic."""

from __future__ import annotations

from collections.abc import AsyncIterator
import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
from datetime import date, datetime, timezone
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

from aiohttp import ClientSession
import pytest
from pydantic import ValidationError

from lingxingapi import API, errors
from lingxingapi.fba import param, route, schema
from lingxingapi.fba.api import FbaAPI
from shipments_helpers import synthetic_response

BASE = {"sids": [10001], "start_date": "2026-10-01", "end_date": "2026-10-20"}
DEFAULT_BODY = {"sid": "10001", "start_date": "2026-10-01", "end_date": "2026-10-20"}
NONE_OPTIONS = {
    "sub_start_date": None,
    "sub_end_date": None,
    "sub_date_type": None,
    "shipment_ids": None,
    "shipment_statuses": None,
    "offset": None,
    "length": None,
}


@pytest.mark.parametrize(
    "values",
    [
        BASE,
        {"sid": [10001], "start_date": "2026-10-01", "end_date": "2026-10-20"},
        {**BASE, **NONE_OPTIONS},
    ],
)
def test_field_names_wire_aliases_and_none_omit_unset_pagination_and_filters(values: dict[str, list[int] | str | None]) -> None:
    before = deepcopy(values)
    assert param.Shipments.model_validate_params(values) == DEFAULT_BODY
    assert values == before


@pytest.mark.parametrize("field", ["sids", "start_date", "end_date"])
def test_required_arguments_remain_required_in_parameter_model_and_sdk(field: str) -> None:
    values = deepcopy(BASE)
    del values[field]
    with pytest.raises(ValidationError) as caught:
        param.Shipments.model_validate(values)
    alias = "sid" if field == "sids" else field
    assert [(entry["loc"], entry["type"]) for entry in caught.value.errors()] == [
        ((alias,), "missing")
    ]
    signed = AsyncMock(return_value=synthetic_response())
    with pytest.raises(TypeError):
        asyncio.run(
            FbaAPI.Shipments(SimpleNamespace(_request_with_sign=signed), **values)
        )
    signed.assert_not_awaited()


@pytest.mark.parametrize(
    "values",
    [
        {
            **BASE,
            "sids": (10001, 0, 10001),
            "sub_start_date": date(2026, 10, 2),
            "sub_end_date": datetime(2026, 10, 19, 23, 30),
            "sub_date_type": 1,
            "shipment_ids": (" FBA000000001 ", "FBA000000002"),
            "shipment_statuses": [" SHIPPED ", "WORKING"],
            "offset": "2",
            "length": "10",
        },
        {
            "sid": (10001, 0, 10001),
            "start_date": "2026-10-01",
            "end_date": "2026-10-20",
            "start_extra_date": date(2026, 10, 2),
            "end_extra_date": datetime(2026, 10, 19, 23, 30),
            "extra_date_field": "update",
            "shipment_id": (" FBA000000001 ", "FBA000000002"),
            "shipment_status": [" SHIPPED ", "WORKING"],
            "offset": "2",
            "length": "10",
        },
    ],
)
def test_all_filters_keep_the_existing_request_aliases_and_normalization(
    values: dict[str, date | datetime | int | list[str] | str | tuple[int | str, ...]],
) -> None:
    before = deepcopy(values)
    assert param.Shipments.model_validate_params(values) == {
        **DEFAULT_BODY,
        "sid": "10001,0,10001",
        "start_extra_date": "2026-10-02",
        "end_extra_date": "2026-10-19",
        "extra_date_field": "update",
        "shipment_id": "FBA000000001,FBA000000002",
        "shipment_status": "SHIPPED,WORKING",
        "offset": 2,
        "length": 10,
    }
    assert values == before


@pytest.mark.parametrize(
    "value,expected",
    [
        (10001, "10001"),
        (0, "0"),
        ((10002, 0, 1, 10002), "10002,0,1,10002"),
    ],
)
def test_shop_ids_keep_existing_zero_order_and_duplicate_conversion(
    value: int | tuple[int, int, int, int], expected: str
) -> None:
    before = deepcopy(value)
    assert param.Shipments.model_validate_params({**BASE, "sids": value}) == {
        **DEFAULT_BODY,
        "sid": expected,
    }
    assert value == before


@pytest.mark.parametrize("field", ["shipment_ids", "shipment_statuses"])
@pytest.mark.parametrize(
    "value,expected",
    [
        (" FBA000000001 ", "FBA000000001"),
        ([" one ", "two", "one"], "one,two,one"),
        (("one", "two"), "one,two"),
        ("one,two", "one,two"),
        ([], ""),
        ((), ""),
    ],
)
def test_string_filters_keep_single_multiple_empty_and_comma_string_behavior(
    field: str, value: list[str] | str | tuple[str, ...], expected: str
) -> None:
    before = deepcopy(value)
    alias = {"shipment_ids": "shipment_id", "shipment_statuses": "shipment_status"}[
        field
    ]
    assert param.Shipments.model_validate_params({**BASE, field: value}) == {
        **DEFAULT_BODY,
        alias: expected,
    }
    assert value == before


@pytest.mark.parametrize(
    "status",
    [
        "WORKING",
        "READY_TO_SHIP",
        "SHIPPED",
        "RECEIVING",
        "CLOSED",
        "CANCELLED",
        "DELETED",
        "UNKNOWN",
        "lowercase",
    ],
)
def test_statuses_preserve_existing_nonempty_string_validation_without_new_enum(status: str) -> None:
    assert param.Shipments.model_validate_params(
        {**BASE, "shipment_statuses": f" {status} "}
    ) == {**DEFAULT_BODY, "shipment_status": status}


@pytest.mark.parametrize(
    "field", ["start_date", "end_date", "sub_start_date", "sub_end_date"]
)
@pytest.mark.parametrize(
    "value,expected",
    [
        ("2026-10-01", "2026-10-01"),
        (date(2026, 10, 1), "2026-10-01"),
        (datetime(2026, 10, 1, 23, 30, tzinfo=timezone.utc), "2026-10-01"),
        ("2026-10-01T23:30:00-05:00", "2026-10-01"),
        ("2026-10", "2026-10-01"),
        ("2026-02-31", "2026-02-28"),
        (1, "1970-01-01"),
    ],
)
def test_all_date_fields_keep_existing_date_and_timezone_normalization(
    field: str, value: date | datetime | int | str, expected: str
) -> None:
    result = param.Shipments.model_validate({**BASE, field: value})
    assert getattr(result, field) == expected


@pytest.mark.parametrize("value", [1, 1.0, True, "update"])
def test_sub_date_type_preserves_supported_existing_conversion(value: bool | float | int | str) -> None:
    assert param.Shipments.model_validate_params({**BASE, "sub_date_type": value}) == {
        **DEFAULT_BODY,
        "extra_date_field": "update",
    }


def test_reversed_dates_and_independent_sub_filters_keep_existing_behavior() -> None:
    assert param.Shipments.model_validate_params(
        {
            **BASE,
            "start_date": "2026-10-20",
            "end_date": "2026-10-01",
            "sub_start_date": "2026-10-02",
        }
    ) == {
        **DEFAULT_BODY,
        "start_date": "2026-10-20",
        "end_date": "2026-10-01",
        "start_extra_date": "2026-10-02",
    }
    assert param.Shipments.model_validate_params({**BASE, "sub_date_type": 1}) == {
        **DEFAULT_BODY,
        "extra_date_field": "update",
    }


@pytest.mark.parametrize(
    "offset,length",
    [(0, 0), (1, 1), (2, 1000), ("0", "1000"), (1001, 1001)],
)
def test_pagination_preserves_zero_integer_conversion_and_no_local_upper_bound(
    offset: bool | int | str, length: bool | int | str
) -> None:
    body = param.Shipments.model_validate_params(
        {**BASE, "offset": offset, "length": length}
    )
    assert body == {**DEFAULT_BODY, "offset": int(offset), "length": int(length)}
    assert type(body["offset"]) is type(body["length"]) is int


@pytest.mark.parametrize(
    "changes",
    [
        {"sids": []},
        {"sids": "10001"},
        {"sids": [-1]},
        {"sids": True},
        {"sids": False},
        {"sids": (10002, 0, False, 10002)},
        {"sids": [None]},
        {"sids": 1.5},
        {"sids": None},
        {"start_date": None},
        {"end_date": "not-a-date"},
        {"sub_start_date": "not-a-date"},
        {"sub_end_date": []},
        {"sub_date_type": 0},
        {"sub_date_type": 2},
        {"sub_date_type": "1"},
        {"sub_date_type": " update "},
        {"shipment_ids": " "},
        {"shipment_ids": [""]},
        {"shipment_ids": [10001]},
        {"shipment_ids": [None]},
        {"shipment_statuses": " "},
        {"shipment_statuses": [""]},
        {"shipment_statuses": [None]},
        {"shipment_statuses": 1},
        {"offset": False}, {"length": True},
        {"offset": -1},
        {"offset": 1.5},
        {"offset": "invalid"},
        {"length": -1},
        {"length": 1.5},
        {"length": "invalid"},
    ],
)
def test_invalid_parameters_raise_before_any_sdk_request(
    changes: dict[str, float | int | list[int | str | None] | str | None],
) -> None:
    signed = AsyncMock(return_value=synthetic_response())
    with pytest.raises(errors.InvalidParametersError) as caught:
        asyncio.run(
            FbaAPI.Shipments(
                SimpleNamespace(_request_with_sign=signed), **{**BASE, **changes}
            )
        )
    assert isinstance(caught.value.__cause__, ValidationError)
    signed.assert_not_awaited()


@pytest.mark.parametrize(
    "options,expected",
    [
        ({}, DEFAULT_BODY),
        (NONE_OPTIONS, DEFAULT_BODY),
        (
            {
                "sids": 0,
                "shipment_ids": [],
                "shipment_statuses": [],
                "offset": 0,
                "length": 0,
            },
            {
                **DEFAULT_BODY,
                "sid": "0",
                "shipment_id": "",
                "shipment_status": "",
                "offset": 0,
                "length": 0,
            },
        ),
        (
            {
                "sub_start_date": date(2026, 10, 2),
                "sub_end_date": date(2026, 10, 19),
                "sub_date_type": 1,
                "shipment_ids": [" FBA000000001 ", "FBA000000002"],
                "shipment_statuses": [" SHIPPED ", "WORKING"],
                "offset": 2,
                "length": 1,
            },
            {
                **DEFAULT_BODY,
                "start_extra_date": "2026-10-02",
                "end_extra_date": "2026-10-19",
                "extra_date_field": "update",
                "shipment_id": "FBA000000001,FBA000000002",
                "shipment_status": "SHIPPED,WORKING",
                "offset": 2,
                "length": 1,
            },
        ),
    ],
)
def test_sdk_uses_post_shipments_route_exact_body_and_existing_header_default(
    options: dict[str, date | int | list[str] | None], expected: dict[str, int | str]
) -> None:
    signed = AsyncMock(return_value=synthetic_response())
    result = asyncio.run(
        FbaAPI.Shipments(
            SimpleNamespace(_request_with_sign=signed), **{**BASE, **options}
        )
    )
    assert route.SHIPMENTS == "/erp/sc/data/fba_report/shipmentList"
    signed.assert_awaited_once_with("POST", route.SHIPMENTS, body=expected)
    assert type(result) is schema.Shipments
    assert result.response_count == len(result.data) == 2
    assert result.total_count == 3
    assert all(type(shipment) is schema.Shipment for shipment in result.data)
    assert all(
        type(item) is schema.ShipmentItem
        for shipment in result.data
        for item in shipment.items
    )


def test_public_sdk_http_replay_uses_complete_synthetic_response_without_v2_header(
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
        async with API("0" * 16, "synthetic-shipments-secret") as client:
            client._state.access_token = "synthetic-shipments-token"
            result = await client.fba.Shipments(
                0,
                date(2026, 10, 1),
                datetime(2026, 10, 20, 23, 30, tzinfo=timezone.utc),
                sub_start_date=date(2026, 10, 2),
                sub_end_date=date(2026, 10, 19),
                sub_date_type=1,
                shipment_ids=[" FBA000000001 ", "FBA000000002"],
                shipment_statuses=[" SHIPPED ", "WORKING"],
                offset=0,
                length=0,
            )
        assert type(result) is schema.Shipments
        assert result.response_count == len(result.data) == 2
        assert result.total_count == 3
        assert [shipment.is_awd for shipment in result.data] == [0, 0]
        assert [shipment.remark for shipment in result.data] == ["", ""]
        assert [item.asin for shipment in result.data for item in shipment.items] == [
            "B000000001",
            "B000000002",
        ]
        assert result.model_dump() == json.loads(result.model_dump_json())

    asyncio.run(run())
    assert len(calls) == 1
    method, url, options = calls[0]
    assert (method, url) == ("POST", "/erp/sc/data/fba_report/shipmentList")
    assert options["headers"] == {"Authorization": "Bearer synthetic-shipments-token"}
    assert "access_token" not in options["params"]
    assert options["json"] == {
        **DEFAULT_BODY,
        "sid": "0",
        "start_extra_date": "2026-10-02",
        "end_extra_date": "2026-10-19",
        "extra_date_field": "update",
        "shipment_id": "FBA000000001,FBA000000002",
        "shipment_status": "SHIPPED,WORKING",
        "offset": 0,
        "length": 0,
    }
