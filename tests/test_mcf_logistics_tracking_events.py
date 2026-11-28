"""Preserve the list behavior of MCF package tracking events."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from lingxingapi.sales.schema import McfOrderLogisticsPackage


def package() -> dict[str, object]:
    return {
        "carrier_code": "carrier",
        "tracking_number": "synthetic",
        "package_number": "synthetic-package",
        "current_status": None,
        "ship_date": "2026-11-28T00:00:00Z",
        "estimated_arrival_datetime": "",
        "shipItems": [],
    }


@pytest.mark.parametrize("value", [None, []])
def test_tracking_events_explicit_null_or_empty_list(value: object) -> None:
    raw = {**package(), "tracking_events": value}
    result = McfOrderLogisticsPackage.model_validate(raw)
    assert result.model_dump()["tracking_events"] == []
    assert raw["tracking_events"] is value


def test_tracking_events_retains_nested_model_and_input_order() -> None:
    event = {
        "event": "Delivery",
        "eventCode": "DEL",
        "eventDescription": "Delivered",
        "eventDate": "2026-11-28 00:00:00",
        "eventAddress": None,
    }
    raw = {**package(), "tracking_events": [event, {**event, "eventCode": "OTHER"}, event]}
    parsed = McfOrderLogisticsPackage.model_validate(raw)
    assert [x.event_code for x in parsed.tracking_events] == ["DEL", "OTHER", "DEL"]
    assert parsed.tracking_events[0].event_address.model_dump() == {"country": "", "state": "", "city": ""}
    assert event["eventAddress"] is None


@pytest.mark.parametrize(("patch", "location", "kind"), [
    ({}, ("tracking_events",), "missing"),
    ({"tracking_events": {}}, ("tracking_events",), "list_type"),
    ({"tracking_events": [None]}, ("tracking_events", 0), "model_type"),
])
def test_tracking_events_still_rejects_missing_or_invalid_data(
    patch: dict[str, object], location: tuple[str | int, ...], kind: str,
) -> None:
    with pytest.raises(ValidationError) as exc:
        McfOrderLogisticsPackage.model_validate({**package(), **patch})
    assert [(error["loc"], error["type"]) for error in exc.value.errors()] == [(location, kind)]
