"""Static Shipments documentation; mutable fixtures and private evidence are separate."""

from __future__ import annotations

from lingxingapi.base.api import _JSONValue
from typing import IO
from pydantic import BaseModel
import ast
from copy import deepcopy
import hashlib
import inspect
import json
from pathlib import Path
import textwrap
from typing import get_type_hints

import pytest

from support.source_checks import docstring_issues, model_source_issues
from documentation_contract import documentation_example, validate_output_structure
from lingxingapi.fba import param, schema
from lingxingapi.fba.api import FbaAPI
from test_fba_shipment_boxes_documentation import HISTORICAL_DOCSLOTS, historical_documentation_view, shipment_closed_name

SCHEMA_MODELS = (
    schema.ShipmentAddress,
    schema.ShipmentTrackingNumber,
    schema.ShipmentItem,
    schema.Shipment,
    schema.Shipments,
)
PUBLIC_PATHS = (
    (schema.ShipmentTrackingNumber, ("data", 0, "tracking_numbers", 0)),
    (schema.Shipment, ("data", 0)),
    (schema.Shipments, ()),
)
EXPIRATION_ITEM = {
    "id": 2000002,
    "asin": "A0AA00AAAI",
    "msku": "000-AA-000 000-E",
    "lsku": "000-AA-000-000-E",
    "fnsku": "A000000001",
    "prep_instruction": "Labeling",
    "prep_owner": "SELLER",
    "prep_details": "",
    "label_owner": "SELLER",
    "expiration_date": "2035-09-29",
    "release_date": "",
    "init_item_qty": 200,
    "curr_item_qty": 200,
    "box_item_qty": 0,
    "shipped_qty": 0,
    "received_qty": 200,
    "warehouse_storage_id": 0,
    "shipment_plan_numbers": [],
}
FIELD_VALUE_EXCEPTIONS = {
    (schema.Shipment, "items"): [EXPIRATION_ITEM],
    (schema.Shipment, "remark"): "示例备注",
    (schema.Shipment, "sta_plan_name"): "00000000,000aa-00示-例例",
    (schema.Shipment, "bill_of_lading_number"): "00000000000001",
    (schema.Shipment, "freight_pro_number"): "00000000000001",
    (schema.Shipment, "shipped_time"): "2026-10-17 16:08",
    (schema.Shipment, "sta_delivery_start_date"): "2026-10-25",
    (schema.Shipment, "sta_delivery_end_date"): "2026-11-07",
    (schema.Shipment, "ship_from_address"): {
        "country_code": "AC",
        "state": "Aaaaaaaak",
        "city": "Aaaaay",
        "district": "AaaaaAaaaAv",
        "address_line1": "AaaaA示AaaaaAa000Aan",
        "address_line2": "0AaaAaaa0000AaaaAaaAd",
        "address_name": "Aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaq",
        "postcode": "000001",
        "door_plate": "",
        "phone": "00000000007",
    },
    (schema.Shipment, "ship_to_address"): {
        "country_code": "AE",
        "state": "Aaaa Aaaaaaau",
        "city": "Aaaaaaah",
        "district": "",
        "address_line1": "Aaaa 0, Aaaaa Aaam,",
        "address_line2": "Aaaaa Ap",
        "address_name": "Aaaaaa AA AAAA (AE)",
        "postcode": "AA0 0AH",
        "door_plate": "",
        "phone": "",
    },
}
STATIC_SOURCE = (
    "tests/fixtures/fba/nonempty_coverage/shipments-tracking-exact.json",
    "7590cea429cf0d67b17fbf0e91041b96d84bbb10b3df95b6a5ffaceba0b2a701",
    "$.data[0]",
)
STATIC_OUTPUT_SHA256 = "acdab5be7a7ca8dc1b122e69a1dc3272b9635a45b7830cd6169b2b34a78b388b"
FREIGHT_SOURCE = (
    "tests/fixtures/fba/nonempty_coverage/shipments-freight-exact.json",
    "35a133f9859121629bdce20f500b7fe06afc0a2e75109e2f7a5325c6dde359c7",
    "$.data[0]",
)
PLAN_NAME_SOURCES = (
    (
        "tests/fixtures/fba/nonempty_coverage/shipments-sta-plan-name-exact.json",
        "05d30d4c2f774238c0867fd300f152bcbd423dafe8b1674da77eed85c7629f05",
        "$.data[0].sta_plan_name",
    ),
    (
        "tests/fixtures/fba/nonempty_coverage/shipments-sta-plan-name-reread.json",
        "9b4b4d5c9e0fd391b8280ae7c13f87f2639beb1661ac30757c477dfa17164c2c",
        "$.data[0].sta_plan_name",
    ),
)


