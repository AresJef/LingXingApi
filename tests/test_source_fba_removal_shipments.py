"""Offline SDK and privacy checks for the frozen removal-shipment collection."""
from __future__ import annotations

import ast
import asyncio
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path

import pytest

from documentation_contract import documentation_example
from lingxingapi.source.api import SourceAPI
from lingxingapi.source.route import FBA_REMOVAL_SHIPMENTS
from lingxingapi.source.schema import FbaRemovalShipment, FbaRemovalShipments
from response_contract import ContractError
from support.source_fba_removal_shipments import ENDPOINT, LABELS, PREFIX, validate_collection, verify_response

FIXTURES: Path = Path(__file__).parent / "fixtures/source/fba_removal_shipments"


def _manifest() -> dict[str, object]:
    return json.loads((FIXTURES / (PREFIX + "-manifest.json")).read_bytes())


def _fixture(label: str) -> tuple[dict[str, object], dict[str, object]]:
    entry = next(e for e in _manifest()["samples"] if e["label"] == label)
    data = (FIXTURES / entry["fixture"]).read_bytes()
    assert sha256(data).hexdigest() == entry["sha256"]
    wrapper = json.loads(data)
    assert wrapper["source"] == "local_raw" and wrapper["endpoint"] == ENDPOINT
    return entry["request"], wrapper["response"]


class _Replay:
    def __init__(self, expected: dict[str, object], raw: dict[str, object]) -> None:
        self.expected = expected
        self.raw = raw

    async def _request_with_sign(self, method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        assert (method, url, body) == ("POST", FBA_REMOVAL_SHIPMENTS, self.expected)
        return self.raw


def _replay(request: dict[str, object], raw: dict[str, object], **kwargs: object) -> FbaRemovalShipments:
    return asyncio.run(SourceAPI.FbaRemovalShipments(_Replay(request, raw), **(kwargs or request)))


@pytest.mark.parametrize("label", LABELS)
def test_fixtures_replay_through_the_sdk(label: str) -> None:
    request, raw = _fixture(label)
    result = _replay(request, raw)
    assert result.model_dump() == verify_response(raw).model_dump()
    for item, row in zip(result.data, raw["data"], strict=True):
        assert item.uuid == row["uuid_new"] and item.uuid != row["uuid"]
        assert item.uuid_seq == row["uuid_num_new"]
        assert int(datetime.fromisoformat(item.shipment_time).timestamp()) == item.shipment_time_ts
        assert all(v == "" for v in item.ship_to_address.model_dump().values())


def test_manifest_relationships_and_documentation() -> None:
    validate_collection(_manifest(), {label: _fixture(label)[1] for label in LABELS})
    request, raw = _fixture("both-agree")
    call, example = documentation_example(SourceAPI.FbaRemovalShipments)
    args = {k.arg: ast.literal_eval(k.value) for k in call.keywords}
    output = _replay(request, raw, **args).model_dump()
    output["data"] = output["data"][:1]
    assert output == example and list(example["data"][0]) == list(FbaRemovalShipment.model_fields)
    assert FbaRemovalShipments.model_fields["data"].examples == [example["data"]]
    assert all(f.examples == [example["data"][0][k]] for k, f in FbaRemovalShipment.model_fields.items())


def test_sdk_accepts_explicit_official_null_but_not_missing() -> None:
    request, raw = _fixture("both-agree")
    row = raw["data"][0]
    row.update(sid=0, mid=None, marketplace=None)
    item = _replay(request, raw).data[0]
    assert (item.sid, item.mid, item.country) == (0, 0, "")
    assert verify_response(raw).data[0] == item
    for field in ("mid", "marketplace"):
        original = row.pop(field)
        with pytest.raises(ContractError):
            verify_response(raw)
        row[field] = original


def test_nested_missing_and_extra_keys_are_not_silently_accepted() -> None:
    _, raw = _fixture("both-agree")
    raw["data"][0]["delivery_info"]["unknown"] = "demo"
    with pytest.raises(ContractError):
        verify_response(raw)
