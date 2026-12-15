"""Shared income-statement expense fields and explicit ignored input; offline."""

from __future__ import annotations

from collections.abc import Awaitable
from collections.abc import Callable
from lingxingapi.base.schema import BaseResponse
from pydantic import BaseModel
from copy import deepcopy
import json
from typing import get_origin

import pytest
from pydantic import ValidationError

from lingxingapi.finance import schema

EXPENSE_FIELDS = {
    "platform_expenses": "platformExpense",
    "platform_other_fees": "totalPlatformOtherFee",
    "agl_inbound_fees_alloc": "sharedAglInboundFee",
    "send_inbound_fees_alloc": "sharedFbaSendFee",
    "fba_mcf_preferred_fees_alloc": "sharedMcfPreferredFee",
    "fba_storage_reservation_fees_alloc": "sharedStorageReservationFee",
}
METHOD_MODELS = (
    ("Sellers", schema.IncomeStatementSeller, schema.IncomeStatementSellers),
    ("Asins", schema.IncomeStatementAsin, schema.IncomeStatementAsins),
    ("ParentAsins", schema.IncomeStatementAsin, schema.IncomeStatementAsins),
    ("Mskus", schema.IncomeStatementMsku, schema.IncomeStatementMskus),
    ("Lskus", schema.IncomeStatementLsku, schema.IncomeStatementLskus),
)
IGNORED = "otherFbaTransactionFees"


def wire(model: type[BaseModel]) -> dict[str, object]:
    result = {}
    for name, info in model.model_fields.items():
        annotation = info.annotation
        if name in {"sids", "asins"} and model in {
            schema.IncomeStatementAsin,
            schema.IncomeStatementLsku,
        }:
            value = "1,2" if name == "sids" else "synthetic-one,synthetic-two"
        elif model in {schema.IncomeStatementAsin, schema.IncomeStatementMsku, schema.IncomeStatementLsku} and name in {"operator_names", "tag_ids"}:
            value = ""
        elif get_origin(annotation) is list:
            value = []
        elif name == "foreign_exchange_gain_loss_amt":
            continue  # Synthetic historical response: this wire key was absent.
        elif isinstance(annotation, type) and issubclass(annotation, (int, float)):
            value = 0
        elif name == "report_date_loc":
            value = "2026-10-20"
        elif isinstance(annotation, type) and issubclass(annotation, str):
            value = "synthetic-value"
        else:
            raise AssertionError(f"No synthetic input for {model.__name__}.{name}")
        result[info.validation_alias or name] = value
    result.update(
        {
            alias: -float(index) - 0.25
            for index, alias in enumerate(EXPENSE_FIELDS.values())
        }
    )
    return result


@pytest.mark.parametrize("name,alias", EXPENSE_FIELDS.items())
def test_expenses_are_declared_required_floats_on_shared_parent(name: str, alias: str) -> None:
    assert name in schema.IncomeStatement.__annotations__
    info = schema.IncomeStatement.model_fields[name]
    assert info.annotation is float and info.is_required()
    assert info.default_factory is None and info.validation_alias == alias
    assert len(info.examples) == 1 and type(info.examples[0]) is float
    assert (
        info.description
        and "\n" not in info.description
        and "\\n" not in info.description
    )
    for _, model, _ in METHOD_MODELS:
        assert name not in model.__annotations__
        assert model.model_fields[name].annotation is float
        assert model.model_fields[name].validation_alias == alias
        assert model.model_fields[name].is_required()


@pytest.mark.parametrize(
    "_,model,response",
    METHOD_MODELS,
    ids=lambda item: item if isinstance(item, str) else item.__name__,
)
def test_all_five_queries_parse_and_expose_shared_expenses(
    _: str,
    model: type[BaseModel],
    response: type[BaseModel],
) -> None:
    raw = wire(model)
    original = deepcopy(raw)
    parsed = model.model_validate(raw)
    for name, alias in EXPENSE_FIELDS.items():
        assert type(getattr(parsed, name)) is float
        assert getattr(parsed, name) == raw[alias]
        assert alias not in parsed.model_dump()
    result = response.model_validate(
        {
            "code": 0,
            "message": "success",
            "response_time": "2001-01-01 00:00:00",
            "data": {"records": [raw], "total": 1},
        }
    )
    assert result.data[0].model_dump() == parsed.model_dump()
    assert raw == original


@pytest.mark.parametrize(
    "_,model,response",
    METHOD_MODELS,
    ids=lambda item: item if isinstance(item, str) else item.__name__,
)
@pytest.mark.parametrize("amount", [-3299.29, 0.0, 12.5])
def test_send_inbound_rename_preserves_alias_and_signed_amount(
    _: str, model: type[BaseModel], response: type[BaseModel], amount: float
) -> None:
    raw = wire(model)
    raw["sharedFbaSendFee"] = amount
    original = deepcopy(raw)
    parsed = model.model_validate(deepcopy(raw))
    info = model.model_fields["send_inbound_fees_alloc"]
    assert info.annotation is float and info.is_required()
    assert info.validation_alias == "sharedFbaSendFee"
    assert not hasattr(parsed, "fba_send_fees_alloc")
    assert "fba_send_fees_alloc" not in model.model_fields
    for by_alias in (False, True):
        output = parsed.model_dump(by_alias=by_alias)
        assert type(output["send_inbound_fees_alloc"]) is float
        assert output["send_inbound_fees_alloc"] == amount
        assert "fba_send_fees_alloc" not in output
    for mode in ("validation", "serialization"):
        for by_alias in (False, True):
            properties = model.model_json_schema(mode=mode, by_alias=by_alias)[
                "properties"
            ]
            key = (
                "sharedFbaSendFee"
                if mode == "validation" and by_alias
                else "send_inbound_fees_alloc"
            )
            assert key in properties
            assert "fba_send_fees_alloc" not in properties
    result = response.model_validate(
        {
            "code": 0,
            "response_time": "2001-01-01 00:00:00",
            "data": {"records": [deepcopy(raw)], "total": 1},
        }
    )
    assert result.data[0].model_dump() == parsed.model_dump()
    assert raw == original