@pytest.fixture(autouse=True)
def no_mutable_or_private_data_reads(monkeypatch: pytest.MonkeyPatch) -> None:
    original = Path.open

    def guarded(path: Path, *args: object, **kwargs: object) -> IO[bytes] | IO[str]:
        if path.resolve() != HISTORICAL_DOCSLOTS.resolve() and {"data_raw", "data_pass", "fixtures", "verification"}.intersection(
            path.parts
        ):
            raise AssertionError(
                "Static documentation must not read mutable or private evidence"
            )
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded)


def first(value: _JSONValue) -> _JSONValue:
    if isinstance(value, dict):
        return {key: first(item) for key, item in value.items()}
    if isinstance(value, list):
        return [first(item) for item in value[:1]]
    return value


def validate_shown(shown: dict[str, object]) -> dict[str, object]:
    """Use the exact Shipments data.list envelope after checking public structure."""
    wire = validate_output_structure(shown, schema.Shipments)
    assert shown == first(shown)
    assert shown["response_count"] == shown["total_count"] == 1
    assert len(shown["data"]) == 1
    wire["data"] = {"list": wire["data"]}
    parsed = schema.Shipments.model_validate(deepcopy(wire))
    expected = deepcopy(shown)
    expected["response_count"] = len(shown["data"])
    assert parsed.model_dump() == expected
    assert json.loads(parsed.model_dump_json()) == expected
    assert parsed.model_dump(by_alias=True) == expected
    payload = json.dumps(shipment_closed_name(historical_documentation_view(shown, "Shipments"), historical=True), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    assert hashlib.sha256(payload.encode()).hexdigest() == STATIC_OUTPUT_SHA256
    return parsed


def test_method_has_google_sections_actual_arguments_date_rules_and_official_link() -> None:
    method = FbaAPI.Shipments
    doc = inspect.getdoc(method)
    assert doc.startswith("查询FBA货件列表。")
    assert "领星接口文档: FBA - FBA货件(STA).[查询货件列表]" in doc
    assert "https://apidoc.lingxing.com/new/api-docs/FBA/FBAShipmentList/" in doc
    assert (
        doc.index("## Docs")
        < doc.index("Args:")
        < doc.index("Returns:")
        < doc.index("Examples:")
    )
    assert "fba.schema.Shipments:" in doc
    assert all(
        f"{name} (" in doc
        for name in inspect.signature(method).parameters
        if name != "self"
    )
    assert all(
        value in doc
        for value in (
            "左闭右开",
            "按输入自身日历日期取值，不转换时区",
            "空列表发送空字符串",
        )
    )
    assert all(
        value not in doc
        for value in (
            ":param ",
            "```",
            "****",
            "采集",
            "样本",
            "实测",
            "本次",
            "使用: 1000",
        )
    )
    assert get_type_hints(method)["return"] is schema.Shipments
    assert not docstring_issues(
        doc,
        parameters=tuple(
            name for name in inspect.signature(method).parameters if name != "self"
        ),
        return_model="fba.schema.Shipments",
    )


def test_method_example_replays_the_actual_wrapper_and_preserves_full_source_counts() -> None:
    call, shown = documentation_example(FbaAPI.Shipments)
    validate_shown(shown)
    assert historical_documentation_view(shown, "Shipments")["data"] == schema.Shipments.model_fields["data"].examples[0]
    values = {keyword.arg: ast.literal_eval(keyword.value) for keyword in call.keywords}
    body = param.Shipments.model_validate_params(values)
    assert body == {
        "sid": "10069",
        "start_date": "2026-10-01",
        "end_date": "2026-10-21",
        "start_extra_date": "2026-10-01",
        "end_extra_date": "2026-10-21",
        "extra_date_field": "update",
        "offset": 0,
        "length": 4,
    }
    row = shown["data"][0]
    assert row["shipment_id"] == "FBA00AA0A0NH"
    assert type(row["is_awd"]) is int and row["is_awd"] == 0
    assert row["remark"] == "" and row["items"][0]["asin"]
    assert "zid" not in row and "parent_id" not in row


@pytest.mark.parametrize(
    "model",
    (*SCHEMA_MODELS, param.Shipments),
    ids=lambda model: model.__module__ + "." + model.__name__,
)
def test_each_own_field_has_single_line_description_and_one_serializable_value(model: type[BaseModel]) -> None:
    hints = get_type_hints(model)
    for name in model.__annotations__:
        field = model.model_fields[name]
        assert name in hints
        assert (
            field.description
            and "\n" not in field.description
            and "\\n" not in field.description
        )
        assert all(
            value not in field.description for value in ("采集", "样本", "实测", "本次")
        )
        assert type(field.examples) is list and len(field.examples) == 1
        assert field.examples == first(field.examples)
        json.dumps(field.examples, ensure_ascii=False, allow_nan=False)


@pytest.mark.parametrize(
    "model,path", PUBLIC_PATHS, ids=[model.__name__ for model, _ in PUBLIC_PATHS]
)
def test_model_field_examples_match_complete_static_public_values(
    model: type[BaseModel],
    path: tuple[int | str, ...],
) -> None:
    _, value = documentation_example(FbaAPI.Shipments)
    value = historical_documentation_view(value, "Shipments")
    for key in path:
        value = value[key]
    for name in model.__annotations__:
        expected = FIELD_VALUE_EXCEPTIONS.get((model, name), value[name])
        assert model.model_fields[name].examples == [expected]
    if model is not schema.Shipments:
        wire = validate_output_structure(value, model)
        assert model.model_validate(deepcopy(wire)).model_dump() == value


def test_formal_nonempty_field_examples_preserve_the_coherent_api_record() -> None:
    _, shown = documentation_example(FbaAPI.Shipments)
    row = shown["data"][0]
    assert row["transport_name"] == "DPD" and row["transport_code"] == "DPDX"
    assert row["receiving_time"] and row["closed_time"]
    assert row["ship_from_address"]["phone"] == ""
    for (model, field), value in FIELD_VALUE_EXCEPTIONS.items():
        assert model.model_fields[field].examples == [value]
    assert len(FIELD_VALUE_EXCEPTIONS) == 10
    for name in ("remark", "sta_plan_name", "bill_of_lading_number", "freight_pro_number"):
        assert schema.Shipment.model_fields[name].examples[0]
        assert row[name] == ""
    assert FREIGHT_SOURCE[0].endswith("shipments-freight-exact.json")
    assert len(FREIGHT_SOURCE[1]) == 64 and FREIGHT_SOURCE[2] == "$.data[0]"
    validate_shown(shown)


def test_plan_name_is_a_separate_static_field_with_both_formal_source_paths() -> None:
    value = schema.Shipment.model_fields["sta_plan_name"].examples[0]
    assert type(value) is str and value == "00000000,000aa-00示-例例"
    assert PLAN_NAME_SOURCES[0][0].endswith("shipments-sta-plan-name-exact.json")
    assert PLAN_NAME_SOURCES[1][0].endswith("shipments-sta-plan-name-reread.json")
    assert all(len(sha) == 64 and path == "$.data[0].sta_plan_name" for _, sha, path in PLAN_NAME_SOURCES)
    _, shown = documentation_example(FbaAPI.Shipments)
    assert shown["data"][0]["sta_plan_name"] == ""
    assert schema.Shipments.model_fields["data"].examples[0][0]["sta_plan_name"] == ""
    validate_shown(shown)


@pytest.mark.parametrize("value", ("", 0, "未核验的计划名称"))
def test_empty_incorrect_type_or_unsourced_plan_name_example_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
    value: int | str,
) -> None:
    monkeypatch.setattr(schema.Shipment.model_fields["sta_plan_name"], "examples", [value])
    with pytest.raises(AssertionError):
        test_plan_name_is_a_separate_static_field_with_both_formal_source_paths()


