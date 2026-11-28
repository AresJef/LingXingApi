"""Run the three export-report SDK methods on four approved captures without network access."""
from __future__ import annotations

import ast
import asyncio
import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from documentation_contract import documentation_example, validate_output_structure
from lingxingapi.source import param, route, schema
from lingxingapi.source.api import SourceAPI

ROOT = Path(__file__).parent / "fixtures/source/export_reports"
MANIFEST = "source_export_reports-manifest.json"
ENTRIES = json.loads((ROOT / MANIFEST).read_bytes())["samples"]
LABELS = {"create": "ExportReportTask", "unknown": "ExportReportResult", "done": "ExportReportResult", "renew": "ExportReportRefresh"}
ROUTES = {"ExportReportTask": route.EXPORT_REPORT_TASK, "ExportReportResult": route.EXPORT_REPORT_RESULT,
          "ExportReportRefresh": route.EXPORT_REPORT_REFRESH}
ROOT_KEYS = {"code", "message", "error_details", "request_id", "response_time", "total", "data"}
INNER_KEYS = {
    "ExportReportTask": {"task_id"},
    "ExportReportResult": {"report_document_id", "progress_status", "compression_algorithm", "url"},
    "ExportReportRefresh": {"report_document_id", "url"},
}


class Replay:
    _handle_response_data = SourceAPI._handle_response_data

    def __init__(self, name: str, expected: dict[str, object], raw: dict[str, Any]) -> None:
        self.target = ROUTES[name]
        self.expected = expected
        self.raw = json.dumps(raw, ensure_ascii=False, allow_nan=False).encode()
        self.calls = 0

    async def _request_with_sign(self, method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        assert (method, url, body) == ("POST", self.target, self.expected)
        self.calls += 1
        return self._handle_response_data(url, self.raw, False)


def replay(entry: dict[str, Any], arguments: dict[str, object] | None = None) -> dict[str, Any]:
    name = LABELS[entry["label"]]
    path = ROOT / f"source_export_reports-{entry['label']}.json"
    assert not path.is_symlink() and path.is_file() and path.name == entry["fixture"]
    content = path.read_bytes()
    assert hashlib.sha256(content).hexdigest() == entry["sha256"]
    snapshot = json.loads(content)
    assert snapshot["source"] == "local_raw" and snapshot["endpoint"] == entry["endpoint"] == f"source.{name}"
    assert set(snapshot) == {"source", "endpoint", "response"}
    raw = snapshot["response"]
    assert set(raw) == ROOT_KEYS and type(raw["code"]) is type(raw["total"]) is int and raw["code"] == raw["total"] == 0
    assert set(raw["data"]) == INNER_KEYS[name]
    assert raw["request_id"] == "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85"
    assert raw["response_time"] == "2001-05-07 05:14:42"
    client = Replay(name, entry["request"], raw)
    result = asyncio.run(getattr(SourceAPI, name)(client, **(entry["arguments"] if arguments is None else arguments)))
    assert result.response_count == result.total_count == client.calls == 1
    assert result.data.model_dump() == {k: "" if v is None else v for k, v in raw["data"].items()}
    assert set(result.data.model_dump()) == INNER_KEYS[name]
    return result.model_dump()


@pytest.mark.parametrize("entry", ENTRIES, ids=lambda entry: entry["label"])
def test_captured_response_through_sdk(entry: dict[str, Any]) -> None:
    result = replay(entry)
    if entry["label"] == "unknown":
        assert result["data"] == {"progress_status": "UNKNOWN", "url": "", "report_document_id": "", "compression_algorithm": ""}
    if entry["label"] == "done":
        assert result["data"]["progress_status"] == "DONE"
        assert result["data"]["url"].startswith("https://example.invalid/")
        assert result["data"]["compression_algorithm"] == ""


def test_same_seller_task_document_and_distinct_links() -> None:
    assert [e["label"] for e in ENTRIES] == list(LABELS)
    assert {p.name for p in ROOT.glob("*.json")} == {e["fixture"] for e in ENTRIES} | {MANIFEST}
    create, unknown, done, renew = ENTRIES
    assert len({(e["request"]["seller_id"], e["request"]["region"]) for e in ENTRIES}) == 1
    task_id = replay(create)["data"]["task_id"]
    finished = replay(done)["data"]
    renewed = replay(renew)["data"]
    assert unknown["request"] == done["request"] and done["request"]["task_id"] == task_id
    assert task_id != renewed["report_document_id"] == renew["request"]["report_document_id"] == finished["report_document_id"]
    assert finished["url"].startswith("https://example.invalid/") and renewed["url"].startswith("https://example.invalid/")
    assert finished["url"] != renewed["url"]
    assert {"start_time", "end_time", "data_start_time", "data_end_time", "report_options"}.isdisjoint(create["request"])


@pytest.mark.parametrize("label", ["create", "done", "renew"])
def test_documented_request_and_default_output(label: str) -> None:
    entry = next(e for e in ENTRIES if e["label"] == label)
    name = LABELS[label]
    method = getattr(SourceAPI, name)
    model = getattr(schema, name)
    call, shown = documentation_example(method)
    validate_output_structure(shown, model)
    arguments = {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords}
    expected_arguments = dict(entry["arguments"])
    if name == "ExportReportResult":
        expected_arguments["region"] = "NA"
    assert arguments == expected_arguments
    assert shown == replay(entry, arguments)
    assert model.model_fields["data"].examples == [shown["data"]]
    inner = model.model_fields["data"].annotation
    for key, value in shown["data"].items():
        field = inner.model_fields[key]
        assert field.description and field.examples == [value]
    for key, field in getattr(param, name).model_fields.items():
        assert field.description and field.examples == [expected_arguments.get(key)]