@pytest.mark.parametrize(
    "_,model,response",
    METHOD_MODELS,
    ids=lambda item: item if isinstance(item, str) else item.__name__,
)
@pytest.mark.parametrize("amount", [-12.5, 0.0, 8.75])
def test_inventory_other_fee_rename_preserves_wire_alias_and_amount(
    _: str, model: type[BaseModel], response: type[BaseModel], amount: float
) -> None:
    raw = wire(model)
    raw["sharedOtherFbaInventoryFees"] = amount
    original = deepcopy(raw)
    parsed = model.model_validate(raw)
    assert parsed.fba_inventory_other_fees_alloc == amount
    assert type(parsed.fba_inventory_other_fees_alloc) is float
    assert "other_fba_inventory_fees_alloc" not in model.model_fields
    assert not hasattr(parsed, "other_fba_inventory_fees_alloc")
    for by_alias in (False, True):
        dumped = parsed.model_dump(by_alias=by_alias)
        assert dumped["fba_inventory_other_fees_alloc"] == amount
        assert "other_fba_inventory_fees_alloc" not in dumped
        assert "sharedOtherFbaInventoryFees" not in dumped
        assert json.loads(parsed.model_dump_json(by_alias=by_alias)) == dumped
    result = response.model_validate(
        {
            "code": 0,
            "message": "success",
            "response_time": "2001-01-01 00:00:00",
            "data": {"records": [raw], "total": 1},
        }
    )
    assert result.data[0].model_dump() == parsed.model_dump()
    assert raw == original


@pytest.mark.parametrize(
    "old_name,new_name,alias",
    [
        (
            "fba_storage_fees_accr_adj",
            "fba_storage_fees_accr_reversal",
            "fbaStorageFeeAccrualDifference",
        ),
        (
            "fba_lt_storage_fees_accr_adj",
            "fba_lt_storage_fees_accr_reversal",
            "longTermStorageFeeAccrualDifference",
        ),
    ],
)
@pytest.mark.parametrize(
    "_,model,response",
    METHOD_MODELS,
    ids=lambda item: item if isinstance(item, str) else item.__name__,
)
@pytest.mark.parametrize("amount", [-12.5, 0.0, 8.75])
def test_storage_reversal_names_preserve_wire_alias_and_amount(
    old_name: str, new_name: str, alias: str, _: str, model: type[BaseModel], response: type[BaseModel], amount: float
) -> None:
    raw = wire(model)
    raw[alias] = amount
    original = deepcopy(raw)
    parsed = model.model_validate(raw)
    assert getattr(parsed, new_name) == amount
    assert type(getattr(parsed, new_name)) is float
    assert old_name not in model.model_fields
    assert not hasattr(parsed, old_name)
    for by_alias in (False, True):
        dumped = parsed.model_dump(by_alias=by_alias)
        assert dumped[new_name] == amount
        assert old_name not in dumped and alias not in dumped
        assert json.loads(parsed.model_dump_json(by_alias=by_alias)) == dumped
    result = response.model_validate(
        {
            "code": 0,
            "message": "success",
            "response_time": "2001-01-01 00:00:00",
            "data": {"records": [raw], "total": 1},
        }
    )
    assert result.data[0].model_dump() == parsed.model_dump()
    assert raw == original


@pytest.mark.parametrize("name,alias", EXPENSE_FIELDS.items())
@pytest.mark.parametrize("invalid", ["missing", "null"])
def test_new_shared_expenses_do_not_invent_defaults(name: str, alias: str, invalid: str) -> None:
    raw = wire(schema.IncomeStatement)
    if invalid == "missing":
        del raw[alias]
    else:
        raw[alias] = None
    with pytest.raises(ValidationError) as caught:
        schema.IncomeStatement.model_validate(raw)
    assert any(
        item["loc"] == (alias,) for item in caught.value.errors(include_url=False)
    )


@pytest.mark.parametrize(
    "_,model,response",
    METHOD_MODELS,
    ids=lambda item: item if isinstance(item, str) else item.__name__,
)
@pytest.mark.parametrize("ignored", ["absent", None, "", 0, -12.5, {"synthetic": True}])
def test_other_fba_transaction_fees_remain_explicitly_unmodeled(
    _: str, model: type[BaseModel], response: type[BaseModel], ignored: dict[str, bool] | float | int | str | None
) -> None:
    raw = wire(model)
    expected = model.model_validate(deepcopy(raw)).model_dump()
    if ignored != "absent":
        raw[IGNORED] = ignored
    parsed = model.model_validate(raw)
    assert parsed.model_dump() == expected
    for name, info in model.model_fields.items():
        assert name != "fba_other_transaction_fees"
        assert info.validation_alias != IGNORED
    for mode in ("validation", "serialization"):
        for by_alias in (True, False):
            assert (
                IGNORED
                not in model.model_json_schema(mode=mode, by_alias=by_alias)[
                    "properties"
                ]
            )
    assert IGNORED not in parsed.model_dump()


