"""Frozen FbaInventoryHealth sample and request replay; no network access."""
from __future__ import annotations

import ast
import asyncio
from hashlib import sha256
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from documentation_contract import documentation_example
from lingxingapi import errors
from lingxingapi.source.api import SourceAPI
from lingxingapi.source.param import FbaInventoryHealth
from lingxingapi.source.route import FBA_INVENTORY_HEALTH
from lingxingapi.source.schema import FbaInventoryHealthItem
from support.source_inventory_health import ENDPOINT, LABELS, PREFIX, validate_collection, verify_response

FIXTURES = Path(__file__).parent / "fixtures/source/fba_inventory_health"


class OfflineRequest:
    def __init__(self, response: dict) -> None:
        self.response = response
        self.bodies: list[dict] = []

    async def _request_with_sign(self, method: str, url: str, *, body: dict) -> dict:
        assert (method, url) == ("POST", FBA_INVENTORY_HEALTH)
        self.bodies.append(body)
        return self.response


def load(label: str) -> tuple[dict, dict]:
    manifest = json.loads((FIXTURES / (PREFIX + "-manifest.json")).read_bytes())
    entry = next(record for record in manifest["samples"] if record["label"] == label)
    raw = (FIXTURES / entry["fixture"]).read_bytes()
    assert sha256(raw).hexdigest() == entry["sha256"]
    fixture = json.loads(raw)
    assert fixture["endpoint"] == ENDPOINT and fixture["source"] == "local_raw"
    return entry["request"], fixture["response"]


@pytest.mark.parametrize("label", LABELS)
def test_published_fixture_replay(label: str) -> None:
    sent, raw = load(label)
    expected = verify_response(raw)
    c = OfflineRequest(raw)
    kwargs = sent.copy()
    captured_sid = kwargs.pop("sid")
    kwargs["sids"] = [int(v) for v in captured_sid.split(",")] if isinstance(captured_sid, str) else captured_sid
    result = asyncio.run(SourceAPI.FbaInventoryHealth(c, **kwargs))
    # The historical request stays intact. The approved wire format now uses a string for one shop too.
    assert c.bodies == [{**sent, "sid": str(captured_sid)}]
    assert result.model_dump() == expected.model_dump()


def test_published_collection_relationships() -> None:
    manifest = json.loads((FIXTURES / (PREFIX + "-manifest.json")).read_bytes())
    validate_collection(manifest, {label: load(label)[1] for label in LABELS})


def test_documented_sample_is_paired_with_the_published_response() -> None:
    sent, raw = load("both")
    call, shown = documentation_example(SourceAPI.FbaInventoryHealth)
    args = [ast.literal_eval(arg) for arg in call.args]
    kwargs = {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords}
    c = OfflineRequest(raw)
    actual = asyncio.run(SourceAPI.FbaInventoryHealth(c, *args, **kwargs)).model_dump()
    assert c.bodies == [sent]
    actual["data"] = actual["data"][:1]
    assert shown == actual
    for key, field in FbaInventoryHealthItem.model_fields.items():
        assert field.examples == [actual["data"][0][key]]


@pytest.mark.parametrize("value,expected", [(None, 0.0), ("", 0.0), ("1.125", 1.125), (2.5, 2.5)])
def test_storage_volume(value: object, expected: float) -> None:
    _, raw = load("both")
    row = dict(raw["data"]["list"][0], storage_volume=value)
    item = FbaInventoryHealthItem.model_validate(row)
    assert type(item.storage_volume) is float and item.storage_volume == expected


@pytest.mark.parametrize("missing", [False, True])
def test_storage_volume_is_not_optional(missing: bool) -> None:
    _, raw = load("both")
    row = dict(raw["data"]["list"][0], storage_volume="bad-number")
    if missing:
        row.pop("storage_volume")
    with pytest.raises(ValidationError) as error:
        FbaInventoryHealthItem.model_validate(row)
    assert [item["loc"] for item in error.value.errors(include_input=False)] == [("storage_volume",)]


@pytest.mark.parametrize("sid", [[], [-1], [1, -1], ["invalid"], None, -1, "1,2"])
def test_invalid_sid_never_sends(sid: object) -> None:
    c = OfflineRequest({})
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(SourceAPI.FbaInventoryHealth(c, sid))
    assert not c.bodies


def test_list_order_and_duplicates_are_preserved() -> None:
    assert FbaInventoryHealth.model_validate_params({"sids": [102, 101, 102]}) == {"sid": "102,101,102"}


