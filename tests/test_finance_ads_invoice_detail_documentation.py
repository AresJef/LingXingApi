"""Source-backed static detail examples, separate from mutable current fixtures."""
from __future__ import annotations

import ast
import inspect
import json
from pathlib import Path

from documentation_contract import documentation_example, validate_field_examples, validate_public_example
from lingxingapi.finance import param, schema
from lingxingapi.finance.api import FinanceAPI

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = Path(__file__).parent / "fixtures/documentation/finance_ads_invoice_detail.json"


def test_static_example_reproduces_complete_default_model_output() -> None:
    evidence = json.loads(EXAMPLES.read_bytes())
    call, shown = documentation_example(FinanceAPI.AdsInvoiceDetail)
    validate_public_example(shown, schema.AdsInvoiceDetail)
    assert shown == evidence["public_output"]
    assert validate_field_examples(schema.AdsInvoiceDetailData) == shown["data"]
    assert schema.AdsInvoiceDetail.model_fields["data"].examples == [shown["data"]]
    assert shown["response_count"] == shown["total_count"] == 1
    arguments = {item.arg: ast.literal_eval(item.value) for item in call.keywords}
    assert arguments == evidence["arguments"]
    assert param.AdsInvoiceDetail.model_validate(arguments).model_dump_params() == arguments
    assert arguments["invoice_id"] == shown["data"]["invoice_id"]


def test_schema_and_parameter_metadata_conform_without_new_defaults() -> None:
    from support.source_checks import model_source_issues

    for model in (schema.AdsInvoiceDetailData, schema.AdsInvoiceDetail, param.AdsInvoiceDetail):
        for name in model.__annotations__:
            field = model.model_fields[name]
            assert field.description and "\n" not in field.description and "\\n" not in field.description
            assert type(field.examples) is list and len(field.examples) == 1
            json.dumps(field.examples)
            assert field.is_required() and field.default_factory is None
    assert model_source_issues((ROOT / "src/lingxingapi/finance/schema.py").read_text(), {"AdsInvoiceDetailData", "AdsInvoiceDetail"}) == []
    assert model_source_issues((ROOT / "src/lingxingapi/finance/param.py").read_text(), {"AdsInvoiceDetail"}) == []
    values = {name: f.examples[0] for name, f in param.AdsInvoiceDetail.model_fields.items()}
    assert param.AdsInvoiceDetail.model_validate(values).model_dump_params() == values


def test_method_docs_and_signature_explain_actual_matching_and_empty_behavior() -> None:
    doc = inspect.getdoc(FinanceAPI.AdsInvoiceDetail)
    assert "https://apidoc.lingxing.com/new/api-docs/Finance/InvoiceDetail/" in doc
    assert "finance.schema.AdsInvoiceDetail" in doc
    assert "同一条发票记录" in doc and "无匹配时 data 为 None" in doc
    assert "response_count 和 total_count 均为 0" in doc
    assert "不修改大小写或内部字符" in doc
    assert set(inspect.signature(FinanceAPI.AdsInvoiceDetail).parameters) - {"self"} == set(param.AdsInvoiceDetail.model_fields)
    output = doc.split(".. code-block:: python")[2].splitlines()
    for i, line in enumerate(output):
        if line.lstrip().startswith('"') and '\":' in line:
            assert output[i - 1].lstrip().startswith("#")
