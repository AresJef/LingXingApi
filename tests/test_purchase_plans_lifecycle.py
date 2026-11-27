"""Offline request and behavior checks; no production writes."""
from __future__ import annotations

import asyncio
from copy import deepcopy

import pytest
from lingxingapi import errors
from lingxingapi.purchase import route
from lingxingapi.purchase.api import PurchaseAPI


class SigningBoundary:
    def __init__(self, payload: dict[str, object]) -> None:
        self.payload = payload
        self.calls: list[tuple[str, str, dict[str, object]]] = []

    async def _request_with_sign(self, method: str, url: str, *, body: dict[str, object]) -> dict[str, object]:
        self.calls.append((method, url, body))
        return deepcopy(self.payload)


@pytest.mark.parametrize(("kind","stamp","wire"), [
    (1,"2026-11-26 10:20:30","2026-11-26"),
    (2,"2026-11-26 10:20:30","2026-11-26"),
    (3,"2026-11-26 10:20:30","2026-11-26 10:20:30"),
])
@pytest.mark.parametrize("status", [None, 2, -2, -3, 124, [2,-3,124]], ids=str)
def test_purchase_plans_dates_and_signed_status(kind: int, stamp: str, wire: str, status: int | list[int] | None) -> None:
    stub = SigningBoundary({"code":0,"data":[],"total":0})
    actual = asyncio.run(PurchaseAPI.PurchasePlans(stub, stamp, stamp, kind, status=status))
    expected = {"start_date":wire,"end_date":wire,"search_field_time":("creator_time","expect_arrive_time","update_time")[kind-1]}
    if status is not None:
        expected["status"] = status if isinstance(status,list) else [status]
    assert stub.calls == [("POST",route.PURCHASE_PLANS,expected)]
    assert actual.data == []


def test_create_plan_preserves_wire_fields_and_arrays() -> None:
    stub = SigningBoundary({"code":0,"data":{"ppg_sn":"PPG001","plan_sn":["PP001","PP002"]}})
    result = asyncio.run(PurchaseAPI.CreatePurchasePlan(stub,[
        {"lsku":"test-01","purchase_qty":2,"purchase_staff_id":8,"warehouse_id":9,
         "responsible_staff_ids":[8,7],"purchasing_entity_id":10,"supplier_id":11,
         "sid":"12","fnsku":"X001","expect_arrive_date":"2026-12-07",
         "product_note":"row note","options":{"auto_fill_fnsku":0,"auto_fill_store":1}},
        {"lsku":"test-02","purchase_qty":1},
    ],purchase_note="plan note",custom_fields=[{"field_id":"k","value":"v","value_qualifier":""}]))
    assert stub.calls == [("POST",route.CREATE_PURCHASE_PLAN,{"data":[
        {"sku":"test-01","quantity_plan":2,"cg_uid":8,"wid":9,"perm_uid":[8,7],"purchaser_id":10,
         "supplier_id":11,"sid":"12","fnsku":"X001","expect_arrive_time":"2026-12-07","remark":"row note",
         "options":{"is_auto_fill_fnsku":0,"is_auto_fill_store":1}},
        {"sku":"test-02","quantity_plan":1}],
        "remark":"plan note","custom_fields":[{"id":"k","val":"v","character":""}]})]
    assert result.data.model_dump() == {"plan_batch_number":"PPG001","plan_numbers":["PP001","PP002"]}


def test_required_item_quantity_is_checked_before_request() -> None:
    stub = SigningBoundary({})
    with pytest.raises(errors.InvalidParametersError):
        asyncio.run(PurchaseAPI.CreatePurchasePlan(stub,[{"lsku":"test-01"}]))
    assert stub.calls == []


@pytest.mark.parametrize(("plans","batches"), [
    (["PP001"],None), (None,["PPG001"]), (["PP001","PP002"],["PPG001"]), ([],[]),
])
@pytest.mark.parametrize("note", ["replacement",""])
def test_remark_selectors_and_values_are_forwarded(plans: list[str] | None, batches: list[str] | None, note: str) -> None:
    stub = SigningBoundary({"code":0,"data":None})
    asyncio.run(PurchaseAPI.EditPurchasePlanNotes(stub,note,plan_numbers=plans,plan_batch_numbers=batches))
    expected = {k:v for k,v in {"value":note,"planSns":plans,"ppgSns":batches}.items() if v is not None}
    assert stub.calls == [("POST",route.EDIT_PURCHASE_PLAN_NOTES,expected)]


