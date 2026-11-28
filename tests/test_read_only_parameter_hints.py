"""Verify public parameter hints against the current offline request behavior."""
from __future__ import annotations

import asyncio
import inspect
from types import SimpleNamespace
from typing import get_args, get_type_hints

import pytest

from lingxingapi import errors
from lingxingapi.ads.api import AdsAPI
from lingxingapi.source.api import SourceAPI
from lingxingapi.source.route import EXPORT_REPORT_RESULT

_REPORTS: tuple[str, ...] = (
    "SpCampaignReports", "SpPlacementReports", "SpAdGroupReports", "SpProductReports",
    "SpKeywordReports", "SpKeywordQueryReports", "SpTargetReports", "SpTargetQueryReports",
    "SbCampaignReports", "SbPlacementReports", "SbAdGroupReports", "SbCreativeReports",
    "SbKeywordReports", "SbKeywordQueryReports", "SbKeywordPlacementReports", "SbTargetReports",
    "SbTargetQueryReports", "SbAsinAttributionReports",
    "SdCampaignReports", "SdAdGroupReports", "SdProductReports", "SdTargetReports", "SdMatchedTargetReports",
)


@pytest.mark.parametrize("name", _REPORTS)
def test_report_account_parameters_can_be_omitted_without_changing_requests(name: str) -> None:
    method = getattr(AdsAPI, name)
    hints = get_type_hints(method)
    sig = inspect.signature(method)
    for field in ("sid", "profile_id"):
        assert hints[field] == int | None
        assert sig.parameters[field].default is None
        assert sig.parameters[field].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
        docs = inspect.getdoc(method) or ""
        assert any(f"{field} (int | None):" in line and "可省略" in line for line in docs.splitlines())
    assert sig.parameters["report_date"].default is inspect.Parameter.empty

    sent: list[dict[str, object]] = []

    async def capture(method: str, route: str, *, body: dict[str, object], **options: object) -> dict[str, object]:
        assert method == "POST"
        sent.append(body)
        return {"code": 0, "data": [], "total": 0, "next_token": None}

    stub = SimpleNamespace(_request_with_sign=capture)
    report_date = "2026-10-01"
    for ids in ({"sid": 172}, {"profile_id": 217}, {"sid": 172, "profile_id": 217}):
        asyncio.run(method(stub, report_date=report_date, **ids))
        assert {k: v for k, v in sent[-1].items() if k in {"sid", "profile_id"}} == ids
    first_packets = tuple(sent)
    asyncio.run(method(stub, report_date, 172, None))
    asyncio.run(method(stub, report_date, None, 217))
    asyncio.run(method(stub, report_date, 172, 217))
    assert tuple(sent[3:]) == first_packets
    for missing_ids in ({}, {"sid": None, "profile_id": None}):
        with pytest.raises(errors.InvalidParametersError):
            asyncio.run(method(stub, report_date=report_date, **missing_ids))
    assert len(sent) == 6


@pytest.mark.parametrize("region", ["NA", "EU", "FE", "na", "eu", "fe", "Na", "FuTuRe"])
def test_export_report_result_region_keeps_uppercase_hints_and_sends_lowercase(region: str) -> None:
    assert set(get_args(get_type_hints(SourceAPI.ExportReportResult)["region"])) == {"NA", "EU", "FE"}

    async def capture(method: str, route: str, *, body: dict[str, object]) -> dict[str, object]:
        assert (method, route, body) == (
            "POST", EXPORT_REPORT_RESULT, {"seller_id": "offline-seller", "task_id": "offline-task", "region": region.lower()},
        )
        return {"code": 0, "data": {
            "progress_status": "UNKNOWN",
            "report_document_id": None, "compression_algorithm": None, "url": None,
        }}

    result = asyncio.run(SourceAPI.ExportReportResult(
        SimpleNamespace(_request_with_sign=capture), seller_id="offline-seller", task_id="offline-task", region=region,
    ))
    assert result.data.progress_status == "UNKNOWN"
