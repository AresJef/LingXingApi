"""Recompute relationships from sanitized public fixtures only."""

from __future__ import annotations
from collections.abc import Mapping, Sequence
from support.json_types import JSONObject, JSONValue
from sample_collection import same_data

SUCCESS_LABELS: tuple[str, ...] = ("known-sta-shipment", "confirmation-only")


def rows(raw: JSONObject) -> list[JSONValue]:
    data = raw.get("data")
    return (
        data.get("shipmentList", [])
        if type(raw.get("code")) is int and raw["code"] == 0 and type(data) is dict
        else []
    )


def evaluate(
    raws: Mapping[str, JSONObject],
    targets: Sequence[JSONObject],
    diagnostics: Sequence[JSONObject],
) -> tuple[dict[str, JSONObject], JSONObject]:
    """两种查找方式完整data相同，精确拒绝单列；数量使用全部箱子与商品。"""

    def check(ok: bool) -> dict[str, object]:
        return {"status": "proved" if ok else "failed"}

    (target,) = targets
    checks = {}
    for label in SUCCESS_LABELS:
        actual = rows(raws[label])
        checks[label] = check(
            bool(actual)
            and raws[label]["data"]["inboundPlanId"] == target["inbound_plan_id"]
            and [row["shipmentId"] for row in actual] == target["shipment_ids"]
            and all(row["shipmentPackingList"] for row in actual)
        )
    checks["complete_confirmation_lookup"] = check(
        same_data(raws[SUCCESS_LABELS[0]]["data"], raws[SUCCESS_LABELS[1]]["data"])
    )
    shipments = [row for label in SUCCESS_LABELS for row in rows(raws[label])]
    boxes = [box for row in shipments for box in row["shipmentPackingList"]]
    items = [item for box in boxes for item in box["productList"]]
    coverage = {
        "successful_responses": len(SUCCESS_LABELS),
        "rejected_responses": len(diagnostics),
        "shipment_rows": len(shipments),
        "box_rows": len(boxes),
        "item_rows": len(items),
        "box_total_values": [box["total"] for box in boxes],
        "box_total_sum": sum(box["total"] for box in boxes),
        "item_quantity_sum": sum(item["quantityInBox"] for item in items),
        "pallet_rows": sum(len(row["palletList"]) for row in shipments),
    }
    return checks, coverage
