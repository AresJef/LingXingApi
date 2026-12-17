"""Public utils behavior contracts: fixed synthetic inputs, no credentials or network."""

from __future__ import annotations

from copy import deepcopy
import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN, ROUND_HALF_UP, localcontext
import hashlib
from types import MappingProxyType, SimpleNamespace
from unittest.mock import Mock

import pytest
from Crypto.Cipher import AES
from rstimes import Pydt

from pydantic import Field

from lingxingapi import utils
from lingxingapi.basic.param import _validate_exchange_rate
from lingxingapi.base.param import Parameter


class _NestedParameter(Parameter):
    sequence: list[object] = Field(serialization_alias="wire_sequence")
    remap: object


@pytest.mark.parametrize("by_alias,key", [(True, "wire_sequence"), (False, "sequence"), (None, "sequence")])
def test_parameter_sort_recurses_only_into_plain_dicts_without_reordering_sequences(
    by_alias: bool | None, key: str,
) -> None:
    proxy = MappingProxyType({"z": 0, "a": 1})
    opaque = '{"z":0,"a":1}'
    model = _NestedParameter(
        sequence=[("first", {"z": 0, "a": {"y": False, "b": []}}), {"z": 2, "a": 3}, opaque],
        remap=proxy,
    )

    result = model.model_dump_params(by_alias=by_alias)
    assert list(result) == ["remap", key]
    assert result["remap"] is proxy
    assert list(proxy) == ["z", "a"]
    seq = result[key]
    assert isinstance(seq, list)
    first, second, third = seq
    assert type(first) is tuple and first[0] == "first"
    assert list(first[1]) == ["a", "z"]
    assert list(first[1]["a"]) == ["b", "y"]
    assert first[1]["z"] == 0 and first[1]["a"]["y"] is False
    assert list(second) == ["a", "z"] and second == {"z": 2, "a": 3}
    assert third == opaque
    assert list(model.sequence[0][1]) == ["z", "a"]
    assert model.model_dump_params(by_alias=by_alias, exclude={"remap"}) == {key: seq}


@pytest.mark.parametrize("text,expected", [
    ("", "D41D8CD98F00B204E9800998ECF8427E"),
    ("abc", "900150983CD24FB0D6963F7D28E17F72"),
    ("中文", "A7BAC2239FCDCB3A067903D8077C4A07"),
    ("a\nb", "8CDEB44417F3C26826595D5820CF5700"),
])
def test_md5_known_digests(text: str, expected: str) -> None:
    assert utils.md5_encrypt(text) == expected


@pytest.mark.parametrize("name,args,error", [
    ("md5_encrypt", (None,), AttributeError),
    ("md5_encrypt", ("\ud800",), UnicodeEncodeError),
])
def test_crypto_native_errors(name: str, args: tuple[str | None], error: type[BaseException]) -> None:
    with pytest.raises(error):
        getattr(utils, name)(*args)


SIGN_PARAMS = {
    "zero": 0, "tuple": (2, {"z": 2, "a": 1}), "empty_tuple": (),
    "special": " +/", "skip_none": None, "skip_blank": "", "empty_list": [],
    "empty_dict": {}, "d": {"z": "中文", "a": [1, None, True]},
    "b": False, "access_token": "synthetic",
}
# Independent golden inputs: explicit canonical text, hashlib + AES + standard
# Base64/quote_plus, computed before editing utils. No SDK helper generated these.
SIGN_CANONICAL = (
    'access_token=synthetic&b=False&d={"a":[1,null,true],"z":"中文"}'
    '&empty_dict={}&empty_list=[]&empty_tuple=[]&special= +/'
    '&tuple=[2,{"a":1,"z":2}]&zero=0'
)


@pytest.mark.parametrize("key_size,expected", [
    (16, "Mo0JCf7MefH%2FjPUZ6hl%2BoQtY8EtHEZ6iG38pWBD7%2F2Q0a84Lju002hD2qPq7hESU"),
    (24, "datelUt5xwca%2B8i4bMLNegOrE1bDCdNU48qEDKlTgigBK30KCHQwW9WXfBl7Viw6"),
    (32, "Yjh%2FBVxZwJmR%2BWn9eGtYEaXRKmhrJdEyjF2oaDPB4nUDGOCE4WZuaZiRx4%2BKqYlg"),
])
def test_sign_golden_order_and_no_mutation(key_size: int, expected: str) -> None:
    params = deepcopy(SIGN_PARAMS)
    before = deepcopy(params)
    cipher = AES.new(b"0" * key_size, AES.MODE_ECB)
    assert utils.generate_sign(params, cipher) == expected
    reversed_params = dict(reversed(list(params.items())))
    reversed_params["d"] = {"a": [1, None, True], "z": "中文"}
    assert utils.generate_sign(reversed_params, cipher) == expected
    assert params == before
    assert reversed_params == before


