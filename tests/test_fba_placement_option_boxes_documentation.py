"""Static PlacementOptionBoxes examples are independent of recapturable fixtures."""
from __future__ import annotations

from lingxingapi.base.api import _JSONValue
from typing import IO
from pydantic import BaseModel
import ast
from copy import deepcopy
import inspect
import json
from pathlib import Path
import textwrap
from typing import get_type_hints

import pytest

from documentation_contract import documentation_example, validate_output_structure
from lingxingapi.fba import param, schema
from lingxingapi.fba.api import FbaAPI

MODEL_PATHS = (
    (schema.PlacementOptionShipmentBoxItem, ("data", 0, "shipments", 0, "boxes", 0, "items", 0)),
    (schema.PlacementOptionShipmentBox, ("data", 0, "shipments", 0, "boxes", 0)),
    (schema.PlacementOptionShipmentBoxes, ("data", 0, "shipments", 0)),
    (schema.PlacementOptionWithBoxes, ("data", 0)),
    (schema.PlacementOptionBoxes, ()),
)


@pytest.fixture(autouse=True)
def no_mutable_data_reads(monkeypatch: pytest.MonkeyPatch) -> None:
    original = Path.open

    def guarded(path: Path, *args: object, **kwargs: object) -> IO[bytes] | IO[str]:
        if {"data_raw", "data_pass", "fixtures"}.intersection(path.parts):
            raise AssertionError("Static documentation must not read mutable data")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded)


def first(value: _JSONValue) -> _JSONValue:
    if isinstance(value, dict):
        return {key: first(item) for key, item in value.items()}
    if isinstance(value, list):
        return [first(item) for item in value[:1]]
    return value


def test_public_example_keeps_full_fields_types_and_one_item_per_list() -> None:
    method = FbaAPI.PlacementOptionBoxes
    doc = inspect.getdoc(method)
    assert doc.index("## Docs") < doc.index("Args:") < doc.index("Returns:") < doc.index("Examples:")
    assert all(word in doc for word in (
        "https://apidoc.lingxing.com/new/api-docs/FBA/getInboundPackingBoxInfo/",
        "不分页", "box_qty", "item_qty", "体积按接口返回的单位",
    ))
    assert all(word not in doc for word in (":param ", "```", "****", "采集", "实测"))
    call, shown = documentation_example(method)
    validate_output_structure(shown, schema.PlacementOptionBoxes)
    assert shown == first(shown)
    assert shown["data"] == schema.PlacementOptionBoxes.model_fields["data"].examples[0]
    assert shown["response_count"] == shown["total_count"] == 1
    shipment = shown["data"][0]["shipments"][0]
    assert shipment["volume_unit"] == "M³"
    box = shipment["boxes"][0]
    assert type(box["box_qty"]) is int and type(box["items"][0]["item_qty"]) is int
    body = param.StaID.model_validate_params({keyword.arg: ast.literal_eval(keyword.value) for keyword in call.keywords})
    assert set(body) == {"sid", "inboundPlanId"} and body["sid"] > 0
    assert get_type_hints(method)["return"] is schema.PlacementOptionBoxes


@pytest.mark.parametrize("model,path", MODEL_PATHS, ids=[model.__name__ for model, _ in MODEL_PATHS])
def test_own_field_metadata_matches_static_public_value(
    model: type[BaseModel],
    path: tuple[int | str, ...],
) -> None:
    _, value = documentation_example(FbaAPI.PlacementOptionBoxes)
    for key in path:
        value = value[key]
    for name in model.__annotations__:
        field = model.model_fields[name]
        assert field.description and "\n" not in field.description and "\\n" not in field.description
        assert field.examples == [value[name]]
        assert field.examples == first(field.examples)
        json.dumps(field.examples, allow_nan=False)


def test_deep_second_box_cannot_sneak_into_display_example(monkeypatch: pytest.MonkeyPatch) -> None:
    field = schema.PlacementOptionBoxes.model_fields["data"]
    value = deepcopy(field.examples[0])
    value[0]["shipments"][0]["boxes"].append(deepcopy(value[0]["shipments"][0]["boxes"][0]))
    monkeypatch.setattr(field, "examples", [value])
    with pytest.raises(AssertionError):
        test_public_example_keeps_full_fields_types_and_one_item_per_list()


def test_every_public_dictionary_field_has_its_own_preceding_comment() -> None:
    parts = inspect.getdoc(FbaAPI.PlacementOptionBoxes).split(".. code-block:: python")
    assert len(parts) == 3
    source = textwrap.dedent(parts[2]).strip()
    lines = source.splitlines()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Dict) and node.keys:
            assert node.lineno < node.keys[0].lineno
            assert len({key.lineno for key in node.keys}) == len(node.keys)
            assert all(lines[key.lineno - 2].lstrip().startswith("# ") for key in node.keys)


def test_flattening_validator_and_box_field_have_documentation() -> None:
    assert inspect.getdoc(schema.PlacementOptionBoxes._flatten_data)
    assert schema.PlacementOptionShipmentBoxes.model_fields["boxes"].description
    assert "cls" not in get_type_hints(schema.PlacementOptionBoxes._flatten_data)
