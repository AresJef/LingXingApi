"""ParentASIN public method through real SDK sender; dummy data, no network."""
from __future__ import annotations
from Crypto.Cipher import AES


from collections.abc import AsyncIterator
from typing import NoReturn
import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
import json
import socket
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiohttp import ClientSession
from lingxingapi import API, errors, utils
from lingxingapi.finance import schema
from test_finance_income_statement_parent_asins_contract import complete

URL = "/bd/profit/report/open/report/parent/asin/list"
BASE = {"start_date": "2026-10-10", "end_date": "2026-10-15"}
BODY = {"startDate": "2026-10-10", "endDate": "2026-10-15"}


@pytest.mark.parametrize("arguments,expected", [
    (BASE, BODY),
    (
        {**BASE, "query_dimension": 1, "mids": [1], "sids": [10001],
         "transaction_status": " DisbursedAndSettled ", "summarize": 1,
         "currency_code": " usd ", "search_value": " B000000001 ", "offset": 20, "length": 20},
        {"startDate": "2026-10", "endDate": "2026-10", "monthlyQuery": 1,
         "mids": [1], "sids": [10001], "orderStatus": "DisbursedAndPreSettled",
         "summaryEnabled": 1, "currencyCode": "USD", "searchField": "parent_asin",
         "searchValue": ["B000000001"], "offset": 20, "length": 20},
    ),
    (
        {**BASE, "query_dimension": 0, "mids": [1, 1], "sids": [0, 0],
         "summarize": 0, "offset": 0, "length": 0},
        {**BODY, "monthlyQuery": 0, "mids": [1, 1], "sids": [0, 0],
         "summaryEnabled": 0, "offset": 0, "length": 0},
    ),
])
def test_parent_asin_public_sdk_actual_sender_packet_without_network(
    monkeypatch: pytest.MonkeyPatch,
    arguments: dict[str, int | list[int] | str],
    expected: dict[str, int | list[int | str] | str],
) -> None:
    calls = []
    payload = json.dumps(complete()).encode()
    original = deepcopy(arguments)
    monkeypatch.setattr(utils, "now_ts", lambda: 987654321)

    def no_network(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError("Network forbidden in ASIN synthetic transport test")

    monkeypatch.setattr(socket.socket, "connect", no_network)
    monkeypatch.setattr(socket, "create_connection", no_network)

    @asynccontextmanager
    async def request(
        session: ClientSession,
        method: str,
        url: str,
        **options: object,
    ) -> AsyncIterator[SimpleNamespace]:
        calls.append((method, url, deepcopy(options), session._prepare_headers(options.get("headers"))))
        yield SimpleNamespace(status=200, reason="synthetic", read=AsyncMock(return_value=payload))

    monkeypatch.setattr(ClientSession, "request", request)

    async def run() -> None:
        async with API("0" * 16, "synthetic-asins-secret") as client:
            client._state.access_token = "synthetic-asins-token"
            for key in ("sids", "mids"):
                for invalid in (True, False, [0, False]):
                    with pytest.raises(errors.InvalidParametersError):
                        await client.finance.IncomeStatementParentAsins(**{**arguments, key: invalid})
                    assert calls == []
            parsed = await client.finance.IncomeStatementParentAsins(**arguments)
            assert type(parsed) is schema.IncomeStatementAsins
            assert parsed.response_count == parsed.total_count == len(parsed.data) == 2
            assert parsed.model_dump() == json.loads(parsed.model_dump_json())
            assert len(calls) == 1
            method, url, options, headers = calls[0]
            assert (method, url, options["json"]) == ("POST", URL, expected)
            assert options["headers"] == {"Authorization": "Bearer synthetic-asins-token"}
            assert headers.getall("Authorization") == ["Bearer synthetic-asins-token"]
            assert "X-API-VERSION" not in headers
            assert "access_token" not in options["params"]
            public = {"app_key": "0" * 16, "timestamp": 987654321}
            sign = utils.generate_sign(
                {**public, **expected, "access_token": "synthetic-asins-token"},
                AES.new(b"0" * 16, AES.MODE_ECB),
            )
            assert options["params"] == {**public, "sign": sign}

    asyncio.run(run())
    assert arguments == original