@pytest.mark.parametrize(
    "model", [schema.IncomeStatement, *(item[1] for item in METHOD_MODELS)]
)
def test_shared_order_and_amount_quantity_adjacency(model: type[BaseModel]) -> None:
    order = list(model.model_fields)
    assert order.index("platform_expenses") == order.index("platform_income") + 1
    assert (
        order.index("platform_other_fees")
        == order.index("amazon_shipping_charge_adj_alloc") + 1
    )
    assert (
        order.index("fba_mcf_fulfillment_fees_alloc")
        == order.index("fba_mcf_fulfillment_fees") + 1
    )
    assert (
        order.index("fba_mcf_preferred_fees_alloc")
        == order.index("fba_mcf_fulfillment_fees_alloc") + 1
    )
    cost_qty_index = order.index("cost_of_goods_qty")
    assert order[cost_qty_index - 7 : cost_qty_index] == [
        "fba_product_sales_qty",
        "fbm_product_sales_qty",
        "product_sales_qty",
        "fba_mcf_fulfillment_qty",
        "fba_reshipment_qty",
        "fbm_reshipment_qty",
        "fba_returns_saleable_qty",
    ]
    assert order[cost_qty_index + 1] == "cost_of_goods_abs_qty"
    assert (
        order.index("fba_storage_fees_alloc")
        == order.index("fba_storage_fees") + 1
    )
    assert (
        order.index("fba_lt_storage_fees_alloc")
        == order.index("fba_lt_storage_fees") + 1
    )
    assert (
        order.index("fba_storage_reservation_fees_alloc")
        == order.index("fba_storage_renewal_fees_alloc") + 1
    )
    assert (
        order.index("fba_inventory_and_inbound_services_fees")
        == order.index("fba_inventory_other_fees_alloc") + 1
    )
    assert order.index("agl_inbound_fees_alloc") + 1 == order.index(
        "send_inbound_fees_alloc"
    )
    assert order.index("send_inbound_fees_alloc") + 1 == order.index(
        "fba_international_inbound_fees_alloc"
    )
    parsed = model.model_validate(wire(model))
    assert list(parsed.model_dump()) == order
    assert list(json.loads(parsed.model_dump_json())) == order
    for mode in ("validation", "serialization"):
        for by_alias in (False, True):
            expected = (
                [model.model_fields[name].validation_alias or name for name in order]
                if mode == "validation" and by_alias
                else order
            )
            assert (
                list(
                    model.model_json_schema(mode=mode, by_alias=by_alias)["properties"]
                )
                == expected
            )


def test_new_expenses_do_not_recompute_or_change_existing_totals() -> None:
    raw = wire(schema.IncomeStatement)
    raw.update(
        platformIncome=123.5,
        platformExpense=-78.25,
        totalPlatformOtherFee=-4.75,
        sharedAglInboundFee=-6.5,
        sharedFbaSendFee=-7.5,
        totalStorageFee=-8.5,
        sharedStorageReservationFee=-9.5,
        sharedFbaIntegerernationalInboundFee=-99.5,
        totalFbaDeliveryFee=-12.5,
        sharedMcfPreferredFee=-3.5,
    )
    parsed = schema.IncomeStatement.model_validate(raw)
    assert parsed.fba_international_inbound_fees_alloc == -99.5
    assert parsed.fba_inventory_and_inbound_services_fees == -8.5
    assert parsed.fba_transaction_fees == -12.5
    assert parsed.platform_income == 123.5
    assert parsed.platform_expenses == -78.25


def test_shared_field_count_and_no_order_hook() -> None:
    assert len(schema.IncomeStatement.model_fields) == 194
    assert len(schema.IncomeStatementSeller.model_fields) == 199
    assert not hasattr(schema, "_order_income_statement_seller_expense_fields")


@pytest.mark.parametrize(
    "_,model,response",
    METHOD_MODELS,
    ids=lambda item: item if isinstance(item, str) else item.__name__,
)
def test_selling_fees_preserve_platform_fee_input_and_expose_only_new_name(
    _: str, model: type[BaseModel], response: type[BaseModel]
) -> None:
    raw = wire(model)
    raw["platformFee"] = -2918.25
    parsed = model.model_validate(raw)
    assert type(parsed.selling_fees) is float
    assert parsed.selling_fees == raw["platformFee"]
    assert "fba_selling_fees" not in model.model_fields
    assert model.model_fields["selling_fees"].validation_alias == "platformFee"
    assert model.model_fields["selling_fees"].is_required()
    for by_alias in (False, True):
        output = parsed.model_dump(by_alias=by_alias)
        assert output["selling_fees"] == raw["platformFee"]
        assert "fba_selling_fees" not in output
        assert "platformFee" not in output
    result = response.model_validate(
        {"code": 0, "data": {"records": [raw], "total": 1}}
    )
    assert result.data[0].selling_fees == raw["platformFee"]


