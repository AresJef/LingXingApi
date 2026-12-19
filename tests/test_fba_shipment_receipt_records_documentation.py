"""Frozen static receipt examples; current full fixtures have separate tests."""

from __future__ import annotations

from lingxingapi.base.api import _JSONValue
from typing import IO
from pydantic import BaseModel
from copy import deepcopy
import ast
import inspect
import json
from pathlib import Path
from typing import get_type_hints

import pytest
from lingxingapi.fba import schema, param
from lingxingapi.fba.api import FbaAPI
from documentation_contract import documentation_example, validate_output_structure, validate_documentation

from support.source_checks import docstring_issues, model_source_issues

PROVENANCE = Path(__file__).parent / "fixtures/documentation/fba_shipment_receipt_records.json"
MODELS = (schema.ShipmentReceiptRecord, schema.ShipmentReceiptRecords, param.ShipmentReceiptRecords)


@pytest.fixture(autouse=True)
def static_documentation_only(monkeypatch: pytest.MonkeyPatch) -> None:
    original = Path.open
    def guarded(path: Path, *args: object, **kwargs: object) -> IO[bytes] | IO[str]:
        if path.resolve() != PROVENANCE.resolve() and {"data_raw", "data_pass", "fixtures", "verification"}.intersection(path.parts):
            raise AssertionError("Static documentation cannot read current fixtures or private evidence")
        return original(path, *args, **kwargs)
    monkeypatch.setattr(Path, "open", guarded)


def provenance() -> _JSONValue:
    saved = json.loads(PROVENANCE.read_bytes())
    old, new = "received_time_local", "received_time_loc"
    prefix = "schema.ShipmentReceiptRecord."
    sources = saved["field_sources"]
    metadata = saved["field_metadata_at_authoring"]
    for fields in (sources, metadata):
        assert prefix + new not in fields
        fields[prefix + new] = fields.pop(prefix + old)
    data = "schema.ShipmentReceiptRecords.data"
    for rows in (
        saved["public_example_at_authoring"]["data"],
        sources[data]["example"],
        *metadata[data]["examples"],
    ):
        for row in rows:
            assert new not in row
            row[new] = row.pop(old)
    return saved


def first(value: _JSONValue) -> _JSONValue:
    if type(value) is dict:
        return {key:first(item) for key,item in value.items()}
    if type(value) is list:
        return [first(item) for item in value[:1]]
    return value


def test_exact_method_documentation_and_signature_keep_original_position_and_new_mode() -> None:
    method = FbaAPI.ShipmentReceiptRecords
    names = tuple(name for name in inspect.signature(method).parameters if name != "self")
    assert names == ("sid", "date", "shipment_ids", "offset", "length")
    assert inspect.signature(method).parameters["date"].default is None
    assert inspect.signature(method).parameters["shipment_ids"].kind is inspect.Parameter.KEYWORD_ONLY
    doc = inspect.getdoc(method)
    assert doc.startswith("查询FBA到货接收明细。") and "共同组成唯一索引" in doc
    assert "https://apidoc.lingxing.com/new/api-docs/FBA/FBAReceivedInventory/" in doc
    assert not docstring_issues(doc, parameters=names, return_model="fba.schema.ShipmentReceiptRecords")
    assert doc.index("## Docs") < doc.index("Args:") < doc.index("Returns:") < doc.index("Examples:")
    assert "采集" not in doc and "验收" not in doc and "中国" not in doc
    assert get_type_hints(method)["return"] is schema.ShipmentReceiptRecords


def test_call_and_full_default_model_dump_match_static_qualified_source() -> None:
    call, shown = documentation_example(FbaAPI.ShipmentReceiptRecords)
    saved=provenance()
    args={kw.arg:ast.literal_eval(kw.value) for kw in call.keywords}
    assert args["date"] == "2026-09-03"
    assert {k: v for k, v in args.items() if k != "date"} == saved["request_example_at_authoring"]
    assert param.ShipmentReceiptRecords.model_validate_params(args) == (saved["wire_request_at_authoring"] | {"event_date": args["date"]})
    assert shown == saved["public_example_at_authoring"] == first(shown)
    assert len(shown["data"]) == shown["response_count"] == shown["total_count"] == 1
    assert len(shown["data"][0]) == 14 and list(shown["data"][0])[:2] == ["uid_md5","uid_idx"]
    assert "接口入参回显，不代表货件实际归属" in inspect.getdoc(FbaAPI.ShipmentReceiptRecords)
    assert validate_documentation(FbaAPI.ShipmentReceiptRecords, schema.ShipmentReceiptRecords) == shown
    wire=validate_output_structure(shown,schema.ShipmentReceiptRecords)
    parsed=schema.ShipmentReceiptRecords.model_validate(deepcopy(wire))
    for alias in (False,True):
        for mode in ("python","json"):
            assert parsed.model_dump(mode=mode,by_alias=alias) == shown
        assert json.loads(parsed.model_dump_json(by_alias=alias)) == shown


@pytest.mark.parametrize("model",MODELS,ids=lambda model:model.__module__+'.'+model.__name__)
def test_every_owned_field_format_and_complete_example_has_frozen_source(model: type[BaseModel]) -> None:
    saved=provenance()
    sources=saved["field_sources"]
    for name in model.__annotations__:
        field=model.model_fields[name]
        key=model.__module__.split('.')[-1]+'.'+model.__name__+'.'+name
        assert field.description and '\n' not in field.description and '\\n' not in field.description
        assert len(field.examples)==1 and first(field.examples)==field.examples
        assert sources[key]["example"]==field.examples[0]
        expected_metadata = dict(saved["field_metadata_at_authoring"][key])
        if model is param.ShipmentReceiptRecords and name in {"date", "shipment_ids"}:
            wire_name = {"date": "event_date", "shipment_ids": "fba_shipment_id"}[name]
            expected_metadata["description"] += f" [原参数 '{wire_name}']"
        if model is schema.ShipmentReceiptRecord:
            current_time_descriptions = {
                "received_date": "接收报表中的日期 [原字段 'received_date_report']",
                "received_time_loc": "当地接收时间文本，保留接口原文 [原字段 'received_date_locale']",
                "received_time_ts": "领星返回的接收时间戳；换算后可能与 received_time_utc 或 received_time_loc 不一致 [原字段 'received_date_timestamp']",
            }
            if name in current_time_descriptions:
                expected_metadata["description"] = current_time_descriptions[name]
        assert expected_metadata == {"description":field.description,"examples":field.examples}
    assert len(sources)==18
    if model is schema.ShipmentReceiptRecord:
        assert "接口入参回显，不代表货件实际归属" in model.model_fields["sid"].description
    assert not model_source_issues(inspect.getsource(schema if model in MODELS[:2] else param), {model.__name__})
