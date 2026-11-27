"""Strict frozen shapes for the purchase-plan lifecycle."""
from __future__ import annotations

from copy import deepcopy
from pydantic import BaseModel

from lingxingapi.base.schema import ResponseResult
from lingxingapi.purchase import schema
from response_contract import ContractError
from support.json_types import JSONObject

MODELS: dict[str, type[BaseModel]] = {
    "purchase.PurchasePlans": schema.PurchasePlans,
    "purchase.CreatePurchasePlan": schema.CreatePurchasePlanResult,
    "purchase.EditPurchasePlanNotes": ResponseResult,
    "purchase.CancelPurchasePlans": ResponseResult,
}
ROOT: frozenset[str] = frozenset("code data error_details message request_id response_time total".split())
ROW: frozenset[str] = frozenset("""
plan_sn product_name sku fnsku pic_url supplier_id status is_urgent sid expect_arrive_time
remark item_purchase_remark quantity_plan product_id group_id cg_uid cg_box_pcs is_combo is_aux
spu spu_name attribute creator_uid wid warehouse_name purchaser_id gmt_modified purchase_mark
status_text supplier_name cg_opt_username creator_real_name perm_username audit_uids update_time
file plan_remark ppg_sn create_time msku seller_name marketplace purchaser_name purchase_mark_text
is_related_process_plan custom_fields list
""".split())


def require(result: bool, issue: str) -> None:
    if not result:
        raise ContractError("difference", ["Purchase plans: " + issue])


def verify(endpoint: str, raw: JSONObject, code: int) -> BaseModel | None:
    name = endpoint.removeprefix("purchase.")
    keys = ROOT - {"total"} if name == "EditPurchasePlanNotes" and code == 0 else ROOT
    require(type(raw) is dict and raw.keys() == keys, "response envelope")
    require(type(raw["code"]) is int and raw["code"] == code, "business code")
    require(all(type(raw[k]) is str and bool(raw[k]) for k in ("message", "request_id", "response_time")), "metadata")
    if "total" in raw:
        require(type(raw["total"]) is int and raw["total"] >= 0, "total")
    data = raw["data"]
    errors = raw["error_details"]
    if code == 500:
        require(name == "CreatePurchasePlan" and type(data) is list and data == []
                and type(errors) is str and "店铺sid为空时，无法自动填充FNSKU" in errors, "create rejection")
        return None
    if code == 400:
        require(name == "EditPurchasePlanNotes" and data is None and errors == ["[value不能为空]"], "empty note rejection")
        return None
    require(code == 0 and type(errors) is list, "success metadata")
    if name == "PurchasePlans":
        require(type(data) is list and raw["total"] >= len(data), "read list")
        for row in data:
            require(type(row) is dict and row.keys() == ROW, "read row shape")
            require(row["list"] == [{"custom_fields": []}] and row["custom_fields"] == []
                    and row["perm_username"] == [] and row["gmt_modified"] == row["update_time"]
                    and row["item_purchase_remark"] == "", "observed nested and unmapped fields")
    elif name == "CreatePurchasePlan":
        require(type(data) is dict and data.keys() == {"ppg_sn", "plan_sn"} and type(data["plan_sn"]) is list
                and bool(data["plan_sn"]) and all(type(x) is str and bool(x) for x in data["plan_sn"]), "create result")
    else:
        require(data is None, "write receipt unexpectedly includes business data")
    result = MODELS[endpoint].model_validate(deepcopy(raw))
    dumped = result.model_dump()
    require(dumped["response_time"] == raw["response_time"] and dumped["errors"] == errors, "SDK metadata")
    if name == "PurchasePlans":
        require(dumped["response_count"] == len(data) and dumped["total_count"] == raw["total"], "SDK counts")
        for row, item in zip(data, dumped["data"], strict=True):
            require(item["responsible_staff_names"] == {} and item["responsible_staff_ids"] == [], "SDK staff compatibility")
            for key, field in schema.PurchasePlan.model_fields.items():
                if key in {"responsible_staff_names", "responsible_staff_ids"}:
                    continue
                wire = field.validation_alias or key
                require(item[key] == row[wire] and type(item[key]) is type(row[wire]), "SDK output: " + key)
    return result


EXPECTED_CODES: dict[str, int] = {"single-c02-batch": 500, "single-r05-clear": 400}
