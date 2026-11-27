"""Recompute relationships from sanitized public fixtures only."""

from __future__ import annotations
from collections.abc import Mapping
from support.json_types import JSONObject, JSONValue
from sample_collection import same_data
from response_contract import ContractError
from lingxingapi.fba.param import StaPlans
import math
import re

EMPTY_LABELS: set[str] = {
    "page-beyond",
    "shipment-id-partial",
    "combined-conflicting-sid",
    "updated-local-day",
    "plan-name-none",
}


def rows(raw: JSONObject) -> list[JSONValue]:
    """只提取成功原文中的records，未展平或补默认值。"""
    data = raw.get("data")
    return (
        data.get("records", [])
        if type(raw.get("code")) is int
        and raw["code"] == 0
        and type(data) is dict
        and type(data.get("records")) is list
        else []
    )


def page_matches(raw: JSONObject, body: JSONObject) -> bool:
    """绑定请求、分页元数据及每条筛选结果；业务字段另走完整契约。"""
    try:
        data, actual = raw["data"], rows(raw)
        total, size, current = data["total"], body["length"], body["page"]
        if not (
            type(raw["code"]) is int
            and raw["code"] == 0
            and type(data["records"]) is list
            and type(total) is int
            and total >= 0
            and type(size) is int
            and size > 0
            and type(current) is int
            and current > 0
        ):
            return False
        if not all(
            type(data[k]) is int and data[k] == v
            for k, v in (
                ("size", size),
                ("current", current),
                ("pages", math.ceil(total / size)),
            )
        ):
            return False
        if len(actual) != min(size, max(0, total - (current - 1) * size)):
            return False
        if "sids" in body and not all(r["sid"] in body["sids"] for r in actual):
            return False
        if "statusList" in body and not all(
            r["status"] in body["statusList"] for r in actual
        ):
            return False
        if "shipmentIdList" in body and not all(
            any(
                v in body["shipmentIdList"]
                for s in r["shipmentList"]
                for v in (s["shipmentId"], s["shipmentConfirmationId"])
            )
            for r in actual
        ):
            return False
        if "planName" in body and not all(
            body["planName"] in r["planName"] for r in actual
        ):
            return False
        key = "planCreateTime" if body["dateType"] == 1 else "planUpdateTime"
        return all(
            type(r[key]) is str and body["dateBegin"] <= r[key][:10] <= body["dateEnd"]
            for r in actual
        )
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return False


def evaluate(
    raws: Mapping[str, JSONObject], bodies: Mapping[str, JSONObject]
) -> JSONObject:
    """独立重算完整分页、筛选和日期关系，不信任清单中的成功文字。"""

    def check(ok: bool, **details: JSONValue) -> JSONObject:
        return {"status": "proved" if ok else "failed", **details}

    ref, end = rows(raws["reference-direct"]), rows(raws["reference-end"])
    stable = (
        same_data(ref, end)
        and raws["reference-direct"]["data"]["total"]
        == raws["reference-end"]["data"]["total"]
    )
    checks = {
        "reference_stability": {"status": "proved" if stable else "inconclusive"},
        "page_concat": check(
            len(ref) == 4
            and len(rows(raws["page-first"])) == len(rows(raws["page-second"])) == 2
            and same_data(ref, rows(raws["page-first"]) + rows(raws["page-second"]))
        ),
    }
    if not stable:
        checks["page_concat"]["status"] = "inconclusive"
    for label in (sample for sample in bodies if not sample.startswith("coverage-")):
        raw, body, actual = raws[label], bodies[label], rows(raws[label])
        ok = page_matches(raw, body)
        if label in EMPTY_LABELS:
            ok &= not actual
        elif label not in {
            "status-active",
            "status-voided",
            "status-shipped",
            "status-errored",
        }:
            ok &= bool(actual)
        known = {r["inboundPlanId"]: r for r in ref}
        if label != "updated-reference":
            ok &= all(
                r["inboundPlanId"] not in known
                or same_data(r, known[r["inboundPlanId"]])
                for r in actual
            )
        checks[label] = check(ok, rows=len(actual), nonempty_observed=bool(actual))
        if ok and not actual:
            checks[label]["status"] = "observed"
    total = raws["reference-direct"]["data"]["total"]
    checks["last_page_count"] = check(
        len(rows(raws["page-last"])) == (total % 4 or 4)
        and all(
            raws[label]["data"]["total"] == total
            for label in ("page-first", "page-second", "reference-end", "page-last")
        )
    )
    checks["shipment_identifier_equivalence"] = check(
        same_data(rows(raws["shipment-id"]), rows(raws["shipment-confirmation-id"]))
    )
    checks["sid_union"] = check(
        raws["sids-AB"]["data"]["total"]
        == raws["sid-A"]["data"]["total"] + raws["sid-B"]["data"]["total"]
    )
    checks["status_union"] = check(
        raws["status-active-shipped"]["data"]["total"]
        == raws["status-active"]["data"]["total"]
        + raws["status-shipped"]["data"]["total"]
    )
    checks["status_partition"] = check(
        sum(
            raws["status-" + s]["data"]["total"]
            for s in ("active", "voided", "shipped", "errored")
        )
        == total
    )
    return checks


