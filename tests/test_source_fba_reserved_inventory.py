"""Replay sanitized FBA inventory reports through the public SDK."""
from __future__ import annotations

import ast
import asyncio
from hashlib import sha256
import json
from pathlib import Path

import pytest

from documentation_contract import documentation_example
from lingxingapi.errors import InvalidParametersError
from lingxingapi.source.api import SourceAPI
from lingxingapi.source.route import FBA_RESERVED_INVENTORY
from support.source_fba_reserved_inventory import ENDPOINT, LABELS, PREFIX, validate_collection, verify_response

ROOT = Path(__file__).parent / "fixtures/source/fba_reserved_inventory"


def _manifest() -> dict:
    return json.loads((ROOT / f"{PREFIX}-manifest.json").read_bytes())


def _fixture(label: str) -> tuple[dict, dict]:
    entry = next(item for item in _manifest()["samples"] if item["label"] == label)
    payload = (ROOT / entry["fixture"]).read_bytes()
    assert sha256(payload).hexdigest() == entry["sha256"]
    record = json.loads(payload)
    assert record["source"] == "local_raw" and record["endpoint"] == ENDPOINT
    return entry["request"], record["response"]


class Replay:
    def __init__(self, request: dict, response: dict) -> None:
        self.request = request
        self.response = response
        self.calls = 0

    async def _request_with_sign(self, method: str, url: str, *, body: dict) -> dict:
        self.calls += 1
        assert (method, url, body) == ("POST", FBA_RESERVED_INVENTORY, self.request)
        return self.response


@pytest.mark.parametrize("label", LABELS)
def test_public_sdk_replay(label: str) -> None:
    request, response = _fixture(label)
    client = Replay(request, response)
    assert asyncio.run(SourceAPI.FbaReservedInventory(client, **request)).model_dump() == verify_response(response).model_dump()
    assert client.calls == 1


def test_frozen_relations_and_documented_result() -> None:
    validate_collection(_manifest(), {label: _fixture(label)[1] for label in LABELS})
    req, raw = _fixture("first")
    parsed, example = documentation_example(SourceAPI.FbaReservedInventory)
    call = {item.arg: ast.literal_eval(item.value) for item in parsed.keywords}
    assert call == req
    result = asyncio.run(SourceAPI.FbaReservedInventory(Replay(req, raw), **call)).model_dump()
    assert example == {**result, "data": result["data"][:1]}


@pytest.mark.parametrize("args", [{"sid": -1}, {"sid": 90001, "offset": -1}, {"sid": 90001, "length": -1}])
def test_validation_before_transport(args: dict) -> None:
    client = Replay({}, {})
    with pytest.raises(InvalidParametersError):
        asyncio.run(SourceAPI.FbaReservedInventory(client, **args))
    assert client.calls == 0
