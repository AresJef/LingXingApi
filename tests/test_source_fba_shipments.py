"""Offline contracts for the recipient phone in Source.FbaShipments."""

from __future__ import annotations

import ast
import asyncio
from hashlib import sha256
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from documentation_contract import documentation_example
from lingxingapi.source.api import SourceAPI
from lingxingapi.source.route import FBA_SHIPMENTS_V1
from lingxingapi.source.schema import FbaShipment
from response_contract import ContractError
from support.source_fba_shipments import DIAGNOSTIC_LABELS, ENDPOINT, LABELS, PREFIX, validate_collection, verify_response


def _wire_row() -> dict[str, object]:
    row: dict[str, object] = {}
    for name, field in FbaShipment.model_fields.items():
        alias = field.validation_alias
        assert alias is None or isinstance(alias, str)
        row[alias or name] = 1 if field.annotation is int else ""
    row["buyer_phone_number"] = "+12025550101"
    row["estimated_arrival_time"] = "not a modeled field"
    return row


class _OfflineRequest:
    def __init__(self, row: dict[str, object]) -> None:
        self.row = row

    async def _request_with_sign(
        self, method: str, url: str, *, body: dict[str, object]
    ) -> dict[str, object]:
        assert (method, url) == ("POST", FBA_SHIPMENTS_V1)
        assert body == {
            "sid": 1,
            "shipment_date_after": "2026-11-09 00:00:00",
            "shipment_date_before": "2026-11-16 00:00:00",
        }
        return {"code": 0, "message": "success", "data": [self.row], "total": 1}


@pytest.mark.parametrize("value, expected", [("+12025550102", "+12025550102"), ("", ""), (None, "")])
def test_recipient_phone_is_independent_of_buyer_phone(
    value: str | None, expected: str
) -> None:
    row = _wire_row()
    row["ship_phone_number"] = value
    result = asyncio.run(SourceAPI.FbaShipments(_OfflineRequest(row), 1, "2026-11-09", "2026-11-16"))
    actual = result.model_dump()["data"][0]
    assert actual["recipient_phone"] == expected
    assert actual["buyer_phone"] == row["buyer_phone_number"]
    assert "ship_phone_number" not in actual
    assert "estimated_arrival_time" not in actual


def test_recipient_phone_has_no_default() -> None:
    row = _wire_row()
    del row["ship_phone_number"]
    with pytest.raises(ValidationError) as error:
        asyncio.run(SourceAPI.FbaShipments(_OfflineRequest(row), 1, "2026-11-09", "2026-11-16"))
    assert [(issue["loc"], issue["type"]) for issue in error.value.errors(include_input=False)] == [
        (("data", 0, "ship_phone_number"), "missing")
    ]


def test_recipient_phone_order_and_documented_example() -> None:
    field = FbaShipment.model_fields["recipient_phone"]
    assert field.validation_alias == "ship_phone_number"
    assert field.is_required()
    _, shown = documentation_example(SourceAPI.FbaShipments)
    example = shown["data"][0]
    keys = list(FbaShipment.model_fields)
    pos = keys.index("recipient_phone")
    assert keys[pos - 1 : pos + 2] == ["recipient_name", "recipient_phone", "recipient_country_code"]
    assert list(example) == keys
    assert field.examples == [example["recipient_phone"]] == [""]


FIXTURES = Path(__file__).parent / "fixtures/source/fba_shipments"


def _fixture(label: str) -> tuple[dict, dict]:
    manifest = json.loads((FIXTURES / (PREFIX + "-manifest.json")).read_bytes())
    entry = next(x for x in manifest["samples"] if x["label"] == label)
    contents = (FIXTURES / entry["fixture"]).read_bytes()
    assert sha256(contents).hexdigest() == entry["sha256"]
    fixture = json.loads(contents)
    assert fixture["endpoint"] == ENDPOINT and fixture["source"] == "local_raw"
    return entry["request"], fixture["response"]


class _Replay:
    def __init__(self, expected: dict[str, object], response: dict) -> None:
        self.expected = expected
        self.response = response

    async def _request_with_sign(self, method: str, url: str, *, body: dict[str, object]) -> dict:
        assert (method, url) == ("POST", FBA_SHIPMENTS_V1)
        assert body == self.expected
        return self.response


@pytest.mark.parametrize("label", [name for name in LABELS if name not in DIAGNOSTIC_LABELS])
def test_verified_fixture_replays_through_sdk(label: str) -> None:
    request, raw = _fixture(label)
    sent = dict(request)
    sent.pop("amazon_order_id", None)  # Historical wire-only filters are evidence, not public kwargs.
    args = {**sent, "start_time": sent["shipment_date_after"], "end_time": sent["shipment_date_before"]}
    del args["shipment_date_after"], args["shipment_date_before"]
    response = asyncio.run(SourceAPI.FbaShipments(_Replay(sent, raw), **args))
    assert response.model_dump() == verify_response(raw).model_dump()
    assert all("estimated_arrival_time" in row for row in raw["data"])


def test_collection_identity_privacy_and_documentation() -> None:
    labels = [name for name in LABELS if name not in DIAGNOSTIC_LABELS]
    manifest = json.loads((FIXTURES / (PREFIX + "-manifest.json")).read_bytes())
    validate_collection(manifest, {label: _fixture(label)[1] for label in labels})
    request, raw = _fixture("baseline-0")
    call, shown = documentation_example(SourceAPI.FbaShipments)
    args = {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords}
    response = asyncio.run(SourceAPI.FbaShipments(_Replay(request, raw), **args)).model_dump()
    response["data"] = response["data"][:1]
    assert response == shown and list(shown["data"][0]) == list(response["data"][0])
    assert all(f.examples == [shown["data"][0][name]] for name, f in FbaShipment.model_fields.items())


def test_source_contract_rejects_new_unapproved_key() -> None:
    _, raw = _fixture("baseline-0")
    raw["data"][0]["some_unknown_key"] = ""
    with pytest.raises(ContractError):
        verify_response(raw)


def test_recipient_address_names_keep_the_original_shipping_aliases() -> None:
    aliases = {
        "recipient_country_code": "ship_country",
        "recipient_state": "ship_state",
        "recipient_city": "ship_city",
        "recipient_address1": "ship_address_1",
        "recipient_address2": "ship_address_2",
        "recipient_address3": "ship_address_3",
        "recipient_postcode": "ship_postal_code",
    }
    row = _wire_row()
    for alias in aliases.values():
        row[alias] = f"example-{alias}"
    result = asyncio.run(SourceAPI.FbaShipments(_OfflineRequest(row), 1, "2026-11-09", "2026-11-16"))
    output = result.model_dump()["data"][0]
    for name, alias in aliases.items():
        assert FbaShipment.model_fields[name].validation_alias == alias
        assert output[name] == row[alias]
        assert name.replace("recipient_", "buyer_") not in output
    assert output["buyer_name"] == row["buyer_name"]
    assert output["buyer_email"] == row["buyer_email"]
    assert output["buyer_phone"] == row["buyer_phone_number"]
