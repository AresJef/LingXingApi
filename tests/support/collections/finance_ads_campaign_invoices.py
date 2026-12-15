"""Recompute public fixture relationships without local capture or provenance."""

from __future__ import annotations
from collections import Counter
from collections.abc import Iterable, Mapping
from support.json_types import JSONObject, JSONValue
import json
from typing import NoReturn
from finance_ads_campaign_invoices_contract import (
    validate_ads_campaign_invoices_response,
)
from response_contract import ContractError
from sample_collection import same_data


def fail(message: str, status: str = "difference") -> NoReturn:
    raise ContractError(status, [message])


def rows(raw: JSONObject) -> list[JSONObject]:
    return raw["data"]


def _bag(records: Iterable[JSONObject], *, items_sorted: bool = False) -> Counter[str]:
    return Counter(
        json.dumps(
            dict(row, items=sorted(row["items"])) if items_sorted else row,
            sort_keys=True,
            ensure_ascii=False,
            allow_nan=False,
        )
        for row in records
    )


def collection_evidence(
    raws: Mapping[str, JSONObject],
    bodies: Mapping[str, JSONObject],
) -> tuple[dict[str, JSONObject], JSONObject]:
    """Retain strict and items-order-only evidence separately; never reorder source records."""
    checks = {}

    def check(name: str, valid: bool) -> None:
        if not valid:
            fail("集合关系不符：" + name, "difference")
        checks[name] = {"status": "proved"}

    def compare(
        name: str, actual: JSONValue, expected: JSONValue, *, strict: bool = False
    ) -> None:
        exact = same_data(actual, expected)
        ordered_bag = _bag(actual) == _bag(expected)
        item_bag = _bag(actual, items_sorted=True) == _bag(expected, items_sorted=True)
        check(name, exact if strict else item_bag)
        checks[name].update(
            strict_data_equal=exact,
            strict_row_multiset_equal=ordered_bag,
            items_order_only_multiset_equal=item_bag,
        )

    for label, raw in raws.items():
        validate_ads_campaign_invoices_response(raw)
        body = bodies[label]
        check(label + "/page-size", len(rows(raw)) <= body.get("length", 20))
        check(
            label + "/invoice-membership",
            all(
                row["invoice_id"] in [s.strip() for s in body["invoice_id"].split(",")]
                for row in rows(raw)
            ),
        )
        types = body.get("ads_type")
        check(
            label + "/ad-type",
            not types or all(row["ads_type"] in types for row in rows(raw)),
        )
    def rr(label):
        return rows(raws[label])
    base = rr("raw-reference-full")
    compare("raw-final-reread", rr("raw-reference-repeat"), base, strict=True)
    for label, start, end in (
        ("defaults-omitted", 0, 20),
        ("length-zero", 0, 0),
        ("length-1", 0, 1),
        ("length-2", 0, 2),
        ("length-20", 0, 20),
        ("length-100", 0, 100),
        ("length-1000", 0, 150),
        ("length-1001", 0, 150),
        ("page-length2-offset1", 0, 2),
        ("page-length2-offset2", 2, 4),
        ("page-length2-offset3", 2, 4),
        ("page-length2-offset4", 4, 6),
        ("page-length20-offset150", 140, 150),
        ("page-length20-offset160", 160, 180),
    ):
        compare("raw-" + label + "/full-page", rr("raw-" + label), base[start:end])
        check("raw-" + label + "/total", raws["raw-" + label]["total"] == len(base))
    for label in ("batch-reverse-order", "batch-internal-space"):
        compare(
            "raw-" + label + "/batch",
            rr("raw-" + label),
            rr("raw-batch-two-invoices"),
            strict=True,
        )
    compare(
        "raw-batch-union",
        rr("raw-batch-two-invoices"),
        base + rr("raw-batch-second-alone"),
    )
    for label in (
        "batch-duplicate",
        "batch-with-no-match",
        "batch-100-identifiers",
        "normalized-sid-invoice",
        "ads-empty-list",
        "search-unknown-search-type",
        "search-field-only",
        "search-value-only",
        "search-campaign-space",
        "search-campaign-percent",
        "search-campaign-underscore",
    ):
        compare("raw-" + label + "/unfiltered", rr("raw-" + label), base)
    a, b, c, ab = (
        rr("gap-" + name) for name in ("single-A", "single-B", "single-C", "batch-AB")
    )
    for name, expected in (
        ("mixed-at-A", a),
        ("mixed-at-C", c),
        ("mixed-at-zero", []),
        ("mixed-reversed-at-A", a),
        ("batch-repeat", ab),
    ):
        compare("gap-" + name, rr("gap-" + name), expected, strict=True)
    compare("gap-batch-union", ab, a + b)
    for i in range(5):
        label = "gap-batch-page-" + str(i)
        check(
            label + "/request",
            bodies[label]["offset"] == i * 100 and bodies[label]["length"] == 100,
        )
        check(label + "/total", raws[label]["total"] == len(ab))
        compare(label + "/full-page", rr(label), ab[i * 100 : (i + 1) * 100])
    compare(
        "gap-pages-complete",
        [row for i in range(5) for row in rr("gap-batch-page-" + str(i))],
        ab,
    )
    for short, full in (
        ("SP", "SPONSORED PRODUCTS"),
        ("SB", "SPONSORED BRANDS"),
        ("SD", "SPONSORED DISPLAY"),
        ("SBV", "SPONSORED BRANDS VIDEO"),
    ):
        compare(
            "gap-type-" + short,
            rr("gap-batch-type-" + short),
            [row for row in a + b if row["ads_type"] == full],
        )
    compare(
        "gap-type-SP-SB",
        rr("gap-batch-type-SP-SB"),
        [
            row
            for row in a + b
            if row["ads_type"] in ("SPONSORED PRODUCTS", "SPONSORED BRANDS")
        ],
    )
    for label in ("gap-msku-item-nomatch", "gap-msku-alias-nomatch"):
        compare(label + "/no-match-fallback", rr(label), a, strict=True)
    for index in (0, 1):
        for field in ("item", "msku"):
            label = f"gap-followup-nomatch-{index}-{field}"
            compare(label + "/no-match-fallback", rr(label), a, strict=True)
    compare(
        "gap-item-filter-union",
        rr("gap-batch-item"),
        rr("gap-followup-single-A-item") + rr("gap-followup-single-B-item"),
        strict=True,
    )
    check("gap-name-no-match", rr("gap-followup-name-nomatch-control") == [])
    for label in (
        "raw-search-campaign-exact",
        "raw-search-campaign-substring",
        "raw-search-campaign-wire-name",
        "raw-search-campaign-case-swap",
        "raw-search-campaign-no-match",
        "raw-search-ads-sb-and-campaign",
        "raw-search-ads-sp-and-campaign",
        "gap-batch-name",
        "gap-batch-name-SB",
        "gap-batch-name-SP",
    ):
        body = bodies[label]
        reference = a + b if label.startswith("gap-") else base
        expected = [
            row
            for row in reference
            if body["search_value"] in row["campaign_name"]
            and (not body.get("ads_type") or row["ads_type"] in body["ads_type"])
        ]
        compare(label + "/full-name-filter", rr(label), expected)
    for label in (
        "raw-search-item-sp-substring",
        "raw-search-item-sb-exact",
        "raw-search-item-sb-substring",
        "raw-search-item-asin-alias",
        "gap-msku-item-substring",
        "gap-msku-alias-substring",
        "gap-msku-item-exact",
        "gap-msku-alias-exact",
    ):
        body = bodies[label]
        reference = a if label.startswith("gap-") else base
        expected = [
            row
            for row in reference
            if any(body["search_value"] in item for item in row["items"])
        ]
        compare(label + "/full-item-filter", rr(label), expected)
    records = [row for raw in raws.values() for row in rows(raw)]
    coverage = {
        "successful_responses": len(raws),
        "nonempty_responses": sum(bool(rows(raw)) for raw in raws.values()),
        "empty_responses": sum(not rows(raw) for raw in raws.values()),
        "row_appearances": len(records),
        "distinct_invoice_keys": len({row["invoice_id"] for row in records}),
        "distinct_activity_keys": len(
            {(row["invoice_id"], row["campaign_id"]) for row in records}
        ),
        "record_field_count": 13,
        "public_field_count": 12,
        "ad_types": dict(sorted(Counter(row["ads_type"] for row in records).items())),
        "price_types": dict(
            sorted(Counter(row["price_type"] for row in records).items())
        ),
        "negative_event_count_appearances": sum(
            row["cost_event_count"] < 0 for row in records
        ),
        "empty_items_appearances": sum(not row["items"] for row in records),
        "item_element_appearances": sum(len(row["items"]) for row in records),
        "nonempty_by_wire_field": {
            key: sum(row[key] not in (None, "", []) for row in records)
            for key in sorted(records[0])
        },
    }
    return checks, coverage
