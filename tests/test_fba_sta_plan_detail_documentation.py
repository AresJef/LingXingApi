"""Static detail documentation uses traceable public output without live fixture reads."""

from __future__ import annotations

from lingxingapi.base.api import _JSONValue
from typing import IO
from typing import NoReturn
from pydantic import BaseModel
import ast
from copy import deepcopy
import hashlib
import inspect
import json
from pathlib import Path
import re
from typing import get_type_hints

import pytest

from documentation_contract import documentation_example, validate_output_structure
from fba_sta_plan_detail_contract import validate_sta_plan_detail_response
from lingxingapi.fba import param, schema
from lingxingapi.fba.api import FbaAPI

MODELS = (
    schema.StaPlanShipment,
    schema.StaPlanAddress,
    schema.StaPlanDetail,
    schema.StaPlanDetailData,
)
STATIC_SOURCES = {
    "method": (
        "tests/fixtures/fba/sta/sta_plan_detail-known-05-shipped.json",
        "7de8265701b8e8bf4dc6aaf11abd960b8e4576d7db930d7e3fd0c118cf251750",
    ),
    "plan_name": (
        "tests/fixtures/fba/sta/sta_plan_detail-known-08-active.json",
        "2f329ac20a2b4202045efb63bcd70874ba66696115a52a76f333e8e56e910d3c",
    ),
    "items": (
        "tests/fixtures/fba/sta/sta_plan_detail-known-04-shipped.json",
        "701a41ac4792a455e46ab07f6c1ded536e0a3c568de2ff3e04ddcae1a726a3c4",
    ),
}
STATIC_OUTPUT_SHA256 = "e5b650d3fc2989f6f0e3f496d9a2900b8820cae457acd86cb0b148e6645833b2"
STATIC_ITEMS_SHA256 = "44473be158e422b4214152e3086770b726be046ea92029a402811c841da5459c"


@pytest.fixture(autouse=True)
def no_mutable_or_private_data_reads(monkeypatch: pytest.MonkeyPatch) -> None:
    original = Path.open

    def guarded(path: Path, *args: object, **kwargs: object) -> IO[bytes] | IO[str]:
        if {"data_raw", "data_pass", "fixtures", "verification"}.intersection(path.parts):
            raise AssertionError("Static documentation must not read mutable or private evidence")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded)


def first(value: _JSONValue) -> _JSONValue:
    if type(value) is dict:
        return {key: first(child) for key, child in value.items()}
    if type(value) is list:
        return [first(child) for child in value[:1]]
    return value


def digest(value: dict[str, object]) -> str:
    payload = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()


def wire(model: type[BaseModel], shown: dict[str, object]) -> dict[str, object]:
    """Retain the shared test helper with exact public keys and output type checks."""
    return validate_output_structure(shown, model)


def validate_shown(shown: dict[str, object]) -> schema.StaPlanDetailData:
    raw = validate_output_structure(shown, schema.StaPlanDetailData)
    assert shown == first(shown)
    assert shown["response_count"] == shown["total_count"] == 1
    raw.pop("response_count")
    raw.pop("total")
    parsed = validate_sta_plan_detail_response(raw)
    assert parsed.model_dump() == shown
    assert json.loads(parsed.model_dump_json()) == shown
    assert digest(shown) == STATIC_OUTPUT_SHA256
    return parsed


def check_method_example() -> dict[str, object]:
    call, shown = documentation_example(FbaAPI.StaPlanDetail)
    validate_shown(shown)
    values = {item.arg: ast.literal_eval(item.value) for item in call.keywords}
    body = param.StaID.model_validate_params(values)
    assert body == {"sid": 1131, "inboundPlanId": shown["data"]["inbound_plan_id"]}
    assert get_type_hints(FbaAPI.StaPlanDetail)["return"] is schema.StaPlanDetailData
    return shown


