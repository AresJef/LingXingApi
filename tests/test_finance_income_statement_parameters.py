"""Approved income statement parameter changes; synthetic offline transport coverage."""

from __future__ import annotations

from typing import NoReturn
from pydantic import BaseModel
import asyncio
import datetime
import inspect
import socket
from typing import get_type_hints

import pytest
from pydantic import ValidationError
from lingxingapi import errors
from lingxingapi.finance import param, route
from lingxingapi.finance.api import FinanceAPI, INCOME_STATEMENT_TRANSACTION_STATUS

BASE = dict(start_date="2026-10-10", end_date="2026-10-15")
BODY = dict(startDate="2026-10-10", endDate="2026-10-15")
METHODS = [
    (
        "IncomeStatementSellers",
        route.INCOME_STATEMENT_SELLERS,
        param.IncomeStatement,
    ),
    ("IncomeStatementAsins", route.INCOME_STATEMENT_ASINS, param.IncomeStatementExt),
    (
        "IncomeStatementParentAsins",
        route.INCOME_STATEMENT_PARENT_ASINS,
        param.IncomeStatementExt,
    ),
    ("IncomeStatementMskus", route.INCOME_STATEMENT_MSKUS, param.IncomeStatementExt),
    ("IncomeStatementLskus", route.INCOME_STATEMENT_LSKUS, param.IncomeStatementExt),
]


class Captured(Exception):
    pass


class Spy:
    def __init__(self) -> None:
        self.calls: list[tuple[tuple[object, ...], dict[str, object]]] = []

    async def _request_with_sign(self, *args: object, **kwargs: object) -> NoReturn:
        self.calls.append((args, kwargs))
        raise Captured