@pytest.mark.parametrize("params,canonical", [
    ({}, ""), ({"omit": None, "empty": ""}, ""),
    ({"n": float("nan"), "p": float("inf"), "m": -float("inf")}, "m=-inf&n=nan&p=inf"),
    ({"nested": [float("nan"), float("inf")]}, 'nested=[null,null]'),
    ({"decimal": Decimal("1.20")}, "decimal=1.20"),
    ({2: "second", 1: "first"}, "1=first&2=second"),
])
def test_sign_exact_cipher_input_and_call_count(
    params: dict[int | str, Decimal | float | list[float] | str | None],
    canonical: str,
) -> None:
    cipher = Mock()
    cipher.encrypt.return_value = b"\xfb\xff"
    assert utils.generate_sign(params, cipher) == "%2B%2F8%3D"
    digest = hashlib.md5(canonical.encode("utf-8")).hexdigest().upper().encode("ascii")
    cipher.encrypt.assert_called_once_with(digest + b"\x10" * 16)


@pytest.mark.parametrize("params,message", [
    ({"nested": [Decimal("1")]}, "Type is not JSON serializable: decimal.Decimal"),
    ({"nested": {1: "x"}}, "Dict key must be str"),
    ({"a": 1, 2: "x"}, "'<' not supported between instances of 'int' and 'str'"),
])
def test_sign_unsupported_serialization(
    params: dict[int | str, dict[int, str] | int | list[Decimal] | str],
    message: str,
) -> None:
    cipher = Mock()
    with pytest.raises(TypeError) as caught:
        utils.generate_sign(params, cipher)
    assert str(caught.value) == message
    cipher.encrypt.assert_not_called()


def test_sign_cipher_failure_propagates() -> None:
    error = RuntimeError("synthetic cipher failure")
    cipher = Mock(encrypt=Mock(side_effect=error))
    with pytest.raises(RuntimeError) as caught:
        utils.generate_sign({"x": 1}, cipher)
    assert caught.value is error


@pytest.mark.parametrize("value,expected", [(1, 1), (1.9, 1), (-1.9, -1), (0.9, 0)])
def test_now_ts_truncates_wall_clock(
    monkeypatch: pytest.MonkeyPatch,
    value: float | int,
    expected: int,
) -> None:
    clock = Mock(return_value=value)
    monkeypatch.setattr(utils, "_unix_time", clock)
    assert utils.now_ts() == expected
    assert utils.now_ts() == expected
    assert clock.call_count == 2


@pytest.mark.parametrize("value,expected", [
    ("2026", datetime.datetime(2026, 1, 1)),
    ("2026-09", datetime.datetime(2026, 9, 1)),
    ("2026-02-30", datetime.datetime(2026, 2, 28)),
    ("2026-99-99", datetime.datetime(2026, 12, 31)),
    ("09-15", datetime.datetime(1970, 9, 15)),
    ("2026-09-15T03:04:05+08:00", datetime.datetime(2026, 9, 15, 3, 4, 5)),
    (datetime.date(2026, 9, 15), datetime.datetime(2026, 9, 15)),
    (datetime.datetime(2026, 9, 15, 3, 4, 5), datetime.datetime(2026, 9, 15, 3, 4, 5)),
    (Pydt(2026, 9, 15), datetime.datetime(2026, 9, 15)),
    (1, datetime.datetime(1970, 1, 1, 0, 0, 1)),
    (datetime.datetime(2026, 9, 15, tzinfo=datetime.timezone.utc), datetime.datetime(2026, 9, 15, tzinfo=datetime.timezone.utc)),
    (datetime.datetime(2026, 9, 15, tzinfo=datetime.timezone(datetime.timedelta(hours=8))),
     datetime.datetime(2026, 9, 15, tzinfo=datetime.timezone(datetime.timedelta(hours=8)))),
])
def test_datetime_defaults_fields_and_timezone(value: object, expected: datetime.datetime) -> None:
    result = utils.parse_datetime(value, "value")
    assert type(result) is Pydt and result == expected and result.tzinfo == expected.tzinfo
    assert utils.DEFAULT_DATE == datetime.date(1970, 1, 1)


