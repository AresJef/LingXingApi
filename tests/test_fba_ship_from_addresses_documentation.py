"""Static examples are frozen at authoring; current complete fixtures have separate checks."""
from __future__ import annotations

from lingxingapi.base.api import _JSONValue
import ast
import json
from pathlib import Path

from documentation_contract import documentation_example, validate_public_example
from lingxingapi.fba import param, schema
from lingxingapi.fba.api import FbaAPI

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = Path(__file__).parent / "fixtures/documentation/fba_ship_from_addresses.json"


def public_examples() -> _JSONValue | dict[str, object]:
    return json.loads(EXAMPLES.read_bytes())


def test_static_api_output_and_call_use_qualified_default_dump() -> None:
    record = public_examples()
    call, output = documentation_example(FbaAPI.ShipFromAddresses)
    assert output == record["public_output"]
    assert validate_public_example(output, schema.ShipFromAddresses) == output
    assert {arg.arg: ast.literal_eval(arg.value) for arg in call.keywords} == {
        "search_field": "alias_name", "search_value": "示例示例示名", "offset": 0, "length": 2,
    }
    assert len(output["data"]) == output["response_count"] == output["total_count"] == 1
    assert len(output["data"][0]) == 18 and "type" not in output["data"][0]


def test_eighteen_required_fields_and_root_data_keep_static_examples() -> None:
    record = public_examples()
    for name, field in schema.ShipFromAddress.model_fields.items():
        assert field.is_required() and field.description
        assert field.examples == [record["public_output"]["data"][0][name]]
    data = schema.ShipFromAddresses.model_fields["data"]
    assert data.is_required() and data.examples == [record["public_output"]["data"]]
    assert "address_type" not in schema.ShipFromAddress.model_fields


def test_parameter_examples_do_not_change_none_defaults_or_alias() -> None:
    record = public_examples()
    assert record["owned_fields"] == 22
    for name in ("sids", "search_field", "search_value"):
        field = param.ShipFromAddresses.model_fields[name]
        assert not field.is_required() and field.default is None
        assert field.examples == [record["parameter_examples"][name]]
    assert param.ShipFromAddresses.model_fields["sids"].alias == "sid"
    for name in ("offset", "length"):
        field = param.ShipFromAddresses.model_fields[name]
        assert not field.is_required() and field.default is None
