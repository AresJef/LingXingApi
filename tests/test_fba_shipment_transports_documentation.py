"""Static ShipmentTransports examples; current fixture contracts run separately."""

from __future__ import annotations

from lingxingapi.base.api import _JSONValue
from typing import IO
from pydantic import BaseModel
import ast
from copy import deepcopy
import inspect
import json
from pathlib import Path
import re
import textwrap
from typing import get_type_hints

import pytest

from support.source_checks import docstring_issues, model_source_issues
from documentation_contract import documentation_example, validate_output_structure
from lingxingapi.fba import param, schema
from lingxingapi.fba.api import FbaAPI

ROOT = Path(__file__).resolve().parents[1]
PROVENANCE_PATH = Path(__file__).parent / "fixtures/documentation/fba_shipment_transports.json"
MODELS = (schema.ShipmentTransport, schema.ShipmentTransports, param.ShipmentTransports)


@pytest.fixture(autouse=True)
def static_sources_only(monkeypatch: pytest.MonkeyPatch) -> None:
    original = Path.open

    def guarded(path: Path, *args: object, **kwargs: object) -> IO[bytes] | IO[str]:
        if path.resolve() != PROVENANCE_PATH.resolve() and {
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


def test_method_documents_actual_required_parameters_and_official_link() -> None:
    method = FbaAPI.ShipmentTransports
    doc = inspect.getdoc(method)
    signature = inspect.signature(method)
    names = tuple(name for name in signature.parameters if name != "self")
    assert names == ("sid", "inbound_plan_id", "shipment_id")
    assert all(signature.parameters[name].default is inspect.Parameter.empty for name in names)
    assert doc.startswith("查询STA货件可用的承运方式。")
    assert "领星接口文档: FBA - FBA货件(STA).[查询承运方式]" in doc
    assert "https://apidoc.lingxing.com/new/api-docs/FBA/GetTransportList/" in doc
    assert doc.index("## Docs") < doc.index("Args:") < doc.index("Returns:") < doc.index("Examples:")
    assert get_type_hints(method)["return"] is schema.ShipmentTransports
    assert all(value not in doc for value in (":param ", "```", "****", "采集", "样本", "实测", "验收"))
    assert not docstring_issues(doc, parameters=names, return_model="fba.schema.ShipmentTransports")


def test_call_and_complete_public_example_replay_the_frozen_static_values() -> None:
    call, shown = documentation_example(FbaAPI.ShipmentTransports)
    saved = provenance()
    values = {keyword.arg: ast.literal_eval(keyword.value) for keyword in call.keywords}
    assert values == saved["request_example_at_authoring"]
    assert param.ShipmentTransports.model_validate_params(values) == saved["wire_request_at_authoring"]
    assert shown == saved["public_example_at_authoring"] == first(shown)
    assert shown["response_count"] == shown["total_count"] == len(shown["data"]) == 1
    assert saved["full_public_counts_at_authoring"] == {
        "response_count": 1, "total_count": 1, "transport_options": 1,
    }
    wire = validate_output_structure(shown, schema.ShipmentTransports)
    wire["data"] = {"transportVOList": wire["data"]}
    parsed = schema.ShipmentTransports.model_validate(deepcopy(wire))
    for mode in ("python", "json"):
        for by_alias in (False, True):
            assert parsed.model_dump(mode=mode, by_alias=by_alias) == shown
    for by_alias in (False, True):
        assert json.loads(parsed.model_dump_json(by_alias=by_alias)) == shown


@pytest.mark.parametrize("model", MODELS, ids=lambda model: model.__module__ + "." + model.__name__)
def test_each_owned_field_has_one_complete_model_output_example(model: type[BaseModel]) -> None:
    call, shown = documentation_example(FbaAPI.ShipmentTransports)
    request = {keyword.arg: ast.literal_eval(keyword.value) for keyword in call.keywords}
    value = shown["data"][0] if model is schema.ShipmentTransport else shown
    if model is param.ShipmentTransports:
        value = request
        assert tuple(model.__annotations__) == ("shipment_id",)
        assert model.__bases__ == (param.StaID,)
    hints = get_type_hints(model)
    for name in model.__annotations__:
        field = model.model_fields[name]
        assert name in hints
        assert field.description and "\n" not in field.description and "\\n" not in field.description
        assert all(word not in field.description for word in ("采集", "样本", "实测", "验收"))
        assert type(field.examples) is list and len(field.examples) == 1
        assert field.examples == [value[name]] == first(field.examples)
        json.dumps(field.examples, ensure_ascii=False, allow_nan=False)
    if model is schema.ShipmentTransport:
        wire = validate_output_structure(value, model)
        assert model.model_validate(wire).model_dump() == value
        description = model.model_fields["transport_alias"].description
        assert description == "承运方式别名 [原字段 'alphaAliasName']"


def test_frozen_public_examples_cover_all_owned_fields() -> None:
    saved = provenance()
    expected = {
        f"{model.__module__.split('.')[-1]}.{model.__name__}.{name}": model.model_fields[name]
        for model in MODELS for name in model.__annotations__
    }
    assert len(expected) == 8 and saved["field_sources"].keys() == expected.keys()
    for key, field in expected.items():
        source = saved["field_sources"][key]
        assert source["example"] == field.examples[0]


def test_field_layout_and_output_comments_follow_project_rules() -> None:
    assert not model_source_issues(inspect.getsource(schema), {"ShipmentTransport", "ShipmentTransports"})
    assert not model_source_issues(inspect.getsource(param), {"ShipmentTransports"})
    doc = inspect.getdoc(FbaAPI.ShipmentTransports)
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
