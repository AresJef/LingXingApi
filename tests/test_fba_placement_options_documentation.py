"""PlacementOptions static examples retain one item per list and original totals."""

from __future__ import annotations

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
from pydantic import ValidationError

from documentation_contract import documentation_example, validate_output_structure
from lingxingapi.fba import param, schema
from lingxingapi.fba.api import FbaAPI
from lingxingapi.fields import StrOrNone2Blank
from test_fba_shipment_boxes_documentation import HISTORICAL_DOCSLOTS, historical_documentation_view

MODEL_PATHS = (
    (
        schema.PlacementOptionExpirationOffsetRules,
        ("data", 0, "expiration", "offset", "rules"),
    ),
    (schema.PlacementOptionExpirationOffset, ("data", 0, "expiration", "offset")),
    (schema.PlacementOptionExpiration, ("data", 0, "expiration")),
    (schema.PlacementOptionFee, ("data", 0, "fees", 0)),
    (
        schema.PlacementOptionShipmentAddress,
        ("data", 0, "shipments", 0, "ship_to_address"),
    ),
    (schema.PlacementOptionItem, ("data", 0, "shipments", 0, "items", 0)),
    (schema.PlacementOptionShipment, ("data", 0, "shipments", 0)),
    (schema.PlacementOption, ("data", 0)),
    (schema.PlacementOptions, ()),
)
FIELD_VALUE_EXCEPTIONS = {(schema.PlacementOptionShipment, "inbound_region"): "西部"}


@pytest.fixture(autouse=True)
def mutable_data_reads(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    attempted = []
    original = Path.open

    def guarded(path: Path, *args: object, **kwargs: object) -> IO[bytes] | IO[str]:
        if path.resolve() != HISTORICAL_DOCSLOTS.resolve() and {"data_raw", "data_pass", "fixtures"}.intersection(path.parts):
            attempted.append(path)
            raise AssertionError("Static documentation must not read mutable data")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded)
    return attempted


def first_list_elements(
    value: bool | dict[str, object] | float | int | list[dict[str, object]] | str,
) -> bool | dict[str, object] | float | int | list[dict[str, object]] | str:
    if type(value) is dict:
        return {key: first_list_elements(item) for key, item in value.items()}
    if type(value) is list:
        return [first_list_elements(item) for item in value[:1]]
    return value


def test_documentation_example_shows_first_elements_and_preserves_original_values() -> None:
    from fba_placement_options_contract import validate_placement_options_response
    from test_fba_sta_plan_detail_documentation import wire

    doc = inspect.getdoc(FbaAPI.PlacementOptions)
    assert doc.index("Args:") < doc.index("Returns:") < doc.index("Examples:")
    assert all(
        word in doc
        for word in (
            "不分页",
            "所属店铺",
            "SID",
            "不存在或格式错误",
            "-1",
            "ACCEPTED",
            "shipmentName",
            "https://apidoc.lingxing.com/new/api-docs/FBA/ShipmentPreView/",
        )
    )
    assert all(word not in doc for word in (":param ", "****", "```", "实测", "采集"))
    assert all(
        f"{name} (" in doc
        for name in inspect.signature(FbaAPI.PlacementOptions).parameters
        if name != "self"
    )
    call, shown = documentation_example(FbaAPI.PlacementOptions)
    validate_output_structure(shown, schema.PlacementOptions)
    representative = deepcopy(shown)
    representative["data"] = deepcopy(schema.PlacementOptions.model_fields["data"].examples[0])
    validate_output_structure(representative, schema.PlacementOptions)
    assert representative == historical_documentation_view(shown, "PlacementOptions")
    assert first_list_elements(representative) == representative
    assert shown.keys() == schema.PlacementOptions.model_fields.keys()
    assert len(shown["data"]) == shown["response_count"] == shown["total_count"] == 1
    shipment = shown["data"][0]["shipments"][0]
    assert len(shipment["items"]) == 1 and shipment["items"][0]["item_qty"] == 300
    assert shipment["item_count"] == 3 and shipment["items_qty"] == 444
    values = {item.arg: ast.literal_eval(item.value) for item in call.keywords}
    body = param.StaID.model_validate_params(values)
    assert body["sid"] > 0
    # Representative replay checks conversion; real fixture tests retain full quantity checks.
    envelope = wire(schema.PlacementOptions, deepcopy(representative))
    envelope.pop("response_count")
    envelope.pop("total")
    envelope["data"] = {
        "inboundPlanId": body["inboundPlanId"],
        "placementOptionList": envelope["data"],
    }
    assert (
        validate_placement_options_response(envelope).model_dump(mode="json")
        == representative
    )
    assert get_type_hints(FbaAPI.PlacementOptions)["return"] is schema.PlacementOptions


def test_static_documentation_succeeds_when_mutable_data_reads_are_blocked(mutable_data_reads: list[Path]) -> None:
    assert Path(__file__).read_text(encoding="utf-8").startswith('"""')
    test_documentation_example_shows_first_elements_and_preserves_original_values()
    test_field_metadata_examples_match_the_public_representative()
    assert mutable_data_reads == []