@pytest.mark.parametrize("plans", [["PP002"],["PP002","PP001"],[]])
def test_cancel_plan_preserves_plan_numbers(plans: list[str]) -> None:
    stub = SigningBoundary({"code":0,"data":None})
    asyncio.run(PurchaseAPI.CancelPurchasePlans(stub,plans,"SDK test completed"))
    assert stub.calls == [("POST",route.CANCEL_PURCHASE_PLANS,{"plan_sn":plans,"reason":"SDK test completed"})]


from pydantic import BaseModel
from lingxingapi.purchase import param, route


ENDPOINT_ROUTES: dict[str,str] = {
    "purchase.PurchasePlans": route.PURCHASE_PLANS,
    "purchase.CreatePurchasePlan": route.CREATE_PURCHASE_PLAN,
    "purchase.EditPurchasePlanNotes": route.EDIT_PURCHASE_PLAN_NOTES,
    "purchase.CancelPurchasePlans": route.CANCEL_PURCHASE_PLANS,
}
PARAMS: dict[str, type[BaseModel]] = {
    "purchase.PurchasePlans": param.PurchasePlans,
    "purchase.CreatePurchasePlan": param.CreatePurchasePlan,
    "purchase.EditPurchasePlanNotes": param.EditPurchasePlanNotes,
    "purchase.CancelPurchasePlans": param.CancelPurchasePlans,
}
PREFIXES: dict[str,str] = {
    "purchase.PurchasePlans":"purchase_plans", "purchase.CreatePurchasePlan":"create_purchase_plan",
    "purchase.EditPurchasePlanNotes":"edit_purchase_plan_notes", "purchase.CancelPurchasePlans":"cancel_purchase_plans",
}
COUNTS: dict[str,int] = dict(zip(ENDPOINT_ROUTES, (35,3,5,2), strict=True))


def test_formal_lifecycle_replay() -> None:
    import json
    from hashlib import sha256
    from pathlib import Path
    from lingxingapi.base.api import BaseAPI
    from sample_collection import validate_fixture_inventory
    from purchase_plan_contract import EXPECTED_CODES, verify

    root = Path(__file__).with_name("fixtures") / "purchase"
    snapshots: dict[str, dict[str, object]] = {}
    for endpoint, prefix in PREFIXES.items():
        directory = root / prefix
        manifest = json.loads((directory / f"{prefix}-manifest.json").read_bytes())
        assert len(manifest["samples"]) == COUNTS[endpoint]
        raw_cases: dict[str, dict[str, object]] = {}
        for item in manifest["samples"]:
            content = (directory / item["fixture"]).read_bytes()
            assert sha256(content).hexdigest() == item["sha256"]
            fixture = json.loads(content)
            assert fixture["source"] == "local_raw" and fixture["endpoint"] == endpoint
            raw = fixture["response"]
            label = item["label"]
            wire = item["request"]
            verify(endpoint, raw, EXPECTED_CODES.get(label, 0))
            assert PARAMS[endpoint].model_validate(wire).model_dump_params() == wire
            if endpoint == "purchase.PurchasePlans":
                plans = set(wire["plan_sns"])
                assert all(row["plan_sn"] in plans for row in raw["data"])
                if label.endswith(("x01-single-after", "x02-batch-after", "q-cancelled-negative")):
                    assert {row["plan_sn"] for row in raw["data"]} == plans
                    assert all(row["status"] == -3 for row in raw["data"])
                if label.endswith("q-cancelled-positive"):
                    assert raw["data"] == []
            raw_cases[label] = raw
            snapshots[label] = raw
            url = ENDPOINT_ROUTES[endpoint]
            method = getattr(PurchaseAPI, endpoint.split(".")[-1])
            stub = SigningBoundary(raw)
            args = PARAMS[endpoint].model_validate(wire).model_dump()
            if endpoint == "purchase.PurchasePlans":
                args["date_type"] = ("creator_time", "expect_arrive_time", "update_time").index(args["date_type"]) + 1
            if raw["code"] == 0:
                sdk_out = asyncio.run(method(stub, **args))
                assert sdk_out.model_dump() == verify(endpoint, raw, 0).model_dump()
            else:
                err_class = {400: errors.InvalidApiUrlError, 500: errors.InternalServerError}[raw["code"]]
                reject = SigningBoundary(raw)
                async def send_error(http_method: str, path: str, *, body: dict[str, object]) -> dict[str, object]:
                    reject.calls.append((http_method, path, body))
                    return BaseAPI._handle_response_data(reject, path, json.dumps(raw).encode(), False)
                reject._request_with_sign = send_error
                with pytest.raises(err_class):
                    asyncio.run(method(reject, **args))
                stub = reject
            assert stub.calls == [("POST", url, wire)]
        validate_fixture_inventory(manifest, raw_cases, prefix)

    assert snapshots["single-r01-single-read"]["data"][0]["remark"].endswith("-R1")
    assert snapshots["single-r05-clear-read"]["data"] == snapshots["single-r01-single-read"]["data"]
    before = snapshots["batch-r03-batch-read"]["data"]
    mixed = snapshots["batch-r04-both-read"]["data"]
    assert {x["plan_sn"] for x in before} == {x["plan_sn"] for x in mixed}
    assert [x["remark"].endswith("-R4") for x in mixed].count(True) == 1
    assert all(x["plan_remark"].endswith("-R4") for x in mixed)
    assert all(x["status"] == -3 for x in snapshots["batch-x02-batch-after"]["data"])


