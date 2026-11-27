"""Recompute public fixture relationships without local capture or provenance."""

from __future__ import annotations
from collections.abc import Mapping
from support.json_types import JSONObject
from finance_shipment_settlements_contract import validate_shipment_settlements_response
from response_contract import ContractError
from sample_collection import same_data


def rows(raw: JSONObject) -> list[JSONObject]:
    return raw["data"]["records"]


def collection_evidence(
    raws: Mapping[str, JSONObject],
    bodies: Mapping[str, JSONObject],
) -> tuple[dict[str, JSONObject], JSONObject]:
    for label, raw in raws.items():
        validate_shipment_settlements_response(raw)
        body = bodies[label]
        if "length" in body and len(rows(raw)) > body["length"]:
            raise ContractError(
                "difference", ["ShipmentSettlements返回条数超过请求length"]
            )
        for field, key in (
            ("sids", "sid"),
            ("amazonSellerIds", "sellerId"),
            ("mskus", "msku"),
            ("skus", "localSku"),
            ("productNames", "localName"),
            ("orderNumbers", "amazonOrderId"),
            ("shipmentNumbers", "shipmentId"),
            ("customNumbers", "merchantOrderId"),
            ("trackCodes", "trackingNumber"),
            ("countryCodes", "countryCode"),
        ):
            if body.get(field) and any(
                row[key] not in body[field] for row in rows(raw)
            ):
                raise ContractError(
                    "difference", ["ShipmentSettlements实际筛选结果不符：" + field]
                )
        if body.get("fulfillmentType") == "01" and any(
            row["fulfillment"] != "FBA" for row in rows(raw)
        ):
            raise ContractError(
                "difference", ["ShipmentSettlements FBA配送筛选返回其他履约渠道"]
            )
    names = (
        "small-page-0",
        "small-page-1",
        "small-page-2-empty",
        "small-page-0-reread",
    )
    first, second, tail, reread = (raws[n]["data"] for n in names)
    if (
        first["total"] != 2
        or second["total"] != 2
        or tail["total"] != 2
        or len(first["records"]) != 1
        or len(second["records"]) != 1
        or tail["records"] != []
        or not same_data(first, reread)
        or first["records"] == second["records"]
    ):
        raise ContractError(
            "difference", ["ShipmentSettlements固定小窗口分页、完整data复读或总数不符"]
        )
    for offset, name in enumerate(names[:3]):
        if bodies[name]["offset"] != offset or bodies[name]["length"] != 1:
            raise ContractError(
                "difference", ["ShipmentSettlements固定分页请求偏移量不符"]
            )
    coverage = {
        "successful_responses": len(raws),
        "empty_responses": sum(not rows(r) for r in raws.values()),
        "row_appearances": sum(len(rows(r)) for r in raws.values()),
        "different_full_records": len(
            {
                __import__("json").dumps(row, sort_keys=True, ensure_ascii=False)
                for r in raws.values()
                for row in rows(r)
            }
        ),
        "complete_small_query_rows": 2,
        "complete_small_query_pages": 2,
        "categoryName_nonempty_rows": sum(
            row["categoryName"] is not None and row["categoryName"] != ""
            for r in raws.values()
            for row in rows(r)
        ),
        "other_pages_may_be_partial_queries": True,
    }
    checks = {
        "complete_records_and_page_contract": {"status": "proved"},
        "complete_small_query_pages_and_tail": {"status": "proved"},
        "end_complete_data_reread": {"status": "proved"},
        "actual_filters": {"status": "proved"},
    }
    return checks, coverage
