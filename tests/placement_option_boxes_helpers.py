"""Purely synthetic PlacementOptionBoxes data; no captured identities or values."""

from __future__ import annotations

from copy import deepcopy

PRODUCT_TEXT_FIELDS = {
    "asin": "asin",
    "parentAsin": "parent_asin",
    "msku": "msku",
    "sku": "lsku",
    "fnsku": "fnsku",
    "productName": "product_name",
    "title": "title",
    "url": "thumbnail_url",
}


def response() -> dict[str, object]:
    """Build complete synthetic wire data with numeric strings and cubic units."""
    product = {
        "asin": "synthetic-only-asin",
        "parentAsin": "synthetic-only-parent",
        "msku": "synthetic-only-msku",
        "sku": "synthetic-only-local-sku",
        "fnsku": "synthetic-only-fnsku",
        "productName": "synthetic-only-product",
        "title": "synthetic-only-title",
        "url": "https://synthetic.invalid/item.png",
        "quantityInBox": 17,
    }
    boxes = []
    for index, quantity in enumerate((17, 29, 17, 17, 17)):
        item = {**product, "quantityInBox": quantity}
        boxes.append({
            "boxName": f"synthetic-only-box-{index}",
            "weight": 12.5,
            "weightUnit": "KG",
            "length": 41.0,
            "width": 30.0,
            "height": 53.0,
            "lengthUnit": "CM",
            "total": 1,
            "productList": [item],
        })
    return {
        "code": 0,
        "message": "synthetic-only-success",
        "errorDetails": None,
        "requestId": "synthetic-only-request",
        "responseTime": "2001-05-07T12:35:00",
        "data": {
            "inboundPlanId": "synthetic-only-plan",
            "placementOptionList": [{
                "placementOptionId": "synthetic-only-option",
                "placementStatus": "ACCEPTED",
                "shipmentInformationList": [{
                    "shipmentId": "synthetic-only-shipment",
                    "weight": "62.50",
                    "weightUnit": "KG",
                    "volume": "0.32595",
                    "volumeUnit": "M³",
                    "shipmentPackingList": boxes,
                }],
            }],
        },
    }


def expanded_response() -> dict[str, object]:
    """Use distinct values in every later nested record to expose truncation."""
    raw = response()
    raw.update(request_id=raw["requestId"], response_time=raw["responseTime"])
    template = raw["data"]["placementOptionList"][0]
    options = []
    for option_index in range(2):
        option = deepcopy(template)
        option["placementOptionId"] += f"-{option_index}"
        option["shipmentInformationList"] = []
        for shipment_index in range(2):
            shipment = deepcopy(template["shipmentInformationList"][0])
            shipment["shipmentId"] += f"-{option_index}-{shipment_index}"
            shipment["shipmentPackingList"] = shipment["shipmentPackingList"][:2]
            for box_index, box in enumerate(shipment["shipmentPackingList"]):
                box["boxName"] += f"-{option_index}-{shipment_index}"
                box["productList"] *= 2
                box["productList"] = deepcopy(box["productList"])
                for item_index in range(2):
                    item = deepcopy(box["productList"][item_index])
                    item["msku"] += f"-{option_index}-{shipment_index}-{box_index}-{item_index}"
                    item["quantityInBox"] += item_index
                    box["productList"][item_index] = item
            option["shipmentInformationList"].append(shipment)
        options.append(option)
    raw["data"]["placementOptionList"] = options
    return raw


def product_items(raw: dict[str, object]) -> list[dict[str, object]]:
    return [
        item
        for option in raw["data"]["placementOptionList"]
        for shipment in option["shipmentInformationList"]
        for box in shipment["shipmentPackingList"] or []
        for item in box["productList"]
    ]
