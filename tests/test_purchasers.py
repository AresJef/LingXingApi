"""Purchasers parameter matrix, live-fixture replay and documentation checks."""
from __future__ import annotations

import ast
import asyncio
import inspect
import re
from copy import deepcopy
from pathlib import Path

import pytest
from pydantic import ValidationError

from lingxingapi import errors
from lingxingapi.purchase.api import PurchaseAPI
from lingxingapi.purchase.route import PURCHASERS
from lingxingapi.purchase.schema import Purchaser, Purchasers
from purchasers_contract import verify_purchasers
from response_contract import ContractError, load_json_bytes
from sample_collection import load_collection

DIR: Path = Path(__file__).with_name("fixtures") / "purchase/purchasers"
ENDPOINT = "purchase.Purchasers"
CASES: dict[str, tuple[dict[str, int], int]] = {
    "default": ({}, 3), "first-one": ({"offset": 0, "length": 1}, 1),
    "second-one": ({"offset": 1, "length": 1}, 1), "first-two": ({"offset": 0, "length": 2}, 2),
    "length-only": ({"length": 1}, 1), "offset-only": ({"offset": 1}, 2),
    "offset-zero-only": ({"offset": 0}, 3), "length-zero": ({"offset": 0, "length": 0}, 3),
    "tail": ({"offset": 2, "length": 2}, 1), "at-end": ({"offset": 3, "length": 1}, 0),
    "past-end": ({"offset": 4, "length": 1}, 0), "length-1000": ({"offset": 0, "length": 1000}, 3),
    "length-1001": ({"offset": 0, "length": 1001}, 3), "default-control": ({}, 3),
    "ui-readback": ({}, 4),
}
OMIT: object = object()
REJECT: object = object()
VALUES: tuple[tuple[object, object], ...] = (
    (OMIT, OMIT), (None, OMIT), (0, 0), (1, 1), (2, 2), (3, 3), (4, 4), (500, 500),
    (1000, 1000), (1001, 1001), (" 02 ", 2), (2.0, 2), (False, REJECT), (True, REJECT),
    (-1, REJECT), (0.5, REJECT), ("x", REJECT), ("", REJECT), ([], REJECT), ({}, REJECT),
)


def raw_for(label: str) -> dict[str, object]:
    return load_json_bytes((DIR / f"purchasers-{label}.json").read_bytes())["response"]


class SigningBoundary:
    def __init__(self, raw: dict[str, object]) -> None:
        self.raw: dict[str, object] = raw
        self.calls: list[tuple[str, str, dict[str, object]]] = []

    async def _request_with_sign(self, method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        self.calls.append((method, url, body))
        return deepcopy(self.raw)


@pytest.mark.parametrize(("offset", "sent_offset"), VALUES)
@pytest.mark.parametrize(("length", "sent_length"), VALUES)
def test_purchasers_parameter_matrix(offset: object, sent_offset: object, length: object, sent_length: object) -> None:
    stub = SigningBoundary(raw_for("at-end"))
    args = {k: v for k, v in {"offset": offset, "length": length}.items() if v is not OMIT}
    if REJECT in (sent_offset, sent_length):
        with pytest.raises(errors.InvalidParametersError):
            asyncio.run(PurchaseAPI.Purchasers(stub, **args))
        assert stub.calls == []
    else:
        wire = {k: v for k, v in {"length": sent_length, "offset": sent_offset}.items() if v is not OMIT}
        result = asyncio.run(PurchaseAPI.Purchasers(stub, **args))
        assert stub.calls == [("POST", PURCHASERS, wire)]
        assert all(type(value) is int for value in stub.calls[0][2].values())
        assert result.data == [] and result.total_count == 3 and result.response_count == 0


def test_formal_purchasers_fixtures() -> None:
    _, samples, raws = load_collection(
        DIR / "purchasers-manifest.json", ENDPOINT, format="api-fixtures-v1"
    )
    assert tuple(samples) == tuple(CASES)
    baseline = verify_purchasers(raws["default"]).data
    added_rows = []
    for label, (wire, count) in CASES.items():
        raw = raws[label]
        sample = samples[label]
        assert sample["request"] == wire
        assert sample["fixture"] == f"purchasers-{label}.json"
        assert sample["scenario"] == ("empty_expected" if count == 0 else None)
        stub = SigningBoundary(raw)
        result = asyncio.run(PurchaseAPI.Purchasers(stub, **wire))
        assert stub.calls == [("POST", PURCHASERS, wire)]
        assert result.model_dump() == verify_purchasers(raw).model_dump()
        assert result.response_count == count
        assert result.total_count == (4 if label == "ui-readback" else 3)
        assert (raw["data"]["list"] is None) == (count == 0)
        offset = wire.get("offset", 0)
        if label == "ui-readback":
            baseline_ids = {row.purchasing_entity_id for row in baseline}
            assert len(baseline_ids) == 3
            added_rows = [row for row in result.data if row.purchasing_entity_id not in baseline_ids]
            assert [row for row in result.data if row.purchasing_entity_id in baseline_ids] == baseline
        else:
            assert result.data == baseline[offset:offset + count]
    assert len(added_rows) == 1
    assert all(added_rows[0].model_dump().values())


def test_purchasers_schema_does_not_relax_unrelated_shapes() -> None:
    empty = raw_for("at-end")
    empty["data"]["list"] = []
    assert verify_purchasers(empty).data == []
    del empty["data"]["list"]
    with pytest.raises(ContractError):
        verify_purchasers(empty)
    for value in (0, {}, "", False):
        malformed = raw_for("at-end")
        malformed["data"]["list"] = value
        with pytest.raises((ValidationError, errors.ResponseDataError)):
            Purchasers.model_validate(malformed)
    for key in raw_for("first-one")["data"]["list"][0]:
        malformed = raw_for("first-one")
        malformed["data"]["list"][0][key] = None
        with pytest.raises(ValidationError):
            Purchasers.model_validate(malformed)
        malformed = raw_for("first-one")
        del malformed["data"]["list"][0][key]
        with pytest.raises(ValidationError):
            Purchasers.model_validate(malformed)


def test_purchasers_documentation() -> None:
    from documentation_contract import documentation_example

    _, samples, raw = load_collection(DIR / "purchasers-manifest.json", ENDPOINT, format="api-fixtures-v1")
    label = "ui-readback"
    stub = SigningBoundary(raw[label])
    call, shown = documentation_example(PurchaseAPI.Purchasers)
    args = [ast.literal_eval(a) for a in call.args]
    kwargs = {k.arg: ast.literal_eval(k.value) for k in call.keywords}
    result = asyncio.run(PurchaseAPI.Purchasers(stub, *args, **kwargs))
    assert stub.calls == [("POST", PURCHASERS, samples[label]["request"])]
    dump = result.model_dump()
    assert (dump["response_count"], dump["total_count"]) == (4, 4)
    row, = [x for x in dump["data"] if x["purchasing_entity_id"] == 9004]
    dump["data"] = [row]
    assert Purchasers.model_fields["data"].examples == [[row]]
    assert {key: f.examples for key, f in Purchaser.model_fields.items()} == {key: [value] for key, value in row.items()}
    doc = inspect.getdoc(PurchaseAPI.Purchasers)
    assert "采购方主体（公司主体）" in doc
    assert doc.count(".. code-block:: python") == 2
    assert shown == dump
    assert re.search(r"^\s*length \(int \| None\): .*500", doc, re.MULTILINE)
