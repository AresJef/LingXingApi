"""Public request and response relationships for already captured receipts."""

from __future__ import annotations
from support.json_types import JSONObject
from collections.abc import Mapping
from typing import NoReturn, cast
from edit_product_brands_contract import validate_edit_product_brands_response
from lingxingapi.product.param import EditProductBrands as EditProductBrandsParameters
from response_contract import ContractError

LABELS: tuple[str, ...] = (
    "create-single",
    "create-batch",
    "reject-title-length",
    "rename",
    "change-code",
    "omit-code",
    "restore",
)


SCENARIOS: dict[str, str | None] = {
    "create-single": "EditProductBrands[create-single]",
    "create-batch": "EditProductBrands[create-batch]",
    "reject-title-length": "EditProductBrands[reject-title-length]",
    "rename": "EditProductBrands[rename]",
    "change-code": "EditProductBrands[change-code]",
    "omit-code": "EditProductBrands[omit-code]",
    "restore": "EditProductBrands[restore]",
}


FAIL_LABEL: str = "reject-title-length"


def fail(reason: str) -> NoReturn:
    raise ContractError("difference", ["EditProductBrands：" + reason]) from None


def rows(raw: JSONObject) -> list[JSONObject]:
    data = raw.get("data")
    if type(data) is not list or any(type(row) is not dict for row in data):
        fail("响应列表元素不是对象")
    return cast(list[JSONObject], data)


def scenario_for(label: str, raw: JSONObject) -> str:
    return SCENARIOS[label]


def _wire(request: JSONObject, label: str) -> list[JSONObject]:
    if set(request) != {"data"}:
        fail("写请求外层不符：" + label)
    wire = rows(request)
    if len(wire) != (2 if label in {"create-batch", "restore"} else 1):
        fail("写请求条目数不符：" + label)
    positional: list[str | JSONObject] = []
    for index, row in enumerate(wire):
        title_only = label == "create-batch" and index == 1
        create = label.startswith("create-")
        expected = {"title"} | (
            set() if title_only or label == "omit-code" else {"brand_code"}
        )
        if not create:
            expected.add("id")
        if (
            set(row) != expected
            or type(row.get("title")) is not str
            or not row["title"]
            or ("brand_code" in row and type(row["brand_code"]) is not str)
            or ("id" in row and (type(row["id"]) is not int or row["id"] <= 0))
        ):
            fail("写请求条目结构不符：" + label)
        if title_only:
            positional.append(row["title"])
        else:
            args: JSONObject = {"brand_name": row["title"]}
            if "id" in row:
                args["brand_id"] = row["id"]
            if "brand_code" in row:
                args["brand_code"] = row["brand_code"]
            positional.append(args)
    try:
        actual = EditProductBrandsParameters.model_validate(
            {"brands": tuple(positional)}
        ).model_dump_params()
    except (TypeError, ValueError):
        fail("SDK 不能重放精确写请求：" + label)
    if actual != request:
        fail("SDK 生成的请求与冻结内容不符：" + label)
    return wire


def _view(raw: JSONObject, *, reading: bool = False) -> dict[int, tuple[str, str]]:
    result: dict[int, tuple[str, str]] = {}
    for row in rows(raw):
        i = int(cast(str | int, row["bid" if reading else "id"]))
        if i in result:
            fail("品牌 ID 重复")
        result[i] = (cast(str, row["title"]), cast(str, row["brand_code"]))
    return result


def validate_receipts(
    raws: Mapping[str, JSONObject], requests: Mapping[str, JSONObject]
) -> None:
    states: dict[str, dict[int, tuple[str, str]]] = {}
    for label in LABELS:
        raw = raws[label]
        validate_edit_product_brands_response(raw, scenario=scenario_for(label, raw))
        wire = _wire(requests[label], label)
        if label == FAIL_LABEL:
            if len(wire[0]["title"]) != 36:
                fail("拒绝场景名称长度不符")
            continue
        output = rows(raw)
        if len(output) != len(wire):
            fail("请求与返回数量不符：" + label)
        for entry, returned in zip(wire, output, strict=True):
            create = label.startswith("create-")
            if (
                type(returned.get("id")) is not (str if create else int)
                or not create
                and returned["id"] != entry["id"]
                or returned.get("title") != entry["title"]
                or returned.get("brand_code") != entry.get("brand_code", "")
            ):
                fail("逐项写请求与响应不符：" + label)
        states[label] = _view(raw)
    original = states["create-single"] | states["create-batch"]
    (a,) = states["create-single"]
    rename = states["rename"]
    change = states["change-code"]
    omit = states["omit-code"]
    if len(original) != 3 or len({title for title, code in original.values()}) != 3:
        fail("独立创建记录不符")
    if (
        set(rename) != {a}
        or rename[a][0] == original[a][0]
        or rename[a][1] != original[a][1]
        or len(change) != 1
        or len(omit) != 1
    ):
        fail("名称修改不符")
    (b,) = change
    if (
        b not in states["create-batch"]
        or change[b][0] != original[b][0]
        or not change[b][1]
        or change[b][1] == original[b][1]
        or set(omit) != {b}
        or omit[b][0] == original[b][0]
        or omit[b][1] != ""
        or states["restore"] != {a: original[a], b: original[b]}
    ):
        fail("编码修改、省略或恢复关系不符")
    rejection = rows(requests[FAIL_LABEL])[0]
    if rejection["id"] != a or rejection["brand_code"] != original[a][1]:
        fail("拒绝事务定位不符")
