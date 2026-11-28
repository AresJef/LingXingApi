"""The SDK subtype spelling is independent of the upstream keys."""
from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from lingxingapi import errors
from lingxingapi.sales.schema import PromotionOnListingDetail
from lingxingapi.warehourse import route, schema
from lingxingapi.warehourse.api import WarehouseAPI


def test_promotion_subtype_has_separate_type_and_description() -> None:
    raw = {
        "promotion_id": "SAMPLE",
        "name": "Promotion example",
        "origin_status": "Active",
        "status": 1,
        "category": 3,
        "category_text": "Activity",
        "promotion_type": 4,
        "promotion_type_text": "Purchase discount",
        "discount_price": 1.0,
        "discount_rate": 0.1,
        "promotion_start_time": "",
        "promotion_end_time": "",
    }
    output = PromotionOnListingDetail.model_validate(raw).model_dump()
    assert output["promotion_type"] == 3
    assert output["promotion_subtype"] == 4
    assert output["promotion_subtype_desc"] == "Purchase discount"
    assert {"promotion_sub_type", "promotion_sub_type_text"}.isdisjoint(output)


@pytest.mark.parametrize(
    ("value", "wire"),
    [(None, {}), (0, {"sub_types": "0"}), (2201, {"sub_types": "2201"}), ([2201, 2401, 2201], {"sub_types": "2201,2401,2201"})],
)
def test_transaction_subtypes_send_original_wire_key(
    value: int | list[int] | None, wire: dict[str, object],
) -> None:
    captures: list[dict[str, object]] = []

    async def send(method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        assert (method, url) == ("POST", route.SELLER_INVENTORY_OPERATIONS)
        captures.append(body)
        return {"data": [], "total": 0}

    api = SimpleNamespace(_request_with_sign=send)
    result = asyncio.run(WarehouseAPI.SellerInventoryOperations(api, transaction_subtypes=value))
    assert captures == [wire] and result.data == []


@pytest.mark.parametrize("value", [[], [2201, -1], "2201,2401"])
def test_invalid_transaction_subtypes_fail_before_send(value: object) -> None:
    async def send() -> None:
        pytest.fail("Invalid subtype reached the request boundary")

    api = SimpleNamespace(_request_with_sign=send)
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(WarehouseAPI.SellerInventoryOperations(api, **{"transaction_subtypes": value}))


def test_transaction_subtype_response_aliases() -> None:
    fields = schema.SellerInventoryOperation.model_fields
    assert fields["transaction_subtype"].validation_alias == "sub_type"
    assert fields["transaction_subtype_desc"].validation_alias == "sub_type_text"
    assert {"transaction_sub_type", "transaction_sub_type_desc"}.isdisjoint(fields)
