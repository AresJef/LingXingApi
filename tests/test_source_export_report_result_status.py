"""Exercise response status and nullable download metadata without creating a report."""
from __future__ import annotations

import asyncio
import json

import pytest

from lingxingapi.source import route, schema
from lingxingapi.source.api import SourceAPI

ARGS = {"seller_id": "offline-seller", "task_id": "offline-task", "region": "na"}


class Replay:
    _handle_response_data = SourceAPI._handle_response_data

    def __init__(self, status: str, document: str | None, url: str | None, compression: str | None) -> None:
        self.payload = json.dumps(
            {
                "code": 0,
                "message": "success",
                "error_details": [],
                "request_id": "offline-request",
                "response_time": "2001-05-07 05:14:42",
                "total": 0,
                "data": {
                    "progress_status": status,
                    "report_document_id": document,
                    "url": url,
                    "compression_algorithm": compression,
                },
            }
        ).encode()
        self.calls = 0

    async def _request_with_sign(self, method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        assert (method, url, body) == ("POST", route.EXPORT_REPORT_RESULT, ARGS)
        self.calls += 1
        return self._handle_response_data(url, self.payload, False)


@pytest.mark.parametrize("status", ["UNKNOWN", "IN_QUEUE", "IN_PROGRESS", "FATAL", "CANCELLED"])
def test_status_does_not_change_envelope_success(status: str) -> None:
    client = Replay(status, None, None, None)
    result = asyncio.run(SourceAPI.ExportReportResult(client, **ARGS))
    assert result.code == 0 and result.response_count == result.total_count == client.calls == 1
    assert result.data.progress_status == status
    assert result.data.url == result.data.report_document_id == result.data.compression_algorithm == ""


@pytest.mark.parametrize("compression", [None, "GZIP"])
def test_done_keeps_document_and_link(compression: str | None) -> None:
    url = "https://example.invalid/report"
    client = Replay("DONE", "offline-document", url, compression)
    result = asyncio.run(SourceAPI.ExportReportResult(client, **ARGS))
    assert isinstance(result, schema.ExportReportResult) and client.calls == 1
    assert result.data.progress_status == "DONE"
    assert result.data.report_document_id == "offline-document" and result.data.url == url
    assert result.data.compression_algorithm == (compression or "")
