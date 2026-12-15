"""StaPlans 静态文档契约；真实 fixture 的身份与数据契约独立验证。"""

from __future__ import annotations

from typing import NoReturn
import ast
from copy import deepcopy
import inspect
import io
import json
from pathlib import Path
import textwrap
import tokenize
from typing import get_args, get_origin, get_type_hints

import pytest
from pydantic import BaseModel, TypeAdapter

from lingxingapi.fba import param, schema
from lingxingapi.fba.api import FbaAPI
from documentation_contract import (
    documentation_example,
    validate_output_structure,
    validate_field_examples,
    validate_public_example,
)

MODELS = (
    schema.BaseItem,
    schema.StaPlanShipment,
    schema.StaItem,
    schema.StaPlanItem,
    schema.StaPlan,
)
DESCRIPTIONS = {
    "BaseItem": {
        "asin": "亚马逊ASIN",
        "parent_asin": "父ASIN [原字段 'parentAsin']",
        "msku": "亚马逊SKU",
        "lsku": "领星本地SKU [原字段 'sku']",
        "fnsku": "亚马逊FNSKU",
        "product_name": "领星本地商品名称 [原字段 'productName']",
        "title": "商品标题",
        "thumbnail_url": "商品缩略图 [原字段 'url']",
    },
    "StaPlanShipment": {
        "shipment_id": "货件ID [原字段 'shipmentId']",
        "shipment_confirmation_id": "货件确认ID [原字段 'shipmentConfirmationId']",
        "shipment_status": "货件状态 [原字段 'status']",
        "pick_up_id": "取件ID [原字段 'pickUpId']",
        "freight_bill_number": "运单号 [原字段 'freightBillNumber']",
    },
    "StaItem": {
        "prep_owner": "预处理方 [原字段 'prepOwner']",
        "label_owner": "标签处理方 [原字段 'labelOwner']",
        "expiration_date": "有效日期 [原字段 'expiration']",
    },
    "StaPlanItem": {"item_qty": "货件申报数量 [原字段 'quantity']"},
    "StaPlan": {
        "sid": "领星店铺ID",
        "inbound_plan_id": "STA计划ID [原字段 'inboundPlanId']",
        "plan_name": "STA计划名称 [原字段 'planName']",
        "status": "计划状态",
        "position_type": "分仓类型 (1: 先装箱再分仓, 2: 先分仓再装箱) [原字段 'positionType']",
        "create_time": "创建时间 [原字段 'gmtCreate']",
        "plan_create_time": "计划创建时间 [原字段 'planCreateTime']",
        "update_time": "更新时间 [原字段 'gmtModified']",
        "plan_update_time": "计划更新时间 [原字段 'planUpdateTime']",
        "shipments": "货件列表 [原字段 'shipmentList']",
        "items": "计划商品列表 [原字段 'inboundPlanItemList']",
    },
    "StaPlans": {"data": "STA计划列表 [原字段 'data.records']"},
}
FORBIDDEN = ("实测", "样本", "采集", "本次", ":param ", "```")


