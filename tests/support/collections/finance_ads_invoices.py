"""Recompute public fixture relationships without local capture or provenance."""

from __future__ import annotations
from collections import Counter
from collections.abc import Iterable, Mapping
from support.json_types import JSONObject
import json
from typing import NoReturn
from finance_ads_invoices_contract import validate_ads_invoices_response
from response_contract import ContractError
from sample_collection import same_data

SEARCH_DEPENDENCIES: dict[str, tuple[str, int | None, int | None]] = {
    "invoice-prefix": ("invoice-exact", 0, 5),
    "all-intersection": ("invoice-exact", None, None),
    "search-value-alone": ("invoice-exact", None, None),
    "search-campaign-wire": ("search-campaign", None, None),
    "search-campaign-prefix": ("search-campaign", 0, 5),
    "video-campaign-with-sb": ("video-campaign-exact", None, None),
    "video-campaign-with-sbv": ("video-campaign-exact", None, None),
    "video-campaign-substring": ("video-campaign-exact", 2, 19),
    "video-asin-substring": ("video-asin-exact", 2, 8),
    "sp-msku-substring": ("sp-msku-exact", 1, 12),
}


def fail(message: str, status: str = "difference") -> NoReturn:
    raise ContractError(status, [message])


def rows(raw: JSONObject) -> list[JSONObject]:
    return [] if raw["data"] is None else raw["data"]


def _bag(records: Iterable[JSONObject]) -> Counter[str]:
    return Counter(
        json.dumps(row, sort_keys=True, ensure_ascii=False, allow_nan=False)
        for row in records
    )


