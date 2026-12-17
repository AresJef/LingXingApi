"""LedgerValuation 当前参数、完整请求与说明契约；不连接网络。"""
from __future__ import annotations
from collections.abc import Iterable
from typing import NoReturn
import asyncio
import datetime
import json
import socket
import pytest
from pydantic import ValidationError
from lingxingapi.finance import param
from lingxingapi.finance.api import FinanceAPI
from lingxingapi import errors

BASE = dict(start_date="2026-10-01", end_date="2026-10-31", date_type=1)
ALIASES = dict(offset="offset", length="length", start_date="start_date", end_date="end_date", date_type="query_type", transaction_types="business_types", transaction_numbers="business_numbers", source_numbers="origin_accounts", warehouse_names="wh_names", seller_names="shop_names", mskus="mskus", lskus="skus", dispositions="disposition_types")
OMIT = "__OMITTED__"
REJECT = "__REJECT__"
CASES = []
def add(field: str, rows: Iterable[dict[str, object]]) -> None:
    for label, value, expected in rows:
        CASES.append(pytest.param(field, value, expected, id=field+"-"+label))
add("date_type", [("one",1,"01"),("two",2,"02"),("string-one","1","01"),("string-two","2","02"),("wire-one","01","01"),("wire-two","02","02"),("unknown","03","03"),("text","abc","abc"),("trim"," 01 ","01"),("true",True,REJECT),("false",False,REJECT),("none",None,REJECT),("float-one",1.0,REJECT),("float-two",2.0,REJECT),("three",3,REJECT),("empty","",REJECT),("blank"," ",REJECT)])
for field in ("transaction_types", "dispositions"):
    add(field,[("scalar",1,[1]),("multi",[1,2],[1,2]),("tuple",(1,2),[1,2]),("duplicate",[1,1],[1,1]),("zero",0,[0]),("unknown",999,[999]),("true",True,REJECT),("bool-items",[True,False],REJECT),("empty",[],REJECT),("none",None,OMIT),("blank"," ",REJECT),("str","1",REJECT),("str-item",["1"],REJECT),("negative",[-1],REJECT),("float",[1.0],REJECT),("none-item",[None],REJECT),("dict",{},REJECT)])
for field in ("transaction_numbers","source_numbers","warehouse_names","seller_names","mskus","lskus"):
    add(field,[("scalar","A",["A"]),("multi",["A","B"],["A","B"]),("tuple",("A","B"),["A","B"]),("trim-duplicates",[" A ","A"],["A","A"]),("empty",[],[]),("none",None,OMIT),("blank"," ",REJECT),("empty-str","",REJECT),("blank-item",[" "],REJECT),("none-item",[None],REJECT),("number",1,REJECT),("number-item",[1],REJECT),("bool",True,REJECT),("dict",{},REJECT)])
for field in ("offset", "length"):
    add(field,[("zero",0,0),("positive",200,200),("large",100000,100000),("negative",-1,REJECT),("string","2",2),("string-float","2.0",2),("integral-float",2.0,2),("fraction",2.5,REJECT),("none",None,OMIT),("true",True,REJECT),("false",False,REJECT),("blank"," ",REJECT)])
for field in ("start_date","end_date"):
    add(field,[("date",datetime.date(2026,10,15),"2026-10-15"),("datetime",datetime.datetime(2026,10,15,12,30),"2026-10-15"),("invalid","not-a-date",REJECT),("none",None,REJECT),("blank"," ",REJECT)])

class Captured(Exception):
    pass
class Spy:
    def __init__(self) -> None: self.calls: list[tuple[tuple[object, ...], dict[str, object]]]=[]
    async def _request_with_sign(self,*args: object,**kwargs: object) -> NoReturn:
        self.calls.append((args,kwargs))
        raise Captured()

