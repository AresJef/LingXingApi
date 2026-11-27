"""Strict wire and SDK comparison for Purchasers evidence."""
from __future__ import annotations

from copy import deepcopy
from typing import cast

from lingxingapi.purchase.schema import Purchasers
from response_contract import ContractError

FIELDS: dict[str, str] = {
    "purchaser_id": "purchasing_entity_id", "name": "purchasing_entity_name",
    "contacter": "contact_person", "contact_phone": "phone", "email": "email", "address": "address",
}
ROOT: set[str] = {"code", "message", "error_details", "request_id", "response_time", "total", "data"}


def rows(raw: dict[str, object]) -> list[dict[str, object]]:
    inner = raw.get("data")
    if type(inner) is not dict or set(inner) != {"total", "list"}:
        raise ContractError("difference", ["Purchasers: unexpected data envelope"])
    values = inner["list"]
    if values is None:
        return []
    if type(values) is not list or any(type(row) is not dict for row in values):
        raise ContractError("difference", ["Purchasers: data.list must be a list or null"])
    return cast(list[dict[str, object]], values)


def verify_purchasers(raw: dict[str, object]) -> Purchasers:
    def require(condition: bool, issue: str) -> None:
        if not condition:
            raise ContractError("difference", ["Purchasers: " + issue])

    require(type(raw) is dict and set(raw) == ROOT, "root keys")
    require(type(raw["code"]) is int and raw["code"] == 0 and raw["error_details"] == [],
            "successful envelope")
    require(type(raw["error_details"]) is list
            and all(type(raw[key]) is str and bool(raw[key]) for key in ("message", "request_id", "response_time")),
            "metadata types")
    wire_rows = rows(raw)
    inner = cast(dict[str, object], raw["data"])
    total = raw["total"]
    require(type(total) is int and type(inner["total"]) is int
            and total == inner["total"] and cast(int, total) >= len(wire_rows), "counts")
    expected: list[dict[str, object]] = []
    for row in wire_rows:
        require(set(row) == set(FIELDS), "row keys")
        require(type(row["purchaser_id"]) is int and all(
            type(row[k]) is str for k in FIELDS if k != "purchaser_id"), "row types")
        expected.append({name: row[key] for key, name in FIELDS.items()})
    parsed = Purchasers.model_validate(deepcopy(raw))
    require(parsed.model_dump() == {
        "code": 0, "message": raw["message"], "errors": [], "request_id": raw["request_id"],
        "response_time": raw["response_time"], "response_count": len(wire_rows),
        "total_count": total, "data": expected,
    }, "SDK output")
    return parsed
