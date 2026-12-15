"""Approved campaign invoice identity and ignored field; synthetic offline inputs."""
from __future__ import annotations

import asyncio
from copy import deepcopy
import json
from typing import get_type_hints

import pytest
from pydantic import ValidationError

from lingxingapi.finance import schema
from lingxingapi.finance.api import FinanceAPI

WIRE = {
    "invoice_id": "1111111A1AA11",
    "campaign_id": "SYNTHETIC-CAMPAIGN",
    "campaign_name": "Synthetic campaign",
    "origin": "业务报告",
    "items": ["SYNTHETIC-SKU"],
    "ads_type": "SPONSORED PRODUCTS",
    "price_type": "CPC",
    "cost_event_count": 2,
    "cost_per_unit": 1.25,
    "cost_amount": 2.5,
    "other_allocation_fee": -0.01,
    "currency_icon": "€",
    "line_number": 0,
}
# Approved only for AdsCampaignInvoice; raw evidence retains the original key.
APPROVED_IGNORED_WIRE_FIELDS = frozenset({"line_number"})

FIELDS = (
    "invoice_id", "campaign_id", "campaign_name", "ad_type", "source", "items",
    "currency_symbol", "price_type", "event_count", "cost_per_event", "cost_amt",
    "other_allocation_amt",
)

def test_invoice_id_required_plain_string_metadata_and_field_order() -> None:
    model = schema.AdsCampaignInvoice
    field = model.model_fields["invoice_id"]
    assert get_type_hints(model)["invoice_id"] is str
    assert field.annotation is str and field.is_required()
    assert field.default_factory is None
    assert field.alias is None and field.validation_alias is None
    assert field.serialization_alias is None and field.metadata == []
    assert field.description == "该广告活动费用所属的发票编号"
    assert field.examples == ["4197018V7SL02"]
    assert tuple(model.model_fields) == FIELDS
    assert "line_number" not in model.model_fields
    assert APPROVED_IGNORED_WIRE_FIELDS == {"line_number"}

@pytest.mark.parametrize("value", [None, 0, 1, True, 1.2, [], {}, ["INVOICE"]])
def test_invoice_id_rejects_nonstring(
    value: bool | dict[str, object] | float | int | list[str] | None,
) -> None:
    with pytest.raises(ValidationError) as error:
        schema.AdsCampaignInvoice.model_validate(WIRE | {"invoice_id": value})
    assert error.value.errors(include_input=False)[0]["loc"] == ("invoice_id",)

def test_invoice_id_missing_rejected_without_default() -> None:
    data = {key: value for key, value in WIRE.items() if key != "invoice_id"}
    with pytest.raises(ValidationError) as error:
        schema.AdsCampaignInvoice.model_validate(data)
    assert error.value.errors(include_input=False)[0]["type"] == "missing"

@pytest.mark.parametrize("value", ["", " ", "  INV-A  ", "INV-A,INV-B", "0", "编号-aA-001"])
def test_plain_string_preserved_without_new_stripping_or_constraint(value: str) -> None:
    row = schema.AdsCampaignInvoice.model_validate(WIRE | {"invoice_id": value})
    assert row.invoice_id == value and type(row.invoice_id) is str

@pytest.mark.parametrize("mode", ["validation", "serialization"])
@pytest.mark.parametrize("by_alias", [False, True])
def test_json_schema_declares_required_string(mode: str, by_alias: bool) -> None:
    declared = schema.AdsCampaignInvoice.model_json_schema(mode=mode, by_alias=by_alias)
    assert "invoice_id" in declared["required"]
    assert declared["properties"]["invoice_id"] == {
        "description": "该广告活动费用所属的发票编号",
        "examples": ["4197018V7SL02"],
        "title": "Invoice Id",
        "type": "string",
    }

@pytest.mark.parametrize("items", [[], ["SYNTHETIC-SKU"], ["ONE", "TWO"]])
def test_every_existing_field_and_input_are_preserved(items: list[str]) -> None:
    raw = deepcopy(WIRE) | {"items": items}
    original = deepcopy(raw)
    wire_fields = {field.validation_alias or name for name, field in schema.AdsCampaignInvoice.model_fields.items()}
    assert set(raw) - wire_fields == APPROVED_IGNORED_WIRE_FIELDS
    model = schema.AdsCampaignInvoice.model_validate(raw)
    expected = {
        "invoice_id": raw["invoice_id"], "campaign_id": raw["campaign_id"],
        "campaign_name": raw["campaign_name"], "source": raw["origin"],
        "items": items, "ad_type": raw["ads_type"], "price_type": raw["price_type"],
        "event_count": raw["cost_event_count"], "cost_per_event": raw["cost_per_unit"],
        "cost_amt": raw["cost_amount"], "other_allocation_amt": raw["other_allocation_fee"],
        "currency_symbol": raw["currency_icon"],
    }
    assert model.model_dump() == expected
    assert model.model_dump(by_alias=True) == expected
    assert json.loads(model.model_dump_json()) == expected
    assert raw == original
    assert "line_number" not in model.model_dump()

def test_same_campaign_in_two_invoices_preserves_identity_and_counts() -> None:
    rows = [deepcopy(WIRE), deepcopy(WIRE) | {"invoice_id": "2222222B2BB22"}]
    response = {"code": 0, "message": None, "error_details": None, "data": rows,
                "request_id": "synthetic", "response_time": "2026-11-11 00:00:00", "total": 2}
    original = deepcopy(response)
    model = schema.AdsCampaignInvoices.model_validate(response)
    assert [row.invoice_id for row in model.data] == ["1111111A1AA11", "2222222B2BB22"]
    assert model.data[0].campaign_id == model.data[1].campaign_id
    assert model.response_count == model.total_count == 2
    assert model.message == "success" and model.errors == []
    assert response == original