@pytest.fixture(autouse=True)
def offline(monkeypatch: pytest.MonkeyPatch) -> None:
    def denied(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError("Network forbidden in parameter regression")

    monkeypatch.setattr(socket, "create_connection", denied)
    monkeypatch.setattr(socket.socket, "connect", denied)


CASES = [
    ({}, {}),
    (
        dict.fromkeys(
            [
                "query_dimension",
                "transaction_status",
                "currency_code",
                "summarize",
                "mids",
                "sids",
                "offset",
                "length",
            ]
        ),
        {},
    ),
    (
        {"transaction_status": " \tDisbursedAndSettled\n"},
        {"orderStatus": "DisbursedAndPreSettled"},
    ),
    (
        {"transaction_status": "DisbursedAndPreSettled"},
        {"orderStatus": "DisbursedAndPreSettled"},
    ),
    ({"transaction_status": " deferred "}, {"orderStatus": "deferred"}),
    ({"transaction_status": " UNKNOWN "}, {"orderStatus": "UNKNOWN"}),
    (
        {"transaction_status": b"DisbursedAndSettled"},
        {"orderStatus": "DisbursedAndSettled"},
    ),
    ({"currency_code": " usd "}, {"currencyCode": "USD"}),
    ({"currency_code": b"eur"}, {"currencyCode": "EUR"}),
    ({"currency_code": "zzz"}, {"currencyCode": "ZZZ"}),
    ({"currency_code": "ßaa"}, {"currencyCode": "SSAA"}),
    (
        {"query_dimension": 1},
        {"monthlyQuery": 1, "startDate": "2026-10", "endDate": "2026-10"},
    ),
    (
        {"query_dimension": True},
        {"monthlyQuery": 1, "startDate": "2026-10", "endDate": "2026-10"},
    ),
    (
        {"query_dimension": "2", "summarize": 2},
        {"monthlyQuery": 2, "summaryEnabled": 2},
    ),
    (
        {"query_dimension": 0, "summarize": 0, "offset": 0, "length": 0},
        {"monthlyQuery": 0, "summaryEnabled": 0, "offset": 0, "length": 0},
    ),
    ({"offset": 3, "length": 10001}, {"offset": 3, "length": 10001}),
    ({"sids": [1, 1], "mids": 2}, {"sids": [1, 1], "mids": [2]}),
    ({"sids": (0, 1), "mids": [3, 2]}, {"sids": [0, 1], "mids": [3, 2]}),
    (
        {"start_date": "2026-11-20", "end_date": "2026-10-01"},
        {"startDate": "2026-11-20", "endDate": "2026-10-01"},
    ),
    (
        {"start_date": "2024-02-29", "end_date": "2026-10-01"},
        {"startDate": "2024-02-29", "endDate": "2026-10-01"},
    ),
    (
        {
            "start_date": datetime.datetime(2026, 10, 10, 23, 59),
            "end_date": datetime.date(2026, 10, 15),
        },
        {},
    ),
]
for status in ["All", "Deferred", "Disbursed"]:
    CASES.append(({"transaction_status": status}, {"orderStatus": status}))


@pytest.mark.parametrize("name,url,model", METHODS)
@pytest.mark.parametrize("inputs,expected", CASES)
def test_parameter_and_http_body(
    name: str,
    url: str,
    model: type[BaseModel],
    inputs: dict[str, object],
    expected: dict[str, int | list[bool | int] | str],
) -> None:
    args = BASE | inputs
    body = BODY | expected
    assert model.model_validate(args).model_dump_params() == body
    spy = Spy()
    with pytest.raises(Captured):
        asyncio.run(getattr(FinanceAPI, name)(spy, **args))
    assert spy.calls == [(("POST", url), {"body": body})]


INVALID = [
    (field, value)
    for field in ["query_dimension", "summarize", "offset", "length"]
    for value in [-1, 1.5, "", [], {}]
]
INVALID += [
    (field, value) for field in ["sids", "mids"] for value in [True, False, [0, True], [], [-1], "1", [1.5]]
]
INVALID += [("transaction_status", v) for v in ["", " \t", 3, [], {}]]
INVALID += [("currency_code", v) for v in ["", "US", "USDA", 3, [], {}]]
INVALID += [("start_date", None), ("end_date", "nonsense")]


@pytest.mark.parametrize("name,url,model", METHODS)
@pytest.mark.parametrize("field,value", INVALID)
def test_invalid_does_not_request(
    name: str,
    url: str,
    model: type[BaseModel],
    field: str,
    value: dict[str, object] | float | int | list[float | int] | str | None,
) -> None:
    args = BASE | {field: value}
    with pytest.raises(ValidationError):
        model.model_validate(args)
    spy = Spy()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(getattr(FinanceAPI, name)(spy, **args))
    assert not spy.calls


@pytest.mark.parametrize("model", [param.IncomeStatement, param.IncomeStatementExt])
def test_aliases_and_default(model: type[BaseModel]) -> None:
    assert not model.model_fields["query_dimension"].is_required()
    assert model.model_fields["query_dimension"].default is None
    assert model.model_validate(
        dict(
            startDate="2026-10-01",
            endDate="2026-10-15",
            monthlyQuery=1,
            orderStatus=" DisbursedAndSettled ",
            currencyCode="usd",
        )
    ).model_dump_params() == dict(
        startDate="2026-10",
        endDate="2026-10",
        monthlyQuery=1,
        orderStatus="DisbursedAndPreSettled",
        currencyCode="USD",
    )
    model.model_rebuild(force=True)
    get_type_hints(model)
    for mode in ["validation", "serialization"]:
        for alias in [True, False]:
            model.model_json_schema(mode=mode, by_alias=alias)


@pytest.mark.parametrize("name,url,model", METHODS)
def test_public_hints(name: str, url: str, model: type[BaseModel]) -> None:
    method = getattr(FinanceAPI, name)
    assert inspect.signature(method).parameters["query_dimension"].default is None
    get_type_hints(method)
    assert (
        "str/None" in method.__doc__
        or "transaction_status (str | None)" in method.__doc__
    )
    assert "DisbursedAndPreSettled" in method.__doc__


@pytest.mark.parametrize("name,url,model", METHODS[1:])
def test_product_search_is_preserved(name: str, url: str, model: type[BaseModel]) -> None:
    fields = {
        "IncomeStatementAsins": "asin",
        "IncomeStatementParentAsins": "parent_asin",
        "IncomeStatementMskus": "seller_sku",
        "IncomeStatementLskus": "local_sku",
    }
    spy = Spy()
    with pytest.raises(Captured):
        asyncio.run(getattr(FinanceAPI, name)(spy, **BASE, search_value=" TEST "))
    assert spy.calls == [
        (
            ("POST", url),
            {"body": BODY | {"searchField": fields[name], "searchValue": ["TEST"]}},
        )
    ]


@pytest.mark.parametrize(
    "model_name",
    [
        "IncomeStatement",
        "IncomeStatementSeller",
        "IncomeStatementAsin",
        "IncomeStatementMsku",
        "IncomeStatementLsku",
    ],
)
def test_misc_income_alias_and_public_name(model_name: str) -> None:
    from pydantic import TypeAdapter
    from lingxingapi.finance import schema

    model = getattr(schema, model_name)
    field = model.model_fields["misc_income"]
    assert "other_expenses" not in model.model_fields
    assert field.validation_alias == "others"
    assert field.annotation is float and field.is_required()
    adapter = TypeAdapter(field.annotation)
    for value in (0, 1468, -12.5, "2.25"):
        assert adapter.validate_python(value) == float(value)
    with pytest.raises(ValidationError):
        adapter.validate_python(None)
    for mode in ("validation", "serialization"):
        public = model.model_json_schema(mode=mode, by_alias=False)
        assert "misc_income" in public["properties"]
        assert "misc_income" in public["required"]
        assert "other_expenses" not in public["properties"]
    assert (
        "others"
        in model.model_json_schema(mode="validation", by_alias=True)["properties"]
    )


@pytest.mark.parametrize(
    "model_name",
    [
        "IncomeStatement",
        "IncomeStatementSeller",
        "IncomeStatementAsin",
        "IncomeStatementMsku",
        "IncomeStatementLsku",
    ],
)
def test_total_sales_refunds_alias_and_public_name(model_name: str) -> None:
    from pydantic import TypeAdapter
    from lingxingapi.finance import schema

    model = getattr(schema, model_name)
    field = model.model_fields["total_sales_refunds"]
    assert "product_sales_refunds" not in model.model_fields
    assert field.validation_alias == "totalSalesRefunds"
    assert field.annotation is float and field.is_required()
    adapter = TypeAdapter(field.annotation)
    for value in (0, 1468, -12.5, "2.25"):
        assert adapter.validate_python(value) == float(value)
    with pytest.raises(ValidationError):
        adapter.validate_python(None)
    for mode in ("validation", "serialization"):
        public = model.model_json_schema(mode=mode, by_alias=False)
        assert "total_sales_refunds" in public["properties"]
        assert "total_sales_refunds" in public["required"]
        assert "product_sales_refunds" not in public["properties"]
    assert (
        "totalSalesRefunds"
        in model.model_json_schema(mode="validation", by_alias=True)["properties"]
    )