@pytest.mark.parametrize(
    "_,model,response",
    METHOD_MODELS,
    ids=lambda item: item if isinstance(item, str) else item.__name__,
)
def test_customer_return_fee_names_keep_separate_original_aliases(
    _: str, model: type[BaseModel], response: type[BaseModel]
) -> None:
    raw = wire(model)
    raw["sharedFbaCustomerReturnFee"] = -1.25
    raw["sharedFbaTransactionCustomerReturnFee"] = -11.8
    parsed = model.model_validate(raw)
    assert parsed.fba_customer_return_processing_fees_alloc == -1.25
    assert parsed.fba_customer_return_logistics_fees_alloc == -11.8
    for name, alias in (
        (
            "fba_customer_return_processing_fees_alloc",
            "sharedFbaCustomerReturnFee",
        ),
        (
            "fba_customer_return_logistics_fees_alloc",
            "sharedFbaTransactionCustomerReturnFee",
        ),
    ):
        assert model.model_fields[name].annotation is float
        assert model.model_fields[name].validation_alias == alias
        assert model.model_fields[name].is_required()
        for by_alias in (False, True):
            output = parsed.model_dump(by_alias=by_alias)
            assert output[name] == raw[alias]
            assert "fba_customer_return_fees_alloc" not in output
            assert "fba_transaction_return_fees_alloc" not in output
    result = response.model_validate(
        {"code": 0, "data": {"records": [raw], "total": 1}}
    )
    assert result.data[0].model_dump() == parsed.model_dump()


@pytest.mark.parametrize(
    "_,model,response",
    METHOD_MODELS,
    ids=lambda item: item if isinstance(item, str) else item.__name__,
)
@pytest.mark.parametrize("amount", [-679.97, 0.0, 5.25])
def test_promotion_subscription_name_preserves_alias_and_original_subtotal(
    _: str, model: type[BaseModel], response: type[BaseModel], amount: float
) -> None:
    raw = wire(model)
    raw["promotionFee"] = amount
    original = deepcopy(raw)
    parsed = model.model_validate(deepcopy(raw))
    info = model.model_fields["promotion_and_subscription_fees"]
    assert info.annotation is float and info.is_required()
    assert info.validation_alias == "promotionFee"
    assert "promotion_fees" not in model.model_fields
    assert not hasattr(parsed, "promotion_fees")
    assert "custom_promotion_fees" in model.model_fields
    for by_alias in (False, True):
        output = parsed.model_dump(by_alias=by_alias)
        assert type(output["promotion_and_subscription_fees"]) is float
        assert output["promotion_and_subscription_fees"] == amount
        assert "promotion_fees" not in output
        assert "promotionFee" not in output
        assert json.loads(parsed.model_dump_json(by_alias=by_alias)) == output
    for mode in ("validation", "serialization"):
        for by_alias in (False, True):
            properties = model.model_json_schema(mode=mode, by_alias=by_alias)[
                "properties"
            ]
            key = (
                "promotionFee"
                if mode == "validation" and by_alias
                else "promotion_and_subscription_fees"
            )
            assert key in properties and "promotion_fees" not in properties
    result = response.model_validate(
        {
            "code": 0,
            "response_time": "2001-01-01 00:00:00",
            "data": {"records": [deepcopy(raw)], "total": 1},
        }
    )
    assert result.data[0].model_dump() == parsed.model_dump()
    assert raw == original


@pytest.mark.parametrize("_,model,response", METHOD_MODELS)
@pytest.mark.parametrize("value,expected", [
    ("2026-10", "2026-10-01"),
    ("2026-10-27", "2026-10-27"),
    ("2026-11-22", "2026-11-22"),
    ("2024-02-29", "2024-02-29"),
    ("2026-02-30", "2026-02-28"),
    ("2026-13", "2026-12-01"),
])
def test_report_date_uses_rstimes_rules(
    _: str,
    model: type[BaseModel],
    response: type[BaseModel],
    value: str,
    expected: str,
) -> None:
    raw = wire(model)
    raw["postedDateLocale"] = value
    for alias in ("postedDateDayLocale", "minPostedDateDayLocale", "maxPostedDateDayLocale"):
        raw[alias] = None
    original = deepcopy(raw)
    parsed = model.model_validate(raw)
    assert parsed.report_date_loc == expected
    assert parsed.report_time_loc == parsed.report_start_time_loc == parsed.report_end_time_loc == ""
    result = response.model_validate({
        "code": 0, "message": "success", "response_time": "2001-01-01 00:00:00",
        "data": {"records": [raw], "total": 1},
    })
    assert result.data[0].model_dump() == parsed.model_dump()
    assert raw == original


@pytest.mark.parametrize("_,model,response", METHOD_MODELS)
@pytest.mark.parametrize("value,error_type", [(None, "string_type"), (202610, "string_type"), ("", "value_error"), ("not-a-date", "value_error"), ("2026-00", "value_error")])
def test_report_date_rejects_unparseable_values(
    _: str,
    model: type[BaseModel],
    response: type[BaseModel],
    value: int | str | None,
    error_type: str,
) -> None:
    raw = wire(model)
    raw["postedDateLocale"] = value
    with pytest.raises(ValidationError) as exc:
        model.model_validate(raw)
    assert [(e["loc"], e["type"]) for e in exc.value.errors()] == [(('postedDateLocale',), error_type)]


