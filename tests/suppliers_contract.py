"""Exact Suppliers wire shape and independent public projection."""
from __future__ import annotations

import json
from copy import deepcopy
from typing import NoReturn

from lingxingapi.purchase.schema import Suppliers
from pydantic import ValidationError
from response_contract import ContractError

_ROOT: frozenset[str] = frozenset(("code", "message", "error_details", "request_id", "response_time", "total", "data"))

ROW_FIELDS: dict[str, str] = {
    "supplier_id": "supplier_id",
    "supplier_name": "supplier_name",
    "supplier_code": "supplier_code",
    "credit_code": "credit_code",
    "status": "status",
    "status_desc": "status_text",
    "is_deleted": "is_delete",
    "supplier_level": "level_text",
    "employees_level": "employees",
    "employees_desc": "employees_text",
    "contact_person": "contact_person",
    "phone": "contact_number",
    "email": "email",
    "qq": "qq",
    "fax": "fax",
    "address": "address_full",
    "website_url": "url",
    "bank": "open_bank",
    "bank_account_name": "account_name",
    "bank_account_number": "bank_card_number",
    "payment_accounts": "payment_account_group",
    "purchase_staff_ids": "purchaser",
    "purchasing_entity_id": "purchaser_id",
    "purchasing_entity_name": "purchaser_id_text",
    "payment_method": "payment_method_text",
    "prepayment_pct": "prepay_percent",
    "settlement_method": "settlement_method_text",
    "settlement_desc": "settlement_description",
    "settlement_period_key": "period_config_key",
    "settlement_period_desc": "period_config_text",
    "warehouse_id": "wid",
    "warehouse_name": "w_name",
    "receipt_warehouse_id": "receipt_wid",
    "receipt_warehouse_name": "receipt_wid_text",
    "purchase_contract": "pc_name",
    "purchase_contract_template_id": "template_id",
    "purchase_contract_template_name": "template_name",
    "note": "remark",
}

ACCOUNT_FIELDS: dict[str, str] = {
    "display_name": "name",
    "account_name": "account_name",
    "bank_name": "bank_name",
    "account_number": "account_id",
    "is_default": "is_default",
    "is_open": "is_open",
    "feature_key": "key",
    "feature_version": "version",
    "note": "remark",
}


def _matches(actual: object, expected: object) -> bool:
    if type(actual) is not type(expected):
        return False
    if isinstance(actual, dict) and isinstance(expected, dict):
        return tuple(actual) == tuple(expected) and all(
            _matches(actual[key], value) for key, value in expected.items()
        )
    if isinstance(actual, list) and isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _matches(item, value) for item, value in zip(actual, expected, strict=True)
        )
    return actual == expected


def _fail(path: str) -> NoReturn:
    raise ContractError("difference", [f"Suppliers {path}：字段结构或 SDK 输出不符"]) from None


def _project(row: object) -> dict[str, object]:
    if type(row) is not dict or set(row) != set(ROW_FIELDS.values()) | {"customer_supplier_id"}:
        _fail("$.data[*]")
    projected = {public: row[wire] for public, wire in ROW_FIELDS.items()}
    percent = row["prepay_percent"]
    try:
        if percent is None or percent == "":
            projected["prepayment_pct"] = 0.0
        elif isinstance(percent, str):
            projected["prepayment_pct"] = float(percent.strip().removesuffix("%"))
        elif isinstance(percent, (int, float)):
            projected["prepayment_pct"] = float(percent)
        else:
            _fail("$.data[*].prepay_percent")
    except ValueError:
        _fail("$.data[*].prepay_percent")
    staff = row["purchaser"]
    if staff and not isinstance(staff, str):
        _fail("$.data[*].purchaser")
    try:
        projected["purchase_staff_ids"] = [int(term) for term in staff.split(",")] if staff else []
    except ValueError:
        _fail("$.data[*].purchaser")
    accounts = row["payment_account_group"]
    required = set(ACCOUNT_FIELDS.values())
    ignored = {"md5", "creatorDto"}  # Only these non-public fields in the account object.
    if type(accounts) is not list or any(
        type(a) is not dict or not required <= set(a) <= required | ignored for a in accounts
    ):
        _fail("$.data[*].payment_account_group[*]")
    projected["payment_accounts"] = [{public: a[wire] for public, wire in ACCOUNT_FIELDS.items()} for a in accounts]
    return projected


def validate_suppliers_response(raw: object) -> Suppliers:
    if type(raw) is not dict or set(raw) != _ROOT:
        _fail("$")
    rows, total = raw["data"], raw["total"]
    if (type(raw["code"]) is not int or raw["code"] != 0 or raw["error_details"] != []
            or any(type(raw[key]) is not str for key in ("message", "request_id", "response_time"))
            or type(rows) is not list or type(total) is not int or total < len(rows)):
        _fail("$")
    expected = {"code": 0, "message": raw["message"], "errors": [], "request_id": raw["request_id"],
                "response_time": raw["response_time"], "response_count": len(rows), "total_count": total,
                "data": [_project(row) for row in rows]}
    try:
        parsed = Suppliers.model_validate(deepcopy(raw))
    except (TypeError, ValueError, ValidationError):
        _fail("$")
    if not _matches(parsed.model_dump(), expected) or not _matches(json.loads(parsed.model_dump_json()), expected):
        _fail("model_dump")
    return parsed
