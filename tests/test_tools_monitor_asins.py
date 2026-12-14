"""Offline contract checks for the competitive monitor query."""

from __future__ import annotations

import ast
import asyncio
import hashlib
import json
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from documentation_contract import documentation_example

from lingxingapi import API
from lingxingapi.tools import param, route, schema
from lingxingapi.tools.api import ToolsAPI


def test_monitor_asins_preserves_request_and_exposes_approved_names(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Synthetic contract case, not an upstream collection.
    row = {
        "monitor_status": 1, "level_name": "A", "creator_uid": "8001",
        "creator": "示例员工", "monitor_uids": ["8001"], "last_update_event": [],
        "mid": 5, "asin": "TESTASIN01", "parent": None, "children": [],
        "title": "示例竞品", "asin_url": "", "search_term": "", "price": "8.00",
        "list_price": "10.50", "currency": "€", "buybox_price": "8.00",
        "init_buybox_price": "9.00", "buybox_currency": "€", "buybox_usd_price": "8.80",
        "avg_price": "7.75", "avg_currency": "$", "bought_num": "100",
        "star": "4.0", "review_num": "11", "big_category": "示例大类",
        "big_category_rank": "2", "init_big_category_rank": 3,
        "small_ranks": [{"small_category_text": "示例小类", "small_rank": 1, "init_small_rank": 4}],
        "fba_seller_num": 2, "init_fba_seller_num": 1, "fbm_seller_num": 4,
        "init_fbm_seller_num": 3, "main_image": "", "thumbnail": [],
        "featurebullets": [], "item_weight": None, "product_dimensions": "",
        "category_list": [], "rating": "0", "listing_adjustment_enum": 8,
    }
    request = AsyncMock(return_value={"data": [row], "total": 9})
    monkeypatch.setattr(ToolsAPI, "_request_with_sign", request)
    result = asyncio.run(
        API("0" * 16, "offline").tools.MonitorAsins(
            search_value=["TESTASIN01", "TESTASIN02"], monitor_levels=[0, 1],
            start_time="2035-01-01", offset=3, length=2,
        )
    )
    request.assert_awaited_once_with(
        "POST", route.MONITOR_ASINS,
        body={"search_field": "asin", "search_value": "TESTASIN01,TESTASIN02",
              "levels": [0, 1], "start_time": "2035-01-01 00:00:00", "offset": 3, "length": 2},
    )
    assert result.response_count == 1 and result.total_count == 9
    assert result.data[0].model_dump() == {
        "monitor_status": 1, "monitor_level": "A", "monitor_creator_id": "8001",
        "monitor_creator_name": "示例员工", "monitor_user_ids": ["8001"],
        "latest_update_events": [], "mid": 5, "asin": "TESTASIN01",
        "parent_asin": "", "child_asins": [], "title": "示例竞品",
        "asin_url": "", "search_term": "", "price": 8.0, "list_price": 10.5,
        "price_currency_symbol": "€", "buybox_price": 8.0, "buybox_initial_price": 9.0,
        "buybox_currency_symbol": "€", "buybox_price_usd": 8.8, "avg_price_30d": 7.75,
        "avg_price_currency_symbol": "$", "sales_qty_30d": 100, "review_stars": "4.0",
        "review_count": "11", "category": "示例大类", "category_rank": "2",
        "category_initial_rank": 3, "subcategories": [
            {"subcategory": "示例小类", "subcategory_rank": 1, "subcategory_initial_rank": 4},
        ],
        "fba_seller_count": 2, "fba_seller_initial_count": 1, "fbm_seller_count": 4,
        "fbm_seller_initial_count": 3, "image_url": "", "images": [],
        "bullet_points": [], "item_weight": "", "product_dimensions": "", "asin_categories": [],
    }
    assert tuple(result.data[0].model_dump()) == tuple(type(result.data[0]).model_fields)


FIXTURE = Path(__file__).parent / "fixtures/tools/monitor_asins.json"


def test_paired_fixture_and_documentation(monkeypatch: pytest.MonkeyPatch) -> None:
    content = FIXTURE.read_bytes()
    assert hashlib.sha256(content).hexdigest() == "ad23eed8ccd3ddd08a8b55c371554d3439b18c9a2ba646bb159047f2b5bd7bd6"
    case = json.loads(content)
    assert case["endpoint"] == "tools.MonitorAsins" and case["source"] == "local_raw"
    response = case["response"]
    original, = response["data"]
    assert len(original["thumbnail"]) == 7 and len(original["featurebullets"]) == 5
    assert original["asin"] == case["arguments"]["search_value"] == case["request"]["search_value"]
    assert original["monitor_uids"] == [original["creator_uid"]]
    stub = AsyncMock(return_value=response)
    monkeypatch.setattr(ToolsAPI, "_request_with_sign", stub)
    result = asyncio.run(API("0" * 16, "offline").tools.MonitorAsins(**case["arguments"]))
    stub.assert_awaited_once_with("POST", route.MONITOR_ASINS, body=case["request"])
    call, shown = documentation_example(ToolsAPI.MonitorAsins)
    assert {n.arg: ast.literal_eval(n.value) for n in call.keywords} == case["arguments"]
    actual = result.model_dump()
    record, = actual["data"]
    example = {
        k: v[:1] if isinstance(v, list) else v for k, v in record.items()
    }
    assert example["asin_categories"] == []  # Preserve the actual paired response.
    example["asin_categories"] = [{"category_name": "分类1"}]  # Official documentation only.
    assert shown == {**actual, "data": [example]}
    assert tuple(shown["data"][0]) == tuple(record)
    assert result.response_count == result.total_count == response["total"] == 1
    assert schema.MonitorAsins.model_fields["data"].examples == [[example]]
    assert param.MonitorAsins.model_fields["search_value"].examples == [case["arguments"]["search_value"]]
    for name, field in schema.MonitorAsin.model_fields.items():
        assert field.examples == [example[name]]
        assert field.description and "\n" not in field.description
    for name, field in schema.SubcategoryRank.model_fields.items():
        assert field.examples == [example["subcategories"][0][name]]


def test_documented_category_object_is_separate_from_real_empty_fixture(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The only non-empty category here is structured as in the official example.
    response = json.loads(FIXTURE.read_bytes())["response"]
    record, = response["data"]
    assert record["category_list"] == []
    expected = [{"category_name": "分类1"}]
    assert schema.MonitorAsin.model_fields["asin_categories"].examples == [expected]
    assert "examples" not in schema.MonitorAsinCategory.model_json_schema()
    assert schema.MonitorAsinCategory.model_fields["category_name"].examples == ["分类1"]
    record["category_list"] = expected
    monkeypatch.setattr(ToolsAPI, "_request_with_sign", AsyncMock(return_value=response))
    result = asyncio.run(API("0" * 16, "offline").tools.MonitorAsins())
    assert type(result.data[0].asin_categories[0]) is schema.MonitorAsinCategory
    assert result.data[0].model_dump()["asin_categories"] == [{"category_name": "分类1"}]
    for bad in (None, ["分类1"], [{}], [{"category_name": None}]):
        with pytest.raises(ValidationError):
            schema.MonitorAsin.model_validate({**record, "category_list": bad})