@pytest.mark.parametrize("_,model,response", METHOD_MODELS)
def test_report_time_fields_remain_required(_: str, model: type[BaseModel], response: type[BaseModel]) -> None:
    for alias in ("postedDateDayLocale", "minPostedDateDayLocale", "maxPostedDateDayLocale", "postedDateLocale"):
        raw = wire(model)
        del raw[alias]
        with pytest.raises(ValidationError) as exc:
            model.model_validate(raw)
        assert [(e["loc"], e["type"]) for e in exc.value.errors()] == [((alias,), "missing")]


@pytest.mark.parametrize("_,model,response", METHOD_MODELS)
def test_custom_other_fee_reads_wire_keys_and_keeps_public_output(
    _: str,
    model: type[BaseModel],
    response: type[BaseModel],
) -> None:
    raw = wire(model)
    raw["otherFeeStr"] = [{"otherFeeTypeId": 1170, "otherFeeName": "测试费7+8", "feeAllocation": -8.01}]
    original = deepcopy(raw)
    parsed = model.model_validate(raw)
    expected = {"fee_id": 1170, "fee_name": "测试费7+8", "fee_amt": -8.01}
    assert parsed.model_dump()["custom_other_fees"] == [expected]
    assert parsed.model_dump(by_alias=True)["custom_other_fees"] == [expected]
    assert raw == original


@pytest.mark.parametrize("name,alias", [("fee_id", "otherFeeTypeId"), ("fee_name", "otherFeeName"), ("fee_amt", "feeAllocation")])
def test_custom_other_fee_requires_wire_keys_and_does_not_fall_back(name: str, alias: str) -> None:
    raw: dict[str, int | str | float] = {"otherFeeTypeId": 1170, "otherFeeName": "测试费7+8", "feeAllocation": -8.01}
    assert schema.CustomOtherFee.model_fields[name].validation_alias == alias
    value = raw.pop(alias)
    for missing in (raw, {**raw, name: value}):
        with pytest.raises(ValidationError) as exc:
            schema.CustomOtherFee.model_validate(missing)
        assert [(e["loc"], e["type"]) for e in exc.value.errors()] == [((alias,), "missing")]
    for invalid in ({**raw, alias: None}, {**raw, alias: None, name: value}):
        with pytest.raises(ValidationError) as exc:
            schema.CustomOtherFee.model_validate(invalid)
        assert [e["loc"] for e in exc.value.errors()] == [(alias,)]


@pytest.mark.parametrize("_,model,response", METHOD_MODELS)
@pytest.mark.parametrize("value", [None, []])
def test_custom_other_fee_empty_behavior_is_preserved(
    _: str,
    model: type[BaseModel],
    response: type[BaseModel],
    value: list[object] | None,
) -> None:
    raw = wire(model)
    raw["otherFeeStr"] = value
    assert model.model_validate(raw).custom_other_fees == []


@pytest.mark.parametrize("_,model,response", METHOD_MODELS)
@pytest.mark.parametrize("name,alias", [
    ("receivables_deductions_alloc", "sharedReceivablesDeductions"),
    ("amazon_shipping_charge_adj_alloc", "sharedAmazonShippingChargeAdjustments"),
])
@pytest.mark.parametrize("raw,expected", [(None, 0.0), ("", 0.0), (-12.5, -12.5), (3.25, 3.25)])
def test_shared_nullable_fee_inputs_preserve_subtotal(
    _: str,
    model: type[BaseModel],
    response: type[BaseModel],
    name: str,
    alias: str,
    raw: float | str | None,
    expected: float,
) -> None:
    payload = wire(model)
    payload[alias] = raw
    payload["totalPlatformOtherFee"] = -98.75
    result = model.model_validate(payload)
    assert getattr(result, name) == expected
    assert type(getattr(result, name)) is float
    assert result.platform_other_fees == -98.75
    assert result.model_dump()[name] == expected
    assert model.model_fields[name].is_required()
    del payload[alias]
    with pytest.raises(ValidationError) as exc:
        model.model_validate(payload)
    assert any(e["loc"] == (alias,) and e["type"] == "missing" for e in exc.value.errors())
    payload[alias] = "not-a-number"
    with pytest.raises(ValidationError) as exc:
        model.model_validate(payload)
    assert any(e["loc"] == (alias,) and e["type"] == "float_parsing" for e in exc.value.errors())


@pytest.mark.parametrize("raw,expected", [(None, []), ("", []), (" 12, 7,12 ", [12, 7, 12])])
def test_asin_tag_ids_list_conversion(raw: str | None, expected: list[int]) -> None:
    payload = wire(schema.IncomeStatementAsin)
    payload["listingTagIds"] = raw
    result = schema.IncomeStatementAsin.model_validate(payload)
    assert result.tag_ids == expected
    assert result.model_dump()["tag_ids"] == expected
    assert result.operator_names == []
    assert payload["principalRealname"] == ""
    assert schema.IncomeStatementAsin.model_fields["tag_ids"].is_required()
    del payload["listingTagIds"]
    with pytest.raises(ValidationError) as exc:
        schema.IncomeStatementAsin.model_validate(payload)
    assert any(e["loc"] == ("listingTagIds",) and e["type"] == "missing" for e in exc.value.errors())


