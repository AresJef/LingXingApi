"""PackingGroups documentation preserves a complete informative public structure example."""
from __future__ import annotations

from typing import IO
from pydantic import BaseModel
import ast
from copy import deepcopy
import inspect
import json
from pathlib import Path
from typing import get_type_hints
from pydantic import ValidationError
import pytest
from documentation_contract import documentation_example, validate_output_structure
from lingxingapi.fba.api import FbaAPI
from lingxingapi.fba import schema,param


@pytest.fixture(autouse=True)
def mutable_data_reads(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    attempted = []
    original = Path.open

    def guarded(path: Path, *args: object, **kwargs: object) -> IO[bytes] | IO[str]:
        if {"data_raw", "data_pass", "fixtures"}.intersection(path.parts):
            attempted.append(path)
            raise AssertionError("Static documentation must not read mutable data")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded)
    return attempted


def test_method_keeps_complete_nonempty_structure_and_explains_empty_ambiguity() -> None:
    doc=inspect.getdoc(FbaAPI.PackingGroups)
    assert all(word in doc for word in ('Args:', 'Returns:', 'Examples:', '不分页', '也可能返回空列表', 'https://apidoc.lingxing.com/new/api-docs/FBA/ListPackingGroupItems/'))
    assert all(word not in doc for word in (':param ', '****', '```', '实测', '采集'))
    call,shown=documentation_example(FbaAPI.PackingGroups)
    validate_output_structure(shown, schema.PackingGroups)
    assert len(shown['data'])==shown['response_count']==shown['total_count']==1
    group=shown['data'][0]
    assert set(group)==set(schema.PackingGroup.model_fields) and group['items']
    item=group['items'][0]
    assert set(item)==set(schema.StaPlanItem.model_fields) and item['item_qty']==44
    assert '查询并打印结果。' in doc
    assert shown['data'] == schema.PackingGroups.model_fields['data'].examples[0]
    values={item.arg:ast.literal_eval(item.value) for item in call.keywords}
    body = param.StaID.model_validate_params(values)
    assert body['sid'] > 0
    # The example must replay through the actual existing flattened SDK contract.
    from fba_packing_groups_contract import validate_packing_groups_response
    from test_fba_sta_plan_detail_documentation import wire
    envelope=wire(schema.PackingGroups,deepcopy(shown))
    envelope.pop('response_count')
    envelope.pop('total')
    envelope['data']={'inboundPlanId':body['inboundPlanId'],'packingGroupList':envelope['data']}
    assert validate_packing_groups_response(envelope).model_dump(mode='json')==shown
    assert set(shown)==set(schema.PackingGroups.model_fields)
    assert get_type_hints(FbaAPI.PackingGroups)['return'] is schema.PackingGroups


def test_static_documentation_succeeds_when_mutable_data_reads_are_blocked(mutable_data_reads: list[Path]) -> None:
    assert Path(__file__).read_text(encoding="utf-8").startswith('"""')
    test_method_keeps_complete_nonempty_structure_and_explains_empty_ambiguity()
    assert mutable_data_reads == []


@pytest.mark.parametrize("directory", ("external/data_raw", "external/data_pass", "tests/fixtures"))
def test_mutable_data_read_guard_still_allows_source_reads(directory: str) -> None:
    with pytest.raises(AssertionError, match="must not read mutable data"):
        (Path(__file__).parents[1] / directory / "not-read.json").read_bytes()
    assert Path(__file__).read_text(encoding="utf-8").startswith('"""')


@pytest.mark.parametrize("path, field, replacement", [
    ((), "code", False),
    (("data", 0), "packing_group_id", 1),
    (("data", 0, "items", 0), "item_qty", 44.0),
])
@pytest.mark.parametrize("change", ("missing", "extra", "wrong_type"))
def test_static_documentation_rejects_invalid_public_output(
    monkeypatch: pytest.MonkeyPatch, mutable_data_reads: list[Path], path: tuple[str | int, ...], field: str, replacement: object, change: str,
) -> None:
    call, shown = documentation_example(FbaAPI.PackingGroups)
    target = shown
    for key in path:
        target = target[key]
    if change == "missing":
        target.pop(field)
    elif change == "extra":
        target["unexpected_public_field"] = 1
    else:
        target[field] = replacement
    monkeypatch.setitem(globals(), "documentation_example", lambda method: (call, shown))
    with pytest.raises((AssertionError, ValidationError)):
        test_method_keeps_complete_nonempty_structure_and_explains_empty_ambiguity()
    assert mutable_data_reads == []


@pytest.mark.parametrize('model',(schema.PackingGroup,schema.PackingGroups))
def test_own_fields_have_complete_sourced_metadata(model: type[BaseModel]) -> None:
    for name in model.__annotations__:
        field=model.model_fields[name]
        assert field.description and '\n' not in field.description
        assert type(field.examples) is list and len(field.examples)==1
        json.dumps(field.examples,allow_nan=False)
    if model is schema.PackingGroups:
        assert model.model_fields['data'].examples[0], 'data元数据也须保留有信息量的包装组结构示例'


def test_flatten_validator_documents_and_annotates_its_preserved_behavior() -> None:
    fn=schema.PackingGroups._flatten_data
    assert inspect.getdoc(fn) and all(p.annotation is not inspect.Parameter.empty for p in inspect.signature(fn).parameters.values())
    assert get_type_hints(fn)['return'] == dict[str, object]
