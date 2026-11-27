"""AdsInvoices正式契约的合成边界测试，不宣称真实来源覆盖。"""

from __future__ import annotations

from copy import deepcopy
import json

import pytest
from pydantic import ValidationError

from finance_ads_invoices_contract import ROOT_KEYS, WIRE_FIELDS, validate_ads_invoices_response
from lingxingapi.finance.schema import AdsInvoice, AdsInvoices, Receivables
from response_contract import ContractError, contract_issues


def synthetic_response() -> dict[str, object]:
    return {
        "code": 0, "message": None, "error_details": None,
        "request_id": "SYNTHETIC", "response_time": "2026-11-10 12:00:00", "total": 2,
        "data": [{
            "invoice_id": "SYNTHETIC-001", "sid": 10001, "store_name": "合成店铺",
            "country": "英国", "status": "FUTURE_STATE", "payment_method": "FUTURE_METHOD",
            "invoice_date": "opaque-date", "from_date": "2026-01", "to_date": "",
            "currency_icon": "￡", "cost_amount": 1.123456789, "tax_amount": -2,
            "other_allocation_fee": 0, "amount": 999.123456789,
        }],
    }


def test_full_mapping_all_dump_modes_and_raw_preserved() -> None:
    raw = synthetic_response()
    raw["data"].append({**raw["data"][0], "invoice_id": "SYNTHETIC-002", "amount": "0.5"})
    before = deepcopy(raw)
    parsed = validate_ads_invoices_response(raw)
    assert raw == before
    expected = [{name: row[key] for key, name in WIRE_FIELDS.items()} for row in raw["data"]]
    for row in expected:
        for name in ("cost_amt", "tax_amt", "other_allocation_amt", "invoice_amt"):
            row[name] = float(row[name])
    assert parsed.model_dump()["data"] == expected
    assert parsed.response_count == 2 and parsed.total_count == 2
    for by_alias in (False, True):
        for mode in ("python", "json"):
            dump = parsed.model_dump(by_alias=by_alias, mode=mode)
            assert list(dump["data"][0]) == list(WIRE_FIELDS.values())
            for row in dump["data"]:
                assert type(row["sid"]) is int
                for name in WIRE_FIELDS.values():
                    expected_type = int if name == "sid" else float if name.endswith("_amt") else str
                    assert type(row[name]) is expected_type
            assert validate_ads_invoices_response(dump, direction="output").model_dump() == dump
        assert json.loads(parsed.model_dump_json(by_alias=by_alias)) == parsed.model_dump()


@pytest.mark.parametrize("key", list(WIRE_FIELDS))
@pytest.mark.parametrize("change", ["missing", "null", "invalid"])
def test_every_field_required_with_only_approved_nulls_and_all_rows_checked(key: str, change: str) -> None:
    raw = synthetic_response()
    raw["data"].append(deepcopy(raw["data"][0]))
    row = raw["data"][1]
    if change == "missing":
        del row[key]
    else:
        row[key] = None if change == "null" else {"private-marker": "private-value"}
    if change == "null" and key in {"payment_method", "from_date", "to_date"}:
        before = deepcopy(raw)
        parsed = validate_ads_invoices_response(raw)
        assert raw == before
        assert parsed.model_dump()["data"][1][WIRE_FIELDS[key]] == ""
        assert parsed.response_count == parsed.total_count == 2
    else:
        with pytest.raises(ContractError) as error:
            validate_ads_invoices_response(raw)
        assert "private-marker" not in str(error.value) and "private-value" not in str(error.value)


@pytest.mark.parametrize("key", sorted(ROOT_KEYS))
def test_every_root_field_required(key: str) -> None:
    raw = synthetic_response()
    del raw[key]
    with pytest.raises(ContractError):
        validate_ads_invoices_response(raw)


@pytest.mark.parametrize("target", ["root", "first", "last"])
def test_unknown_fields_rejected(target: str) -> None:
    raw = synthetic_response()
    raw["data"].append(deepcopy(raw["data"][0]))
    obj = raw if target == "root" else raw["data"][0 if target == "first" else 1]
    obj["private-marker"] = None
    with pytest.raises(ContractError) as error:
        validate_ads_invoices_response(raw)
    assert "private-marker" not in str(error.value)


@pytest.mark.parametrize("data,total", [(None, 0), ([], 0), ([], 7)])
def test_sanctioned_empty_pages_preserve_source_without_item_coverage(
    data: list[object] | None,
    total: int,
) -> None:
    raw = synthetic_response()
    raw.update(data=data, total=total)
    before = deepcopy(raw)
    parsed = validate_ads_invoices_response(raw)
    assert parsed.data == [] and parsed.response_count == 0 and parsed.total_count == total
    assert raw == before
    assert any("覆盖不足" in issue for issue in contract_issues(parsed.model_dump(), AdsInvoices, direction="output"))


@pytest.mark.parametrize("code,total", [(1, 0), (0, 1), (0, -1), ("0", 0), (0, "0")])
def test_null_normalization_does_not_expand_the_model_exception(code: int | str, total: int | str) -> None:
    raw = synthetic_response()
    raw.update(code=code, total=total, data=None)
    with pytest.raises(ContractError):
        validate_ads_invoices_response(raw)


@pytest.mark.parametrize("code", [1, 100, -1, "1", None, {}, "failed"])
def test_business_failures_rejected(code: dict[str, object] | int | str | None) -> None:
    raw = synthetic_response()
    raw["code"] = code
    with pytest.raises(ContractError):
        validate_ads_invoices_response(raw)