def test_public_method_returns_invoice_id_with_no_transport_change() -> None:
    class Spy:
        def __init__(self) -> None:
            self.calls: list[tuple[tuple[object, ...], dict[str, object]]] = []

        async def _request_with_sign(self, *args: object, **kwargs: object) -> dict[str, object]:
            self.calls.append((args, kwargs))
            return {"code": 0, "data": [deepcopy(WIRE)], "total": 1,
                    "response_time": "2026-11-11 00:00:00"}

    spy = Spy()
    result = asyncio.run(FinanceAPI.AdsCampaignInvoices(
        spy, sid=1, invoice_id=["1111111A1AA11"],
    ))
    assert result.data[0].invoice_id == WIRE["invoice_id"]
    assert spy.calls == [(("POST", "/bd/profit/report/open/report/ads/invoice/campaign/list"),
                          {"body": {"invoice_id": "1111111A1AA11", "sid": 1}})]

def test_public_example_includes_the_field() -> None:
    from documentation_contract import documentation_example, validate_public_example

    _, shown = documentation_example(FinanceAPI.AdsCampaignInvoices)
    validate_public_example(shown, schema.AdsCampaignInvoices)
    assert shown["data"][0]["invoice_id"] == schema.AdsCampaignInvoice.model_fields["invoice_id"].examples[0]
    assert shown["data"][0]["campaign_id"] == schema.AdsCampaignInvoice.model_fields["campaign_id"].examples[0]
    assert shown["response_count"] == shown["total_count"] == 1


def test_approved_names_order_metadata_and_no_old_public_attributes() -> None:
    model = schema.AdsCampaignInvoice.model_validate(WIRE)
    assert tuple(model.model_dump()) == FIELDS
    assert tuple(json.loads(model.model_dump_json())) == FIELDS
    assert not hasattr(model, "allocation_amt")
    assert not hasattr(model, "currency_icon")
    assert model.currency_symbol == WIRE["currency_icon"]
    assert model.other_allocation_amt == WIRE["other_allocation_fee"]
    for _name, field in schema.AdsCampaignInvoice.model_fields.items():
        assert field.is_required() and field.default_factory is None
        assert field.description and "\n" not in field.description
        assert "\\n" not in field.description


@pytest.mark.parametrize("name", FIELDS)
def test_all_fields_keep_missing_and_null_rejection(name: str) -> None:
    field = schema.AdsCampaignInvoice.model_fields[name]
    wire_name = field.validation_alias or name
    with pytest.raises(ValidationError):
        schema.AdsCampaignInvoice.model_validate({k: v for k, v in WIRE.items() if k != wire_name})
    with pytest.raises(ValidationError):
        schema.AdsCampaignInvoice.model_validate(WIRE | {wire_name: None})


def test_values_are_not_recomputed_or_restricted_to_observed_price_types() -> None:
    model = schema.AdsCampaignInvoice.model_validate(WIRE | {
        "price_type": "SYNTHETIC-UNKNOWN", "cost_event_count": 0,
        "cost_per_unit": 1.92, "cost_amount": 110.84,
        "other_allocation_fee": -0.58,
    })
    assert model.event_count == 0
    assert model.cost_per_event == 1.92
    assert model.cost_amt == 110.84
    assert model.other_allocation_amt == -0.58
    assert model.price_type == "SYNTHETIC-UNKNOWN"


def test_invoice_reconciliation_docstring_defines_scope_and_historical_exception() -> None:
    doc = schema.AdsCampaignInvoices.__doc__
    for formula in (
        "Σ活动.cost_amt = 发票.cost_amt",
        "Σ活动.other_allocation_amt = 发票.tax_amt + 发票.other_allocation_amt",
        "Σ(活动.cost_amt + 活动.other_allocation_amt) = 发票.invoice_amt",
        "发票.invoice_amt = 发票.cost_amt + 发票.tax_amt + 发票.other_allocation_amt",
    ):
        assert formula in doc
    for boundary in (
        "同一店铺、同一发票", "AdsCampaignInvoice", "AdsInvoice",
        "全部活动明细", "先取齐各页", "筛选后的部分活动",
        "通常成立", "极少数历史记录可能不满足", "以上仅供金额核对",
    ):
        assert boundary in doc


def test_event_cost_docstring_preserves_returned_cost_as_authority() -> None:
    doc = "".join(schema.AdsCampaignInvoice.__doc__.split())
    assert "活动费用与计费事件数量、平均每次事件费用相关，但三者的计算结果可能存在差异，请以接口返回的活动费用为准。" in doc


@pytest.mark.parametrize("mode", ["validation", "serialization"])
@pytest.mark.parametrize("by_alias", [False, True])
def test_usage_descriptions_and_vcpm_sentinel_keep_aliases(mode: str, by_alias: bool) -> None:
    model = schema.AdsCampaignInvoice
    props = model.model_json_schema(mode=mode, by_alias=by_alias)["properties"]
    expected = {
        "items": ("items", "不一定包含搜索值", "顺序可能不同"),
        "event_count": ("cost_event_count", "事件单位尚不明确", "可能返回 -1"),
        "cost_per_event": ("cost_per_unit", "平均点击单价", "单价口径尚不明确"),
    }
    for public, (wire, *phrases) in expected.items():
        key = wire if mode == "validation" and by_alias else public
        for phrase in phrases:
            assert phrase in props[key]["description"]
    row = model.model_validate(WIRE | {"price_type": "vCPM", "cost_event_count": -1, "items": ["B", "A"]})
    assert row.event_count == -1
    assert row.cost_per_event == WIRE["cost_per_unit"]
    assert row.items == ["B", "A"]
