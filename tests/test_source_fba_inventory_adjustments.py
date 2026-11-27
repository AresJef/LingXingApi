"""Offline replay of explicitly sanitized FBA inventory adjustment evidence."""
from __future__ import annotations

import ast
import asyncio
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from documentation_contract import documentation_example
from lingxingapi.errors import InvalidParametersError
from lingxingapi.source.api import SourceAPI
from lingxingapi.source.param import FbaInventoryAdjustments as Parameter
from lingxingapi.source.route import FBA_INVENTORY_ADJUSTMENTS
from lingxingapi.source.schema import FbaInventoryAdjustment
from support.source_fba_inventory_adjustments import ENDPOINT, LABELS, PREFIX, validate_collection, verify_response

ROOT = Path(__file__).parent / "fixtures/source/fba_inventory_adjustments"


def _manifest() -> dict[str, Any]:
    return json.loads((ROOT / f"{PREFIX}-manifest.json").read_bytes())


def _fixture(label: str) -> tuple[dict[str, Any], dict[str, Any]]:
    entry = next(item for item in _manifest()["samples"] if item["label"] == label)
    payload = (ROOT / entry["fixture"]).read_bytes()
    assert sha256(payload).hexdigest() == entry["sha256"]
    wrapper = json.loads(payload)
    assert wrapper["source"] == "local_raw" and wrapper["endpoint"] == ENDPOINT
    return entry["request"], wrapper["response"]


def _args(request: dict[str, Any]) -> dict[str, Any]:
    args = dict(request)
    if "sids" in args:
        args["sids"] = [int(value) for value in args["sids"].split(",")]
    if args.get("search_field") == "item_name":
        args["search_field"] = "title"
    return args


class Replay:
    def __init__(self, request: dict[str, Any], response: dict[str, Any]) -> None:
        self.request = request
        self.response = response
        self.calls = 0

    async def _request_with_sign(self, method: str, url: str, *, body: dict[str, Any]) -> dict[str, Any]:
        self.calls += 1
        assert (method, url, body) == ("POST", FBA_INVENTORY_ADJUSTMENTS, self.request)
        return deepcopy(self.response)


@pytest.mark.parametrize("label", LABELS)
def test_public_sdk_replay(label: str) -> None:
    request, response = _fixture(label)
    client = Replay(request, response)
    assert asyncio.run(SourceAPI.FbaInventoryAdjustments(client, **_args(request))).model_dump() == verify_response(response).model_dump()
    assert client.calls == 1


def test_frozen_relations_and_documented_result() -> None:
    validate_collection(_manifest(), {label: _fixture(label)[1] for label in LABELS})
    req, raw = _fixture("msku-hit")
    call, example = documentation_example(SourceAPI.FbaInventoryAdjustments)
    args = {item.arg: ast.literal_eval(item.value) for item in call.keywords}
    assert args == _args(req)
    result = asyncio.run(SourceAPI.FbaInventoryAdjustments(Replay(req, raw), **args)).model_dump()
    assert example == result
    assert tuple(example["data"][0]) == tuple(FbaInventoryAdjustment.model_fields)


@pytest.mark.parametrize("key", tuple(field.validation_alias or name for name, field in FbaInventoryAdjustment.model_fields.items()))
@pytest.mark.parametrize("missing", [False, True])
def test_response_fields_reject_null_and_missing(key: str, missing: bool) -> None:
    _, raw = _fixture("msku-hit")
    row = raw["data"][0]
    if missing:
        del row[key]
    else:
        row[key] = None
    with pytest.raises(ValidationError):
        FbaInventoryAdjustment.model_validate(row)


BASE = {"start_date": "2026-10-01", "end_date": "2026-10-31"}


@pytest.mark.parametrize("args", [{"sids": []}, {"sids": [1, "?" ]}, {"sids": -1}, {"search_field": ""},
                                   {"search_value": ""}, {"start_date": "bad"}, {"offset": -1}, {"length": -1}])
def test_invalid_before_transport(args: dict[str, Any]) -> None:
    client = Replay({}, {})
    with pytest.raises(InvalidParametersError):
        asyncio.run(SourceAPI.FbaInventoryAdjustments(client, **(BASE | args)))
    assert client.calls == 0


@pytest.mark.parametrize("length", [0, 1, 20, 10000, 10001])
def test_nonnegative_page_size_is_forwarded(length: int) -> None:
    assert Parameter.model_validate(BASE | {"length": length}).model_dump_params() == BASE | {"length": length}
