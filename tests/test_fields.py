"""共享字段的输入、序列化和响应结构契约。"""

import json
import math
from collections import UserDict
from decimal import Decimal
from enum import Enum, IntEnum, StrEnum
from typing import Annotated, Any, get_args

import pytest
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    field_serializer,
)
from response_contract import contract_issues

from lingxingapi import errors, fields
from lingxingapi.base.param import Parameter
from lingxingapi.base.schema import (
    AttachmentFile,
    BaseResponse,
    CustomField,
    FlattenDataList,
    FlattenDataRecords,
    ResponseResult,
    ResponseV2,
    SpuProductAttribute,
    TagInfo,
)

NUMBERS = (
    fields.NonBoolInt,
    fields.NonBoolNonNegativeInt,
    fields.NonNegativeFloat,
    fields.FiniteNumber,
    fields.FiniteNumberOrStr,
)


@pytest.mark.parametrize("annotation", NUMBERS)
@pytest.mark.parametrize("strict", [None, True, False])
@pytest.mark.parametrize("json_input", [True, False])
def test_numeric_inputs(annotation, strict, json_input):
    adapter = TypeAdapter(annotation | None)

    def validate(value):
        if json_input:
            return adapter.validate_json(json.dumps(value), strict=strict)
        return adapter.validate_python(value, strict=strict)

    assert validate(None) is None
    for value in (
        True,
        False,
        math.nan,
        math.inf,
        -math.inf,
        {},
        [],
        " NaN ",
        "+nan",
        "-NaN",
        "inf",
        "+inf",
        "-inf",
        "infinity",
        "+INFINITY",
        "-Infinity",
    ):
        with pytest.raises(ValidationError):
            validate(value)
    for value in (0, 1, 10001):
        assert validate(value) == value
    if annotation in (fields.NonBoolNonNegativeInt, fields.NonNegativeFloat):
        with pytest.raises(ValidationError):
            validate(-2)
    else:
        assert validate(-2) == -2
    if annotation == fields.FiniteNumberOrStr:
        for text in ("USD", "12.34", "-1.50", "info", "infinite", "true", "yes", "", "1", "0"):
            assert validate(text) == text
    elif strict:
        with pytest.raises(ValidationError):
            validate("10001")
    else:
        assert validate("10001") == 10001
        assert validate("0") == 0
        if annotation == fields.FiniteNumber:
            assert validate("-1.5") == -1.5
        if annotation == fields.NonBoolInt:
            assert validate("-2") == -2


@pytest.mark.parametrize("annotation", NUMBERS)
@pytest.mark.parametrize("scope", ["model", "field", "default"])
def test_strict_scope(annotation, scope):
    class Model(BaseModel):
        model_config = ConfigDict(strict=scope == "model")
        value: annotation = Field(strict=True) if scope == "field" else Field()

    for validate in (
        Model.model_validate,
        lambda v: Model.model_validate_json(json.dumps(v)),
    ):
        assert validate({"value": 1}).value == 1
        with pytest.raises(ValidationError):
            validate({"value": True})
        if annotation == fields.FiniteNumberOrStr:
            assert validate({"value": "2"}).value == "2"
        elif scope == "default":
            assert validate({"value": "2"}).value == 2
        else:
            with pytest.raises(ValidationError):
                validate({"value": "2"})


class NumberParameter(Parameter):
    value: fields.FiniteNumberOrStr


class NumericValue(Enum):
    FALSE = False
    TRUE = True
    NAN = math.nan
    INF = math.inf
    NEG_INF = -math.inf
    TEXT_NAN = "nan"
    TEXT_INF = "\x1c-Infinity\x1f"
    FRACTION = 1.5
    INTEGER = 5
    NEGATIVE = -5
    TOO_LARGE = 11


class IntegerValue(IntEnum):
    FIVE = 5


