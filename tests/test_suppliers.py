"""Purchase Suppliers request matrix, shape, examples and formal fixture replay."""
from __future__ import annotations

from support.collections import checked_request_bindings
from support.collections.suppliers import public_evidence

import ast
import asyncio
import inspect
import re
import textwrap
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest
from pydantic import ValidationError
from lingxingapi import errors
from lingxingapi.purchase.api import PurchaseAPI
from lingxingapi.purchase.schema import Supplier, SupplierPaymentAccount, Suppliers
from response_contract import ContractError, load_json_bytes
from suppliers_contract import ACCOUNT_FIELDS, ROW_FIELDS, validate_suppliers_response

_DIR: Path = Path(__file__).resolve().parent / "fixtures/purchase/suppliers"
_ROUTE: str = "/erp/sc/data/local_inventory/supplier"
_MISSING: object = object()
_REJECT: object = object()
_CASES: tuple[tuple[object, object], ...] = (
    (_MISSING, _MISSING), (None, _MISSING), (0, 0), (1, 1), (2, 2),
    (4, 4), (5, 5), (1000, 1000), (5000, 5000), (5001, 5001),
    (" 002 ", 2), (2.0, 2), (True, _REJECT), (False, _REJECT), ("000", 0),
    (-1, _REJECT), (0.5, _REJECT), ("invalid", _REJECT), ([], _REJECT), ({}, _REJECT),
)


def _raw(label: str = "defaults") -> dict[str, object]:
    return load_json_bytes((_DIR / f"suppliers-{label}.json").read_bytes())["response"]