@pytest.mark.parametrize("directory", ("external/data_raw", "external/data_pass", "tests/fixtures"))
def test_mutable_data_read_guard_still_allows_source_reads(directory: str) -> None:
    with pytest.raises(AssertionError, match="must not read mutable data"):
        (Path(__file__).parents[1] / directory / "not-read.json").read_bytes()
    assert Path(__file__).read_text(encoding="utf-8").startswith('"""')


@pytest.mark.parametrize("path, field, replacement", [
    ((), "code", False),
    (("data", 0), "total_fee", 0),
    (("data", 0, "shipments", 0), "item_count", 3.0),
    (("data", 0, "shipments", 0, "items", 0), "item_qty", 300.0),
])
@pytest.mark.parametrize("change", ("missing", "extra", "wrong_type"))
def test_static_documentation_rejects_invalid_public_output(
    monkeypatch: pytest.MonkeyPatch, mutable_data_reads: list[Path], path: tuple[str | int, ...], field: str, replacement: object, change: str,
) -> None:
    call, shown = documentation_example(FbaAPI.PlacementOptions)
    target = shown
    for key in path:
        target = target[key]
    if change == "missing":
        target.pop(field)
    elif change == "extra":
        target["unexpected_public_field"] = 1
    else:
        target[field] = replacement
    monkeypatch.setitem(globals(), "documentation_example", lambda method: (call, shown))
    with pytest.raises((AssertionError, ValidationError)):
        test_documentation_example_shows_first_elements_and_preserves_original_values()
    assert mutable_data_reads == []


def test_static_schema_example_rejects_a_second_deep_item(
    monkeypatch: pytest.MonkeyPatch,
    mutable_data_reads: list[Path],
) -> None:
    field = schema.PlacementOptions.model_fields["data"]
    value = deepcopy(field.examples[0])
    items = value[0]["shipments"][0]["items"]
    items.append(deepcopy(items[0]))
    monkeypatch.setattr(field, "examples", [value])
    with pytest.raises(AssertionError):
        test_documentation_example_shows_first_elements_and_preserves_original_values()
    assert mutable_data_reads == []


@pytest.mark.parametrize(
    "model", [model for model, _ in MODEL_PATHS], ids=lambda model: model.__name__
)
def test_own_fields_have_one_complete_serializable_example_and_a_description(model: type[BaseModel]) -> None:
    for name in model.__annotations__:
        field = model.model_fields[name]
        assert field.description
        assert "\n" not in field.description and "\\n" not in field.description
        assert type(field.examples) is list and len(field.examples) == 1
        json.dumps(field.examples, allow_nan=False)


def test_field_metadata_examples_match_the_public_representative() -> None:
    _, shown = documentation_example(FbaAPI.PlacementOptions)
    shown["data"] = deepcopy(schema.PlacementOptions.model_fields["data"].examples[0])
    validate_output_structure(shown, schema.PlacementOptions)
    for model, path in MODEL_PATHS:
        expected = shown
        for key in path:
            expected = expected[key]
        for name in model.__annotations__:
            value = FIELD_VALUE_EXCEPTIONS.get((model, name), expected[name])
            assert model.model_fields[name].examples == [value]


def test_independent_nonempty_region_keeps_the_method_source_and_null_name_contract() -> None:
    _, shown = documentation_example(FbaAPI.PlacementOptions)
    row = shown["data"][0]["shipments"][0]
    assert historical_documentation_view(shown, "PlacementOptions")["data"][0]["shipments"][0]["inbound_region"] == ""
    assert schema.PlacementOptionShipment.model_fields["inbound_region"].examples == ["西部"]
    assert get_type_hints(schema.PlacementOptionShipment, include_extras=True)["shipment_name"] == StrOrNone2Blank
    field = schema.PlacementOptionShipment.model_fields["shipment_name"]
    assert field.is_required() and field.validation_alias == "shipmentName"
    wire = validate_output_structure(row, schema.PlacementOptionShipment)
    wire["shipmentName"] = None
    assert schema.PlacementOptionShipment.model_validate(wire).model_dump()["shipment_name"] == ""
    del wire["shipmentName"]
    with pytest.raises(ValidationError):
        schema.PlacementOptionShipment.model_validate(wire)
    doc = inspect.getdoc(FbaAPI.PlacementOptions)
    assert "货件名称在ACCEPTED状态下提供" in doc


def test_example_dictionaries_use_field_lines_and_preceding_comments() -> None:
    parts = inspect.getdoc(FbaAPI.PlacementOptions).split(".. code-block:: python")
    assert len(parts) == 3
    source = textwrap.dedent(parts[2]).strip()
    lines = source.splitlines()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.List):
            assert len(node.elts) <= 1
        if isinstance(node, ast.Dict) and node.keys:
            assert node.lineno < node.keys[0].lineno
            assert len({key.lineno for key in node.keys}) == len(node.keys)
            assert all(
                lines[key.lineno - 2].lstrip().startswith("# ") for key in node.keys
            )


def test_flatten_validator_documents_and_annotates_its_preserved_behavior() -> None:
    validator = schema.PlacementOptions._flatten_data
    assert inspect.getdoc(validator)
    assert "cls" not in get_type_hints(validator)
    assert get_type_hints(validator)["data"] == dict[str, object]
    assert get_type_hints(validator)["return"] == dict[str, object]