@pytest.mark.parametrize("annotation", NUMBERS)
@pytest.mark.parametrize("strict", [None, False, True])
def test_numeric_enum_boundaries(annotation, strict):
    adapter = TypeAdapter(annotation | None)

    def validate(value):
        return adapter.validate_python(value, strict=strict)

    for member in (
        NumericValue.FALSE,
        NumericValue.TRUE,
        NumericValue.NAN,
        NumericValue.INF,
        NumericValue.NEG_INF,
        NumericValue.TEXT_NAN,
        NumericValue.TEXT_INF,
    ):
        with pytest.raises(ValidationError):
            validate(member)

    assert validate(None) is None
    result = validate(IntegerValue.FIVE)
    assert result == 5
    assert type(result) is (float if annotation == fields.NonNegativeFloat else int)
    accepted = {}
    if not strict:
        if annotation == fields.NonBoolNonNegativeInt:
            accepted = {NumericValue.INTEGER: 5}
        elif annotation == fields.NonBoolInt:
            accepted = {NumericValue.INTEGER: 5, NumericValue.NEGATIVE: -5}
        elif annotation == fields.FiniteNumber:
            accepted = {NumericValue.INTEGER: 5, NumericValue.NEGATIVE: -5, NumericValue.FRACTION: 1.5}
        elif annotation == fields.FiniteNumberOrStr:
            accepted = {NumericValue.INTEGER: "5", NumericValue.NEGATIVE: "-5", NumericValue.FRACTION: "1.5"}
    for member in (NumericValue.INTEGER, NumericValue.NEGATIVE, NumericValue.FRACTION):
        if member not in accepted:
            with pytest.raises(ValidationError):
                validate(member)
        else:
            result = validate(member)
            assert type(result) is type(accepted[member])
            assert result == accepted[member]


@pytest.mark.parametrize("strict", [None, False, True])
def test_bounded_enum_and_nullable_schema(strict):
    adapter = TypeAdapter(Annotated[int, Field(le=10), fields.NonBool] | None)
    for mode in ("validation", "serialization"):
        assert adapter.json_schema(mode=mode) == {
            "anyOf": [{"type": "integer", "maximum": 10}, {"type": "null"}]
        }
    for member in (NumericValue.TRUE, NumericValue.TOO_LARGE):
        with pytest.raises(ValidationError):
            adapter.validate_python(member, strict=strict)
        with pytest.raises(ValidationError):
            adapter.validate_json(json.dumps(member.value), strict=strict)
    assert adapter.validate_json("null", strict=strict) is None
    assert adapter.validate_json("-5", strict=strict) == -5


class TextValue(Enum):
    INFINITY = "+inf"
    NAN = "NaN"
    CURRENCY = "USD"
    PRICE = "12.34"


class StringValue(StrEnum):
    INFINITY = "-Infinity"
    PRICE = "-1.50"


class Indexed:
    def __index__(self):
        return 1


class Floatable:
    def __float__(self):
        return 1.0


class Intable:
    def __int__(self):
        return 1


@pytest.mark.parametrize("protocol", [Indexed, Floatable, Intable])
@pytest.mark.parametrize("annotation", NUMBERS)
@pytest.mark.parametrize("strict", [None, False, True])
@pytest.mark.parametrize("nullable", [False, True])
def test_enum_before_numeric_protocols(protocol, annotation, strict, nullable):
    class Wrapped(protocol, Enum):
        OFF = False
        ON = True
        NAN = math.nan
        INF = math.inf
        NEG_INF = -math.inf
        TEXT_NAN = "nan"
        TEXT_INF = " \x1c+Infinity "
        PRICE = Decimal("1.5")

    class Text(protocol, StrEnum):
        NAN = "\x1d-NaN"
        INF = "+Inf\x1e"

    class Floating(protocol, float, Enum):
        NAN = math.nan
        INF = math.inf

    adapter = TypeAdapter(annotation | None if nullable else annotation)
    for member in (*Wrapped, *Text, *Floating):
        with pytest.raises(ValidationError):
            adapter.validate_python(member, strict=strict)