def _concrete(value: object) -> dict[str, object] | int | list[dict[str, int | str]] | str:
    if isinstance(value, dict):
        return {key: _concrete(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_concrete(item) for item in value if item is not Ellipsis]
    return value


def _input_record(model: type[BaseModel], shown: dict[str, object]) -> dict[str, object]:
    """将已验公开记录转为模型输入别名；StaPlans 外壳另行还原。"""
    from pydantic import AliasChoices

    result = {}
    for name, field in model.model_fields.items():
        value = shown[name]
        if get_origin(field.annotation) is list:
            item_type = get_args(field.annotation)[0]
            if isinstance(item_type, type) and issubclass(item_type, BaseModel):
                value = [_input_record(item_type, item) for item in value]
        alias = field.validation_alias or field.alias or name
        if isinstance(alias, AliasChoices):
            assert isinstance(alias.choices[0], str)
            alias = alias.choices[0]
        result[alias] = value
    return result


def _validate_plan_with_observed_status_default(shown: dict[str, int | str]) -> dict[str, int | str]:
    """Keep the exact StaPlans blank default while its shared field has a detail example."""
    wire = validate_output_structure(shown, schema.StaPlan)
    assert schema.StaPlan.model_validate(deepcopy(wire)).model_dump() == shown
    checked = deepcopy(shown)
    status = schema.StaPlanShipment.model_fields["shipment_status"]
    assert not status.is_required() and status.default == ""
    assert status.validation_alias == "status" and status.examples == ["SHIPPED"]
    for shipment in checked["shipments"]:
        assert shipment["shipment_status"] == ""
        shipment["shipment_status"] = status.examples[0]
    # All existing information checks still run; only the exact blank default is separate.
    validate_public_example(checked, schema.StaPlan)
    return shown


def _plan_field_examples() -> dict[str, object]:
    record = {}
    for name, field in schema.StaPlan.model_fields.items():
        assert field.description and "\n" not in field.description and "\\n" not in field.description
        assert type(field.examples) is list and len(field.examples) == 1
        record[name] = deepcopy(field.examples[0])
    json.dumps(record)
    return _validate_plan_with_observed_status_default(record)


def _validate_response_example(shown: dict[str, object]) -> dict[str, object]:
    assert shown.keys() == schema.StaPlans.model_fields.keys()
    data = shown["data"]
    assert type(data) is list and data
    if any(item is Ellipsis for item in data):
        assert len(data) == 2 and data[-1] is Ellipsis
    concrete = _concrete(shown)
    for row in concrete["data"]:
        _validate_plan_with_observed_status_default(row)
    for name, field in schema.StaPlans.model_fields.items():
        if name != "data":
            checked = TypeAdapter(field.annotation).validate_python(
                shown[name], strict=True
            )
            assert type(checked) is type(shown[name])
    count = len(concrete["data"])
    if data[-1] is Ellipsis:
        assert shown["response_count"] > count
    else:
        assert shown["response_count"] == count
    assert shown["total_count"] >= shown["response_count"]
    wire = _input_record(schema.StaPlans, concrete)
    wire["data"] = {"records": wire["data"], "total": wire.pop("total")}
    parsed = schema.StaPlans.model_validate(wire)
    concrete["response_count"] = count
    assert json.dumps(parsed.model_dump(), sort_keys=True) == json.dumps(
        concrete, sort_keys=True
    )
    return shown


def test_method_has_google_sections_actual_arguments_and_date_rules() -> None:
    function = FbaAPI.StaPlans
    doc = inspect.getdoc(function)
    assert "领星接口文档: FBA - FBA货件(STA).[查询STA任务列表]" in doc
    assert "https://apidoc.lingxing.com/new/api-docs/FBA/QuerySTATaskList/" in doc
    assert (
        doc.index("## Docs")
        < doc.index("Args:")
        < doc.index("Returns:")
        < doc.index("Examples:")
    )
    assert "fba.schema.StaPlans:" in doc
    assert all(word not in doc for word in FORBIDDEN)
    arguments = inspect.signature(function).parameters
    assert all(f"{name} (" in doc for name in arguments if name != "self")
    assert "planUpdateTime" in doc and "自身日历分量" in doc
    assert "不自动转换时区" in doc
    assert "双闭区间" in doc and "200" in doc
    assert get_type_hints(function)["return"] is schema.StaPlans


def test_method_example_matches_public_schema_counts_and_valid_call() -> None:
    call, shown = documentation_example(FbaAPI.StaPlans)
    _validate_response_example(shown)
    assert shown["response_count"] == shown["total_count"] == 2
    assert len(shown["data"]) == 2 and shown["data"][-1] is Ellipsis
    values = {item.arg: ast.literal_eval(item.value) for item in call.keywords}
    request = param.StaPlans.model_validate_params(values)
    assert request["dateType"] == 1
    row = shown["data"][0]
    assert request["dateBegin"] <= request["dateEnd"]
    assert request["statusList"] == ["ACTIVE"]
    assert "sids" not in request and "shipmentIdList" not in request
    assert row["plan_name"] and row["shipments"][0]["pick_up_id"]
    assert (
        row["shipments"][0]["freight_bill_number"]
        and row["items"][0]["expiration_date"]
    )


@pytest.mark.parametrize(
    "model", (*MODELS, schema.StaPlans), ids=lambda model: model.__name__
)
def test_all_own_field_descriptions_are_accurate_single_line_user_documentation(model: type[BaseModel]) -> None:
    assert set(DESCRIPTIONS[model.__name__]) == set(model.__annotations__)
    for name, expected in DESCRIPTIONS[model.__name__].items():
        field = model.model_fields[name]
        assert field.description == expected
        assert "\n" not in field.description and "\\n" not in field.description
        assert all(word not in field.description for word in FORBIDDEN)
        assert type(field.examples) is list and len(field.examples) == 1
        json.dumps(field.examples)


@pytest.mark.parametrize("model", MODELS, ids=lambda model: model.__name__)
def test_inner_field_examples_are_complete_typed_public_records(model: type[BaseModel]) -> None:
    record = _plan_field_examples() if model is schema.StaPlan else validate_field_examples(model)
    assert record
    if model is schema.StaPlanShipment:
        assert record["pick_up_id"] and record["freight_bill_number"]
    if model in (schema.StaItem, schema.StaPlanItem):
        assert record["expiration_date"]


def test_outer_data_and_nested_examples_match_the_documented_public_record() -> None:
    _, shown = documentation_example(FbaAPI.StaPlans)
    row = _concrete(shown["data"])[0]
    assert schema.StaPlans.model_fields["data"].examples == [[row]]
    assert _plan_field_examples() == row
    independently_observed = deepcopy(row["shipments"][0])
    independently_observed["shipment_status"] = "SHIPPED"
    assert validate_field_examples(schema.StaPlanShipment) == independently_observed
    assert row["shipments"][0]["shipment_status"] == ""
    assert validate_field_examples(schema.StaPlanItem) == row["items"][0]
    assert len(row["shipments"]) == len(row["items"]) == 1
    assert "errors" not in schema.StaPlans.__annotations__


def test_field_metadata_order_is_semantic_and_does_not_depend_on_quote_style() -> None:
    tree = ast.parse(inspect.getsource(schema))
    for node in tree.body:
        if not isinstance(node, ast.ClassDef) or node.name not in DESCRIPTIONS:
            continue
        for item in node.body:
            if isinstance(item, ast.AnnAssign):
                assert isinstance(item.value, ast.Call)
                assert (
                    isinstance(item.value.func, ast.Name)
                    and item.value.func.id == "Field"
                )
                assert [keyword.arg for keyword in item.value.keywords[:2]] == [
                    "description",
                    "examples",
                ]


def test_response_comments_precede_fields_and_code_is_indented_beyond_directives() -> None:
    doc = inspect.getdoc(FbaAPI.StaPlans)
    lines = doc.splitlines()
    for index, line in enumerate(lines):
        if line.strip() == ".. code-block:: python":
            assert not lines[index + 1].strip()
            first_code = next(value for value in lines[index + 2 :] if value.strip())
            assert len(first_code) - len(first_code.lstrip()) > len(line) - len(
                line.lstrip()
            )
    output = textwrap.dedent(doc.split(".. code-block:: python")[2])
    output_lines = output.splitlines()
    comments = [
        token
        for token in tokenize.generate_tokens(io.StringIO(output).readline)
        if token.type == tokenize.COMMENT
    ]
    assert len(comments) == 36
    for token in comments:
        row, column = token.start
        assert not output_lines[row - 1][:column].strip()
        assert output_lines[row][column:].startswith('"')


def test_static_documentation_does_not_read_current_fixture_values(monkeypatch: pytest.MonkeyPatch) -> None:
    _, before = documentation_example(FbaAPI.StaPlans)

    def forbidden(path: Path) -> NoReturn:
        raise AssertionError("static documentation must not read mutable fixtures")

    monkeypatch.setattr(Path, "read_bytes", forbidden)
    _, shown = documentation_example(FbaAPI.StaPlans)
    assert _validate_response_example(shown) == before


@pytest.mark.parametrize(
    "change",
    [
        "wrong_type",
        "input_alias",
        "missing_field",
        "empty_name",
        "invalid_count",
        "invalid_ellipsis",
        "replace_real_blank_status",
    ],
)
def test_documentation_rejects_public_output_errors(change: str) -> None:
    _, shown = documentation_example(FbaAPI.StaPlans)
    changed = deepcopy(shown)
    row = changed["data"][0]
    if change == "wrong_type":
        row["sid"] = str(row["sid"])
    elif change == "input_alias":
        row["inboundPlanId"] = row.pop("inbound_plan_id")
    elif change == "missing_field":
        del row["items"][0]["item_qty"]
    elif change == "empty_name":
        row["plan_name"] = ""
    elif change == "invalid_count":
        changed["response_count"] = 0
    elif change == "replace_real_blank_status":
        row["shipments"][0]["shipment_status"] = "SHIPPED"
    else:
        changed["data"] = [Ellipsis, row]
    with pytest.raises((AssertionError, ValueError, TypeError)):
        _validate_response_example(changed)
