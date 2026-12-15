"""Strict complete ShipmentTransports checks, using only invented input values."""

from __future__ import annotations

from typing import ClassVar
from typing import NoReturn
from pydantic import BaseModel
from copy import deepcopy
import datetime
import json

import pytest

from lingxingapi.fba import schema
from fba_shipment_transports_contract import validate_shipment_transports_response as validate
from response_contract import ContractError
from shipment_transports_helpers import FIELD_PAIRS, synthetic_response

ROOT_KEYS = ("code", "message", "errorDetails", "requestId", "responseTime", "data")
DATA_KEYS = ("inboundPlanId", "shipmentId", "transportVOList")


def assert_rejected(raw: dict[str, object], *, status: str="difference", **kwargs: object) -> ContractError:
    before = deepcopy(raw)
    with pytest.raises(ContractError) as caught:
        validate(raw, **kwargs)
    assert caught.value.status == status and raw == before
    assert "private-value-sentinel" not in str(caught.value)
    return caught.value


def test_complete_response_uses_the_registered_sdk_model_and_preserves_input() -> None:
    raw = synthetic_response()
    before = deepcopy(raw)
    parsed = validate(raw)
    assert type(parsed) is schema.ShipmentTransports and raw == before
    assert parsed.response_count == parsed.total_count == len(parsed.data) == 2


@pytest.mark.parametrize("location", ["root", "data", "first", "second"])
def test_unknown_keys_at_every_level_and_later_records_are_rejected_safely(location: str) -> None:
    raw = synthetic_response()
    target = {"root": raw, "data": raw["data"],
              "first": raw["data"]["transportVOList"][0],
              "second": raw["data"]["transportVOList"][1]}[location]
    target["private-key-sentinel"] = "private-value-sentinel"
    before = deepcopy(raw)
    with pytest.raises(ContractError) as caught:
        validate(raw)
    assert caught.value.status == "difference" and raw == before
    assert "private-key-sentinel" not in str(caught.value)
    assert "private-value-sentinel" not in str(caught.value)


@pytest.mark.parametrize("location,key", [
    *(("root", key) for key in ROOT_KEYS),
    *(("data", key) for key in DATA_KEYS),
    *(("second", wire) for _, wire in FIELD_PAIRS),
])
def test_every_required_wire_field_including_later_records_is_independently_required(
    location: str,
    key: str,
) -> None:
    raw = synthetic_response()
    target = {"root": raw, "data": raw["data"], "second": raw["data"]["transportVOList"][1]}[location]
    del target[key]
    assert_rejected(raw)


@pytest.mark.parametrize("public,wire", FIELD_PAIRS)
def test_public_names_cannot_replace_wire_validation_aliases(public: str, wire: str) -> None:
    raw = synthetic_response()
    row = raw["data"]["transportVOList"][1]
    row[public] = row.pop(wire)
    assert_rejected(raw)


@pytest.mark.parametrize("copy_key,primary", [("request_id", "requestId"), ("response_time", "responseTime")])
@pytest.mark.parametrize("value", ["private-value-sentinel", None, 0, False])
def test_optional_envelope_copies_must_match_complete_primary_type_and_value(
    copy_key: str,
    primary: str,
    value: bool | int | str | None,
) -> None:
    raw = synthetic_response()
    raw[copy_key] = value
    assert primary in raw
    assert_rejected(raw)


def test_optional_envelope_copies_can_be_absent_without_creating_new_sdk_fields() -> None:
    raw = synthetic_response()
    del raw["request_id"], raw["response_time"]
    result = validate(raw)
    assert result.request_id == raw["requestId"] and result.response_time == raw["responseTime"]


@pytest.mark.parametrize("key", ["inboundPlanId", "shipmentId"])
@pytest.mark.parametrize("value", [None, False, 0, [], {}])
def test_both_discarded_wrapper_identifiers_keep_the_string_schema(
    key: str,
    value: bool | dict[str, object] | int | list[object] | None,
) -> None:
    raw = synthetic_response()
    raw["data"][key] = value
    assert f"$.data.{key}" in str(assert_rejected(raw))


@pytest.mark.parametrize("value", [None, False, 0, "synthetic", {}])
def test_option_array_cannot_be_replaced_by_nonarray_shapes(
    value: bool | dict[str, object] | int | str | None,
) -> None:
    raw = synthetic_response()
    raw["data"]["transportVOList"] = value
    assert_rejected(raw)


