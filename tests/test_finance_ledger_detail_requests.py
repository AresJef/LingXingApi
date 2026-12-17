"""LedgerDetail inputs: synthetic transport only, with Summary isolation checks."""

from __future__ import annotations

from typing import NoReturn
import ast
import asyncio
from copy import deepcopy
import datetime as dt
import inspect
import textwrap
from types import SimpleNamespace
from typing import get_type_hints

import pytest
from pydantic import ValidationError

from lingxingapi import errors
from lingxingapi.finance import param, route, schema
from lingxingapi.finance.api import FinanceAPI
from documentation_contract import documentation_example, validate_output_structure

BASE = {"seller_ids": "SELLER", "start_date": "2026-10-01", "end_date": "2026-10-31"}
WIRE = {"sellerIds": ["SELLER"], "startDate": "2026-10-01", "endDate": "2026-10-31"}
EVENTS = (
    ("Shipments", "01"), ("CustomerReturns", "02"), ("WhseTransfers", "03"),
    ("Receipts", "04"), ("VendorReturns", "05"), ("Adjustments", "06"),
)
DISPOSITIONS = (("SELLABLE", "01"), ("UNSELLABLE", "02"), ("ALL", "03"))


def invoke(
    changes: dict[str, object],
    method: str=FinanceAPI.LedgerDetail,
) -> tuple[list[tuple[tuple[str, str], dict[str, object]]], schema.LedgerDetail]:
    """Call the real public method, replacing only signed transport."""
    calls = []
    response = {
        "code": 1, "msg": "success", "success": True, "traceId": "synthetic",
        "data": {"total": 0, "records": []},
    }

    async def send(*args: object, **kwargs: object) -> dict[str, object]:
        calls.append((args, kwargs))
        return deepcopy(response)

    result = asyncio.run(method(SimpleNamespace(_request_with_sign=send), **(BASE | changes)))
    return calls, result


@pytest.mark.parametrize("value", ["FBA000ABC123", "0012345", "0", "12345", "AB-01/xy", "", " 0012345 ", " \t "])
def test_reference_is_a_string_without_new_format_or_nonempty_constraints(value: str) -> None:
    expected = value.strip()
    model = param.LedgerDetail.model_validate(BASE | {"reference_id": value})
    assert type(model.reference_id) is str and model.reference_id == expected
    assert model.model_dump_params() == WIRE | {"referenceId": expected}
    calls, result = invoke({"reference_id": value})
    assert calls == [(("POST", route.LEDGER_DETAIL), {"body": WIRE | {"referenceId": expected}})]
    assert type(calls[0][1]["body"]["referenceId"]) is str
    assert isinstance(result, schema.LedgerDetail)
    assert result.data == [] and result.response_count == result.total_count == 0


@pytest.mark.parametrize("alias", ["reference_id", "referenceId"])
def test_reference_alias_and_none_omission(alias: str) -> None:
    assert param.LedgerDetail.model_validate_params(BASE | {alias: "00123"}) == WIRE | {"referenceId": "00123"}
    assert param.LedgerDetail.model_validate_params(BASE | {alias: None}) == WIRE
    calls, _ = invoke({"reference_id": None})
    assert calls == [(("POST", route.LEDGER_DETAIL), {"body": WIRE})]


@pytest.mark.parametrize("value", [0, 123, -1, 1.0, True, [], {}])
def test_reference_does_not_add_integer_compatibility_and_invalid_values_never_send(
    value: bool | dict[str, object] | float | int | list[object],
) -> None:
    calls = []

    async def send(*args: object, **kwargs: object) -> NoReturn:
        calls.append((args, kwargs))
        raise AssertionError("Invalid inputs must not reach transport")

    with pytest.raises(ValidationError):
        param.LedgerDetail.model_validate(BASE | {"reference_id": value})
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(FinanceAPI.LedgerDetail(SimpleNamespace(_request_with_sign=send), **(BASE | {"reference_id": value})))
    assert calls == []


@pytest.mark.parametrize("name, code", EVENTS)
@pytest.mark.parametrize("form", ["name", "code", "whitespace"])
def test_event_name_code_and_existing_trim_order(name: str, code: str, form: str) -> None:
    value = name if form == "name" else code if form == "code" else f" {name} "
    calls, _ = invoke({"event_types": value})
    assert calls == [(("POST", route.LEDGER_DETAIL), {"body": WIRE | {"eventTypes": [code]}})]


