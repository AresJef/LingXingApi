"""AdsCampaignInvoices approved parameter regressions. Synthetic inputs; no network."""
from __future__ import annotations
from collections.abc import Iterable
from lingxingapi.base.api import _JSONValue
from typing import NoReturn
import asyncio
import inspect
import socket
from copy import deepcopy
from itertools import product
import pytest
from pydantic import ValidationError
from lingxingapi.finance import param, schema
from lingxingapi.finance.api import FinanceAPI
from lingxingapi import errors
BASE={'sid':1,'invoice_id':'SYNTHETIC'}
ROUTE='/bd/profit/report/open/report/ads/invoice/campaign/list'
REJECT=object()
OMIT=object()
CASES=[]
def add(field: str,rows: Iterable[dict[str, object]]) -> None:
    for label,value,expected in rows:
        CASES.append(pytest.param(field,value,expected,id=field+'-'+label))
for field in ('sid','offset','length'):
    add(field,[('none',None,REJECT if field=='sid' else OMIT),('zero',0,0),('positive',20,20),('large',100000,100000),('negative',-1,REJECT),('string','2',2),('padded',' 2 ',2),('integral-string','2.0',2),('fraction-string','2.5',REJECT),('float',2.0,2),('fraction',2.5,REJECT),('true',True,REJECT),('false',False,REJECT),('negative-zero',-0.0,0),('inf',float('inf'),REJECT),('nan',float('nan'),REJECT),('blank',' ',REJECT),('empty','',REJECT),('list',[],REJECT),('tuple',(1,),REJECT),('dict',{},REJECT)])
for field in ('invoice_id','search_value','search_field'):
    add(field,[('none',None,REJECT if field=='invoice_id' else OMIT),('text','ABC','ABC'),('trim',' \tABC\n\u3000','ABC'),('zero-string','0','0'),('unicode','测试','测试'),('empty','',REJECT),('blank',' ',REJECT),('zero',0,REJECT),('true',True,REJECT),('float',1.0,REJECT),('list',['ABC'],'ABC' if field=='invoice_id' else REJECT),('tuple',('ABC',),REJECT),('dict',{},REJECT),('bytes',b'ABC','ABC')])
add('invoice_id',[('comma','ONE,TWO','ONE,TWO'),('inner-whitespace',' ONE, TWO ','ONE, TWO'),('101-items',','.join(['SYNTHETIC']*101),','.join(['SYNTHETIC']*101)),('comma-only',',',',')])
add('search_field',[('campaign','campaign_name','ads_campaign'),('padded-campaign',' campaign_name ','ads_campaign'),('wire','ads_campaign','ads_campaign'),('item','item','item'),('msku','msku','msku'),('case','Campaign_Name','Campaign_Name')])
SHORT={'SP':'SPONSORED PRODUCTS','SB':'SPONSORED BRANDS','SBV':'SPONSORED BRANDS VIDEO','SD':'SPONSORED DISPLAY'}
for short,full in SHORT.items():
    for chars in product(*[(c.lower(),c.upper()) for c in short]):
        value=''.join(chars)
        for pad in ('',' \t'):
            for list_input in (False,True):
                v=pad+value+pad
                expected=full
                add('ads_type',[(repr(v)+str(list_input),[v] if list_input else v,[expected])])
add('ads_type',[('none',None,OMIT),('full','SPONSORED PRODUCTS',['SPONSORED PRODUCTS']),('unknown','UNKNOWN',['UNKNOWN']),('mixed-list',['SP','sb'],['SPONSORED PRODUCTS','SPONSORED BRANDS']),('full-list',list(SHORT.values()),list(SHORT.values())),('duplicate',['SP','SP'],['SPONSORED PRODUCTS','SPONSORED PRODUCTS']),('empty-list',[],[]),('empty','',REJECT),('blank',' ',REJECT),('none-item',[None],REJECT),('empty-item',[''],REJECT),('blank-item',[' '],REJECT),('nested-list',[['SP']],REJECT),('tuple',('SP','SB'),REJECT),('empty-tuple',(),REJECT),('set',{'SP'},REJECT),('int',1,REJECT),('bool',True,REJECT),('dict',{},REJECT),('bytes',b'SP',['SP'])])
class Captured(Exception):
    pass
