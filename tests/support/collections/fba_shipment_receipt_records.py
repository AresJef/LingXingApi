"""Recompute relationships from sanitized public fixtures only."""

from __future__ import annotations
from collections.abc import Mapping
from copy import deepcopy
from support.json_types import JSONObject, JSONValue
from sample_collection import same_data

LABELS: tuple[str, ...] = (
    "one-day-reference",
    "01-aug-a-shipment-only",
    "control-first-nonempty",
)


def rows(raw: object) -> list[JSONValue]:
    return raw.get("data", []) if type(raw) is dict else []


def collection_evidence(
    raws: Mapping[str, JSONObject],
    bodies: Mapping[str, JSONObject],
) -> tuple[dict[str, JSONObject], JSONObject]:
    from lingxingapi.fba.schema import ShipmentReceiptRecords
    from pydantic import TypeAdapter

    checks = {}
    for label in LABELS:
        raw, body = raws[label], bodies[label]
        parsed = ShipmentReceiptRecords.model_validate(deepcopy(raw))
        matches = all(
            row.sid == body["sid"]
            and (
                "fba_shipment_id" not in body
                or row.shipment_id in body["fba_shipment_id"]
            )
            and ("event_date" not in body or row.received_date == body["event_date"])
            for row in parsed.data
        )
        wire_total = TypeAdapter(
            ShipmentReceiptRecords.model_fields["total_count"].annotation
        ).validate_python(raw["total"])
        matches = (
            matches
            and wire_total == parsed.total_count == len(parsed.data)
            and body["offset"] == 0
            and len(parsed.data) <= body["length"]
        )
        matches = matches and (
            not parsed.data if label == LABELS[0] else bool(parsed.data)
        )
        checks[label] = {"status": "proved" if matches else "failed"}
    same = same_data(raws[LABELS[1]]["data"], raws[LABELS[2]]["data"])
    checks["shipment-only-and-date-control-data"] = {
        "status": "proved" if same else "failed"
    }
    coverage = {
        "successful_responses": 3,
        "empty_responses": 1,
        "nonempty_responses": 2,
        "receipt_rows_with_duplicates": sum(len(rows(raw)) for raw in raws.values()),
        "independent_receipt_records": len(
            {
                (r["unique_md5"], r["unique_index"])
                for raw in raws.values()
                for r in rows(raw)
            }
        ),
    }
    return checks, coverage
