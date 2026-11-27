"""Transactions static public examples, approved schema and current parameter docs."""

from __future__ import annotations

import ast
from copy import deepcopy
import inspect
import json
from typing import get_type_hints

from lingxingapi.finance import param, schema
from lingxingapi.finance.api import FinanceAPI
from documentation_contract import (
    documentation_example,
    validate_field_examples,
    validate_output_structure,
)
from finance_transactions_contract import validate_transactions_output


def test_detail_examples_are_single_values_of_exact_public_output_types() -> None:
    shown = validate_field_examples(schema.Transaction)
    assert len(shown) == 64
    assert type(shown["amount"]) is float
    for name in (
        "record_id",
        "settlement_id",
        "order_item_id",
        "removal_shipment_item_id",
    ):
        assert type(shown[name]) is int


def test_response_data_example_is_one_complete_public_detail() -> None:
    field = schema.Transactions.model_fields["data"]
    assert field.description and len(field.examples) == 1
    assert len(field.examples[0]) == 1
    assert set(field.examples[0][0]) == set(schema.Transaction.model_fields)


def test_method_uses_actual_call_complete_two_layers_and_current_names() -> None:
    call, shown = documentation_example(FinanceAPI.Transactions)
    validate_output_structure(shown, schema.Transactions)
    assert isinstance(shown["data"], list) and len(shown["data"]) == 1
    assert set(shown["data"][0]) == set(schema.Transaction.model_fields)
    assert shown["response_count"] == 2 and shown["total_count"] == 5
    # Only the shown list is shortened; validate the representative separately
    # without changing the documented full-page counters.
    representative = deepcopy(shown)
    representative["response_count"] = 1
    validate_transactions_output(representative)
    doc = inspect.getdoc(FinanceAPI.Transactions)
    assert (
        "## Docs" in doc and "Args:" in doc and "Returns:" in doc and "Examples:" in doc
    )
    assert doc.count(".. code-block:: python") == 2
    assert "finance.schema.Transactions" in doc
    assert (
        "https://apidoc.lingxing.com/new/api-docs/Finance/settlementTransactionList/"
        in doc
    )
    assert get_type_hints(FinanceAPI.Transactions)["return"] is schema.Transactions


def test_parameter_examples_are_single_legal_values_and_none_still_omits() -> None:
    values = {}
    for name, field in param.Transactions.model_fields.items():
        assert field.description and len(field.examples) == 1
        assert "\n" not in field.description and "\\n" not in field.description
        values[name] = field.examples[0]
    json.dumps(values)
    parsed = param.Transactions.model_validate(values)
    assert parsed.model_dump() == values
    assert param.Transactions.model_validate_params({}) == {}
