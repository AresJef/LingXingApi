"""AdsInvoices parameter/request regressions; synthetic inputs and no network."""
from __future__ import annotations
from itertools import product
from copy import deepcopy
from typing import get_type_hints
from collections.abc import Iterable
from lingxingapi.base.api import _JSONValue
from typing import NoReturn
import asyncio
import datetime as dt
import inspect
import json
import socket
import pytest
from pydantic import ValidationError
from lingxingapi.finance import param, schema
from lingxingapi.finance.api import FinanceAPI
from lingxingapi import errors

BASE = {'start_date':'2026-10-01','end_date':'2026-10-31'}
WIRE = {'invoice_start_time':'2026-10-01','invoice_end_time':'2026-10-31'}
ROUTE = '/bd/profit/report/open/report/ads/invoice/list'
ALIASES = {'start_date':'invoice_start_time','end_date':'invoice_end_time','search_field':'search_type'}
OMIT='__OMIT__'
REJECT='__REJECT__'
CASES=[]
def add(field: str, rows: Iterable[dict[str, object]]) -> None:
    for label,value,expected in rows:
        CASES.append(pytest.param(field,value,expected,id=field+'-'+label))
for field in ('start_date','end_date'):
    add(field,[('iso','2026-10-15','2026-10-15'),('date',dt.date(2026,10,15),'2026-10-15'),('datetime',dt.datetime(2026,10,15,23,59),'2026-10-15'),('timezone','2026-10-15T23:59:00-08:00','2026-10-15'),('month','2026-10','2026-10-01'),('slash','2026/10/15','2026-10-15'),('invalid-day-normalized','2026-02-30','2026-02-28'),('leap','2024-02-29','2024-02-29'),('nonleap-normalized','2025-02-29','2025-02-28'),('zero',0,'1970-01-01'),('true',True,REJECT),('false',False,REJECT),('none',None,REJECT),('invalid','not-a-date',REJECT),('empty','',REJECT),('blank',' ',REJECT),('list',[],REJECT),('dict',{},REJECT)])
add('ads_type',[('none',None,OMIT),('SP','SP',['SPONSORED PRODUCTS']),('sp','sp',['SPONSORED PRODUCTS']),('SB','SB',['SPONSORED BRANDS']),('sb','sb',['SPONSORED BRANDS']),('SBV','SBV',['SPONSORED BRANDS VIDEO']),('sbv','sbv',['SPONSORED BRANDS VIDEO']),('SD','SD',['SPONSORED DISPLAY']),('sd','sd',['SPONSORED DISPLAY']),('mixed','Sp',['SPONSORED PRODUCTS']),('padded',' SP ',['SPONSORED PRODUCTS']),('full','SPONSORED PRODUCTS',['SPONSORED PRODUCTS']),('unknown','UNKNOWN',['UNKNOWN']),('list-short',['SP','sb'],['SPONSORED PRODUCTS','SPONSORED BRANDS']),('list-full',['SPONSORED PRODUCTS','SPONSORED DISPLAY'],['SPONSORED PRODUCTS','SPONSORED DISPLAY']),('duplicate',['SP','SP'],['SPONSORED PRODUCTS','SPONSORED PRODUCTS']),('list-trim',[' SP '],['SPONSORED PRODUCTS']),('empty-list',[],[]),('empty','',REJECT),('blank',' ',REJECT),('blank-item',[' '],REJECT),('none-item',[None],REJECT),('tuple',('SP','SB'),REJECT),('integer',1,REJECT),('true',True,REJECT),('dict',{},REJECT)])
for field in ('mids','sids'):
    add(field,[('none',None,OMIT),('scalar',1,[1]),('zero',0,[0]),('list',[1,2],[1,2]),('tuple',(1,2),[1,2]),('duplicate',[2,1,2],[2,1,2]),('true',True,REJECT),('false',False,REJECT),('bool-items',[True,False],REJECT),('empty',[],REJECT),('empty-tuple',(),REJECT),('negative',-1,REJECT),('negative-item',[-1],REJECT),('string','1',REJECT),('string-item',['1'],REJECT),('float',1.0,REJECT),('float-item',[1.0],REJECT),('none-item',[None],REJECT),('dict',{},REJECT),('set',{1},REJECT)])
