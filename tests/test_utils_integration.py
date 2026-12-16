"""Offline callers and BaseAPI contracts for utils; all transports are synthetic."""

from __future__ import annotations
from lingxingapi import API, RetryConfig, RetryRule
from lingxingapi.base.route import Route


from collections.abc import AsyncIterator
from collections.abc import Mapping
from pydantic import BaseModel
import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
from decimal import Decimal
from json import dumps
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from aiohttp import ClientConnectionError, ClientPayloadError
from aiohttp_socks import ProxyConnectionError, ProxyError, ProxyTimeoutError
from pydantic import ValidationError

from lingxingapi import errors, utils
from lingxingapi.ads import param as ads
from lingxingapi.basic import param as basic
from lingxingapi.base.api import BaseAPI
from lingxingapi.fba import param as fba
from lingxingapi.finance import param as finance
from lingxingapi.product import param as product
from lingxingapi.sales import param as sales
from lingxingapi.tools import param as tools
from lingxingapi.warehouse import param as warehouse


@pytest.mark.parametrize(
    "model,value,expected",
    [
        (product.EditSpuProductCustomsBaseInfo, {"special_attr_ids": []}, {"special_attr": []}),
        (basic.ExchangeRate, {"date": "2026"}, {"date": "2026-01"}),
        (
            basic.EditExchangeRate,
            {"date": "2026-09", "currency_code": "USD", "user_rate": Decimal("1.25")},
            {"date": "2026-09", "code": "USD", "my_rate": "1.2500000000"},
        ),
        (
            sales.Listings,
            {
                "sids": [0, 1, 2, 2],
                "search_value": [" a ", "a"],
                "update_start_time": "2026-09-15T03:04:05+08:00",
            },
            {
                "sid": "0,1,2,2",
                "search_value": ["a", "a"],
                "listing_update_start_time": "2026-09-15 03:04:05",
            },
        ),
        (
            sales.Listings,
            {"sids": 0, "search_value": [], "update_start_time": None},
            {"sid": "0", "search_value": []},
        ),
        (
            warehouse.WarehouseBins,
            {"warehouse_ids": (0, 1, 3), "bin_ids": [4, 4]},
            {"wid": "0,1,3", "id": "4,4"},
        ),
        (
            product.EnableDisableProducts,
            {"status": "Enable", "lsku_ids": [0, 1, 2]},
            {"batch_status": "Enable", "product_ids": [0, 1, 2]},
        ),
        (
            product.Products,
            {"lskus": [" a ", "a"], "sku_identifiers": ["", " b "]},
            {"sku_list": ["a", "a"], "sku_identifier_list": ["", " b "]},
        ),
        (
            finance.FinanceShare,
            {"mids": [0, 1, 2], "sids": 3},
            {"countryCodes": [0, 1, 2], "sids": [3]},
        ),
        (
            finance.Settlements,
            {"start_date": "2026-09", "end_date": "2026-09-15", "date_type": 0},
            {"startDate": "2026-09-01", "endDate": "2026-09-15", "dateType": 0},
        ),
        (
            finance.ShipmentSettlement,
            {
                "seller_ids": [" a ", "a"],
                "start_date": "2026-09",
                "end_date": "2026-09-15",
                "date_type": "01",
            },
            {
                "amazonSellerIds": ["a", "a"],
                "filterBeginDate": "2026-09-01",
                "filterEndDate": "2026-09-15",
                "timeType": "01",
            },
        ),
        (
            fba.StaPlans,
            {
                "start_date": "2026-09",
                "end_date": "2026-09-15",
                "date_type": 1,
                "sids": [0, 1, 2],
                "statuses": [],
            },
            {
                "dateBegin": "2026-09-01",
                "dateEnd": "2026-09-15",
                "dateType": 1,
                "sids": [0, 1, 2],
                "statusList": [],
                "page": 1,
                "length": 200,
            },
        ),
        (
            ads.AdReports,
            {"profile_id": 2, "report_date": "2026-09-15T03:04:05"},
            {"profile_id": 2, "report_date": "2026-09-15"},
        ),
        (
            tools.MonitorKeywords,
            {"start_date": "2026-09", "end_date": None},
            {"start_date": "2026-09-01"},
        ),
        (
            tools.MonitorAsins,
            {"start_time": "2026-09-15T03:04:05", "monitor_levels": [0, 1, 1]},
            {"start_time": "2026-09-15 03:04:05", "levels": [0, 1, 1]},
        ),
        (
            sales.PromotionOnListings,
            {"site_date": "2026-09", "product_status": [-1, 1, 1]},
            {"site_date": "2026-09-01", "product_status": [-1, 1, 1]},
        ),
    ],
)
def test_actual_parameter_models_keep_wire_values(
    model: type[BaseModel],
    value: object,
    expected: dict[str, int | list[bool | int | str] | str],
) -> None:
    before = deepcopy(value)
    result = model.model_validate_params(value)
    assert result == expected and value == before
    # bool == 0 alone would miss a compatibility regression.
    for key, expected_value in expected.items():
        if isinstance(expected_value, list):
            assert [type(x) for x in result[key]] == [type(x) for x in expected_value]


