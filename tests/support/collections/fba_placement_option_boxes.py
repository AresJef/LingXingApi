"""Recompute relationships from sanitized public fixtures only."""

from __future__ import annotations
from collections.abc import Mapping, Sequence
from copy import deepcopy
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
    boxes = [
        box for shipment in shipments for box in (shipment["shipmentPackingList"] or [])
    ]
    products = [product for box in boxes for product in box["productList"]]
    from lingxingapi.fba.schema import PlacementOptionBoxes

    parsed_boxes = [
        box
        for target in targets
        for option in PlacementOptionBoxes.model_validate(
            deepcopy(raws[target["label"]])
        ).data
        for shipment in option.shipments
        for box in shipment.boxes
    ]
    # total 保留既有 box_qty 映射；商品数量单独统计，不宣称两者相等。
    checks["nonempty_boxes_products"] = check(bool(boxes) and bool(products))
    coverage = {
        "nonempty_options": bool(options),
        "multiple_options": any(
            len(rows(raws[target["label"]])) > 1 for target in targets
        ),
        "multiple_shipments": any(
            len(option["shipmentInformationList"]) > 1 for option in options
        ),
        "multiple_boxes": any(
            len(shipment["shipmentPackingList"] or []) > 1 for shipment in shipments
        ),
        "multiple_products": any(len(box["productList"]) > 1 for box in boxes),
        "product_rows": len(products),
        "box_rows": len(boxes),
        "null_box_shipments": sum(
            shipment["shipmentPackingList"] is None for shipment in shipments
        ),
        "product_quantity_sum": sum(
            item.item_qty for box in parsed_boxes for item in box.items
        ),
        "box_total_sum": sum(box.box_qty for box in parsed_boxes),
        "volume_units": sorted(
            {
                shipment["volumeUnit"]
                for shipment in shipments
                if shipment["volumeUnit"] is not None
            }
        ),
        "weight_units": sorted({box["weightUnit"] for box in boxes}),
        "placement_statuses": sorted({option["placementStatus"] for option in options}),
        "source_plan_statuses": sorted({target["status"] for target in targets}),
    }
    return checks, coverage
