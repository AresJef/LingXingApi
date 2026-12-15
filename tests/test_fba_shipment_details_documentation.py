"""Static ShipmentDetails documentation; source and fixture contracts run separately."""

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
from test_fba_shipment_boxes_documentation import HISTORICAL_DOCSLOTS, historical_documentation_view

SCHEMA_MODELS = (
    schema.ShipmentDetailAddress,
    schema.ShipmentDetailShipperContact,
    schema.ShipmentDetailTrackingNumber,
    schema.ShipmentDetail,
    schema.ShipmentDetails,
)
SHARED_MODELS = (schema.BaseItem, schema.StaItem, schema.StaPlanItem)
PUBLIC_PATHS = (
    (schema.ShipmentDetailAddress, ("data", 0, "ship_from_address")),
    (schema.ShipmentDetailShipperContact, ("data", 0, "shipper_contact")),
    (schema.ShipmentDetailTrackingNumber, ("data", 0, "tracking_numbers", 0)),
    (schema.ShipmentDetail, ("data", 0)),
    (schema.ShipmentDetails, ()),
)
RECIPIENT_ADDRESS = {
    "country_code": "AF",
    "country": "示户",
    "state": "Aaaa Aaaaaaap",
    "city": "Aaaaaaab",
    "address_line1": "Aaaa 0, Aaaaa Aaag,",
    "address_line2": "Aaaaa Ai",
    "address_name": "Aaaaaa AA AAAA (AB)",
    "postcode": "AA0 0AG",
    "email": "",
    "phone": "",
}
FIELD_VALUE_EXCEPTIONS = {
    (schema.ShipmentDetail, "delivery_start_date"): "2026-10-18",
    (schema.ShipmentDetail, "delivery_end_date"): "2026-10-25",
    (schema.ShipmentDetail, "inbound_region"): "中部",
    (schema.ShipmentDetail, "ship_to_address"): RECIPIENT_ADDRESS,
}
STATIC_SOURCE = (
    "tests/fixtures/fba/nonempty_coverage/shipment-details-tracking-one.json",
    "463778474747714eee0199130adce7983a2fbc9856a989b3f809c1aa6e6c3855",
    "$.data[0]",
)
STATIC_OUTPUT_SHA256 = "aabf936927ba263b8f62c17cd36811c0a2a4d141732d6483d9b4013168b8a6d2"
STATIC_FORMAL_FIELD_OUTPUT_SHA256 = "9f33325d408a54179e93c391699dfbd04ae25d748b4705cba89d637938b98229"
PROTECTED_BEFORE_TRACKING_SUMMARY = "00000000000000H"
STATIC_EXPIRATION_ITEMS_SHA256 = "a5d83028a070efd1b6303f50c9e8a065f69206ef202910584b4276105b765a18"
STATIC_RECIPIENT_SOURCE = (
    "tests/fixtures/fba/nonempty_coverage/shipment-details-expiration-v2.json",
    "49885891558349a12ac26d7fd0a28b9d5d50d47763aaf131ee02dcc67c486fc4",
    "$.data[0].ship_to_address",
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



def formal_tracking_field_view(shown: dict[str, object]) -> dict[str, object]:
    """Preserve the pre-task summary while comparing unchanged formal Field examples."""
    previous = historical_documentation_view(shown, "ShipmentDetails")
    row = previous["data"][0]
    assert row["tracking_number"] == PROTECTED_BEFORE_TRACKING_SUMMARY
    assert row["tracking_number"] == row["tracking_numbers"][0]["tracking_number"]
    row["tracking_number"] = ""
    payload = json.dumps(previous, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    assert hashlib.sha256(payload.encode()).hexdigest() == STATIC_FORMAL_FIELD_OUTPUT_SHA256
    return previous


def validate_shown(shown: dict[str, object]) -> dict[str, object]:
    """Replay the actual shipmentList envelope after exact public type checks."""
    wire = validate_output_structure(shown, schema.ShipmentDetails)
    assert shown == first(shown)
    assert shown["response_count"] == shown["total_count"] == 1
    assert len(shown["data"]) == 1
    wire["data"] = {"shipmentList": wire["data"]}
    parsed = schema.ShipmentDetails.model_validate(deepcopy(wire))
    assert parsed.model_dump() == shown
    assert json.loads(parsed.model_dump_json()) == shown
    assert parsed.model_dump(by_alias=True) == shown
    payload = json.dumps(historical_documentation_view(shown, "ShipmentDetails"), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    assert hashlib.sha256(payload.encode()).hexdigest() == STATIC_OUTPUT_SHA256
    return parsed


def test_method_has_google_sections_actual_arguments_and_official_link() -> None:
    method = FbaAPI.ShipmentDetails
    doc = inspect.getdoc(method)
    assert doc.startswith("查询STA货件详情。")
    assert "领星接口文档: FBA - FBA货件(STA).[查询货件详情]" in doc
    assert "https://apidoc.lingxing.com/new/api-docs/FBA/ShipmentDetailList/" in doc
    assert (
        doc.index("## Docs")
        < doc.index("Args:")
        < doc.index("Returns:")
        < doc.index("Examples:")
    )
    assert "fba.schema.ShipmentDetails:" in doc
    assert all(
        f"{name} (" in doc
        for name in inspect.signature(method).parameters
        if name != "self"
    )
    assert "提供STA计划ID和货件ID，或单独提供货件单号" in doc
    assert all(
        value not in doc
        for value in (":param ", "```", "****", "采集", "样本", "实测", "本次")
    )
    assert get_type_hints(method)["return"] is schema.ShipmentDetails
    assert not docstring_issues(
        doc,
        parameters=tuple(
            name for name in inspect.signature(method).parameters if name != "self"
        ),
        return_model="fba.schema.ShipmentDetails",
    )


def test_method_example_uses_paired_inbound_and_shipment_ids_and_complete_output() -> None:
    call, shown = documentation_example(FbaAPI.ShipmentDetails)
    validate_shown(shown)
    assert formal_tracking_field_view(shown)["data"] == schema.ShipmentDetails.model_fields["data"].examples[0]
    values = {keyword.arg: ast.literal_eval(keyword.value) for keyword in call.keywords}
    body = param.ShipmentDetails.model_validate_params(values)
    row = shown["data"][0]
    assert body == {
        "sid": values["sid"],
        "inboundPlanId": values["inbound_plan_id"],
        "shipmentIds": values["shipment_ids"],
    }
    assert len(body["shipmentIds"]) == 1
    assert row["item_count"] == 1 and len(row["items"]) == 1
    assert len(row["tracking_numbers"]) == 1
    assert row["tracking_numbers"][0]["tracking_number"]
    assert row["transport_code"] == "DPDX"
    assert row["ship_from_address"]["email"] == "Aaaaaa@aaaa.aa.ab"
    assert row["shipper_contact"] == {
        "shipper_name": "",
        "shipper_email": "",
        "shipper_phone": "",
    }


@pytest.mark.parametrize(
    "model",
    (*SCHEMA_MODELS, *SHARED_MODELS, param.ShipmentDetails),
    ids=lambda model: model.__module__ + "." + model.__name__,
)
def test_each_own_field_has_single_line_description_and_one_serializable_value(model: type[BaseModel]) -> None:
    hints = get_type_hints(model)
    for name in model.__annotations__:
        field = model.model_fields[name]
        assert name in hints
        assert field.description and "\n" not in field.description
        assert "\\n" not in field.description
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
    _, value = documentation_example(FbaAPI.ShipmentDetails)
    value = formal_tracking_field_view(value)
    for key in path:
        value = value[key]
    for name in model.__annotations__:
        if model is schema.ShipmentDetail and name == "items":
            selected = model.model_fields[name].examples[0]
            payload = json.dumps(selected, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
            assert hashlib.sha256(payload.encode()).hexdigest() == STATIC_EXPIRATION_ITEMS_SHA256
            continue
        expected = FIELD_VALUE_EXCEPTIONS.get((model, name), value[name])
        assert model.model_fields[name].examples == [expected]
    if model is not schema.ShipmentDetails:
        wire = validate_output_structure(value, model)
        assert model.model_validate(deepcopy(wire)).model_dump() == value


def test_address_and_reused_product_examples_are_complete_precise_model_outputs() -> None:
    for model in (schema.ShipmentDetailAddress, schema.StaPlanItem):
        record = {name: field.examples[0] for name, field in model.model_fields.items()}
        wire = validate_output_structure(record, model)
        assert model.model_validate(deepcopy(wire)).model_dump() == record
    assert schema.StaPlanItem.__mro__[:3] == SHARED_MODELS[::-1]


def test_independent_recipient_address_uses_one_complete_formal_source() -> None:
    selected = schema.ShipmentDetail.model_fields["ship_to_address"].examples
    assert selected == [RECIPIENT_ADDRESS]
    record = selected[0]
    wire = validate_output_structure(record, schema.ShipmentDetailAddress)
    assert schema.ShipmentDetailAddress.model_validate(deepcopy(wire)).model_dump() == record
    assert all(type(value) is str for value in record.values())
    assert record["address_line2"] == "Aaaaa Ai"
    assert record["email"] == record["phone"] == ""
    assert STATIC_RECIPIENT_SOURCE == (
        "tests/fixtures/fba/nonempty_coverage/shipment-details-expiration-v2.json",
        "49885891558349a12ac26d7fd0a28b9d5d50d47763aaf131ee02dcc67c486fc4",
        "$.data[0].ship_to_address",
    )
    _, shown = documentation_example(FbaAPI.ShipmentDetails)
    assert shown["data"][0]["ship_to_address"]["address_line2"] == ""
    assert schema.ShipmentDetails.model_fields["data"].examples[0][0]["ship_to_address"]["address_line2"] == ""
    validate_shown(shown)


@pytest.mark.parametrize("value", ("", 0, "未核验的地址行2"))
def test_empty_wrong_type_or_unsourced_recipient_line2_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
    value: int | str,
) -> None:
    field = schema.ShipmentDetail.model_fields["ship_to_address"]
    changed = deepcopy(field.examples)
    changed[0]["address_line2"] = value
    monkeypatch.setattr(field, "examples", changed)
    with pytest.raises(AssertionError):
        test_independent_recipient_address_uses_one_complete_formal_source()


def test_tracking_parent_and_child_use_the_same_nonempty_static_source() -> None:
    _, shown = documentation_example(FbaAPI.ShipmentDetails)
    tracking = shown["data"][0]["tracking_numbers"]
    assert len(tracking) == 1
    assert schema.ShipmentDetail.model_fields["tracking_numbers"].examples == [tracking]
    model = schema.ShipmentDetailTrackingNumber
    record = {name: field.examples[0] for name, field in model.model_fields.items()}
    assert record == tracking[0] == {
        "box_id": "FBA00AA0A0AAA000134",
        "tracking_number": "00000000000000H",
    }
    wire = validate_output_structure(record, model)
    assert model.model_validate(wire).model_dump() == record
    assert STATIC_SOURCE[0].endswith("shipment-details-tracking-one.json")
    assert len(STATIC_SOURCE[1]) == 64 and STATIC_SOURCE[2] == "$.data[0]"


def test_independent_nonempty_dates_preserve_the_complete_method_record() -> None:
    _, shown = documentation_example(FbaAPI.ShipmentDetails)
    row = shown["data"][0]
    for (model, name), value in FIELD_VALUE_EXCEPTIONS.items():
        assert model.model_fields[name].examples == [value]
    baseline_row = historical_documentation_view(shown, "ShipmentDetails")["data"][0]
    assert baseline_row["delivery_start_date"] == baseline_row["delivery_end_date"] == ""
    assert row["ship_to_address"]["address_line2"] == ""
    assert row["ship_to_address"]["email"] == row["ship_to_address"]["phone"] == ""
    assert row["tracking_number"] == PROTECTED_BEFORE_TRACKING_SUMMARY
    assert formal_tracking_field_view(shown)["data"][0]["tracking_number"] == ""
    selected_items = schema.ShipmentDetail.model_fields["items"].examples[0]
    assert len(selected_items) == 1 and selected_items[0]["expiration_date"] == "2035-09-29"
    assert selected_items[0]["item_qty"] == 200
    wire = validate_output_structure(selected_items[0], schema.StaPlanItem)
    assert schema.StaPlanItem.model_validate(wire).model_dump() == selected_items[0]
    assert row["items"][0]["expiration_date"] == ""
    validate_shown(shown)


def test_static_expiration_field_rejects_an_unsourced_valid_date(monkeypatch: pytest.MonkeyPatch) -> None:
    field = schema.ShipmentDetail.model_fields["items"]
    changed = deepcopy(field.examples)
    changed[0][0]["expiration_date"] = "2099-01-01"
    monkeypatch.setattr(field, "examples", changed)
    with pytest.raises(AssertionError):
        test_model_field_examples_match_complete_static_public_values(schema.ShipmentDetail, ("data", 0))


def test_parameter_examples_and_validators_document_both_exclusive_query_modes() -> None:
    fields = param.ShipmentDetails.model_fields
    sid = fields["sid"].examples[0]
    pair = {
        "sid": sid,
        "inbound_plan_id": fields["inbound_plan_id"].examples[0],
        "shipment_ids": fields["shipment_ids"].examples[0],
    }
    assert set(param.ShipmentDetails.model_validate_params(pair)) == {
        "sid", "inboundPlanId", "shipmentIds"
    }
    single = {
        "sid": sid,
        "shipment_confirmation_id": fields["shipment_confirmation_id"].examples[0],
    }
    assert set(param.ShipmentDetails.model_validate_params(single)) == {
        "sid", "shipmentConfirmationId"
    }
    from lingxingapi.fields import NonEmptyStrList

    assert get_type_hints(param.ShipmentDetails, include_extras=True)["shipment_ids"] == NonEmptyStrList | None
    assert fields["shipment_ids"].description
    normalized = param.ShipmentDetails.model_validate_params({**pair, "shipment_ids": (" A ", "A")})
    assert normalized["shipmentIds"] == ["A", "A"]
    assert inspect.getdoc(param.ShipmentDetails._validate_query_mode)
    assert inspect.getdoc(schema.ShipmentDetails._flatten_data)


def test_metadata_layout_and_fmt_boundaries_use_the_shared_source_gate() -> None:
    assert not model_source_issues(
        inspect.getsource(schema), {model.__name__ for model in SCHEMA_MODELS}
    )
    assert not model_source_issues(inspect.getsource(param), {"ShipmentDetails"})


def test_output_dictionary_fields_have_preceding_comments_and_indented_blocks() -> None:
    doc = inspect.getdoc(FbaAPI.ShipmentDetails)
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
        "contact_null",
        "contact_missing",
        "second_item",
        "second_shipment",
        "empty_tracking",
        "tracking_missing",
        "tracking_alias",
        "tracking_type",
        "second_tracking",
        "empty_email",
        "source_value",
        "count",
        "total",
    ],
)
def test_malformed_public_examples_cannot_pass_structure_or_display_contract(change: str) -> None:
    _, shown = documentation_example(FbaAPI.ShipmentDetails)
    row = shown["data"][0]
    if change == "missing":
        del row["tracking_number"]
    elif change == "extra":
        row["unmodeled"] = "extra"
    elif change == "alias":
        row["shipperContact"] = row.pop("shipper_contact")
    elif change == "integer_type":
        row["item_count"] = "1"
    elif change == "contact_null":
        row["shipper_contact"]["shipper_name"] = None
    elif change == "contact_missing":
        del row["shipper_contact"]["shipper_email"]
    elif change == "second_item":
        row["items"].append(deepcopy(row["items"][0]))
    elif change == "second_shipment":
        shown["data"].append(deepcopy(row))
    elif change == "empty_tracking":
        row["tracking_numbers"] = []
    elif change == "tracking_missing":
        del row["tracking_numbers"][0]["tracking_number"]
    elif change == "tracking_alias":
        row["tracking_numbers"][0]["boxId"] = row["tracking_numbers"][0].pop("box_id")
    elif change == "tracking_type":
        row["tracking_numbers"][0]["tracking_number"] = 123
    elif change == "second_tracking":
        row["tracking_numbers"].append(deepcopy(row["tracking_numbers"][0]))
    elif change == "empty_email":
        row["ship_from_address"]["email"] = ""
    elif change == "source_value":
        row["shipper_contact"]["shipper_email"] = "invented@example.invalid"
    elif change == "count":
        shown["response_count"] = 2
    elif change == "total":
        shown["total_count"] = 2
    with pytest.raises((AssertionError, ValueError, TypeError)):
        validate_shown(shown)