@pytest.mark.parametrize("strict", [None, False, True])
@pytest.mark.parametrize("annotation", NUMBERS)
def test_enum_text_and_decimal_contract(annotation, strict):
    class Code(Indexed, Enum):
        USD = "USD"
        PRICE = "12.5"

    class Amount(Enum):
        PRICE = Decimal("1.5")

    adapter = TypeAdapter(annotation)
    for member in Code:
        if annotation == fields.FiniteNumberOrStr and not strict:
            assert adapter.validate_python(member, strict=strict) == member.value
        else:
            with pytest.raises(ValidationError):
                adapter.validate_python(member, strict=strict)
    with pytest.raises(ValidationError):
        adapter.validate_python(Amount.PRICE, strict=strict)
    if annotation in (fields.NonBoolInt, fields.NonBoolNonNegativeInt):
        if strict:
            with pytest.raises(ValidationError):
                adapter.validate_python(Decimal("5"), strict=strict)
        else:
            assert adapter.validate_python(Decimal("5"), strict=strict) == 5
    else:
        assert adapter.validate_python(Amount.PRICE.value, strict=strict) == 1.5


class NumericProtocols:
    def __index__(self):
        pytest.fail("unexpected __index__")

    def __float__(self):
        pytest.fail("unexpected __float__")

    def __int__(self):
        pytest.fail("unexpected __int__")


class Label(NumericProtocols, StrEnum):
    SIZE = "20"
    PRICE = "12.5"
    USD = "USD"
    NAN = "nan"
    SIGNED_NAN = "\x1d-NaN"
    INF = " \x1c+Infinity "


class LegacyLabel(NumericProtocols, str, Enum):
    SIZE = "20"
    PRICE = "12.5"
    USD = "USD"
    NAN = "nan"
    SIGNED_NAN = "\x1d-NaN"
    INF = " \x1c+Infinity "


class FloatingValue(NumericProtocols, float, Enum):
    ONE = 1.0
    FRACTION = 1.5
    NAN = math.nan
    INF = math.inf


class PlainValue(NumericProtocols, Enum):
    FIVE = 5
    USD = "USD"


@pytest.mark.parametrize("annotation", [*NUMBERS, Annotated[int, Field(le=10), fields.NonBool]])
@pytest.mark.parametrize("scope", ["default", "field", "nullable_field", "model", "annotated"])
def test_enum_strict_overrides(annotation, scope):
    primitive = annotation
    if scope == "annotated":
        source, *constraints, marker = get_args(annotation)
        annotation = Annotated[source, *constraints, Field(strict=True), marker]
    elif scope == "nullable_field":
        annotation = annotation | None

    class Model(BaseModel):
        model_config = ConfigDict(strict=scope == "model")
        value: annotation = Field(strict=True) if scope in ("field", "nullable_field") else Field()

    def validate(value, strict):
        return Model.model_validate({"value": value}, strict=strict).value

    for strict in (None, True, False):
        for member in (*Label, *LegacyLabel, *FloatingValue, IntegerValue.FIVE):
            try:
                expected = validate(member.value, strict)
            except ValidationError:
                with pytest.raises(ValidationError):
                    validate(member, strict)
            else:
                result = validate(member, strict)
                assert type(result) is type(expected)
                assert result == expected
        accepted = {}
        if strict is False or (strict is None and scope == "default"):
            if primitive == fields.FiniteNumberOrStr:
                accepted = {
                    NumericValue.INTEGER: "5",
                    NumericValue.FRACTION: "1.5",
                    TextValue.CURRENCY: "USD",
                    PlainValue.FIVE: "5",
                    PlainValue.USD: "USD",
                }
            elif primitive != fields.NonNegativeFloat:
                accepted = {NumericValue.INTEGER: 5, PlainValue.FIVE: 5}
                if primitive == fields.FiniteNumber:
                    accepted[NumericValue.FRACTION] = 1.5
        for member in (NumericValue.INTEGER, NumericValue.FRACTION, TextValue.CURRENCY, *PlainValue):
            if member in accepted:
                result = validate(member, strict)
                assert type(result) is type(accepted[member])
                assert result == accepted[member]
            else:
                with pytest.raises(ValidationError):
                    validate(member, strict)


class TextSubclass(str):
    pass


