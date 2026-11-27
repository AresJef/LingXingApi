"""基础读取与批量改名的离线回归，所有响应均为合成数据。"""

from __future__ import annotations

import asyncio
from copy import deepcopy
from datetime import date, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from lingxingapi import API, errors
from lingxingapi.basic import param, route, schema
from lingxingapi.basic.api import BasicAPI
from test_bearer_auth import APP_ID, TOKEN, assert_signed_send, capture_transport


@pytest.mark.parametrize(
    "method, arguments, expected_request",
    [
        pytest.param("Marketplaces", {}, ("GET", "/erp/sc/data/seller/allMarketplace", None), id="Marketplaces"),
        pytest.param(
            "States", {"country_code": " us "},
            ("POST", "/erp/sc/data/worldState/lists", {"country_code": "us"}), id="States",
        ),
        pytest.param("Sellers", {}, ("GET", "/erp/sc/data/seller/lists", None), id="Sellers"),
        pytest.param("ConceptSellers", {}, ("GET", "/erp/sc/data/seller/conceptLists", None), id="ConceptSellers"),
        pytest.param("Accounts", {}, ("GET", "/erp/sc/data/account/lists", None), id="Accounts"),
        pytest.param(
            "ExchangeRates", {"date": "2026-09-17"},
            ("POST", "/erp/sc/routing/finance/currency/currencyMonth", {"date": "2026-09"}), id="ExchangeRates-string",
        ),
        pytest.param(
            "ExchangeRates", {"date": date(2026, 9, 17)},
            ("POST", "/erp/sc/routing/finance/currency/currencyMonth", {"date": "2026-09"}), id="ExchangeRates-date",
        ),
        pytest.param(
            "ExchangeRates", {"date": datetime(2026, 9, 17, 12)},
            ("POST", "/erp/sc/routing/finance/currency/currencyMonth", {"date": "2026-09"}), id="ExchangeRates-datetime",
        ),
    ],
)
def test_public_basic_read_sends_exact_request(
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    arguments: dict[str, date | datetime | str],
    expected_request: tuple[str, str, dict[str, str] | None],
) -> None:
    sends = capture_transport(monkeypatch, lambda _: {"code": 0, "data": []})

    async def request() -> schema.ExchangeRates | schema.Marketplaces:
        async with API(APP_ID, "synthetic-bearer-secret") as client:
            client._state.access_token = TOKEN
            result = await getattr(client.basic, method)(**arguments)
            send, = sends
            assert (send["method"], send["url"], send["body"]) == expected_request
            assert set(send["query"]) == {"app_key", "timestamp", "sign"}
            assert "X-API-VERSION" not in send["headers"]
            assert_signed_send(client, send, TOKEN)
            return result

    result = asyncio.run(request())
    assert type(result) is getattr(schema, method)
    assert result.data == []


@pytest.mark.parametrize("method, arguments", [
    pytest.param("States", {"country_code": None}, id="States-null"),
    pytest.param("States", {"country_code": " "}, id="States-blank"),
    pytest.param("States", {"country_code": "U"}, id="States-short"),
    pytest.param("States", {"country_code": "USA"}, id="States-long"),
    pytest.param("ExchangeRates", {}, id="ExchangeRates-omitted"),
    pytest.param("ExchangeRates", {"date": None}, id="ExchangeRates-null"),
    pytest.param("ExchangeRates", {"date": "invalid-date"}, id="ExchangeRates-invalid"),
])
def test_invalid_basic_read_does_not_send(
    monkeypatch: pytest.MonkeyPatch,
    method: str,
    arguments: dict[str, str | None],
) -> None:
    sends = capture_transport(monkeypatch, lambda _: pytest.fail("无效参数不应发送请求"))

    async def request() -> None:
        async with API(APP_ID, "synthetic-bearer-secret") as client:
            client._state.access_token = TOKEN
            await getattr(client.basic, method)(**arguments)

    with pytest.raises(errors.InvalidParametersError) as caught:
        asyncio.run(request())
    assert isinstance(caught.value.__cause__, ValidationError)
    assert sends == []


def rename_items(count: int) -> list[dict[str, object]]:
    return [{"sid": number, "name": f"sample-{number}"} for number in range(1, count + 1)]


def rename_response(count: int) -> dict[str, object]:
    return {
        "code": 0,
        "message": "success",
        "error_details": [],
        "request_id": "synthetic-rename-response",
        "response_time": "2026-10-10 00:00:00",
        "data": {"success_num": count, "failure_num": 0, "failure_detail": []},
    }