@pytest.mark.parametrize("value", [None, False, "synthetic", {}])
def test_later_option_must_have_its_complete_object_structure(value: bool | dict[str, object] | str | None) -> None:
    raw = synthetic_response()
    raw["data"]["transportVOList"][1] = value
    assert_rejected(raw)


def test_unobserved_empty_options_remain_a_coverage_gap() -> None:
    assert_rejected(synthetic_response(0), status="coverage")


@pytest.mark.parametrize("code", [False, True, "0", "200", None, -1, 100, 0.0])
def test_noninteger_or_nonzero_business_codes_are_rejected_before_sdk_parsing(
    monkeypatch: pytest.MonkeyPatch,
    code: bool | float | int | str | None,
) -> None:
    calls = []

    def parse(cls, value: object, **kwargs: object) -> NoReturn:
        calls.append(value)
        raise AssertionError("private-value-sentinel")

    monkeypatch.setattr(schema.ShipmentTransports, "model_validate", classmethod(parse))
    raw = synthetic_response()
    raw.update(code=code, data=None)
    assert "$.code" in str(assert_rejected(raw)) and calls == []


@pytest.mark.parametrize("value", [None, "", "  synthetic-only  ", "synthetic@example.invalid"])
def test_synthetic_nullable_alias_uses_the_approved_helper_without_claiming_live_null_coverage(value: str | None) -> None:
    raw = synthetic_response()
    raw["data"]["transportVOList"][1]["alphaAliasName"] = value
    parsed = validate(raw)
    assert type(parsed.data[1].transport_alias) is str
    assert parsed.data[1].transport_alias == ("" if value is None else value)


@pytest.mark.parametrize("errors", [None, [], ["synthetic"], [{"synthetic": [0, False, None, "value"]}]])
def test_error_details_keep_all_opaque_standard_json_and_actual_response_v2_adjustments(
    errors: list[dict[str, list[bool | int | str | None]] | str] | None,
) -> None:
    raw = synthetic_response()
    raw["errorDetails"] = errors
    assert validate(raw).errors == ([] if errors is None else errors)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), {0: "synthetic"}, b"synthetic"])
def test_opaque_errors_cannot_hide_nonstandard_json(value: bytes | dict[int, str] | float) -> None:
    raw = synthetic_response()
    raw["errorDetails"] = [value]
    with pytest.raises(ContractError) as caught:
        validate(raw)
    assert caught.value.status == "difference"


@pytest.mark.parametrize("wire,copy_key,public,expected", [
    ("message", None, "message", "success"),
    ("requestId", "request_id", "request_id", ""),
    ("responseTime", "response_time", "response_time", "2001-05-07 12:35:01"),
])
def test_nullable_metadata_keeps_base_mro_semantics_and_allows_advancing_schema_clock(
    monkeypatch: pytest.MonkeyPatch,
    wire: str,
    copy_key: str | None,
    public: str,
    expected: str,
) -> None:
    from lingxingapi import fields as response_fields
    class AdvancingDateTime(datetime.datetime):
        calls: ClassVar[int] = 0

        @classmethod
        def now(cls, tz: datetime.tzinfo | None=None) -> datetime.datetime:
            result = cls(2001, 5, 7, 12, 35, cls.calls, tzinfo=tz)
            cls.calls += 1
            return result

    monkeypatch.setattr(response_fields.datetime, "datetime", AdvancingDateTime)
    raw = synthetic_response()
    raw[wire] = None
    if copy_key:
        raw[copy_key] = None
    assert getattr(validate(raw), public) == expected
    assert AdvancingDateTime.calls == (3 if wire == "responseTime" else 0)


@pytest.mark.parametrize("value", [None, False, 123, "private-value-sentinel", "2001-05-07T12:35:01", "2001-05-07 12:35:03"])
def test_generated_time_cannot_change_type_format_or_escape_the_real_schema_clock_window(
    monkeypatch: pytest.MonkeyPatch,
    value: bool | int | str | None,
) -> None:
    from lingxingapi import fields as response_fields
    class AdvancingDateTime(datetime.datetime):
        calls: ClassVar[int] = 0

        @classmethod
        def now(cls, tz: datetime.tzinfo | None=None) -> datetime.datetime:
            result = cls(2001, 5, 7, 12, 35, cls.calls, tzinfo=tz)
            cls.calls += 1
            return result

    monkeypatch.setattr(response_fields.datetime, "datetime", AdvancingDateTime)
    original = schema.ShipmentTransports.model_validate

    def parse(cls, raw: object, **kwargs: object) -> schema.ShipmentTransports:
        result = original(raw, **kwargs)
        result.response_time = value
        return result

    monkeypatch.setattr(schema.ShipmentTransports, "model_validate", classmethod(parse))
    raw = synthetic_response()
    raw["responseTime"] = raw["response_time"] = None
    assert "$.response_time" in str(assert_rejected(raw))


