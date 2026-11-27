"""Check the public export-task API's optional date keys without creating any reports."""
from __future__ import annotations

import asyncio
from datetime import UTC, date, datetime

import pytest

from lingxingapi import errors
from lingxingapi.source import route
from lingxingapi.source.api import SourceAPI

ARGS = {
    "seller_id": "offline-seller",
    "marketplace_ids": ["offline-market"],
    "region": "na",
    "report_type": "GET_RESERVED_INVENTORY_DATA",
}


class Replay:
    def __init__(self, dates: dict[str, str]) -> None:
        self.dates = dates
        self.calls = 0

    async def _request_with_sign(self, method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        self.calls += 1
        assert (method, url, body) == ("POST", route.EXPORT_REPORT_TASK, {**ARGS, **self.dates})
        return {"code": 0, "message": "success", "error_details": [], "request_id": "offline",
                "response_time": "2001-05-07 05:14:42", "total": 0, "data": {"task_id": "offline-task"}}


@pytest.mark.parametrize(
    ("dates", "expected"),
    [
        ({}, {}),
        ({"start_time": None, "end_time": None}, {}),
        ({"start_time": date(2026, 11, 25)}, {"data_start_time": "2026-11-25T00:00:00+00:00"}),
        ({"end_time": "2026-11-26T09:30:00+08:00"}, {"data_end_time": "2026-11-26T01:30:00+00:00"}),
        (
            {"start_time": datetime(2026, 11, 25, tzinfo=UTC), "end_time": date(2026, 11, 26)},
            {"data_start_time": "2026-11-25T00:00:00+00:00", "data_end_time": "2026-11-26T00:00:00+00:00"},
        ),
    ],
)
def test_date_keys(dates: dict[str, str | date | datetime | None], expected: dict[str, str]) -> None:
    client = Replay(expected)
    result = asyncio.run(SourceAPI.ExportReportTask(client, **ARGS, **dates))
    assert client.calls == 1
    assert result.data.task_id == "offline-task"


@pytest.mark.parametrize("name", ["start_time", "end_time"])
def test_bad_date_does_not_send(name: str) -> None:
    client = Replay({})
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(SourceAPI.ExportReportTask(client, **ARGS, **{name: "invalid-date"}))
    assert client.calls == 0
