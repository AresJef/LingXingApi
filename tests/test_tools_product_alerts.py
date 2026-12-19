"""Offline contract tests; nonempty data comes from the official example shape."""

from __future__ import annotations
from aiohttp import ClientSession
from contextlib import asynccontextmanager
from types import SimpleNamespace
from collections.abc import AsyncIterator


import ast
import asyncio
import inspect
import json
from copy import deepcopy
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from documentation_contract import documentation_example
from lingxingapi import API, errors
from lingxingapi.base.param import PageOffsetAndLength
from lingxingapi.base.schema import ResponseV1
from lingxingapi.tools import param, route, schema
from lingxingapi.tools.api import ToolsAPI


FIXTURE = Path(__file__).parent / "fixtures/tools/product_alerts_official.json"
CASE = json.loads(FIXTURE.read_bytes())
ARGS = CASE["arguments"]
WIRE = CASE["request"]
OFFICIAL = CASE["response"]
ROW = OFFICIAL["data"][0]
INT_FIELDS = {
    "alert_id": "message_id",
    "alert_model_id": "model_id",
    "alert_rule_id": "rule_id",
    "recipient_id": "receive_uid",
    "handling_status": "handle_status",
    "read_status": "read_status",
}
ORDER = (
    "alert_id", "alert_model_id", "alert_model_name", "alert_rule_id", "alert_rule_name",
    "alert_metric", "alert_time", "asin", "title", "country", "asin_url", "image_url", "items",
    "notification_time", "notification_methods", "recipient_id", "recipient_name",
    "handling_status", "handling_status_desc", "read_status", "read_status_desc",
)
OPTIONAL = ("sids", "alert_model_ids", "search_field", "search_value", "offset", "length")


@pytest.mark.parametrize(("extra", "sent"), [
    ({}, {}),
    (dict.fromkeys(OPTIONAL), {}),
    ({"status": 0, "sids": [], "alert_model_ids": [], "offset": 0, "length": 0},
     {"show_status": 0, "sids": [], "model_id_list": [], "offset": 0, "length": 0}),
    ({"sids": [4, 2], "alert_model_ids": [1, 21], "offset": 1, "length": 50},
     {"sids": [4, 2], "model_id_list": [1, 21], "offset": 1, "length": 50}),
    ({"search_field": "msku", "search_value": "EXAMPLE"}, {"search_field": "msku", "search_value": "EXAMPLE"}),
    ({"search_field": "rule_name", "search_value": "示例"}, {"search_field": "rule_name", "search_value": "示例"}),
    ({"search_field": "asin"}, {"search_field": "asin"}),
    ({"search_value": "EXAMPLE"}, {"search_value": "EXAMPLE"}),
    ({"status": 2, "offset": 1, "length": 201}, {"show_status": 2, "offset": 1, "length": 201}),
    ({"start_date": "2025-02-30"}, {"start_date": "2025-02-30"}),
])
def test_product_alerts_wire(
    monkeypatch: pytest.MonkeyPatch, extra: dict[str, object], sent: dict[str, object],
) -> None:
    request = AsyncMock(return_value={**OFFICIAL, "data": [], "total": 0})
    monkeypatch.setattr(ToolsAPI, "_request_with_sign", request)
    result = asyncio.run(API("0" * 16, "offline").tools.ProductAlerts(**(ARGS | extra)))
    request.assert_awaited_once_with("POST", "/basicOpen/settings/warningMessage/goodsList", body=WIRE | sent)
    assert result.data == []
    assert result.total_count == result.response_count == 0
    body = request.await_args.kwargs["body"]
    assert "status" not in body and "alert_model_ids" not in body and None not in body.values()


@pytest.mark.parametrize("key", ["start_date", "end_date", "status"])
def test_missing_parameter_never_sends(monkeypatch: pytest.MonkeyPatch, key: str) -> None:
    request = AsyncMock()
    monkeypatch.setattr(ToolsAPI, "_request_with_sign", request)
    with pytest.raises(TypeError):
        asyncio.run(API("0" * 16, "offline").tools.ProductAlerts(**{k: v for k, v in ARGS.items() if k != key}))
    request.assert_not_called()
    assert param.ProductAlerts.model_fields[key].is_required()


@pytest.mark.parametrize("bad", [{"status": "invalid"}, {"search_value": ["one", "two"]}, {"sids": 1}])
def test_invalid_shape_is_an_sdk_parameter_error(monkeypatch: pytest.MonkeyPatch, bad: dict[str, object]) -> None:
    request = AsyncMock()
    monkeypatch.setattr(ToolsAPI, "_request_with_sign", request)
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(API("0" * 16, "offline").tools.ProductAlerts(**(ARGS | bad)))
    request.assert_not_called()


