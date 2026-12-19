"""Static ShipmentBoxes documentation; current fixture contracts run separately."""

from __future__ import annotations

from lingxingapi.base.api import _JSONValue
from typing import IO
from pydantic import BaseModel
import ast
from copy import deepcopy
import hashlib
import inspect
import json
from pathlib import Path
import textwrap
from typing import get_type_hints

import pytest

from support.source_checks import docstring_issues, model_source_issues
from documentation_contract import documentation_example, validate_output_structure
from lingxingapi.fba import param, schema
from lingxingapi.fba.api import FbaAPI

ROOT = Path(__file__).resolve().parents[1]
PROVENANCE_PATH = Path(__file__).parent / "fixtures/documentation/fba_shipment_boxes.json"
HISTORICAL_DOCSLOTS = Path(__file__).parent / "fixtures/documentation/fba_historical_docslots.json"
HISTORICAL_DOCSLOTS_SHA256 = "68910972f6507dfb9384233c03bfc1b5f915d1aee0b26bc67232747cbb1aaca8"
STATIC_OUTPUT_SHA256 = "07d866a26956605381f5415185a3419a4ca189bc75906909ada8a8bef830aaad"
SCHEMA_MODELS = (
    schema.ShipmentBoxItem,
    schema.ShipmentBox,
    schema.ShipmentPallet,
    schema.ShipmentPackings,
    schema.ShipmentBoxes,
)
PUBLIC_PATHS = (
    (schema.ShipmentBoxItem, ("data", 0, "boxes", 0, "items", 0)),
    (schema.ShipmentBox, ("data", 0, "boxes", 0)),
    (schema.ShipmentPackings, ("data", 0)),
    (schema.ShipmentBoxes, ()),
)


@pytest.fixture(autouse=True)
def no_mutable_or_private_data_reads(monkeypatch: pytest.MonkeyPatch) -> None:
    original = Path.open

    def guarded(path: Path, *args: object, **kwargs: object) -> IO[bytes] | IO[str]:
        if path.resolve() not in {PROVENANCE_PATH.resolve(), HISTORICAL_DOCSLOTS.resolve()} and {
            "data_raw", "data_pass", "fixtures", "verification"
        }.intersection(path.parts):
            raise AssertionError("Static documentation must not read current or private evidence")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded)


def provenance() -> _JSONValue | dict[str, object]:
    return json.loads(PROVENANCE_PATH.read_text())


def first(value: _JSONValue) -> _JSONValue:
    if isinstance(value, dict):
        return {key: first(item) for key, item in value.items()}
    if isinstance(value, list):
        return [first(item) for item in value[:1]]
    return value


def _placement_option_fee_names(value: dict[str, object], *, historical: bool) -> dict[str, object]:
    """Project renamed fields without changing the frozen evidence."""
    def rename(row: dict[str, object], current: str, former: str = "fee_amt") -> dict[str, object]:
        old, new = (current, former) if historical else (former, current)
        assert old in row and new not in row
        return {new if key == old else key: item for key, item in row.items()}

    data = []
    for option in value["data"]:
        item = rename(option, "total_fee")
        item["fees"] = [rename(fee, "amount") for fee in option["fees"]]
        item["expiration"] = deepcopy(option["expiration"])
        offset = item["expiration"]["offset"]
        offset["rules"] = rename(offset["rules"], "is_fixed_offset", "fixed_offset")
        data.append(item)
    return {**value, "data": data}


def shipment_field_names(value: dict[str, object], *, historical: bool) -> dict[str, object]:
    """Project the approved Shipments output rename for the immutable historical evidence."""
    names = {"is_shipment_closed": "shipment_closed", "note": "remark"}
    if not historical:
        names = {old: new for new, old in names.items()}
    rows = value["data"]
    assert isinstance(rows, list)
    updated: list[dict[str, object]] = []
    for row in rows:
        assert isinstance(row, dict) and names.keys() <= row.keys()
        assert row.keys().isdisjoint(names.values())
        updated.append({names.get(key, key): item for key, item in row.items()})
    return {**value, "data": updated}


