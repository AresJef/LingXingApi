"""SDK checks for saved real, sanitized FBA supplements."""

from __future__ import annotations

from copy import deepcopy
import hashlib
import json
from pathlib import Path
from typing import get_type_hints

from lingxingapi.fba.api import FbaAPI
from response_contract import load_json_bytes


def real_publications() -> dict[str, object]:
    """Read exact public registries; standalone fixture checks need no private raw."""
    root = Path(__file__).resolve().parents[1]
    fixture_root = root / "tests/fixtures/fba/nonempty_coverage"
    records = {}
    for path in sorted(fixture_root.glob("*-manifest.json")):
        method = path.name.removesuffix("-manifest.json")
        endpoint = "fba." + method
        schema = get_type_hints(getattr(FbaAPI, method))["return"]
        assert path.is_file() and not path.is_symlink()
        manifest = load_json_bytes(path.read_bytes())
        assert set(manifest) == {"format", "endpoint", "samples"}
        assert manifest["format"] == "fba-nonempty-fixture-v1" and manifest["endpoint"] == endpoint
        for record in manifest["samples"]:
            assert record["id"] not in records and record["endpoint"] == endpoint
            assert record["source_kind"] == "saved_real_response"
            assert "request" not in record and "redaction_context" not in record
            assert record["contract"] == {"kind": "PASS", "executed": 1, "exit_code": 0}
            assert not ({"source", "source_manifest", "raw", "pass"} & record.keys())
            for key in ("fixture",):
                reference = record[key]
                assert set(reference) == {"path", "sha256"}
                assert not Path(reference["path"]).is_absolute() and ".." not in Path(reference["path"]).parts
                assert len(reference["sha256"]) == 64
            location = fixture_root / (record["id"] + ".json")
            assert location == root / record["fixture"]["path"]
            assert location.is_file() and not location.is_symlink() and location.stat().st_nlink == 1
            data = location.read_bytes()
            assert hashlib.sha256(data).hexdigest() == record["fixture"]["sha256"]
            fixture = load_json_bytes(data)
            assert set(fixture) == {"source", "endpoint", "response"}
            assert fixture["source"] == "local_raw" and fixture["endpoint"] == endpoint
            records[record["id"]] = (schema, record, fixture["response"])
    assert records, "No complete saved real supplement has been published"
    return records


def test_real_supplements_keep_all_records_types_aliases_and_exact_ignored_fields() -> None:
    from test_contract import test_api_contract as validate_contract
    for schema, record, raw in real_publications().values():
        before = deepcopy(raw)
        validate_contract({"snapshot": json.dumps(raw).encode(), "schema": schema, "endpoint": record["endpoint"]})
        assert raw == before


def test_real_shipments_tracking_exact_and_reread_keep_complete_data_and_total() -> None:
    records = real_publications()
    exact = records["shipments-tracking-exact"][2]
    reread = records["shipments-tracking-reread"][2]
    assert exact["data"] == reread["data"] and exact["total"] == reread["total"]
    assert len(exact["data"]["list"]) == 1
    tracking = exact["data"]["list"][0]["tracking_number_list"]
    assert len(tracking) == 1
    assert sum(bool(row["tracking_number"]) for row in tracking) == 1
    assert all(type(row["box_id"]) is str and type(row["tracking_number"]) is str for row in tracking)


def test_real_shipments_nonempty_sources_are_complete_and_repeat_stable() -> None:
    records = real_publications()
    for name, field in (
        ("remark", "remark"),
        ("freight", "freight_bill_number"),
        ("sta-plan-name", "sta_plan_name"),
    ):
        exact = records[f"shipments-{name}-exact"][2]
        reread = records[f"shipments-{name}-reread"][2]
        assert exact["data"] == reread["data"] and exact["total"] == reread["total"]
        assert len(exact["data"]["list"]) == 1
        assert type(exact["data"]["list"][0][field]) is str and exact["data"]["list"][0][field]


def test_real_details_keep_every_tracking_element_and_nonempty_contact_sources() -> None:
    records = real_publications()
    observed_email = observed_transport = False
    for name, count in (("one", 1), ("45", 45), ("three", 3)):
        api, _, raw = records[f"shipment-details-tracking-{name}"]
        rows = raw["data"]["shipmentList"]
        assert len(rows) == 1 and len(rows[0]["trackingNumberList"]) == count
        parsed = api.model_validate(deepcopy(raw))
        assert parsed.response_count == 1 and len(parsed.data) == 1
        assert len(parsed.data[0].tracking_numbers) == count
        assert sum(bool(row["trackingNumber"]) for row in rows[0]["trackingNumberList"]) == count
        observed_email |= bool(parsed.data[0].ship_from_address.email)
        observed_transport |= bool(parsed.data[0].transport_code)
    assert observed_email and observed_transport


def test_real_expiry_sources_keep_complete_repeat_and_shared_product_dates() -> None:
    records = real_publications()
    source_api, _, exact = records["shipments-expiration-exact-v2"]
    reread = records["shipments-expiration-reread-v2"][2]
    assert exact["data"] == reread["data"] and exact["total"] == reread["total"]
    source = source_api.model_validate(deepcopy(exact))
    assert source.response_count == 1 and len(source.data) == 1
    expiration_by_product = {}
    for item in source.data[0].items:
        expiration_by_product.setdefault((item.msku, item.fnsku, item.asin), set()).add(item.expiration_date)
    assert any(item.expiration_date for item in source.data[0].items)
    for name in ("shipment-details-expiration-v2", "shipment-boxes-expiration-v2"):
        api, _, raw = records[name]
        parsed = api.model_validate(deepcopy(raw))
        assert parsed.response_count == 1 and len(parsed.data) == 1
        items = (parsed.data[0].items if name == "shipment-details-expiration-v2"
                 else [item for box in parsed.data[0].boxes for item in box.items])
        assert items and any(item.expiration_date for item in items)
        for item in items:
            assert expiration_by_product[(item.msku, item.fnsku, item.asin)] == {item.expiration_date}


def test_real_placement_options_preserve_full_offered_nulls_and_accepted_regions() -> None:
    records = real_publications()
    for name, status, counts, null_count in (
        ("offered-null", "OFFERED", [5, 1, 1, 1], 8),
        ("accepted-region", "ACCEPTED", [5], 0),
    ):
        api, _, raw = records[f"placement-options-{name}"]
        before = deepcopy(raw)
        options = raw["data"]["placementOptionList"]
        assert [len(option["shipmentInformationList"]) for option in options] == counts
        assert all(option["placementStatus"] == status for option in options)
        shipments = [shipment for option in options for shipment in option["shipmentInformationList"]]
        assert sum(shipment["shipmentName"] is None for shipment in shipments) == null_count
        parsed = api.model_validate(deepcopy(raw))
        assert raw == before
        assert parsed.response_count == parsed.total_count == len(options)
        assert [len(option.shipments) for option in parsed.data] == counts
        parsed_shipments = [shipment for option in parsed.data for shipment in option.shipments]
        for original, shipment in zip(shipments, parsed_shipments, strict=True):
            expected_name = "" if original["shipmentName"] is None else original["shipmentName"]
            assert type(shipment.shipment_name) is str and shipment.shipment_name == expected_name
            assert type(shipment.inbound_region) is str and shipment.inbound_region
            assert shipment.inbound_region == original["postalCodeMark"]


