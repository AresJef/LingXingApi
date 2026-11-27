"""Synthetic contract boundaries; these tests do not claim live coverage."""
from __future__ import annotations
from copy import deepcopy
import pytest
from pydantic import ValidationError
from finance_ads_invoice_detail_contract import ROOT_KEYS, WIRE_FIELDS, validate_ads_invoice_detail_response
from lingxingapi.finance.schema import AdsInvoiceDetail, AdsInvoiceDetailData, AdsInvoices
from response_contract import ContractError


def synthetic_response(empty: bool=False) -> dict[str, object]:
    row = dict(invoice_id="SYNTHETIC-001", payment_method="FUTURE_METHOD", amount=1.23456789,
               currency_code="USD", currency_icon="$", address=None, from_date="opaque-start",
               to_date="opaque-end", invoice_date="opaque-invoice-date")
    return dict(code=0, message=None, error_details=None, request_id="SYNTHETIC",
                response_time="2001-05-07 05:14:42", total=0,
                data={key: None for key in row} if empty else row)


@pytest.mark.parametrize("empty", [False, True])
def test_full_mapping_all_dump_modes_input_immutable(empty: bool) -> None:
    raw = synthetic_response(empty)
    before = deepcopy(raw)
    obj = validate_ads_invoice_detail_response(raw)
    assert raw == before
    assert obj.response_count == obj.total_count == (0 if empty else 1)
    expected = None if empty else {name: ("" if key == "address" else raw["data"][key]) for key, name in WIRE_FIELDS.items()}
    assert obj.model_dump()["data"] == expected
    for mode in ("python", "json"):
        for alias in (False, True):
            output = obj.model_dump(mode=mode, by_alias=alias)
            assert validate_ads_invoice_detail_response(output, direction="output").model_dump() == output
    if empty:
        with pytest.raises(ValidationError):
            AdsInvoiceDetail.model_validate(obj.model_dump())


@pytest.mark.parametrize("key", sorted(ROOT_KEYS))
@pytest.mark.parametrize("empty", [False, True])
def test_required_root_keys(key: str, empty: bool) -> None:
    raw = synthetic_response(empty)
    del raw[key]
    with pytest.raises(ContractError):
        validate_ads_invoice_detail_response(raw)


@pytest.mark.parametrize("key", list(WIRE_FIELDS))
@pytest.mark.parametrize("empty", [False, True])
def test_required_business_keys(key: str, empty: bool) -> None:
    raw = synthetic_response(empty)
    del raw["data"][key]
    with pytest.raises(ContractError):
        validate_ads_invoice_detail_response(raw)


@pytest.mark.parametrize("location", ["root", "data"])
@pytest.mark.parametrize("empty", [False, True])
def test_unknown_fields_no_private_values_in_errors(location: str, empty: bool) -> None:
    raw = synthetic_response(empty)
    obj = raw if location == "root" else raw["data"]
    obj["private-key"] = "private-value"
    with pytest.raises(ContractError) as caught:
        validate_ads_invoice_detail_response(raw)
    assert "private-key" not in str(caught.value) and "private-value" not in str(caught.value)


@pytest.mark.parametrize("key", ["code", "total"])
@pytest.mark.parametrize("value", [None, False, True, 0.0, "0", 1, -1, [], {}])
def test_empty_envelope_exact_integer_zero(key: str, value: object) -> None:
    raw = synthetic_response(True)
    raw[key] = value
    with pytest.raises(ContractError):
        validate_ads_invoice_detail_response(raw)


@pytest.mark.parametrize("mask", range(16))
def test_partial_nullable_combinations_remain_detail(mask: int) -> None:
    raw = synthetic_response()
    for bit, key in enumerate(["payment_method", "address", "from_date", "to_date"]):
        if mask & (1 << bit):
            raw["data"][key] = None
    obj = validate_ads_invoice_detail_response(raw)
    assert obj.response_count == obj.total_count == 1
    assert obj.model_dump()["data"] == AdsInvoiceDetailData.model_validate(raw["data"]).model_dump()


@pytest.mark.parametrize("key", list(WIRE_FIELDS))
@pytest.mark.parametrize("value", [None, "42", 42, 42.0, True, "", [], {}, "2026-99-99"])
def test_business_conversions_follow_complete_model(key: str, value: object) -> None:
    raw = synthetic_response()
    raw["data"][key] = value
    try:
        expected = AdsInvoiceDetailData.model_validate(deepcopy(raw["data"])).model_dump()
    except ValidationError:
        with pytest.raises(ContractError):
            validate_ads_invoice_detail_response(raw)
    else:
        assert validate_ads_invoice_detail_response(raw).model_dump()["data"] == expected


