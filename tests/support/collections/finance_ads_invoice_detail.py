"""Recompute public fixture relationships without local capture or provenance."""

from __future__ import annotations
from collections.abc import Mapping
from support.json_types import JSONObject
from typing import NoReturn
from finance_ads_invoice_detail_contract import validate_ads_invoice_detail_response
from response_contract import ContractError
from sample_collection import same_data

DETAIL_DEPENDENCIES: dict[str, str] = {
    "invoice-prefix": "prefix",
    "invoice-suffix": "suffix",
    "invoice-case-swap": "case",
    "invoice-internal-space": "space",
}

EMPTY_LABELS: tuple[str, ...] = (
    "sid-zero",
    "mismatched-shop-a-invoice",
    "mismatched-shop-b-invoice",
    "invoice-prefix",
    "invoice-suffix",
    "invoice-case-swap",
    "invoice-internal-space",
    "invoice-no-match",
)

REPEAT_LABELS: tuple[str, ...] = (
    "repeat-baseline",
    "sid-string-and-trimmed-invoice",
    "sid-integral-float",
    "repeat-final",
)


def fail(message: str, status: str = "difference") -> NoReturn:
    raise ContractError(status, [message])


def rows(raw: JSONObject) -> list[JSONObject]:
    row = raw["data"]
    return (
        []
        if type(row) is dict and row and all(value is None for value in row.values())
        else [row]
    )


def _derived(value: str, operation: str) -> str:
    if operation == "prefix":
        return value[:10]
    if operation == "suffix":
        return value[-10:]
    if operation == "case":
        return value.swapcase()
    if operation == "space":
        return value[:3] + " " + value[3:]
    fail("未登记发票编号对照")


def _query_relations(bodies: Mapping[str, JSONObject]) -> None:
    if "sample-01" not in bodies:
        return
    base = bodies["sample-01"]
    for label, operation in DETAIL_DEPENDENCIES.items():
        if label in bodies and not same_data(
            bodies[label],
            {"sid": base["sid"], "invoice_id": _derived(base["invoice_id"], operation)},
        ):
            fail("发票编号对照关系改变", "difference")
    if "sid-zero" in bodies and not same_data(
        bodies["sid-zero"], {"sid": 0, "invoice_id": base["invoice_id"]}
    ):
        fail("零店铺对照改变", "difference")
    if "sample-02" in bodies:
        other = bodies["sample-02"]
        for label, expected in (
            (
                "mismatched-shop-a-invoice",
                {"sid": other["sid"], "invoice_id": base["invoice_id"]},
            ),
            (
                "mismatched-shop-b-invoice",
                {"sid": base["sid"], "invoice_id": other["invoice_id"]},
            ),
        ):
            if label in bodies and not same_data(bodies[label], expected):
                fail("双向交叉店铺对照改变", "difference")
    for label in REPEAT_LABELS:
        if label in bodies and not same_data(bodies[label], base):
            fail("归一化或首尾复读请求改变", "difference")


def collection_evidence(
    raws: Mapping[str, JSONObject],
    bodies: Mapping[str, JSONObject],
) -> tuple[dict[str, JSONObject], JSONObject]:
    """Check every detail and complete rereads; historical failures remain historical facts."""
    checks = {}
    for label, raw in raws.items():
        validate_ads_invoice_detail_response(raw)
        if bool(rows(raw)) != (label not in EMPTY_LABELS):
            fail("正常详情与精确九键空对照分类改变", "difference")
        if rows(raw) and raw["data"]["invoice_id"] != bodies[label]["invoice_id"]:
            fail("请求与详情发票编号不符", "difference")
        checks[label + "/full-detail"] = {"status": "proved"}
    _query_relations(bodies)
    for label in REPEAT_LABELS:
        if not same_data(raws[label]["data"], raws["sample-01"]["data"]):
            fail("完整详情复读不符", "difference")
        checks[label + "/full-reread"] = {"status": "proved"}
    records = [raw["data"] for raw in raws.values() if rows(raw)]
    coverage = {
        "successful_responses": len(raws),
        "nonempty_responses": len(records),
        "empty_responses": len(raws) - len(records),
        "row_appearances": len(records),
        "distinct_invoice_keys": len(
            {
                (bodies[label]["sid"], bodies[label]["invoice_id"])
                for label, raw in raws.items()
                if rows(raw)
            }
        ),
        "distinct_shops": len(
            {bodies[label]["sid"] for label, raw in raws.items() if rows(raw)}
        ),
        "record_field_count": 9,
        "historical_sdk_failures": 21,
        "nonempty_by_wire_field": {
            key: sum(row[key] is not None and row[key] != "" for row in records)
            for key in sorted(records[0])
        },
        "null_by_wire_field": {
            key: sum(row[key] is None for row in records) for key in sorted(records[0])
        },
    }
    return checks, coverage