def test_nonempty_expiration_uses_one_complete_separate_real_item() -> None:
    record = {name: deepcopy(field.examples[0]) for name, field in schema.ShipmentItem.model_fields.items()}
    assert record == EXPIRATION_ITEM
    wire = validate_output_structure(record, schema.ShipmentItem)
    assert schema.ShipmentItem.model_validate(wire).model_dump() == record
    assert schema.Shipment.model_fields["items"].examples == [[record]]
    _, shown = documentation_example(FbaAPI.Shipments)
    assert shown["data"][0]["items"][0]["expiration_date"] == ""
    assert record["expiration_date"] == "2035-09-29"
    assert record["curr_item_qty"] == record["received_qty"] == 200


def test_tracking_parent_and_child_use_the_same_complete_nonempty_static_source() -> None:
    _, shown = documentation_example(FbaAPI.Shipments)
    tracking = shown["data"][0]["tracking_numbers"]
    assert len(tracking) == 1
    assert schema.Shipment.model_fields["tracking_numbers"].examples == [tracking]
    record = {
        name: field.examples[0]
        for name, field in schema.ShipmentTrackingNumber.model_fields.items()
    }
    assert record == tracking[0] == {
        "box_id": "FBA00AA0A0AAA000134",
        "tracking_number": "00000000000000H",
    }
    assert schema.ShipmentTrackingNumber.model_validate(record).model_dump() == record
    assert STATIC_SOURCE == (
        "tests/fixtures/fba/nonempty_coverage/shipments-tracking-exact.json",
        "7590cea429cf0d67b17fbf0e91041b96d84bbb10b3df95b6a5ffaceba0b2a701",
        "$.data[0]",
    )


