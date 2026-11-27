"""Frozen authoring evidence, independent of subsequently recollected fixtures."""
from __future__ import annotations

from lingxingapi.base.api import _JSONValue
import ast
import inspect
import json
from pathlib import Path

from documentation_contract import documentation_example, validate_field_examples, validate_output_structure
from lingxingapi.finance import param, schema
from lingxingapi.finance.api import FinanceAPI



def public_examples() -> _JSONValue | dict[str, object]:
    return json.loads((Path(__file__).parent / "fixtures/documentation/finance_ledger_detail.json").read_bytes())


def test_docstring_call_output_and_field_examples_match_frozen_evidence() -> None:
    call, shown = documentation_example(FinanceAPI.LedgerDetail)
    validate_output_structure(shown, schema.LedgerDetail)
    assert shown == public_examples()["output"]
    assert len(shown["data"]) == 1
    values = {k.arg: ast.literal_eval(k.value) for k in call.keywords}
    assert values == public_examples()["arguments"]
    assert values["disposition"] == "UNSELLABLE" and len(values["fnskus"]) == 1
    assert validate_field_examples(schema.LedgerDetailItem) == shown["data"][0]
    assert schema.LedgerDetail.model_fields["data"].examples == [shown["data"]]
    assert schema.LedgerDetail.model_fields["message"].examples == [shown["message"]]
    assert param.LedgerDetail.model_validate(public_examples()["arguments"]).model_dump_params() == public_examples()["wire"]


def test_parameter_examples_and_paging_guidance_do_not_claim_row_slicing() -> None:
    values = public_examples()["parameter_examples"]
    for name, value in values.items():
        assert param.LedgerDetail.model_fields[name].examples == [value]
    param.LedgerDetail.model_validate(values)
    doc = inspect.getdoc(FinanceAPI.LedgerDetail)
    assert "https://apidoc.lingxing.com/new/api-docs/Finance/centerOdsDetailQuery/" in doc
    assert "确定整页" in doc and "不是精确行截取" in doc
    assert "floor(" not in doc
    for model in (param.LedgerDetail, param.LedgerSummary):
        description = model.model_fields["offset"].description
        assert "确定整页" not in description and "不是精确行截取" not in description
    output = doc.split(".. code-block:: python")[2].splitlines()
    for i, line in enumerate(output):
        if line.lstrip().startswith('"') and '":' in line:
            assert output[i - 1].lstrip().startswith("#")