@pytest.mark.parametrize("name, code", DISPOSITIONS)
@pytest.mark.parametrize("form", ["name", "code", "whitespace"])
def test_disposition_does_not_move_trimming_before_name_mapping(name: str, code: str, form: str) -> None:
    value = name if form == "name" else code if form == "code" else f" {name} "
    expected = name if form == "whitespace" else code
    calls, _ = invoke({"disposition": value})
    assert calls == [(("POST", route.LEDGER_DETAIL), {"body": WIRE | {"disposition": expected}})]


@pytest.mark.parametrize("changes, expected", [
    ({"event_types": ["Shipments", "04", "future", "Shipments"]}, {"eventTypes": ["01", "04", "future", "01"]}),
    ({"event_types": ("Adjustments", "Receipts")}, {"eventTypes": ["06", "04"]}),
    ({"event_types": " unknown "}, {"eventTypes": ["unknown"]}),
    ({"event_types": "shipments"}, {"eventTypes": ["shipments"]}),
    ({"event_types": []}, {"eventTypes": []}),
    ({"event_types": None, "disposition": None}, {}),
    ({"disposition": " unknown "}, {"disposition": "unknown"}),
    ({"disposition": "sellable"}, {"disposition": "sellable"}),
    ({"disposition": " 01 "}, {"disposition": "01"}),
])
def test_existing_unknown_values_collections_and_optional_behavior(
    changes: dict[str, list[str] | str | tuple[str, str] | None],
    expected: dict[str, list[str] | str],
) -> None:
    calls, _ = invoke(changes)
    assert calls == [(("POST", route.LEDGER_DETAIL), {"body": WIRE | expected})]


@pytest.mark.parametrize("changes", [
    {"event_types": " "}, {"event_types": [""]}, {"event_types": 1},
    {"disposition": ""}, {"disposition": " "}, {"disposition": 1},
    {"seller_ids": None}, {"start_date": "not-a-date"}, {"offset": -1}, {"length": -1}, {"offset": False}, {"length": True},
])
def test_existing_invalid_inputs_remain_rejected_without_transport(changes: dict[str, int | list[str] | str | None]) -> None:
    calls = []

    async def send(*args: object, **kwargs: object) -> NoReturn:
        calls.append((args, kwargs))
        raise AssertionError("Invalid inputs must not reach transport")

    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(FinanceAPI.LedgerDetail(SimpleNamespace(_request_with_sign=send), **(BASE | changes)))
    assert calls == []


@pytest.mark.parametrize("changes, expected", [
    ({"seller_ids": []}, {"sellerIds": []}),
    ({"asins": [], "mskus": (), "fnskus": [], "country_codes": []}, {"asins": [], "mskus": [], "fnskus": [], "locations": []}),
    ({"asins": " A ", "mskus": (" M ", " M "), "fnskus": " F ", "country_codes": " US "}, {"asins": ["A"], "mskus": ["M", "M"], "fnskus": ["F"], "locations": ["US"]}),
    ({"start_date": "2026-10"}, {"startDate": "2026-10-01"}),
    ({"start_date": "2026-11-01"}, {"startDate": "2026-11-01"}),
    ({"start_date": dt.date(2026, 10, 2), "end_date": dt.datetime(2026, 10, 30, 12)}, {"startDate": "2026-10-02", "endDate": "2026-10-30"}),
    ({"offset": 0, "length": 0}, {"offset": 0, "length": 0}),
    ({"offset": "1", "length": "1001"}, {"offset": 1, "length": 1001}),
    ({"offset": 0.0, "length": 20.0}, {"offset": 0, "length": 20}),
])
def test_other_detail_inputs_have_no_new_limits(
    changes: dict[str, object],
    expected: dict[str, int | list[str] | str],
) -> None:
    calls, _ = invoke(changes)
    assert calls == [(("POST", route.LEDGER_DETAIL), {"body": WIRE | expected})]


