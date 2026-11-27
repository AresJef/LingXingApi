"""Public request and response relationships for already captured receipts."""

from __future__ import annotations
from support.json_types import JSONObject
from collections.abc import Mapping
from typing import NoReturn
from edit_supplier_contract import verify_edit_supplier_response
from lingxingapi.purchase.param import EditSupplier
from response_contract import ContractError


def fail(message: str) -> NoReturn:
    raise ContractError("difference", [message])


def scenario_for(label: str, raw: JSONObject) -> str:
    return "EditSupplier/" + label


def validate_receipts(
    raws: Mapping[str, JSONObject], wires: Mapping[str, JSONObject]
) -> None:
    suppliers: dict[str, int] = {}
    for label, raw in raws.items():
        parsed = verify_edit_supplier_response(raw, scenario=scenario_for(label, raw))
        wire = wires[label]
        if EditSupplier.model_validate(wire).model_dump_params() != wire:
            fail("参数模型无法精确回放冻结请求")
        name = wire["supplier_name"]
        if label.startswith("create-"):
            if "sys_supplier_id" in wire or parsed is None or name in suppliers:
                fail("创建请求/响应不符")
            suppliers[name] = parsed.data.supplier_id
        elif wire.get("sys_supplier_id") != suppliers.get(name) or (
            parsed is not None
            and parsed.data.supplier_id != wire.get("sys_supplier_id")
        ):
            fail("追加写入指向的同一目标不符")
