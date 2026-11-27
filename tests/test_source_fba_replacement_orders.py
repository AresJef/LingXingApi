"""Replay Source.FbaReplacementOrders' formal sanitized response collection offline."""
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

ROOT = Path(__file__).parent / "fixtures/source/fba_replacement_orders"
MANIFEST = json.loads((ROOT / "source_fba_replacement_orders-manifest.json").read_bytes())
ENTRIES = MANIFEST["samples"]
LABELS = (
    "mx-0", "mx-1", "in-0", "in-1",
    "0-0", "0-1", "1-0", "1-1", "2-0", "2-1", "3-0", "3-1",
    "01-baseline", "02-find-nonempty", "03-find-nonempty", "04-find-nonempty", "06-second-page",
    "07-one-row-overlap", "08-past-end-page", "09-upper-half", "10-adjacent-day",
    "11-zero-length", "14-equal-window", "15-reverse-window", "16-no-optional-fields",
    "17-default-explicit", "18-length-above-default", "19-unknown-shop", "20-stable-repeat",
    "0001-recent-year-US", "0002-recent-year-US",
)
KEYS = {x.validation_alias or n for n, x in schema.FbaReplacementOrder.model_fields.items()}


class Replay:
    _handle_response_data = SourceAPI._handle_response_data

    def __init__(self, wire: dict[str, object], data: bytes) -> None:
        self.wire = wire
        self.data = data
        self.calls = 0

    async def _request_with_sign(self, method: str, url: str, *, body: dict[str, object]) -> object:
        assert (method, url, body) == ("POST", route.FBA_REPLACEMENT_ORDERS, self.wire)
        self.calls += 1
        return self._handle_response_data(url, self.data, False)

def sample(entry: dict) -> dict:
    name = f"source_fba_replacement_orders-{entry['label']}.json"
    assert entry["fixture"] == name
    fixture = ROOT / name
    assert not fixture.is_symlink() and fixture.is_file()
    data = fixture.read_bytes()
    assert sha256(data).hexdigest() == entry["sha256"]
    rec = json.loads(data)
    assert set(rec) == {"source", "endpoint", "response"}
    assert rec["source"] == "local_raw" and rec["endpoint"] == "source.FbaReplacementOrders"
    return rec["response"]

@pytest.mark.parametrize("entry", ENTRIES, ids=lambda entry: entry["label"])
def test_public_sdk_replay(entry: dict) -> None:
    raw = sample(entry)
    assert set(raw) == {"code", "data", "error_details", "message", "request_id", "response_time", "total"}
    assert type(raw["code"]) is int and raw["code"] == 0
    assert type(raw["total"]) is int and type(raw["data"]) is list and raw["total"] >= len(raw["data"])
    assert raw["request_id"] == "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85" and raw["response_time"] == "2001-05-07 05:14:42"
    client = Replay(entry["request"], json.dumps(raw, ensure_ascii=False, allow_nan=False).encode())
    result = asyncio.run(SourceAPI.FbaReplacementOrders(client, **entry["arguments"]))
    assert client.calls == 1 and result.response_count == len(raw["data"]) and result.total_count == raw["total"]
    for row, item in zip(raw["data"], result.data, strict=True):
        assert set(row) == KEYS
        assert item.sid == entry["request"]["sid"]
        assert item.replacement_time == row["shipment_date"]
        assert item.replacement_reason_desc == row["replacement_reason_msg"]
        for name, original in (("replacement_qty", "quantity"), ("replacement_reason_code", "replacement_reason_code"), ("sync_time_ts", "sync_time")):
            assert type(row[original]) is str and type(getattr(item, name)) is int
            assert getattr(item, name) == int(row[original])


def test_collection_sizes_and_known_boundaries() -> None:
    assert tuple(entry["label"] for entry in ENTRIES) == LABELS
    assert {p.name for p in ROOT.glob("*.json")} == {e["fixture"] for e in ENTRIES} | {"source_fba_replacement_orders-manifest.json"}
    raw = {entry["label"]: sample(entry) for entry in ENTRIES}
    assert set(e["arguments"].get("date_type") for e in ENTRIES) == {None}
    assert sum(len(x["data"]) for x in raw.values()) == 3
    assert sum(bool(x["data"]) for x in raw.values()) == 1
    assert raw["0001-recent-year-US"]["data"] == [] and raw["0001-recent-year-US"]["total"] == 0
    hit = raw["0002-recent-year-US"]
    assert len(hit["data"]) == 3 and hit["total"] == 574
    assert all(r["original_amazon_order_id"] != r["replacement_amazon_order_id"] for r in hit["data"])


def test_documented_pair_and_approved_order() -> None:
    entry = next(e for e in ENTRIES if e["label"] == "0002-recent-year-US")
    call, shown = documentation_example(SourceAPI.FbaReplacementOrders)
    validate_output_structure(shown, schema.FbaReplacementOrders)
    assert {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords} == entry["arguments"]
    raw = sample(entry)
    c = Replay(entry["request"], json.dumps(raw, ensure_ascii=False).encode())
    result = asyncio.run(SourceAPI.FbaReplacementOrders(c, **entry["arguments"]))
    actual = result.model_dump()
    assert len(actual["data"]) == 3 and c.calls == 1
    assert {**actual, "data": actual["data"][:1]} == shown
    row = shown["data"][0]
    order = tuple(schema.FbaReplacementOrder.model_fields)
    assert tuple(row) == order
    assert order[2:6] == ("original_amazon_order_id", "original_fulfillment_center_id", "replacement_amazon_order_id", "replacement_fulfillment_center_id")
    assert schema.FbaReplacementOrders.model_fields["data"].examples == [shown["data"]]
    for field, value in row.items():
        assert schema.FbaReplacementOrder.model_fields[field].examples == [value]
    for field in ("start_date", "end_date", "offset", "length"):
        assert param.FbaReplacementOrders.model_fields[field].examples == [entry["arguments"][field]]


@pytest.mark.parametrize("field", tuple(schema.FbaReplacementOrder.model_fields))
def test_item_missing_and_null_are_distinct(field: str) -> None:
    wire = schema.FbaReplacementOrder.model_fields[field].validation_alias or field
    entry = next(e for e in ENTRIES if e["label"] == "0002-recent-year-US")
    row = sample(entry)["data"][0]
    missing = {k: v for k, v in row.items() if k != wire}
    with pytest.raises(ValidationError):
        schema.FbaReplacementOrder.model_validate(missing)
    null = {**row, wire: None}
    with pytest.raises(ValidationError):
        schema.FbaReplacementOrder.model_validate(null)
