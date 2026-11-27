"""Complete synthetic Shipments responses; never a live sample or fixture."""

from __future__ import annotations


def synthetic_address() -> dict[str, object]:
    """Return a complete synthetic wire address with existing response aliases."""
    return {
        "country_code": "US",
        "state_or_province_code": "CA",
        "city": "Example City",
        "region": "Example District",
        "address_line1": "100 Example Street",
        "address_line2": "Suite 1",
        "name": "Synthetic Warehouse",
        "postal_code": "90001",
        "doorplate": "100",
        "phone": "0000000000",
    }


def synthetic_item() -> dict[str, object]:
    """Return a complete synthetic item, including the approved ASIN field."""
    return {
        "id": 100001,
        "asin": "B000000001",
        "msku": "SYNTHETIC-MSKU-001",
        "sku": "SYNTHETIC-SKU-001",
        "fnsku": "X000000001",
        "prep_instruction": "",
        "prep_owner": "SELLER",
        "prep_details": "",
        "prep_labelowner": "SELLER",
        "expiration": "",
        "release_date": "",
        "init_quantity_shipped": 6,
        "quantity_shipped": 6,
        "quantity_in_case": 3,
        "quantity_shipped_local": 6,
        "quantity_received": 3,
        "ware_house_storage_id": 0,
        "shipment_plan_list": ["SYNTHETIC-PLAN-001"],
    }


def synthetic_shipment() -> dict[str, object]:
    """Return a complete synthetic shipment; zid is intentionally ignored."""
    return {
        "id": 10001,
        "sid": 10001,
        "zid": 50000001,
        "seller": "Synthetic Store",
        "shipment_id": "FBA000000001",
        "shipment_name": "Synthetic Shipment",
        "shipment_status": "SHIPPED",
        "is_closed": 0,
        "alpha_name": "Other",
        "alpha_code": "",
        "shipping_mode": "GROUND_SMALL_PARCEL",
        "shipping_solution": "USE_YOUR_OWN_CARRIER",
        "is_synchronous": 1,
        "is_uploaded_box": 1,
        "uid": 40000001,
        "username": "Synthetic User",
        "gmt_create": "2026-10-01 09:00",
        "gmt_modified": "2026-10-19 10:00",
        "sync_time": "2026-10-19 10:01",
        "working_time": "2026-10-01 09:01",
        "shipped_time": "2026-10-02 09:00",
        "receiving_time": "2026-10-03 09:00",
        "closed_time": "",
        "is_sta": 1,
        "is_awd": 0,
        "remark": "",
        "sta_plan_name": "Synthetic STA Plan",
        "sta_inbound_plan_id": "wf00000000-0000-0000-0000-000000000001",
        "sta_shipment_id": "sh00000000-0000-0000-0000-000000000001",
        "sta_shipment_date": "2026-10-02",
        "sta_delivery_start_date": "2026-10-03",
        "sta_delivery_end_date": "2026-10-05",
        "bill_of_lading_number": "SYNTHETIC-BOL-001",
        "freight_bill_number": "SYNTHETIC-PRO-001",
        "reference_id": "SYNTHETIC-REFERENCE-001",
        "destination_fulfillment_center_id": "EXA1",
        "ship_from_address": synthetic_address(),
        "ship_to_address": synthetic_address(),
        "tracking_number_list": [
            {"box_id": "SYNTHETIC-BOX-001", "tracking_number": "SYNTHETIC-TRACK-001"}
        ],
        "item_list": [synthetic_item()],
    }


def synthetic_response() -> dict[str, object]:
    """Return two complete synthetic records and preserve a larger total."""
    first = synthetic_shipment()
    second = synthetic_shipment()
    second.update(id=10002, shipment_id="FBA000000002")
    second["item_list"][0].update(id=100002, asin="B000000002")
    return {
        "code": 0,
        "message": "success",
        "error_details": None,
        "request_id": "synthetic-shipments-request",
        "response_time": "2026-10-20 12:00:00",
        "total": 3,
        "data": {"list": [first, second]},
    }