@pytest.mark.parametrize(
    "model,value",
    [
        (basic.ExchangeRate, {"date": None}),
        (sales.Listings, {"sids": [0, False, 2]}),
        (product.EnableDisableProducts, {"status": "Enable", "lsku_ids": [0, False, 2]}),
        (product.EditSpuProductCustomsBaseInfo, {"special_attr_ids": False}),
        (product.ProductCategories, {"category_ids": False}),
        (finance.FinanceShare, {"mids": [0, False, 2]}),
        (tools.MonitorAsins, {"monitor_levels": [0, False, 1]}),
        (tools.MonitorAsins, {"search_value": []}),
        (sales.PromotionOnListings, {"site_date": "2026-09", "product_status": [-1, False, 1]}),
        (sales.Listings, {"sids": []}),
        (warehouse.WarehouseBins, {"warehouse_ids": [-1]}),
        (product.EnableDisableProducts, {"status": "Enable", "lsku_ids": ["1"]}),
        (finance.FinanceShare, {"mids": []}),
        (ads.AdReports, {"profile_id": 2, "report_date": "bad"}),
    ],
)
def test_actual_parameter_models_still_reject_invalid_values(
    model: type[BaseModel],
    value: dict[str, int | list[int | str] | str | None],
) -> None:
    with pytest.raises(ValidationError):
        model.model_validate_params(value)


@pytest.mark.parametrize("position", [0, 1, 2])
@pytest.mark.parametrize("invalid", [-1, True, False])
def test_actual_integer_array_error_preserves_position(position: int, invalid: int) -> None:
    ids = [0, 1, 2]
    ids[position] = invalid
    before = list(ids)
    with pytest.raises(ValidationError) as caught:
        warehouse.WarehouseBins.model_validate_params({"warehouse_ids": ids})
    error = caught.value.errors(include_url=False)[0]
    assert error["loc"] == ("warehouse_ids", position)
    assert error["type"] == ("int_type" if isinstance(invalid, bool) else "greater_than_equal")
    assert ids == before


@pytest.mark.parametrize("value", ["0", "-1"])
def test_actual_exchange_rate_error_keeps_positive_number_wording(value: str) -> None:
    with pytest.raises(ValidationError) as caught:
        basic.EditExchangeRate.model_validate_params(
            {
                "date": "2026-09",
                "currency_code": "USD",
                "user_rate": value,
            }
        )
    original = caught.value.errors(include_url=False)[0]["ctx"]["error"]
    assert str(original) == f"用户自定义汇率 user_rate 参数值必须为正数, 而非 {value}."
    assert original.__cause__ is None


def make_api(request: pytest.FixtureRequest) -> BaseAPI:
    api = API("0" * 16, "synthetic", retry=RetryConfig(timeout=RetryRule(max_retries=1, wait_seconds=0))).basic
    api._state.session = SimpleNamespace(closed=False, request=request)
    api._state.access_token = "synthetic-token-0"
    return api


