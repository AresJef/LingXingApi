"""Seller-only frozen-source, publication, metadata and offline transport acceptance."""
from __future__ import annotations

from typing import NoReturn
import asyncio
from copy import deepcopy
import inspect
import json
from pathlib import Path

import pytest

from lingxingapi.finance.api import FinanceAPI
from lingxingapi.finance import param, schema
from finance_income_statement_sellers_contract import (
    validate_income_statement_sellers_response,
    validate_income_statement_sellers_output,
)

ROOT = Path(__file__).resolve().parents[1]






def test_public_samples_reproduce_sdk_parameter_packets_without_network(monkeypatch: pytest.MonkeyPatch) -> None:
    from lingxingapi.base.api import BaseAPI
    from sample_collection import load_collection

    path = Path(__file__).parent / "fixtures/finance/income_statement_sellers/income_statement_sellers-manifest.json"
    format = json.loads(path.read_bytes())["format"]
    _, samples, responses = load_collection(path, "finance.IncomeStatementSellers", format=format)
    assert len(samples) == len(responses) == 76
    for raw in responses.values():
        validate_income_statement_sellers_response(raw)

    class PacketCaptured(BaseException):
        pass

    packet = {}
    async def capture(
        self,
        method: str,
        url: str,
        params: dict[str, object] | None=None,
        body: dict[str, object] | None=None,
        **kwargs: object,
    ) -> NoReturn:
        packet.update(method=method, url=url, body=body)
        raise PacketCaptured()

    monkeypatch.setattr(BaseAPI, "_request_with_sign", capture)
    api = object.__new__(FinanceAPI)
    for sample in samples.values():
        request = sample["request"]
        arguments = param.IncomeStatement.model_validate(request).model_dump(exclude_none=True)
        with pytest.raises(PacketCaptured):
            asyncio.run(api.IncomeStatementSellers(**arguments))
        assert packet["method"] == "POST"
        assert packet["url"] == "/bd/profit/report/open/report/seller/list"
        assert packet["body"] == request


def test_seller_documentation_current_order_and_anonymized_source_values() -> None:
    from documentation_contract import documentation_example
    _, shown = documentation_example(FinanceAPI.IncomeStatementSellers)
    row = next(value for value in shown["data"] if isinstance(value, dict))
    assert list(row) == list(schema.IncomeStatementSeller.model_fields)
    assert len(row) == 199 and "currency_icon" not in row
    for name, field in schema.IncomeStatementSeller.model_fields.items():
        assert row[name] == field.examples[0]
    assert shown["response_count"] == 100 and shown["total_count"] == 3150
    replay = deepcopy(shown)
    replay["data"] = [row]
    replay["response_count"] = 1
    validate_income_statement_sellers_output(replay)
    assert "client.finance.IncomeStatementSellers" in inspect.getdoc(FinanceAPI.IncomeStatementSellers)
