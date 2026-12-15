"""Recompute public fixture relationships without local capture or provenance."""

from __future__ import annotations
from collections import Counter
from collections.abc import Iterable, Mapping
from support.json_types import JSONObject
import json
from typing import NoReturn
from finance_ledger_summary_contract import validate_ledger_summary_response
from response_contract import ContractError
from sample_collection import same_data


def fail(message: str, status: str = "difference") -> NoReturn:
    raise ContractError(status, [message])


def rows(raw: JSONObject) -> list[JSONObject]:
    return raw["data"]["records"]


def _mult(records: Iterable[JSONObject]) -> Counter[str]:
    return Counter(
        json.dumps(row, sort_keys=True, ensure_ascii=False) for row in records
    )


def collection_evidence(
    raws: Mapping[str, JSONObject],
    bodies: Mapping[str, JSONObject],
) -> tuple[dict[str, JSONObject], JSONObject]:
    """Recompute full records, wrappers, filters and the observed fixed page relations."""
    checks = {}

    def check(name: str, condition: bool) -> None:
        if not condition:
            fail("集合关系不符：" + name, "difference")
        checks[name] = {"status": "proved"}

    for label, raw in raws.items():
        validate_ledger_summary_response(raw)
        body, records = bodies[label], rows(raw)
        check(
            label + "/length",
            len(records) <= body.get("length", 20)
            and raw["data"]["size"] == body.get("length", 20),
        )
        for wire, field in (
            ("sellerIds", "sellerId"),
            ("asins", "asin"),
            ("mskus", "msku"),
            ("fnskus", "fnsku"),
            ("locations", "location"),
        ):
            check(
                label + "/" + wire,
                not body.get(wire) or all(row[field] in body[wire] for row in records),
            )
        check(
            label + "/dimension",
            body["queryType"] in (1, 2)
            and all(
                len(row["date"]) == (7 if body["queryType"] == 1 else 10)
                for row in records
            ),
        )
        check(
            label + "/date",
            all(body["startDate"] <= row["date"] <= body["endDate"] for row in records),
        )
        check(
            label + "/disposition",
            body.get("disposition") not in ("01", "02")
            or all(row["disposition"] == body["disposition"] for row in records),
        )
    def getrows(name):
        return rows(raws[name])
    month, day = getrows("target-month-reference"), getrows("target-day-reference")
    check(
        "initial-all-equals-omitted",
        same_data(getrows("october-month-default"), getrows("october-month-all")),
    )
    for label in (
        "month-reference-reread",
        "seller-list",
        "asin-list",
        "month-short-date-input",
        "disposition-all",
    ):
        check(label + "/complete-reference", same_data(getrows(label), month))
    for label, reference in (("month", month), ("day", day)):
        first, last = "target-" + label + "-reference", label + "-reference-reread"
        check(
            label + "/complete-data-reread",
            same_data(raws[first]["data"], raws[last]["data"]),
        )
        check(
            label + "/complete-reference-total",
            len(reference) == raws[first]["data"]["total"],
        )
        offsets = (0, 10, 20, 30, 40) if label == "month" else (0, 10, 20, 30)
        joined = []
        query = {k: v for k, v in bodies[label + "-page-0"].items() if k != "offset"}
        for offset in offsets:
            name = label + "-page-" + str(offset)
            body, page = bodies[name], raws[name]
            check(
                name + "/query",
                same_data({k: v for k, v in body.items() if k != "offset"}, query)
                and body["length"] == 10
                and body["offset"] == offset,
            )
            check(name + "/total", page["data"]["total"] == len(reference))
            check(
                name + "/ordered-page",
                same_data(rows(page), reference[offset : offset + 10]),
            )
            joined.extend(rows(page))
        check(label + "/fixed10-ordered-complete", same_data(joined, reference))
        check(label + "/fixed10-complete-multiset", _mult(joined) == _mult(reference))
        check(
            label + "/terminal-empty", not getrows(label + "-page-" + str(offsets[-1]))
        )
        check(
            label + "/unique-identities",
            len({(r["uniqueMd5"], r["uniqueMd5Idx"]) for r in reference})
            == len(reference),
        )
    for label in (
        "default-pagination",
        "only-length",
        "only-offset",
        "explicit-default",
    ):
        check(label + "/default20", same_data(getrows(label), month[:20]))
    check("length-one-first-row", same_data(getrows("month-length-one"), month[:1]))
    for label, reference, offset, start in (
        ("month-unaligned-1", month, 1, 0),
        ("month-unaligned-9", month, 9, 0),
        ("month-unaligned-11", month, 11, 10),
        ("day-unaligned-one", day, 1, 0),
    ):
        check(
            label + "/observed-page-not-row-offset",
            bodies[label]["offset"] == offset
            and bodies[label]["length"] == 10
            and same_data(getrows(label), reference[start : start + 10])
            and not same_data(getrows(label), reference[offset : offset + 10]),
        )
    for label, code in (
        ("disposition-sellable", "01"),
        ("disposition-unsellable", "02"),
    ):
        check(
            label + "/exact-subset",
            same_data(getrows(label), [r for r in month if r["disposition"] == code]),
        )
    check(
        "disposition-partition",
        _mult(getrows("disposition-sellable") + getrows("disposition-unsellable"))
        == _mult(month),
    )
    for label in (
        "mskus-single",
        "mskus-multi",
        "fnskus-single",
        "fnskus-multi",
        "country_codes-single",
        "country_codes-multi",
        "all-filters-intersection",
    ):
        body = bodies[label]
        expected = [
            r
            for r in month
            if all(
                not body.get(wire) or r[field] in body[wire]
                for wire, field in (
                    ("mskus", "msku"),
                    ("fnskus", "fnsku"),
                    ("locations", "location"),
                )
            )
            and (
                body.get("disposition") not in ("01", "02")
                or r["disposition"] == body["disposition"]
            )
        ]
        check(label + "/exact-subset", same_data(getrows(label), expected))
    check(
        "two-month-includes-october",
        same_data(
            [r for r in getrows("two-month-window") if r["date"] == "2026-10"], month
        ),
    )
    check(
        "three-day-includes-reference",
        same_data(
            [r for r in getrows("three-day-window") if r["date"] == "2026-10-15"], day
        ),
    )
    for label, wire, field, target in (
        ("seller-multi", "sellerIds", "sellerId", "seller-list"),
        ("asin-multi", "asins", "asin", "asin-list"),
    ):
        check(
            label + "/includes-target",
            same_data(
                [r for r in getrows(label) if r[field] == bodies[target][wire][0]],
                month,
            ),
        )
    all_rows = [row for raw in raws.values() for row in rows(raw)]
    coverage = {
        "successful_responses": len(raws),
        "empty_responses": sum(not rows(raw) for raw in raws.values()),
        "row_appearances": len(all_rows),
        "unique_complete_rows": len(_mult(all_rows)),
        "unique_md5_idx_pairs": len(
            {(r["uniqueMd5"], r["uniqueMd5Idx"]) for r in all_rows}
        ),
        "independent_sellers": len({r["sellerId"] for r in all_rows}),
        "month_complete_rows": len(month),
        "day_complete_rows": len(day),
        "initial_six_pages_are_partial": True,
        "public_sdk_sources": 39,
        "unaligned_offset_is_exact_row_offset": False,
        "nonempty_unobserved_wrapper_fields": ["countId", "maxLimit", "orders"],
    }
    return checks, coverage