@pytest.mark.parametrize("sids", [101, [101]])
def test_single_store_sends_a_string(sids: int | list[int]) -> None:
    assert FbaInventoryHealth.model_validate_params({"sids": sids}) == {"sid": "101"}


def test_old_keyword_is_not_exposed() -> None:
    c = OfflineRequest({})
    with pytest.raises(TypeError):
        SourceAPI.FbaInventoryHealth(c, sid=101)
    assert not c.bodies


@pytest.mark.parametrize(
    ("wire_key", "sdk_field", "value", "expected"),
    [
        ("weeks_of_cover_t30", "estimated_weeks_of_cover_30d", "3.33", 3.33),
        ("weeks_of_cover_t90", "estimated_weeks_of_cover_90d", "3.33", 3.33),
        ("weeks_of_cover_t30", "estimated_weeks_of_cover_30d", "", 0.0),
        ("weeks_of_cover_t90", "estimated_weeks_of_cover_90d", None, 0.0),
        ("inbound_quantity", "afn_inbound_total_qty", "", 0),
        ("inbound_working", "afn_inbound_working_qty", "", 0),
        ("inbound_shipped", "afn_inbound_shipped_qty", "", 0),
        ("inbound_received", "afn_inbound_receiving_qty", "", 0),
        ("inbound_quantity", "afn_inbound_total_qty", "3", 3),
    ],
)
def test_documented_numeric_variants(wire_key: str, sdk_field: str, value: object, expected: int | float) -> None:
    _, raw = load("both")
    row = raw["data"]["list"][0]
    result = FbaInventoryHealthItem.model_validate({**row, wire_key: value})
    actual = getattr(result, sdk_field)
    assert type(actual) is type(expected) and actual == expected
    with pytest.raises(ValidationError):
        FbaInventoryHealthItem.model_validate({k: v for k, v in row.items() if k != wire_key})


@pytest.mark.parametrize(
    ("raw_key", "old_name", "new_name", "value", "expected"),
    [
        ("qty_to_be_charged_ltsf_6_mo", "ltsf_180_plus_days_qty", "ltsf_180_to_365_days_qty", "3", 3),
        ("projected_ltsf_6_mo", "estimated_ltsf_180_plus_fee", "estimated_ltsf_180_to_365_fee", "3.25", 3.25),
        ("featuredoffer_price", "offer_price", "featured_offer_price", "12.34", 12.34),
        ("estimated_excess_quantity", "estimated_excess", "estimated_excess_qty", "4", 4),
        ("no_sale_last_6_months", "historical_no_sale_6m", "historical_no_sale_6m_qty", "5", 5),
    ],
)
def test_renamed_fields_keep_wire_aliases(raw_key, old_name, new_name, value, expected) -> None:
    _, raw = load("both")
    item = FbaInventoryHealthItem.model_validate({**raw["data"]["list"][0], raw_key: value})
    value = item.model_dump()[new_name]
    assert type(value) is type(expected) and value == expected
    assert old_name not in item.model_dump()


def test_formula_inputs_precede_subtotals_in_schema_and_examples() -> None:
    from lingxingapi.source.schema import FbaInventoryHealth as Response

    model_order = list(FbaInventoryHealthItem.model_fields)
    assert model_order[-2:] == ["currency_code", "report_date"]
    _, shown = documentation_example(SourceAPI.FbaInventoryHealth)
    assert list(shown["data"][0]) == model_order
    assert list(Response.model_fields["data"].examples[0][0]) == model_order
    formulas = {
        "afn_inbound_total_qty": ("afn_inbound_working_qty", "afn_inbound_shipped_qty", "afn_inbound_receiving_qty"),
        "age_0_to_90_days_qty": ("age_0_to_30_days_qty", "age_31_to_60_days_qty", "age_61_to_90_days_qty"),
        "age_181_to_330_days_qty": ("age_181_to_270_days_qty", "age_271_to_330_days_qty"),
        "age_271_to_365_days_qty": ("age_271_to_330_days_qty", "age_331_to_365_days_qty"),
        "historical_days_of_supply": ("historical_st_days_of_supply", "historical_lt_days_of_supply"),
    }
    for total, inputs in formulas.items():
        assert all(model_order.index(k) < model_order.index(total) for k in inputs)
    start = model_order.index("age_365_plus_days_qty") + 1
    assert model_order[start:start + 3] == [
        "age_0_to_90_days_qty", "age_181_to_330_days_qty", "age_271_to_365_days_qty",
    ]
