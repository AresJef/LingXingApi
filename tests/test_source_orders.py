"""Replay Source.Orders' formal sanitized response collection offline."""
from __future__ import annotations
import asyncio
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import pytest
from lingxingapi.source.api import SourceAPI
from lingxingapi.source import param, route, schema
from pydantic import ValidationError
from documentation_contract import documentation_example, validate_output_structure

ROOT = Path(__file__).parent / "fixtures/source/orders"
MANIFEST = json.loads((ROOT / "source_orders-manifest.json").read_bytes())
ENTRIES = MANIFEST["samples"]
LABELS = (
    "01-baseline", "02-find-nonempty", "03-find-nonempty", "04-explicit-date-type-1",
    "05-date-type-2", "06-second-page", "07-one-row-overlap", "08-past-end-page",
    "09-upper-half", "10-adjacent-day", "11-zero-length", "12-unknown-type",
    "13-zero-type", "14-equal-window", "15-reverse-window", "16-no-optional-fields",
    "17-default-explicit", "18-length-above-default", "19-unknown-shop", "20-stable-repeat",
)
KEYS = {x.validation_alias or n for n, x in schema.Order.model_fields.items()}
EMPTY_GEO = ("ship_state", "ship_city", "ship_postal_code")

class Replay:
    _handle_response_data = SourceAPI._handle_response_data

    def __init__(self, wire: dict[str, object], data: bytes) -> None:
        self.wire = wire
        self.data = data
        self.calls = 0

    async def _request_with_sign(self, method: str, url: str, *, body: dict[str, object]) -> object:
        assert (method, url, body) == ("POST", route.ORDERS, self.wire)
        self.calls += 1
        return self._handle_response_data(url, self.data, False)

def sample(entry: dict) -> dict:
    name = f"source_orders-{entry['label']}.json"
    assert entry["fixture"] == name
    fixture = ROOT / name
    assert not fixture.is_symlink() and fixture.is_file()
    data = fixture.read_bytes()
    assert sha256(data).hexdigest() == entry["sha256"]
    rec = json.loads(data)
    assert set(rec) == {"source", "endpoint", "response"}
    assert rec["source"] == "local_raw" and rec["endpoint"] == "source.Orders"
    return rec["response"]

@pytest.mark.parametrize("entry", ENTRIES, ids=lambda entry: entry["label"])
def test_public_sdk_replay(entry: dict) -> None:
    raw = sample(entry)
    assert set(raw) == {"code", "data", "error_details", "message", "request_id", "response_time", "total"}
    assert type(raw["code"]) is int and raw["code"] == 0
    assert type(raw["total"]) is int and type(raw["data"]) is list and raw["total"] >= len(raw["data"])
    assert raw["request_id"] == "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85" and raw["response_time"] == "2001-05-07 05:14:42"
    client = Replay(entry["request"], json.dumps(raw, ensure_ascii=False, allow_nan=False).encode())
    result = asyncio.run(SourceAPI.Orders(client, **entry["arguments"]))
    assert client.calls == 1 and result.response_count == len(raw["data"]) and result.total_count == raw["total"]
    for row, item in zip(raw["data"], result.data, strict=True):
        assert set(row) == KEYS | {"hide_time"}
        assert all(row[k] == "" for k in EMPTY_GEO) and row["url"] == ""
        assert re.fullmatch(r"2001-01-01 00:00:\d\d", row["hide_time"])
        assert "hide_time" not in item.model_dump()
        assert item.sid == entry["request"]["sid"]

def test_pagination_and_repeat_preserve_identity() -> None:
    assert tuple(entry["label"] for entry in ENTRIES) == LABELS
    assert {p.name for p in ROOT.glob("*.json")} == {e["fixture"] for e in ENTRIES} | {"source_orders-manifest.json"}
    raw = {entry["label"]: sample(entry) for entry in ENTRIES}
    def rows(label: str) -> list[tuple[int, str, str]]:
        return [(r["sid"], r["amazon_order_id"], r["sku"]) for r in raw[label]["data"]]
    assert sum(len(r["data"]) for r in raw.values()) == 20
    assert rows("03-find-nonempty") == rows("04-explicit-date-type-1") == rows("20-stable-repeat")
    assert rows("07-one-row-overlap") == rows("03-find-nonempty")[1:2]
    assert not set(rows("06-second-page")) & set(rows("03-find-nonempty"))
    assert raw["08-past-end-page"]["data"] == [] and raw["08-past-end-page"]["total"] == 3
    assert rows("16-no-optional-fields") == rows("17-default-explicit") == rows("18-length-above-default")
    assert rows("12-unknown-type") == rows("13-zero-type")


def test_documented_pair_and_approved_order() -> None:
    entry = next(e for e in ENTRIES if e["label"] == "17-default-explicit")
    call, shown = documentation_example(SourceAPI.Orders)
    validate_output_structure(shown, schema.Orders)
    assert {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords} == entry["arguments"]
    raw = sample(entry)
    c = Replay(entry["request"], json.dumps(raw, ensure_ascii=False).encode())
    result = asyncio.run(SourceAPI.Orders(c, **entry["arguments"]))
    assert c.calls == 1 and result.model_dump() == shown
    row = shown["data"][0]
    order = tuple(schema.Order.model_fields)
    assert tuple(row) == order
    assert order[order.index("shipping_discount_amt") + 1] == "promotion_labels"
    assert schema.Orders.model_fields["data"].examples == [shown["data"]]
    extra = next(e for e in ENTRIES if e["label"] == "12-unknown-type")
    assert schema.Order.model_fields["promotion_labels"].examples == [sample(extra)["data"][1]["promotion_ids"]]
    for field in ("start_date", "end_date", "date_type"):
        assert param.Orders.model_fields[field].examples == [entry["arguments"][field]]


@pytest.mark.parametrize("field", tuple(schema.Order.model_fields))
def test_item_missing_and_null_are_distinct(field: str) -> None:
    wire = schema.Order.model_fields[field].validation_alias or field
    entry = next(e for e in ENTRIES if e["label"] == "17-default-explicit")
    row = sample(entry)["data"][0]
    missing = {k: v for k, v in row.items() if k != wire}
    with pytest.raises(ValidationError):
        schema.Order.model_validate(missing)
    null = {**row, wire: None}
    if field.endswith("_amt"):
        value = getattr(schema.Order.model_validate(null), field)
        assert type(value) is float and value == 0.0
    else:
        with pytest.raises(ValidationError):
            schema.Order.model_validate(null)