@pytest.fixture(autouse=True)
def deny_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def blocked(*a: object,**kw: object) -> NoReturn: raise AssertionError("Network forbidden in offline suite")
    monkeypatch.setattr(socket,"create_connection",blocked)
    monkeypatch.setattr(socket.socket,"connect",blocked)

def exact(a: str,b: str) -> None:
    assert type(a) is type(b)
    assert a == b
    if isinstance(a,list):
        for x,y in zip(a,b, strict=True):
            exact(x,y)

@pytest.mark.parametrize("field,value,expected",CASES)
def test_model_and_public_api(field: str,value: object,expected: int | list[bool | int | str] | str) -> None:
    inputs=BASE|{field:value}
    spy=Spy()
    if expected == REJECT:
        with pytest.raises(ValidationError):
            param.LedgerValuation.model_validate(inputs)
        with pytest.raises(errors.InvalidParametersError):
            asyncio.run(FinanceAPI.LedgerValuation(spy,**inputs))
        assert spy.calls == []
    else:
        output=param.LedgerValuation.model_validate(inputs).model_dump_params()
        exact(output.get(ALIASES[field],OMIT),expected)
        with pytest.raises(Captured):
            asyncio.run(FinanceAPI.LedgerValuation(spy,**inputs))
        assert spy.calls == [(("POST","/cost/center/api/cost/stream"),{"body":output})]
        exact(json.loads(json.dumps(output)).get(ALIASES[field],OMIT), expected)

@pytest.mark.parametrize("start,end",[("2026-09-30","2026-10-01"),("2026-10-31","2026-10-01"),("2026-10-01","2026-10-01")])
def test_cross_field_dates_currently_not_restricted(start: str,end: str) -> None:
    inputs=BASE|dict(start_date=start,end_date=end)
    spy=Spy()
    with pytest.raises(Captured):
        asyncio.run(FinanceAPI.LedgerValuation(spy,**inputs))
    assert spy.calls==[(("POST","/cost/center/api/cost/stream"),{"body":{"start_date":start,"end_date":end,"query_type":"01"}})]

def test_complete_body_and_none_omission() -> None:
    inputs=BASE|dict(transaction_types=[1,10],transaction_numbers=" T ",source_numbers="S",warehouse_names="W",seller_names="N",mskus="M",lskus="L",dispositions=[1,2],offset=0,length=200)
    expected=dict(start_date="2026-10-01",end_date="2026-10-31",query_type="01",business_types=[1,10],business_numbers=["T"],origin_accounts=["S"],wh_names=["W"],shop_names=["N"],mskus=["M"],skus=["L"],disposition_types=[1,2],offset=0,length=200)
    assert param.LedgerValuation.model_validate(inputs).model_dump_params()==expected
    spy=Spy()
    with pytest.raises(Captured):
        asyncio.run(FinanceAPI.LedgerValuation(spy,**inputs))
    assert spy.calls==[(("POST","/cost/center/api/cost/stream"),{"body":expected})]
    assert param.LedgerValuation.model_validate(BASE).model_dump_params()==dict(start_date="2026-10-01",end_date="2026-10-31",query_type="01")

@pytest.mark.parametrize("field",list(ALIASES))
def test_alias_name_parity(field: str) -> None:
    value={"start_date":"2026-10-01","end_date":"2026-10-31","date_type":2,"offset":0,"length":200,"transaction_types":[1],"dispositions":[2]}.get(field,["A"])
    name=BASE|{field:value}
    aliased={ALIASES[k]:v for k,v in name.items()}
    assert param.LedgerValuation.model_validate(name).model_dump_params()==param.LedgerValuation.model_validate(aliased).model_dump_params()

@pytest.mark.parametrize("field",["start_date","end_date","date_type"])
def test_required_fields(field: str) -> None:
    inputs=BASE.copy()
    inputs.pop(field)
    with pytest.raises(ValidationError):
        param.LedgerValuation.model_validate(inputs)
    spy=Spy()
    with pytest.raises(TypeError):
        asyncio.run(FinanceAPI.LedgerValuation(spy,**inputs))
    assert spy.calls==[]


