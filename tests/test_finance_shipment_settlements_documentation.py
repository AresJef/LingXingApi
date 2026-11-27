"""Public documentation shape and static examples; no mutable-source-value binding."""

from __future__ import annotations
import inspect
import io
import tokenize
from typing import Literal, get_type_hints
from lingxingapi.finance import param, schema
from lingxingapi.finance.api import FinanceAPI
from documentation_contract import (
    documentation_example,
    validate_field_examples,
    validate_output_structure,
)
from test_finance_shipment_settlements_schema import (
    EXPECTED_FIELD_ORDER,
    synthetic_record,
)


def test_each_business_field_has_one_exact_output_example() -> None:
    value = validate_field_examples(schema.ShipmentSettlement)
    assert list(value) == list(EXPECTED_FIELD_ORDER) and len(value) == 44
    assert value["category_name"] == ""
    assert type(value["sales_amt"]) is float


def test_method_call_signature_and_complete_two_layer_example() -> None:
    call, shown = documentation_example(FinanceAPI.ShipmentSettlements)
    validate_output_structure(shown, schema.ShipmentSettlements)
    assert len(shown["data"]) == 1 and list(shown["data"][0]) == list(
        EXPECTED_FIELD_ORDER
    )
    assert shown["response_count"] == 20 and shown["total_count"] == 8209
    assert schema.ShipmentSettlements.model_fields["data"].examples == [shown["data"]]
    doc = inspect.getdoc(FinanceAPI.ShipmentSettlements)
    assert "filterBeginDate" not in doc and "不是站点ID" in doc
    assert "https://apidoc.lingxing.com/new/api-docs/Finance/SettlementReport/" in doc
    assert 'Literal["FBA", "FBM"]' in doc and "仅支持FBA或FBM" in doc
    assert "分别发送01或02" in doc
    assert get_type_hints(FinanceAPI.ShipmentSettlements)["fulfillment_type"] == (
        Literal["FBA", "FBM"] | None
    )


def test_all_public_argument_examples_parse_to_wire_without_shared_mids_alias_collision() -> None:
    names = set(inspect.signature(FinanceAPI.ShipmentSettlements).parameters) - {"self"}
    values = {n: param.ShipmentSettlement.model_fields[n].examples[0] for n in names}
    p = param.ShipmentSettlement.model_validate(values)
    body = p.model_dump_params()
    assert body["timeType"] == "03" and body["countryCodes"]
    assert p.model_dump()["fulfillment_type"] == "FBA"
    assert body["fulfillmentType"] == "01"
    assert all(
        len(param.ShipmentSettlement.model_fields[n].examples) == 1 for n in names
    )


def test_field_explanations_live_in_descriptions_and_only_section_comments_remain() -> None:
    comments = [
        token.string
        for token in tokenize.generate_tokens(
            io.StringIO(inspect.getsource(schema.ShipmentSettlement)).readline
        )
        if token.type == tokenize.COMMENT and token.start[1] == 4
    ]
    assert len(comments) == 8 and all("-----" in text for text in comments)
    descriptions = {
        name: field.description
        for name, field in schema.ShipmentSettlement.model_fields.items()
    }
    assert "卖家提供" in descriptions["merchant_order_id"]
    assert "配送方式" in descriptions["fulfillment_channel"]
    for name in (
        "shipping_credits_amt",
        "shipping_credits_tax_amt",
        "giftwrap_credits_amt",
        "giftwrap_credits_tax_amt",
    ):
        assert "买家支付" in descriptions[name]
    status = descriptions["transfer_status"]
    assert all(
        text in status
        for text in (
            "Succeeded（转账成功）",
            "Processing（转账中）",
            "Failed（转账失败）",
            "Unknown（状态未知）",
            "其余状态文本按接口原文保留",
            "已结算不代表转账成功",
            "转账成功不代表银行已确认到账",
        )
    )
    # Status explanations are documentation, not a closed runtime enum.
    for value, expected in (("FutureStatus", "FutureStatus"), (None, ""), ("", "")):
        record = synthetic_record()
        record["fundTransferStatus"] = value
        assert (
            schema.ShipmentSettlement.model_validate(record).transfer_status == expected
        )


def test_parameter_signature_documentation_and_forwarding_cover_all_public_fields() -> None:
    import ast
    import re
    import textwrap

    method = FinanceAPI.ShipmentSettlements
    signature = inspect.signature(method)
    names = [name for name in signature.parameters if name != "self"]
    assert len(names) == 16
    assert set(names) == set(param.ShipmentSettlement.__annotations__)
    assert set(param.ShipmentSettlement.model_fields) - set(names) == {"mids"}
    documented = re.findall(r"^    (\w+) \([^\n]+\):", inspect.getdoc(method), re.M)
    assert documented == names
    tree = ast.parse(textwrap.dedent(inspect.getsource(method)))
    forwarded = next(
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id == "args"
            for target in node.targets
        )
    )
    assert [key.value for key in forwarded.keys] == names
    assert [value.id for value in forwarded.values] == names
    hints = get_type_hints(method)
    assert hints["sids"] == int | list[int] | None
    assert hints["date_type"] == int | str
    for name in names[:5]:
        assert signature.parameters[name].default is inspect.Parameter.empty
    for name in names[5:]:
        field = signature.parameters[name]
        assert field.kind is inspect.Parameter.KEYWORD_ONLY and field.default is None


def test_parameter_descriptions_are_complete_and_have_no_old_field_comments() -> None:
    fields = param.ShipmentSettlement.model_fields
    for name in param.ShipmentSettlement.__annotations__:
        field = fields[name]
        assert field.description and "\n" not in field.description
        assert "\\n" not in field.description and len(field.examples) == 1
    comments = [
        token.string
        for token in tokenize.generate_tokens(
            io.StringIO(inspect.getsource(param.ShipmentSettlement)).readline
        )
        if token.type == tokenize.COMMENT
    ]
    assert comments and all(
        set(text.replace(" ", "")) <= {"#", "-"} for text in comments
    )
    assert "继承的mids不是本接口公开参数" in inspect.getdoc(param.ShipmentSettlement)
    expected = {
        "custom_numbers": (
            "前导零",
            "顺序及重复项",
            "不自动补填",
            "空列表原样发送且不筛选",
        ),
        "fulfillment_type": (
            "裁剪两端空白",
            "不区分大小写",
            "默认导出",
            "01、02",
            "本地拒绝",
        ),
        "seller_ids": ("None不接受", "由服务端校验", "空列表原样发送"),
        "length": ("本地仅校验非负整数", "交由服务端校验", "默认20"),
        "date_type": ("01至06", "非空字符串代码", "服务端校验"),
    }
    for name, phrases in expected.items():
        assert all(phrase in fields[name].description for phrase in phrases), name