@pytest.mark.parametrize("raw", ["12,,7", "bad", "12, ", " ", "1.5"])
def test_asin_tag_ids_invalid_items_are_not_dropped(raw: str) -> None:
    payload = wire(schema.IncomeStatementAsin)
    payload["listingTagIds"] = raw
    with pytest.raises(ValidationError):
        schema.IncomeStatementAsin.model_validate(payload)


@pytest.mark.parametrize("raw,expected", [(None, []), ("", []), ("  ", ["  "]), ("白小白, 黑小黑,白小白", ["白小白", " 黑小黑", "白小白"])])
def test_asin_operator_names_list_conversion(raw: str | None, expected: list[str]) -> None:
    payload = wire(schema.IncomeStatementAsin)
    payload["principalRealname"] = raw
    result = schema.IncomeStatementAsin.model_validate(payload)
    assert result.operator_names == expected
    assert result.model_dump()["operator_names"] == expected
    del payload["principalRealname"]
    with pytest.raises(ValidationError) as exc:
        schema.IncomeStatementAsin.model_validate(payload)
    assert any(e["loc"] == ("principalRealname",) and e["type"] == "missing" for e in exc.value.errors())


@pytest.mark.parametrize("alias", ["sids", "asins", "principalRealname", "listingTagIds"])
@pytest.mark.parametrize("raw", [[], [1], 12])
def test_asin_csv_validator_rejects_non_string_inputs(alias: str, raw: int | list[int]) -> None:
    payload = wire(schema.IncomeStatementAsin)
    payload[alias] = raw
    with pytest.raises(AttributeError):
        schema.IncomeStatementAsin.model_validate(payload)


@pytest.mark.parametrize("field,alias", [("sids", "sids"), ("asins", "asins"), ("operator_names", "principalRealname"), ("tag_ids", "listingTagIds")])
@pytest.mark.parametrize("raw", [None, ""])
def test_asin_csv_shared_empty_and_required_contract(field: str, alias: str, raw: str | None) -> None:
    payload = wire(schema.IncomeStatementAsin)
    payload[alias] = raw
    assert getattr(schema.IncomeStatementAsin.model_validate(payload), field) == []
    del payload[alias]
    with pytest.raises(ValidationError) as exc:
        schema.IncomeStatementAsin.model_validate(payload)
    assert any(e["loc"] == (alias,) and e["type"] == "missing" for e in exc.value.errors())


# MSKU-only exchange rate; synthetic input, no provider requests.
def test_msku_exchange_rate_contract() -> None:
    info = schema.IncomeStatementMsku.model_fields["exchange_rate"]
    assert info.annotation is float
    assert info.is_required() and info.default_factory is None
    assert info.validation_alias == "exchangeRate"
    assert info.examples == [1.0] and type(info.examples[0]) is float
    for model in (schema.IncomeStatement, schema.IncomeStatementSeller,
                  schema.IncomeStatementAsin, schema.IncomeStatementLsku):
        assert "exchange_rate" not in model.model_fields
    doc = schema.IncomeStatementMsku.model_json_schema()
    assert "exchangeRate" in doc["required"]
    assert doc["properties"]["exchangeRate"]["type"] == "number"


@pytest.mark.parametrize("value", [1.0, 7.25, 0.0, -1.25])
def test_msku_exchange_rate_keeps_float_value_and_public_output(value: float) -> None:
    raw = wire(schema.IncomeStatementMsku)
    raw["exchangeRate"] = value
    result = schema.IncomeStatementMsku.model_validate(raw)
    assert result.exchange_rate == value
    assert type(result.exchange_rate) is float
    for by_alias in (False, True):
        dumped = result.model_dump(by_alias=by_alias)
        assert dumped["exchange_rate"] == value
        assert "exchangeRate" not in dumped
    assert json.loads(result.model_dump_json())["exchange_rate"] == value


@pytest.mark.parametrize("mode", ["missing", "null", "invalid"])
def test_msku_exchange_rate_rejects_missing_null_and_invalid(mode: str) -> None:
    raw = wire(schema.IncomeStatementMsku)
    if mode == "missing":
        raw.pop("exchangeRate")
    else:
        raw["exchangeRate"] = None if mode == "null" else "not-a-rate"
    with pytest.raises(ValidationError) as caught:
        schema.IncomeStatementMsku.model_validate(raw)
    assert {e["loc"] for e in caught.value.errors()} == {("exchangeRate",)}


MSKU_COST_DETAILS = {
    "purchase_cost_details": "cgPriceDetails",
    "first_mile_cost_details": "cgTransportCostsDetails",
    "other_cost_details": "cgOtherCostsDetails",
}


@pytest.mark.parametrize("name,alias", MSKU_COST_DETAILS.items())
def test_msku_cost_details_required_local_field(name: str, alias: str) -> None:
    info = schema.IncomeStatementMsku.model_fields[name]
    assert info.is_required() and info.default_factory is None
    assert info.validation_alias == alias
    assert len(info.examples) == 1 and type(info.examples[0]) is str
    for model in (schema.IncomeStatement, schema.IncomeStatementSeller,
                  schema.IncomeStatementAsin, schema.IncomeStatementLsku):
        assert name not in model.model_fields
    doc = schema.IncomeStatementMsku.model_json_schema()
    assert alias in doc["required"]
    assert doc["properties"][alias]["type"] == "string"


