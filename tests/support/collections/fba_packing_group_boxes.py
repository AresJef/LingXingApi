"""Recompute relationships from sanitized public fixtures only."""

from __future__ import annotations
from collections.abc import Mapping, Sequence
from support.json_types import JSONObject, JSONValue
from sample_collection import same_data

RELATIONSHIPS: dict[str, list[str]] = {
    "same_data": ["duplicate-group", "mixed-known-unknown", "control-end"]
}


def rows(raw: JSONObject) -> list[JSONValue]:
    data = raw.get("data")
    return (
        data.get("packingGroupList", [])
        if type(raw.get("code")) is int and raw["code"] == 0 and type(data) is dict
        else []
    )


def products(raw: JSONObject) -> list[JSONObject]:
    return [
        item
        for group in rows(raw)
        for box in group["shipmentPackingList"]
        for item in box["productList"]
    ]


def evaluate(
    raws: Mapping[str, JSONObject],
    bodies: Mapping[str, JSONObject],
    targets: Sequence[JSONObject],
    diagnostics: Sequence[JSONObject],
) -> tuple[dict[str, JSONObject], JSONObject]:
    def check(ok: bool) -> dict[str, object]:
        return {"status": "proved" if ok else "failed"}

    first = raws["reference"]
    groups = rows(first)
    boxes = [box for group in groups for box in group["shipmentPackingList"]]
    items = products(first)
    checks = {
        "request_binding": check(
            bool(groups)
            and first["data"]["inboundPlanId"] == bodies["reference"]["inboundPlanId"]
            and [group["packingGroupId"] for group in groups]
            == targets[0]["packing_group_ids"]
        ),
        "quantity_consistency": check(
            bool(boxes)
            and all(
                box["total"]
                == sum(item["quantityInBox"] for item in box["productList"])
                for box in boxes
            )
            and sum(box["total"] for box in boxes) == targets[0]["item_quantity"]
        ),
    }
    for label in RELATIONSHIPS["same_data"]:
        stable = same_data(first.get("data"), raws[label].get("data"))
        checks[label] = {
            "status": (
                "proved"
                if stable
                else "inconclusive" if label == "control-end" else "failed"
            )
        }
    coverage = {
        "nonempty_groups": bool(groups),
        "nonempty_boxes": bool(boxes),
        "nonempty_products": bool(items),
        "multiple_groups": len(groups) > 1,
        "multiple_boxes": any(
            len(group["shipmentPackingList"]) > 1 for group in groups
        ),
        "multiple_products": any(len(box["productList"]) > 1 for box in boxes),
        "nonempty_expiration": any(item.get("expiration") for item in items),
        "weight_units": sorted({box["weightUnit"] for box in boxes}),
        "dimension_units": sorted({box["lengthUnit"] for box in boxes}),
    }
    return checks, coverage
