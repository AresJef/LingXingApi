"""Frozen source-backed campaign invoice examples, separate from current fixtures."""
from __future__ import annotations

import ast
import inspect
import json
from pathlib import Path

from documentation_contract import documentation_example, validate_field_examples, validate_public_example
from lingxingapi.finance import param, schema
from lingxingapi.finance.api import FinanceAPI

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = Path(__file__).parent / "fixtures/documentation/finance_ads_campaign_invoices.json"


def test_static_example_reproduces_complete_default_model_output() -> None:
    evidence = json.loads(EXAMPLES.read_bytes())
    call, shown = documentation_example(FinanceAPI.AdsCampaignInvoices)
    validate_public_example(shown, schema.AdsCampaignInvoices)
    assert shown == evidence["public_output"]
    assert validate_field_examples(schema.AdsCampaignInvoice) == shown["data"][0]
    assert schema.AdsCampaignInvoices.model_fields["data"].examples == [shown["data"]]
    assert shown["response_count"] == shown["total_count"] == 1
    assert len(shown["data"][0]["items"]) == 1
    arguments = {item.arg: ast.literal_eval(item.value) for item in call.keywords}
    assert arguments == evidence["arguments"]
    assert param.AdsCampaignInvoices.model_validate(arguments).model_dump_params() == param.AdsCampaignInvoices.model_validate(evidence["arguments"]).model_dump_params()
    assert arguments["invoice_id"] == shown["data"][0]["invoice_id"]
    assert arguments["search_value"] == shown["data"][0]["campaign_name"]
    assert "line_number" not in shown["data"][0]


def test_all_target_model_metadata_follows_rules_without_added_defaults() -> None:
    from support.source_checks import model_source_issues

    def visit(value: dict[str, object] | float | int | list[dict[str, object] | str] | str) -> None:
        if type(value) is list:
            assert len(value) <= 1
            for item in value:
                visit(item)
        elif type(value) is dict:
            for item in value.values():
                visit(item)

    for model in (schema.AdsCampaignInvoice, schema.AdsCampaignInvoices, param.AdsCampaignInvoices):
        for name in model.__annotations__:
            field = model.model_fields[name]
            assert field.description and "\n" not in field.description and "\\n" not in field.description
            assert type(field.examples) is list and len(field.examples) == 1
            json.dumps(field.examples)
            visit(field.examples[0])
            assert field.default_factory is None
            if model is not param.AdsCampaignInvoices or name in {"sid", "invoice_id"}:
                assert field.is_required()
            else:
                assert field.default is None
    assert model_source_issues((ROOT / "src/lingxingapi/finance/schema.py").read_text(), {"AdsCampaignInvoice", "AdsCampaignInvoices"}) == []
    assert model_source_issues((ROOT / "src/lingxingapi/finance/param.py").read_text(), {"AdsCampaignInvoices"}) == []
    values = {name: field.examples[0] for name, field in param.AdsCampaignInvoices.model_fields.items()}
    assert values == json.loads(EXAMPLES.read_bytes())["parameter_examples"]
    param.AdsCampaignInvoices.model_validate(values)


def test_method_docs_match_signature_usage_limits_and_output_annotations() -> None:
    doc = inspect.getdoc(FinanceAPI.AdsCampaignInvoices)
    assert "https://apidoc.lingxing.com/new/api-docs/Finance/InvoiceCampaignList/" in doc
    assert "finance.schema.AdsCampaignInvoices" in doc
    for text in ("同一组发票和筛选条件统一分页", "items顺序可能不同", "单独提供任一参数时可能不筛选", "未匹配商品可能返回未应用商品筛选", "SBV筛选结果可能为空", "可能返回 -1", "不保证精确逐行偏移"):
        assert text in doc
    assert doc.count(".. code-block:: python") == 2
    assert set(inspect.signature(FinanceAPI.AdsCampaignInvoices).parameters) - {"self"} == set(param.AdsCampaignInvoices.model_fields)
    output = doc.split(".. code-block:: python")[2].splitlines()
    for index, line in enumerate(output):
        if line.lstrip().startswith('"') and '\":' in line:
            assert output[index - 1].lstrip().startswith("#")
