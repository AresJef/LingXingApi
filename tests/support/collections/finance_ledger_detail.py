"""Recompute public fixture relationships without local capture or provenance."""

from __future__ import annotations
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping
from support.json_types import JSONObject, JSONValue
import json
from typing import NoReturn
from finance_ledger_detail_contract import validate_ledger_detail_response
from response_contract import ContractError
from sample_collection import same_data

EXTENDED_LABELS: tuple[str, ...] = (
    "baseline",
    "asins-a",
    "asins-b",
    "mskus-a",
    "mskus-b",
    "mskus-both",
    "fnskus-a",
    "fnskus-b",
    "fnskus-both",
    "country_codes-a",
    "country_codes-b",
    "country_codes-both",
    "seller-other",
    "seller-both",
    "combined-mismatch",
    "default-none",
    "split-first",
    "split-tail",
    "end-empty",
    "baseline-repeat",
    "baseline-before",
    "length50-offset0",
    "length50-offset49",
    "length50-offset50",
    "length50-offset99",
    "length50-offset100",
    "length50-offset150",
    "length25-offset49",
    "length25-offset50",
    "length1-offset50",
    "length1000-offset1000",
    "baseline-after",
    "pagination-expanded-baseline-before",
    "pagination-expanded-length7-offset6",
    "pagination-expanded-length7-offset7",
    "pagination-expanded-length15-offset29",
    "pagination-expanded-length15-offset30",
    "pagination-expanded-length33-offset65",
    "pagination-expanded-length33-offset66",
    "pagination-expanded-length60-offset100",
    "pagination-expanded-length100-offset100",
    "pagination-expanded-length100-offset101",
    "pagination-expanded-length30-offset120",
    "pagination-expanded-baseline-after",
)

PARAMETER_LABELS: tuple[str, ...] = (
    "baseline",
    "asins-a",
    "asins-b",
    "mskus-a",
    "mskus-b",
    "mskus-both",
    "fnskus-a",
    "fnskus-b",
    "fnskus-both",
    "country_codes-a",
    "country_codes-b",
    "country_codes-both",
    "seller-other",
    "seller-both",
    "combined-mismatch",
    "default-none",
    "split-first",
    "split-tail",
    "end-empty",
    "baseline-repeat",
)

PAGINATION_LABELS: tuple[str, ...] = (
    "baseline-before",
    "length50-offset0",
    "length50-offset49",
    "length50-offset50",
    "length50-offset99",
    "length50-offset100",
    "length50-offset150",
    "length25-offset49",
    "length25-offset50",
    "length1-offset50",
    "length1000-offset1000",
    "baseline-after",
)

EXPANDED_LABELS: tuple[str, ...] = (
    "pagination-expanded-baseline-before",
    "pagination-expanded-length7-offset6",
    "pagination-expanded-length7-offset7",
    "pagination-expanded-length15-offset29",
    "pagination-expanded-length15-offset30",
    "pagination-expanded-length33-offset65",
    "pagination-expanded-length33-offset66",
    "pagination-expanded-length60-offset100",
    "pagination-expanded-length100-offset100",
    "pagination-expanded-length100-offset101",
    "pagination-expanded-length30-offset120",
    "pagination-expanded-baseline-after",
)


def fail(message: str, status: str = "difference") -> NoReturn:
    raise ContractError(status, [message])


def _canon(value: JSONValue) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)


def _bag(records: Iterable[JSONObject]) -> Counter[str]:
    return Counter(map(_canon, records))


