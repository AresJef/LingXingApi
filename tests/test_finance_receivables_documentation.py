"""Static metadata, coherent sanitized public example and exact SDK parameter inputs."""

from __future__ import annotations
import inspect
import io
import tokenize

from documentation_contract import (
    documentation_example,
    validate_documentation,
    validate_field_examples,
)
from lingxingapi.finance import schema, param
from lingxingapi.finance.api import FinanceAPI
from test_finance_receivables_reconciliation import synthetic_response


def test_all_business_field_examples_have_public_output_types() -> None:
    record = validate_field_examples(schema.Receivable)
    assert record["note"] == ""
    assert record["settlement_date"].endswith("-01")


def test_method_example_matches_model_and_data_metadata() -> None:
    shown = validate_documentation(FinanceAPI.Receivables, schema.Receivables)
    call, _ = documentation_example(FinanceAPI.Receivables)
    assert len(shown["data"]) == shown["response_count"] == shown["total_count"] == 1
    assert schema.Receivables.model_fields["data"].examples == [shown["data"]]
    assert call.func.attr == "Receivables"
    doc = inspect.getdoc(FinanceAPI.Receivables)
    assert all(
        text in doc
        for text in (
            "Args:",
            "Returns:",
            "finance.schema.Receivables",
            "receivableReportList/",
            "金额均为0也属于相符",
            "默认范围",
            "SDK仅校验长度",
        )
    )


def test_parameter_examples_are_valid_input_examples_and_keep_normalized_wire_types() -> None:
    values = {
        name: field.examples[0]
        for name, field in param.Receivables.model_fields.items()
    }
    body = param.Receivables.model_validate_params(values)
    assert body["mids"] == [1] and "countryCodes" not in body
    assert (
        body["sortType"] == "asc"
        and body["sortField"] == "beginningBalanceCurrencyAmount"
    )
    assert body["archiveStatus"] == body["receivedState"] == 0
    inputs = param.Receivables.model_json_schema(mode="validation")["properties"][
        "sortType"
    ]
    outputs = param.Receivables.model_json_schema(mode="serialization")["properties"][
        "sortType"
    ]
    assert {item.get("type") for item in inputs["anyOf"]} == {"integer", "null"}
    assert {item.get("type") for item in outputs["anyOf"]} == {"string", "null"}


def test_country_language_is_descriptive_and_old_field_comments_are_removed() -> None:
    comments = [
        token.string
        for token in tokenize.generate_tokens(
            io.StringIO(inspect.getsource(schema.Receivable)).readline
        )
        if token.type == tokenize.COMMENT and token.start[1] == 4
    ]
    assert len(comments) == 7 and all("-----" in text for text in comments)
    description = schema.Receivable.model_fields["country"].description
    assert "通常为中文" in description and "按接口原文保留" in description
    # A usual display language is not an input-language restriction.
    record = synthetic_response()["data"][0]
    record["country"] = "United States"
    assert schema.Receivable.model_validate(record).country == "United States"


def test_parameter_field_explanations_have_no_duplicate_preceding_comments() -> None:
    comments = [
        token.string
        for token in tokenize.generate_tokens(
            io.StringIO(inspect.getsource(param.Receivables)).readline
        )
        if token.type == tokenize.COMMENT and token.start[1] == 4
    ]
    # Preserve the validator-section divider, not old field explanations.
    assert len(comments) == 1
    assert set(comments[0]) <= {"#", "-", " "}
    expected = {
        "settlement_date": ("查询结算月", "输入日历年月", "不换算时区"),
        "reconciliation_status": ("0未对账", "1已对账"),
        "received_state": (
            "转账成功金额与到账金额",
            "0不相符",
            "1相符",
            "不是是否已收款",
        ),
        "sort_type": ("0升序", "1降序", "asc或desc"),
        "currency_code": ("目标转换币种", "有效大写三位代码", "None时保持原币种"),
    }
    for name, meanings in expected.items():
        description = param.Receivables.model_fields[name].description
        assert all(meaning in description for meaning in meanings)
    base = {"settlement_date": "2026-10"}
    omitted = param.Receivables.model_validate_params(
        dict(base, reconciliation_status=None, sort_type=None)
    )
    assert "archiveStatus" not in omitted and "sortType" not in omitted
    for direction, expected_direction in ((0, "asc"), (1, "desc")):
        wire = param.Receivables.model_validate_params(
            dict(base, reconciliation_status=direction, sort_type=direction)
        )
        assert wire["archiveStatus"] == direction
        assert wire["sortType"] == expected_direction


def test_sort_field_description_keeps_chinese_meanings_and_existing_wire_mapping() -> None:
    description = param.Receivables.model_fields["sort_field"].description
    choices = (
        ("opening_balance", "期初余额", "beginningBalanceCurrencyAmount"),
        ("income_amt", "收入", "incomeAmount"),
        ("refund_amt", "退款", "refundAmount"),
        ("expense_amt", "支出", "spendAmount"),
        ("other_amt", "其他金额", "other"),
    )
    for name, meaning, wire in choices:
        assert f"{name}（{meaning}）" in description
        values = {"settlement_date": "2026-10", "sort_field": name}
        assert param.Receivables.model_validate_params(values)["sortField"] == wire
    assert "其他非空名称由服务端处理" in description and "None时省略" in description
    for value in (None, "future_sort_field"):
        values = {"settlement_date": "2026-10", "sort_field": value}
        result = param.Receivables.model_validate_params(values)
        assert result.get("sortField") == value
        assert ("sortField" in result) is (value is not None)


def test_amount_documentation_and_examples_use_only_current_public_names() -> None:
    from test_finance_receivables_reconciliation import AMOUNT_RENAMES

    example = validate_documentation(FinanceAPI.Receivables, schema.Receivables)["data"][0]
    for old, public, wire in AMOUNT_RENAMES:
        assert public in example and old not in example
        assert f"[原字段 '{wire}']" in schema.Receivable.model_fields[public].description
    for text in (
        schema.Receivable.__doc__,
        schema.Receivable.model_fields["other_amt"].description,
    ):
        assert "credit_card_deduction_amt" in text and "other_item_amt" in text
    for text in (
        FinanceAPI.Receivables.__doc__,
        param.Receivables.model_fields["sort_field"].description,
    ):
        assert "兼容旧名 income、refund、spend、other" in text
        assert "其他非空名称由服务端处理，不保证支持排序" in text