class Spy:
    def __init__(self,response: _JSONValue=None) -> None:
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
    for name in ('create_connection','getaddrinfo'):
        monkeypatch.setattr(socket,name,blocked)
    for name in ('connect','connect_ex','sendto'):
        monkeypatch.setattr(socket.socket,name,blocked)
def exact(a: dict[str, object] | int | list[str] | str,b: dict[str, object] | int | list[str] | str) -> None:
    assert type(a) is type(b)
    assert a==b
    if isinstance(b,dict):
        for k in b:
            exact(a[k],b[k])
    if isinstance(b,list):
        for x,y in zip(a,b, strict=True):
            exact(x,y)
def check(inputs: dict[str, bytes | int | str],body: dict[str, object]) -> None:
    original=deepcopy(inputs)
    exact(param.AdsCampaignInvoices.model_validate(inputs).model_dump_params(),body)
    spy=Spy()
    with pytest.raises(Captured):
        asyncio.run(FinanceAPI.AdsCampaignInvoices(spy,**inputs))
    assert spy.calls==[(('POST',ROUTE),{'body':body})]
    exact(spy.calls[0][1]['body'],body)
    assert inputs==original
@pytest.mark.parametrize('field,value,expected',CASES)
def test_param_and_transport(field: str,value: object,expected: object) -> None:
    inputs=BASE|{field:value}
    if expected is REJECT:
        with pytest.raises(ValidationError):
            param.AdsCampaignInvoices.model_validate(inputs)
        spy=Spy()
        with pytest.raises(errors.InvalidParametersError):
            asyncio.run(FinanceAPI.AdsCampaignInvoices(spy,**inputs))
        assert spy.calls==[]
    else:
        body=BASE.copy()
        if expected is not OMIT:
            body['search_type' if field=='search_field' else field]=expected
        check(inputs,body)
@pytest.mark.parametrize('missing',[('sid',),('invoice_id',),('sid','invoice_id')])
def test_missing_required(missing: tuple[str, ...]) -> None:
    inputs={k:v for k,v in BASE.items() if k not in missing}
    with pytest.raises(ValidationError):
        param.AdsCampaignInvoices.model_validate(inputs)
    spy=Spy()
    with pytest.raises(TypeError):
        asyncio.run(FinanceAPI.AdsCampaignInvoices(spy,**inputs))
    assert spy.calls==[]
@pytest.mark.parametrize('field,value',[(None,None),('campaign_name',None),(None,'ABC'),('campaign_name','ABC'),('item','ABC'),('msku','ABC')])
def test_independent_search_pair(field: str | None,value: str | None) -> None:
    body=BASE.copy()
    if field is not None:
        body['search_type']='ads_campaign' if field=='campaign_name' else field
    if value is not None:
        body['search_value']=value
    check(BASE|dict(search_field=field,search_value=value),body)
def test_all_seven() -> None:
    check(dict(sid='2',invoice_id=' ONE,TWO ',ads_type='SP',search_field='campaign_name',search_value=' ABC ',offset=0,length=20),dict(sid=2,invoice_id='ONE,TWO',ads_type=['SPONSORED PRODUCTS'],search_type='ads_campaign',search_value='ABC',offset=0,length=20))
def test_none_omission() -> None:
    check(BASE|dict.fromkeys(('ads_type','search_field','search_value','offset','length')),BASE)
def test_alias_priority() -> None:
    exact(param.AdsCampaignInvoices.model_validate(BASE|dict(search_type='item',search_field='campaign_name')).model_dump_params(),BASE|dict(search_type='item'))
    exact(param.AdsCampaignInvoices.model_validate(BASE|dict(search_type=None,search_field='campaign_name')).model_dump_params(),BASE)
def test_alias_direct() -> None:
    exact(param.AdsCampaignInvoices.model_validate(BASE|dict(search_type='campaign_name')).model_dump_params(),BASE|dict(search_type='ads_campaign'))
