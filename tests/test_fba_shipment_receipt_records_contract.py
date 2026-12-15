"""Synthetic receipt contract boundaries; real saved coverage is separate."""

from __future__ import annotations

from copy import deepcopy

import pytest

from fba_shipment_receipt_records_contract import validate_shipment_receipt_records_response as validate
from test_fba_shipment_receipt_records_models import synthetic_response
from response_contract import ContractError


def test_expected_empty_checks_root_without_claiming_record_coverage() -> None:
    raw = synthetic_response()
    raw["data"] = []
    raw["total"] = 0
    before = deepcopy(raw)
    parsed = validate(raw, scenario="empty_expected")
    assert parsed.data == [] and parsed.response_count == parsed.total_count == 0
    assert raw == before
    with pytest.raises(ContractError):
        validate(raw)


@pytest.mark.parametrize("mutation", ["null-data", "nonempty-data", "extra-root", "nonzero-total"])
def test_empty_scenario_does_not_hide_other_errors(mutation: str) -> None:
    raw = synthetic_response()
    raw["data"] = []
    raw["total"] = 0
    if mutation == "null-data":
        raw["data"] = None
    if mutation == "nonempty-data":
        raw["data"] = synthetic_response()["data"]
    if mutation == "extra-root":
        raw["unapproved"] = 1
    if mutation == "nonzero-total":
        raw["total"] = 1
    with pytest.raises(ContractError):
        validate(raw, scenario="empty_expected")


@pytest.mark.parametrize("wire", list(synthetic_response()["data"][0].keys() - {"new_source"}))
def test_every_required_record_key_missing_from_last_row_is_rejected(wire: str) -> None:
    raw = synthetic_response()
    raw["data"] *= 2
    raw["data"] = deepcopy(raw["data"])
    raw["data"][-1] = deepcopy(raw["data"][-1])
    del raw["data"][-1][wire]
    before = deepcopy(raw)
    with pytest.raises(ContractError):
        validate(raw)
    assert raw == before


@pytest.mark.parametrize("direction", ["input", "output"])
def test_complete_serialization_all_four_modes_and_json_text(direction: str) -> None:
    raw = synthetic_response()
    if direction == "output":
        from lingxingapi.fba.schema import ShipmentReceiptRecords
        raw = ShipmentReceiptRecords.model_validate(raw).model_dump()
    before = deepcopy(raw)
    result = validate(raw, direction=direction)
    assert len(result.data) == result.response_count == result.total_count == 1
    assert result.data[0].uid_idx == 0
    assert raw == before
