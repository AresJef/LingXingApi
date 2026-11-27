"""Summary examples use frozen, qualified real evidence, not later fixture values."""
from __future__ import annotations
from lingxingapi.base.api import _JSONValue
import ast
import inspect
import json
from pathlib import Path

from documentation_contract import documentation_example, validate_field_examples, validate_output_structure
from finance_ledger_summary_contract import WIRE_FIELDS
from lingxingapi.finance import param, schema
from lingxingapi.finance.api import FinanceAPI



def public_examples() -> _JSONValue | dict[str, object]:
    return json.loads((Path(__file__).parent / "fixtures/documentation/finance_ledger_summary.json").read_bytes())


def test_api_call_complete_output_and_field_examples_match_frozen_source() -> None:
    call, shown = documentation_example(FinanceAPI.LedgerSummary)
    validate_output_structure(shown, schema.LedgerSummary)
    assert shown == public_examples()['output']
    assert {keyword.arg: ast.literal_eval(keyword.value) for keyword in call.keywords} == public_examples()['arguments']
    assert validate_field_examples(schema.LedgerSummaryItem) == shown['data'][0]
    assert schema.LedgerSummary.model_fields['data'].examples == [shown['data']]
    assert schema.LedgerSummary.model_fields['message'].examples == [shown['message']]
    assert list(shown['data'][0]) == list(WIRE_FIELDS.values())
    assert param.LedgerSummary.model_validate(public_examples()['arguments']).model_dump_params() == public_examples()['wire']


def test_parameters_keep_qualified_inherited_examples_and_compatibility_boundary() -> None:
    values = public_examples()['parameter_examples']
    for name, value in values.items():
        assert param.LedgerSummary.model_fields[name].examples == [value]
    param.LedgerSummary.model_validate(values)
    for name in set(values) - {'query_dimension', 'reference_id'}:
        assert param.LedgerSummary.model_fields[name].examples == param.LedgerDetail.model_fields[name].examples
    assert values['query_dimension'] == public_examples()['arguments']['query_dimension']
    assert values['reference_id'] is None
    assert {'event_types', 'reference_id'}.isdisjoint(inspect.signature(FinanceAPI.LedgerSummary).parameters)
    assert '公开汇总方法不接收，不能作为汇总筛选' in inspect.getdoc(param.LedgerSummary)


def test_docs_paging_semantics_and_independent_comments_are_preserved() -> None:
    doc = inspect.getdoc(FinanceAPI.LedgerSummary)
    assert 'https://apidoc.lingxing.com/new/api-docs/Finance/summaryQuery/' in doc
    assert '确定整页' in doc and '不保证精确逐行偏移' in doc
    assert 'floor(' not in doc
    output = doc.split('.. code-block:: python')[2].splitlines()
    for index, line in enumerate(output):
        if line.lstrip().startswith('"') and '":' in line:
            assert output[index - 1].lstrip().startswith('#')
    names = list(schema.LedgerSummaryItem.model_fields)
    assert names[-1] == 'summary_date'
    assert names[names.index('transfer_net_qty') + 1] == 'transfer_in_transit_qty'
    formula = inspect.getdoc(schema.LedgerSummaryItem).split('closing_balance = ', 1)[1].split('\n\n', 1)[0]
    assert 'transfer_in_transit_qty' not in formula
