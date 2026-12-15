"""Synthetic boundaries for the two approved receipt fields; no live sample claims."""
from __future__ import annotations

from typing import ClassVar
import datetime
import asyncio
from copy import deepcopy
import inspect
import json
from types import SimpleNamespace
from typing import get_type_hints
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError
from pydantic_core import PydanticUndefined

from lingxingapi.fba import schema
from lingxingapi.fba.api import FbaAPI
from lingxingapi.fields import StrOrNone2Blank
from response_contract import ContractError, validate_response


def synthetic_row() -> dict[str, object]:
    return {"unique_md5": "synthetic-md5", "unique_index": 0, "sid": 1, "sku": "synthetic-msku",
            "fnsku": "synthetic-fnsku", "product_name": "Synthetic product", "fba_shipment_id": "FBA123ABC",
            "fulfillment_center_id": "SYN1", "country": "GB", "quantity": 3,
            "received_date_report": "2026-09-03", "received_date": "2026-09-03T00:00:00+00:00",
            "received_date_locale": "2026-09-03T00:00:00+00:00", "received_date_timestamp": 1788364800,
            "new_source": 1}


def synthetic_response() -> dict[str, object]:
    return {"code": 0, "message": "synthetic", "error_details": [], "request_id": "synthetic",
            "response_time": "2026-10-21 00:00:00", "total": 1, "data": [synthetic_row()]}


def dedicated(raw: dict[str, object], **kwargs: object) -> schema.ShipmentReceiptRecords:
    from fba_shipment_receipt_records_contract import validate_shipment_receipt_records_response
    return validate_shipment_receipt_records_response(raw, **kwargs)


def test_synthetic_explicit_null_local_becomes_blank_in_all_dumps() -> None:
    raw = synthetic_response()
    raw["data"][0]["received_date_locale"] = None
    before = deepcopy(raw)
    parsed = schema.ShipmentReceiptRecords.model_validate(deepcopy(raw))
    assert parsed.data[0].received_time_local == ""
    for mode in ("python", "json"):
        for alias in (False, True):
            assert parsed.model_dump(mode=mode, by_alias=alias)["data"][0]["received_time_local"] == ""
            assert json.loads(parsed.model_dump_json(by_alias=alias))["data"][0]["received_time_local"] == ""
    assert raw == before


@pytest.mark.parametrize("wire", ["received_date_locale", "unique_index"])
def test_synthetic_missing_new_key_rejected_without_default(wire: str) -> None:
    raw = synthetic_row()
    raw.pop(wire)
    with pytest.raises(ValidationError) as caught:
        schema.ShipmentReceiptRecord.model_validate(raw)
    assert [(e["loc"], e["type"]) for e in caught.value.errors()] == [((wire,), "missing")]


@pytest.mark.parametrize("value", ["2026-09-03T00:00:00+00:00", "2026-09-03T00:00:00+08:00",
                                  "  unparsed local text  ", "not-a-date", ""])
def test_synthetic_strings_preserved_without_date_parsing_strip_or_timezone_correction(value: str) -> None:
    raw = synthetic_row()
    raw["received_date_locale"] = value
    parsed = schema.ShipmentReceiptRecord.model_validate(raw)
    assert type(parsed.received_time_local) is str and parsed.received_time_local == value
    assert parsed.received_time_utc == raw["received_date"]
    assert parsed.received_time_ts == raw["received_date_timestamp"]


@pytest.mark.parametrize("value,expected", [(0, 0), (3, 3), (-1, -1), ("3", 3), (3.0, 3), (True, 1)])
def test_synthetic_index_retains_plain_integer_schema_conversions(
    value: bool | float | int | str,
    expected: int,
) -> None:
    raw = synthetic_row()
    raw["unique_index"] = value
    actual = schema.ShipmentReceiptRecord.model_validate(raw).uid_idx
    assert type(actual) is int and actual == expected


@pytest.mark.parametrize("value", [None, "bad", 0.5, {}, []])
def test_synthetic_index_null_or_invalid_input_rejected_not_converted_to_zero(
    value: dict[str, object] | float | list[object] | str | None,
) -> None:
    raw = synthetic_row()
    raw["unique_index"] = value
    with pytest.raises(ValidationError):
        schema.ShipmentReceiptRecord.model_validate(raw)


@pytest.mark.parametrize("public,wire,expected_type", [("received_time_local", "received_date_locale", StrOrNone2Blank),
                                                     ("uid_idx", "unique_index", int)])
def test_exact_alias_required_type_and_no_default(public: str, wire: str, expected_type: type[object]) -> None:
    model = schema.ShipmentReceiptRecord
    field = model.model_fields[public]
    assert get_type_hints(model, include_extras=True)[public] == expected_type
    assert field.is_required() and field.default is PydanticUndefined and field.default_factory is None
    assert field.validation_alias == wire and field.alias is field.serialization_alias is None
    for mode in ("validation", "serialization"):
        for alias in (False, True):
            document = model.model_json_schema(mode=mode, by_alias=alias)
            key = wire if mode == "validation" and alias else public
            assert key in document["required"] and "default" not in document["properties"][key]