def historical_documentation_view(shown: dict[str, object], api: str) -> dict[str, object]:
    """Verify exactly sourced historical slots, then recover the prior fixture view."""
    snapshot = HISTORICAL_DOCSLOTS.read_bytes()
    assert hashlib.sha256(snapshot).hexdigest() == HISTORICAL_DOCSLOTS_SHA256
    saved = json.loads(snapshot)
    record = saved["interfaces"][api]
    def digest(value):
        return hashlib.sha256(json.dumps(
            value, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()).hexdigest()
    comparison = shown
    if api == "PlacementOptions":
        comparison = _placement_option_fee_names(shown, historical=True)
    elif api == "Shipments":
        comparison = shipment_field_names(shown, historical=True)
    assert digest(comparison) == record["after_example_sha256"]
    previous = deepcopy(comparison)
    for slot in record["slots"]:
        target = previous
        for key in slot["path"][:-1]:
            target = target[key]
        assert target[slot["path"][-1]] == slot["after"]
        target[slot["path"][-1]] = deepcopy(slot["before"])
    assert digest(previous) == record["before_example_sha256"]
    if api == "PlacementOptions":
        return _placement_option_fee_names(previous, historical=False)
    if api == "Shipments":
        return shipment_field_names(previous, historical=False)
    return previous


def validate_shown(shown: dict[str, object]) -> dict[str, object]:
    """Replay the actual shipmentList envelope after strict public type checks."""
    wire = validate_output_structure(shown, schema.ShipmentBoxes)
    assert shown == first(shown)
    assert shown["response_count"] == shown["total_count"] == 1
    assert len(shown["data"]) == 1
    assert len(shown["data"][0]["boxes"]) == 1
    assert len(shown["data"][0]["boxes"][0]["items"]) == 1
    assert historical_documentation_view(shown, "ShipmentBoxes")["data"][0]["pallets"] == []
    wire["data"] = {"shipmentList": wire["data"]}
    parsed = schema.ShipmentBoxes.model_validate(deepcopy(wire))
    assert parsed.model_dump() == shown
    assert json.loads(parsed.model_dump_json()) == shown
    assert parsed.model_dump(by_alias=True) == shown
    payload = json.dumps(historical_documentation_view(shown, "ShipmentBoxes"), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    assert hashlib.sha256(payload.encode()).hexdigest() == STATIC_OUTPUT_SHA256
    return parsed


def test_method_has_google_sections_actual_arguments_and_official_link() -> None:
    method = FbaAPI.ShipmentBoxes
    doc = inspect.getdoc(method)
    assert doc.startswith("查询STA货件装箱信息。")
    assert "领星接口文档: FBA - FBA货件(STA).[查询货件装箱信息]" in doc
    assert "https://apidoc.lingxing.com/new/api-docs/FBA/ListShipmentBoxes/" in doc
    assert doc.index("## Docs") < doc.index("Args:") < doc.index("Returns:") < doc.index("Examples:")
    assert "fba.schema.ShipmentBoxes:" in doc
    parameters = tuple(name for name in inspect.signature(method).parameters if name != "self")
    assert all(f"{name} (" in doc for name in parameters)
    assert "提供STA计划ID和货件ID，或单独提供货件单号" in doc
    assert all(value not in doc for value in (":param ", "```", "****", "采集", "样本", "实测", "本次"))
    assert get_type_hints(method)["return"] is schema.ShipmentBoxes
    assert not docstring_issues(doc, parameters=parameters, return_model="fba.schema.ShipmentBoxes")


def test_method_call_and_public_output_match_frozen_static_provenance() -> None:
    call, shown = documentation_example(FbaAPI.ShipmentBoxes)
    validate_shown(shown)
    saved = provenance()
    assert historical_documentation_view(shown, "ShipmentBoxes") == saved["public_example_at_authoring"]
    values = {keyword.arg: ast.literal_eval(keyword.value) for keyword in call.keywords}
    assert set(values) == {"sid", "inbound_plan_id", "shipment_ids"}
    assert len(values["shipment_ids"]) == 1
    original_args = saved["request_example_at_authoring"]
    assert param.ShipmentBoxes.model_validate_params(original_args) == saved["wire_request_at_authoring"]
    assert values == original_args
    assert shown["data"][0]["shipment_id"] == saved["related_detail_identity_at_authoring"]["shipment_id"]
    assert historical_documentation_view(shown, "ShipmentBoxes")["data"] == schema.ShipmentBoxes.model_fields["data"].examples[0]
    assert saved["full_public_counts_at_authoring"] == {
        "response_count": 1, "total_count": 1, "shipments": 1,
        "boxes": 7, "items": 7, "pallets": 0,
    }
    assert saved["full_public_item_quantity_at_authoring"] == 900
    assert shown["data"][0]["boxes"][0]["items"][0]["expiration_date"] == "2035-09-29"


@pytest.mark.parametrize("model", (*SCHEMA_MODELS, schema.BaseItem, schema.StaItem, param.ShipmentBoxes), ids=lambda model: model.__module__ + "." + model.__name__)
def test_each_own_field_has_description_and_one_json_serializable_example(model: type[BaseModel]) -> None:
    hints = get_type_hints(model)
    for name in model.__annotations__:
        field = model.model_fields[name]
        assert name in hints
        assert field.description and "\n" not in field.description and "\\n" not in field.description
        assert all(value not in field.description for value in ("采集", "样本", "实测", "本次"))
        assert type(field.examples) is list and len(field.examples) == 1
        assert field.examples == first(field.examples)
        json.dumps(field.examples, ensure_ascii=False, allow_nan=False)


@pytest.mark.parametrize("model,path", PUBLIC_PATHS, ids=[model.__name__ for model, _ in PUBLIC_PATHS])
def test_real_child_field_examples_match_complete_static_public_values(
    model: type[BaseModel],
    path: tuple[int | str, ...],
) -> None:
    _, value = documentation_example(FbaAPI.ShipmentBoxes)
    value = historical_documentation_view(value, "ShipmentBoxes")
    for key in path:
        value = value[key]
    for name in model.__annotations__:
        assert model.model_fields[name].examples == [value[name]]
    if model is not schema.ShipmentBoxes:
        wire = validate_output_structure(value, model)
        assert model.model_validate(deepcopy(wire)).model_dump() == value


def test_historical_pallet_structure_is_restored_without_changing_real_fixture_metadata() -> None:
    _, shown = documentation_example(FbaAPI.ShipmentBoxes)
    assert historical_documentation_view(shown, "ShipmentBoxes")["data"][0]["pallets"] == []
    assert schema.ShipmentPackings.model_fields["pallets"].examples == [[]]
    child = {name: field.examples[0] for name, field in schema.ShipmentPallet.model_fields.items()}
    assert child == {
        "weight": 220.0, "weight_unit": "LB", "length": 160.0, "width": 100.0,
        "height": 180.0, "dimension_unit": "IN", "pallet_qty": 1, "stackability": "STACKABLE",
    }
    assert shown["data"][0]["pallets"] == [child]
    wire = validate_output_structure(child, schema.ShipmentPallet)
    assert schema.ShipmentPallet.model_validate(wire).model_dump() == child


def test_parameter_metadata_describes_both_exclusive_query_modes() -> None:
    fields = param.ShipmentBoxes.model_fields
    saved = provenance()
    sid = saved["parameter_example_at_authoring"]["sid"]
    pair = {
        "sid": sid,
        "inbound_plan_id": fields["inbound_plan_id"].examples[0],
        "shipment_ids": fields["shipment_ids"].examples[0],
    }
    assert param.ShipmentBoxes.model_validate_params(pair) == saved["parameter_wire_at_authoring"]
    assert param.ShipmentBoxes.model_validate_params({
        "sid": sid,
        "shipment_confirmation_id": fields["shipment_confirmation_id"].examples[0],
    }) == saved["confirmation_wire_request_at_authoring"]
    from lingxingapi.fields import NonEmptyStrList

    assert get_type_hints(param.ShipmentBoxes, include_extras=True)["shipment_ids"] == NonEmptyStrList | None
    assert fields["shipment_ids"].description
    normalized = param.ShipmentBoxes.model_validate_params({**pair, "shipment_ids": (" A ", "A")})
    assert normalized["shipmentIdList"] == ["A", "A"]
    assert inspect.getdoc(param.ShipmentBoxes._validate_query_mode)
    assert inspect.getdoc(schema.ShipmentBoxes._flatten_data)


def test_every_owned_field_matches_its_static_public_example() -> None:
    saved = provenance()
    expected = {
        f"schema.{model.__name__}.{name}": field
        for model in SCHEMA_MODELS
        for name, field in model.model_fields.items() if name in model.__annotations__
    }
    expected.update({
        f"param.ShipmentBoxes.{name}": param.ShipmentBoxes.model_fields[name]
        for name in param.ShipmentBoxes.__annotations__
    })
    assert len(expected) == 28 and set(saved["field_sources"]) == set(expected)
    for key, field in expected.items():
        source = saved["field_sources"][key]
        assert source["example"] == field.examples[0]


def test_metadata_layout_and_fmt_boundaries_use_shared_source_gate() -> None:
    assert not model_source_issues(inspect.getsource(schema), {model.__name__ for model in SCHEMA_MODELS})
    assert not model_source_issues(inspect.getsource(param), {"ShipmentBoxes"})


def test_output_dictionary_fields_have_preceding_comments_and_indented_blocks() -> None:
    doc = inspect.getdoc(FbaAPI.ShipmentBoxes)
    lines = doc.splitlines()
    for index, line in enumerate(lines):
        if line.strip() == ".. code-block:: python":
            assert not lines[index + 1].strip()
            code = next(value for value in lines[index + 2:] if value.strip())
            assert len(code) - len(code.lstrip()) > len(line) - len(line.lstrip())
    output = textwrap.dedent(doc.split(".. code-block:: python")[2]).strip()
    output_lines = output.splitlines()
    for node in ast.walk(ast.parse(output)):
        if isinstance(node, ast.Dict) and node.keys:
            assert node.lineno < node.keys[0].lineno
            assert len({key.lineno for key in node.keys}) == len(node.keys)
            assert all(output_lines[key.lineno - 2].lstrip().startswith("# ") for key in node.keys)


@pytest.mark.parametrize("change", [
    "missing", "extra", "alias", "box_name_alias", "box_seq_type", "weight_type",
    "item_qty_type", "second_item", "second_box", "second_shipment", "count", "total", "pallet", "empty_expiration", "source_value",
])
def test_malformed_public_examples_fail_structure_or_display_contract(change: str) -> None:
    _, shown = documentation_example(FbaAPI.ShipmentBoxes)
    row = shown["data"][0]
    box = row["boxes"][0]
    if change == "missing":
        del box["package_id"]
    elif change == "extra":
        box["unmodeled"] = "extra"
    elif change == "alias":
        box["productList"] = box.pop("items")
    elif change == "box_name_alias":
        box["boxName"] = box.pop("box_name")
    elif change == "box_seq_type":
        box["box_seq"] = str(box["box_seq"])
    elif change == "weight_type":
        box["weight"] = str(box["weight"])
    elif change == "item_qty_type":
        box["items"][0]["item_qty"] = "800"
    elif change == "second_item":
        box["items"].append(deepcopy(box["items"][0]))
    elif change == "second_box":
        row["boxes"].append(deepcopy(box))
    elif change == "second_shipment":
        shown["data"].append(deepcopy(row))
    elif change == "count":
        shown["response_count"] = 2
    elif change == "total":
        shown["total_count"] = 2
    elif change == "pallet":
        row["pallets"][0].pop("weight")
    elif change == "empty_expiration":
        box["items"][0]["expiration_date"] = ""
    elif change == "source_value":
        box["items"][0]["expiration_date"] = "2099-01-01"
    with pytest.raises((AssertionError, ValueError, TypeError)):
        validate_shown(shown)


@pytest.mark.parametrize("api", ("PackingGroupBoxes", "PlacementOptions", "Shipments", "ShipmentDetails", "ShipmentBoxes"))
def test_historical_slots_are_exact_static_exceptions_and_empty_regression_is_rejected(api: str) -> None:
    _, shown = documentation_example(getattr(FbaAPI, api))
    previous = historical_documentation_view(shown, api)
    record = json.loads(HISTORICAL_DOCSLOTS.read_bytes())["interfaces"][api]
    assert previous["response_count"] == shown["response_count"]
    assert previous["total_count"] == shown["total_count"]
    for slot in record["slots"]:
        assert slot["source_kind"] == "git_HEAD_documentation_only"
        assert slot["before"] is None or slot["before"] == "" or slot["before"] == []
        changed = deepcopy(shown)
        target = changed
        for key in slot["path"][:-1]:
            target = target[key]
        target[slot["path"][-1]] = deepcopy(slot["before"])
        with pytest.raises(AssertionError):
            historical_documentation_view(changed, api)
