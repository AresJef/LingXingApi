"""Recompute relationships from sanitized public fixtures only."""

from __future__ import annotations
from collections.abc import Mapping, Sequence
from support.json_types import JSONObject, JSONValue
from sample_collection import same_data

SUPPLEMENTAL_LABEL: str = "coverage-nonempty-group"


def rows(raw: JSONObject) -> list[JSONValue]:
    """仅提取成功原文的包装组；空组与业务拒绝不混为一谈。"""
    data = raw.get("data")
    return (
        data.get("packingGroupList", [])
        if type(raw.get("code")) is int and raw["code"] == 0 and type(data) is dict
        else []
    )


def evaluate(
    raws: Mapping[str, JSONObject],
    bodies: Mapping[str, JSONObject],
    targets: Sequence[JSONObject],
    diagnostics: Sequence[JSONObject],
) -> tuple[dict[str, JSONObject], JSONObject]:
    """空结果不证明计划存在或店铺归属；只核对本轮原文及完整复读。"""

    def check(ok: bool) -> dict[str, object]:
        return {"status": "proved" if ok else "failed"}

    checks = {}
    for target in (*targets, {**targets[0], "label": "control-end"}):
        label = target["label"]
        raw = raws[label]
        data = raw.get("data")
        checks[label] = check(
            type(raw.get("code")) is int
            and raw["code"] == 0
            and type(data) is dict
            and data.get("inboundPlanId") == bodies[label]["inboundPlanId"]
        )
    stable = same_data(
        raws[targets[0]["label"]].get("data"), raws["control-end"].get("data")
    )
    checks["control_stability"] = {"status": "proved" if stable else "inconclusive"}
    groups = [group for target in targets for group in rows(raws[target["label"]])]
    checks["observed_empty_scope"] = check(not groups)
    if SUPPLEMENTAL_LABEL in raws:
        supplemental = raws[SUPPLEMENTAL_LABEL]
        checks["nonempty_supplement"] = check(
            type(supplemental.get("code")) is int
            and supplemental["code"] == 0
            and supplemental.get("data", {}).get("inboundPlanId")
            == bodies[SUPPLEMENTAL_LABEL]["inboundPlanId"]
            and bool(rows(supplemental))
            and all(group.get("packingGroupItemList") for group in rows(supplemental))
        )
        groups.extend(rows(supplemental))
    items = [item for group in groups for item in group["packingGroupItemList"]]
    coverage = {
        "empty_groups": any(not rows(raws[t["label"]]) for t in targets),
        "nonempty_groups": bool(groups),
        "multiple_groups": any(len(rows(raws[t["label"]])) > 1 for t in targets),
        "multiple_items": any(
            len(group["packingGroupItemList"]) > 1 for group in groups
        ),
        "nonempty_expiration": any(item.get("expiration") for item in items),
    }
    coverage["multiple_groups"] = (
        coverage["multiple_groups"] or len(rows(raws.get(SUPPLEMENTAL_LABEL, {}))) > 1
    )
    return checks, coverage
