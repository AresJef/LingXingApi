"""AdsInvoices static approved example provenance is independent of current fixtures."""
from __future__ import annotations

import ast
import inspect
import json
from pathlib import Path

from documentation_contract import documentation_example, validate_field_examples, validate_public_example
from finance_ads_invoices_contract import WIRE_FIELDS
from lingxingapi.finance import param, schema
from lingxingapi.finance.api import FinanceAPI

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = Path(__file__).parent / "fixtures/documentation/finance_ads_invoices.json"


def test_static_real_example_uses_complete_typed_record_and_unchanged_counts() -> None:
    evidence = json.loads(EXAMPLES.read_bytes())
    call, shown = documentation_example(FinanceAPI.AdsInvoices)
    validate_public_example(shown, schema.AdsInvoices)
    assert shown["data"][-1] is Ellipsis and len(shown["data"]) == 2
    assert shown["data"][0] == evidence["public_output"]["data"][0]
    assert list(shown["data"][0]) == list(WIRE_FIELDS.values())
    assert validate_field_examples(schema.AdsInvoice) == shown["data"][0]
    assert schema.AdsInvoices.model_fields["data"].examples == [[shown["data"][0]]]
    assert shown["response_count"] == evidence["response_count"] == 200
    assert shown["total_count"] == evidence["total_count"] == 1523
    assert shown | {"data": shown["data"][:1]} == evidence["public_output"]
    arguments = {item.arg: ast.literal_eval(item.value) for item in call.keywords}
    request = param.AdsInvoices.model_validate(arguments).model_dump_params()
    assert request["search_type"] == "invoice_id"
    assert request["search_value"] == arguments["search_value"]


def test_schema_parameter_metadata_and_all_example_lists_follow_project_rules() -> None:
    from support.source_checks import model_source_issues

    def visit(
        value: dict[str, int | str] | float | int | list[dict[str, int | str] | int | str] | str,
    ) -> None:
        if type(value) is list:
            assert len(value) <= 1
            for item in value:
                visit(item)
        elif type(value) is dict:
            for item in value.values():
                visit(item)

    for model in (schema.AdsInvoice, schema.AdsInvoices, param.AdsInvoices):
        for name in model.__annotations__:
            if name not in model.model_fields:
                continue
            field = model.model_fields[name]
            assert field.description and "\n" not in field.description and "\\n" not in field.description
            assert isinstance(field.examples, list) and len(field.examples) == 1
            json.dumps(field.examples)
            visit(field.examples[0])
    assert model_source_issues((ROOT / "src/lingxingapi/finance/schema.py").read_text(), {"AdsInvoice", "AdsInvoices"}) == []
    assert model_source_issues((ROOT / "src/lingxingapi/finance/param.py").read_text(), {"AdsInvoices"}) == []
    values = {name: field.examples[0] for name, field in param.AdsInvoices.model_fields.items()}
    param.AdsInvoices.model_validate(values)


def test_method_docs_match_signature_and_do_not_invent_behavior() -> None:
    doc = inspect.getdoc(FinanceAPI.AdsInvoices)
    assert "https://apidoc.lingxing.com/new/api-docs/Finance/InvoiceList/" in doc
    assert "data 为空列表，response_count 和 total_count 都为 0" in doc
    assert "显式code=0、total=0且data=null" in schema.AdsInvoices.model_fields["data"].description
    assert "finance.schema.AdsInvoices" in doc
    assert "不保证精确逐行偏移" in doc and "服务端默认20" in doc
    assert "单边条件可能不产生筛选" in doc and "不转换时区" in doc
    assert "floor(" not in doc
    output = doc.split(".. code-block:: python")[2].splitlines()
    for index, line in enumerate(output):
        if line.lstrip().startswith('"') and '":' in line:
            assert output[index - 1].lstrip().startswith("#")
    assert set(inspect.signature(FinanceAPI.AdsInvoices).parameters) - {"self"} == set(param.AdsInvoices.model_fields)