@pytest.mark.parametrize('extra',[{'unknown':'X'},{'search_type':'item'}])
def test_public_rejects_alias_or_extra(extra: dict[str, str]) -> None:
    spy=Spy()
    with pytest.raises(TypeError):
        asyncio.run(FinanceAPI.AdsCampaignInvoices(spy,**BASE,**extra))
    assert spy.calls==[]
def test_model_extra_ignored() -> None:
    exact(param.AdsCampaignInvoices.model_validate(BASE|{'unknown':'X'}).model_dump_params(),BASE)
def test_signature() -> None:
    assert set(inspect.signature(FinanceAPI.AdsCampaignInvoices).parameters)-{'self'}==set(param.AdsCampaignInvoices.model_fields)
def test_response_real_schema_synthetic_empty() -> None:
    spy=Spy({'code':0,'message':None,'data':[],'total':0,'response_time':'2026-11-11 00:00:00'})
    result=asyncio.run(FinanceAPI.AdsCampaignInvoices(spy,**BASE))
    assert type(result) is schema.AdsCampaignInvoices
    assert result.data==[] and result.total_count==0
    assert spy.calls==[(('POST',ROUTE),{'body':BASE})]

@pytest.mark.parametrize('value,expected',[
    ('ONE,TWO','ONE,TWO'),(' ONE, TWO ','ONE, TWO'),
    ('ONE,ONE','ONE,ONE'),('ONE,,TWO','ONE,,TWO'),
    (',ONE,',',ONE,'),('ONE, ,TWO','ONE, ,TWO'),
    ('ONE，TWO','ONE，TWO'),('ONE;TWO','ONE;TWO'),
    (','.join('SYNTHETIC'+str(i) for i in range(100)),','.join('SYNTHETIC'+str(i) for i in range(100))),
    (','.join('SYNTHETIC'+str(i) for i in range(101)),','.join('SYNTHETIC'+str(i) for i in range(101))),
])
def test_invoice_csv_not_locally_parsed_or_capped(value: str,expected: str) -> None:
    check(BASE|{'invoice_id':value},BASE|{'invoice_id':expected})


# Approval covers Python strings; existing non-string coercion stays downstream.
NORMALIZATION_CASES = []
for short, full in SHORT.items():
    for chars in product(*[(c.lower(), c.upper()) for c in short]):
        for padding in ("", " ", "\t\n\u3000"):
            value = padding + "".join(chars) + padding
            for as_list in (False, True):
                NORMALIZATION_CASES.append(([value] if as_list else value, [full]))

@pytest.mark.parametrize("value,expected", NORMALIZATION_CASES)
def test_all_short_code_case_whitespace_scalar_list_combinations(
    value: list[str] | str,
    expected: list[str],
) -> None:
    check(BASE | {"ads_type": value}, BASE | {"ads_type": expected})

@pytest.mark.parametrize("value,expected", [
    ([" SP ", "sB", "\tSbV\n", "sD"], list(SHORT.values())),
    ([" Sp ", "SP", "sp"], ["SPONSORED PRODUCTS"] * 3),
    ([" SPONSORED PRODUCTS ", " future-Type ", " sponsored brands "],
     ["SPONSORED PRODUCTS", "future-Type", "sponsored brands"]),
    (" future-Type ", ["future-Type"]),
    (" SP,SB ", ["SP,SB"]),
    ([], []),
    (b" SP ", ["SP"]),
    ([b" Sp ", "sB"], ["Sp", "SPONSORED BRANDS"]),
])
def test_list_order_duplicates_unknown_csv_bytes_and_input_preserved(
    value: bytes | list[bytes | str] | str,
    expected: list[str],
) -> None:
    check(BASE | {"ads_type": value}, BASE | {"ads_type": expected})

@pytest.mark.parametrize("field,expected", [
    ("campaign_name", "ads_campaign"), ("ads_campaign", "ads_campaign"),
    ("item", "item"), ("msku", "msku"), ("asin", "asin"),
    ("Campaign_Name", "Campaign_Name"), ("Future_Field", "Future_Field"),
])
def test_search_strip_exact_mapping_and_case_preservation(field: str, expected: str) -> None:
    check(BASE | {"search_field": " \t" + field + "\n\u3000", "search_value": " \tABC\n\u3000"},
          BASE | {"search_type": expected, "search_value": "ABC"})