@pytest.mark.parametrize("value,expected", [
    (" 1 ", "01"), (" 2 ", "02"), ("\t1\n", "01"), ("\t2\n", "02"),
    (" 01 ", "01"), (" 02 ", "02"), ("03", "03"), ("future-value", "future-value"),
    (" future-value ", "future-value"), ("1.0", "1.0"), ("001", "001"),
])
def test_strings_trim_before_date_type_mapping_without_new_enum(value: str, expected: str) -> None:
    model=param.LedgerValuation.model_validate(BASE | {"date_type":value})
    assert model.date_type==expected
    spy=Spy()
    with pytest.raises(Captured):
        asyncio.run(FinanceAPI.LedgerValuation(spy,**(BASE | {"date_type":value})))
    assert spy.calls==[(("POST","/cost/center/api/cost/stream"),{"body":{"start_date":"2026-10-01","end_date":"2026-10-31","query_type":expected}})]


@pytest.mark.parametrize("value", [True, False, 0.0, 1.0, 2.0, 3.0, -1.0, 1.5, float("nan"), float("inf")])
def test_boolean_and_float_rejection_is_local_and_never_sends(value: bool | float) -> None:
    args=BASE | {"date_type":value}
    with pytest.raises(ValidationError,match="不接受布尔值或浮点数"):
        param.LedgerValuation.model_validate(args)
    spy=Spy()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(FinanceAPI.LedgerValuation(spy,**args))
    assert spy.calls==[]


@pytest.mark.parametrize("value", [0,3,-1,None,""," ",[],{},[1]])
def test_existing_invalid_types_remain_rejected(
    value: dict[str, object] | int | list[int] | str | None,
) -> None:
    with pytest.raises(ValidationError):
        param.LedgerValuation.model_validate(BASE | {"date_type":value})
    spy=Spy()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(FinanceAPI.LedgerValuation(spy,**(BASE | {"date_type":value})))
    assert spy.calls==[]


def test_required_default_annotation_and_request_header_contract() -> None:
    import inspect
    from typing import get_type_hints
    from lingxingapi.finance import schema
    sig=inspect.signature(FinanceAPI.LedgerValuation)
    assert get_type_hints(FinanceAPI.LedgerValuation)["date_type"]==int | str
    assert sig.parameters["date_type"].default is inspect.Parameter.empty
    for name in ("transaction_types","length","offset"):
        assert sig.parameters[name].default is None
        field=param.LedgerValuation.model_fields[name]
        assert field.default is None and not field.is_required()
    assert param.LedgerValuation.model_fields["date_type"].is_required()
    assert param.LedgerValuation.model_fields["date_type"].alias=="query_type"
    assert get_type_hints(FinanceAPI.LedgerValuation)["return"] is schema.LedgerValuation
    assert "headers" not in sig.parameters
    for value in (1,2,"1","2","01","02"):
        spy=Spy()
        with pytest.raises(Captured):
            asyncio.run(FinanceAPI.LedgerValuation(spy,**(BASE | {"date_type":value})))
        assert set(spy.calls[0][1])=={"body"}
        assert type(spy.calls[0][1]["body"]["query_type"]) is str
        assert spy.calls[0][1]["body"]["query_type"] in ("01","02")
        assert {"length","offset","business_types"}.isdisjoint(spy.calls[0][1]["body"])


