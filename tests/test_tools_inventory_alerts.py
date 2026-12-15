"""Inventory alert tests with a separate offline official-shape sample."""

from __future__ import annotations
from aiohttp import ClientSession
from contextlib import asynccontextmanager
from types import SimpleNamespace
from collections.abc import AsyncIterator


import ast
import asyncio
import inspect
import json
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from documentation_contract import documentation_example
from lingxingapi import API, errors
from lingxingapi.base.param import PageOffsetAndLength
from lingxingapi.tools import param, route, schema
from lingxingapi.tools.api import ToolsAPI


CASE = json.loads((Path(__file__).parent / "fixtures/tools/inventory_alerts_official.json").read_bytes())
ARGS = CASE["arguments"]
WIRE = CASE["request"]
OFFICIAL = CASE["response"]
ROW = OFFICIAL["data"][0]
OPTIONAL = ("alert_model_ids", "product_types", "offset", "length")
ORDER = (
    "alert_id", "alert_model_id", "alert_model_name", "alert_metric_desc", "alert_time",
    "product_type", "product_type_desc", "notification_time", "notification_methods",
    "recipient_id", "recipient_name", "handling_status", "handling_status_desc",
    "read_status", "read_status_desc",
)
INT_FIELDS = {"alert_id", "alert_model_id", "product_type", "recipient_id", "handling_status", "read_status"}


@pytest.mark.parametrize(("extra", "sent"), [
    ({}, {}),
    (dict.fromkeys(OPTIONAL), {}),
    ({"status": 0, "alert_model_ids": [], "product_types": [], "offset": 0, "length": 0},
     {"show_status": 0, "model_id_list": [], "product_type_list": [], "offset": 0, "length": 0}),
    ({"alert_model_ids": [4, 22]}, {"model_id_list": [4, 22]}),
    ({"product_types": [2, 3]}, {"product_type_list": [2, 3]}),
    ({"alert_model_ids": [23, 5], "product_types": [3, 2], "offset": 1, "length": 50},
     {"model_id_list": [23, 5], "product_type_list": [3, 2], "offset": 1, "length": 50}),
    ({"status": 2, "offset": 1, "length": 201}, {"show_status": 2, "offset": 1, "length": 201}),
    ({"start_date": "2026-09-03"}, {"start_date": "2026-09-03"}),
])
def test_inventory_alerts_wire(
    monkeypatch: pytest.MonkeyPatch, extra: dict[str, object], sent: dict[str, object],
) -> None:
    request = AsyncMock(return_value={**OFFICIAL, "data": [], "total": 0})
    monkeypatch.setattr(ToolsAPI, "_request_with_sign", request)
    result = asyncio.run(API("0" * 16, "offline").tools.InventoryAlerts(**(ARGS | extra)))
    request.assert_awaited_once_with("POST", "/basicOpen/settings/warningMessage/inventoryList", body=WIRE | sent)
    assert result.total_count == result.response_count == 0 and result.data == []
    assert "mode_id_list" not in request.await_args.kwargs["body"]


