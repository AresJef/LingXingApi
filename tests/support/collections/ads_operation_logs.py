"""Recompute the public operation log account, filter and pagination checks."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
import json

from sample_collection import same_data
from support.json_types import JSONObject, JSONValue


def canonical(value: JSONValue) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, allow_nan=False)


def successful(raw: object) -> bool:
    return (
        type(raw) is dict
        and type(raw.get("code")) is int
        and raw["code"] == 0
        and type(raw.get("data")) is list
        and all(type(row) is dict for row in raw["data"])
        and type(raw.get("total")) is int
        and raw["total"] >= 0
    )


def rows(raw: JSONObject) -> list[JSONObject]:
    value = raw.get("data")
    return (
        [row for row in value if isinstance(row, dict)]
        if isinstance(value, list)
        else []
    )


def evaluate(
    raws: Mapping[str, JSONObject],
    bodies: Mapping[str, JSONObject],
    accounts: Sequence[JSONObject],
) -> dict[str, JSONObject]:
    """重算完整行关系；失败保留failed，空类别只记录真实覆盖边界。"""
    plan = tuple(bodies.items())
    checks = {}

    def check(name: str, ok: bool, **evidence: JSONValue) -> None:
        checks[name] = {"status": "proved" if ok else "failed", **evidence}

    good = set(raws) == {label for label, _ in plan} and all(
        successful(raw) for raw in raws.values()
    )
    check("business_responses", good)
    identity = good and bool(rows(raws["account-A"])) and bool(rows(raws["account-B"]))
    filters = lengths = good
    profiles = {account["sid"]: account["profile_id"] for account in accounts}
    for label, args in plan:
        raw = raws.get(label, {})
        data = rows(raw)
        if any(type(item) is not dict for item in data):
            identity = filters = False
            continue
        identity &= all(row.get("profile_id") == profiles[args["sid"]] for row in data)
        filters &= all(
            row.get("sponsored_type") == args["sponsored_type"]
            and row.get("operate_type") == args["operate_type"]
            and type(row.get("operate_time")) is str
            and args["start_date"] <= row["operate_time"][:10] <= args["end_date"]
            for row in data
        )
        if successful(raw):
            lengths &= len(data) == min(
                args.get("length", 15), max(0, raw["total"] - args.get("offset", 0))
            )
    check("account_identity", bool(identity))
    check("filters", bool(filters))
    check("response_lengths", bool(lengths))
    monotonic = good and (
        raws["date-start"]["total"] <= raws["account-A"]["total"]
        and raws["date-same-day"]["total"]
        <= raws["date-end"]["total"]
        <= raws["account-A"]["total"]
        and raws["combined-amazon-day"]["total"] <= raws["date-same-day"]["total"]
        and all(
            raws[label]["total"] <= raws["account-A"]["total"]
            for label in ("source-erp", "source-amazon")
        )
    )
    check("filter_totals", bool(monotonic))
    reference, end = rows(raws.get("account-A", {})), rows(
        raws.get("reference-end", {})
    )
    stable = (
        good
        and same_data(reference, end)
        and raws["account-A"]["total"] == raws["reference-end"]["total"]
    )
    check("baseline_stability", bool(stable), complete_data_equal=bool(stable))
    first, second = rows(raws.get("offset-first", {})), rows(
        raws.get("offset-second", {})
    )
    sufficient = len(reference) == 4 and len(first) == len(second) == 2
    left, right = Counter(map(canonical, first + second)), Counter(
        map(canonical, reference)
    )
    equal = sufficient and same_data(first + second, reference)
    check(
        "offset_concat",
        equal,
        sample_sufficient=sufficient,
        complete_data_equal=equal,
        complete_multiset_equal=sufficient and left == right,
        missing_occurrences=sum((right - left).values()),
        excess_occurrences=sum((left - right).values()),
        cross_page_overlap_occurrences=sum(
            (Counter(map(canonical, first)) & Counter(map(canonical, second))).values()
        ),
    )
    default = rows(raws.get("default-pagination", {}))[:4]
    enough = len(reference) == len(default) == 4
    default_counts = Counter(map(canonical, default))
    check(
        "default_prefix",
        enough and same_data(default, reference),
        sample_sufficient=enough,
        complete_data_equal=enough and same_data(default, reference),
        complete_multiset_equal=enough and default_counts == right,
        missing_occurrences=sum((right - default_counts).values()),
        excess_occurrences=sum((default_counts - right).values()),
    )
    amazon = rows(raws.get("source-amazon", {}))
    source_equal = (
        good
        and raws["source-erp"]["total"] == 0
        and raws["source-amazon"]["total"] == raws["account-A"]["total"]
        and bool(reference)
        and Counter(map(canonical, amazon)) == right
    )
    check(
        "amazon_reference_multiset",
        source_equal,
        complete_multiset_equal=source_equal,
        complete_data_equal=source_equal and same_data(amazon, reference),
    )
    return checks
