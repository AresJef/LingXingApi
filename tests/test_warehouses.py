"""Replay the Warehouses public SDK against sanitized, paired OpenAPI responses."""
from __future__ import annotations
from lingxingapi.base.api import parse_response_data


import ast
import asyncio
from hashlib import sha256
import inspect
import json
from pathlib import Path
import textwrap
from types import SimpleNamespace

import pytest

from lingxingapi.warehouse import route, schema
from lingxingapi.warehouse.api import WarehouseAPI

ROOT = Path(__file__).parent / "fixtures/warehouse/warehouses"
MANIFEST = json.loads((ROOT / "warehouses-manifest.json").read_text())
FIELD_SOURCE = {
    name: info.validation_alias or name for name, info in schema.Warehouse.model_fields.items()
}


def load_sample(label: str) -> tuple[dict[str, object], bytes]:
    entry = next(entry for entry in MANIFEST["samples"] if entry["label"] == label)
    assert entry["fixture"] == f"warehouses-{label}.json"
    payload = (ROOT / entry["fixture"]).read_bytes()
    assert sha256(payload).hexdigest() == entry["sha256"]
    sample = json.loads(payload)
    assert set(sample) == {"source", "endpoint", "response"}
    assert sample["source"] == "local_raw" and sample["endpoint"] == "warehouse.Warehouses"
    return entry, json.dumps(sample["response"], ensure_ascii=False).encode()


def replay(entry: dict[str, object], payload: bytes) -> schema.Warehouses:
    calls: list[dict[str, object]] = []

    async def signed(method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        assert (method, url, body) == ("POST", route.WAREHOUSES, entry["request"])
        calls.append(body)
        return parse_response_data(url, payload, False)

    args = entry["arguments"]
    assert isinstance(args, dict)
    output = asyncio.run(WarehouseAPI.Warehouses(SimpleNamespace(_request_with_sign=signed), **args))
    assert len(calls) == 1
    return output


@pytest.mark.parametrize("label", ["main", "local", "active", "deleted", "combined", "empty"])
def test_warehouses_replay(label: str) -> None:
    entry, payload = load_sample(label)
    raw = json.loads(payload)
    result = replay(entry, payload)
    assert set(raw) == {"code", "message", "error_details", "request_id", "response_time", "data", "total"}
    assert result.response_count == len(raw["data"]) and result.total_count == raw["total"]
    for row, item in zip(raw["data"], result.data, strict=True):
        assert set(row) == set(FIELD_SOURCE.values()) | {"local_name"}
        expected = {name: row[alias] for name, alias in FIELD_SOURCE.items()}
        if expected["third_party_warehouse_status"] in ("", None):
            expected["third_party_warehouse_status"] = 0
        assert item.model_dump() == expected
        assert list(item.model_dump()) == list(FIELD_SOURCE)


def test_warehouses_deletion_and_local_cases() -> None:
    data: dict[str, schema.Warehouses] = {
        label: replay(*load_sample(label)) for label in ("local", "active", "deleted", "combined", "empty")
    }
    for label, status in (("active", 0), ("deleted", 1)):
        assert {item.is_deleted for item in data[label].data} == {status}
    sets = {
        label: {(item.warehouse_id, item.is_deleted) for item in result.data}
        for label, result in data.items()
    }
    assert sets["active"].isdisjoint(sets["deleted"])
    assert sets["combined"] == sets["active"] | sets["deleted"]
    assert all(item.overseas_warehouse_subtype == 0 for item in data["local"].data)
    assert data["local"].response_count > 0
    assert data["empty"].data == []


def test_warehouses_docstring_uses_sanitized_pair() -> None:
    entry, payload = load_sample("main")
    doc = inspect.getdoc(WarehouseAPI.Warehouses)
    assert doc is not None
    _, call_text, output_text = doc.split(".. code-block:: python")
    call_code = textwrap.dedent(call_text).strip()
    compile(call_code, "<Warehouses example>", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    stmt, printer = ast.parse(call_code).body
    assert isinstance(stmt, ast.Assign) and isinstance(stmt.value, ast.Await)
    assert isinstance(stmt.value.value, ast.Call)
    call = stmt.value.value
    assert ast.unparse(call.func) == "client.warehouse.Warehouses"
    assert {item.arg: ast.literal_eval(item.value) for item in call.keywords} == entry["arguments"]
    assert ast.unparse(printer) == "print(result.model_dump())"
    given = ast.literal_eval(textwrap.dedent(output_text).strip())
    expected = replay(entry, payload).model_dump()
    expected["data"] = expected["data"][:1]
    assert given == expected
    assert list(given["data"][0]) == list(FIELD_SOURCE)
    assert all(info.examples == [given["data"][0][name]] for name, info in schema.Warehouse.model_fields.items())