@pytest.mark.parametrize("strict", [None, False, True])
def test_number_converted_text(strict):
    for value in (
        b"nan",
        b" +Infinity ",
        bytearray(b"-inf"),
        memoryview(b"nan"),
        TextValue.INFINITY,
        TextValue.NAN,
        StringValue.INFINITY,
        TextSubclass("+nan"),
    ):
        with pytest.raises(ValidationError):
            NumberParameter.model_validate({"value": value}, strict=strict)
        with pytest.raises(ValidationError):
            NumberParameter.model_validate_params({"value": value})

    # Pydantic 的字符串分支不解码 memoryview。
    with pytest.raises(ValidationError):
        NumberParameter.model_validate({"value": memoryview(b"USD")}, strict=strict)
    for value, text in (
        (b"12.34", "12.34"),
        (bytearray(b"USD"), "USD"),
        (TextValue.CURRENCY, "USD"),
        (TextValue.PRICE, "12.34"),
        (StringValue.PRICE, "-1.50"),
        (TextSubclass("001"), "001"),
    ):
        data = {"value": value}
        expected = {"value": text}
        assert NumberParameter.model_validate_params(data) == expected
        if strict and not isinstance(value, str):
            with pytest.raises(ValidationError):
                NumberParameter.model_validate(data, strict=strict)
        else:
            model = NumberParameter.model_validate(data, strict=strict)
            assert model.model_dump(mode="json") == expected


@pytest.mark.parametrize("strict", [None, False, True])
def test_number_python_whitespace(strict):
    adapter = TypeAdapter(fields.FiniteNumberOrStr)
    for codepoint in range(0x110000):
        space = chr(codepoint)
        if not space.isspace():
            continue
        for text in (space + "+InF", "NaN" + space, space + "-infinity" + space):
            with pytest.raises(ValidationError):
                adapter.validate_python(text, strict=strict)
            with pytest.raises(ValidationError):
                adapter.validate_json(json.dumps(text), strict=strict)
            data = {"value": text}
            with pytest.raises(ValidationError):
                NumberParameter.model_validate_params(data)
            with pytest.raises(ValidationError):
                NumberParameter.model_validate(data, strict=strict)
            with pytest.raises(ValidationError):
                NumberParameter.model_validate_json(json.dumps(data), strict=strict)
        data = {"value": "in" + space + "f"}
        assert NumberParameter.model_validate_params(data) == data
        assert NumberParameter.model_validate(data, strict=strict).model_dump(mode="json") == data
        model = NumberParameter.model_validate_json(json.dumps(data), strict=strict)
        assert model.model_dump(mode="json") == data


def test_number_text_schema_and_wire():
    class SerializedNumber(BaseModel):
        value: fields.FiniteNumberOrStr
        optional: fields.FiniteNumberOrStr | None

        @field_serializer("value", "optional", when_used="unless-none")
        def serialize_number(self, value: fields.FiniteNumberOrStr) -> str:
            return str(value)

    choices = [{"type": "string"}, {"type": "integer"}, {"type": "number"}]
    nullable = [*choices, {"type": "null"}]
    for mode in ("validation", "serialization"):
        assert TypeAdapter(fields.FiniteNumberOrStr).json_schema(mode=mode) == {"anyOf": choices}
        assert TypeAdapter(fields.FiniteNumberOrStr | None).json_schema(mode=mode) == {"anyOf": nullable}
    inputs = SerializedNumber.model_json_schema(mode="validation")["properties"]
    outputs = SerializedNumber.model_json_schema(mode="serialization")["properties"]
    assert inputs["value"]["anyOf"] == choices
    assert inputs["optional"]["anyOf"] == nullable
    assert outputs["value"] == {"title": "Value", "type": "string"}
    assert outputs["optional"]["anyOf"] == [{"type": "null"}, {"type": "string"}]
    for optional in (None, "001", -2):
        model = SerializedNumber(value=-1, optional=optional)
        assert model.model_dump(mode="json") == {
            "value": "-1",
            "optional": None if optional is None else str(optional),
        }