@pytest.mark.parametrize("dimension, dates", [(1, ("2026-10", "2026-10")), (2, ("2026-10-01", "2026-10-31"))])
def test_summary_public_method_is_unchanged(dimension: int, dates: tuple[str, str]) -> None:
    calls, result = invoke({"query_dimension": dimension, "disposition": "SELLABLE", "offset": 0}, FinanceAPI.LedgerSummary)
    expected = WIRE | {"queryType": dimension, "startDate": dates[0], "endDate": dates[1], "disposition": "01", "offset": 0}
    assert calls == [(("POST", route.LEDGER_SUMMARY), {"body": expected})]
    assert isinstance(result, schema.LedgerSummary)
    assert "reference_id" not in inspect.signature(FinanceAPI.LedgerSummary).parameters
    assert "event_types" not in inspect.signature(FinanceAPI.LedgerSummary).parameters


@pytest.mark.parametrize("value, expected", [(123, 123), ("00123", 123), (0, 0), (None, None)])
def test_summary_direct_parameter_retains_its_existing_reference_type(
    value: bool | int | str | None,
    expected: int | None,
) -> None:
    parsed = param.LedgerSummary.model_validate(BASE | {"query_dimension": 2, "reference_id": value})
    assert parsed.reference_id == expected
    assert type(parsed.reference_id) is type(expected)
    if expected is None:
        assert "referenceId" not in parsed.model_dump_params()
    else:
        assert parsed.model_dump_params()["referenceId"] == expected


@pytest.mark.parametrize("value", ["FBA000ABC123", "", -1, False, True])
def test_summary_direct_parameter_does_not_inherit_new_detail_reference_acceptance(value: int | str) -> None:
    with pytest.raises(ValidationError):
        param.LedgerSummary.model_validate(BASE | {"query_dimension": 2, "reference_id": value})


def test_annotations_schemas_and_documentation_describe_actual_inputs() -> None:
    assert get_type_hints(FinanceAPI.LedgerDetail)["reference_id"] == str | None
    assert get_type_hints(param.LedgerDetail._validate_event_types)["return"] == list[str] | None
    assert param.LedgerDetail.model_rebuild(force=True)
    assert param.LedgerSummary.model_rebuild(force=True)
    for mode in ("validation", "serialization"):
        for by_alias in (False, True):
            key = "referenceId" if by_alias else "reference_id"
            detail = param.LedgerDetail.model_json_schema(mode=mode, by_alias=by_alias)["properties"][key]
            summary = param.LedgerSummary.model_json_schema(mode=mode, by_alias=by_alias)["properties"][key]
            assert detail["anyOf"] == [{"type": "string"}, {"type": "null"}]
            assert summary["anyOf"] == [{"minimum": 0, "type": "integer"}, {"type": "null"}]
            assert detail["default"] is summary["default"] is None
    for name in ("reference_id", "event_types", "disposition"):
        field = param.LedgerDetail.model_fields[name]
        assert field.description and "\n" not in field.description and "\\n" not in field.description
        assert len(field.examples) == 1
        param.LedgerDetail.model_validate(BASE | {name: field.examples[0]})
    call, shown = documentation_example(FinanceAPI.LedgerDetail)
    validate_output_structure(shown, schema.LedgerDetail)
    assert call.func.attr == "LedgerDetail"
    assert shown["response_count"] == shown["total_count"] == 1
    assert shown["data"][0]["reference_id"] == "40040360129530"
    doc = inspect.getdoc(FinanceAPI.LedgerDetail)
    assert "reference_id (str | None)" in doc and "disposition (str | None)" in doc
    assert "finance.schema.LedgerDetail" in doc


def test_reference_follows_disposition_in_public_signature_docs_and_argument_dict() -> None:
    method = FinanceAPI.LedgerDetail
    signature = inspect.signature(method)
    names = list(signature.parameters)
    assert names.index("reference_id") == names.index("disposition") + 1
    assert signature.parameters["reference_id"].kind is inspect.Parameter.KEYWORD_ONLY
    assert signature.parameters["disposition"].kind is inspect.Parameter.KEYWORD_ONLY
    doc = inspect.getdoc(method)
    assert doc.index("disposition (str | None)") < doc.index("reference_id (str | None)") < doc.index("offset (int | None)")
    tree = ast.parse(textwrap.dedent(inspect.getsource(method)))
    assignment = next(node for node in ast.walk(tree) if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "args" for target in node.targets))
    keys = [key.value for key in assignment.value.keys]
    assert keys.index("reference_id") == keys.index("disposition") + 1
    for model in (param.LedgerDetail, param.LedgerSummary):
        order = list(model.model_fields)
        start = order.index("event_types")
        assert order[start:start+3] == ["event_types", "disposition", "reference_id"]


