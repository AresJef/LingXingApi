"""Recompute relationships from sanitized public fixtures only."""

from __future__ import annotations
from support.json_types import JSONObject, JSONValue

LABELS: tuple[str, ...] = ("known-sta-shipment",)


def rows(raw: JSONObject) -> list[JSONValue]:
    data = raw.get("data")
    return data.get("transportVOList", []) if type(data) is dict else []


def collection_evidence(
    raw: JSONObject, target: JSONObject
) -> tuple[dict[str, JSONObject], JSONObject]:
    matches = (
        bool(rows(raw))
        and raw["data"]["inboundPlanId"] == target["inbound_plan_id"]
        and raw["data"]["shipmentId"] == target["shipment_id"]
    )
    return (
        {LABELS[0]: {"status": "proved" if matches else "failed"}},
        {"successful_responses": 1, "transport_option_rows": len(rows(raw))},
    )
