"""Recompute public fixture relationships without local capture or provenance."""

from __future__ import annotations
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from support.json_types import JSONObject, JSONValue
import json
from typing import NoReturn
from finance_ledger_valuation_contract import validate_ledger_valuation_response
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


def matches_filter(wire: str, value: JSONValue, choices: Sequence[str | int]) -> bool:
    if wire == "business_types":
        return value in [str(v) for v in choices]
    if wire == "disposition_types":
        return value in [{1: "可用在途", 2: "可用", 3: "次品"}[v] for v in choices]
    return value in choices


def collection_evidence(
    raws: Mapping[str, JSONObject],
    bodies: Mapping[str, JSONObject],
) -> tuple[dict[str, JSONObject], JSONObject]:
    """Recompute full fixed-window page, filter and reread relations."""
    checks = {}

    def check(name: str, condition: bool) -> None:
        if not condition:
            fail("集合关系不符：" + name, "difference")
        checks[name] = {"status": "proved"}

    filters = {
        "shop_names": "shop_name",
        "wh_names": "wh_name",
        "mskus": "msku",
        "skus": "sku",
        "business_numbers": "business_number",
        "origin_accounts": "origin_account",
        "business_types": "business_type",
        "disposition_types": "disposition_type",
    }
    for label, raw in raws.items():
        validate_ledger_valuation_response(raw)
        body, records = bodies[label], rows(raw)
        check(label + "/size", raw["data"]["size"] == body.get("length", 10000))
        for wire, field in filters.items():
            check(
                label + "/" + wire,
                not body.get(wire)
                or all(matches_filter(wire, r[field], body[wire]) for r in records),
            )
        date_field = "stream_date" if body["query_type"] == "01" else "settlement_date"
        check(
            label + "/dates",
            all(
                body["start_date"] <= r[date_field] <= body["end_date"] for r in records
            ),
        )
    reference = rows(raws["reference-short-alltypes"])
    check(
        "reference-complete",
        len(reference) == raws["reference-short-alltypes"]["data"]["total"] == 57,
    )
    joined = []
    for offset in (0, 10, 20, 30, 40, 50, 60):
        label = f"paging-o{offset}-n10"
        body, page = bodies[label], raws[label]
        check(
            label + "/query",
            body["offset"] == offset
            and body["length"] == 10
            and same_data(
                {k: v for k, v in body.items() if k not in {"offset", "length"}},
                {
                    k: v
                    for k, v in bodies["reference-short-alltypes"].items()
                    if k not in {"offset", "length"}
                },
            ),
        )
        check(
            label + "/ordered-page",
            same_data(rows(page), reference[offset : offset + 10])
            and page["data"]["total"] == 57,
        )
        joined.extend(rows(page))
    check("fixed10-complete-ordered", same_data(joined, reference))
    check("fixed10-complete-multiset", _mult(joined) == _mult(reference))
    check("terminal-empty", rows(raws["paging-o60-n10"]) == [])
    check(
        "full-data-reread",
        same_data(
            raws["reference-reread"]["data"], raws["reference-short-alltypes"]["data"]
        ),
    )
    for label in (
        "date-type-wire-01",
        "none-optional-filters",
        "empty-string-arrays",
        "transaction-types-omitted",
    ):
        check(
            label + "/complete-data",
            same_data(raws[label]["data"], raws["reference-short-alltypes"]["data"]),
        )
    for label in ("default-both", "default-length"):
        check(
            label + "/same-records-default10000",
            same_data(rows(raws[label]), reference)
            and raws[label]["data"]["size"] == 10000,
        )
    check(
        "default-offset",
        same_data(raws["default-offset"]["data"], raws["paging-o0-n10"]["data"]),
    )
    for offset, start in ((1, 0), (9, 0), (11, 10)):
        check(
            f"unaligned-{offset}",
            same_data(
                rows(raws[f"paging-o{offset}-n10"]), reference[start : start + 10]
            )
            and not same_data(
                rows(raws[f"paging-o{offset}-n10"]), reference[offset : offset + 10]
            ),
        )
    selected = [
        label
        for label in raws
        if label.endswith("-scalar")
        or label.endswith("-multi")
        or label
        in (
            "dispositions-1",
            "dispositions-2",
            "dispositions-3",
            "dispositions-2-3",
            "all-filters-intersection",
        )
    ]
    for label in selected:
        body = bodies[label]
        expected = [
            r
            for r in reference
            if all(
                not body.get(w) or matches_filter(w, r[f], body[w])
                for w, f in filters.items()
            )
        ]
        check(label + "/exact-subset", _mult(rows(raws[label])) == _mult(expected))
    for day in (12, 15):
        label = f"single-day-{day}"
        check(
            label + "/exact-date-subset",
            _mult(rows(raws[label]))
            == _mult([r for r in reference if r["stream_date"] == f"2026-10-{day}"]),
        )
    for label, count in (
        ("reference-month-sales", 113),
        ("reference-short-settlement", 41),
    ):
        check(
            label + "/complete",
            len(rows(raws[label])) == raws[label]["data"]["total"] == count,
        )
    all_rows = [r for raw in raws.values() for r in rows(raw)]
    coverage = {
        "successful_responses": len(raws),
        "empty_responses": sum(not rows(r) for r in raws.values()),
        "row_appearances": len(all_rows),
        "unique_complete_rows": len(_mult(all_rows)),
        "unique_keys": len({r["unique_key"] for r in all_rows}),
        "business_types": sorted({r["business_type"] for r in all_rows}),
        "record_key_counts": sorted({len(r) for r in all_rows}),
        "reference_complete_rows": len(reference),
        "initial_six_pages_are_partial": True,
        "public_sdk_sources": 42,
        "unaligned_offset_is_exact_row_offset": False,
        "nonempty_unobserved_wrapper_fields": ["orders"],
    }
    return checks, coverage
