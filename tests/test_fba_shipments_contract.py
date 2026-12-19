"""Synthetic complete-wire coverage and exact zid exception boundaries."""
from __future__ import annotations
from copy import deepcopy
import pytest
from lingxingapi.fba import schema
from fba_shipments_contract import IGNORED_WIRE_PATHS, validate_shipments_response
from response_contract import ContractError, validate_response
from shipments_helpers import synthetic_response


def response() -> dict[str, object]:
    raw = synthetic_response()
    raw['error_details'] = []
    for row in raw['data']['list']:
        row.pop('zid')
        row['item_list'][0]['zid'] = 50000001
    return raw


def test_full_rows_wrapping_aliases_counts_and_input_remain_complete() -> None:
    raw = response()
    before = deepcopy(raw)
    parsed = validate_shipments_response(raw)
    assert raw == before
    assert parsed.response_count == 2 and parsed.total_count == 3
    assert len(parsed.data) == 2
    assert IGNORED_WIRE_PATHS == (("data", "list", "*", "item_list", "*", "zid"),)
    for wire, row in zip(raw['data']['list'], parsed.data, strict=True):
        assert row.sid == wire['sid']
        assert row.items[0].lsku == wire['item_list'][0]['sku']
        assert not {'zid','parent_id'} & row.items[0].model_dump().keys()


@pytest.mark.parametrize('where',[(),('data',),('data','list',1),('data','list',1,'ship_from_address'),('data','list',1,'item_list',0)])
def test_unknown_fields_anywhere_even_later_records_fail(where: tuple[int | str, ...]) -> None:
    raw = response()
    node = raw
    for part in where:
        node=node[part]
    node['unapproved'] = 'synthetic-private-value'
    with pytest.raises(ContractError) as e:
        validate_shipments_response(raw)
    assert 'synthetic-private-value' not in str(e.value)


@pytest.mark.parametrize('where',[(),('data',),('data','list',0),('data','list',0,'ship_to_address')])
def test_zid_exception_does_not_expand_to_other_locations(where: tuple[int | str, ...]) -> None:
    raw=response()
    node=raw
    for part in where:
        node=node[part]
    node['zid']=50000001
    with pytest.raises(ContractError):
        validate_shipments_response(raw)


@pytest.mark.parametrize('field',['is_awd','remark','asin','sid','gmt_create','sku','quantity_shipped','country_code','tracking_number'])
def test_missing_required_fields_remain_failures(field: str) -> None:
    raw=response()
    row=raw['data']['list'][1]
    node=(row['item_list'][0] if field in {'asin','sku','quantity_shipped'} else row['ship_from_address'] if field=='country_code' else row['tracking_number_list'][0] if field=='tracking_number' else row)
    del node[field]
    with pytest.raises(ContractError):
        validate_shipments_response(raw)


def test_address_existing_default_and_empty_nested_lists_are_precise() -> None:
    raw=response()
    row=raw['data']['list'][0]
    del row['ship_from_address']['doorplate']
    del row['ship_to_address']['phone']
    row['tracking_number_list']=[]
    row['item_list'][0]['shipment_plan_list']=[]
    parsed=validate_shipments_response(raw)
    assert parsed.data[0].ship_from_address.door_plate == parsed.data[0].ship_to_address.phone == ''


@pytest.mark.parametrize('field',['is_awd','remark','asin'])
def test_explicit_synthetic_null_is_valid_and_does_not_create_missing_defaults(field: str) -> None:
    raw=response()
    row=raw['data']['list'][0]
    node=row['item_list'][0] if field=='asin' else row
    node[field]=None
    parsed=validate_shipments_response(raw)
    public_name = "note" if field == "remark" else field
    actual = getattr(parsed.data[0].items[0] if field == "asin" else parsed.data[0], public_name)
    assert actual == (0 if field=='is_awd' else '')
    assert type(actual) is (int if field=='is_awd' else str)


def test_root_empty_is_a_separate_explicit_scenario_and_generic_checker_stays_strict() -> None:
    raw=response()
    raw['data']['list']=[]
    raw['total']=0
    with pytest.raises(ContractError):
        validate_shipments_response(raw)
    assert validate_shipments_response(raw,scenario='empty_expected').response_count==0
    with pytest.raises(ContractError):
        validate_response(response(),schema.Shipments)


@pytest.mark.parametrize('key,value',[('code',1),('total',True),('total',-1),('error_details',[{'unknown':'private'}])])
def test_business_error_or_invalid_envelope_cannot_pass(
    key: str,
    value: bool | int | list[dict[str, str]],
) -> None:
    raw=response()
    raw[key]=value
    with pytest.raises(ContractError):
        validate_shipments_response(raw)