def collection_evidence(
    raws: Mapping[str, JSONObject],
    bodies: Mapping[str, JSONObject],
) -> tuple[dict[str, JSONObject], JSONObject]:
    """Recheck full records, fixed pages and observed controls without inventing identities."""
    checks = {}

    def check(name: str, valid: bool) -> None:
        if not valid:
            fail("集合关系不符：" + name, "difference")
        checks[name] = {"status": "proved"}

    for label, raw in raws.items():
        validate_ads_invoices_response(raw)
        body, records = bodies[label], rows(raw)
        check(label + "/length", len(records) <= body.get("length", 20))
        check(
            label + "/issue-date",
            all(
                body["invoice_start_time"]
                <= row["invoice_date"]
                <= body["invoice_end_time"]
                for row in records
            ),
        )
        check(
            label + "/sids",
            not body.get("sids") or all(row["sid"] in body["sids"] for row in records),
        )
    def rr(label):
        return rows(raws[label])
    ref = rr("short-complete-reference")
    check(
        "short-reference-complete",
        len(ref) == raws["short-complete-reference"]["total"] == 112,
    )
    check(
        "fixed-pages-complete-order",
        same_data(
            ref,
            [row for offset in range(0, 121, 20) for row in rr("page-" + str(offset))],
        ),
    )
    for offset in range(0, 121, 20):
        label = "page-" + str(offset)
        check(
            label + "/fixed-request",
            bodies[label].get("offset") == offset
            and bodies[label].get("length") == 20
            and raws[label]["total"] == 112
            and same_data(rr(label), ref[offset : offset + 20]),
        )
    for label, expected in [
        ("unaligned-1", ref[:20]),
        ("unaligned-19", ref[:20]),
        ("unaligned-21", ref[20:40]),
        ("length-one", ref[:1]),
        ("length-zero", []),
        ("length-201", ref),
        ("offset-at-total", ref[100:120]),
        ("search-field-alone", ref),
        ("search-value-alone", ref),
        ("reference-repeat", ref),
    ]:
        check(
            label + "/full-data",
            same_data(rr(label), expected) and raws[label]["total"] == 112,
        )
    for label in ("default-both", "default-length", "default-offset"):
        check(
            label + "/default-page",
            same_data(rr(label), ref[:20]) and raws[label]["total"] == 112,
        )
    for label in ("sid-scalar", "sids-two", "sid-duplicate"):
        expected = [row for row in ref if row["sid"] in bodies[label]["sids"]]
        check(
            label + "/complete-filter",
            _bag(rr(label)) == _bag(expected)
            and len(rr(label)) == raws[label]["total"],
        )
    for label in ("date-day-first", "date-day-last"):
        body = bodies[label]
        check(
            label + "/complete-date",
            _bag(rr(label))
            == _bag(
                [
                    row
                    for row in ref
                    if body["invoice_start_time"]
                    <= row["invoice_date"]
                    <= body["invoice_end_time"]
                ]
            ),
        )
    check(
        "daily-partitions",
        _bag(rr("date-day-first") + rr("date-day-last")) == _bag(ref),
    )
    for label in ("short-sp", "short-sb", "short-sd", "short-sbv"):
        check(
            label + "/complete-subset",
            _bag(rr(label)) <= _bag(ref) and len(rr(label)) == raws[label]["total"],
        )
    check(
        "observed-sp-sb-union",
        _bag(rr("types-sp-sb")) == (_bag(rr("short-sp")) | _bag(rr("short-sb"))),
    )
    for label in ("types-all", "types-empty"):
        check(label + "/unfiltered", _bag(rr(label)) == _bag(ref))
    for label in ("invoice-exact", "invoice-prefix", "invoice-no-match"):
        expected = [
            row for row in ref if bodies[label]["search_value"] in row["invoice_id"]
        ]
        check(
            label + "/complete-search",
            _bag(rr(label)) == _bag(expected)
            and len(rr(label)) == raws[label]["total"],
        )
    check(
        "campaign-wire-equivalence",
        same_data(rr("search-campaign"), rr("search-campaign-wire")),
    )
    for label in (
        "search-msku",
        "search-asin",
        "search-campaign",
        "search-campaign-wire",
        "search-campaign-prefix",
    ):
        check(
            label + "/account-subset",
            _bag(rr(label)) <= _bag(rr("search-account-reference")),
        )
    check(
        "linked-full-reread",
        same_data(rr("invoice-day-reference"), rr("invoice-day-reference-repeat"))
        and len(rr("invoice-day-reference")) == raws["invoice-day-reference"]["total"],
    )
    for label in (
        "video-campaign-exact",
        "video-campaign-substring",
        "video-asin-exact",
        "video-asin-substring",
        "sp-msku-exact",
        "sp-msku-substring",
        "video-campaign-with-sb",
    ):
        check(
            label + "/linked-complete-subset",
            _bag(rr(label)) <= _bag(rr("invoice-day-reference"))
            and len(rr(label)) == raws[label]["total"],
        )
    for child, parent in (
        ("video-campaign-substring", "video-campaign-exact"),
        ("video-asin-substring", "video-asin-exact"),
        ("sp-msku-substring", "sp-msku-exact"),
        ("video-campaign-with-sb", "video-campaign-exact"),
    ):
        check(child + "/search-result-equality", same_data(rr(child), rr(parent)))
    for label in (
        "sid-zero",
        "mid-zero",
        "sid-mid-intersection",
        "invoice-campaign-no-match",
        "video-campaign-with-sbv",
    ):
        check(label + "/observed-empty", not rr(label) and raws[label]["total"] == 0)
    for child, (parent, start, end) in SEARCH_DEPENDENCIES.items():
        check(
            child + "/query-dependency",
            bodies[child]["search_value"] == bodies[parent]["search_value"][start:end],
        )
    check(
        "supplement-complete",
        len(rr("currency-extra-complete"))
        == raws["currency-extra-complete"]["total"]
        == 47,
    )
    for label in (
        "legacy-2022-11-reference",
        "legacy-2022-12-reference",
        "legacy-2023-01-reference",
        "legacy-2023-06-reference",
    ):
        check(
            label + "/partial-history", len(rr(label)) == 1 and raws[label]["total"] > 1
        )
    records = [row for raw in raws.values() for row in rows(raw)]
    coverage = {
        "successful_responses": len(raws),
        "nonempty_responses": sum(bool(rows(raw)) for raw in raws.values()),
        "empty_responses": sum(not rows(raw) for raw in raws.values()),
        "empty_lists": sum(raw["data"] == [] for raw in raws.values()),
        "null_responses": sum(raw["data"] is None for raw in raws.values()),
        "row_appearances": len(records),
        "distinct_invoice_keys": len(
            {(row["sid"], row["invoice_id"]) for row in records}
        ),
        "record_field_count": 14,
        "currency_symbols": sorted({row["currency_icon"] for row in records}),
        "nonempty_by_wire_field": {
            key: sum(row[key] is not None and row[key] != "" for row in records)
            for key in sorted(records[0])
        },
        "historical_sdk_failures": 2,
    }
    return checks, coverage