def test_target_docs_format_current_example_shape_and_confirmed_semantics() -> None:
    import ast
    import inspect
    from documentation_contract import documentation_example,validate_output_structure
    from lingxingapi.finance import schema
    doc=inspect.getdoc(FinanceAPI.LedgerValuation)
    assert "领星接口文档: 财务.[查询FBA成本计价流水](https://apidoc.lingxing.com/new/api-docs/Finance/CostStream/)" in doc
    assert doc.index("## Docs")<doc.index("Args:")<doc.index("Returns:")<doc.index("Examples:")
    assert "默认分页大小回显为 10000" in doc and "不保证精确逐行偏移" in doc
    assert "固定 length" in doc and "先去除首尾空白" in doc
    assert "SDK 省略该键" in doc and "不表示最大允许长度" in doc
    assert "float(" not in doc and "floor(" not in doc
    call,shown=documentation_example(FinanceAPI.LedgerValuation)
    validate_output_structure(shown,schema.LedgerValuation)
    args={keyword.arg:ast.literal_eval(keyword.value) for keyword in call.keywords}
    assert param.LedgerValuation.model_validate(args).model_dump_params()["query_type"]=="01"
    assert shown["response_count"]==shown["total_count"]==1
    assert len([row for row in shown["data"] if row is not Ellipsis])==1
    assert len(shown["data"]) == 1
    assert list(shown["data"][0]) == list(VALUATION_RESPONSE_NAMES.values())
    output=doc.split(".. code-block:: python")[2].splitlines()
    for i,line in enumerate(output):
        if line.lstrip().startswith('"') and '":' in line:
            assert output[i-1].lstrip().startswith("#")
    field=param.LedgerValuation.model_fields["date_type"]
    assert field.examples==["01"] and field.description and "\n" not in field.description
    assert "不增加本地枚举限制" in field.description


@pytest.mark.parametrize("whitespace", [" ", "\t", "\n", "\r\n", "\u3000", "\u00a0"])
@pytest.mark.parametrize("value,expected", [("1", "01"), ("2", "02"), ("01", "01"), ("02", "02"), ("03", "03"), ("other", "other")])
def test_date_type_whitespace_normalization_and_wire_alias(whitespace: str,value: str,expected: str) -> None:
    padded=whitespace+value+whitespace
    by_name=param.LedgerValuation.model_validate(BASE | {"date_type":padded}).model_dump_params()
    by_alias=param.LedgerValuation.model_validate({"start_date":BASE["start_date"],"end_date":BASE["end_date"],"query_type":padded}).model_dump_params()
    assert by_name==by_alias=={"start_date":"2026-10-01","end_date":"2026-10-31","query_type":expected}
    spy=Spy()
    with pytest.raises(Captured):
        asyncio.run(FinanceAPI.LedgerValuation(spy,**(BASE | {"date_type":padded})))
    assert spy.calls==[(("POST","/cost/center/api/cost/stream"),{"body":by_name})]


# These response rows are synthetic offline inputs, not captured API data.
VALUATION_RESPONSE_NAMES = {
    "unique_key": "uid",
    "serial_number": "serial_number",
    "shop_name": "seller_name",
    "wh_name": "warehouse_name",
    "sales_platform": "sales_platform",
    "msku": "msku",
    "sku": "lsku",
    "disposition_type": "disposition",
    "business_type": "transaction_type_code",
    "business_type_desc": "transaction_type",
    "business_number": "transaction_number",
    "reason": "transaction_reason",
    "origin_account": "source_reference",
    "stream_date": "transaction_date",
    "settlement_date": "settlement_date",
    "cost_source": "cost_source",
    "change_quantity": "balance_qty_chg",
    "change_purchase_unit_price": "purchase_unit_price_chg",
    "change_purchase_amount": "purchase_amt_chg",
    "change_logistics_unit_price": "logistics_unit_price_chg",
    "change_logistics_amount": "logistics_amt_chg",
    "change_other_unit_price": "other_unit_price_chg",
    "change_other_amount": "other_amt_chg",
    "balance_quantity": "balance_qty",
    "balance_purchase_unit_price": "purchase_unit_price",
    "balance_purchase_amount": "purchase_amt",
    "balance_logistics_unit_price": "logistics_unit_price",
    "balance_logistics_amount": "logistics_amt",
    "balance_other_unit_price": "other_unit_price",
    "balance_other_amount": "other_amt",
    "source_data_time": "source_update_time",
    "data_version": "data_version"
}
VALUATION_DEFAULTS = {'sales_platform': '', 'settlement_date': '', 'change_quantity': 0, 'change_purchase_unit_price': 0.0, 'change_purchase_amount': 0.0, 'change_logistics_unit_price': 0.0, 'change_logistics_amount': 0.0, 'change_other_unit_price': 0.0, 'change_other_amount': 0.0}
VALUATION_QUANTITY_KEYS = ("balance_quantity", "change_quantity")
VALUATION_COST_KEYS = tuple(key for key in VALUATION_RESPONSE_NAMES if key.startswith(("balance_", "change_")) and key not in VALUATION_QUANTITY_KEYS)
VALUATION_REQUIRED_WIRES = tuple(key for key in VALUATION_RESPONSE_NAMES if key not in VALUATION_DEFAULTS)