for field in ('offset','length'):
    add(field,[('none',None,OMIT),('zero',0,0),('positive',20,20),('large',100000,100000),('negative',-1,REJECT),('string','2',2),('padded',' 2 ',2),('integral-string','2.0',2),('fraction-string','2.5',REJECT),('float',2.0,2),('fraction',2.5,REJECT),('true',True,REJECT),('false',False,REJECT),('negative-zero',-0.0,0),('infinity',float('inf'),REJECT),('nan',float('nan'),REJECT),('blank',' ',REJECT),('empty','',REJECT),('list',[],REJECT)])
add('search_field',[('none',None,OMIT),('campaign','campaign_name','ads_campaign'),('wire','ads_campaign','ads_campaign'),('invoice','invoice_id','invoice_id'),('msku','msku','msku'),('asin','asin','asin'),('unknown','UNKNOWN','UNKNOWN'),('case','Campaign_Name','Campaign_Name'),('padded',' campaign_name ','ads_campaign'),('empty','',REJECT),('blank',' ',REJECT),('integer',1,REJECT),('true',True,REJECT),('list',[],REJECT)])
add('search_value',[('none',None,OMIT),('string','ABC','ABC'),('trim',' ABC ','ABC'),('zero-string','0','0'),('unicode','测试','测试'),('empty','',REJECT),('blank',' ',REJECT),('zero',0,REJECT),('true',True,REJECT),('list',['ABC'],REJECT)])
class Captured(Exception):
    pass
class Spy:
    def __init__(self, response: _JSONValue=None) -> None:
        self.calls: list[tuple[tuple[object, ...], dict[str, object]]]=[]
        self.response: _JSONValue=response
    async def _request_with_sign(self,*args: object,**kwargs: object) -> _JSONValue:
        self.calls.append((args,kwargs))
        if self.response is None:
            raise Captured()
        return self.response
@pytest.fixture(autouse=True)
def deny_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def blocked(*a: object,**kw: object) -> NoReturn: raise AssertionError('NETWORK FORBIDDEN')
    for attr in ('create_connection','getaddrinfo'):
        monkeypatch.setattr(socket,attr,blocked)
    for attr in ('connect','connect_ex','sendto'):
        monkeypatch.setattr(socket.socket,attr,blocked)
def exact(actual: dict[str, str] | str,expected: dict[str, str] | str) -> None:
    assert type(actual) is type(expected)
    assert actual == expected
    if isinstance(expected,dict):
        for key in expected:
            exact(actual[key],expected[key])
    if isinstance(expected,list):
        for a,b in zip(actual,expected, strict=True):
            exact(a,b)
def check(inputs: dict[str, str],expected: dict[str, str]) -> None:
    spy=Spy()
    exact(param.AdsInvoices.model_validate(inputs).model_dump_params(),expected)
    with pytest.raises(Captured):
        asyncio.run(FinanceAPI.AdsInvoices(spy,**inputs))
    exact(spy.calls[0][1]['body'],expected)
    assert spy.calls == [(('POST',ROUTE),{'body':expected})]
    exact(json.loads(json.dumps(expected)),expected)
@pytest.mark.parametrize('field,value,expected',CASES)
def test_parameter_and_public_method(
    field: str,
    value: object,
    expected: int | list[bool | int | str] | str,
) -> None:
    inputs=BASE|{field:value}
    if expected == REJECT:
        with pytest.raises(ValidationError):
            param.AdsInvoices.model_validate(inputs)
        spy=Spy()
        with pytest.raises(errors.InvalidParametersError):
            asyncio.run(FinanceAPI.AdsInvoices(spy,**inputs))
        assert spy.calls == []
    else:
        body=WIRE.copy()
        if expected != OMIT:
            body[ALIASES.get(field,field)]=expected
        check(inputs,body)
@pytest.mark.parametrize('missing',[('start_date',),('end_date',),('start_date','end_date')])
def test_required_dates_missing(missing: tuple[str, ...]) -> None:
    inputs={k:v for k,v in BASE.items() if k not in missing}
    with pytest.raises(ValidationError):
        param.AdsInvoices.model_validate(inputs)
    spy=Spy()
    with pytest.raises(TypeError):
        asyncio.run(FinanceAPI.AdsInvoices(spy,**inputs))
    assert spy.calls == []
@pytest.mark.parametrize('start,end',[('2026-10-01','2026-10-01'),('2026-10-31','2026-10-01'),('2025-01-01','2026-10-31'),('2026-09-30','2026-10-01')])
def test_date_combinations_not_locally_restricted(start: str,end: str) -> None:
    check(dict(start_date=start,end_date=end),dict(invoice_start_time=start,invoice_end_time=end))
