"""Recompute relationships from sanitized public fixtures only."""

from __future__ import annotations
from collections.abc import Mapping, Sequence
from support.json_types import JSONObject, JSONValue
from sample_collection import same_data


def rows(raw: JSONObject) -> list[JSONValue]:
    data = raw.get("data")
    return (
        data.get("placementOptionList", [])
        if type(raw.get("code")) is int and raw["code"] == 0 and type(data) is dict
        else []
    )


def evaluate(
    raws: Mapping[str, JSONObject],
    bodies: Mapping[str, JSONObject],
    targets: Sequence[JSONObject],
    diagnostics: Sequence[JSONObject],
) -> tuple[dict[str, JSONObject], JSONObject]:
    def check(ok: bool) -> dict[str, object]:
        return {"status": "proved" if ok else "failed"}

    checks = {}
    for target in (*targets, {**targets[0], "label": "control-end"}):
        label = target["label"]
        raw = raws[label]
        options = rows(raw)
        checks[label] = check(
            type(raw.get("code")) is int
            and raw["code"] == 0
            and bool(options)
            and raw.get("data", {}).get("inboundPlanId")
            == bodies[label]["inboundPlanId"]
        )
    stable = same_data(raws["reference"].get("data"), raws["control-end"].get("data"))
    checks["control_stability"] = {"status": "proved" if stable else "inconclusive"}
    options = [option for target in targets for option in rows(raws[target["label"]])]
    shipments = [
        shipment for option in options for shipment in option["shipmentInformationList"]
    ]
    fees = [fee for option in options for fee in option["fees"]]
    checks["shipment_quantities"] = check(
        bool(shipments)
        and all(
            shipment["itemCount"] == len(shipment["itemList"])
            and shipment["quantity"]
            == sum(item["quantity"] for item in shipment["itemList"])
            for shipment in shipments
        )
    )
    coverage = {
        "nonempty_options": bool(options),
        "multiple_options": any(
            len(rows(raws[target["label"]])) > 1 for target in targets
        ),
        "multiple_fees": any(len(option["fees"]) > 1 for option in options),
        "multiple_shipments": any(
            len(option["shipmentInformationList"]) > 1 for option in options
        ),
        "multiple_items": any(len(shipment["itemList"]) > 1 for shipment in shipments),
        "nonzero_fees": any(fee["amount"] != 0 for fee in fees),
        "currencies": sorted({fee["code"] for fee in fees}),
        "placement_statuses": sorted({option["placementStatus"] for option in options}),
        "source_plan_statuses": sorted({target["status"] for target in targets}),
    }
    return checks, coverage