@pytest.mark.parametrize("mutate_object", [False, True])
def test_accepted_generated_time_is_frozen_for_every_subsequent_dump(
    monkeypatch: pytest.MonkeyPatch,
    mutate_object: bool,
) -> None:
    from lingxingapi import fields as response_fields
    class AdvancingDateTime(datetime.datetime):
        calls: ClassVar[int] = 0

        @classmethod
        def now(cls, tz: datetime.tzinfo | None=None) -> datetime.datetime:
            result = cls(2001, 5, 7, 12, 35, cls.calls, tzinfo=tz)
            cls.calls += 1
            return result

    monkeypatch.setattr(response_fields.datetime, "datetime", AdvancingDateTime)
    original = schema.ShipmentTransports.model_dump

    def dump(self, **kwargs: object) -> dict[str, object]:
        result = original(self, **kwargs)
        if mutate_object:
            self.response_time = "2001-05-07 12:35:02"
        result["response_time"] = "2001-05-07 12:35:02"
        return result

    monkeypatch.setattr(schema.ShipmentTransports, "model_dump", dump)
    raw = synthetic_response()
    raw["responseTime"] = raw["response_time"] = None
    assert_rejected(raw)


@pytest.mark.parametrize("extra", [False, True])
def test_sdk_receives_the_entire_untouched_response_including_unknown_fields_on_a_deepcopy(
    monkeypatch: pytest.MonkeyPatch,
    extra: bool,
) -> None:
    raw, seen = synthetic_response(), []
    if extra:
        raw["data"]["transportVOList"][1]["private-key-sentinel"] = "private-value-sentinel"
    before = deepcopy(raw)
    original = schema.ShipmentTransports.model_validate

    def parse(cls, value: object, **kwargs: object) -> schema.ShipmentTransports:
        assert value == before and value is not raw and kwargs == {}
        assert value["data"]["transportVOList"][1] is not raw["data"]["transportVOList"][1]
        seen.append(deepcopy(value))
        return original(value, **kwargs)

    monkeypatch.setattr(schema.ShipmentTransports, "model_validate", classmethod(parse))
    assert_rejected(raw) if extra else validate(raw)
    assert seen == [before] and raw == before


def test_record_order_duplicates_and_multiplicity_are_retained() -> None:
    raw = synthetic_response()
    rows = raw["data"]["transportVOList"]
    rows.append(deepcopy(rows[0]))
    parsed = validate(raw)
    assert parsed.response_count == parsed.total_count == len(rows) == 3
    assert parsed.data[0] == parsed.data[-1] and parsed.data[0] != parsed.data[1]


@pytest.mark.parametrize("corruption", [
    "code", "message", "errors", "request_id", "response_time", "response_count", "total_count",
    "count_bool", "total_bool", "data_type", "row_type", "row_value", "row_missing", "row_order", "row_empty",
])
def test_parsed_corruption_of_all_metadata_later_rows_types_values_order_and_counts_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
    corruption: str,
) -> None:
    original = schema.ShipmentTransports.model_validate

    def parse(cls, value: object, **kwargs: object) -> schema.ShipmentTransports:
        parsed = original(value, **kwargs)
        if corruption in {"code", "response_count", "total_count"}:
            setattr(parsed, corruption, 99)
        elif corruption in {"message", "request_id", "response_time"}:
            setattr(parsed, corruption, "private-value-sentinel")
        elif corruption == "errors":
            parsed.errors = ["private-value-sentinel"]
        elif corruption == "count_bool":
            parsed.response_count = True
        elif corruption == "total_bool":
            parsed.total_count = True
        elif corruption == "data_type":
            parsed.data = tuple(parsed.data)
        elif corruption == "row_type":
            parsed.data[1] = parsed.data[1].model_dump()
        elif corruption == "row_value":
            parsed.data[1].transport_alias = "private-value-sentinel"
        elif corruption == "row_missing":
            delattr(parsed.data[1], "transport_alias")
        elif corruption == "row_order":
            parsed.data.reverse()
        elif corruption == "row_empty":
            parsed.data = []
        return parsed

    monkeypatch.setattr(schema.ShipmentTransports, "model_validate", classmethod(parse))
    assert_rejected(synthetic_response())


