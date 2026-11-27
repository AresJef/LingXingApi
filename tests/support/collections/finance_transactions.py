"""Recompute public fixture relationships without local capture or provenance."""

from __future__ import annotations
from collections.abc import Mapping
from support.json_types import JSONObject
from finance_transactions_contract import validate_transactions_response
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
        validate_transactions_response(raw)
        page = raw["data"]
        if (
            len(rows(raw)) > body["length"]
            or page["size"] != body["length"]
            or page["current"] != body["offset"] // body["length"] + 1
        ):
            raise ContractError("difference", ["Transactions请求与完整分页元信息不符"])
        allowed = {
            value.removesuffix("EventList")
            for value in body.get("eventType", "").split(",")
            if value
        }
        for row in rows(raw):
            if "sids" in body and row["sid"] not in body["sids"]:
                raise ContractError(
                    "difference", ["Transactions返回店铺不在实际查询范围"]
                )
            if allowed and row["eventType"] not in allowed:
                raise ContractError(
                    "difference", ["Transactions返回事件不在实际筛选范围"]
                )
            key = {
                "primary_id": "id",
                "id": "fid",
                "amazon_order_id": "amazonOrderId",
                "settlement_id": "settlementId",
            }.get(body.get("searchField"))
            if key and str(row[key]) not in {
                str(value) for value in body["searchValue"]
            }:
                raise ContractError(
                    "difference", ["Transactions搜索返回未匹配实际标识字段"]
                )
            if "type" in body and row["type"] != body["type"]:
                raise ContractError("difference", ["Transactions明细类型筛选不符"])
    page_labels = [
        label
        for label in raws
        if label.startswith("live-") and "closed-shipment-pages" in label
    ]
    repeat_label = next(
        label
        for label in raws
        if label.startswith("live-") and "closed-shipment-end-reread" in label
    )
    complete = [row for label in page_labels for row in rows(raws[label])]
    total = raws[page_labels[0]]["data"]["total"]
    if (
        len(complete) != total
        or len({r["uniqueKey"] for r in complete}) != total
        or not same_data(raws[page_labels[0]]["data"], raws[repeat_label]["data"])
    ):
        raise ContractError(
            "difference", ["Transactions固定分页或末尾完整data复读关系不符"]
        )
    nonempty = {
        key
        for raw in raws.values()
        for row in rows(raw)
        for key, value in row.items()
        if value is not None and value != ""
    }
    coverage = {
        "successful_responses": len(raws),
        "empty_responses": sum(not rows(raw) for raw in raws.values()),
        "row_appearances": sum(len(rows(raw)) for raw in raws.values()),
        "independent_record_keys": len(
            {row["uniqueKey"] for raw in raws.values() for row in rows(raw)}
        ),
        "event_types": sorted(
            {row["eventType"] for raw in raws.values() for row in rows(raw)}
        ),
        "observed_nonempty_wire_keys": sorted(nonempty),
        "complete_live_query_rows": total,
        "complete_live_pages": len(page_labels),
        "other_pages_may_be_partial_queries": True,
    }
    checks = {
        "complete_records_and_page_contract": {"status": "proved"},
        "closed_query_all_pages": {"status": "proved"},
        "closed_first_last_data": {"status": "proved"},
        "event_shop_and_search_filters": {"status": "proved"},
        "real_event_and_nonempty_coverage": {"status": "observed"},
    }
    return checks, coverage