def valuation_synthetic_row() -> dict[str, object]:
    row = {key: "SYNTHETIC_" + key for key in VALUATION_RESPONSE_NAMES}
    row["origin_account"] = "来源说明，业务编号：SYNTHETIC，流水编号：SYNTHETIC"
    row["balance_quantity"] = "-3"
    row["change_quantity"] = "-2"
    row.update({key: str(-1.25 * index) for index, key in enumerate(VALUATION_COST_KEYS)})
    return row


@pytest.mark.parametrize("by_alias", [False, True])
def test_response_approved_names_keep_wire_aliases_and_serialization(by_alias: bool) -> None:
    from lingxingapi.finance.schema import LedgerValuationItem

    raw = valuation_synthetic_row()
    model = LedgerValuationItem.model_validate(raw)
    expected = {
        name: float(raw[key]) if key in VALUATION_COST_KEYS else int(raw[key]) if key in VALUATION_QUANTITY_KEYS else raw[key]
        for key, name in VALUATION_RESPONSE_NAMES.items()
    }
    assert list(LedgerValuationItem.model_fields) == list(VALUATION_RESPONSE_NAMES.values())
    exact(model.model_dump(by_alias=by_alias), expected)
    assert json.loads(model.model_dump_json(by_alias=by_alias)) == expected
    for key, name in VALUATION_RESPONSE_NAMES.items():
        assert type(getattr(model, name)) is type(expected[name])
        field = LedgerValuationItem.model_fields[name]
        assert field.is_required() is (key not in VALUATION_DEFAULTS)
        assert field.default_factory is None
        if key in VALUATION_DEFAULTS:
            assert field.default == VALUATION_DEFAULTS[key]
            assert type(field.default) is type(VALUATION_DEFAULTS[key])
        assert field.validation_alias == (key if key != name or key == "cost_source" else None)
        assert field.serialization_alias is None
    for old_name in ("source_data_time", "source_numbers", "purchase_unit_cost", "purchase_total_cost", "logistics_unit_cost", "logistics_total_cost", "other_unit_cost", "other_total_cost"):
        assert not hasattr(model, old_name)
        assert old_name not in model.model_dump()


@pytest.mark.parametrize("wire", VALUATION_REQUIRED_WIRES)
@pytest.mark.parametrize("missing", [False, True], ids=["null", "missing"])
def test_response_required_fields_reject_missing_and_null_without_defaults(wire: str, missing: bool) -> None:
    from lingxingapi.finance.schema import LedgerValuationItem

    raw = valuation_synthetic_row()
    if missing:
        raw.pop(wire)
    else:
        raw[wire] = None
    with pytest.raises(ValidationError) as error:
        LedgerValuationItem.model_validate(raw)
    assert [item["loc"] for item in error.value.errors()] == [(wire,)]