@pytest.mark.parametrize("name,alias", MSKU_COST_DETAILS.items())
@pytest.mark.parametrize("value", [None, "", "null,", " null, ", '[{"quantity":-1,"amount":-2.5}]', "not-json"])
def test_msku_cost_details_keep_opaque_string(name: str, alias: str, value: str | None) -> None:
    raw = wire(schema.IncomeStatementMsku)
    raw[alias] = value
    result = schema.IncomeStatementMsku.model_validate(raw)
    expected = "" if value is None else value
    assert getattr(result, name) == expected
    assert type(getattr(result, name)) is str
    for by_alias in (False, True):
        assert result.model_dump(by_alias=by_alias)[name] == expected
    assert json.loads(result.model_dump_json())[name] == expected


@pytest.mark.parametrize("name,alias", MSKU_COST_DETAILS.items())
def test_msku_cost_details_missing_still_rejected(name: str, alias: str) -> None:
    raw = wire(schema.IncomeStatementMsku)
    raw.pop(alias)
    with pytest.raises(ValidationError) as caught:
        schema.IncomeStatementMsku.model_validate(raw)
    assert {e["loc"] for e in caught.value.errors()} == {(alias,)}


@pytest.mark.parametrize("name,alias", MSKU_COST_DETAILS.items())
@pytest.mark.parametrize("value", [[], {}, 1])
def test_msku_cost_details_does_not_parse_or_coerce_containers(
    name: str,
    alias: str,
    value: dict[str, object] | int | list[object],
) -> None:
    raw = wire(schema.IncomeStatementMsku)
    raw[alias] = value
    with pytest.raises(ValidationError):
        schema.IncomeStatementMsku.model_validate(raw)


@pytest.mark.parametrize("name,alias", [
    ("operator_names", "principalRealname"), ("tag_ids", "listingTagIds"),
])
@pytest.mark.parametrize("value", [None, ""])
def test_msku_comma_fields_empty(name: str, alias: str, value: str | None) -> None:
    raw = wire(schema.IncomeStatementMsku)
    raw[alias] = value
    assert getattr(schema.IncomeStatementMsku.model_validate(raw), name) == []


@pytest.mark.parametrize("value,expected", [
    ("白小白,黑小黑,白小白", ["白小白", "黑小黑", "白小白"]),
    (" 白小白 ,黑小黑", [" 白小白 ", "黑小黑"]),
    (" ", [" "]), (",", ["", ""]),
])
def test_msku_operator_names_split_without_strip(value: str, expected: list[str]) -> None:
    raw = wire(schema.IncomeStatementMsku)
    raw["principalRealname"] = value
    assert schema.IncomeStatementMsku.model_validate(raw).operator_names == expected


@pytest.mark.parametrize("value,expected", [
    ("10001,10002,10001", [10001, 10002, 10001]),
    (" 10001 ,10002", [10001, 10002]),
    ("001,0,-1", [1, 0, -1]),
])
def test_msku_tag_ids_uses_pydantic_integer_validation(value: str, expected: list[int]) -> None:
    raw = wire(schema.IncomeStatementMsku)
    raw["listingTagIds"] = value
    assert schema.IncomeStatementMsku.model_validate(raw).tag_ids == expected


@pytest.mark.parametrize("value", [" ", ",", "10001,", "invalid", "1.5"])
def test_msku_tag_ids_invalid_parts_not_dropped(value: str) -> None:
    raw = wire(schema.IncomeStatementMsku)
    raw["listingTagIds"] = value
    with pytest.raises(ValidationError):
        schema.IncomeStatementMsku.model_validate(raw)


@pytest.mark.parametrize("alias", ["principalRealname", "listingTagIds"])
def test_msku_comma_fields_missing_required(alias: str) -> None:
    raw = wire(schema.IncomeStatementMsku)
    raw.pop(alias)
    with pytest.raises(ValidationError) as caught:
        schema.IncomeStatementMsku.model_validate(raw)
    assert {e["loc"] for e in caught.value.errors()} == {(alias,)}


@pytest.mark.parametrize("alias", ["principalRealname", "listingTagIds"])
@pytest.mark.parametrize("value", [[], ["10001"]])
def test_msku_comma_fields_do_not_accept_preparsed_lists(alias: str, value: list[str]) -> None:
    raw = wire(schema.IncomeStatementMsku)
    raw[alias] = value
    with pytest.raises(AttributeError):
        schema.IncomeStatementMsku.model_validate(raw)


def test_msku_comma_validator_matches_asin_exact_body() -> None:
    import ast
    import inspect
    import textwrap
    def body(function: Callable[..., Awaitable[BaseResponse]]) -> list[str]:
        node = ast.parse(textwrap.dedent(inspect.getsource(function))).body[0]
        return [ast.dump(item, include_attributes=False) for item in node.body]
    assert body(schema.IncomeStatementMsku._validate_comma_separated_fields) == body(
        schema.IncomeStatementAsin._validate_comma_separated_fields
    )
    for name, expected in (("operator_names", list[str]), ("tag_ids", list[int])):
        info = schema.IncomeStatementMsku.model_fields[name]
        assert info.annotation == expected and info.is_required()