def test_shared_address_examples_keep_information_without_filling_real_empty_destination_values() -> None:
    _, shown = documentation_example(FbaAPI.Shipments)
    row = shown["data"][0]
    independent = FIELD_VALUE_EXCEPTIONS[(schema.Shipment, "ship_from_address")]
    for name, value in independent.items():
        assert schema.ShipmentAddress.model_fields[name].examples == [value]
    wire = validate_output_structure(independent, schema.ShipmentAddress)
    assert schema.ShipmentAddress.model_validate(wire).model_dump() == independent
    assert all(independent[name] for name in ("district", "address_line2", "phone"))
    assert historical_documentation_view(shown, "Shipments")["data"][0]["ship_from_address"]["district"] == ""
    assert row["ship_from_address"]["phone"] == ""
    assert row["ship_to_address"]["address_line2"] == ""
    assert FIELD_VALUE_EXCEPTIONS[(schema.Shipment, "ship_to_address")]["address_line2"]
    validate_shown(shown)


def test_parameter_metadata_is_a_valid_request_and_documents_preserved_conversions() -> None:
    values = {
        name: param.Shipments.model_fields[name].examples[0]
        for name in param.Shipments.__annotations__
    }
    body = param.Shipments.model_validate_params(values)
    assert body["sid"] == "10001" and body["extra_date_field"] == "update"
    assert body["shipment_id"] and body["shipment_status"] == "SHIPPED"
    assert "offset" not in body and "length" not in body
    assert inspect.getdoc(param.Shipments) == "查询FBA货件列表参数"
    doc = "\n".join(
        field.description
        for name, field in param.Shipments.model_fields.items()
        if name in param.Shipments.__annotations__
    ) + "\n" + inspect.getdoc(FbaAPI.Shipments)
    assert all(
        value in doc
        for value in (
            "左闭右开",
            "按输入自身日历日期取值，不转换时区",
            "空列表发送空字符串",
        )
    )
    from lingxingapi.fields import CsvNonEmptyStrs, CsvNonNegativeInts, DateStr

    hints = get_type_hints(param.Shipments, include_extras=True)
    assert hints["sids"] == CsvNonNegativeInts
    assert hints["start_date"] == hints["end_date"] == DateStr
    assert hints["sub_start_date"] == hints["sub_end_date"] == DateStr | None
    assert hints["shipment_ids"] == hints["shipment_statuses"] == CsvNonEmptyStrs | None
    assert inspect.getdoc(param.Shipments._validate_sub_date_type)
    assert inspect.getdoc(schema.Shipments._flatten_data)


