"""Offline request, response, and privacy contracts for Source.FbaRemovalOrders."""
from __future__ import annotations

import ast
import asyncio
from hashlib import sha256
import json
from pathlib import Path

import pytest

from documentation_contract import documentation_example
from lingxingapi import errors
from lingxingapi.source.api import SourceAPI
from lingxingapi.source.route import FBA_REMOVAL_ORDERS
from lingxingapi.source.schema import FbaRemovalOrder, FbaRemovalOrders
from response_contract import ContractError
from support.source_fba_removal_orders import (
    DIAGNOSTIC_LABELS, ENDPOINT, LABELS, PREFIX, validate_collection, verify_response,
)

FIXTURES: Path = Path(__file__).parent / "fixtures/source/fba_removal_orders"
SCENARIOS: tuple[str, ...] = tuple(label for label in LABELS if label not in DIAGNOSTIC_LABELS)
FORMULA: str = "requested_qty = processing_qty + shipped_qty + disposed_qty + cancelled_qty"


def _manifest() -> dict[str, object]:
    return json.loads((FIXTURES / (PREFIX + "-manifest.json")).read_bytes())


def _fixture(label: str) -> tuple[dict[str, object], dict[str, object]]:
    entry = next(entry for entry in _manifest()["samples"] if entry["label"] == label)
    payload = (FIXTURES / entry["fixture"]).read_bytes()
    assert sha256(payload).hexdigest() == entry["sha256"]
    fixture = json.loads(payload)
    assert fixture["endpoint"] == ENDPOINT and fixture["source"] == "local_raw"
    return entry["request"], fixture["response"]


class _Replay:
    def __init__(self, expected: dict[str, object], response: dict[str, object]) -> None:
        self.expected = expected
        self.response = response

    async def _request_with_sign(
        self, method: str, url: str, *, body: dict[str, object]
    ) -> dict[str, object]:
        assert (method, url, body) == ("POST", FBA_REMOVAL_ORDERS, self.expected)
        return self.response


def _replay(wire: dict[str, object], raw: dict[str, object]) -> FbaRemovalOrders:
    args = wire.copy()
    wire_date_type = args.pop("search_field_time")
    args["date_type"] = "update_date" if wire_date_type == "last_updated_date" else wire_date_type
    return asyncio.run(SourceAPI.FbaRemovalOrders(_Replay(wire, raw), **args))


@pytest.mark.parametrize("label", SCENARIOS)
def test_fixtures_replay_through_sdk(label: str) -> None:
    request, raw = _fixture(label)
    assert _replay(request, raw).model_dump() == verify_response(raw).model_dump()


def test_documented_example_matches_sanitized_source() -> None:
    request, raw = _fixture("01-baseline")
    call, shown = documentation_example(SourceAPI.FbaRemovalOrders)
    args = {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords}
    result = asyncio.run(SourceAPI.FbaRemovalOrders(_Replay(request, raw), **args)).model_dump()
    result["data"] = result["data"][:1]
    example = shown["data"][0]
    assert result == shown and list(example) == list(FbaRemovalOrder.model_fields)
    assert all(field.examples == [example[k]] for k, field in FbaRemovalOrder.model_fields.items())
    assert FbaRemovalOrders.model_fields["data"].examples == [[example]]
    assert FORMULA in FbaRemovalOrder.model_fields["requested_qty"].description
    assert FORMULA in SourceAPI.FbaRemovalOrders.__doc__


def test_collection_published_only_success_and_clears_addresses() -> None:
    manifest = _manifest()
    validate_collection(manifest, {label: _fixture(label)[1] for label in SCENARIOS})
    assert manifest["diagnostics"] == [{"label": "19-unknown-shop", "code": 500, "http_status": 200}]
    assert not tuple(FIXTURES.glob("*unknown-shop*"))


def test_new_wire_keys_are_not_silently_dropped_at_acceptance() -> None:
    _, raw = _fixture("01-baseline")
    raw["data"][0]["unregistered"] = ""
    with pytest.raises(ContractError):
        verify_response(raw)


def test_none_date_type_is_rejected_before_transport() -> None:
    async def call() -> FbaRemovalOrders:
        return await SourceAPI.FbaRemovalOrders(_Replay({}, {}), 0, "2026-01-01", "2026-01-02", date_type=None)
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(call())