@pytest.mark.parametrize("inputs,expected", [
    ({"search_field": " campaign_name "}, {"search_type": "ads_campaign"}),
    ({"search_value": " ABC "}, {"search_value": "ABC"}),
    ({"search_field": b" campaign_name "}, {"search_type": "campaign_name"}),
    ({"search_field": " item ", "search_value": " X ", "ads_type": [" sB "]},
     {"search_type": "item", "search_value": "X", "ads_type": ["SPONSORED BRANDS"]}),
])
def test_pairing_is_not_enforced_and_byte_coercion_unchanged(
    inputs: dict[str, bytes | list[str] | str],
    expected: dict[str, list[str] | str],
) -> None:
    check(BASE | inputs, BASE | expected)

@pytest.mark.parametrize("key", ["search_field", "search_type"])
def test_search_model_alias_uses_approved_mapping(key: str) -> None:
    exact(param.AdsCampaignInvoices.model_validate(BASE | {key: " campaign_name "}).model_dump_params(),
          BASE | {"search_type": "ads_campaign"})

def test_public_annotations_model_rebuild_and_field_defaults() -> None:
    from typing import get_type_hints
    hints = get_type_hints(FinanceAPI.AdsCampaignInvoices)
    assert hints["ads_type"] == str | list[str] | None
    assert hints["sid"] is int and hints["invoice_id"] == str | list[str]
    assert hints["return"] is schema.AdsCampaignInvoices
    assert isinstance(FinanceAPI.AdsCampaignInvoices.__annotations__["ads_type"], str)
    param.AdsCampaignInvoices.model_rebuild(force=True)
    assert list(param.AdsCampaignInvoices.model_fields) == ["offset", "length", "sid", "invoice_id", "ads_type", "search_field", "search_value"]
    for name, f in param.AdsCampaignInvoices.model_fields.items():
        assert f.is_required() == (name in {"sid", "invoice_id"})
        if not f.is_required():
            assert f.default is None
    check(BASE, BASE)

def test_only_approved_field_metadata_migrated_and_valid() -> None:
    names = {"sid", "invoice_id", "ads_type", "search_field", "search_value", "offset", "length"}
    for name in names:
        f = param.AdsCampaignInvoices.model_fields[name]
        assert f.description and "\n" not in f.description and "\\n" not in f.description
        assert isinstance(f.examples, list) and len(f.examples) == 1
    # Full API completion now includes sid metadata without changing validation.
    values = BASE | {name: param.AdsCampaignInvoices.model_fields[name].examples[0] for name in names}
    param.AdsCampaignInvoices.model_validate(values)

def test_approved_field_format_and_method_documentation() -> None:
    from pathlib import Path
    from support.source_checks import model_source_issues, docstring_issues
    source = (Path(__file__).resolve().parents[1] / "src/lingxingapi/finance/param.py").read_text()
    assert model_source_issues(source, {"AdsCampaignInvoices"}) == []
    method = FinanceAPI.AdsCampaignInvoices
    assert docstring_issues(inspect.getdoc(method), parameters=tuple(inspect.signature(method).parameters)[1:],
                            return_model="finance.schema.AdsCampaignInvoices") == []

def test_source_backed_public_output_example_and_parameter_text() -> None:
    from documentation_contract import documentation_example, validate_public_example
    call, shown = documentation_example(FinanceAPI.AdsCampaignInvoices)
    validate_public_example(shown, schema.AdsCampaignInvoices)
    assert shown["response_count"] == 1 and shown["total_count"] == 1
    assert shown["data"][0]["campaign_id"] == schema.AdsCampaignInvoice.model_fields["campaign_id"].examples[0]
    assert len(shown["data"]) == 1 and shown["data"][-1] is not Ellipsis
    doc = inspect.getdoc(FinanceAPI.AdsCampaignInvoices)
    for text in ("单独提供任一参数时可能不筛选", "整页", "不保证精确逐行偏移", "服务端默认 20", "传入 0 返回空页", "字段名称区分大小写", "不拆分字符串中的逗号"):
        assert text in doc
    assert "invoice_id (str | list[str]): 广告发票完整编号 (AdsInvoice.invoice_id)，必填且不接受 None" in doc
    assert "sid (int): 领星店铺ID (Seller.sid)" in doc
    assert "floor(" not in doc