def test_joint_index_order_and_both_field_descriptions_are_explicit() -> None:
    model = schema.ShipmentReceiptRecord
    assert list(model.model_fields)[:2] == ["uid_md5", "uid_idx"]
    for field, other in (("uid_md5", "uid_idx"), ("uid_idx", "uid_md5")):
        description = model.model_fields[field].description
        assert other in description and "共同组成唯一索引" in description
    assert model.model_fields["uid_idx"].examples == [0]
    local = model.model_fields["received_time_local"]
    assert local.examples == ["2026-09-03T00:00:00+00:00"]
    assert "received_date_locale" in local.description and "中国" not in local.description


@pytest.mark.parametrize("ignored", [1, 0, None, "synthetic-other", {"synthetic_nested": True}])
def test_precise_record_input_ignore_keeps_original_new_source_and_all_rows(ignored: dict[str, bool] | int | str | None) -> None:
    raw = synthetic_response()
    raw["data"][0]["new_source"] = ignored
    raw["data"].append({**deepcopy(raw["data"][0]), "unique_index": 3})
    raw["total"] = 2
    before = deepcopy(raw)
    parsed = dedicated(raw)
    assert len(parsed.data) == parsed.response_count == parsed.total_count == 2
    assert [r.uid_idx for r in parsed.data] == [0, 3]
    assert raw == before and "new_source" in raw["data"][0]
    assert "new_source" not in schema.ShipmentReceiptRecord.model_fields
    with pytest.raises(ContractError):
        validate_response(deepcopy(raw), schema.ShipmentReceiptRecords)


@pytest.mark.parametrize("location", ["root-new-source", "other-row-field", "nested-new-source"])
def test_other_unknown_fields_or_paths_still_block(location: str) -> None:
    raw = synthetic_response()
    if location == "root-new-source":
        raw["new_source"] = 1
    elif location == "other-row-field":
        raw["data"][0]["other_unknown"] = 1
    else:
        raw["data"][0]["unexpected_object"] = {"new_source": 1}
    before = deepcopy(raw)
    with pytest.raises(ContractError):
        dedicated(raw)
    assert raw == before


def test_output_extra_new_source_and_wrong_endpoint_model_are_not_ignored() -> None:
    parsed = schema.ShipmentReceiptRecords.model_validate(synthetic_response())
    dumped = parsed.model_dump()
    dumped["data"][0]["new_source"] = 1
    with pytest.raises(ContractError):
        dedicated(dumped, direction="output")
    with pytest.raises(ContractError):
        dedicated(synthetic_response(), model=schema.Shipments)


def test_synthetic_null_response_time_does_not_require_two_parses_in_the_same_second(monkeypatch: pytest.MonkeyPatch) -> None:
    import datetime
    from lingxingapi import fields as response_fields
    class AdvancingClock:
        calls: ClassVar[int] = 0

        @classmethod
        def now(cls) -> datetime:
            cls.calls += 1
            return datetime.datetime(2026, 10, 21) + datetime.timedelta(seconds=cls.calls)

    monkeypatch.setattr(response_fields, "datetime", SimpleNamespace(datetime=AdvancingClock))
    raw = synthetic_response()
    raw["response_time"] = None
    before = deepcopy(raw)
    parsed = dedicated(raw)
    assert parsed.response_time in {"2026-10-21 00:00:01", "2026-10-21 00:00:02"}
    assert raw == before


def test_public_method_keeps_optional_date_position_and_original_request_body() -> None:
    assert inspect.signature(FbaAPI.ShipmentReceiptRecords).parameters["date"].default is None
    send = AsyncMock(return_value=synthetic_response())
    parsed = asyncio.run(FbaAPI.ShipmentReceiptRecords(SimpleNamespace(_request_with_sign=send), 1, "2026-09-03", shipment_ids="FBA123ABC"))
    send.assert_awaited_once_with("POST", "/erp/sc/data/fba_report/receivedInventory", body={"sid": 1, "event_date": "2026-09-03", "fba_shipment_id": ["FBA123ABC"]})
    assert parsed.data[0].uid_idx == 0 and parsed.data[0].received_time_local == "2026-09-03T00:00:00+00:00"


def test_method_documentation_has_complete_output_and_approved_field_semantics() -> None:
    from documentation_contract import validate_documentation
    shown = validate_documentation(FbaAPI.ShipmentReceiptRecords, schema.ShipmentReceiptRecords)
    assert shown["data"][0]["uid_idx"] == 0
    assert shown["data"][0]["received_time_local"] == "2026-09-03T00:00:00+00:00"
    assert len(shown["data"]) == 1 and len(shown["data"][0]) == 14
    doc = inspect.getdoc(FbaAPI.ShipmentReceiptRecords)
    assert "共同组成唯一索引" in doc and "中国" not in doc


def test_three_changed_fields_keep_documentation_metadata_order_and_separator() -> None:
    import ast
    from pathlib import Path
    source = Path(schema.__file__).read_text()
    model = next(node for node in ast.parse(source).body if isinstance(node, ast.ClassDef) and node.name == "ShipmentReceiptRecord")
    for node in model.body:
        if not isinstance(node, ast.AnnAssign) or node.target.id not in {"uid_md5", "uid_idx", "received_time_local"}:
            continue
        assert [kw.arg for kw in node.value.keywords] == ["description", "examples", "validation_alias"]
        segment = ast.get_source_segment(source, node)
        assert "# - - - - - - - - - -" in segment
        field = schema.ShipmentReceiptRecord.model_fields[node.target.id]
        assert "\n" not in field.description and "\\n" not in field.description
        assert len(field.examples) == 1