@pytest.mark.parametrize('field,value',[(None,None),('invoice_id',None),(None,'ABC'),('invoice_id','ABC'),('campaign_name','ABC')])
def test_search_pair_not_locally_required(field: str | None,value: str | None) -> None:
    body=WIRE.copy()
    if field is not None:
        body['search_type']='ads_campaign' if field=='campaign_name' else field
    if value is not None:
        body['search_value']=value
    check(BASE|dict(search_field=field,search_value=value),body)
def test_all_nine_parameters() -> None:
    check(BASE|dict(ads_type='SP',mids=1,sids=[2,3],search_field='campaign_name',search_value=' ABC ',offset=0,length=20),WIRE|dict(ads_type=['SPONSORED PRODUCTS'],mids=[1],sids=[2,3],search_type='ads_campaign',search_value='ABC',offset=0,length=20))
def test_optional_none_omission() -> None:
    check(BASE|dict.fromkeys(('ads_type','mids','sids','search_field','search_value','offset','length')),WIRE)
def test_alias_and_name_priority() -> None:
    p=param.AdsInvoices.model_validate(WIRE|dict(search_type='invoice_id',start_date='2020-01-01',search_field='asin'))
    exact(p.model_dump_params(),WIRE|{'search_type':'invoice_id'})
def test_mids_override_preserves_inherited_validation() -> None:
    assert param.FinanceShare.model_fields['mids'].alias=='countryCodes'
    assert param.AdsInvoices.model_fields['mids'].alias is None
    exact(param.AdsInvoices.model_validate(BASE|dict(mids=1,countryCodes=[2])).model_dump_params(),WIRE|dict(mids=[1]))
    exact(param.AdsInvoices.model_validate(BASE|dict(countryCodes=[2])).model_dump_params(),WIRE)
def test_unknown_model_keys_ignored_but_public_rejects() -> None:
    exact(param.AdsInvoices.model_validate(BASE|dict(unknown='X')).model_dump_params(),WIRE)
    spy=Spy()
    with pytest.raises(TypeError):
        asyncio.run(FinanceAPI.AdsInvoices(spy,**BASE,unknown='X'))
    assert spy.calls==[]
def test_public_signature_and_wire_aliases() -> None:
    assert set(inspect.signature(FinanceAPI.AdsInvoices).parameters)-{'self'}==set(param.AdsInvoices.model_fields)
    spy=Spy()
    with pytest.raises(TypeError):
        asyncio.run(FinanceAPI.AdsInvoices(spy,**WIRE))
    assert spy.calls==[]
def test_synthetic_response_uses_real_schema() -> None:
    spy=Spy({'code':0,'message':'success','data':[],'total':0,'response_time':'2026-11-09 00:00:00'})
    result=asyncio.run(FinanceAPI.AdsInvoices(spy,**BASE))
    assert type(result) is schema.AdsInvoices
    assert result.data==[] and result.total_count==0
    assert spy.calls==[(('POST',ROUTE),{'body':WIRE})]


# Every case combination applies equally to scalar and list inputs.

SHORT_NAMES = {
    "SP": "SPONSORED PRODUCTS", "SB": "SPONSORED BRANDS",
    "SBV": "SPONSORED BRANDS VIDEO", "SD": "SPONSORED DISPLAY",
}
NORMALIZATION_CASES = []
for short, full in SHORT_NAMES.items():
    for letters in product(*[(c.lower(), c.upper()) for c in short]):
        value = "".join(letters)
        for padding in ("", " ", "\t\n\u3000"):
            for as_list in (False, True):
                padded = padding + value + padding
                NORMALIZATION_CASES.append((([padded] if as_list else padded), [full]))

@pytest.mark.parametrize("value,expected", NORMALIZATION_CASES)
def test_all_short_code_cases_whitespace_and_scalar_list_parity(
    value: list[str] | str,
    expected: list[str],
) -> None:
    check(BASE | {"ads_type": value}, WIRE | {"ads_type": expected})

@pytest.mark.parametrize("value,expected", [
    ([" SP ", "sB", "\tSbV\n", "sD"], list(SHORT_NAMES.values())),
    ([" Sp ", "SP", "sp"], ["SPONSORED PRODUCTS"] * 3),
    ([" SPONSORED PRODUCTS ", " future-Type ", " sponsored brands "],
     ["SPONSORED PRODUCTS", "future-Type", "sponsored brands"]),
    (" future-Type ", ["future-Type"]),
    ([], []),
])
def test_ads_lists_preserve_order_duplicates_unknown_values_and_input(
    value: list[str] | str,
    expected: list[str],
) -> None:
    saved = deepcopy(value)
    check(BASE | {"ads_type": value}, WIRE | {"ads_type": expected})
    assert value == saved

