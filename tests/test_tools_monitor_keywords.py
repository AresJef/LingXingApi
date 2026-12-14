"""Offline contract for the paired, redacted keyword-monitor query."""

from __future__ import annotations

import ast
import asyncio
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from documentation_contract import documentation_example
from lingxingapi import API, errors
from lingxingapi.tools import param, route, schema
from lingxingapi.tools.api import ToolsAPI

FIXTURE = Path(__file__).parent / "fixtures/tools/monitor_keywords.json"
FIELD_MAP = {
    "monitor_id": "id", "monitor_country": "country", "monitor_city": "postcode_name",
    "monitor_postcode": "postcode", "monitor_type": "type", "monitor_creator_name": "creator",
    "monitor_user_names": "monitors", "monitor_asin_create_time": "asin_create_time",
    "monitor_keyword_create_time": "create_time", "monitor_update_time": "monitor_time",
    "keyword": "key_word", "keyword_count": "keyword_num", "keyword_note": "keyword_remark",
    "asin": "asin", "asin_note": "asin_remark", "parent_asin": "parent_asin", "title": "title",
    "rank_type": "is_sponsored", "keyword_rank": "rank", "keyword_rank_desc": "rank_text",
    "keyword_page": "page", "keyword_page_rank": "current_page_rank",
    "sbv_page": "sbv_page", "sbv_rank_desc": "sbv_text",
}


def test_paired_public_query_and_documentation(monkeypatch: pytest.MonkeyPatch) -> None:
    data = FIXTURE.read_bytes()
    assert sha256(data).hexdigest() == "378fa0297a087362c245585f1db366a5a772f1ee3016cd6ae10e8af19ef80304"
    case = json.loads(data)
    assert (case["endpoint"], case["source"]) == ("tools.MonitorKeywords", "local_raw")
    raw = case["response"]
    assert set(raw) == {"code", "message", "error_details", "request_id", "response_time", "data", "total"}
    assert list(schema.MonitorKeyword.model_fields) == list(FIELD_MAP)
    assert {name: field.validation_alias or name for name, field in schema.MonitorKeyword.model_fields.items()} == FIELD_MAP
    stub = AsyncMock(return_value=raw)
    monkeypatch.setattr(ToolsAPI, "_request_with_sign", stub)
    client = API("0" * 16, "offline")
    result = asyncio.run(client.tools.MonitorKeywords(**case["arguments"]))
    stub.assert_awaited_once_with("POST", route.MONITOR_KEYWORDS, body=case["request"])
    assert case["request"] == {"start_date": "2025-10-30", "end_date": "2025-10-30", "offset": 0, "length": 2000}
    assert type(result) is schema.MonitorKeywords
    assert result.response_count == result.total_count == len(raw["data"]) == raw["total"] == 146
    output = result.model_dump()
    assert output == json.loads(result.model_dump_json())
    assert len({row["id"] for row in raw["data"]}) == 146
    for row, exported in zip(raw["data"], output["data"], strict=True):
        assert set(row) == set(FIELD_MAP.values()) | {"is_parent"}
        assert list(exported) == list(FIELD_MAP)
        for name, wire in FIELD_MAP.items():
            assert type(exported[name]) is type(row[wire]) and exported[name] == row[wire]
        assert exported["monitor_keyword_create_time"][:10] == case["request"]["start_date"]

    call, shown = documentation_example(ToolsAPI.MonitorKeywords)
    assert {node.arg: ast.literal_eval(node.value) for node in call.keywords} == case["arguments"]
    row = output["data"][case["example_index"]]
    representative = {**row, "monitor_user_names": row["monitor_user_names"][:1]}
    assert shown == {**output, "data": [representative]}
    assert schema.MonitorKeywords.model_fields["data"].examples == [[representative]]
    for name, field in schema.MonitorKeyword.model_fields.items():
        assert field.examples == [representative[name]]
        assert field.description and "\n" not in field.description


@pytest.mark.parametrize("wire", FIELD_MAP.values())
@pytest.mark.parametrize("missing", [True, False], ids=["missing", "null"])
def test_required_response_fields_keep_existing_rules(wire: str, missing: bool) -> None:
    row = dict(json.loads(FIXTURE.read_bytes())["response"]["data"][0])
    if missing:
        row.pop(wire)
    else:
        row[wire] = None
    with pytest.raises(ValidationError) as error:
        schema.MonitorKeyword.model_validate(row)
    assert error.value.errors(include_input=False)[0]["loc"] == (wire,)


@pytest.mark.parametrize(("args", "body"), [
    ({}, {}),
    ({"mid": 2, "start_date": "2026-09"}, {"mid": 2, "start_date": "2026-09-01"}),
    ({"end_date": "2026-11-30", "offset": 1, "length": 0}, {"end_date": "2026-11-30", "offset": 1, "length": 0}),
    ({"length": 2001}, {"length": 2001}),
])
def test_preserve_existing_param_wire_behavior(
    monkeypatch: pytest.MonkeyPatch, args: dict[str, object], body: dict[str, object],
) -> None:
    stub = AsyncMock(return_value={"data": [], "total": 7})
    monkeypatch.setattr(ToolsAPI, "_request_with_sign", stub)
    client = API("0" * 16, "offline")
    result = asyncio.run(client.tools.MonitorKeywords(**args))
    assert param.MonitorKeywords.model_validate(args).model_dump_params() == body
    stub.assert_awaited_once_with("POST", route.MONITOR_KEYWORDS, body=body)
    assert result.data == [] and result.response_count == 0 and result.total_count == 7


@pytest.mark.parametrize("args", [{"mid": [1]}, {"offset": -1}, {"start_date": ""}])
def test_public_invalid_params_do_not_send(monkeypatch: pytest.MonkeyPatch, args: dict[str, object]) -> None:
    stub = AsyncMock()
    monkeypatch.setattr(ToolsAPI, "_request_with_sign", stub)
    client = API("0" * 16, "offline")
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(client.tools.MonitorKeywords(**args))
    stub.assert_not_awaited()
