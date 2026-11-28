"""Wire tests for the Warehouse FBA inventory v2 search parameters."""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace

import pytest

from lingxingapi.warehourse import route
from lingxingapi.warehourse.api import WarehouseAPI


def request_body(arguments: dict[str, object]) -> dict[str, object]:
    captured: list[dict[str, object]] = []

    async def send(method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        assert (method, url) == ("POST", route.FBA_INVENTORY_DETAILS)
        captured.append(body)
        # Synthetic empty response; this test verifies the outgoing parameters, not upstream matches.
        return {"code": 0, "message": "success", "data": [], "total": 0}

    result = asyncio.run(WarehouseAPI.FbaInventoryDetails(SimpleNamespace(_request_with_sign=send), **arguments))
    assert result.data == []
    [body] = captured
    assert type(body["query_fba_storage_quantity_list"]) is int
    assert body["query_fba_storage_quantity_list"] == 1
    return body


@pytest.mark.parametrize(
    ("field", "label", "wire_field"),
    [
        ("msku", "MSKU", "seller_sku"),
        ("lsku", "SKU", "sku"),
        ("fnsku", "FNSKU", "fnsku"),
        ("product_name", "品名", "product_name"),
        ("asin", "ASIN", "asin"),
        ("parent_asin", "父ASIN", "parent_asin"),
        ("spu", "SPU", "spu"),
        ("spu_name", "款名", "spu_name"),
    ],
)
def test_advanced_search_dimension(field: str, label: str, wire_field: str) -> None:
    body = request_body({"advanced_search": {field: '0001-示例"🧪'}})
    assert "advanced_search" not in body
    payload = body["senior_search_list"]
    assert type(payload) is str
    assert json.loads(payload) == [
        {"name": label, "search_field": wire_field, "search_value": ['0001-示例"🧪']}
    ]


def test_advanced_search_and_ordinary_search_can_use_same_field() -> None:
    body = request_body(
        {
            "sids": [9002, 9001, 9002],
            "search_field": "msku",
            "search_value": "ordinary",
            "advanced_search": {"msku": ["001", "002"], "spu_name": "示例款名"},
        }
    )
    assert body["sid"] == "9002,9001,9002"
    assert body["search_field"] == "seller_sku" and body["search_value"] == "ordinary"
    assert body["senior_search_list"] == (
        '[{"name":"MSKU","search_field":"seller_sku","search_value":["001","002"]},'
        '{"name":"款名","search_field":"spu_name","search_value":["示例款名"]}]'
    )


def test_optional_v2_search_parameters_do_not_change_default_request() -> None:
    assert request_body({}) == request_body({"advanced_search": None, "sids": None}) == {
        "query_fba_storage_quantity_list": 1
    }
    assert request_body({"sids": 9001}) == {"query_fba_storage_quantity_list": 1, "sid": "9001"}