def test_method_has_documented_arguments_server_boundary_and_real_object_counts() -> None:
    doc = inspect.getdoc(FbaAPI.StaPlanDetail)
    assert "https://apidoc.lingxing.com/new/api-docs/FBA/StaTaskDetail/" in doc
    assert doc.index("Args:") < doc.index("Returns:") < doc.index("Examples:")
    assert "计划不存在或不属于指定店铺时，接口报错" in doc and "不分页" in doc
    assert all(f"{name} (" in doc for name in inspect.signature(FbaAPI.StaPlanDetail).parameters if name != "self")
    assert all(text not in doc for text in (":param ", "****", "实测", "采集", "```"))
    check_method_example()


def test_information_rich_complete_record_and_independent_field_sources_are_static() -> None:
    shown = check_method_example()
    row = shown["data"]
    assert row["shipment_address"]["address_line2"]
    assert row["shipment_address"]["email"]
    assert len(row["shipments"]) == len(row["items"]) == 1
    shipment = row["shipments"][0]
    assert shipment["pick_up_id"] and shipment["freight_bill_number"]
    assert shipment["shipment_status"] == row["status"] == "SHIPPED"
    assert schema.StaPlanShipment.model_fields["shipment_status"].examples == [shipment["shipment_status"]]
    assert schema.StaPlanDetailData.model_fields["data"].examples == [row]
    assert schema.StaPlanDetail.model_fields["plan_name"].examples == ["00000000,000aa-0示-示称"]
    assert digest(schema.StaPlanDetail.model_fields["items"].examples[0]) == STATIC_ITEMS_SHA256
    assert schema.StaPlanDetail.model_fields["items"].examples[0][0]["expiration_date"]
    assert row["plan_name"] == "" and row["items"][0]["expiration_date"] == ""
    assert set(STATIC_SOURCES) == {"method", "plan_name", "items"}
    for path, sha256 in STATIC_SOURCES.values():
        assert path.startswith("tests/fixtures/fba/sta/sta_plan_detail-")
        assert re.fullmatch(r"[0-9a-f]{64}", sha256)


@pytest.mark.parametrize("model", MODELS, ids=lambda model: model.__name__)
def test_every_own_field_has_description_and_one_complete_json_example(model: type[BaseModel]) -> None:
    for name in model.__annotations__:
        field = model.model_fields[name]
        assert field.description and "\n" not in field.description and "\\n" not in field.description
        assert type(field.examples) is list and len(field.examples) == 1
        assert field.examples == first(field.examples)
        json.dumps(field.examples, allow_nan=False)
    shown = {name: deepcopy(field.examples[0]) for name, field in model.model_fields.items() if name in model.__annotations__}
    if model is schema.StaPlanDetailData:
        assert type(shown["data"]) is dict
    else:
        wire = validate_output_structure(shown, model)
        assert model.model_validate(wire).model_dump() == shown


def test_static_method_example_does_not_read_mutable_fixture_files(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError("Static documentation must not read fixtures")
    monkeypatch.setattr(Path, "read_bytes", forbidden)
    check_method_example()


@pytest.mark.parametrize("change", ["missing", "extra", "alias", "type", "source_value", "empty_freight", "second_item", "second_shipment", "count", "total"])
def test_malformed_or_unsourced_public_examples_are_rejected(change: str) -> None:
    _, shown = documentation_example(FbaAPI.StaPlanDetail)
    row = shown["data"]
    if change == "missing":
        del row["plan_name"]
    elif change == "extra":
        row["unmodeled"] = "extra"
    elif change == "alias":
        row["planName"] = row.pop("plan_name")
    elif change == "type":
        row["position_type"] = 2
    elif change == "source_value":
        row["shipment_address"]["email"] = "invented@example.invalid"
    elif change == "empty_freight":
        row["shipments"][0]["freight_bill_number"] = ""
    elif change == "second_item":
        row["items"].append(deepcopy(row["items"][0]))
    elif change == "second_shipment":
        row["shipments"].append(deepcopy(row["shipments"][0]))
    elif change == "count":
        shown["response_count"] = 2
    elif change == "total":
        shown["total_count"] = 2
    with pytest.raises((AssertionError, ValueError, TypeError)):
        validate_shown(shown)