@pytest.mark.parametrize("name", ["start_date", "end_date", "status"])
def test_required(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    request = AsyncMock()
    monkeypatch.setattr(ToolsAPI, "_request_with_sign", request)
    with pytest.raises(TypeError):
        asyncio.run(API("0" * 16, "offline").tools.InventoryAlerts(**{k: v for k, v in ARGS.items() if k != name}))
    request.assert_not_called()
    assert param.InventoryAlerts.model_fields[name].is_required()


@pytest.mark.parametrize("wrong", [{"product_types": 3}, {"alert_model_ids": "4,5"}, {"status": "bad"}])
def test_shape_rejection(monkeypatch: pytest.MonkeyPatch, wrong: dict[str, object]) -> None:
    request = AsyncMock()
    monkeypatch.setattr(ToolsAPI, "_request_with_sign", request)
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(API("0" * 16, "offline").tools.InventoryAlerts(**(ARGS | wrong)))
    request.assert_not_called()


def test_mode_id_list_is_not_a_public_alias(monkeypatch: pytest.MonkeyPatch) -> None:
    request = AsyncMock()
    monkeypatch.setattr(ToolsAPI, "_request_with_sign", request)
    with pytest.raises(TypeError):
        asyncio.run(API("0" * 16, "offline").tools.InventoryAlerts(**(ARGS | {"mode_id_list": [4]})))
    request.assert_not_called()


def test_official_record(monkeypatch: pytest.MonkeyPatch) -> None:
    request = AsyncMock(return_value=OFFICIAL)
    monkeypatch.setattr(ToolsAPI, "_request_with_sign", request)
    result = asyncio.run(API("0" * 16, "offline").tools.InventoryAlerts(**ARGS))
    request.assert_awaited_once_with("POST", route.INVENTORY_ALERTS, body=WIRE)
    assert result.response_count == result.total_count == 1
    row, = result.data
    actual = row.model_dump()
    assert tuple(actual) == ORDER
    assert "notification_methods_desc" not in actual
    for name, field in schema.InventoryAlert.model_fields.items():
        raw = ROW[field.validation_alias or name]
        assert field.examples == [actual[name]]
        if name in INT_FIELDS:
            assert type(actual[name]) is int and str(actual[name]) == str(raw)
        else:
            assert type(actual[name]) is str and actual[name] == raw
    assert schema.InventoryAlerts.model_fields["data"].examples == [[actual]]
    assert [key for key, f in param.InventoryAlerts.model_fields.items() if f.is_required()] == list(ARGS)


@pytest.mark.parametrize("key", ORDER)
@pytest.mark.parametrize("blank", [False, True], ids=["missing", "null"])
def test_record_rejects_missing_or_null(key: str, blank: bool) -> None:
    alias = schema.InventoryAlert.model_fields[key].validation_alias or key
    modified = dict(ROW)
    if blank:
        modified[alias] = None
    else:
        del modified[alias]
    with pytest.raises(ValidationError) as error:
        schema.InventoryAlert.model_validate(modified)
    assert error.value.errors()[0]["loc"] == (alias,)


@pytest.mark.parametrize("code", [0, 400])
def test_docs_and_signed_path(monkeypatch: pytest.MonkeyPatch, code: int) -> None:
    client = API("0" * 16, "offline")
    client._state.access_token = "offline-test"
    call, expected = documentation_example(ToolsAPI.InventoryAlerts)
    actual_args = {arg.arg: ast.literal_eval(arg.value) for arg in call.keywords}
    assert actual_args == ARGS
    calls = []

    @asynccontextmanager
    async def transport(self: ClientSession, method: str, path: str, **kwargs: object) -> AsyncIterator[SimpleNamespace]:
        calls.append(path)
        query, body, headers = kwargs["params"], kwargs["json"], kwargs["headers"]
        assert kwargs["allow_redirects"] is False
        assert method == "POST" and path == route.INVENTORY_ALERTS and body == WIRE
        assert set(query) == {"app_key", "timestamp", "sign"}
        assert headers.getall("Authorization") == ["Bearer offline-test"]
        raw = {**OFFICIAL, "code": code, "total": 0, "data": []}
        yield SimpleNamespace(status=200, read=AsyncMock(return_value=json.dumps(raw).encode()))

    monkeypatch.setattr(ClientSession, "request", transport)
    async def run() -> None:
        async with client:
            if code:
                with pytest.raises(errors.InvalidApiUrlError):
                    (await client.tools.InventoryAlerts(**actual_args))
            else:
                assert (await client.tools.InventoryAlerts(**actual_args)).model_dump() == expected

    asyncio.run(run())
    assert calls == [route.INVENTORY_ALERTS]
    url = CASE["source_url"]
    assert url in inspect.getdoc(ToolsAPI.InventoryAlerts)
    assert f"# {url}\nINVENTORY_ALERTS" in Path(route.__file__).read_text()


@pytest.mark.parametrize("key", ["offset", "length"])
def test_inherited_pagination_rejects_negative(monkeypatch: pytest.MonkeyPatch, key: str) -> None:
    assert issubclass(param.InventoryAlerts, PageOffsetAndLength)
    assert {"offset", "length"}.isdisjoint(param.InventoryAlerts.__annotations__)
    request = AsyncMock()
    monkeypatch.setattr(ToolsAPI, "_request_with_sign", request)
    with pytest.raises(errors.InvalidParametersError) as raised:
        asyncio.run(API("0" * 16, "offline").tools.InventoryAlerts(**(ARGS | {key: -1})))
    assert isinstance(raised.value.__cause__, ValidationError)
    error, = raised.value.__cause__.errors()
    assert error["loc"] == (key,) and error["type"] == "greater_than_equal"
    request.assert_not_called()
