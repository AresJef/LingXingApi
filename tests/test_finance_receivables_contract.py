"""Full-row/monthly envelope negative boundaries; all inputs synthetic."""

from __future__ import annotations

from copy import deepcopy

import pytest
from finance_receivables_contract import validate_receivables_response
from response_contract import ContractError
from test_finance_receivables_reconciliation import synthetic_response


def test_full_response_and_normalized_date_without_mutating_wire() -> None:
    raw = synthetic_response()
    before = deepcopy(raw)
    parsed = validate_receivables_response(raw)
    assert raw == before
    assert parsed.data[0].settlement_date == "2026-10-01"
    assert parsed.data[0].note == ""
    assert (
        validate_receivables_response(
            parsed.model_dump(), direction="output"
        ).model_dump()
        == parsed.model_dump()
    )


@pytest.mark.parametrize("key", list(synthetic_response()["data"][0]))
@pytest.mark.parametrize("mode", ["missing", "invalid"])
def test_every_record_field_is_checked(key: str, mode: str) -> None:
    raw = synthetic_response()
    if mode == "missing":
        del raw["data"][0][key]
    else:
        raw["data"][0][key] = {"unexpected": "private-marker"}
    with pytest.raises(ContractError) as error:
        validate_receivables_response(raw)
    assert "private-marker" not in str(error.value)


@pytest.mark.parametrize(
    "change",
    [
        "extra-root",
        "extra-record",
        "nonzero-code",
        "total-too-small",
        "missing-time",
        "non-list-data",
    ],
)
def test_envelope_unknown_fields_and_quantities_are_not_ignored(change: str) -> None:
    raw = synthetic_response()
    if change == "extra-root":
        raw["future"] = None
    elif change == "extra-record":
        raw["data"][0]["future"] = None
    elif change == "nonzero-code":
        raw["code"] = 100
    elif change == "total-too-small":
        raw["total"] = 0
    elif change == "missing-time":
        del raw["response_time"]
    else:
        raw["data"] = None
    with pytest.raises(ContractError):
        validate_receivables_response(raw)


def test_empty_page_can_retain_nonzero_total_and_formulas_are_not_enforced() -> None:
    raw = synthetic_response()
    raw.update(data=[], total=7)
    parsed = validate_receivables_response(raw)
    assert parsed.response_count == 0 and parsed.total_count == 7
    raw = synthetic_response()
    raw["data"][0].update(
        other=125,
        card=1,
        otherItem=2,
        endingBalance=999,
        archiveStatus=7,
        archiveStatusName="SYNTHETIC_FUTURE",
    )
    parsed = validate_receivables_response(raw)
    assert parsed.data[0].other_amt == 125 and parsed.data[0].ending_balance == 999
