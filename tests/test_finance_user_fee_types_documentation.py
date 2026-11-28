"""Public examples retain all fields and the endpoint's original no-argument call."""
from __future__ import annotations

import inspect
from typing import get_args, get_type_hints

from pydantic import AliasChoices

from documentation_contract import documentation_example, validate_documentation, validate_field_examples
from lingxingapi.fields import ResponseMessage
from lingxingapi.finance.api import FinanceAPI
from lingxingapi.finance.schema import UserFeeType, UserFeeTypes
from lingxingapi.finance import schema


def test_api_example_matches_public_model_and_has_no_business_parameters() -> None:
    call, shown = documentation_example(FinanceAPI.UserFeeTypes)
    assert not call.args and not call.keywords
    assert list(inspect.signature(FinanceAPI.UserFeeTypes).parameters) == ["self"]
    validate_documentation(FinanceAPI.UserFeeTypes, UserFeeTypes)
    assert len(shown["data"]) == shown["response_count"] == shown["total_count"] == 1
    assert shown["message"] == "操作成功" and shown["data"][0]["seq"] == 0


def test_business_field_examples_keep_required_fields_and_aliases() -> None:
    validate_field_examples(UserFeeType)
    assert all(field.is_required() for field in UserFeeType.model_fields.values())
    assert {name: field.validation_alias for name, field in UserFeeType.model_fields.items()} == {
        "seq": "sort", "fee_type_id": "id", "fee_type_name": "name", "fpoft_id": None,
    }
    hints = get_type_hints(UserFeeType)
    assert {key: hints[key] for key in UserFeeType.model_fields} == {
        "seq": int, "fee_type_id": int, "fee_type_name": str, "fpoft_id": str,
    }


def test_local_message_field_preserves_type_default_and_priority() -> None:
    field = UserFeeTypes.model_fields["message"]
    assert field.annotation is str and field.rebuild_annotation() == ResponseMessage
    assert field.default == "success" and not field.is_required()
    assert isinstance(field.validation_alias, AliasChoices)
    assert field.validation_alias.choices == ["message", "msg"]
    _, shown = documentation_example(FinanceAPI.UserFeeTypes)
    assert UserFeeTypes.model_fields["data"].examples == [shown["data"]]


def test_gradual_annotations_preserve_existing_same_named_invoice_item_binding() -> None:
    """A module-wide future import must not turn the existing item into its response class."""
    item = get_args(get_type_hints(schema.AdsInvoices)["data"])[0]
    assert item is not schema.AdsInvoices
    assert schema.AdsInvoices.model_fields["data"].annotation == list[item]
    assert "invoice_id" in item.model_fields and "data" not in item.model_fields
