"""AdsInvoiceDetail离线参数与完整传输契约；不发起网络请求。"""
from __future__ import annotations
from typing import NoReturn
import asyncio
import socket
from decimal import Decimal
import pytest
from pydantic import ValidationError
from lingxingapi.finance import param, schema
from lingxingapi.finance.api import FinanceAPI
from lingxingapi.errors import InvalidParametersError

@pytest.fixture(autouse=True)
def forbid_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def blocked(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError("Network is forbidden in offline parameter tests")
    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)

VALID_SID = [(False,0),(True,1),(0,0),(1,1),(1.0,1),(-0.0,0),("1",1),(" 1 ",1),("001",1),("1.0",1),("+1",1),(b"12",12),(Decimal("1"),1)]
INVALID_SID = [None,-1,1.2,float("nan"),float("inf"),""," ","1e2","-1",[],{},Decimal("1.2")]
VALID_INVOICE = [(" abc ","abc"),("\u3000abc\u3000","abc"),("a b","a b"),("a\nb","a\nb"),("000123","000123"),("a"*10000,"a"*10000),(b" abc ","abc"),(bytearray(b"abc"),"abc")]
INVALID_INVOICE = [None,""," ","\t\r\n",0,1,False,1.0,[],{},["a"]]
WIRE = dict(invoice_id="synthetic-id",payment_method="x",amount=1,currency_code="USD",currency_icon="$",address=None,from_date="2026-01-01",to_date="2026-01-02",invoice_date="2026-01-02")
class Stub:
    def __init__(self) -> None:
        self.calls: list[tuple[tuple[object, ...], dict[str, object]]]=[]
    async def _request_with_sign(self,*args: object,**kwargs: object) -> dict[str, object]:
        self.calls.append((args,kwargs))
        return {"code":0,"data":dict(WIRE)}

def assert_valid(kwargs: dict[str, object], expected: dict[str, int | str]) -> None:
    result=param.AdsInvoiceDetail.model_validate(kwargs)
    assert result.model_dump_params()==expected
    assert type(result.sid) is int and type(result.invoice_id) is str
    stub=Stub()
    response=asyncio.run(FinanceAPI.AdsInvoiceDetail(stub,**kwargs))
    assert stub.calls==[(("POST","/bd/profit/report/open/report/ads/invoice/detail"),{"body":expected})]
    assert response.data.billing_address==""

def assert_invalid(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        param.AdsInvoiceDetail.model_validate(kwargs)
    stub=Stub()
    with pytest.raises(InvalidParametersError):
        asyncio.run(FinanceAPI.AdsInvoiceDetail(stub,**kwargs))
    assert stub.calls==[]

@pytest.mark.parametrize("value,expected",VALID_SID)
def test_valid_sid(value: Decimal | bool | bytes | float | int | str,expected: int) -> None:
    assert_valid({"sid":value,"invoice_id":"synthetic-id"},{"sid":expected,"invoice_id":"synthetic-id"})

@pytest.mark.parametrize("value",INVALID_SID)
def test_invalid_sid(value: object) -> None:
    assert_invalid({"sid":value,"invoice_id":"synthetic-id"})

@pytest.mark.parametrize("value,expected",VALID_INVOICE, ids=["strip", "unicode-strip", "internal-space", "internal-newline", "leading-zero", "long", "bytes", "bytearray"])
def test_valid_invoice(value: bytearray | bytes | str,expected: str) -> None:
    assert_valid({"sid":1,"invoice_id":value},{"sid":1,"invoice_id":expected})

@pytest.mark.parametrize("value",INVALID_INVOICE)
def test_invalid_invoice(value: object) -> None:
    assert_invalid({"sid":1,"invoice_id":value})

@pytest.mark.parametrize("kwargs",[{},{"sid":1},{"invoice_id":"x"},{"sid":1,"invoiceId":"x"},{"seller_id":1,"invoice_id":"x"}])
def test_missing_and_unsupported_aliases(kwargs: dict[str, int | str]) -> None:
    with pytest.raises(ValidationError):
        param.AdsInvoiceDetail.model_validate(kwargs)
    stub=Stub()
    with pytest.raises(TypeError):
        asyncio.run(FinanceAPI.AdsInvoiceDetail(stub,**kwargs))
    assert stub.calls==[]

def test_unknown_fields() -> None:
    kwargs={"sid":1,"invoice_id":"x","unknown":7}
    assert param.AdsInvoiceDetail.model_validate(kwargs).model_dump_params()=={"invoice_id":"x","sid":1}
    stub=Stub()
    with pytest.raises(TypeError):
        asyncio.run(FinanceAPI.AdsInvoiceDetail(stub,**kwargs))
    assert stub.calls==[]

def test_schema_requiredness_and_aliases() -> None:
    fields=param.AdsInvoiceDetail.model_fields
    assert set(fields)=={"sid","invoice_id"}
    assert all(f.is_required() and f.alias is None for f in fields.values())
    declared=param.AdsInvoiceDetail.model_json_schema()
    assert declared["required"]==["sid","invoice_id"]
    assert declared["properties"]["sid"]["minimum"]==0
    assert declared["properties"]["invoice_id"]["minLength"]==1
    assert "maxLength" not in declared["properties"]["invoice_id"]


@pytest.mark.parametrize("empty", [False, True])
def test_public_api_current_normal_and_no_match_semantics(empty: bool) -> None:
    class CurrentStub(Stub):
        async def _request_with_sign(self, *args: object, **kwargs: object) -> dict[str, object]:
            self.calls.append((args, kwargs))
            return {"code": 0, "total": 0, "data": {key: None for key in WIRE} if empty else dict(WIRE)}
    stub = CurrentStub()
    response = asyncio.run(FinanceAPI.AdsInvoiceDetail(stub, 1, "SYNTHETIC-001"))
    assert (response.data is None) is empty
    assert response.response_count == response.total_count == (0 if empty else 1)
    assert stub.calls == [(("POST", "/bd/profit/report/open/report/ads/invoice/detail"), {"body": {"sid": 1, "invoice_id": "SYNTHETIC-001"}})]


def test_public_api_preserves_transport_rejection() -> None:
    failure = RuntimeError("synthetic rejection")
    class FailedStub(Stub):
        async def _request_with_sign(self, *args: object, **kwargs: object) -> NoReturn:
            self.calls.append((args, kwargs))
            raise failure
    stub = FailedStub()
    with pytest.raises(RuntimeError) as caught:
        asyncio.run(FinanceAPI.AdsInvoiceDetail(stub, 1, "SYNTHETIC-001"))
    assert caught.value is failure and len(stub.calls) == 1
