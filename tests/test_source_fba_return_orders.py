"""Replay Source.FbaReturnOrders' formal sanitized response collection offline."""
from __future__ import annotations
import asyncio
import ast
from hashlib import sha256
import json
from pathlib import Path
import pytest
from lingxingapi.source.api import SourceAPI
from lingxingapi.source import param, route, schema
from pydantic import ValidationError
from documentation_contract import documentation_example, validate_output_structure

ROOT = Path(__file__).parent / "fixtures/source/fba_return_orders"
MANIFEST = json.loads((ROOT / "source_fba_return_orders-manifest.json").read_bytes())
ENTRIES = MANIFEST["samples"]
LABELS = (
    "return-1", "return-2", "updated-1", "updated-2", "first-two", "second-row", "repeat",
    "01-baseline", "02-find-nonempty", "03-find-nonempty", "04-explicit-date-type-1",
    "05-date-type-2", "06-second-page", "07-one-row-overlap", "08-past-end-page",
    "09-upper-half", "10-adjacent-day", "11-zero-length", "12-unknown-type",
    "14-equal-window", "15-reverse-window", "16-no-optional-fields", "17-default-explicit",
    "18-length-above-default", "19-unknown-shop", "20-stable-repeat",
)
KEYS = {x.validation_alias or n for n, x in schema.FbaReturnOrder.model_fields.items()}
CLEARED = ("customer_comments", "remark")

class Replay:
    _handle_response_data = SourceAPI._handle_response_data

    def __init__(self, wire: dict[str, object], data: bytes) -> None:
        self.wire = wire
        self.data = data
        self.calls = 0

    async def _request_with_sign(self, method: str, url: str, *, body: dict[str, object]) -> object:
        assert (method, url, body) == ("POST", route.FBA_RETURN_ORDERS, self.wire)
        self.calls += 1
        return self._handle_response_data(url, self.data, False)

def sample(entry: dict) -> dict:
    name = f"source_fba_return_orders-{entry['label']}.json"
    assert entry["fixture"] == name
    fixture = ROOT / name
    assert not fixture.is_symlink() and fixture.is_file()
    data = fixture.read_bytes()
    assert sha256(data).hexdigest() == entry["sha256"]
    rec = json.loads(data)
    assert set(rec) == {"source", "endpoint", "response"}
    assert rec["source"] == "local_raw" and rec["endpoint"] == "source.FbaReturnOrders"
    return rec["response"]

@pytest.mark.parametrize("entry", ENTRIES, ids=lambda entry: entry["label"])
def test_public_sdk_replay(entry: dict) -> None:
    raw = sample(entry)
    assert set(raw) == {"code", "data", "error_details", "message", "request_id", "response_time", "total"}
    assert type(raw["code"]) is int and raw["code"] == 0
    assert type(raw["total"]) is int and type(raw["data"]) is list and raw["total"] >= len(raw["data"])
    assert raw["request_id"] == "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85" and raw["response_time"] == "2001-05-07 05:14:42"
    client = Replay(entry["request"], json.dumps(raw, ensure_ascii=False, allow_nan=False).encode())
    result = asyncio.run(SourceAPI.FbaReturnOrders(client, **entry["arguments"]))
    assert client.calls == 1 and result.response_count == len(raw["data"]) and result.total_count == raw["total"]
    for row, item in zip(raw["data"], result.data, strict=True):
        assert set(row) == KEYS
        assert all(row[k] == "" for k in CLEARED)
        assert row["tag"] == [] and item.tags == []
        assert item.return_time == row["return_date"]
        assert item.return_date_loc == row["return_date_locale"]
        assert "return_time_utc" not in item.model_dump()


def test_pagination_and_repeat_preserve_identity() -> None:
    assert tuple(entry["label"] for entry in ENTRIES) == LABELS
    assert {p.name for p in ROOT.glob("*.json")} == {e["fixture"] for e in ENTRIES} | {"source_fba_return_orders-manifest.json"}
    raw = {entry["label"]: sample(entry) for entry in ENTRIES}
    def rows(label: str) -> list[tuple[int, str, str, str, str]]:
        return [(r["sid"], r["order_id"], r["sku"], r["fnsku"], r["license_plate_number"]) for r in raw[label]["data"]]
    assert sum(len(x["data"]) for x in raw.values()) == 14
    assert sum(bool(x["data"]) for x in raw.values()) == 5
    assert rows("first-two") == rows("repeat") and rows("second-row") == rows("first-two")[1:2]
    assert set(rows("return-1")) & set(rows("updated-2"))
    assert not rows("return-2") and not rows("updated-1")
    assert raw["12-unknown-type"]["data"] == []


def test_documented_pair_and_approved_order() -> None:
    entry = next(e for e in ENTRIES if e["label"] == "second-row")
    call, shown = documentation_example(SourceAPI.FbaReturnOrders)
    validate_output_structure(shown, schema.FbaReturnOrders)
    assert {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords} == entry["arguments"]
    raw = sample(entry)
    c = Replay(entry["request"], json.dumps(raw, ensure_ascii=False).encode())
    result = asyncio.run(SourceAPI.FbaReturnOrders(c, **entry["arguments"]))
    assert c.calls == 1 and result.model_dump() == shown
    row = shown["data"][0]
    order = tuple(schema.FbaReturnOrder.model_fields)
    assert tuple(row) == order
    assert order[order.index("return_note"):order.index("return_note") + 3] == ("return_note", "customer_comments", "tags")
    assert schema.FbaReturnOrders.model_fields["data"].examples == [shown["data"]]
    for field, value in row.items():
        assert schema.FbaReturnOrder.model_fields[field].examples == [value]
    for field in ("start_date", "end_date", "date_type", "offset", "length"):
        assert param.FbaReturnOrders.model_fields[field].examples == [entry["arguments"][field]]


@pytest.mark.parametrize("field", tuple(schema.FbaReturnOrder.model_fields))
def test_item_missing_and_null_are_distinct(field: str) -> None:
    wire = schema.FbaReturnOrder.model_fields[field].validation_alias or field
    entry = next(e for e in ENTRIES if e["label"] == "second-row")
    row = sample(entry)["data"][0]
    missing = {k: v for k, v in row.items() if k != wire}
    with pytest.raises(ValidationError):
        schema.FbaReturnOrder.model_validate(missing)
    null = {**row, wire: None}
    with pytest.raises(ValidationError):
        schema.FbaReturnOrder.model_validate(null)


@pytest.mark.parametrize("name", ("tag_name", "tag_color"))
def test_tag_children_are_required_strings(name: str) -> None:
    empty_text_fields = {"tag_name": "", "tag_color": ""}
    with pytest.raises(ValidationError):
        schema.ReturnOrderTag.model_validate({k: v for k, v in empty_text_fields.items() if k != name})
    with pytest.raises(ValidationError):
        schema.ReturnOrderTag.model_validate({**empty_text_fields, name: None})