@pytest.mark.parametrize("value", [None, [], {}, "", 0, False, [None]])
def test_invalid_data_containers_rejected(
    value: bool | dict[str, object] | int | list[None] | str | None,
) -> None:
    raw = synthetic_response()
    raw["data"] = value
    with pytest.raises(ContractError):
        validate_ads_invoice_detail_response(raw)


@pytest.mark.parametrize("key,value", [("code", 1), ("code", -1), ("total", -1), ("total", "-1")])
def test_failed_business_or_negative_totals_rejected(key: str, value: int | str) -> None:
    raw = synthetic_response()
    raw[key] = value
    with pytest.raises(ContractError):
        validate_ads_invoice_detail_response(raw)


def test_metadata_conversion_defaults_and_existing_total_fallback() -> None:
    raw = synthetic_response()
    raw.update(code="0", total="0", request_id=None, response_time=None)
    obj = validate_ads_invoice_detail_response(raw)
    assert obj.message == "success" and obj.errors == [] and obj.request_id == ""
    assert obj.total_count == obj.response_count == 1
    raw.update(total="5", message="", response_time="opaque-time")
    obj = validate_ads_invoice_detail_response(raw)
    assert obj.message == "" and obj.total_count == 5 and obj.response_time == "opaque-time"


@pytest.mark.parametrize("key", list(AdsInvoiceDetail.model_fields))
@pytest.mark.parametrize("empty", [False, True])
@pytest.mark.parametrize("change", ["missing", "wrong-type"])
def test_public_root_rejects_missing_or_wrong_types(key: str, empty: bool, change: str) -> None:
    output = validate_ads_invoice_detail_response(synthetic_response(empty)).model_dump()
    if change == "missing":
        del output[key]
    else:
        output[key] = {"private-key": "private-value"}
    with pytest.raises(ContractError):
        validate_ads_invoice_detail_response(output, direction="output")


@pytest.mark.parametrize("key", list(WIRE_FIELDS.values()))
@pytest.mark.parametrize("change", ["missing", "null", "wrong-type"])
def test_public_business_exact_keys_and_types(key: str, change: str) -> None:
    output = validate_ads_invoice_detail_response(synthetic_response()).model_dump()
    if change == "missing":
        del output["data"][key]
    else:
        output["data"][key] = None if change == "null" else "1" if key == "invoice_amt" else 1
    with pytest.raises(ContractError):
        validate_ads_invoice_detail_response(output, direction="output")


@pytest.mark.parametrize("key,value", [("response_count", True), ("response_count", 2), ("total_count", False), ("total_count", -1), ("code", False), ("code", 1)])
@pytest.mark.parametrize("empty", [False, True])
def test_output_counts_and_success_cannot_be_repaired(key: str, value: bool | int, empty: bool) -> None:
    output = validate_ads_invoice_detail_response(synthetic_response(empty)).model_dump()
    output[key] = value
    with pytest.raises(ContractError):
        validate_ads_invoice_detail_response(output, direction="output")


@pytest.mark.parametrize("value", [1, True, "1", float("nan"), float("inf")])
def test_public_amount_exact_float_and_finite(value: bool | float | int | str) -> None:
    output = validate_ads_invoice_detail_response(synthetic_response()).model_dump()
    output["data"]["invoice_amt"] = value
    with pytest.raises(ContractError):
        validate_ads_invoice_detail_response(output, direction="output")


@pytest.mark.parametrize("wire,public", [(wire, name) for wire, name in WIRE_FIELDS.items() if wire != name])
@pytest.mark.parametrize("duplicate", [False, True])
def test_wire_public_alias_collision_rejected(wire: str, public: str, duplicate: bool) -> None:
    raw = synthetic_response()
    raw["data"][public] = raw["data"][wire]
    if not duplicate:
        del raw["data"][wire]
    with pytest.raises(ContractError):
        validate_ads_invoice_detail_response(raw)


def test_wrong_schema_or_direction() -> None:
    for kwargs in ({"model": AdsInvoices}, {"direction": "unknown"}):
        with pytest.raises(ContractError) as caught:
            validate_ads_invoice_detail_response(synthetic_response(), **kwargs)
        assert caught.value.status == "input_error"