class Ratio(BaseModel):
    aux_ratio_qty: Annotated[int, Field(ge=0, le=10), fields.NonBool]
    sku_ratio_qty: Annotated[int, Field(le=10), fields.NonBool]
    box_qty: fields.NonBoolNonNegativeInt | None

    @field_serializer(
        "aux_ratio_qty", "sku_ratio_qty", "box_qty", when_used="unless-none"
    )
    def serialize_quantity(self, value: int) -> str:
        return str(value)


def test_quantity_schema_and_wire():
    inputs = Ratio.model_json_schema(mode="validation")["properties"]
    outputs = Ratio.model_json_schema(mode="serialization")["properties"]
    for name in ("aux_ratio_qty", "sku_ratio_qty"):
        assert inputs[name]["type"] == "integer"
        assert inputs[name]["maximum"] == 10
        assert outputs[name]["type"] == "string"
        with pytest.raises(ValidationError):
            Ratio.model_validate(
                {"aux_ratio_qty": 1, "sku_ratio_qty": 1, "box_qty": None, name: 11}
            )
    assert inputs["aux_ratio_qty"]["minimum"] == 0
    assert "minimum" not in inputs["sku_ratio_qty"]
    assert inputs["box_qty"]["anyOf"] == [
        {"minimum": 0, "type": "integer"},
        {"type": "null"},
    ]
    assert outputs["box_qty"]["anyOf"] == [{"type": "null"}, {"type": "string"}]
    for box in (None, 2):
        model = Ratio(aux_ratio_qty=10, sku_ratio_qty=-2, box_qty=box)
        assert model.model_dump(mode="json") == {
            "aux_ratio_qty": "10",
            "sku_ratio_qty": "-2",
            "box_qty": None if box is None else "2",
        }


@pytest.mark.parametrize(
    ("annotation", "value", "expected"),
    [
        (fields.NonNegativeInt, True, 1),
        (fields.NonEmptyStr, "x", "x"),
        (fields.CountryCode, "CN", "CN"),
        (fields.CurrencyCode, "USD", "USD"),
        (fields.IntOrNone2Zero, None, 0),
        (fields.FloatOrNone2Zero, "", 0.0),
        (fields.StrOrNone2Blank, None, ""),
        (fields.ListOrNone2Empty[int], None, []),
        (fields.ResponseMessage, None, "success"),
        (fields.ResponseTime, "2024-02-01", "2024-02-01"),
        (fields.AllowEmptyNonNegativeIntList, [], []),
        (fields.NonNegativeIntList, 2, [2]),
        (fields.IntList, (-1, 0), [-1, 0]),
        (fields.NonEmptyStrList, " a ", ["a"]),
        (fields.RawStrList, " a ", [" a "]),
        (fields.CsvNonNegativeInts, [1, 2], "1,2"),
        (fields.CsvNonEmptyStrs, [" a ", "b"], "a,b"),
        (fields.DateStr, "2024-02-29", "2024-02-29"),
        (fields.MonthStr, "2024-02-29", "2024-02"),
        (fields.DateTimeStr, "2024-02-29", "2024-02-29 00:00:00"),
        (fields.ResponseDateStr, "2024-02", "2024-02-01"),
        (fields.ResponseDateStr, "2024-02-29", "2024-02-29"),
        (fields.CommaSeparatedList[str], None, []),
        (fields.CommaSeparatedList[str], "", []),
        (fields.CommaSeparatedList[str], "a,, a,a", ["a", "", " a", "a"]),
        (fields.CommaSeparatedList[int], "1.0,2", [1, 2]),
    ],
)
def test_shared_fields(annotation, value, expected):
    adapter = TypeAdapter(annotation)
    assert adapter.validate_python(value) == expected
    assert adapter.validate_json(json.dumps(value)) == expected


@pytest.mark.parametrize("value", [False, None, {}, [], 1, "invalid"])
def test_invalid_response_date(value):
    adapter = TypeAdapter(fields.ResponseDateStr)
    expected = "value_error" if value == "invalid" else "string_type"
    for validate, raw in ((adapter.validate_python, value), (adapter.validate_json, json.dumps(value))):
        with pytest.raises(ValidationError) as caught:
            validate(raw)
        assert caught.value.errors()[0]["type"] == expected