def additional_collection_evidence(
    raws: Mapping[str, JSONObject],
    bodies: Mapping[str, JSONObject],
    check: Callable[[str, bool], None],
) -> JSONObject:
    """Verify the 44 actual queries, without resurrecting rejected offset assumptions."""
    if not all(label in raws and label in bodies for label in EXTENDED_LABELS):
        fail("缺失补充查询")
    data = {label: raws[label]["data"] for label in EXTENDED_LABELS}
    for label in EXTENDED_LABELS:
        validate_ledger_detail_response(raws[label])
        body, page = bodies[label], data[label]
        records = page["records"]
        check(label + "/response-limit", len(records) <= body.get("length", 20))
        for wire, field in (
            ("sellerIds", "sellerId"),
            ("asins", "asin"),
            ("mskus", "msku"),
            ("fnskus", "fnsku"),
            ("locations", "location"),
        ):
            check(
                label + "/filter/" + wire,
                not body.get(wire) or all(row[field] in body[wire] for row in records),
            )
        check(
            label + "/dates",
            all(
                body["startDate"] <= row["date"][:10] <= body["endDate"]
                for row in records
            ),
        )
    base = data["baseline"]["records"]
    check("parameter/baseline-101", len(base) == data["baseline"]["total"] == 101)
    for prefix, wire, field in (
        ("asins", "asins", "asin"),
        ("mskus", "mskus", "msku"),
        ("fnskus", "fnskus", "fnsku"),
        ("country_codes", "locations", "location"),
    ):
        for suffix in ("a", "b", "both"):
            label = prefix + "-" + suffix
            if label not in data:
                continue
            expected = [row for row in base if row[field] in bodies[label][wire]]
            check(
                label + "/complete-filter",
                _bag(data[label]["records"]) == _bag(expected)
                and len(expected) == data[label]["total"],
            )
        union = base if prefix == "asins" else data[prefix + "-both"]["records"]
        check(
            prefix + "/disjoint-union",
            _bag(data[prefix + "-a"]["records"]) + _bag(data[prefix + "-b"]["records"])
            == _bag(union),
        )
    check(
        "parameter/seller-union",
        _bag(base) + _bag(data["seller-other"]["records"])
        == _bag(data["seller-both"]["records"]),
    )
    check(
        "parameter/seller-complete",
        all(
            len(data[label]["records"]) == data[label]["total"]
            for label in ("seller-other", "seller-both")
        ),
    )
    body = bodies["combined-mismatch"]
    expected = [
        row
        for row in base
        if all(
            row[field] in body[wire]
            for wire, field in (
                ("asins", "asin"),
                ("mskus", "msku"),
                ("fnskus", "fnsku"),
            )
        )
    ]
    check(
        "parameter/combined-mismatch",
        _bag(expected) == _bag(data["combined-mismatch"]["records"])
        and len(expected) == data["combined-mismatch"]["total"] == 0,
    )
    check(
        "parameter/default-omissions",
        not set(bodies["default-none"])
        & {
            "offset",
            "length",
            "mskus",
            "fnskus",
            "locations",
            "eventTypes",
            "disposition",
            "referenceId",
        },
    )
    # The original split-tail/end-empty names describe rejected expectations, not actual results.
    for label in ("default-none", "split-first", "split-tail", "end-empty"):
        body, page = bodies[label], data[label]
        length, offset = body.get("length", 20), body.get("offset", 0)
        start = offset // length * length
        check(
            label + "/observed-page",
            _canon(page["records"]) == _canon(base[start : start + length])
            and page["total"] == 101
            and page["current"] == offset // length + 1
            and page["size"] == length
            and page["pages"] == (101 + length - 1) // length,
        )
    check(
        "parameter/complete-data-reread",
        _canon(data["baseline"]) == _canon(data["baseline-repeat"]),
    )
    check(
        "pagination/cross-batch-complete-data",
        _canon(data["baseline"]) == _canon(data["baseline-before"]),
    )
    paging_base = data["baseline-before"]["records"]
    base_query = {
        key: value
        for key, value in bodies["baseline-before"].items()
        if key not in {"offset", "length"}
    }
    for label in PAGINATION_LABELS:
        body, page = bodies[label], data[label]
        length, offset = body["length"], body["offset"]
        start = offset // length * length
        check(
            label + "/query-stable",
            _canon(
                {
                    key: value
                    for key, value in body.items()
                    if key not in {"offset", "length"}
                }
            )
            == _canon(base_query),
        )
        check(
            label + "/observed-page-ordered",
            _canon(page["records"]) == _canon(paging_base[start : start + length]),
        )
        check(
            label + "/observed-page-multiset",
            _bag(page["records"]) == _bag(paging_base[start : start + length]),
        )
        check(
            label + "/observed-page-metadata",
            page["total"] == 101
            and page["current"] == offset // length + 1
            and page["size"] == length
            and page["pages"] == (101 + length - 1) // length,
        )
    joined = sum(
        (
            data[label]["records"]
            for label in ("length50-offset0", "length50-offset50", "length50-offset100")
        ),
        [],
    )
    check("pagination/fixed50-complete-ordered", _canon(joined) == _canon(paging_base))
    check("pagination/fixed50-complete-multiset", _bag(joined) == _bag(paging_base))
    check(
        "pagination/fixed50-unique-keys",
        len({(row["uniqueMd5"], row["uniqueMd5Idx"]) for row in joined}) == 101,
    )
    check(
        "pagination/two-tail-empty",
        data["length50-offset150"]["records"]
        == data["length1000-offset1000"]["records"]
        == [],
    )
    check(
        "pagination/complete-data-reread",
        _canon(data["baseline-before"]) == _canon(data["baseline-after"]),
    )
    check(
        "pagination/rejected-independent-row-offset",
        _canon(data["length50-offset49"]["records"]) != _canon(paging_base[49:99])
        and _canon(data["length50-offset99"]["records"]) != _canon(paging_base[99:149])
        and _canon(data["length25-offset49"]["records"]) != _canon(paging_base[49:74]),
    )

    expanded_base = data["pagination-expanded-baseline-before"]
    expanded_query = {
        key: value
        for key, value in bodies["pagination-expanded-baseline-before"].items()
        if key not in {"offset", "length"}
    }
    check(
        "pagination-expanded/cross-batch-complete-data",
        _canon(expanded_base) == _canon(data["baseline"]),
    )
    discriminating = []
    for label in EXPANDED_LABELS:
        body, page = bodies[label], data[label]
        length, offset = body["length"], body["offset"]
        start = offset // length * length
        expected = expanded_base["records"][start : start + length]
        check(
            label + "/query-stable",
            _canon(
                {
                    key: value
                    for key, value in body.items()
                    if key not in {"offset", "length"}
                }
            )
            == _canon(expanded_query),
        )
        check(
            label + "/observed-page-ordered",
            _canon(page["records"]) == _canon(expected),
        )
        check(
            label + "/observed-page-multiset", _bag(page["records"]) == _bag(expected)
        )
        check(
            label + "/observed-page-metadata",
            page["total"] == 101
            and page["current"] == offset // length + 1
            and page["size"] == length
            and page["pages"] == (101 + length - 1) // length,
        )
        if _canon(page["records"]) != _canon(
            expanded_base["records"][offset : offset + length]
        ):
            discriminating.append(label.removeprefix("pagination-expanded-"))
    check(
        "pagination-expanded/five-discriminating-cases",
        discriminating
        == [
            "length7-offset6",
            "length15-offset29",
            "length33-offset65",
            "length60-offset100",
            "length100-offset101",
        ],
    )
    check(
        "pagination-expanded/offset-total-is-not-empty",
        len(data["pagination-expanded-length100-offset101"]["records"]) == 1,
    )
    check(
        "pagination-expanded/true-tail-empty",
        data["pagination-expanded-length30-offset120"]["records"] == [],
    )
    check(
        "pagination-expanded/complete-data-reread",
        _canon(expanded_base) == _canon(data["pagination-expanded-baseline-after"]),
    )
    return {
        "parameter_responses": len(PARAMETER_LABELS),
        "pagination_followup_responses": len(PAGINATION_LABELS),
        "pagination_expanded_responses": len(EXPANDED_LABELS),
        "additional_row_appearances": sum(
            len(data[label]["records"]) for label in EXTENDED_LABELS
        ),
        "fixed50_complete_rows": 101,
        "historical_failed_expectations_preserved": 4,
        "pagination_rule_scope": "observed_fixed_window_only",
    }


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
    checks = {}

    def check(name: str, condition: bool) -> None:
        if not condition:
            fail("集合关系不符：" + name, "difference")
        checks[name] = {"status": "proved"}

    groups = defaultdict(list)
    bynum = {}
    for label in (key for key in raws if key not in EXTENDED_LABELS):
        raw = raws[label]
        validate_ledger_detail_response(raw)
        body = bodies[label]
        rr = rows(raw)
        check(label + "/length", len(rr) <= body["length"])
        for field, key in (
            ("sellerIds", "sellerId"),
            ("asins", "asin"),
            ("mskus", "msku"),
            ("fnskus", "fnsku"),
            ("locations", "location"),
            ("eventTypes", "eventType"),
        ):
            check(
                label + "/" + field,
                not body.get(field) or all(row[key] in body[field] for row in rr),
            )
        check(
            label + "/date",
            all(body["startDate"] <= row["date"][:10] <= body["endDate"] for row in rr),
        )
        if body.get("referenceId") not in (None, ""):
            check(
                label + "/reference",
                all(str(body["referenceId"]) in row["referenceId"] for row in rr),
            )
        if body.get("disposition") in ("01", "02"):
            check(
                label + "/disposition",
                all(row["disposition"] == body["disposition"] for row in rr),
            )
        number = int(label[:4])
        bynum[number] = (raw, body)
        if number >= 21:
            group = label.split("-", 1)[1].rsplit("-p", 1)[0].removesuffix("-tail")
            groups[group].append((raw, body))
        elif number >= 7:
            check(
                label + "/complete",
                body["offset"] == 0 and len(rr) == raw["data"]["total"],
            )
    sets = {}
    for name, parts in groups.items():
        parts.sort(key=lambda pair: pair[1]["offset"])
        complete, totals = [], set()
        base_query = {k: v for k, v in parts[0][1].items() if k != "offset"}
        for raw, body in parts:
            check(
                name + "/query/" + str(body["offset"]),
                same_data(base_query, {k: v for k, v in body.items() if k != "offset"}),
            )
            check(
                name + "/offset/" + str(body["offset"]), body["offset"] == len(complete)
            )
            complete.extend(rows(raw))
            totals.add(raw["data"]["total"])
        check(name + "/complete", totals == {len(complete)})
        check(
            name + "/unique",
            len({(r["uniqueMd5"], r["uniqueMd5Idx"]) for r in complete})
            == len(complete),
        )
        sets[name] = complete
    base = sets["mapping-baseline"]
    check("full-baseline-repeat", _mult(base) == _mult(sets["mapping-baseline-repeat"]))
    # Full data, including wrapper metadata, must be stable for each repeated page.
    for first, again in ((21, 49), (22, 50), (51, 56)):
        check(
            "full-data-repeat-" + str(first),
            same_data(bynum[first][0]["data"], bynum[again][0]["data"]),
        )
    for code, name in zip(
        ("01", "02", "03", "04", "05", "06"),
        (
            "Shipments",
            "CustomerReturns",
            "WhseTransfers",
            "Receipts",
            "VendorReturns",
            "Adjustments",
        ), strict=True,
    ):
        left, right = sets["event-" + code + "-name"], sets["event-" + code + "-code"]
        check(
            "event-" + code,
            bool(left)
            and len(left) < len(base)
            and _mult(left)
            == _mult(right)
            == _mult([r for r in base if r["eventType"] == code])
            and all(r["eventTypeDesc"] == name for r in left),
        )
    for code in ("01", "02", "03"):
        left, right = (
            sets["disposition-" + code + "-name"],
            sets["disposition-" + code + "-code"],
        )
        expected = (
            base if code == "03" else [r for r in base if r["disposition"] == code]
        )
        check(
            "disposition-" + code,
            bool(left) and _mult(left) == _mult(right) == _mult(expected),
        )
    a, b = _mult(sets["disposition-01-name"]), _mult(sets["disposition-02-name"])
    check("disposition-disjoint-union", not a & b and a + b == _mult(base))
    check(
        "all-not-row-status",
        all(r["disposition"] != "03" and r["dispositionDesc"] != "ALL" for r in base),
    )
    check(
        "unsellable-is-group",
        all(r["dispositionDesc"] != "UNSELLABLE" for r in sets["disposition-02-name"]),
    )
    check(
        "event-union",
        _mult(sets["events-combined"])
        == _mult(sets["event-01-name"]) + _mult(sets["event-02-name"]),
    )
    check(
        "whitespace-code-control",
        _mult(sets["whitespace-code-01"])
        == _mult([r for r in sets["whitespace-baseline"] if r["disposition"] == "01"]),
    )
    for numbers in ((7, 8, 9, 10), (12, 13, 14), (16, 17), (19, 20)):
        check(
            "reference-equivalence-" + str(numbers[0]),
            all(
                _mult(rows(bynum[n][0])) == _mult(rows(bynum[numbers[0]][0]))
                for n in numbers
            ),
        )
    for whole, fragment in ((7, 8), (12, 14)):
        token = bynum[fragment][1]["referenceId"]
        complete_token = bynum[whole][1]["referenceId"]
        check(
            "reference-middle-" + str(whole),
            token != complete_token
            and token in complete_token
            and bool(rows(bynum[fragment][0]))
            and all(
                r["referenceId"] == complete_token for r in rows(bynum[fragment][0])
            ),
        )
    check(
        "reference-leading-zero",
        bynum[18][1]["referenceId"] == "0" + bynum[12][1]["referenceId"]
        and not rows(bynum[18][0])
        and bool(rows(bynum[12][0])),
    )
    check("reference-wrong-event", not rows(bynum[11][0]) and bool(rows(bynum[7][0])))
    check(
        "reference-empty-not-empty-only",
        "referenceId" not in bynum[19][1]
        and bynum[20][1]["referenceId"] == ""
        and any(r["referenceId"] for r in rows(bynum[20][0])),
    )
    additional_coverage = additional_collection_evidence(raws, bodies, check)
    return checks, {
        **additional_coverage,
        "successful_responses": len(raws),
        "empty_responses": sum(not rows(r) for r in raws.values()),
        "row_appearances": sum(len(rows(r)) for r in raws.values()),
        "complete_mapping_queries": len(groups),
        "complete_mapping_baseline_rows": len(base),
        "historical_integer_reference_responses": 2,
        "initial_event_pages_are_partial": True,
    }