@pytest.mark.parametrize("field,alias", [
    ("sids", "sids"), ("asins", "asins"),
    ("operator_names", "principalRealname"), ("tag_ids", "listingTagIds"),
])
@pytest.mark.parametrize("value", [None, ""])
def test_lsku_csv_empty_and_required(field: str, alias: str, value: str | None) -> None:
    raw = wire(schema.IncomeStatementLsku)
    raw[alias] = value
    assert getattr(schema.IncomeStatementLsku.model_validate(raw), field) == []
    del raw[alias]
    with pytest.raises(ValidationError):
        schema.IncomeStatementLsku.model_validate(raw)
    assert schema.IncomeStatementLsku.model_fields[field].is_required()


@pytest.mark.parametrize("alias", ["sids", "asins", "principalRealname", "listingTagIds"])
@pytest.mark.parametrize("value", [[], ["1"], 123])
def test_lsku_csv_rejects_non_string_input(alias: str, value: int | list[str]) -> None:
    raw = wire(schema.IncomeStatementLsku)
    raw[alias] = value
    with pytest.raises(AttributeError):
        schema.IncomeStatementLsku.model_validate(raw)


@pytest.mark.parametrize("field,alias,value,expected", [
    ("operator_names", "principalRealname", "白小白,黑小黑,白小白", ["白小白", "黑小黑", "白小白"]),
    ("operator_names", "principalRealname", " 白小白 ,", [" 白小白 ", ""]),
    ("asins", "asins", " A ,A", [" A ", "A"]),
    ("tag_ids", "listingTagIds", "10001,10002,10001", [10001, 10002, 10001]),
    ("tag_ids", "listingTagIds", " 10001 ,2", [10001, 2]),
    ("sids", "sids", "1,2,1", [1, 2, 1]),
])
def test_lsku_csv_order_duplicates_and_whitespace(
    field: str,
    alias: str,
    value: str,
    expected: list[int | str],
) -> None:
    raw = wire(schema.IncomeStatementLsku)
    raw[alias] = value
    result = schema.IncomeStatementLsku.model_validate(raw)
    assert getattr(result, field) == expected
    assert result.model_dump()[field] == expected


@pytest.mark.parametrize("alias", ["sids", "listingTagIds"])
@pytest.mark.parametrize("value", ["1,,2", "1,invalid", " ", "1,1.5"])
def test_lsku_integer_csv_invalid_items_not_dropped(alias: str, value: str) -> None:
    raw = wire(schema.IncomeStatementLsku)
    raw[alias] = value
    with pytest.raises(ValidationError):
        schema.IncomeStatementLsku.model_validate(raw)


def test_foreign_exchange_gain_loss_through_all_five_public_queries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import asyncio
    from importlib import import_module

    from lingxingapi import API
    from test_bearer_auth import APP_ID, TOKEN, assert_signed_send, capture_transport

    field = "foreign_exchange_gain_loss_amt"
    alias = "exchangeGainLoss"
    names = list(schema.IncomeStatement.model_fields)
    index = names.index("roi")
    assert names[index + 1:index + 3] == [field, "fba_reshipment_returned_qty"]
    info = schema.IncomeStatement.model_fields[field]
    from lingxingapi.fields import FloatOrNone2Zero

    assert info.rebuild_annotation() == FloatOrNone2Zero and info.default == 0.0
    assert info.validation_alias == alias and info.examples == [0.0]
    stems = ("sellers", "asins", "parent_asins", "mskus", "lskus")
    wire_amounts = [None, "", 0.0, -19.5, 12.25]
    amounts = [0.0, 0.0, 0.0, 0.0, -19.5, 12.25]

    async def run() -> None:
        async with API(APP_ID, "synthetic-income-statement-fx-secret") as client:
            client._state.access_token = TOKEN
            for (method, _, response), stem in zip(METHOD_MODELS, stems, strict=True):
                contract = import_module(f"finance_income_statement_{stem}_contract")
                tests = import_module(f"test_finance_income_statement_{stem}_contract")
                raw = tests.complete()
                page = raw["data"]
                seed = page["records"][0]
                rows = [deepcopy(seed) for _ in amounts]
                rows[0].pop(alias, None)
                for row, amount in zip(rows[1:], wire_amounts, strict=True):
                    row[alias] = amount
                page.update(records=rows, total=len(rows))
                original = deepcopy(raw)

                with monkeypatch.context() as patch:
                    sends = capture_transport(patch, lambda _, raw=raw: raw)
                    parsed = await getattr(client.finance, "IncomeStatement" + method)(
                        "2026-10-01", "2026-10-02",
                    )
                assert len(sends) == 1
                assert_signed_send(client, sends[0], TOKEN)
                validated = getattr(contract, f"validate_income_statement_{stem}_response")(raw)
                assert type(parsed) is response and raw == original
                assert [getattr(row, field) for row in parsed.data] == amounts
                assert [getattr(row, field) for row in validated.data] == amounts
                assert [type(getattr(row, field)) for row in parsed.data] == [type(value) for value in amounts]
                assert all(alias not in row for row in parsed.model_dump()["data"])
                assert [row[field] for row in json.loads(parsed.model_dump_json())["data"]] == amounts

    asyncio.run(run())