def supplemental_checks(manifest: JSONObject, raws: Mapping[str, JSONObject]) -> None:
    """固定小型补充页证明真实非空及名称关系，不信任覆盖标记。"""
    entries = {r["label"]: r for r in manifest["samples"]}
    for label in (name for name in raws if name.startswith("coverage-")):
        body = entries[label]["request"]
        try:
            normalized = StaPlans.model_validate_params(body)
        except ValueError:
            raise ContractError(
                "input_error", ["StaPlans补充请求不是当前合法参数"]
            ) from None
        if not same_data(body, normalized) or not page_matches(raws[label], body):
            raise ContractError("difference", ["StaPlans补充请求与分页或筛选结果不符"])
    name_labels = [
        "coverage-name-" + suffix
        for suffix in ("baseline", "full", "partial", "negative")
    ]
    baseline, full, partial, negative = (rows(raws[label]) for label in name_labels)
    if (
        not baseline
        or not same_data(baseline, full)
        or not same_data(full, partial)
        or negative
    ):
        raise ContractError("difference", ["StaPlans非空名称的完整记录对照失败"])
    full_query = entries["coverage-name-full"]["request"].get("planName")
    part_query = entries["coverage-name-partial"]["request"].get("planName")
    negative_query = entries[name_labels[3]]["request"].get("planName")
    if not (
        type(full_query) is str
        and type(part_query) is str
        and 0 < len(part_query) < len(full_query)
        and part_query in full_query
        and all(full_query == r["planName"] for r in full)
        and "planName" not in entries[name_labels[0]]["request"]
        and bool(negative_query)
        and all(negative_query not in r["planName"] for r in baseline)
        and all(
            same_data(
                {k: v for k, v in entries[label]["request"].items() if k != "planName"},
                entries[name_labels[0]]["request"],
            )
            for label in name_labels[1:]
        )
    ):
        raise ContractError("difference", ["StaPlans名称筛选不是真实全名/真子串关系"])
    for suffix in ("a", "b"):
        shipments = [
            s
            for r in rows(raws["coverage-nonempty-pickup-" + suffix])
            for s in r["shipmentList"]
        ]
        items = [
            s
            for r in rows(raws["coverage-nonempty-expiration-" + suffix])
            for s in r["inboundPlanItemList"]
        ]
        if not any(
            type(s.get("pickUpId")) is str
            and s["pickUpId"]
            and type(s.get("freightBillNumber")) is str
            and s["freightBillNumber"]
            for s in shipments
        ):
            raise ContractError(
                "coverage", ["StaPlans固定取件/运单补充证据缺少真实非空值"]
            )
        if not any(
            type(s.get("expiration")) is str
            and re.fullmatch(r"\d{4}-\d\d-\d\d", s["expiration"])
            for s in items
        ):
            raise ContractError(
                "coverage", ["StaPlans固定有效期补充证据缺少日期字符串"]
            )
