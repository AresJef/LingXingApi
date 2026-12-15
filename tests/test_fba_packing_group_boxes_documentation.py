"""Public documentation uses complete, readable and sourced output examples."""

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

from pydantic import ValidationError
import pytest

from documentation_contract import documentation_example, validate_output_structure
from lingxingapi.fba.api import FbaAPI
from lingxingapi.fba import param, schema
from test_fba_shipment_boxes_documentation import HISTORICAL_DOCSLOTS, historical_documentation_view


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


def test_documentation_example_keeps_captured_fields_with_exact_historical_slots() -> None:
    doc = inspect.getdoc(FbaAPI.PackingGroupBoxes)
    assert all(
        word in doc
        for word in (
            "Args:",
            "Returns:",
            "Examples:",
            "不分页",
            "https://apidoc.lingxing.com/new/api-docs/FBA/QuerySTATaskBoxInformation/",
        )
    )
    assert all(word not in doc for word in (":param ", "****", "```", "实测", "采集"))
    assert all(word in doc for word in ("未知", "SID", "资料", "至少提供一个ID", "同一计划"))
    call, shown = documentation_example(FbaAPI.PackingGroupBoxes)
    validate_output_structure(shown, schema.PackingGroupBoxes)
    assert historical_documentation_view(shown, "PackingGroupBoxes")["data"] == schema.PackingGroupBoxes.model_fields["data"].examples[0]
    assert len(shown["data"]) == shown["response_count"] == shown["total_count"] == 1
    for group in shown["data"]:
        assert group["boxes"]
        for box in group["boxes"]:
            assert box["items"]
            assert box["box_item_qty"] == sum(item["item_qty"] for item in box["items"]) == 44
    values = {item.arg: ast.literal_eval(item.value) for item in call.keywords}
    body = param.PackingGroupBoxes.model_validate_params(values)
    assert body["sid"] > 0
    assert body["packingGroupIdList"] == [group["packing_group_id"] for group in shown["data"]]
    from test_fba_sta_plan_detail_documentation import wire
    from fba_packing_group_boxes_contract import validate_packing_group_boxes_response

    envelope = wire(schema.PackingGroupBoxes, deepcopy(shown))
    envelope.pop("response_count")
    envelope.pop("total")
    envelope["data"] = {
        "inboundPlanId": body["inboundPlanId"],
        "packingGroupList": envelope["data"],
    }
    assert (
        validate_packing_group_boxes_response(envelope).model_dump(mode="json") == shown
    )
    assert (
        get_type_hints(FbaAPI.PackingGroupBoxes)["return"] is schema.PackingGroupBoxes
    )


def test_static_documentation_succeeds_when_mutable_data_reads_are_blocked(mutable_data_reads: list[Path]) -> None:
    assert Path(__file__).read_text(encoding="utf-8").startswith('"""')
    test_documentation_example_keeps_captured_fields_with_exact_historical_slots()
    assert mutable_data_reads == []


@pytest.mark.parametrize("directory", ("external/data_raw", "external/data_pass", "tests/fixtures"))
def test_mutable_data_read_guard_still_allows_source_reads(directory: str) -> None:
    with pytest.raises(AssertionError, match="must not read mutable data"):
        (Path(__file__).parents[1] / directory / "not-read.json").read_bytes()
    assert Path(__file__).read_text(encoding="utf-8").startswith('"""')


@pytest.mark.parametrize("path, field, replacement", [
    ((), "code", False),
    (("data", 0), "packing_group_id", 1),
    (("data", 0, "boxes", 0), "weight", 15),
    (("data", 0, "boxes", 0, "items", 0), "item_qty", 44.0),
])
@pytest.mark.parametrize("change", ("missing", "extra", "wrong_type"))
def test_static_documentation_rejects_invalid_public_output(
    monkeypatch: pytest.MonkeyPatch, mutable_data_reads: list[Path], path: tuple[str | int, ...], field: str, replacement: object, change: str,
) -> None:
    call, shown = documentation_example(FbaAPI.PackingGroupBoxes)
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
        test_documentation_example_keeps_captured_fields_with_exact_historical_slots()
    assert mutable_data_reads == []


@pytest.mark.parametrize(
    "model",
    [
        schema.PackingGroupBoxProduct,
        schema.PackingGroupBox,
        schema.PackingGroupWithBoxes,
        schema.PackingGroupBoxes,
        param.PackingGroupBoxes,
    ],
)
def test_own_fields_have_one_complete_serializable_example_and_a_description(model: type[BaseModel]) -> None:
    for name in model.__annotations__:
        field = model.model_fields[name]
        assert field.description and "\n" not in field.description
        assert type(field.examples) is list and len(field.examples) == 1
        json.dumps(field.examples, allow_nan=False)


def test_example_dictionaries_use_field_lines_and_preceding_comments() -> None:
    parts = inspect.getdoc(FbaAPI.PackingGroupBoxes).split(".. code-block:: python")
    assert len(parts) == 3
    source = textwrap.dedent(parts[2]).strip()
    lines = source.splitlines()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Dict) and node.keys:
            assert node.lineno < node.keys[0].lineno
            assert len({key.lineno for key in node.keys}) == len(node.keys)
            assert all(
                lines[key.lineno - 2].lstrip().startswith("# ") for key in node.keys
            )
