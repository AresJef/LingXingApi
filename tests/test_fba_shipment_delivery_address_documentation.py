"""Static qualified documentation provenance; current fixtures are validated separately."""

from __future__ import annotations

from lingxingapi.base.api import _JSONValue
from pathlib import Path
import ast
import inspect
import json

from documentation_contract import documentation_example
from lingxingapi.fba import param, schema
from lingxingapi.fba.api import FbaAPI

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = Path(__file__).parent / "fixtures/documentation/fba_shipment_delivery_address.json"


def public_examples() -> _JSONValue | dict[str, object]:
    return json.loads(EXAMPLES.read_bytes())


def test_api_example_uses_complete_default_public_output_from_qualified_source() -> None:
    record = public_examples()
    call, output = documentation_example(FbaAPI.ShipmentDeliveryAddress)
    assert output == record["public_output"]
    assert isinstance(call, ast.Call) and call.func.attr == "ShipmentDeliveryAddress"
    assert "print(result.model_dump())" in inspect.getdoc(FbaAPI.ShipmentDeliveryAddress)
    assert output["response_count"] == output["total_count"] == 1 and len(output["data"]) == 6


def test_all_eight_own_fields_have_exact_sourced_examples_and_keep_required() -> None:
    record = public_examples()
    for name, field in schema.ShipmentDeliveryAddress.model_fields.items():
        assert field.is_required() and field.description and field.examples == [record["public_output"]["data"][name]]
    assert schema.ShipmentDeliveryAddressData.model_fields["data"].examples == [record["public_output"]["data"]]
    assert param.ShipmentDeliveryAddress.model_fields["id"].examples == [record["id_example"]]
    assert param.ShipmentDeliveryAddress.model_fields["id"].is_required() and record["owned_fields"] == 8