def test_official_nonempty_shape(monkeypatch: pytest.MonkeyPatch) -> None:
    request = AsyncMock(return_value=deepcopy(OFFICIAL))
    monkeypatch.setattr(ToolsAPI, "_request_with_sign", request)
    result = asyncio.run(API("0" * 16, "offline").tools.ProductAlerts(**ARGS))
    request.assert_awaited_once_with("POST", route.PRODUCT_ALERTS, body=WIRE)
    assert isinstance(result, ResponseV1)
    assert result.response_count == result.total_count == 1
    item, = result.data
    actual = item.model_dump()
    assert tuple(actual) == ORDER
    assert actual["alert_time"] == ""
    for name, upstream_key in INT_FIELDS.items():
        assert type(actual[name]) is int
        assert str(actual[name]) == ROW[upstream_key]
    assert actual["items"] == [{"lsku": "HO", "product_name": "示例本地商品"}]
    assert "mskus" not in actual and "msku_list" not in actual
    assert "mskus" not in schema.ProductAlert.model_json_schema()["properties"]
    assert "msku_list" not in schema.ProductAlert.model_json_schema(by_alias=True)["properties"]
    assert schema.ProductAlert.model_validate({k: v for k, v in ROW.items() if k != "msku_list"}) == item
    assert schema.ProductAlert.model_validate(ROW | {"msku_list": None}) == item
    row_with_time = ROW | {"monitor_time": "2023-08-11"}
    rendered = schema.ProductAlert.model_validate(row_with_time).model_dump()
    assert schema.ProductAlerts.model_fields["data"].examples == [[rendered]]
    for name, field in schema.ProductAlert.model_fields.items():
        assert field.examples == [rendered[name]]
    for name, field in schema.ProductAlertSku.model_fields.items():
        assert field.examples == [rendered["items"][0][name]]


@pytest.mark.parametrize("key", ORDER + ("items.0.lsku", "items.0.product_name"))
@pytest.mark.parametrize("blank", [False, True], ids=["missing", "null"])
def test_row_required_keys_and_null(key: str, blank: bool) -> None:
    original = deepcopy(ROW)
    model = schema.ProductAlert
    obj = original
    if key.startswith("items.0."):
        model, obj, key = schema.ProductAlertSku, original["sku_list"][0], key.split(".")[-1]
    alias = model.model_fields[key].validation_alias or key
    if blank:
        obj[alias] = None
        if key == "alert_time":
            assert schema.ProductAlert.model_validate(original).alert_time == ""
            return
    else:
        del obj[alias]
    with pytest.raises(ValidationError) as raised:
        schema.ProductAlert.model_validate(original)
    assert raised.value.errors()[0]["loc"][-1] == alias


def test_doc_example_and_links(monkeypatch: pytest.MonkeyPatch) -> None:
    client = API("0" * 16, "offline")
    call, expected = documentation_example(ToolsAPI.ProductAlerts)
    actual_args = {arg.arg: ast.literal_eval(arg.value) for arg in call.keywords}
    assert actual_args == ARGS
    stub = AsyncMock(return_value={**OFFICIAL, "data": [], "total": 0})
    monkeypatch.setattr(ToolsAPI, "_request_with_sign", stub)
    view = asyncio.run(client.tools.ProductAlerts(**actual_args))
    assert view.model_dump() == expected
    stub.assert_awaited_once_with("POST", route.PRODUCT_ALERTS, body=WIRE)
    url = CASE["source_url"]
    assert url in inspect.getdoc(ToolsAPI.ProductAlerts)
    assert f"# {url}\nPRODUCT_ALERTS" in Path(route.__file__).read_text()


@pytest.mark.parametrize("code", [0, 400])
def test_existing_signed_pipeline(monkeypatch: pytest.MonkeyPatch, code: int) -> None:
    client = API("0" * 16, "offline")
    client._state.access_token = "offline-test"
    calls = []

    @asynccontextmanager
    async def transport(self: ClientSession, method: str, url: str, **kwargs: object) -> AsyncIterator[SimpleNamespace]:
        calls.append(url)
        query, body, headers = kwargs["params"], kwargs["json"], kwargs["headers"]
        assert kwargs["allow_redirects"] is False
        assert method == "POST" and url == route.PRODUCT_ALERTS and body == WIRE
        assert set(query) == {"app_key", "timestamp", "sign"}
        assert headers.getall("Authorization") == ["Bearer offline-test"]
        payload = {**OFFICIAL, "data": [], "total": 0, "code": code}
        yield SimpleNamespace(status=200, read=AsyncMock(return_value=json.dumps(payload).encode()))

    monkeypatch.setattr(ClientSession, "request", transport)
    async def run() -> None:
        async with client:
            if code:
                with pytest.raises(errors.InvalidApiUrlError):
                    (await client.tools.ProductAlerts(**ARGS))
            else:
                assert (await client.tools.ProductAlerts(**ARGS)).data == []

    asyncio.run(run())
    assert calls == [route.PRODUCT_ALERTS]


@pytest.mark.parametrize("key", ["offset", "length"])
def test_inherited_pagination_rejects_negative(monkeypatch: pytest.MonkeyPatch, key: str) -> None:
    assert issubclass(param.ProductAlerts, PageOffsetAndLength)
    assert {"offset", "length"}.isdisjoint(param.ProductAlerts.__annotations__)
    request = AsyncMock()
    monkeypatch.setattr(ToolsAPI, "_request_with_sign", request)
    with pytest.raises(errors.InvalidParametersError) as raised:
        asyncio.run(API("0" * 16, "offline").tools.ProductAlerts(**(ARGS | {key: -1})))
    assert isinstance(raised.value.__cause__, ValidationError)
    error, = raised.value.__cause__.errors()
    assert error["loc"] == (key,) and error["type"] == "greater_than_equal"
    request.assert_not_called()