@pytest.mark.parametrize("container", [list, tuple])
@pytest.mark.parametrize("key", ["renames", "sid_name_list"])
@pytest.mark.parametrize("count", [1, 2, 10])
def test_rename_batch_preserves_wire_fields_order_and_input(
    container: type[object],
    key: str,
    count: int,
) -> None:
    items = rename_items(count)
    items[0]["name"] = "  sample-1  "
    data = {key: container(items)}
    before = deepcopy(data)
    expected = rename_items(count)

    assert param.RenameSellers.model_validate_params(data) == {"sid_name_list": expected}
    assert data == before


@pytest.mark.parametrize("key", ["renames", "sid_name_list"])
def test_direct_single_rename_dictionary_remains_supported(key: str) -> None:
    item = {"sid": 1, "name": "sample-1"}
    assert param.RenameSellers.model_validate_params({key: item}) == {"sid_name_list": [item]}


@pytest.mark.parametrize("container", [list, tuple])
@pytest.mark.parametrize("key", ["renames", "sid_name_list"])
def test_empty_rename_batch_reports_validation_error(container: type[object], key: str) -> None:
    with pytest.raises(ValidationError, match="必须提供至少一个 rename"):
        param.RenameSellers.model_validate_params({key: container()})


@pytest.mark.parametrize(
    "item",
    [
        {},
        {"name": "sample"},
        {"sid": 1},
        {"sid": -1, "name": "sample"},
        {"sid": "invalid", "name": "sample"},
        {"sid": 1.5, "name": "sample"},
        {"sid": 1, "name": ""},
        {"sid": 1, "name": "   "},
        {"sid": 1, "name": None},
        {"sid": 1, "name": 123},
        None,
        "invalid",
    ],
    ids=["empty", "missing-sid", "missing-name", "negative-sid", "invalid-sid",
         "fractional-sid", "empty-name", "blank-name", "null-name", "numeric-name",
         "null-item", "string-item"],
)
def test_invalid_rename_item_is_rejected_before_api_request(
    item: dict[str, float | int | str | None] | str | None,
) -> None:
    items = [rename_items(1)[0], item]
    before = deepcopy(items)
    with pytest.raises(ValidationError):
        param.RenameSellers.model_validate_params({"renames": items})

    signed = AsyncMock()
    api = SimpleNamespace(_request_with_sign=signed)
    with pytest.raises(errors.InvalidParametersError) as caught:
        asyncio.run(BasicAPI.RenameSellers(api, *items))
    assert isinstance(caught.value.__cause__, ValidationError)
    signed.assert_not_awaited()
    assert items == before


@pytest.mark.parametrize("count", [1, 2, 10])
def test_api_rename_batch_validates_and_sends_exact_synthetic_body(count: int) -> None:
    items = rename_items(count)
    signed = AsyncMock(return_value=rename_response(count))
    api = SimpleNamespace(_request_with_sign=signed)

    result = asyncio.run(BasicAPI.RenameSellers(api, *items))

    signed.assert_awaited_once_with("POST", route.RENAME_SELLERS, body={"sid_name_list": items})
    assert isinstance(result, schema.RenameSellersResult)
    assert result.data.success == count
    assert result.data.failure == 0
    assert result.data.failure_detail == []


def test_api_empty_rename_batch_keeps_validation_cause_and_never_sends() -> None:
    signed = AsyncMock()
    api = SimpleNamespace(_request_with_sign=signed)
    with pytest.raises(errors.InvalidParametersError) as caught:
        asyncio.run(BasicAPI.RenameSellers(api))
    assert isinstance(caught.value.__cause__, ValidationError)
    assert "必须提供至少一个 rename" in str(caught.value.__cause__)
    signed.assert_not_awaited()


@pytest.mark.parametrize("container", [list, tuple])
def test_above_documented_limit_keeps_existing_model_behavior(container: type[object]) -> None:
    # 当前模型未实施文档中的 10 项上限；本次只修复未赋值变量，不新增数量规则。
    items = rename_items(11)
    assert param.RenameSellers.model_validate_params({"renames": container(items)}) == {
        "sid_name_list": items,
    }


def test_above_documented_limit_keeps_existing_api_behavior_with_mock() -> None:
    # 仅调用模拟传输，确认现状；不向领星发出真实改名请求。
    items = rename_items(11)
    signed = AsyncMock(return_value=rename_response(11))
    api = SimpleNamespace(_request_with_sign=signed)
    result = asyncio.run(BasicAPI.RenameSellers(api, *items))
    signed.assert_awaited_once_with("POST", route.RENAME_SELLERS, body={"sid_name_list": items})
    assert result.data.success == 11