def test_metadata_layout_and_fmt_boundaries_pass_the_same_source_gate() -> None:
    assert not model_source_issues(
        inspect.getsource(schema), {model.__name__ for model in SCHEMA_MODELS}
    )
    assert not model_source_issues(inspect.getsource(param), {"Shipments"})


def test_each_output_dictionary_field_has_a_preceding_comment_and_indented_code_block() -> None:
    doc = inspect.getdoc(FbaAPI.Shipments)
    lines = doc.splitlines()
    for index, line in enumerate(lines):
        if line.strip() == ".. code-block:: python":
            assert not lines[index + 1].strip()
            code = next(value for value in lines[index + 2 :] if value.strip())
            assert len(code) - len(code.lstrip()) > len(line) - len(line.lstrip())
    output = textwrap.dedent(doc.split(".. code-block:: python")[2]).strip()
    output_lines = output.splitlines()
    for node in ast.walk(ast.parse(output)):
        if isinstance(node, ast.Dict) and node.keys:
            assert node.lineno < node.keys[0].lineno
            assert len({key.lineno for key in node.keys}) == len(node.keys)
            assert all(
                output_lines[key.lineno - 2].lstrip().startswith("# ")
                for key in node.keys
            )


@pytest.mark.parametrize(
    "change",
    [
        "missing",
        "extra",
        "alias",
        "integer_type",
        "text_null",
        "second_item",
        "second_shipment",
        "empty_tracking",
        "missing_tracking_child",
        "tracking_alias",
        "tracking_type",
        "second_tracking",
        "source_value",
        "count",
        "total",
    ],
)
def test_malformed_public_examples_cannot_pass_structure_or_display_contract(change: str) -> None:
    _, shown = documentation_example(FbaAPI.Shipments)
    row = shown["data"][0]
    if change == "missing":
        del row["remark"]
    elif change == "extra":
        row["parent_id"] = 50000001
    elif change == "alias":
        row["seller"] = row.pop("seller_name")
    elif change == "integer_type":
        row["is_awd"] = "0"
    elif change == "text_null":
        row["items"][0]["asin"] = None
    elif change == "second_item":
        row["items"].append(deepcopy(row["items"][0]))
    elif change == "second_shipment":
        shown["data"].append(deepcopy(row))
    elif change == "empty_tracking":
        row["tracking_numbers"] = []
    elif change == "missing_tracking_child":
        del row["tracking_numbers"][0]["tracking_number"]
    elif change == "tracking_alias":
        row["tracking_number_list"] = row.pop("tracking_numbers")
    elif change == "tracking_type":
        row["tracking_numbers"][0]["tracking_number"] = 123
    elif change == "second_tracking":
        row["tracking_numbers"].append(deepcopy(row["tracking_numbers"][0]))
    elif change == "source_value":
        row["tracking_numbers"][0]["tracking_number"] = "invented"
    elif change == "count":
        shown["response_count"] = 2
    elif change == "total":
        shown["total_count"] = 2
    with pytest.raises((AssertionError, ValueError, TypeError)):
        validate_shown(shown)
