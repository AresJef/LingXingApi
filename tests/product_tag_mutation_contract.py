"""Strict observed response and ordered wire shapes for the two tag mutations."""
from __future__ import annotations

import json
from typing import NamedTuple

from lingxingapi.base.schema import ResponseResult
from response_contract import ContractError

SET: str = "product.SetProductTag"
UNSET: str = "product.UnsetProductTag"
SKUS: tuple[str, ...] = ("SDK-DEMO-SKU-1", "SDK-DEMO-SKU-2", "SDK-DEMO-SKU-3")
TAGS: dict[str, str] = {key: "示例标签" + key for key in "ABC"}
type State = tuple[str, str, str]


class Case(NamedTuple):
    mode: int
    pairs: tuple[tuple[int, str], ...]
    before: State
    after: State
    source: str = "matrix"


CASES: dict[str, dict[str, Case]] = {
    SET: {
        "set-1x1": Case(1, ((0,"A"),), ("","","C"), ("A","","C")),
        "set-1x2": Case(1, ((0,"AB"),), ("","","C"), ("AB","","C")),
        "set-2x1": Case(1, ((0,"A"),(1,"A")), ("","",""), ("A","A","")),
        "set-mixed": Case(1, ((0,"AB"),(1,"BC"),(2,"C")), ("","",""), ("AB","BC","C")),
        "set-3x3": Case(1, ((0,"ABC"),(1,"ABC"),(2,"ABC")), ("","",""), ("ABC","ABC","ABC")),
        "set-type2-p1": Case(2, ((0,"BC"),), ("AB","",""), ("BC","",""), "overwrite"),
    },
    UNSET: {
        "unset-1x1": Case(1, ((0,"A"),), ("AB","A",""), ("B","A","")),
        "unset-1x2": Case(1, ((0,"AC"),), ("ABC","B",""), ("B","B","")),
        "unset-2x1": Case(1, ((0,"A"),(1,"A")), ("AB","AC","A"), ("B","C","A")),
        "unset-mixed": Case(1, ((0,"AB"),(1,"BC"),(2,"C")), ("ABC","ABC","ABC"), ("C","A","AB")),
        "unset-3x3": Case(1, ((0,"ABC"),(1,"ABC"),(2,"ABC")), ("ABC","ABC","ABC"), ("","","")),
        "unset-type2-single": Case(2, ((0,""),), ("A","","C"), ("","","C")),
        "unset-type2-two": Case(2, ((0,""),(1,"")), ("AB","BC","C"), ("","","C")),
    },
}
_ROOT: frozenset[str] = frozenset(("code", "message", "request_id", "response_time", "data"))


def scenario_name(endpoint: str, label: str) -> str:
    return endpoint.split(".")[1] + "[" + label + "]"


def validate_product_tag_response(raw: object, *, endpoint: str, scenario: str) -> ResponseResult:
    if endpoint not in CASES or scenario not in {scenario_name(endpoint, label) for label in CASES[endpoint]}:
        raise ContractError("input_error", ["产品标签修改必须指定已登记的专用场景"])
    if (type(raw) is not dict or set(raw) != _ROOT or type(raw["code"]) is not int or raw["code"] != 0
            or raw["data"] is not None or raw["message"] != "success"
            or any(type(raw[k]) is not str or not raw[k] for k in ("request_id","response_time"))):
        raise ContractError("difference", ["产品标签修改的成功业务码、根字段或原始 null 不符"])
    result = ResponseResult.model_validate(raw)
    expected = {"code": 0, "message": "success", "errors": [], "request_id": raw["request_id"],
                "response_time": raw["response_time"], "data": None}
    for output in (result.model_dump(warnings="error"), json.loads(result.model_dump_json(warnings="error"))):
        if output != expected or tuple(output) != tuple(expected) or type(output["code"]) is not int:
            raise ContractError("difference", ["产品标签修改的 SDK 公开返回或序列化不符"])
    return result