def test_response_names_keep_nested_wrapper_and_source_filter_contract() -> None:
    from lingxingapi.finance import schema

    raw = valuation_synthetic_row()
    response = schema.LedgerValuation.model_validate({"code": 0, "message": "success", "traceId": "SYNTHETIC_TRACE", "response_time": "2000-01-01 00:00:00", "data": {"records": [raw], "total": 1}})
    assert response.response_count == response.total_count == 1
    assert response.model_dump()["data"] == [schema.LedgerValuationItem.model_validate(raw).model_dump()]
    assert param.LedgerValuation.model_validate(BASE | {"source_numbers": "SYNTHETIC"}).model_dump_params()["origin_accounts"] == ["SYNTHETIC"]


@pytest.mark.parametrize("supplied, expected", [
    ({}, "success"), ({"msg": "operation complete"}, "operation complete"),
    ({"message": "primary", "msg": "secondary"}, "primary"),
    ({"message": "", "msg": "secondary"}, ""),
    ({"message": None, "msg": "secondary"}, "success"),
    ({"msg": None}, "success"), ({"msg": ""}, ""),
    ({"message": "primary"}, "primary"), ({"message": None}, "success"),
])
@pytest.mark.parametrize("by_alias", [False, True])
def test_valuation_local_message_alias_matches_ledger_precedent(
    supplied: dict[str, str | None],
    expected: str,
    by_alias: bool,
) -> None:
    from copy import deepcopy
    from lingxingapi.finance import schema

    raw = {"code": 1, "success": True, "traceId": "SYNTHETIC_TRACE", "response_time": "2000-01-01 00:00:00", "data": {"total": 9, "records": []}} | supplied
    model = schema.LedgerValuation.model_validate(deepcopy(raw))
    precedent = schema.LedgerDetail.model_validate(deepcopy(raw))
    assert model.message == precedent.message == expected
    assert model.model_dump(by_alias=by_alias)["message"] == expected
    assert json.loads(model.model_dump_json(by_alias=by_alias))["message"] == expected
    assert "msg" not in model.model_dump(by_alias=by_alias)
    assert model.request_id == "SYNTHETIC_TRACE"
    assert model.response_count == 0 and model.total_count == 9
    assert model.errors == [] and model.code == 1


def test_valuation_message_alias_matches_shared_type_and_default() -> None:
    from lingxingapi.base.schema import ResponseV1TraceId
    from lingxingapi.finance import schema

    field = schema.LedgerValuation.model_fields["message"]
    base_field = ResponseV1TraceId.model_fields["message"]
    assert field.annotation == base_field.annotation
    assert field.metadata == base_field.metadata
    assert field.default == base_field.default == "success"
    assert field.validation_alias.choices == ["message", "msg"]
    assert base_field.validation_alias.choices == ["message", "msg"]
    assert ResponseV1TraceId.model_validate({"msg": "wire message", "data": []}).message == "wire message"


def test_valuation_complete_item_has_all_observed_business_fields() -> None:
    from lingxingapi.finance.schema import LedgerValuationItem

    assert len(LedgerValuationItem.model_fields) == 32
    assert set(LedgerValuationItem.model_fields) == {
        "uid", "serial_number", "seller_name", "warehouse_name", "sales_platform",
        "msku", "lsku", "disposition", "transaction_type_code", "transaction_type",
        "transaction_number", "transaction_reason", "source_reference", "transaction_date",
        "settlement_date", "cost_source", "balance_qty_chg", "purchase_unit_price_chg",
        "purchase_amt_chg", "logistics_unit_price_chg", "logistics_amt_chg",
        "other_unit_price_chg", "other_amt_chg", "balance_qty", "purchase_unit_price",
        "purchase_amt", "logistics_unit_price", "logistics_amt", "other_unit_price",
        "other_amt", "source_update_time", "data_version",
    }