@pytest.mark.parametrize("retry", ["auth", "timeout"])
def test_each_actual_send_rebuilds_timestamp_and_signature(
    monkeypatch: pytest.MonkeyPatch,
    retry: str,
) -> None:
    sends = []
    sent_headers = []

    @asynccontextmanager
    async def request(
        method: str,
        url: str,
        *,
        params: dict[str, object],
        json: dict[str, object],
        headers: Mapping[str, str],
        allow_redirects: bool,
    ) -> AsyncIterator[SimpleNamespace]:
        assert allow_redirects is False
        sends.append(deepcopy(params))
        sent_headers.append(deepcopy(headers))
        if len(sends) == 1 and retry == "timeout":
            raise TimeoutError("synthetic timeout")
        response = {"code": 2001003} if len(sends) == 1 else {"code": 0, "data": []}
        yield SimpleNamespace(
            status=200, read=AsyncMock(return_value=dumps(response).encode())
        )

    api = make_api(request)

    async def update(**kwargs: object) -> None:
        api._state.access_token = "synthetic-token-1"
        api._state.token_version += 1

    api._transport._UpdateToken = AsyncMock(side_effect=update)
    times = iter([100, 101])
    monkeypatch.setattr(utils, "_unix_time", lambda: next(times))
    sign = Mock(wraps=utils.generate_sign)
    monkeypatch.setattr(utils, "generate_sign", sign)
    params, body = {"filter": 0}, {"payload": [1]}
    assert asyncio.run(api._request_with_sign("POST", Route("/synthetic", readonly=True), params, body)) == {
        "code": 0,
        "data": [],
    }
    assert [send["timestamp"] for send in sends] == [100, 101]
    assert sends[0]["sign"] != sends[1]["sign"]
    assert sign.call_count == 2
    expected_token = "synthetic-token-1" if retry == "auth" else "synthetic-token-0"
    assert all("access_token" not in send for send in sends)
    assert sent_headers[0].getall("Authorization") == ["Bearer synthetic-token-0"]
    assert sent_headers[1].getall("Authorization") == ["Bearer " + expected_token]
    assert [call.args[0] for call in sign.call_args_list] == [
        {
            "app_key": "0" * 16,
            "access_token": "synthetic-token-0",
            "timestamp": 100,
            "filter": 0,
            "payload": [1],
        },
        {
            "app_key": "0" * 16,
            "access_token": expected_token,
            "timestamp": 101,
            "filter": 0,
            "payload": [1],
        },
    ]
    assert params == {"filter": 0} and body == {"payload": [1]}
    assert api._transport._UpdateToken.await_count == (1 if retry == "auth" else 0)


def test_body_overrides_other_common_values_only_in_sign_input(monkeypatch: pytest.MonkeyPatch) -> None:
    sends = []

    @asynccontextmanager
    async def request(
        method: str,
        url: str,
        *,
        params: dict[str, object],
        json: dict[str, object],
        headers: Mapping[str, str],
        allow_redirects: bool,
    ) -> AsyncIterator[SimpleNamespace]:
        assert allow_redirects is False
        sends.append((deepcopy(params), deepcopy(json)))
        yield SimpleNamespace(
            status=200, read=AsyncMock(return_value=b'{"code":0,"data":[]}')
        )

    api = make_api(request)
    monkeypatch.setattr(utils, "_unix_time", lambda: 100)
    sign = Mock(wraps=utils.generate_sign)
    monkeypatch.setattr(utils, "generate_sign", sign)
    body = {"timestamp": "body-time", "payload": [1]}
    asyncio.run(api._request_with_sign("POST", Route("/synthetic", readonly=True), body=body))
    assert sign.call_args.args[0] == {
        "app_key": "0" * 16, **body, "access_token": "synthetic-token-0"
    }
    assert sends[0][0]["timestamp"] == 100
    assert "access_token" not in sends[0][0]
    assert sends[0][1] == body


@pytest.mark.parametrize("failure,expected", [
    (TimeoutError, errors.ApiTimeoutError),
    (ProxyTimeoutError, errors.ApiTimeoutError),
    (ClientConnectionError, errors.InternetConnectionError),
    (ClientPayloadError, errors.InternetConnectionError),
    (ProxyConnectionError, errors.InternetConnectionError),
    (ProxyError, errors.ApiProxyError),
])
def test_transport_classification(failure: type[Exception], expected: type[Exception]) -> None:
    @asynccontextmanager
    async def request(*args: object, **kwargs: object) -> AsyncIterator[None]:
        raise failure("private-network-detail")
        yield

    with pytest.raises(expected) as caught:
        asyncio.run(make_api(request)._request_with_sign("GET", "/synthetic"))
    error = caught.value
    assert type(error) is expected
    assert error.__context__ is None
    assert error.__cause__ is None
    assert error.url == "/synthetic"
    message = {
        errors.ApiTimeoutError: "请求超时",
        errors.InternetConnectionError: "网络连接错误",
        errors.ApiProxyError: "代理请求失败",
    }[expected]
    assert error.message == f"{message} ({failure.__name__})"
    assert "private-network-detail" not in str(error)
    assert "private-network-detail" not in repr(vars(error))


