"""Recompute relationships from sanitized public fixtures only."""

from __future__ import annotations
from collections.abc import Mapping, Sequence
from support.json_types import JSONObject, JSONValue
from sample_collection import same_data

SUCCESS_LABELS: tuple[str, ...] = (
    "known-sta-shipment",
    "repeat-original-1",
    "repeat-original-2",
    "repeat-original-3",
    "repeat-original-4",
    "repeat-original-5",
    "confirmation-a",
    "original-b-control",
)


REPEAT_LABELS: tuple[str, ...] = (
    "known-sta-shipment",
    "repeat-original-1",
    "repeat-original-2",
    "repeat-original-3",
    "repeat-original-4",
    "repeat-original-5",
)


def rows(raw: JSONObject) -> list[JSONValue]:
    data = raw.get("data")
    return (
        data.get("shipmentList", [])
        if type(raw.get("code")) is int and raw["code"] == 0 and type(data) is dict
        else []
    )


def evaluate(
    raws: Mapping[str, JSONObject],
    bodies: Mapping[str, JSONObject],
    targets: Sequence[JSONObject],
    diagnostics: Sequence[JSONObject],
) -> tuple[dict[str, JSONObject], JSONObject]:
    """完整data复读、两种查找方式和准确拒绝分别核验，不扩大覆盖。"""

    def check(ok: bool) -> dict[str, object]:
        return {"status": "proved" if ok else "failed"}

    checks = {}
    for label in SUCCESS_LABELS:
        target = targets[1] if label == "original-b-control" else targets[0]
        actual = rows(raws[label])
        checks[label] = check(
            bool(actual)
            and raws[label]["data"]["inboundPlanId"] == target["inbound_plan_id"]
            and [row["shipmentId"] for row in actual] == target["shipment_ids"]
            and all(
                row["sid"] == target["sid"]
                and row["shipmentConfirmationId"] == target["shipment_confirmation_id"]
                for row in actual
            )
        )
    reference = raws[REPEAT_LABELS[0]]["data"]
    checks["complete_repeat"] = check(
        all(same_data(reference, raws[label]["data"]) for label in REPEAT_LABELS[1:])
    )
    checks["confirmation_lookup"] = check(
        same_data(reference, raws["confirmation-a"]["data"])
    )
    checks["different_shipment_control"] = check(
        not same_data(reference, raws["original-b-control"]["data"])
        and targets[0]["sid"] == targets[1]["sid"]
        and targets[0]["inbound_plan_id"] != targets[1]["inbound_plan_id"]
        and targets[0]["shipment_ids"] != targets[1]["shipment_ids"]
        and targets[0]["shipment_confirmation_id"]
        != targets[1]["shipment_confirmation_id"]
    )
    actual = [row for label in SUCCESS_LABELS for row in rows(raws[label])]
    coverage = {
        "successful_responses": len(SUCCESS_LABELS),
        "rejected_responses": len(diagnostics),
        "shipment_rows": len(actual),
        "item_rows": sum(len(row["itemList"]) for row in actual),
        "item_count_values": [row["itemCount"] for row in actual],
        "item_count_sum": sum(row["itemCount"] for row in actual),
        "item_quantity_sum": sum(
            item["quantity"] for row in actual for item in row["itemList"]
        ),
        "tracking_rows": sum(len(row["trackingNumberList"]) for row in actual),
        "statuses": sorted({row["status"] for row in actual}),
        "nonempty_contact_leaves": sum(
            value not in (None, "")
            for row in actual
            for value in row["shipperContact"].values()
        ),
    }
    return checks, coverage
