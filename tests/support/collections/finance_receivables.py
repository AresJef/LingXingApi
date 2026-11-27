"""Recompute public fixture relationships without local capture or provenance."""

from __future__ import annotations
from collections import Counter
from collections.abc import Iterable, Mapping
from decimal import Decimal
from support.json_types import JSONObject
import json
import re
from finance_receivables_contract import validate_receivables_response
from response_contract import ContractError
from sample_collection import same_data


def rows(raw: JSONObject) -> list[JSONObject]:
    return raw["data"]


def collection_evidence(
    raws: Mapping[str, JSONObject],
    bodies: Mapping[str, JSONObject],
) -> tuple[dict[str, JSONObject], JSONObject]:
    for label in raws:
        raw, body = raws[label], bodies[label]
        validate_receivables_response(raw)
        if "length" in body and len(rows(raw)) > body["length"]:
            raise ContractError("difference", ["Receivables返回条数超过请求length"])
        for row in rows(raw):
            if "sids" in body and row["sid"] not in body["sids"]:
                raise ContractError("difference", ["Receivables返回店铺超出指定范围"])
            if row["settlementDate"] != body["settleMonth"]:
                raise ContractError("difference", ["Receivables返回月份与请求不符"])
            if (
                "archiveStatus" in body
                and row["archiveStatus"] != body["archiveStatus"]
            ):
                raise ContractError("difference", ["Receivables对账状态筛选不符"])
            if body.get("receivedState") in (0, 1):
                equal = Decimal(str(row["receivedAmount"])) == Decimal(
                    str(row["convertedSuccessAmount"])
                )
                if equal != bool(body["receivedState"]):
                    raise ContractError("difference", ["Receivables金额匹配筛选不符"])
            if "currencyCode" in body and row["currencyCode"] != body["currencyCode"]:
                raise ContractError("difference", ["Receivables币种回显不符"])

    def labels_for(case: str) -> list[str]:
        return sorted(
            (
                label
                for label in raws
                if re.fullmatch(
                    r"[0-9]{4}-" + re.escape(case.replace("_", "-")) + r"-p[0-9]+",
                    label,
                )
            ),
            key=lambda label: bodies[label].get("offset", 0),
        )

    def case_rows(case: str) -> list[JSONObject]:
        return [row for label in labels_for(case) for row in rows(raws[label])]

    def bag(values: Iterable[JSONObject]) -> Counter[str]:
        return Counter(
            json.dumps(row, ensure_ascii=False, sort_keys=True, allow_nan=False)
            for row in values
        )

    complete = {}
    for case in (
        "default-full",
        "default-after",
        "explicit-all-before",
        "explicit-all-after",
    ):
        labels = labels_for(case)
        if not labels:
            continue
        offset = 0
        total = raws[labels[0]]["total"]
        for label in labels:
            if (
                bodies[label].get("offset", 0) != offset
                or raws[label]["total"] != total
            ):
                raise ContractError(
                    "difference", ["Receivables完整查询偏移或total漂移"]
                )
            offset += len(rows(raws[label]))
        if offset != total:
            raise ContractError("difference", ["Receivables查询未读取到完整total"])
        complete[case] = total
    rereads = []
    for before, after in (
        ("four-before", "four-after"),
        ("receipt-before", "receipt-after"),
        ("default-full", "default-after"),
        ("explicit-all-before", "explicit-all-after"),
        ("sort-baseline", "sort-after"),
    ):
        if labels_for(before) and labels_for(after):
            if not same_data(case_rows(before), case_rows(after)):
                raise ContractError("difference", ["Receivables末尾完整data复读漂移"])
            rereads.append(before)
    mids = {}
    if labels_for("fixed-mids-1-four"):
        first, second, union, base = (
            case_rows(c)
            for c in (
                "fixed-mids-1-four",
                "fixed-mids-2-four",
                "fixed-mids-union-four",
                "four-before",
            )
        )
        if (
            not first
            or not second
            or bag(first) & bag(second)
            or bag(first + second) != bag(union)
            or not bag(union) <= bag(base)
        ):
            raise ContractError(
                "difference", ["Receivables mids正对照、多值联合或店铺范围不符"]
            )
        mids = {
            "single_a_rows": len(first),
            "single_b_rows": len(second),
            "union_rows": len(union),
            "baseline_rows": len(base),
        }
    receipt = {}
    if labels_for("receipt-before"):
        zero, one, base = (
            case_rows(c)
            for c in ("receipt-state-zero", "receipt-state-one", "receipt-before")
        )
        if not zero or not one or bag(zero) & bag(one) or bag(zero + one) != bag(base):
            raise ContractError(
                "difference", ["Receivables到账匹配正反对照未还原完整基线"]
            )
        receipt = {
            "unmatched_rows": len(zero),
            "matched_rows": len(one),
            "unmatched_positive_received": sum(
                row["receivedAmount"] > 0 for row in zero
            ),
            "matched_zero_amounts": sum(
                row["receivedAmount"] == row["convertedSuccessAmount"] == 0
                for row in one
            ),
        }
    if labels_for("page-0-length-2"):
        if not same_data(
            case_rows("page-0-length-1") + case_rows("page-1-length-1"),
            case_rows("page-0-length-2"),
        ):
            raise ContractError(
                "difference", ["Receivables相邻offset未对应连续完整记录"]
            )
    sorts = {}
    for public, wire in (
        ("opening_balance", "beginningBalanceCurrencyAmount"),
        ("income", "incomeAmount"),
        ("refund", "refundAmount"),
        ("spend", "spendAmount"),
        ("other", "other"),
    ):
        for direction in (0, 1):
            case = "sort-" + public + "-" + str(direction)
            if not labels_for(case):
                continue
            values = case_rows(case)
            numbers = [Decimal(str(row[wire])) for row in values]
            if bag(values) != bag(case_rows("sort-baseline")) or numbers != sorted(
                numbers, reverse=direction == 1
            ):
                raise ContractError("difference", ["Receivables排序或完整查询行集不符"])
            sorts[case] = {"rows": len(numbers), "distinct_values": len(set(numbers))}
    all_rows = [row for label in raws for row in rows(raws[label])]
    coverage = {
        "successful_responses": len(raws),
        "empty_responses": sum(not rows(raws[label]) for label in raws),
        "row_appearances": len(all_rows),
        "observed_nonempty_months": len({row["settlementDate"] for row in all_rows}),
        "record_field_count": 21,
        "nonempty_by_wire_field": (
            {
                key: sum(row[key] is not None and row[key] != "" for row in all_rows)
                for key in sorted(all_rows[0])
            }
            if all_rows
            else {}
        ),
        "complete_queries": complete,
        "complete_end_rereads": rereads,
        "mids_controls": mids,
        "received_state_controls": receipt,
        "sorting_controls": sorts,
        "nonempty_status1_rows": sum(row["archiveStatus"] == 1 for row in all_rows),
    }
    checks = {
        "complete_wire_and_output": {"status": "proved"},
        "query_filters_and_full_rows": {"status": "proved"},
    }
    return checks, coverage