@pytest.mark.parametrize("value,wire", [
    (["INV_A"], "INV_A"), (["INV_A", "INV_B"], "INV_A,INV_B"),
    ([" INV_A ", "\tINV_B\n"], "INV_A,INV_B"),
    (["INV_B", "INV_A", "INV_B"], "INV_B,INV_A,INV_B"),
    (["INV_A,INV_B", "INV_C"], "INV_A,INV_B,INV_C"),
    (["0", "测试"], "0,测试"),
    (["INV_A"] * 100, ",".join(["INV_A"] * 100)),
    (["INV_A"] * 101, ",".join(["INV_A"] * 101)),
])
def test_invoice_list_and_csv_have_identical_wire(value: list[str], wire: str) -> None:
    check(BASE | {"invoice_id": value}, BASE | {"invoice_id": wire})
    check(BASE | {"invoice_id": wire}, BASE | {"invoice_id": wire})

@pytest.mark.parametrize("value", [None, [], [""], [" "], ["INV_A", ""],
    ["INV_A", " \t\u3000"], [None], [1], [True], [1.0], [b"INV_A"],
    [["INV_A"]], [{}], ["INV_A", None]])
def test_invoice_new_list_boundary_and_required_none_rejected_before_request(value: object) -> None:
    with pytest.raises(ValidationError):
        param.AdsCampaignInvoices.model_validate(BASE | {"invoice_id": value})
    spy = Spy()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(FinanceAPI.AdsCampaignInvoices(spy, **(BASE | {"invoice_id": value})))
    assert spy.calls == []

@pytest.mark.parametrize("value", ["INV_A,", ",INV_A", "INV_A,,INV_B", "INV_A, ,INV_B", ",", "INV_A，INV_B"])
def test_existing_csv_is_not_reparsed_or_given_list_element_constraints(value: str) -> None:
    check(BASE | {"invoice_id": " " + value + " "}, BASE | {"invoice_id": value})

def test_all_parameters_with_invoice_list_share_exact_normalized_wire() -> None:
    check(dict(sid="2", invoice_id=[" INV_A ", "INV_B"], ads_type=[" sP ", "Sb"],
               search_field=" campaign_name ", search_value=" ABC ", offset=3, length=2),
          dict(sid=2, invoice_id="INV_A,INV_B", ads_type=["SPONSORED PRODUCTS", "SPONSORED BRANDS"],
               search_type="ads_campaign", search_value="ABC", offset=3, length=2))


def test_approved_usage_boundaries_do_not_expand_literal_or_change_requests() -> None:
    from typing import get_args
    from lingxingapi.finance.api import ADS_CAMPAIGN_INVOICE_SEARCH_FIELD

    assert get_args(ADS_CAMPAIGN_INVOICE_SEARCH_FIELD) == ("item", "campaign_name")
    for field in ("item", "msku"):
        check(BASE | {"search_field": field, "search_value": "missing"},
              BASE | {"search_type": field, "search_value": "missing"})
    doc = inspect.getdoc(FinanceAPI.AdsCampaignInvoices)
    for phrase in ("批量查询受sid限定", "按店铺分别请求", "同一组发票和筛选条件统一分页",
                   "invoice_id区分所属发票", "未应用商品筛选", "items不一定包含搜索值",
                   "items顺序可能不同", "SBV筛选结果可能为空", "事件单位尚不明确", "单价口径尚不明确"):
        assert phrase in doc
    assert "SBV筛选结果可能为空" in param.AdsCampaignInvoices.model_fields["ads_type"].description
    assert "未应用商品筛选" in param.AdsCampaignInvoices.model_fields["search_value"].description