@pytest.mark.parametrize("wire, expected", VALUATION_DEFAULTS.items())
def test_valuation_missing_optional_fields_use_sdk_defaults_without_raw_invention(
    wire: str,
    expected: float | int | str,
) -> None:
    from lingxingapi.finance.schema import LedgerValuationItem

    raw = valuation_synthetic_row()
    raw.pop(wire)
    model = LedgerValuationItem.model_validate(raw)
    public = VALUATION_RESPONSE_NAMES[wire]
    assert wire not in raw and public not in model.model_fields_set
    assert getattr(model, public) == expected
    assert type(getattr(model, public)) is type(expected)
    assert model.model_dump()[public] == expected
    assert public not in model.model_dump(exclude_unset=True)


@pytest.mark.parametrize("wire", ["settlement_date", "sales_platform"])
@pytest.mark.parametrize("value", [None, "", "  unchanged raw text  "])
def test_valuation_nullable_text_preserves_strings_and_converts_only_null(
    wire: str,
    value: str | None,
) -> None:
    from lingxingapi.finance.schema import LedgerValuationItem

    raw = valuation_synthetic_row() | {wire: value}
    model = LedgerValuationItem.model_validate(raw)
    assert getattr(model, wire) == ("" if value is None else value)
    assert type(getattr(model, wire)) is str
    assert wire in model.model_fields_set
    assert raw[wire] is value


@pytest.mark.parametrize("wire", [key for key in VALUATION_DEFAULTS if key.startswith("change_")])
def test_valuation_change_numeric_null_is_not_a_missing_key_default(wire: str) -> None:
    from lingxingapi.finance.schema import LedgerValuationItem

    with pytest.raises(ValidationError) as error:
        LedgerValuationItem.model_validate(valuation_synthetic_row() | {wire: None})
    assert [item["loc"] for item in error.value.errors()] == [(wire,)]


@pytest.mark.parametrize("wire", VALUATION_QUANTITY_KEYS + VALUATION_COST_KEYS)
@pytest.mark.parametrize("value", [0, -2, "3", "-4.0", True])
def test_valuation_numeric_fields_keep_pydantic_signed_conversion_without_new_constraints(
    wire: str,
    value: bool | int | str,
) -> None:
    from lingxingapi.finance.schema import LedgerValuationItem

    model = LedgerValuationItem.model_validate(valuation_synthetic_row() | {wire: value})
    convert = int if wire in VALUATION_QUANTITY_KEYS else float
    expected = convert(float(value))
    actual = getattr(model, VALUATION_RESPONSE_NAMES[wire])
    assert actual == expected and type(actual) is convert


def test_valuation_descriptions_and_order_explain_source_defaults_without_new_runtime_rules() -> None:
    from lingxingapi.finance.schema import LedgerValuationItem

    assert list(LedgerValuationItem.model_fields) == list(VALUATION_RESPONSE_NAMES.values())
    for field in LedgerValuationItem.model_fields.values():
        assert field.description and "\n" not in field.description and "\\n" not in field.description
    for name in ("balance_qty_chg", "purchase_unit_price_chg", "purchase_amt_chg", "logistics_unit_price_chg", "logistics_amt_chg", "other_unit_price_chg", "other_amt_chg"):
        assert LedgerValuationItem.model_fields[name].default == 0
    assert "缺失的变动数量及成本字段由 SDK 补零" in LedgerValuationItem.__doc__
    assert "不是两个单价之差" in LedgerValuationItem.__doc__
    assert "不代表数据源实际返回零" in LedgerValuationItem.__doc__
    assert "不转换时区" in LedgerValuationItem.model_fields["source_update_time"].description


def test_valuation_complete_field_examples_match_single_coherent_api_row() -> None:
    from documentation_contract import documentation_example, validate_field_examples
    from lingxingapi.finance import schema

    item = validate_field_examples(schema.LedgerValuationItem)
    _, shown = documentation_example(FinanceAPI.LedgerValuation)
    assert item == shown["data"][0]
    assert schema.LedgerValuation.model_fields["data"].examples == [[item]]
    assert shown["message"] == "操作成功"
