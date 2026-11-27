"""Synthetic-only full box structure; these values are not captured evidence."""

from __future__ import annotations


def response() -> dict[str, object]:
    return {
        "code": 0,
        "message": "synthetic-only-success",
        "errorDetails": None,
        "requestId": "synthetic-only-request",
        "responseTime": "2001-05-07T12:35:00",
        "data": {
            "inboundPlanId": "synthetic-only-plan",
            "packingGroupList": [
                {
                    "packingGroupId": "synthetic-only-group",
                    "shipmentPackingList": [
                        {
                            "packageId": "synthetic-only-package",
                            "localBoxId": 1,
                            "boxId": None,
                            "boxName": "synthetic-only-box",
                            "total": 85,
                            "weight": 10.2,
                            "weightUnit": "KG",
                            "length": 635.0,
                            "width": 20.3,
                            "height": 45.7,
                            "lengthUnit": "CM",
                            "productList": [
                                {
                                    "asin": "synthetic-only-asin",
                                    "parentAsin": "synthetic-only-parent",
                                    "msku": "synthetic-only-msku",
                                    "sku": "synthetic-only-local-sku",
                                    "fnsku": "synthetic-only-fnsku",
                                    "productName": "synthetic-only-product",
                                    "title": "synthetic-only-title",
                                    "url": "https://synthetic.invalid/item.png",
                                    "prepOwner": "SELLER",
                                    "labelOwner": "SELLER",
                                    "expiration": None,
                                    "quantityInBox": 85,
                                },
                            ],
                        },
                    ],
                },
            ],
        },
    }
