"""Approved alias and existing five transport fields, with safe synthetic values."""

from __future__ import annotations

from copy import deepcopy
import json
from typing import get_type_hints

import pytest
from pydantic import BaseModel, TypeAdapter, ValidationError
from pydantic_core import PydanticUndefined

from lingxingapi.base.schema import BaseResponse, FlattenDataMixin, ResponseV1, ResponseV2
from lingxingapi.fba import schema
from lingxingapi.fields import StrOrNone2Blank
from shipment_transports_helpers import FIELD_PAIRS, synthetic_response, synthetic_transport


@pytest.mark.parametrize("public,wire", FIELD_PAIRS)
def test_every_field_retains_its_exact_required_type_validation_alias_and_no_default(
    public: str,
    wire: str,
) -> None:
    model = schema.ShipmentTransport
    assert set(model.model_fields) == {name for name, _ in FIELD_PAIRS}
    field = model.model_fields[public]
    assert field.is_required() and field.default is PydanticUndefined
    assert field.default_factory is None and field.validation_alias == wire
    assert field.alias is None and field.serialization_alias is None
    assert get_type_hints(model, include_extras=True)[public] == (StrOrNone2Blank if public == "transport_alias" else str)
    for mode in ("validation", "serialization"):
        for by_alias in (False, True):
            document = model.model_json_schema(mode=mode, by_alias=by_alias)
            key = wire if mode == "validation" and by_alias else public
            assert key in document["required"]
            assert "default" not in document["properties"][key]


@pytest.mark.parametrize("public,wire", FIELD_PAIRS)
@pytest.mark.parametrize("value", [
    None, "", "  synthetic-only  ", "synthetic@example.invalid",
    b"synthetic-only", bytearray(b"synthetic-only"), 0, 1, False, True, 1.5, [], {}, b"\xff",
])
def test_all_real_field_schemas_keep_existing_legal_conversions_and_rejections(
    public: str,
    wire: str,
    value: object,
) -> None:
    payload = synthetic_transport()
    payload[wire] = value
    adapter = TypeAdapter(schema.ShipmentTransport.model_fields[public].rebuild_annotation())
    try:
        expected = adapter.validate_python(value)
    except ValidationError:
        with pytest.raises(ValidationError) as caught:
            schema.ShipmentTransport.model_validate(payload)
        assert [entry["loc"] for entry in caught.value.errors()] == [(wire,)]
    else:
        parsed = schema.ShipmentTransport.model_validate(payload)
        actual = getattr(parsed, public)
        assert type(actual) is type(expected) is str and actual == expected
        for by_alias in (False, True):
            for mode in ("python", "json"):
                output = parsed.model_dump(mode=mode, by_alias=by_alias)
                assert set(output) == {name for name, _ in FIELD_PAIRS}
                assert type(output[public]) is str
                assert output[public] == adapter.dump_python(expected, mode=mode)
            assert json.loads(parsed.model_dump_json(by_alias=by_alias))[public] == expected


@pytest.mark.parametrize("public,wire", FIELD_PAIRS)
def test_missing_fields_are_rejected_even_when_the_alias_accepts_explicit_null(public: str, wire: str) -> None:
    payload = synthetic_transport()
    del payload[wire]
    with pytest.raises(ValidationError) as caught:
        schema.ShipmentTransport.model_validate(payload)
    assert [(entry["loc"], entry["type"]) for entry in caught.value.errors()] == [((wire,), "missing")]


def test_synthetic_null_alias_becomes_blank_in_all_complete_dumps_and_never_changes_input() -> None:
    raw = synthetic_response()
    raw["data"]["transportVOList"][1]["alphaAliasName"] = None
    before = deepcopy(raw)
    parsed = schema.ShipmentTransports.model_validate(deepcopy(raw))
    assert raw == before and parsed.data[1].transport_alias == ""
    for by_alias in (False, True):
        for mode in ("python", "json"):
            output = parsed.model_dump(mode=mode, by_alias=by_alias)
            assert len(output["data"]) == 2
            assert type(output["data"][1]["transport_alias"]) is str
            assert output["data"][1]["transport_alias"] == ""
        assert json.loads(parsed.model_dump_json(by_alias=by_alias)) == parsed.model_dump(mode="json", by_alias=by_alias)


def test_full_response_mro_flattening_and_count_validators_keep_existing_behavior() -> None:
    assert schema.ShipmentTransport.__mro__[:2] == (schema.ShipmentTransport, BaseModel)
    assert schema.ShipmentTransports.__mro__[:6] == (
        schema.ShipmentTransports, ResponseV2, ResponseV1, BaseResponse, FlattenDataMixin, BaseModel,
    )
    assert set(schema.ShipmentTransports.__pydantic_decorators__.model_validators) == {
        "_set_count", "_flatten_data",
    }
    assert get_type_hints(schema.ShipmentTransports)["data"] == list[schema.ShipmentTransport]
    for count in (0, 1, 3):
        raw = synthetic_response(count)
        parsed = schema.ShipmentTransports.model_validate(deepcopy(raw))
        assert type(parsed.response_count) is type(parsed.total_count) is int
        assert parsed.response_count == parsed.total_count == len(parsed.data) == count
        assert "inboundPlanId" not in parsed.model_dump() and "shipmentId" not in parsed.model_dump()
        assert [item.transport_option_id for item in parsed.data] == [
            item["transportationOptionId"] for item in raw["data"]["transportVOList"]
        ]