@pytest.mark.parametrize("reverse", [False, True])
def test_keyword_call_order_does_not_change_reference_disposition_wire_body(reverse: bool) -> None:
    entries = [("disposition", "SELLABLE"), ("reference_id", "00123")]
    changes = dict(reversed(entries) if reverse else entries)
    calls, _ = invoke(changes)
    body = calls[0][1]["body"]
    assert calls == [(("POST", route.LEDGER_DETAIL), {"body": WIRE | {"disposition": "01", "referenceId": "00123"}})]
    assert list(body) == sorted(body)


def test_all_detail_parameter_fields_have_single_value_documentation() -> None:
    """Every field has metadata without changing defaults or example validity."""
    for name, field in param.LedgerDetail.model_fields.items():
        assert field.description and "\n" not in field.description and "\\n" not in field.description
        assert isinstance(field.examples, list) and len(field.examples) == 1
        example = field.examples[0]
        if isinstance(example, list):
            assert len(example) <= 1
        param.LedgerDetail.model_validate(BASE | {name: example})
        assert field.is_required() == (name in {"seller_ids", "start_date", "end_date"})
        if not field.is_required():
            assert field.default is None
    for name in ("offset", "length", "seller_ids", "start_date", "end_date", "asins", "mskus", "fnskus", "country_codes"):
        detail = param.LedgerDetail.model_fields[name]
        summary = param.LedgerSummary.model_fields[name]
        assert (summary.description, summary.examples) == (detail.description, detail.examples)


def test_detail_validator_docs_describe_preserved_normalization_rules() -> None:
    from lingxingapi.fields import DateStr, NonEmptyStrList

    hints = get_type_hints(param.LedgerDetail, include_extras=True)
    assert hints["seller_ids"] == NonEmptyStrList
    for name in ("seller_ids", "asins", "mskus", "fnskus", "country_codes"):
        if name != "seller_ids":
            assert hints[name] == NonEmptyStrList | None
        doc = param.LedgerDetail.model_fields[name].description
        assert all(phrase in doc for phrase in ("去除首尾空白", "重复项", "空容器"))
    for name in ("start_date", "end_date"):
        assert hints[name] == DateStr
        doc = param.LedgerDetail.model_fields[name].description
        assert "拒绝 None" in doc and "先后关系" in doc
    assert param.LedgerDetail.model_validate({**BASE, "end_date": 0}).end_date == "1970-01-01"
    expected = {
        "_validate_event_types": ("裁剪后映射", "重复项", "未知非空值"),
        "_validate_disposition": ("精确匹配", "不将带空白名称重新映射"),
    }
    tree = ast.parse(textwrap.dedent(inspect.getsource(param.LedgerDetail.__base__)))
    for name, phrases in expected.items():
        method = getattr(param.LedgerDetail, name)
        doc = inspect.getdoc(method)
        assert doc and all(phrase in doc for phrase in phrases)
        node = next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == name)
        assert node.args.args[0].arg == "cls" and node.args.args[0].annotation is None


@pytest.mark.parametrize("offset, length", [(0, 50), (50, 50), (100, 50), (50, 1000), (101, 1000)])
def test_pagination_parameters_are_sent_without_local_page_or_alignment_rewrite(
    offset: int,
    length: int,
) -> None:
    """Synthetic transport check; no claim about unseen server page contents."""
    calls, _ = invoke({"offset": offset, "length": length})
    assert calls == [(("POST", route.LEDGER_DETAIL), {"body": WIRE | {"offset": offset, "length": length}})]


def test_pagination_docs_recommend_fixed_length_without_claiming_server_formula() -> None:
    doc = inspect.getdoc(FinanceAPI.LedgerDetail)
    assert "保持 length 不变" in doc and "按 length 的倍数递增 offset" in doc
    assert "原 offset 不保证对应相同的记录位置" in doc
    assert "floor(" not in doc