def test_parse_response_date_rejects_non_string():
    with pytest.raises(ValueError, match="响应日期必须是字符串"):
        fields.parse_response_date(123)


@pytest.mark.parametrize("value", [False, {}, [], 1, "invalid"])
def test_invalid_comma_separated_list(value):
    with pytest.raises(ValidationError):
        TypeAdapter(fields.CommaSeparatedList[int]).validate_python(value)


@pytest.mark.parametrize(
    "value",
    [
        None,
        [],
        {},
        {"data": None},
        {"data": []},
        {"data": {}},
        {"data": {"records": [], "total": "bad", "token": "private"}},
    ],
)
def test_flatten_invalid(value):
    with pytest.raises(errors.ResponseDataError) as caught:
        FlattenDataRecords.model_validate(value)
    assert caught.value.__context__ is None
    assert "private" not in str(caught.value)


def test_flatten_copy_and_total():
    for value in (None, {"id": 1}, [1]):
        data = UserDict(data=UserDict(list=value, total=3), total=2)
        result = FlattenDataList._flatten_data(data)
        assert result["data"] is value
        assert result["total"] == 3
        assert data["data"]["list"] is value and data["total"] == 2


@pytest.mark.parametrize(
    "model", [TagInfo, AttachmentFile, SpuProductAttribute, CustomField]
)
def test_common_metadata(model):
    payload = {}
    for name, field in model.model_fields.items():
        assert field.description and len(field.examples) == 1
        assert field.validation_alias != name
        payload[field.validation_alias or name] = field.examples[0]
    assert model.model_validate(payload).model_dump() == {
        name: field.examples[0] for name, field in model.model_fields.items()
    }
    assert AttachmentFile(file_id=1, file_name="x").file_type == 0
    assert AttachmentFile(file_id=1, file_name="x").file_url == ""
    assert ResponseResult.model_fields["data"].annotation is object
    assert ResponseResult().data is None


@pytest.mark.parametrize("item", [{}, []])
def test_unstructured_lists(item):
    for annotation in (list, list[object], list[Any], fields.ListOrNone2Empty[object]):
        assert contract_issues([item], annotation) == [
            "$: 覆盖不足，模型未声明列表元素结构"
        ]
    for model, alias in ((BaseResponse, "error_details"), (ResponseV2, "errorDetails")):
        payload = model().model_dump(by_alias=True)
        raw = {
            (field.validation_alias or name)
            if isinstance(field.validation_alias, str)
            else name: payload[name]
            for name, field in model.model_fields.items()
        }
        raw[alias] = None
        assert not contract_issues(raw, model)
        assert model.model_validate(raw).errors == []
        raw[alias] = [item]
        assert contract_issues(raw, model) == [
            f"$.{alias}: 覆盖不足，模型未声明列表元素结构"
        ]


def test_nullable_order_and_float_bounds():
    with pytest.raises(TypeError, match="可空联合"):
        TypeAdapter(Annotated[int | None, fields.NonBool])
    bounded = TypeAdapter(
        Annotated[float, Field(ge=0, le=5, allow_inf_nan=False), fields.NonBool]
    )
    assert bounded.validate_python("5") == 5.0
    assert bounded.json_schema() == {"type": "number", "minimum": 0, "maximum": 5}
    for value in (True, -1, 5.01):
        with pytest.raises(ValidationError):
            bounded.validate_python(value)


def test_null_errors_require_converter():
    class PlainErrors(BaseResponse):
        errors: list[object]

    payload = PlainErrors(errors=[]).model_dump()
    payload["errors"] = None
    assert contract_issues(payload, PlainErrors)
    assert contract_issues(payload, BaseResponse, direction="output")


