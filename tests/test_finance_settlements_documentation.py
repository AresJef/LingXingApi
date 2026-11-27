"""Static public model examples are separate from mutable current provenance."""

from __future__ import annotations
from pydantic import BaseModel
from copy import deepcopy
import inspect
from pydantic import TypeAdapter
from lingxingapi.finance import schema, param
from lingxingapi.finance.api import FinanceAPI
from documentation_contract import (
    documentation_example,
    validate_field_examples,
    validate_output_structure,
)
from finance_settlements_contract import validate_settlements_output
import pytest


@pytest.mark.parametrize(
    "model",
    [
        schema.SettlementIncome,
        schema.SettlementRefund,
        schema.SettlementExpense,
        schema.SettlementTransfer,
        schema.SettlementReconciliation,
        schema.SettlementAccountInfo,
        schema.Settlement,
    ],
)
def test_all_business_examples_have_exact_public_types(model: type[BaseModel]) -> None:
    validate_field_examples(model)


def test_method_example_uses_google_docs_and_unchanged_two_layer_output() -> None:
    call, shown = documentation_example(FinanceAPI.Settlements)
    validate_output_structure(shown, schema.Settlements)
    assert (
        len(shown["data"]) == 1
        and shown["response_count"] == 200
        and shown["total_count"] == 1752
    )
    short = deepcopy(shown)
    short["response_count"] = 1
    validate_settlements_output(short)
    doc = inspect.getdoc(FinanceAPI.Settlements)
    assert all(
        k in doc
        for k in (
            "## Docs",
            "Args:",
            "Returns:",
            "finance.schema.Settlements",
            "settlementSummaryList/",
        )
    )
    assert schema.Settlements.model_fields["data"].examples == [shown["data"]]


def test_parameter_examples_and_none_omission_match_actual_contract() -> None:
    values = {
        name: f.examples[0]
        for name, f in param.Settlements.model_fields.items()
        if f.examples
    }
    parsed = param.Settlements.model_validate(values)
    assert parsed.start_date and parsed.date_type == 0
    assert isinstance(parsed.search_value, list)
    assert "searchValue" not in param.Settlements.model_validate_params(
        {
            "start_date": "2026-11-01",
            "end_date": "2026-11-05",
            "date_type": 0,
            "search_value": None,
        }
    )