@pytest.mark.parametrize("public,wire", FIELD_PAIRS)
def test_every_later_parsed_transport_field_is_compared_to_the_independent_schema(
    monkeypatch: pytest.MonkeyPatch,
    public: str,
    wire: str,
) -> None:
    original = schema.ShipmentTransports.model_validate

    def parse(cls, value: object, **kwargs: object) -> schema.ShipmentTransports:
        result = original(value, **kwargs)
        setattr(result.data[1], public, "private-value-sentinel")
        return result

    monkeypatch.setattr(schema.ShipmentTransports, "model_validate", classmethod(parse))
    assert_rejected(synthetic_response())


@pytest.mark.parametrize("by_alias", [False, True])
@pytest.mark.parametrize("mode", ["python", "json"])
@pytest.mark.parametrize("corruption", [
    "missing", "extra", "wire_alias", "metadata", "errors_null", "count_bool",
    "later_value", "later_type", "row_order", "row_empty", "nan", "root_null",
])
def test_all_four_dump_modes_check_complete_types_values_aliases_counts_and_later_rows(
    monkeypatch: pytest.MonkeyPatch,
    by_alias: bool,
    mode: str,
    corruption: str,
) -> None:
    original = schema.ShipmentTransports.model_dump

    def dump(self, **kwargs: object) -> dict[str, object]:
        value = original(self, **kwargs)
        if kwargs.get("by_alias", False) != by_alias or kwargs.get("mode", "python") != mode:
            return value
        row = value["data"][1]
        if corruption == "missing":
            del row["transport_alias"]
        elif corruption == "extra":
            row["private-key-sentinel"] = "private-value-sentinel"
        elif corruption == "wire_alias":
            row["alphaAliasName"] = row.pop("transport_alias")
        elif corruption == "metadata":
            value["request_id"] = "private-value-sentinel"
        elif corruption == "errors_null":
            value["errors"] = None
        elif corruption == "count_bool":
            value["response_count"] = True
        elif corruption == "later_value":
            row["transport_alias"] = "private-value-sentinel"
        elif corruption == "later_type":
            row["transport_alias"] = None
        elif corruption == "row_order":
            value["data"].reverse()
        elif corruption == "row_empty":
            value["data"] = []
        elif corruption == "nan":
            value["errors"] = [float("nan")]
        elif corruption == "root_null":
            return None
        return value

    monkeypatch.setattr(schema.ShipmentTransports, "model_dump", dump)
    assert_rejected(synthetic_response(), status="coverage" if corruption == "row_empty" else "difference")


@pytest.mark.parametrize("by_alias", [False, True])
def test_json_text_dump_is_checked_independently_of_python_and_json_mode_dicts(
    monkeypatch: pytest.MonkeyPatch,
    by_alias: bool,
) -> None:
    original = schema.ShipmentTransports.model_dump_json

    def dump(self, **kwargs: object) -> str:
        value = json.loads(original(self, **kwargs))
        if kwargs.get("by_alias", False) == by_alias:
            value["data"][1]["transport_alias"] = "private-value-sentinel"
        return json.dumps(value)

    monkeypatch.setattr(schema.ShipmentTransports, "model_dump_json", dump)
    assert_rejected(synthetic_response())


@pytest.mark.parametrize("operation", ["model_validate", "model_dump", "model_dump_json"])
def test_unexpected_sdk_exceptions_have_safe_diagnostics(
    operation: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail(*args: object, **kwargs: object) -> NoReturn:
        raise RuntimeError("private-value-sentinel")

    monkeypatch.setattr(schema.ShipmentTransports, operation, fail)
    assert "RuntimeError" in str(assert_rejected(synthetic_response()))


@pytest.mark.parametrize("model", [schema.ResponseV2, schema.ShipmentTransport, None])
def test_entrypoint_rejects_other_models(model: type[BaseModel] | None) -> None:
    assert_rejected(synthetic_response(), model=model, status="input_error")


def test_response_subclasses_cannot_expand_the_registered_contract() -> None:
    class SyntheticOnlyTransports(schema.ShipmentTransports):
        pass

    assert_rejected(synthetic_response(), model=SyntheticOnlyTransports, status="input_error")


@pytest.mark.parametrize("scenario", ["empty_expected", "synthetic-only", "", False, 0, []])
def test_entrypoint_has_no_scenario_exceptions(scenario: bool | int | list[object] | str) -> None:
    assert_rejected(synthetic_response(), scenario=scenario, status="input_error")


@pytest.mark.parametrize("raw", [None, [], "synthetic", False, 0])
def test_entrypoint_requires_a_json_object(raw: bool | int | list[object] | str | None) -> None:
    assert_rejected(raw)
