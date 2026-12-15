"""Offline request and response contracts for the supplier write endpoint."""
from __future__ import annotations

import asyncio
from copy import deepcopy

import pytest
from lingxingapi import errors
from lingxingapi.purchase.api import PurchaseAPI
from lingxingapi.purchase.param import EditSupplier

_ROUTE: str = "/erp/sc/routing/storage/supplier/edit"


class _SigningBoundary:
    def __init__(self) -> None:
        self.sent: list[tuple[str, str, dict[str, object]]] = []

    async def _request_with_sign(self, method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        self.sent.append((method, url, deepcopy(body)))
        return {"data": {"erp_supplier_id": "321"}}


@pytest.mark.parametrize(("args", "expected"), [
    ({}, {}),
    ({"settlement_method": None}, {}),
    ({"supplier_id": 321, "settlement_method": 7}, {"sys_supplier_id": 321, "settlement_method": 7}),
    ({"supplier_id": 0, "settlement_method": 0}, {"sys_supplier_id": 0, "settlement_method": 0}),
    ({"contact_person": "", "phone": "", "credit_code": "", "prepayment_pct": ""},
     {"contact_person": "", "contact_number": "", "credit_code": "", "prepay_percent": ""}),
    ({"purchase_staff_ids": []}, {"purchaser": []}),
    ({"purchase_staff_ids": [321, 322]}, {"purchaser": [321, 322]}),
    ({"purchase_staff_ids": 321}, {"purchaser": [321]}),
    ({"payment_accounts": None}, {}),
    ({"payment_accounts": []}, {"payment_account_group": []}),
    ({"payment_accounts": [{"display_name": "测试账户", "account_name": "测试户名", "bank_name": "测试银行",
                            "account_number": "0001", "is_default": 1, "is_open": 0, "feature_key": "sample",
                            "feature_version": "1", "note": ""}], "prepayment_pct": "20%"},
     {"prepay_percent": "20%", "payment_account_group": [{"name": "测试账户", "account_name": "测试户名",
          "bank_name": "测试银行", "account_id": "0001", "is_default": 1, "is_open": 0, "key": "sample",
          "version": "1", "remark": ""}]}),
    ({"employees_level": 6, "payment_method": 99, "settlement_method": 99},
     {"employees": 6, "payment_method": 99, "settlement_method": 99}),
])
def test_edit_supplier_wire(args: dict[str, object], expected: dict[str, object]) -> None:
    stub = _SigningBoundary()
    model_args = {"supplier_name": "SDK Test Supplier", **args}
    wire = {"supplier_name": "SDK Test Supplier", **expected}
    assert EditSupplier.model_validate(model_args).model_dump_params() == wire
    result = asyncio.run(PurchaseAPI.EditSupplier(stub, **model_args))
    assert stub.sent == [("POST", _ROUTE, wire)]
    assert result.data.model_dump() == {"supplier_id": 321}


@pytest.mark.parametrize("arguments", [
    {"supplier_name": ""}, {"supplier_name": " ", "supplier_id": 321},
    {"supplier_name": "SDK Test Supplier", "supplier_id": -1},
    {"supplier_name": "SDK Test Supplier", "payment_accounts": "bad-shape"},
])
def test_edit_supplier_local_rejection_is_not_server_evidence(arguments: dict[str, object]) -> None:
    stub = _SigningBoundary()
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(PurchaseAPI.EditSupplier(stub, **arguments))
    assert not stub.sent


def test_signed_supplier_collection_replays_all_receipts_offline() -> None:
    from hashlib import sha256
    from pathlib import Path

    from lingxingapi.base.api import parse_response_data
    from sample_collection import validate_fixture_inventory
    from response_contract import load_json_bytes

    path = Path(__file__).resolve().parent / "fixtures/purchase/edit_supplier"
    manifest = load_json_bytes((path / "edit_supplier-manifest.json").read_bytes())
    raws = {}
    signature = PurchaseAPI.EditSupplier.__annotations__
    for e in manifest["samples"]:
        content = (path / e["fixture"]).read_bytes()
        assert sha256(content).hexdigest() == e["sha256"]
        raw = load_json_bytes(content)["response"]
        raws[e["label"]] = raw
        request = e["request"]
        parsed = EditSupplier.model_validate(request)
        args = {k: v for k, v in parsed.model_dump().items() if k in signature}

        import json

        content_response = json.dumps(raw).encode()

        class Frozen(_SigningBoundary):
            async def _request_with_sign(self, method: str, url: str, *, body: dict[str, object], content_response=content_response) -> dict[str, object]:
                self.sent.append((method, url, deepcopy(body)))
                return parse_response_data(url, content_response, False)

        session = Frozen()
        if raw["code"] == 500:
            with pytest.raises(errors.InternalServerError):
                asyncio.run(PurchaseAPI.EditSupplier(session, **args))
        else:
            out = asyncio.run(PurchaseAPI.EditSupplier(session, **args))
            assert out.data.supplier_id == raw["data"]["erp_supplier_id"]
        assert session.sent == [("POST", _ROUTE, request)]
    validate_fixture_inventory(manifest, raws, "edit_supplier")


def test_write_fixture_matches_independent_supplier_readback() -> None:
    from pathlib import Path

    from response_contract import load_json_bytes

    root = Path(__file__).resolve().parent / "fixtures/purchase"
    writes = load_json_bytes((root / "edit_supplier/edit_supplier-manifest.json").read_bytes())["samples"]
    wire = next(e["request"] for e in writes if e["label"] == "account-update-and-add-second")
    observed = load_json_bytes(
        (root / "suppliers_supplement/suppliers-supplement-account-add-resumed-read.json").read_bytes()
    )["response"]
    supplier = next(r for r in observed["data"] if r["supplier_id"] == wire["sys_supplier_id"])
    assert supplier["supplier_name"] == wire["supplier_name"]
    old_account = supplier["payment_account_group"][0]
    edited_account = wire["payment_account_group"][0]
    assert (old_account["account_id"], old_account["key"], old_account["version"]) == (
        edited_account["account_id"], edited_account["key"], edited_account["version"]
    )


def test_edit_supplier_order_matches_read_schema_without_breaking_positional_calls() -> None:
    from inspect import Parameter, signature
    from lingxingapi.purchase import param, schema

    parameters = signature(PurchaseAPI.EditSupplier).parameters
    keys = set(param.EditSupplier.model_fields)
    first = ("supplier_name", "supplier_id")
    expected = (*first, *(name for name in schema.Supplier.model_fields if name in keys and name not in first))
    assert tuple(parameters) == ("self", *expected)
    assert tuple(param.EditSupplier.model_fields) == expected
    assert all(parameters[name].kind == Parameter.POSITIONAL_OR_KEYWORD for name in first)
    assert all(parameters[name].kind == Parameter.KEYWORD_ONLY for name in expected[2:])
    assert tuple(param.EditSupplierPaymentAccount.model_fields) == tuple(schema.SupplierPaymentAccount.model_fields)

    stub = _SigningBoundary()
    asyncio.run(PurchaseAPI.EditSupplier(stub, "SDK Test Supplier", 321, settlement_method=7))
    assert stub.sent == [("POST", _ROUTE, {
        "settlement_method": 7, "supplier_name": "SDK Test Supplier", "sys_supplier_id": 321,
    })]
