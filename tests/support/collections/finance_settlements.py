"""Recompute public fixture relationships without local capture or provenance."""

from __future__ import annotations
from collections.abc import Mapping
from support.json_types import JSONObject
from finance_settlements_contract import validate_settlements_response
from response_contract import ContractError
from sample_collection import same_data


def rows(raw: JSONObject) -> list[JSONObject]:
    return raw["data"]["records"]


def collection_evidence(
    raws: Mapping[str, JSONObject],
    bodies: Mapping[str, JSONObject],
) -> tuple[dict[str, JSONObject], JSONObject]:
    for label in raws:
        raw, body = raws[label], bodies[label]
        validate_settlements_response(raw)
        page = raw["data"]
        # Observed wrapper current stays 1; size describes returned rows on short pages.
        # Verify actual offset/length via distinct bills and the full fixed historical window below.
        if "length" in body and len(rows(raw)) > body["length"]:
            raise ContractError("difference", ["Settlements返回条数超过请求length"])
        for row in rows(raw):
            if "sids" in body and row["sid"] not in body["sids"]:
                raise ContractError("difference", ["Settlements返回店铺不在查询范围"])
    complete_labels = [label for label in raws if "2025-q4-page-" in label]
    ordered = sorted(complete_labels, key=lambda label: bodies[label]["offset"])
    total = raws[ordered[0]]["data"]["total"]
    combined = [row for label in ordered for row in rows(raws[label])]
    if (
        len(combined) != total
        or len({(row["sid"], row["id"]) for row in combined}) != total
        or any(raws[label]["data"]["total"] != total for label in ordered)
        or [bodies[label]["offset"] for label in ordered]
        != list(range(0, total, bodies[ordered[0]]["length"]))
    ):
        raise ContractError(
            "difference", ["Settlements固定历史窗口分页不完整、总数漂移或账单重复"]
        )
    if "sdk-live-page-offset-0-length-1" in raws:
        first = raws["sdk-live-page-offset-0-length-1"]["data"]
        second = raws["sdk-live-page-offset-1-length-1"]["data"]
        last = raws["sdk-live-page-offset-0-end-reread"]["data"]
        if (
            not same_data(first, last)
            or rows(raws["sdk-live-page-offset-0-length-1"])[0]["id"]
            == rows(raws["sdk-live-page-offset-1-length-1"])[0]["id"]
        ):
            raise ContractError(
                "difference", ["Settlements实调offset切页或末尾完整data复读不符"]
            )
    for label, raw in raws.items():
        body = bodies[label]
        key = {"id": "id", "settlement_id": "settlementId"}.get(body.get("searchField"))
        if key and {str(row[key]) for row in rows(raw)} != set(body["searchValue"]):
            raise ContractError("difference", ["Settlements搜索结果与请求标识不符"])
    coverage = {
        "successful_responses": len(raws),
        "empty_responses": sum(not rows(raw) for raw in raws.values()),
        "row_appearances": sum(len(rows(raw)) for raw in raws.values()),
        "independent_bills": len(
            {(r["sid"], r["id"]) for raw in raws.values() for r in rows(raw)}
        ),
        "complete_historical_query_rows": total,
        "complete_historical_pages": len(ordered),
        "nonempty_account_objects": sum(
            r["accountInfo"] is not None for raw in raws.values() for r in rows(raw)
        ),
        "other_pages_may_be_partial_queries": True,
    }
    checks = {
        "complete_records_and_page_contract": {"status": "proved"},
        "historical_window_all_pages": {"status": "proved"},
        "historical_totals_and_unique_bills": {"status": "proved"},
        "shop_filter": {"status": "proved"},
    }
    return checks, coverage
