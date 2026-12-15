"""Read-only formal fixture and current raw/pass provenance checks."""

from __future__ import annotations

from support.collections import check_finance_collection, finance_fixture_path
from support.collections.finance_receivables import (
    collection_evidence,
    rows as response_rows,
)
from lingxingapi.finance import param

from pathlib import Path
import hashlib

import pytest

from finance_receivables_contract import validate_receivables_response
from response_contract import load_json_bytes

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/finance/receivables"


def test_all_public_responses_match_hashes_and_full_collection_relationships() -> None:

    path = FIXTURES / "receivables-manifest.json"
    manifest = load_json_bytes(path.read_bytes())
    assert (
        manifest["source"] == "local_raw"
        and manifest["endpoint"] == "finance.Receivables"
    )
    raws = {}
    for entry in manifest["samples"]:
        fixture = finance_fixture_path(path, entry)
        content = fixture.read_bytes()
        assert (
            not fixture.is_symlink()
            and hashlib.sha256(content).hexdigest() == entry["sha256"]
        )
        wrapper = load_json_bytes(content)
        assert set(wrapper) == {"source", "endpoint", "response"}
        assert (
            wrapper["source"] == "local_raw"
            and wrapper["endpoint"] == "finance.Receivables"
        )
        validate_receivables_response(wrapper["response"])
        raws[entry["label"]] = wrapper["response"]
    check_finance_collection(
        manifest,
        raws,
        collection_evidence,
        "79f316b808eccb1485ff69ace312072a3016aeab50ce1e7c3946233c5a97445d",
        parameter=param.Receivables,
        rows=response_rows,
    )
    from sample_collection import validate_fixture_inventory

    validate_fixture_inventory(manifest, raws, "receivables")
    assert (
        sum(len(raw["data"]) for raw in raws.values())
        == manifest["coverage"]["row_appearances"]
    )
    assert len(raws) == 76 and manifest["coverage"]["row_appearances"] == 3859
    assert manifest["coverage"]["observed_nonempty_months"] == 25
    assert manifest["coverage"]["nonempty_status1_rows"] == 0


@pytest.mark.parametrize(
    "public, legacy, wire, label",
    [
        (
            "opening_balance",
            "opening_balance",
            "beginningBalanceCurrencyAmount",
            "opening-balance",
        ),
        ("income_amt", "income", "incomeAmount", "income"),
        ("refund_amt", "refund", "refundAmount", "refund"),
        ("expense_amt", "spend", "spendAmount", "spend"),
        ("other_amt", "other", "other", "other"),
    ],
)
@pytest.mark.parametrize("direction", [0, 1])
def test_new_and_legacy_sort_names_replay_saved_complete_requests_and_ordered_rows(
    public: str, legacy: str, wire: str, label: str, direction: int
) -> None:
    import asyncio
    from collections import Counter
    from copy import deepcopy
    import json
    from types import SimpleNamespace

    from lingxingapi.finance import param, route
    from lingxingapi.finance.api import FinanceAPI

    manifest = load_json_bytes((FIXTURES / "receivables-manifest.json").read_bytes())
    entry = next(
        e for e in manifest["samples"] if f"-sort-{label}-{direction}-" in e["label"]
    )
    baseline = next(e for e in manifest["samples"] if "-sort-baseline-" in e["label"])
    raw = load_json_bytes((FIXTURES / entry["fixture"]).read_bytes())["response"]
    before = deepcopy(raw)
    reference = load_json_bytes((FIXTURES / baseline["fixture"]).read_bytes())[
        "response"
    ]
    def bag(rows):
        return Counter(json.dumps(row, sort_keys=True) for row in rows)
    assert bag(raw["data"]) == bag(reference["data"])
    assert entry["request"]["sortField"] == wire
    expected = validate_receivables_response(raw).model_dump()
    for name in (public, legacy):
        request = {**entry["request"], "sortType": direction}
        arguments = param.Receivables.model_validate(request).model_dump(
            exclude_none=True
        )
        arguments.update(sort_type=direction, sort_field=name)
        calls = []

        async def send(*args: object, calls=calls, **kwargs: object) -> dict[str, object]:
            calls.append((args, kwargs))
            return deepcopy(raw)

        parsed = asyncio.run(
            FinanceAPI.Receivables(
                SimpleNamespace(_request_with_sign=send), **arguments
            )
        )
        assert calls == [(("POST", route.RECEIVABLES), {"body": entry["request"]})]
        assert parsed.model_dump() == expected
        numbers = [getattr(row, public) for row in parsed.data]
        assert len(set(numbers)) > 1
        assert numbers == sorted(numbers, reverse=bool(direction))
    assert raw == before