@pytest.mark.parametrize("field,wire", [
    ("invoice_id", "invoice_id"), ("msku", "msku"), ("asin", "asin"),
    ("campaign_name", "ads_campaign"), ("ads_campaign", "ads_campaign"),
    ("Future_Field", "Future_Field"), ("Campaign_Name", "Campaign_Name"),
])
def test_search_whitespace_mapping_and_unknown_case_preservation(field: str, wire: str) -> None:
    check(BASE | {"search_field": " \t" + field + "\n\u3000", "search_value": " \tABC\n\u3000"},
          WIRE | {"search_type": wire, "search_value": "ABC"})

@pytest.mark.parametrize("inputs,expected", [
    ({"search_field": " campaign_name "}, {"search_type": "ads_campaign"}),
    ({"search_value": " ABC "}, {"search_value": "ABC"}),
])
def test_single_sided_search_remains_allowed(inputs: dict[str, str], expected: dict[str, str]) -> None:
    check(BASE | inputs, WIRE | expected)

def test_campaign_endpoint_uses_its_separately_approved_mapping() -> None:
    # AdsCampaignInvoices normalization was separately approved on 2026-11-11.
    sibling = param.AdsCampaignInvoices.model_validate({
        "sid": 1, "invoice_id": "EXAMPLE", "ads_type": ["Sp"],
        "search_field": " campaign_name ",
    }).model_dump_params()
    assert sibling["ads_type"] == ["SPONSORED PRODUCTS"]
    assert sibling["search_type"] == "ads_campaign"

def test_public_list_type_hint_and_parameter_metadata() -> None:
    assert get_type_hints(FinanceAPI.AdsInvoices)["ads_type"] == str | list[str] | None
    for _name, field in param.AdsInvoices.model_fields.items():
        assert field.description and "\n" not in field.description and "\\n" not in field.description
        assert isinstance(field.examples, list) and len(field.examples) == 1
    for name in ("mids", "sids"):
        assert param.AdsInvoices.model_fields[name].examples == param.FinanceShare.model_fields[name].examples
    values = {name: field.examples[0] for name, field in param.AdsInvoices.model_fields.items()}
    param.AdsInvoices.model_validate(values)

def test_parameter_source_obeys_project_field_format() -> None:
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    from support.source_checks import model_source_issues
    assert model_source_issues((root / "src/lingxingapi/finance/param.py").read_text(), {"AdsInvoices"}) == []

def test_method_docs_and_approved_real_example_fit_current_schema() -> None:
    from documentation_contract import documentation_example, validate_public_example
    call, shown = documentation_example(FinanceAPI.AdsInvoices)
    validate_public_example(shown, schema.AdsInvoices)
    doc = inspect.getdoc(FinanceAPI.AdsInvoices)
    assert "https://apidoc.lingxing.com/new/api-docs/Finance/InvoiceList/" in doc
    for text in ("取交集", "整页", "不保证精确逐行偏移", "服务端默认20", "单边条件可能不产生筛选", "发票开具", "不转换时区"):
        assert text in doc
    assert "floor(" not in doc
    assert "ads_cost_amt" not in shown["data"][0]
    assert shown["data"][0]["cost_amt"] == 520.1
    assert shown["response_count"] == 200 and shown["total_count"] == 1523
    assert shown["data"][-1] is Ellipsis


def test_sbv_documentation_preserves_filter_and_scoped_video_caveat() -> None:
    description = param.AdsInvoices.model_fields["ads_type"].description
    doc = inspect.getdoc(FinanceAPI.AdsInvoices)
    assert "SBV可能无匹配结果" in description
    assert "也可能出现在SB结果中" in description
    assert "关联创意的VIDEO类型" in description
    assert "不能仅依赖SBV" in description
    assert "SBV筛选不保证覆盖视频广告相关发票" in doc
    assert "按campaign_id关联发票活动与广告创意" in doc
    assert "核对创意类型VIDEO" in doc
    assert "不表示所有视频发票均归SB" in doc
    assert "不保证SB覆盖全部视频发票" in doc
    check(BASE | {"ads_type": " sBv "}, WIRE | {"ads_type": ["SPONSORED BRANDS VIDEO"]})
    check(BASE | {"ads_type": ["SBV", " sb "]}, WIRE | {"ads_type": ["SPONSORED BRANDS VIDEO", "SPONSORED BRANDS"]})
