"""Recompute relationships from sanitized public fixtures only."""

from __future__ import annotations
from collections.abc import Mapping
from support.json_types import JSONObject, JSONValue
from sample_collection import same_data


def rows(raw: JSONObject) -> list[JSONValue]:
    data = raw.get("data")
    return (
        data.get("list", [])
        if type(raw.get("code")) is int and raw["code"] == 0 and type(data) is dict
        else []
    )


def page_matches(raw: JSONObject, body: JSONObject) -> bool:
    try:
        actual, total = rows(raw), raw["total"]
        if (
            type(raw["code"]) is not int
            or raw["code"] != 0
            or type(total) is not int
            or total < 0
        ):
            return False
        if len(actual) != min(body["length"], max(0, total - body["offset"])):
            return False
        if not all(
            str(row["sid"]) in body["sid"].split(",")
            and body["start_date"] <= row["gmt_create"][:10] < body["end_date"]
            for row in actual
        ):
            return False
        for field, wire in (
            ("shipment_id", "shipment_id"),
            ("shipment_status", "shipment_status"),
        ):
            if field in body and not all(
                row[wire] in body[field].split(",") for row in actual
            ):
                return False
        if "extra_date_field" in body and not all(
            body["start_extra_date"]
            <= row["gmt_modified"][:10]
            < body["end_extra_date"]
            for row in actual
        ):
            return False
        return True
    except (KeyError, TypeError, ValueError):
        return False


def evaluate(
    raws: Mapping[str, JSONObject],
    bodies: Mapping[str, JSONObject],
) -> tuple[dict[str, JSONObject], JSONObject]:
    def check(ok: bool) -> dict[str, object]:
        return {"status": "proved" if ok else "failed"}

    ref, end = rows(raws["reference"]), rows(raws["control-end"])
    stable = (
        same_data(raws["reference"]["data"], raws["control-end"]["data"])
        and raws["reference"]["total"] == raws["control-end"]["total"]
    )
    checks = {
        label: check(page_matches(raws[label], bodies[label])) for label in bodies
    }
    checks["reference_complete"] = check(
        bool(ref)
        and len(ref) == raws["reference"]["total"] <= bodies["reference"]["length"]
    )
    checks["control_stability"] = {"status": "proved" if stable else "inconclusive"}
    checks["page_concat"] = check(
        same_data(ref, rows(raws["page-first"]) + rows(raws["page-second"]))
        and all(
            raws[label]["total"] == len(ref)
            for label in ("page-first", "page-second", "page-beyond")
        )
        and rows(raws["page-beyond"]) == []
    )
    for label, field in (
        ("shipment-id", "shipment_id"),
        ("status-known", "shipment_status"),
    ):
        expected = [row for row in ref if row[field] in bodies[label][field].split(",")]
        checks[label + "-complete"] = check(
            bool(expected)
            and raws[label]["total"] == len(expected)
            and same_data(expected, rows(raws[label]))
        )
    expected = [
        row
        for row in ref
        if bodies["reference"]["start_date"]
        <= row["gmt_modified"][:10]
        < bodies["reference"]["end_date"]
    ]
    checks["updated-complete"] = check(
        raws["updated-window"]["total"] == len(expected)
        and same_data(expected, rows(raws["updated-window"]))
    )
    if not stable:
        for name in (
            "page_concat",
            "shipment-id-complete",
            "status-known-complete",
            "updated-complete",
        ):
            checks[name]["status"] = "inconclusive"
    observed = ref + rows(raws["account-B"])
    items = [item for row in observed for item in row["item_list"]]
    coverage = {
        "shipment_rows": len(observed),
        "item_rows": len(items),
        "statuses": sorted({row["shipment_status"] for row in observed}),
        "tracking_rows": sum(len(row["tracking_number_list"]) for row in observed),
        "shipment_plan_values": sum(len(item["shipment_plan_list"]) for item in items),
        "is_awd_null_rows": sum(row["is_awd"] is None for row in observed),
        "remark_null_rows": sum(row["remark"] is None for row in observed),
        "asin_null_rows": sum(item["asin"] is None for item in items),
        "nonempty_remark_rows": sum(bool(row["remark"]) for row in observed),
        "zid_ignored_rows": sum("zid" in item for item in items),
    }
    checks["item_coverage"] = check(bool(items))
    return checks, coverage
