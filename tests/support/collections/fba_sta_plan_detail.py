"""Recompute relationships from sanitized public fixtures only."""

from __future__ import annotations
from collections.abc import Mapping, Sequence
from support.json_types import JSONObject
from sample_collection import same_data


def rows(raw: JSONObject) -> list[JSONObject]:
    """成功详情对象计一条；诊断失败不转换为成功空对象。"""
    return (
        [raw["data"]]
        if type(raw.get("code")) is int
        and raw["code"] == 0
        and type(raw.get("data")) is dict
        else []
    )


def evaluate(
    raws: Mapping[str, JSONObject],
    bodies: Mapping[str, JSONObject],
    targets: Sequence[JSONObject],
    diagnostics: Sequence[JSONObject],
) -> tuple[dict[str, JSONObject], JSONObject]:
    """重算请求绑定、完整复读、代表结构及实际拒绝；不信任覆盖声明。"""

    def check(ok: bool) -> dict[str, object]:
        return {"status": "proved" if ok else "failed"}

    checks = {}
    for target in (*targets, {**targets[0], "label": "control-end"}):
        label = target["label"]
        actual = rows(raws[label])
        checks[label] = check(
            bool(actual)
            and actual[0].get("inboundPlanId") == bodies[label]["inboundPlanId"]
            and actual[0].get("status") == target["status"]
        )
    stable = same_data(
        raws[targets[0]["label"]].get("data"), raws["control-end"].get("data")
    )
    checks["control_stability"] = {"status": "proved" if stable else "inconclusive"}
    data = [row for target in targets for row in rows(raws[target["label"]])]
    ships = [ship for row in data for ship in row["shipmentList"]]
    items = [item for row in data for item in row["productList"]]
    coverage = {
        "states": sorted({row["status"] for row in data}),
        "position_types": sorted({row["positionType"] for row in data}),
        "empty_shipments": any(not row["shipmentList"] for row in data),
        "multiple_shipments": any(len(row["shipmentList"]) > 1 for row in data),
        "multiple_items": any(len(row["productList"]) > 1 for row in data),
        "nonempty_name": any(row["planName"] for row in data),
        "nonempty_address_line2": any(row["addressVO"]["addressLine2"] for row in data),
        "nonempty_pickup": any(ship.get("pickUpId") for ship in ships),
        "nonempty_freight": any(ship.get("freightBillNumber") for ship in ships),
        "nonempty_expiration": any(item.get("expiration") for item in items),
    }
    checks["representative_structures"] = check(
        coverage["states"] == ["ACTIVE", "SHIPPED", "VOIDED"]
        and coverage["position_types"] == ["1", "2"]
        and all(
            value
            for key, value in coverage.items()
            if key not in {"states", "position_types"}
        )
    )
    return checks, coverage