@pytest.mark.parametrize("value", ["", "not-a-date", True, False, None])
def test_datetime_errors_and_none_contract(value: str | bool | None) -> None:
    with pytest.raises(ValueError) as caught:
        utils.parse_datetime(value, "value")
    if isinstance(value, bool):
        assert str(caught.value) == "value 不接受布尔值"
        assert caught.value.__cause__ is None
    elif value is None:
        assert str(caught.value) == "value 参数不能为 None."
        assert caught.value.__cause__ is None
    else:
        assert str(caught.value) == f"value 参数值 {value!r} 无法被解析为日期对象."
        assert caught.value.__cause__ is not None
        assert caught.value.__cause__ is caught.value.__context__


def test_datetime_parser_error_and_arguments(monkeypatch: pytest.MonkeyPatch) -> None:
    error = RuntimeError("synthetic parser failure")
    parse = Mock(side_effect=error)
    monkeypatch.setattr(utils, "Pydt", SimpleNamespace(parse=parse))
    with pytest.raises(ValueError) as caught:
        utils.parse_datetime("2026-09", "value")
    parse.assert_called_once_with("2026-09", default=datetime.date(1970, 1, 1))
    assert caught.value.__cause__ is error


@pytest.mark.parametrize("value,expected", [
    ("1.2", "1.2000000000"), (1.2, "1.2000000000"), (2, "2.0000000000"),
    (Decimal("1.2300"), "1.2300000000"), ("1e-11", "0E-10"),
])
def test_exchange_rate_exact_type_exponent(value: Decimal | float | int | str, expected: str) -> None:
    with localcontext() as context:
        context.clear_flags()
        result = _validate_exchange_rate(value, "value")
        assert type(result) is Decimal and str(result) == expected
        assert result.as_tuple().exponent == -10


@pytest.mark.parametrize("rounding,expected", [(ROUND_HALF_EVEN, "1.0000000000"), (ROUND_HALF_UP, "1.0000000001")])
def test_exchange_rate_uses_current_context_and_sets_flags(rounding: str, expected: str) -> None:
    with localcontext() as context:
        context.rounding = rounding
        context.clear_flags()
        result = _validate_exchange_rate("1.00000000005", "value")
        assert str(result) == expected
        assert sorted(signal.__name__ for signal, set_ in context.flags.items() if set_) == ["Inexact", "Rounded"]


@pytest.mark.parametrize("value", [True, False, None, "bad"])
def test_exchange_rate_conversion_error_cause(value: bool | str | None) -> None:
    with localcontext():
        with pytest.raises(ValueError) as caught:
            _validate_exchange_rate(value, "value")
        assert str(caught.value) == f"value 参数值 {value!r} 无法被解析为 Decimal 对象."
        assert type(caught.value.__cause__) is InvalidOperation


@pytest.mark.parametrize("value", ["0", "-1", "NaN", "sNaN", "Infinity", "-Infinity"])
def test_exchange_rate_nonpositive_nonfinite_rejected(value: str) -> None:
    with localcontext():
        with pytest.raises(ValueError) as caught:
            _validate_exchange_rate(value, "value")
        assert str(caught.value) == f"value 参数值必须为正数, 而非 {Decimal(value)}."
        assert caught.value.__cause__ is None


@pytest.mark.parametrize("value,precision", [("1e100", 28), ("123.456", 5)])
def test_exchange_rate_quantize_exception_not_wrapped(value: str, precision: int) -> None:
    with localcontext() as context:
        context.prec = precision
        context.clear_flags()
        with pytest.raises(InvalidOperation) as caught:
            _validate_exchange_rate(value, "value")
        assert caught.value.__cause__ is None
        assert context.flags[InvalidOperation]


FUNCTION_NAMES = ("md5_encrypt", "generate_sign", "now_ts", "parse_datetime")


@pytest.mark.parametrize("name", FUNCTION_NAMES)
def test_public_annotations_and_google_sections(name: str) -> None:
    import inspect
    from typing import Any, get_type_hints

    fn = getattr(utils, name)
    hints = get_type_hints(fn)
    signature = inspect.signature(fn)
    assert set(hints) == {*signature.parameters, "return"}
    returns = {
        "md5_encrypt": str, "generate_sign": str,
        "now_ts": int, "parse_datetime": Pydt,
    }
    assert hints["return"] == returns[name]
    assert "Returns:" in fn.__doc__ and "Examples:" in fn.__doc__
    if signature.parameters:
        assert "Args:" in fn.__doc__
        args = fn.__doc__.split("Args:", 1)[1].split("Returns:", 1)[0]
        assert all(f"{parameter}:" in args for parameter in signature.parameters)
    else:
        assert "Args:" not in fn.__doc__
    for hint in hints.values():
        assert not (getattr(hint, "__args__", ()) and Any in hint.__args__)
    assert not inspect.iscoroutinefunction(fn)