def test_documented_purchase_plans_reply_uses_published_fixture() -> None:
    import json
    from pathlib import Path
    from documentation_contract import documentation_example
    from lingxingapi.purchase.schema import PurchasePlans
    directory = Path(__file__).with_name("fixtures") / "purchase/purchase_plans"
    raw = json.loads((directory / "purchase_plans-batch-c02-batch-read.json").read_bytes())["response"]
    manifest = json.loads((directory / "purchase_plans-manifest.json").read_bytes())
    wire = next(x["request"] for x in manifest["samples"] if x["label"] == "batch-c02-batch-read")
    expected = PurchasePlans.model_validate(raw).model_dump()
    expected["data"] = expected["data"][:1]
    call, displayed = documentation_example(PurchaseAPI.PurchasePlans)
    import ast
    args = [ast.literal_eval(a) for a in call.args]
    kwargs = {k.arg:ast.literal_eval(k.value) for k in call.keywords}
    stub = SigningBoundary(raw)
    sdk_result = asyncio.run(PurchaseAPI.PurchasePlans(stub,*args,**kwargs))
    assert sdk_result.response_count == expected["response_count"]
    assert stub.calls == [("POST", route.PURCHASE_PLANS, {
        **{name: wire[name] for name in ("start_date", "end_date", "search_field_time")},
        "plan_sns": ["PP991126001"],
        "status": [2],
    })]
    assert displayed == expected
    for row in (displayed["data"][0], expected["data"][0], PurchasePlans.model_fields["data"].examples[0][0]):
        order = list(row)
        start = order.index("has_process_plan")
        assert order[start:start+7] == [
            "has_process_plan", "status", "status_desc", "is_urgent",
            "purchase_mode", "purchase_mode_desc", "creator_id",
        ]
        assert order.index("update_time") + 1 == order.index("custom_fields")


def test_documented_staff_name_shape_and_legacy_response_time() -> None:
    from lingxingapi.purchase.schema import PurchasePlan, PurchasePlans
    import json
    from pathlib import Path
    directory = Path(__file__).with_name("fixtures") / "purchase/purchase_plans"
    raw = json.loads((directory / "purchase_plans-batch-c02-batch-read.json").read_bytes())["response"]
    first = raw["data"][0]
    # Synthetic coverage of the nonempty documented shape, not a claim of actual observation.
    first["perm_uid"] = [17,19]
    first["perm_username"] = {"17":"A","19":"B"}
    assert PurchasePlan.model_validate(first).responsible_staff_names == {"17":"A","19":"B"}
    raw["responseTime"] = raw.pop("response_time")
    assert PurchasePlans.model_validate(raw).response_time == raw["responseTime"]


