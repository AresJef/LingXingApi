"""Regression cases for batch details' formal offline response contract."""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy

import pytest

from documentation_contract import documentation_example
from lingxingapi.product.api import ProductAPI
from lingxingapi.product.schema import ProductDetails
from product_details_contract import validate_product_details_response
from response_contract import ContractError, _validation_input


def sample() -> dict[str, object]:
    """Construct one synthetic wire-shaped sample from the executable model example."""
    _, shown = documentation_example(ProductAPI.ProductDetails)
    raw = _validation_input(shown, ProductDetails)
    row = raw["data"][0]
    regions = row["product_logistics_relation"]
    row["product_logistics_relation"] = [
        {country + "_" + key: value for key, value in item.items()}
        for country, item in regions.items()
    ]
    row.update(br_invoice_list=[], bg_tax_rate="0", category_full_name="", qc_standard={}, spec_pack_list=[])
    row["declaration"].update(merchant_pid="", ns_pid="", s_pid="")
    raw.pop("response_count")
    return raw


def test_product_details_response_contract_order_aliases_counts() -> None:
    raw = sample()
    original = deepcopy(raw)
    parsed = validate_product_details_response(raw)
    assert raw == original
    out = parsed.model_dump()
    row = out["data"][0]
    keys = list(row)
    price = keys.index("customs_import_price")
    assert keys[price : price + 3] == [
        "customs_import_price", "customs_import_currency_code", "customs_declaration",
    ]
    assert row["customs_import_currency_code"] == raw["data"][0]["currency"]
    assert "currency_code" not in row
    assert row["customs_declaration"]["currency_code"] == raw["data"][0]["declaration"]["customs_import_price_currency"]
    assert list(out["data"][0]["customs_declaration"])[:3] == ["name_cn", "name_en", "hs_code"]
    assert list(out["data"][0]["customs_clearance"])[-6:] == ["unit_price", "currency_code", "currency_symbol", "tax_rate", "hs_code", "note"]
    assert validate_product_details_response(out, direction="output").model_dump() == out
    assert parsed.model_dump(by_alias=True) == out


def test_product_details_empty_success_is_formally_valid() -> None:
    raw = sample()
    raw.update(data=[], total=0)
    out = validate_product_details_response(raw)
    assert (out.data, out.response_count, out.total_count) == ([], 0, 0)


@pytest.mark.parametrize(("change", "issue"), [
    (lambda r: r.update(extra=1), "root keys"),
    (lambda r: r.update(code=500), "non-success"),
    (lambda r: r.update(error_details=["redacted"]), "envelope errors"),
    (lambda r: r.update(total=42), "count mismatch"),
    (lambda r: r["data"][0].pop("br_invoice_list"), "ignored evidence field"),
    (lambda r: r["data"][0].update(new_unknown=1), "missing or unknown"),
    (lambda r: r["data"][0]["declaration"].update(new_unknown=1), "missing or unknown"),
    (lambda r: r["data"][0]["declaration"].pop("customs_declaration_unit"), "missing or unknown"),
    (lambda r: r["data"][0]["product_logistics_relation"].append(
        deepcopy(r["data"][0]["product_logistics_relation"][0])), "repeated region"),
    (lambda r: r["data"][0]["product_logistics_relation"][0].pop("US_currency"), "region row keys"),
])
def test_product_details_contract_rejects_drift(
    change: Callable[[dict[str, object]], object], issue: str,
) -> None:
    raw = sample()
    change(raw)
    with pytest.raises(ContractError, match=issue):
        validate_product_details_response(raw)


_CLEARANCE_NUMBER_KEYS: tuple[tuple[str, str, type], ...] = (
    ("customs_clearance_preferential", "export_preference_status", int),
    ("customs_clearance_brand_type", "brand_type", int),
    ("weaving_mode", "weaving_method", int),
    ("customs_clearance_price", "unit_price", float),
    ("customs_clearance_tax_rate", "tax_rate", float),
)


@pytest.mark.parametrize("unset", ["", None], ids=["literal-empty", "explicit-null"])
def test_product_details_unset_clearance_numbers_keep_exact_output_and_raw(unset: str | None) -> None:
    raw = sample()
    clearance = raw["data"][0]["clearance"]
    for wire, _, _ in _CLEARANCE_NUMBER_KEYS:
        clearance[wire] = unset
    retained = deepcopy(raw)
    result = validate_product_details_response(raw)
    assert raw == retained
    for _, name, python_type in _CLEARANCE_NUMBER_KEYS:
        value = getattr(result.data[0].customs_clearance, name)
        assert type(value) is python_type and value == python_type(0)


@pytest.mark.parametrize(("wire", "name", "python_type"), _CLEARANCE_NUMBER_KEYS)
@pytest.mark.parametrize("invalid", ["  ", "not-a-number"])
def test_product_details_does_not_normalize_invalid_clearance_values(
    wire: str, name: str, python_type: type, invalid: str,
) -> None:
    from pydantic import ValidationError

    raw = sample()
    raw["data"][0]["clearance"][wire] = invalid
    with pytest.raises(ValidationError) as exc:
        ProductDetails.model_validate(raw)
    assert exc.value.errors(include_input=False)[0]["loc"][-1] == wire


@pytest.mark.parametrize(("wire", "name", "python_type"), _CLEARANCE_NUMBER_KEYS)
def test_product_details_clearance_number_still_required(wire: str, name: str, python_type: type) -> None:
    from pydantic import ValidationError

    raw = sample()
    del raw["data"][0]["clearance"][wire]
    with pytest.raises(ValidationError) as exc:
        ProductDetails.model_validate(raw)
    assert exc.value.errors(include_input=False)[0]["type"] == "missing"