@pytest.mark.parametrize("name", FUNCTION_NAMES)
def test_google_examples_execute_offline(name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    import doctest

    monkeypatch.setattr(utils, "_unix_time", lambda: 100)
    tests = doctest.DocTestFinder().find(getattr(utils, name), name=name, globs=vars(utils))
    assert len(tests) == 1 and tests[0].examples
    runner = doctest.DocTestRunner()
    with localcontext() as context:
        context.prec = 28
        context.rounding = ROUND_HALF_EVEN
        result = runner.run(tests[0])
    assert result.failed == 0 and result.attempted > 0



def test_exchange_rate_quantize_respects_disabled_trap() -> None:
    with localcontext() as context:
        context.traps[InvalidOperation] = False
        context.clear_flags()
        with pytest.raises(ValueError, match="必须为正数"):
            _validate_exchange_rate("1e100", "value")
        assert context.flags[InvalidOperation]


@pytest.mark.parametrize("name", ["RawStrList", "NonEmptyStrList", "IntList", "NonNegativeIntList"])
def test_arrays_reject_generators_without_consuming_them(name: str) -> None:
    from pydantic import TypeAdapter
    from lingxingapi import fields

    value = iter([1, 2])
    with pytest.raises(ValueError):
        TypeAdapter(getattr(fields, name)).validate_python(value)
    assert next(value) == 1


@pytest.mark.parametrize("name,value,expected", [
    ("NonNegativeIntList", [0, 1], [0, 1]),
    ("NonNegativeIntList", 0, [0]),
    ("AllowEmptyNonNegativeIntList", (), []),
    ("IntList", (-1, 0, 0), [-1, 0, 0]),
    ("RawStrList", " a ", [" a "]),
    ("CsvNonEmptyStrs", " a ", "a"),
    ("DateStr", datetime.date(99, 1, 1), "0099-01-01"),
    ("IntList", [-1, 2], [-1, 2]),
    ("CsvNonNegativeInts", [0, 1], "0,1"),
    ("NonEmptyStrList", [" a "], ["a"]),
    ("NonEmptyStrList", [], []),
    ("CsvNonEmptyStrs", [" a ", " b"], "a,b"),
    ("RawStrList", ["", " a "], ["", " a "]),
    ("DateStr", "2026-09", "2026-09-01"),
    ("MonthStr", "2026-09-15", "2026-09"),
    ("DateTimeStr", "2026-09-15", "2026-09-15 00:00:00"),
])
def test_parameter_primitives(name: str, value: object, expected: object) -> None:
    from pydantic import create_model, ValidationError
    from lingxingapi import fields

    model = create_model("Synthetic", __base__=Parameter, value=(getattr(fields, name), ...))
    assert model(value=value).value == expected
    for invalid in (True, [False]):
        with pytest.raises(ValidationError):
            model(value=invalid)


def test_datetime_and_item_constraints() -> None:
    from pydantic import TypeAdapter, ValidationError
    from lingxingapi import fields

    with pytest.raises(ValueError):
        utils.parse_datetime(False)
    for primitive, invalid in [
        (fields.NonEmptyStrList, [" "]),
        (fields.NonNegativeIntList, [-1]),
        (fields.NonNegativeIntList, []),
        (fields.IntList, []),
        (fields.RawStrList, []),
        (fields.CsvNonNegativeInts, []),
        (fields.NonEmptyStrList, {"a"}),
    ]:
        with pytest.raises(ValidationError):
            TypeAdapter(primitive).validate_python(invalid)


@pytest.mark.parametrize("key", ["records", "list"])
@pytest.mark.parametrize("inner,outer,total", [(1, 0, 2), (3, 4, 4), (5, 2, 5)])
def test_flatten_is_non_mutating(key: str, inner: int, outer: int, total: int) -> None:
    from lingxingapi import errors
    from lingxingapi.base import schema

    mixin = schema.FlattenDataRecords if key == "records" else schema.FlattenDataList

    class Page(schema.ResponseV1, mixin):
        pass

    raw = {"data": {key: [1, 2], "total": inner}, "total": outer}
    before = deepcopy(raw)
    page = Page.model_validate(raw)
    assert page.total_count == total and page.response_count == 2
    assert raw == before
    for inner_data, masked in (
        (None, None),
        ([{"token": "synthetic"}], [{"token": "***"}]),
        ({"total": "bad", "token": "synthetic"}, {"total": "bad", "token": "***"}),
    ):
        invalid = {"data": inner_data, "total": outer}
        before = deepcopy(invalid)
        with pytest.raises(errors.ResponseDataError) as caught:
            Page.model_validate(invalid)
        assert caught.value.__context__ is caught.value.__cause__ is None
        assert caught.value.data == {"data": masked, "total": outer}
        assert invalid == before
    bad = {"data": "original"}
    with pytest.raises(errors.ResponseDataError, match="original"):
        Page.model_validate(bad)
    assert bad == {"data": "original"}


def test_sign_uses_string_conversion_without_custom_formatting() -> None:
    class Value:
        def __str__(self) -> str:
            return "canonical"

        def __format__(self, spec: str) -> str:
            raise AssertionError("签名不应调用 __format__")

    cipher = AES.new(b"0" * 16, AES.MODE_ECB)
    assert utils.generate_sign({"value": Value()}, cipher) == utils.generate_sign(
        {"value": "canonical"}, cipher
    )


@pytest.fixture
def forbid_strftime(monkeypatch: pytest.MonkeyPatch) -> None:
    import time

    def forbidden(*args: object, **kwargs: object) -> str:
        raise AssertionError("日期格式化不能依赖平台 strftime")

    # rsTimes 参数和标准库 datetime 响应分别走这两个入口。
    monkeypatch.setattr(Pydt, "strftime", forbidden)
    monkeypatch.setattr(time, "strftime", forbidden)


@pytest.mark.usefixtures("forbid_strftime")
@pytest.mark.parametrize("day", ["0001-01-01", "0099-01-01", "0999-12-31"])
@pytest.mark.parametrize("field", ["DateStr", "MonthStr", "DateTimeStr", "default_response_time"])
def test_portable_date_fields(day: str, field: str, monkeypatch: pytest.MonkeyPatch) -> None:
    from pydantic import TypeAdapter
    from lingxingapi import fields

    value = datetime.datetime.fromisoformat(day + "T05:06:07.123456+08:00")
    expected = day + " 05:06:07"
    if field == "default_response_time":
        clock = Mock()
        clock.datetime.now.return_value = value
        monkeypatch.setattr(fields, "datetime", clock)
        assert fields.default_response_time() == expected
    else:
        outputs = {"DateStr": day, "MonthStr": day[:7], "DateTimeStr": expected}
        assert TypeAdapter(getattr(fields, field)).validate_python(value) == outputs[field]


@pytest.mark.usefixtures("forbid_strftime")
@pytest.mark.parametrize("date_type,suffix", [(1, ""), (3, " 05:06:07")])
def test_portable_date_purchase(date_type: int, suffix: str) -> None:
    from lingxingapi.purchase.param import PurchasePlans

    value = datetime.datetime.fromisoformat("0099-01-01T05:06:07+08:00")
    plans = PurchasePlans.model_validate(dict(date_type=date_type, start_date=value, end_date=value))
    assert plans.start_date == plans.end_date == "0099-01-01" + suffix


@pytest.mark.usefixtures("forbid_strftime")
def test_portable_date_responses() -> None:
    from lingxingapi.basic.schema import ExchangeRate
    from lingxingapi.finance.schema import IncomeStatement, LedgerSummaryItem, Receivable, Settlement, SettlementReconciliation

    day = "0099-01-01"
    from pydantic import TypeAdapter

    for model, name in (
        (ExchangeRate, "date"), (Receivable, "settlement_date"),
        (LedgerSummaryItem, "summary_date"), (IncomeStatement, "report_date_loc"),
    ):
        adapter = TypeAdapter(model.model_fields[name].rebuild_annotation())
        assert adapter.validate_python(day) == day
        assert adapter.validate_python("2026-09") == "2026-09-01"
    entry = SettlementReconciliation.model_construct()
    assert Settlement._validate_reconciliation_result_map({day: entry}) == {day: entry}


@pytest.mark.usefixtures("forbid_strftime")
@pytest.mark.parametrize("day", ["0001-01-07", "0001-01-08"])
def test_portable_date_ads(day: str) -> None:
    from lingxingapi.ads.param import DownloadAbaReport

    report = DownloadAbaReport.model_validate({"country_code": "US", "start_date": day})
    assert report.start_date == "0001-01-07"
