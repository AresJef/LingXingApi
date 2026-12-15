"""RenameSellers（返回成功）与 RenameSellers（返回失败）的真实 fixture 契约。"""

from __future__ import annotations

from pathlib import Path

from lingxingapi.basic.api import BasicAPI
from lingxingapi.basic import schema

from response_contract import load_json_bytes
from basic_contract import rename_empty_detail, validate_rename_sellers_fixture
from documentation_contract import validate_documentation, validate_field_examples

FIXTURES = Path(__file__).with_name('fixtures') / 'basic'


def test_RenameSellers_返回成功() -> None:
    parsed = validate_rename_sellers_fixture(FIXTURES / 'rename_sellers_success.json', scenario='success')
    assert parsed.data.success == 1 and parsed.data.failure == 0


def test_RenameSellers_返回失败() -> None:
    path = FIXTURES / 'rename_sellers_failure.json'
    parsed = validate_rename_sellers_fixture(path, scenario='failure')
    wire = load_json_bytes(path.read_bytes())['response']['data']
    assert parsed.data.success == 0 and parsed.data.failure == 1
    assert len(parsed.data.failure_detail) == 1 and parsed.data.failure_detail[0].sid == 0
    assert type(wire['failure_detail'][0]['sid']) is str and wire['failure_detail'][0]['sid'] == '0'


def test_rename_documentation_uses_success_and_preserves_separate_failure_examples() -> None:
    shown = validate_documentation(BasicAPI.RenameSellers, schema.RenameSellersResult, allow_empty=rename_empty_detail)
    expected = validate_rename_sellers_fixture(FIXTURES / 'rename_sellers_success.json', scenario='success')
    assert shown == expected.model_dump()
    failure = validate_rename_sellers_fixture(FIXTURES / 'rename_sellers_failure.json', scenario='failure')
    fields = validate_field_examples(schema.RenameSellers)
    assert fields["failure_detail"] == failure.data.model_dump()["failure_detail"]
    assert schema.RenameSellers.model_fields['failure'].examples == [1]