@pytest.mark.parametrize(
    "options",
    [
        {"max_retries": -2},
        {"max_retries": -1, "wait_seconds": 0},
        {"wait_seconds": 0, "backoff_factor": 1.1},
        {"max_retries": -1, "backoff_factor": 2},
        {"max_retries": 1025, "backoff_factor": 2},
        {"max_retries": 2, "wait_seconds": 1e308, "backoff_factor": 2},
        {"max_wait_seconds": 0.9},
        {"backoff_factor": 0.9},
        {"error_log_after": 0},
        {"jitter": 1},
        {"jitter": "true"},
        {"extra": 1},
    ],
)
def test_invalid_retry_rule(options: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        RetryRule(**options)


@pytest.mark.parametrize(
    "key",
    [
        "max_retries",
        "wait_seconds",
        "backoff_factor",
        "max_wait_seconds",
        "error_log_after",
    ],
)
@pytest.mark.parametrize("value", [True, "2", float("nan"), float("inf")])
def test_retry_numeric_strictness(key: str, value: object) -> None:
    with pytest.raises(ValidationError):
        RetryRule(**{key: value})


def test_retry_saturation_and_jitter(monkeypatch: pytest.MonkeyPatch) -> None:
    for factor in (None, 1.0):
        assert RetryRule(wait_seconds=0, backoff_factor=factor)._wait(10000) == 0
        assert RetryRule(wait_seconds=2, backoff_factor=factor)._wait(10000) == 2
    rule = RetryRule(max_retries=-1, backoff_factor=2, max_wait_seconds=10, jitter=True)
    assert rule._cap(10_000) == 10
    for index in range(12):
        cap = min(2**index, 10)
        assert cap / 2 <= rule._wait(index) <= cap
    uniform = Mock(side_effect=lambda low, high: low)
    monkeypatch.setattr("random.uniform", uniform)
    assert [rule._wait(i) for i in range(5)] == [0.5, 1, 2, 4, 5]
    assert uniform.call_args.args == (5.0, 10.0)


def test_retry_resolution_and_overrides() -> None:
    default = RetryConfig()
    for name in (
        "rate_limit",
        "timeout",
        "connection",
        "server_error",
        "http_error",
        "response_error",
        "unknown_error",
    ):
        assert getattr(default, name) is None
        assert default.resolve(name) is default.fallback
    assert default.fallback == RetryRule(max_retries=0)
    assert default.resolve("auth") == RetryRule(max_retries=2)
    for name in ("network", "fallback", "auth_max_retries", "invalid"):
        with pytest.raises(ValueError):
            default.resolve(name)
    for limit in (0, 10):
        assert RetryConfig(auth=RetryRule(max_retries=limit)).auth.max_retries == limit
    fallback = RetryRule(max_retries=7)
    for preset in (RetryConfig.recommended, RetryConfig.persistent):
        config = preset(
            timeout=None, fallback=fallback, auth=RetryRule(), unknown_error=fallback
        )
        assert config.resolve("timeout") is fallback
        assert config.resolve("unknown_error") is fallback
        assert config.resolve("auth") == config.resolve("http_error") == RetryRule()
        assert config.resolve("server_error") != fallback
        for limit in (-1, 11):
            with pytest.raises(ValidationError):
                preset(auth=RetryRule(max_retries=limit))
        with pytest.raises(ValidationError):
            preset(connection={"max_retries": "1"})
        with pytest.raises(ValidationError):
            preset(fallback=None)
    for name in ("network", "auth_max_retries"):
        with pytest.raises(ValidationError):
            RetryConfig(**{name: 1})


def test_retry_presets() -> None:
    def rule(
        n: int, wait: float, factor: float, cap: float, threshold: int = 20
    ) -> RetryRule:
        return RetryRule(
            max_retries=n,
            wait_seconds=wait,
            backoff_factor=factor,
            max_wait_seconds=cap,
            jitter=True,
            error_log_after=threshold,
        )

    assert RetryConfig.recommended() == RetryConfig(
        rate_limit=rule(10, 1, 1.5, 10),
        timeout=rule(5, 1, 2, 30),
        connection=rule(5, 1, 2, 30),
        server_error=rule(5, 1, 2, 30),
        response_error=rule(3, 1, 2, 10),
        http_error=RetryRule(),
        unknown_error=RetryRule(),
        auth=rule(3, 1, 2, 5),
    )
    assert RetryConfig.persistent() == RetryConfig(
        rate_limit=rule(-1, 1, 1.5, 10, 30),
        timeout=rule(-1, 2, 2, 30),
        connection=rule(-1, 2, 2, 60),
        server_error=rule(-1, 2, 2, 30),
        response_error=rule(5, 2, 2, 30),
        http_error=RetryRule(),
        unknown_error=RetryRule(),
        auth=rule(5, 1, 2, 10),
    )
