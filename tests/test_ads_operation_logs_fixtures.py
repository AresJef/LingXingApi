"""21份真实操作日志fixture；分页失败保留并仅在pytest报告已批准warning。"""

from __future__ import annotations

from hashlib import sha256
import json
import warnings
from copy import deepcopy
from pathlib import Path

from ads_operation_logs_contract import validate_operation_logs_response
from sample_collection import load_collection, same_data
from support.collections.ads_operation_logs import evaluate


def test_real_twenty_one_parameter_samples_and_exact_interface_paging_boundary() -> (
    None
):
    path = (
        Path(__file__).with_name("fixtures")
        / "ads/logs/ads_operation_logs-manifest.json"
    )
    manifest, records, raws = load_collection(path, "ads.AdsOperationLogs")
    before = deepcopy((manifest, records, raws))
    assert len(records) == 21 and manifest["headers"] == {"X-API-VERSION": "2"}
    for label, record in records.items():
        raw = raws[label]
        body = record["request"]
        validate_operation_logs_response(raw, scenario=record["scenario"])
        assert record["rows"] == len(raw["data"])
        assert len(raw["data"]) == min(
            body.get("length", 15), max(0, raw["total"] - body.get("offset", 0))
        )
        assert all(
            row["sponsored_type"] == body["sponsored_type"]
            and row["operate_type"] == body["operate_type"]
            and body["start_date"] <= row["operate_time"][:10] <= body["end_date"]
            for row in raw["data"]
        )
    requests = {label: record["request"] for label, record in records.items()}
    bindings = [[list(pair) for pair in requests.items()], manifest["accounts"]]
    digest = sha256(
        json.dumps(
            bindings,
            sort_keys=True,
            ensure_ascii=True,
            allow_nan=False,
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    assert digest == "34c55d0aa47b6314b3506808f08ca1d2c63d7af2d8afa37d6c4e91449753c3b5"
    checks = evaluate(raws, requests, list(manifest["accounts"].values()))
    assert same_data(checks, manifest["checks"])
    assert same_data(
        manifest["coverage"],
        {
            label: {"rows": len(raw["data"]), "nonempty": bool(raw["data"])}
            for label, raw in raws.items()
        },
    )
    paging = {"offset_concat", "default_prefix"}
    assert all(
        check["status"] == "proved"
        for name, check in checks.items()
        if name not in paging
    )
    assert all(checks[label]["sample_sufficient"] for label in paging)
    limited = any(checks[label]["status"] == "failed" for label in paging)
    assert manifest["validation"]["pagination"] == (
        "accepted_upstream_limit" if limited else "proved"
    )
    assert bool(manifest["limitations"]) == limited
    if limited:
        warnings.warn(
            "AdsOperationLogs：固定窗口观察到上游分页差异；不视为分页通过。",
            UserWarning,
            stacklevel=1,
        )
    assert all(raw["next_token"] is None for raw in raws.values())
    assert all(
        record["scenario"] == ("empty_expected" if not raws[label]["data"] else None)
        for label, record in records.items()
    )
    for raw in raws.values():
        for row in raw["data"]:
            assert row["object_id"] == row["campaign_id"]
            assert row["object_name"] == row["campaign_name"]
            assert "2026-10-01" <= row["operate_time"][:10] <= "2026-10-16"
    assert (manifest, records, raws) == before