@pytest.mark.parametrize(("method_name","label"), [
    ("CreatePurchasePlan","batch-c02-batch"),
    ("EditPurchasePlanNotes","batch-r03-batch"),
    ("CancelPurchasePlans","single-x01-single"),
])
def test_write_example_has_matching_request_and_receipt(method_name: str, label: str) -> None:
    import ast
    import json
    from pathlib import Path
    from documentation_contract import documentation_example

    endpoint = "purchase." + method_name
    prefix = PREFIXES[endpoint]
    path = Path(__file__).with_name("fixtures") / "purchase" / prefix
    fixture = json.loads((path / f"{prefix}-{label}.json").read_bytes())
    manifest = json.loads((path / f"{prefix}-manifest.json").read_bytes())
    wire = next(x["request"] for x in manifest["samples"] if x["label"] == label)
    stub = SigningBoundary(fixture["response"])
    method = getattr(PurchaseAPI, method_name)
    call, displayed = documentation_example(method)
    result = asyncio.run(method(stub,*[ast.literal_eval(x) for x in call.args],
                               **{k.arg:ast.literal_eval(k.value) for k in call.keywords}))
    output = result.model_dump()
    if method_name == "CreatePurchasePlan":
        # The doc call uses one complete representative item; the source fixture stays a two-item batch.
        assert len(wire["data"]) == 2
        wire = {**wire, "data": wire["data"][:1]}
        assert output["data"]["plan_numbers"] == fixture["response"]["data"]["plan_sn"]
        assert len(output["data"]["plan_numbers"]) == 2
        output["data"]["plan_numbers"] = output["data"]["plan_numbers"][:1]
    assert stub.calls == [("POST",ENDPOINT_ROUTES[endpoint],wire)]
    assert output == displayed


@pytest.mark.parametrize("has_process_plan", [None, 0, 1])
def test_purchase_plan_process_filter_wire_alias(has_process_plan: int | None) -> None:
    stub = SigningBoundary({"code": 0, "data": [], "total": 0})
    asyncio.run(PurchaseAPI.PurchasePlans(
        stub, "2026-11-26", "2026-11-26", 1, has_process_plan=has_process_plan,
    ))
    expected = {
        "start_date": "2026-11-26", "end_date": "2026-11-26", "search_field_time": "creator_time",
    }
    if has_process_plan is not None:
        expected["is_related_process_plan"] = has_process_plan
    assert stub.calls == [("POST", route.PURCHASE_PLANS, expected)]


@pytest.mark.parametrize("value_qualifier", [None, "", "CNY"])
def test_create_purchase_plan_custom_field_value_qualifier(value_qualifier: str | None) -> None:
    from lingxingapi.purchase.param import CreatePurchasePlanCustomField

    model = CreatePurchasePlanCustomField.model_validate(
        {"field_id": "field_001", "value": "100", "value_qualifier": value_qualifier}
    )
    wire = {"id": "field_001", "val": "100"}
    if value_qualifier is not None:
        wire["character"] = value_qualifier
    assert model.model_dump_params() == wire
    assert CreatePurchasePlanCustomField.model_validate(wire).value_qualifier == value_qualifier


def test_purchase_plan_mode_and_staff_public_names() -> None:
    import json
    from pathlib import Path
    from lingxingapi.purchase.schema import PurchasePlan

    directory = Path(__file__).with_name("fixtures") / "purchase" / "purchase_plans"
    raw = json.loads((directory / "purchase_plans-batch-c02-batch-read.json").read_bytes())["response"]["data"][0]
    raw["purchase_mark"] = 3
    raw["purchase_mark_text"] = "委外采"
    model = PurchasePlan.model_validate(raw)
    dumped = model.model_dump()
    assert dumped["purchase_mode"] == 3 and dumped["purchase_mode_desc"] == "委外采"
    assert not {"purchase_mark", "purchase_mark_text"} & dumped.keys()
    keys = list(dumped)
    start = keys.index("responsible_staff_ids")
    assert keys[start:start+3] == ["responsible_staff_ids", "responsible_staff_names", "audit_staff_ids"]


def test_purchase_plan_spu_attributes_wire_alias_and_order() -> None:
    import json
    from pathlib import Path
    from lingxingapi.purchase.schema import PurchasePlan

    directory = Path(__file__).with_name("fixtures") / "purchase" / "purchase_plans"
    raw = json.loads((directory / "purchase_plans-batch-c02-batch-read.json").read_bytes())["response"]["data"][0]
    raw.update(spu="DEMO-SPU", spu_name="示例 SPU",
               attribute=[{"attr_id": 101, "attr_name": "颜色", "attr_value": "红色"}])
    output = PurchasePlan.model_validate(raw).model_dump()
    assert output["spu_attributes"] == raw["attribute"]
    assert "attributes" not in output and "attribute" not in output
    keys = list(output)
    i = keys.index("spu_name")
    assert keys[i:i+2] == ["spu_name", "spu_attributes"]
