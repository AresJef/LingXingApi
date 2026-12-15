"""Synthetic Products contract boundaries; no private identities or network."""

from __future__ import annotations

from collections.abc import Iterator
from copy import deepcopy
from typing import get_origin, get_args
import pytest
from pydantic import BaseModel
from lingxingapi.product import schema
from products_contract import MAPS, OPTIONAL, ContractError, validate_products_response, validate_products_output

def synthetic(annotation: object) -> object:
    if get_origin(annotation) is list:
        return [synthetic(get_args(annotation)[0])]
    if isinstance(annotation,type) and issubclass(annotation,BaseModel):
        return {wire: synthetic(annotation.model_fields[name].annotation)
                for wire,name in MAPS[annotation.__name__].items()}
    return next(value for kind,value in ((str,"SYNTHETIC"),(bool,False),(int,1),(float,1.25)) if issubclass(annotation,kind))

def complete() -> dict[str, object]:
    return {"code":0,"message":"success","error_details":[],"request_id":"synthetic",
            "response_time":"2026-11-20 00:00:00","total":2,
            "data":[synthetic(schema.Product),synthetic(schema.Product)]}

def test_full_nested_and_output_roundtrip() -> None:
    raw=complete()
    raw["data"][0]["br_invoice_list"]=[{"unmodeled_branch":"synthetic"}]
    raw["data"][0]["supplier_quote"][0]["quote_cg_delivery"]=99
    before=deepcopy(raw)
    result=validate_products_response(raw)
    assert raw==before and result.response_count==result.total_count==2
    validate_products_output(result.model_dump())

def objects(value: object,annotation: object) -> Iterator[tuple[dict[str, object], type[BaseModel]]]:
    if get_origin(annotation) is list:
        yield from objects(value[0],get_args(annotation)[0])
    elif isinstance(annotation,type) and issubclass(annotation,BaseModel):
        yield value,annotation
        for wire,name in MAPS[annotation.__name__].items():
            yield from objects(value[wire],annotation.model_fields[name].annotation)

CASES=[(i,key) for i,(obj,model) in enumerate(objects(complete()["data"],list[schema.Product]))
       for key in obj if key not in OPTIONAL.get(model.__name__,set())]

@pytest.mark.parametrize("index,key",CASES)
def test_every_recursive_required_key(index: int,key: str) -> None:
    raw=complete()
    obj,_=list(objects(raw["data"],list[schema.Product]))[index]
    del obj[key]
    with pytest.raises(ContractError):
        validate_products_response(raw)

@pytest.mark.parametrize("index",range(len(list(objects(complete()["data"],list[schema.Product])))))
def test_unknown_keys_at_every_nested_model(index: int) -> None:
    raw=complete()
    obj,_=list(objects(raw["data"],list[schema.Product]))[index]
    obj["unapproved"]=None
    with pytest.raises(ContractError):
        validate_products_response(raw)

def test_attachments_missing_default_empty_not_null() -> None:
    raw=complete()
    for key in ("system_qc_template","custom_qc_template"):
        del raw["data"][0]["new_qc_standard"][key]["qc_attachment"]
    parsed=validate_products_response(raw)
    assert parsed.data[0].qc_standard.system_template.attachments==[]
    assert "qc_attachment" not in raw["data"][0]["new_qc_standard"]["system_qc_template"]
    raw["data"][0]["new_qc_standard"]["system_qc_template"]["qc_attachment"]=None
    with pytest.raises(ContractError):
        validate_products_response(raw)

def test_native_numeric_and_empty_id_conversions() -> None:
    raw=complete()
    row=raw["data"][0]
    row["id"]="123"
    row["cg_price"]="12.50"
    row["aux_relation_list"][0].update(aux_qty="2",sku_qty=1.0)
    qc=row["new_qc_standard"]
    qc["pqt_id"]=None
    template=qc["system_qc_template"]
    template["pqt_id"]=""
    template["qc_image"][0]["file_id"]="45"
    template["template_item"][0].update(pqti_id="",sort=None)
    result=validate_products_response(raw).data[0]
    assert type(result.lsku_id) is int and result.lsku_id==123
    assert type(result.purchase_price) is float and result.purchase_price==12.5
    assert result.auxiliary_materials[0].aux_ratio_qty==2
    assert result.qc_standard.system_template.template_id==0
    assert result.qc_standard.system_template.images[0].file_id==45
    assert result.qc_standard.system_template.items[0].item_id==0

def test_fractional_quantity_and_bad_file_id_rejected() -> None:
    for key,value in (("aux_qty",1.5),("sku_qty","bad")):
        raw=complete()
        raw["data"][0]["aux_relation_list"][0][key]=value
        with pytest.raises(ContractError):
            validate_products_response(raw)
    raw=complete()
    raw["data"][0]["new_qc_standard"]["system_qc_template"]["qc_image"][0]["file_id"]="bad"
    with pytest.raises(ContractError):
        validate_products_response(raw)

def test_ignores_not_allowed_elsewhere_and_output_strict() -> None:
    raw=complete()
    raw["data"][0]["new_qc_standard"]["br_invoice_list"]=[]
    with pytest.raises(ContractError):
        validate_products_response(raw)
    output=validate_products_response(complete()).model_dump()
    output["data"][0]["lsku_id"]="1"
    with pytest.raises(ContractError):
        validate_products_output(output)

def test_nonzero_code_and_missing_outer_rejected() -> None:
    raw=complete()
    raw["code"]=1
    with pytest.raises(ContractError):
        validate_products_response(raw)
    raw=complete()
    del raw["total"]
    with pytest.raises(ContractError):
        validate_products_response(raw)