class _SigningBoundary:
    def __init__(self, raw: dict[str, object]) -> None:
        self.raw: dict[str, object] = raw
        self.calls: list[tuple[str, str, dict[str, object]]] = []

    async def _request_with_sign(self, method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        self.calls.append((method, url, body))
        return deepcopy(self.raw)


@pytest.mark.parametrize(("offset", "expected_offset"), _CASES)
@pytest.mark.parametrize(("length", "expected_length"), _CASES)
def test_supplier_parameter_matrix(offset: object, expected_offset: object, length: object, expected_length: object) -> None:
    raw = _raw("at-end")
    stub = _SigningBoundary(raw)
    args = {k: v for k, v in {"offset": offset, "length": length}.items() if v is not _MISSING}
    if expected_offset is _REJECT or expected_length is _REJECT:
        with pytest.raises(errors.InvalidParametersError):
            asyncio.run(PurchaseAPI.Suppliers(stub, **args))
        assert stub.calls == []
    else:
        wire = {k: v for k, v in {"length": expected_length, "offset": expected_offset}.items() if v is not _MISSING}
        result = asyncio.run(PurchaseAPI.Suppliers(stub, **args))
        assert stub.calls == [("POST", _ROUTE, wire)]
        assert all(type(v) is int for v in stub.calls[0][2].values())
        assert result.model_dump() == validate_suppliers_response(raw).model_dump()


def test_formal_fixture_request_and_response() -> None:
    manifest = load_json_bytes((_DIR / "suppliers-manifest.json").read_bytes())
    assert len(manifest["samples"]) == 17
    for sample in manifest["samples"]:
        label = sample["label"]
        request = sample["request"]
        raw = _raw(label)
        stub = _SigningBoundary(raw)
        result = asyncio.run(PurchaseAPI.Suppliers(stub, **request))
        assert stub.calls == [("POST", _ROUTE, request)], label
        assert result.response_count == len(raw["data"]), label
        assert result.total_count == 4, label
        assert result.model_dump() == validate_suppliers_response(raw).model_dump(), label
        assert all(not row.payment_accounts for row in result.data), label

def test_formal_fixture_collection() -> None:
    from sample_collection import validate_fixture_inventory

    m = load_json_bytes((_DIR / "suppliers-manifest.json").read_bytes())
    raws = {}
    for item in m["samples"]:
        content = (_DIR / item["fixture"]).read_bytes()
        assert sha256(content).hexdigest() == item["sha256"]
        fixture = load_json_bytes(content)
        assert fixture["endpoint"] == "purchase.Suppliers"
        raws[item["label"]] = fixture["response"]
    validate_fixture_inventory(m, raws, "suppliers")
    bodies = checked_request_bindings(m, raws, "dfc83019ee07eae51af620246f0f891c15d54a7116f1c3cee5534334f5af9bb9")
    public_evidence(raws, bodies)


def test_documented_account_shape_is_not_live_evidence() -> None:
    model_examples = {name: field.examples[0] for name, field in SupplierPaymentAccount.model_fields.items()}
    # Use the independently documented example, with synthetic account identity.
    raw_account = {
        "name": "示例收款账户", "account_name": "示例户名", "bank_name": "示例银行",
        "account_id": "0000000000000000001", "is_default": 1, "is_open": 1,
        "key": "default_payment_account", "version": "1.0.0", "remark": "示例备注",
    }
    raw = _raw("first-one")
    row = raw["data"][0]
    row["payment_account_group"] = [raw_account]
    row["prepay_percent"] = "20%"
    row["template_id"] = "template_demo_123"
    row["purchaser"] = "101,202"
    row["customer_supplier_id"] = None
    model = validate_suppliers_response(raw).data[0]
    assert type(model.prepayment_pct) is float and model.prepayment_pct == 20.0
    assert model.purchase_contract_template_id == "template_demo_123"
    assert model.purchase_staff_ids == [101, 202]
    assert model.payment_accounts[0].display_name == raw_account["name"]
    assert model.payment_accounts[0].feature_key == raw_account["key"]
    assert model.payment_accounts[0].feature_version == raw_account["version"]
    assert not {"name", "key", "version"} & model.payment_accounts[0].model_dump().keys()
    assert model.payment_accounts[0].account_number == "0000000000000000001"
    assert model.payment_accounts[0].model_dump() == model_examples
    assert Supplier.model_fields["payment_accounts"].examples == [[model_examples]]
    assert "deleted" not in model.model_dump() and "customer_supplier_id" not in model.model_dump()

    for wire in ACCOUNT_FIELDS.values():
        malformed = deepcopy(raw)
        del malformed["data"][0]["payment_account_group"][0][wire]
        with pytest.raises(ContractError):
            validate_suppliers_response(malformed)


@pytest.mark.parametrize("wire", tuple(ROW_FIELDS.values()) + ("customer_supplier_id",))
def test_missing_original_fields_do_not_pass_snapshot_gate(wire: str) -> None:
    raw = _raw("first-one")
    del raw["data"][0][wire]
    with pytest.raises(ContractError):
        validate_suppliers_response(raw)


def test_extra_wire_is_not_silently_approved() -> None:
    raw = _raw("first-one")
    raw["data"][0]["unknown_field"] = "not-approved"
    with pytest.raises(ContractError):
        validate_suppliers_response(raw)


def test_docstring_example_executes_against_frozen_baseline(capsys: pytest.CaptureFixture[str]) -> None:
    doc = inspect.getdoc(PurchaseAPI.Suppliers)
    assert doc is not None
    blocks = re.split(r"(?m)^    \.\. code-block:: python\n\n", doc)
    narrative, call, shown = blocks
    assert "最大" not in narrative and "1000" in narrative
    expected = ast.literal_eval(textwrap.dedent(shown))
    raw = _raw("baseline")
    stub = _SigningBoundary(raw)

    class _Client:
        class _Purchase:
            async def Suppliers(self, *, offset: int, length: int) -> Suppliers:
                return await PurchaseAPI.Suppliers(stub, offset=offset, length=length)

        purchase: _Purchase = _Purchase()

    compiled = compile("async def example():\n" + textwrap.indent(textwrap.dedent(call), "    "), "<Suppliers Examples>", "exec")
    namespace = {"client": _Client()}
    exec(compiled, namespace)
    asyncio.run(namespace["example"]())
    actual = ast.literal_eval(capsys.readouterr().out)
    actual["data"] = actual["data"][:1]
    assert actual == expected
    assert stub.calls == [("POST", _ROUTE, {"offset": 0, "length": 2})]
    assert Suppliers.model_fields["data"].examples == [[validate_suppliers_response(_raw()).model_dump()["data"][0]]]






@pytest.mark.parametrize("model_name,name_key", [
    ("Supplier", "purchaser_id_text"),
    ("Purchaser", "name"),
    ("PurchasePlan", "purchaser_name"),
])
def test_purchasing_entity_fields_share_public_names_but_keep_wire_aliases(
    model_name: str, name_key: str,
) -> None:
    from lingxingapi.purchase import schema

    model = getattr(schema, model_name)
    if model is Supplier:
        raw = deepcopy(_raw("first-one")["data"][0])
    else:
        # Synthetic row for the separate Purchasers/PurchasePlans models.
        wire_properties = model.model_json_schema(mode="validation")["properties"]
        samples: dict[str, object] = {"string": "", "integer": 0, "array": [], "object": {}}
        raw = {key: deepcopy(samples[info["type"]]) for key, info in wire_properties.items()}
    raw.update({"purchaser_id": 321, name_key: "示例采购主体"})
    result = model.model_validate(raw)
    public = result.model_dump()
    assert public["purchasing_entity_id"] == 321
    assert public["purchasing_entity_name"] == "示例采购主体"
    assert not {"purchaser_id", "purchaser_name", "purhcaser_name"} & public.keys()
    assert model.model_fields["purchasing_entity_id"].validation_alias == "purchaser_id"
    assert model.model_fields["purchasing_entity_name"].validation_alias == name_key


@pytest.mark.parametrize("wire,expected", [
    ("0.00", 0.0), ("12.50", 12.5), ("20%", 20.0), (" 12.5 % ", 12.5),
    (12.5, 12.5), (20, 20.0), (None, 0.0), ("", 0.0),
])
def test_supplier_prepayment_pct(wire: object, expected: float) -> None:
    raw = _raw("first-one")
    raw["data"][0]["prepay_percent"] = wire
    result = validate_suppliers_response(raw).data[0]
    assert type(result.prepayment_pct) is float
    assert result.prepayment_pct == expected
    assert "prepayment_percent" not in result.model_dump()


@pytest.mark.parametrize("wire", ["%", "20%%", "not-a-number", "20%12"])
def test_supplier_prepayment_pct_rejects_invalid_percentages(wire: str) -> None:
    from pydantic import ValidationError

    raw = _raw("first-one")
    raw["data"][0]["prepay_percent"] = wire
    with pytest.raises(ValidationError):
        Suppliers.model_validate(raw)


def test_suppliers_reads_all_populated_public_fields() -> None:
    raw = _raw("first-one")
    row = raw["data"][0]
    # Vendor-documented nonempty forms for fields not all populated together in the live tenant.
    row.update({
        "supplier_id": 90001, "supplier_name": "示例供应商", "supplier_code": "DEMO-01",
        "credit_code": "DEMO-CREDIT", "status": 1, "status_text": "启用", "is_delete": 1,
        "level_text": "★★", "employees": 2, "employees_text": "50 至 150 人",
        "contact_person": "示例联系人", "contact_number": "00000000000",
        "email": "supplier@example.invalid", "qq": "0001", "fax": "0002",
        "address_full": "示例地址", "url": "https://example.invalid",
        "open_bank": "示例银行", "account_name": "示例开户名", "bank_card_number": "00010000",
        "purchaser": "90002,90003", "purchaser_id": 90004, "purchaser_id_text": "示例采购方",
        "payment_method_text": "网银转账", "prepay_percent": "12.50%",
        "settlement_method_text": "月结", "settlement_description": "示例结算说明",
        "period_config_key": "MONTHLY_SETTLEMENT", "period_config_text": "月结",
        "wid": 90005, "w_name": "示例仓库", "receipt_wid": 90006, "receipt_wid_text": "示例收货仓库",
        "pc_name": "示例合同", "template_id": "template_demo_123", "template_name": "示例合同模板",
        "remark": "示例备注",
    })
    account = {
        "name": "示例账户", "account_name": "示例户名", "bank_name": "示例银行", "account_id": "000123",
        "is_default": 1, "is_open": 1, "key": "demo_feature", "version": "1", "remark": "示例账户备注",
        "md5": "0" * 32, "creatorDto": None,
    }
    row["payment_account_group"] = [account]
    expected = validate_suppliers_response(raw)
    stub = _SigningBoundary(raw)
    result = asyncio.run(PurchaseAPI.Suppliers(stub, length=1))
    assert result.model_dump() == expected.model_dump()
    item = result.model_dump()["data"][0]
    assert len(item) == 38 and all(item.values())
    assert len(item["payment_accounts"][0]) == 9
    assert not {"md5", "creatorDto"} & item["payment_accounts"][0].keys()
    account["undocumented_sibling"] = "not approved"
    with pytest.raises(ContractError):
        validate_suppliers_response(raw)


def test_suppliers_supplement_public_samples_replay_and_preserve_relationships() -> None:
    import re

    directory = _DIR.parent / "suppliers_supplement"
    manifest = load_json_bytes((directory / "suppliers-supplement-manifest.json").read_bytes())
    assert manifest["endpoint"] == "purchase.Suppliers"
    found = {}
    for record in manifest["samples"]:
        content = (directory / record["fixture"]).read_bytes()
        assert sha256(content).hexdigest() == record["sha256"]
        raw = load_json_bytes(content)["response"]
        assert raw["code"] == 0
        check = validate_suppliers_response(raw)
        stub = _SigningBoundary(raw)
        result = asyncio.run(PurchaseAPI.Suppliers(stub, **record["request"]))
        assert result.model_dump() == check.model_dump()
        assert stub.calls == [("POST", _ROUTE, {"length": 1000})]
        for r in raw["data"]:
            for account in r["payment_account_group"]:
                assert account["creatorDto"] is None and re.fullmatch("[a-f0-9]{32}", account["md5"])
                assert account["key"].startswith("demo")
        found[record["label"]] = {r.supplier_id:r for r in result.data}
    assert len(found) == len(manifest["samples"])
    assert len(found["account-add-resumed-read"][90001].payment_accounts) == 1
    before = found["account-update-and-add-second-read"][90001].payment_accounts
    assert len(before) == 2
    assert all(a.is_open == 1 for a in before)
    assert found["prepay-percent-string-read"][90002].prepayment_pct == 12.5
    assert found["associate-two-staff-read"][90002].purchase_staff_ids == [92001, 92002]
    assert not found["supplement-final"][90001].payment_accounts
    assert not found["supplement-final"][90002].purchase_staff_ids


@pytest.mark.parametrize("value,expected", [(None, []), ("", []), ("１, ２,-3", [1, 2, -3])])
def test_purchase_staff_csv_strict(value: object, expected: list[int]) -> None:
    row = {**_raw("first-one")["data"][0], "prepay_percent": 0.0, "purchaser": value}
    assert Supplier.model_validate(row, strict=True).purchase_staff_ids == expected


@pytest.mark.parametrize("value", [False, 0, [], {}, "1.0,2", "1,,2"])
def test_purchase_staff_csv_invalid(value: object) -> None:
    row = {**_raw("first-one")["data"][0], "purchaser": value}
    with pytest.raises(ValidationError) as error:
        Supplier.model_validate(row)
    assert error.value.errors()[0]["loc"] == ("purchaser",)