@pytest.mark.parametrize("invalid", [True, False, math.nan, math.inf, -math.inf, "NaN", " +inf ", "-Infinity"])
def test_product_write_numbers_reject_invalid_values(invalid: object) -> None:
    from lingxingapi.product.param import (
        EditProductAdditionalBoxSpec, EditProductCustomsClearance, EditProductQuotePriceTier,
        EditSpuProductAuxiliaryRelation,
    )

    for model, data in (
        (EditProductQuotePriceTier, {"moq": 1, "price_with_tax": invalid}),
        (EditProductCustomsClearance, {"unit_price": invalid}),
        (EditProductAdditionalBoxSpec, {"spec_name": "A", "box_length": invalid}),
        (EditSpuProductAuxiliaryRelation, {"aux_sku": "A", "aux_qty": invalid, "sku_qty": 1}),
    ):
        with pytest.raises(ValidationError):
            model.model_validate_params(data)


def test_product_decimal_strings_preserve_validation_and_serialization_types() -> None:
    from lingxingapi.product.param import EditProductAdditionalBoxSpec, EditSpuProductAuxiliaryRelation

    ratio = EditSpuProductAuxiliaryRelation
    box = EditProductAdditionalBoxSpec
    for model, key in ((ratio, "aux_qty"), (ratio, "sku_qty"), (box, "cg_box_length")):
        validation = model.model_json_schema(mode="validation")["properties"][key]
        serialization = model.model_json_schema(mode="serialization")["properties"][key]
        types = {"integer", "number", "string"}
        if model is box:
            types.add("null")
            assert {item["type"] for item in serialization["anyOf"]} == {"string", "null"}
        else:
            assert serialization["type"] == "string"
        assert {item["type"] for item in validation["anyOf"]} == types
    assert ratio.model_validate_params({"aux_sku": "A", "aux_qty": -1.5, "sku_qty": 2}) == {
        "aux_sku": "A", "aux_qty": "-1.5", "sku_qty": "2",
    }
    assert box.model_validate_params({"spec_name": "A", "box_length": -1.5, "box_width": None}) == {
        "spec_title": "A", "cg_box_length": "-1.5",
    }


def test_sales_list_conversions() -> None:
    from lingxingapi.sales import schema

    discount = {"discount_type": "A", "levels": []}
    for value in (discount, [discount]):
        assert schema.Listing._validate_b2b_discounts(value) == [schema.ListingB2BDiscount.model_validate(discount)]
    for empty in (None, "", []):
        assert schema.Listing._validate_b2b_discounts(empty) == []
    for invalid in (0, False, {}, "bad"):
        with pytest.raises(ValidationError) as error:
            schema.Listing.model_validate({"b2b_price_discount": invalid})
        assert any(e["loc"][0] == "b2b_price_discount" for e in error.value.errors())

    for model in (
        schema.PromotionCoupons, schema.PromotionDeals, schema.PromotionActivities,
        schema.PromotionDiscounts, schema.PromotionOnListings, schema.EditListingPrice,
    ):
        key = "failure_detail" if model is schema.EditListingPrice else "data"
        base = {"success_num": 1, "failure_num": 0} if model is schema.EditListingPrice else {}
        for empty in (None, []):
            assert getattr(model.model_validate({**base, key: empty}), key) == []
        for invalid in (False, 0, {}, ""):
            with pytest.raises(ValidationError) as error:
                model.model_validate({**base, key: invalid})
            assert error.value.errors()[0]["loc"] == (key,)


@pytest.mark.parametrize("invalid", [True, False])
def test_write_integer_constraints_reject_booleans(invalid: bool) -> None:
    from lingxingapi.product.param import EditProductQuotePriceTier, EditProductAdditionalBoxSpec
    from lingxingapi.purchase.param import CreatePurchasePlanItem

    with pytest.raises(ValidationError):
        EditProductQuotePriceTier.model_validate_params({"moq": invalid, "price_with_tax": 1})
    with pytest.raises(ValidationError):
        EditProductAdditionalBoxSpec.model_validate_params({"spec_name": "A", "box_unit_count": invalid})
    with pytest.raises(ValidationError):
        CreatePurchasePlanItem.model_validate_params({"sku": "A", "quantity_plan": 1, "sid": invalid})
    assert CreatePurchasePlanItem.model_validate_params({"sku": "A", "quantity_plan": -1, "sid": -2}) == {
        "sku": "A", "quantity_plan": -1, "sid": -2,
    }