@pytest.mark.parametrize("total", [-1, 0, "0", 0.5, None, {}])
def test_actual_total_bounds_not_hidden_by_response_base(
    total: dict[str, object] | float | int | str | None,
) -> None:
    raw = synthetic_response()
    raw["total"] = total
    with pytest.raises(ContractError):
        validate_ads_invoices_response(raw)


@pytest.mark.parametrize("key", list(WIRE_FIELDS))
@pytest.mark.parametrize("value", ["42", 42, 42.0, True, "", "￡£￥€", "2026-99-99"])
def test_business_input_conversions_follow_full_model(key: str, value: bool | float | int | str) -> None:
    raw = synthetic_response()
    raw["data"][0][key] = value
    try:
        expected = AdsInvoice.model_validate(raw["data"][0]).model_dump()
    except ValidationError:
        with pytest.raises(ContractError):
            validate_ads_invoices_response(raw)
    else:
        parsed = validate_ads_invoices_response(raw)
        assert parsed.model_dump()["data"][0] == expected
        assert type(parsed.model_dump()["data"][0][WIRE_FIELDS[key]]) is type(expected[WIRE_FIELDS[key]])


def test_metadata_conversions_and_null_defaults_are_preserved() -> None:
    raw = synthetic_response()
    raw.update(code="0", total="2", request_id=None, response_time=None)
    parsed = validate_ads_invoices_response(raw)
    assert parsed.code == 0 and parsed.total_count == 2
    assert parsed.message == "success" and parsed.errors == [] and parsed.request_id == ""
    raw.update(message="", error_details=[], response_time="opaque timestamp")
    parsed = validate_ads_invoices_response(raw)
    assert parsed.message == "" and parsed.response_time == "opaque timestamp"


@pytest.mark.parametrize("key", list(AdsInvoices.model_fields))
@pytest.mark.parametrize("change", ["missing", "invalid"])
def test_output_root_structure_and_values(key: str, change: str) -> None:
    dump = validate_ads_invoices_response(synthetic_response()).model_dump()
    if change == "missing":
        del dump[key]
    else:
        dump[key] = {"private-marker": "private-value"}
    with pytest.raises(ContractError):
        validate_ads_invoices_response(dump, direction="output")


@pytest.mark.parametrize("key", list(WIRE_FIELDS.values()))
@pytest.mark.parametrize("change", ["missing", "null", "wrong-type"])
def test_output_all_rows_have_exact_public_fields_and_types(key: str, change: str) -> None:
    dump = validate_ads_invoices_response(synthetic_response()).model_dump()
    dump["data"].append(deepcopy(dump["data"][0]))
    dump["response_count"] = 2
    row = dump["data"][1]
    if change == "missing":
        del row[key]
    elif change == "null":
        row[key] = None
    else:
        row[key] = "1" if key == "sid" or key.endswith("_amt") else 1
    with pytest.raises(ContractError):
        validate_ads_invoices_response(dump, direction="output")


@pytest.mark.parametrize("key,value", [("response_count", 0), ("response_count", True), ("total_count", 0), ("total_count", "2"), ("code", "0"), ("code", 1)])
def test_output_counts_and_success_cannot_be_repaired(key: str, value: bool | int | str) -> None:
    dump = validate_ads_invoices_response(synthetic_response()).model_dump()
    dump[key] = value
    with pytest.raises(ContractError):
        validate_ads_invoices_response(dump, direction="output")


def test_output_unknown_fields_and_wire_alias_collisions_rejected() -> None:
    for target in ("root", "row", "alias"):
        dump = validate_ads_invoices_response(synthetic_response()).model_dump()
        obj = dump if target == "root" else dump["data"][0]
        obj["store_name" if target == "alias" else "future"] = None
        with pytest.raises(ContractError):
            validate_ads_invoices_response(dump, direction="output")


def test_wrong_registered_schema_and_direction_are_input_errors() -> None:
    for kwargs in ({"model": Receivables}, {"direction": "unknown"}):
        with pytest.raises(ContractError) as error:
            validate_ads_invoices_response(synthetic_response(), **kwargs)
        assert error.value.status == "input_error"


@pytest.mark.parametrize("data", [{}, "", 0, False, [None], [[]]])
def test_invalid_data_containers_rejected(
    data: bool | dict[str, object] | int | list[list[object] | None] | str,
) -> None:
    raw = synthetic_response()
    raw["data"] = data
    with pytest.raises(ContractError):
        validate_ads_invoices_response(raw)


@pytest.mark.parametrize("wire,public", [(wire, public) for wire, public in WIRE_FIELDS.items() if wire != public])
def test_public_alias_cannot_replace_or_duplicate_wire_key(wire: str, public: str) -> None:
    for duplicate in (False, True):
        raw = synthetic_response()
        row = raw["data"][0]
        row[public] = row[wire]
        if not duplicate:
            del row[wire]
        with pytest.raises(ContractError):
            validate_ads_invoices_response(raw)


@pytest.mark.parametrize("name,value", [("sid", 10001.0), ("sid", True), ("tax_amt", -2), ("other_allocation_amt", False), ("other_allocation_amt", 0)])
def test_output_numeric_types_are_exact_even_when_values_compare_equal(
    name: str,
    value: bool | float | int,
) -> None:
    dump = validate_ads_invoices_response(synthetic_response()).model_dump()
    dump["data"][0][name] = value
    with pytest.raises(ContractError):
        validate_ads_invoices_response(dump, direction="output")


@pytest.mark.parametrize("total", [False, 0.0])
def test_null_exception_uses_existing_model_equality_semantics(total: bool | float) -> None:
    raw = synthetic_response()
    raw.update(data=None, code=False, total=total)
    parsed = validate_ads_invoices_response(raw)
    assert parsed.model_dump() == AdsInvoices.model_validate(deepcopy(raw)).model_dump()
    assert raw["data"] is None
