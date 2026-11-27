"""Replay approved Source.FbmReturnOrders fixtures through the public SDK offline."""
from __future__ import annotations

import ast
import asyncio
from hashlib import sha256
import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from documentation_contract import documentation_example, validate_output_structure
from lingxingapi.source import param, route, schema
from lingxingapi.source.api import SourceAPI

ROOT = Path(__file__).parent / "fixtures/source/fbm_return_orders"
MANIFEST = "source_fbm_return_orders-manifest.json"
ENTRIES = json.loads((ROOT / MANIFEST).read_bytes())["samples"]
HIT = next(entry for entry in ENTRIES if entry["label"] == "nonempty")
WIRE = {name: field.validation_alias or name for name, field in schema.FbmReturnOrder.model_fields.items()}
PUBLIC_ORDER = """
sid seller_name country
amazon_order_id return_record_id order_hash is_prime
asin msku lsku product_name brand title category asin_url image_url
order_qty return_qty currency_code order_amt refund_amt invoice_number
return_status return_type return_reason return_resolution return_note tags
rma_number rma_provider return_carrier tracking_number label_type label_cost_amt label_payer
is_within_policy is_a_to_z_claim safet_claim_id safet_claim_reason safet_claim_state safet_claim_reimbursement_amt safet_claim_time
order_date return_date return_delivery_date sync_time_ts
""".split()


class Replay:
    _handle_response_data = SourceAPI._handle_response_data

    def __init__(self, expected: dict[str, object], raw: dict[str, Any]) -> None:
        self.expected = expected
        self.content = json.dumps(raw, ensure_ascii=False, allow_nan=False).encode()
        self.calls = 0

    async def _request_with_sign(self, method: str, url: str, *, body: dict[str, object]) -> object:
        assert (method, url, body) == ("POST", route.FBM_RETURN_ORDERS, self.expected)
        self.calls += 1
        return self._handle_response_data(url, self.content, False)


def read_fixture(entry: dict[str, Any]) -> dict[str, Any]:
    name = f"source_fbm_return_orders-{entry['label']}.json"
    assert entry["fixture"] == name
    path = ROOT / name
    assert path.is_file() and not path.is_symlink()
    content = path.read_bytes()
    assert sha256(content).hexdigest() == entry["sha256"]
    value = json.loads(content)
    assert set(value) == {"source", "endpoint", "response"}
    assert value["source"] == "local_raw" and value["endpoint"] == "source.FbmReturnOrders"
    return value["response"]


def replay(entry: dict[str, Any], raw: dict[str, Any]) -> schema.FbmReturnOrders:
    client = Replay(entry["request"], raw)
    result = asyncio.run(SourceAPI.FbmReturnOrders(client, **entry["arguments"]))
    assert client.calls == 1
    return result


@pytest.mark.parametrize("entry", ENTRIES, ids=lambda entry: entry["label"])
def test_public_sdk_replay(entry: dict[str, Any]) -> None:
    raw = read_fixture(entry)
    assert set(raw) == {"code", "data", "error_details", "message", "request_id", "response_time", "total"}
    assert type(raw["code"]) is int and raw["code"] == 0
    assert type(raw["total"]) is int and type(raw["data"]) is list and raw["total"] >= len(raw["data"])
    assert raw["request_id"] == "123B44C1-ECBC-251A-D3F9-E0D49B2DEC85"
    assert raw["response_time"] == "2001-05-07 05:14:42"
    result = replay(entry, raw)
    assert result.response_count == len(raw["data"]) and result.total_count == raw["total"]
    for row, public in zip(raw["data"], result.model_dump()["data"], strict=True):
        assert set(row) == set(WIRE.values())
        assert list(public) == PUBLIC_ORDER and public["sid"] == entry["request"]["sid"]
        for name, source in WIRE.items():
            wire_value = row[source]
            if name == "safet_claim_reimbursement_amt":
                expected = 0.0 if wire_value in (None, "") else float(wire_value)
            elif name in {"order_amt", "refund_amt", "label_cost_amt"}:
                expected = float(wire_value)
            else:
                expected = wire_value
            assert type(public[name]) is type(expected) and public[name] == expected


def test_unique_samples_and_preserved_relationships() -> None:
    assert len(ENTRIES) == 27
    assert {p.name for p in ROOT.glob("*.json")} == {e["fixture"] for e in ENTRIES} | {MANIFEST}
    assert len({json.dumps(e["request"], sort_keys=True) for e in ENTRIES}) == 27
    assert {e["request"].get("date_type") for e in ENTRIES} == {None, 1, 2}
    raw = {entry["label"]: read_fixture(entry) for entry in ENTRIES}
    assert sum(bool(item["data"]) for item in raw.values()) == 1
    assert all(not raw[e["label"]]["data"] for e in ENTRIES if e["request"].get("date_type") == 2)
    hit = raw["nonempty"]
    assert len(hit["data"]) == hit["total"] == 2
    a, b = hit["data"]
    assert a["order_id"] == b["order_id"]
    assert all(a[k] != b[k] for k in ("id", "order_hash", "rma_id", "tracking_id"))
    for row in (a, b):
        assert row["seller_sku"] == row["local_sku"]
        assert row["asin_url"].split("://", 1)[1] == f"product.example.invalid/dp/{row['asin']}"
        assert row["pic_url"].split("://", 1)[1].startswith("image.example.invalid/")
        assert row["tag_type_ids"] == []
        assert all(row[k] == "" for k in ("invoice_number", "safet_claim_id", "remark", "category_title_path"))


def test_paired_documentation() -> None:
    call, shown = documentation_example(SourceAPI.FbmReturnOrders)
    validate_output_structure(shown, schema.FbmReturnOrders)
    assert {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords} == HIT["arguments"]
    result = replay(HIT, read_fixture(HIT)).model_dump()
    assert shown == {**result, "data": result["data"][:1]}
    assert shown["response_count"] == shown["total_count"] == len(result["data"]) == 2
    assert list(shown["data"][0]) == PUBLIC_ORDER
    assert schema.FbmReturnOrders.model_fields["data"].examples == [shown["data"]]
    for name, value in shown["data"][0].items():
        assert schema.FbmReturnOrder.model_fields[name].examples == [value]
    for name, value in HIT["arguments"].items():
        assert param.FbmReturnOrders.model_fields[name].examples == [value]


@pytest.mark.parametrize("field", PUBLIC_ORDER)
def test_required_and_explicit_null(field: str) -> None:
    key = WIRE[field]
    for row in read_fixture(HIT)["data"]:
        with pytest.raises(ValidationError) as missing:
            schema.FbmReturnOrder.model_validate({k: v for k, v in row.items() if k != key})
        assert missing.value.errors(include_input=False)[0]["loc"] == (key,)
        if field == "safet_claim_reimbursement_amt":
            for value in (None, ""):
                result = schema.FbmReturnOrder.model_validate({**row, key: value})
                assert result.safet_claim_reimbursement_amt == 0.0
        else:
            with pytest.raises(ValidationError) as null:
                schema.FbmReturnOrder.model_validate({**row, key: None})
            assert null.value.errors(include_input=False)[0]["loc"] == (key,)


@pytest.mark.parametrize("key", ["id", "return_record_id"])
def test_id_is_not_a_request_filter(key: str) -> None:
    raw = read_fixture(HIT)
    client = Replay(HIT["request"], raw)
    with pytest.raises(TypeError, match=key):
        asyncio.run(SourceAPI.FbmReturnOrders(client, **HIT["arguments"], **{key: 1}))
    assert client.calls == 0
