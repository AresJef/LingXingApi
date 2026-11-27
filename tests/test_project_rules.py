"""项目规范的正反例及全部已登记接口扫描；不读采集数据、不联网。"""

from __future__ import annotations

from pathlib import Path
import textwrap

import pytest

ROOT = Path(__file__).resolve().parents[1]
from support import source_checks as rules

MODEL = '''
class Row(BaseModel):
    """商品。"""

    value: str = Field(
        description="字段说明 [原字段 'wire']",
        examples=["example"],
        # - - - - - - - - - -
        validation_alias="wire",
    )
'''

DOC = """查询条目。

## Docs
领星接口文档: 基础数据.[条目](https://apidoc.lingxing.com/example/)

Args:
    sid (int): 店铺ID。

Returns:
    basic.schema.Rows: 条目列表。

Examples:
    查看返回值。

    .. code-block:: python

        result = await client.basic.Rows(sid=1)
        print(result.model_dump())

    .. code-block:: python

        {
            # 条目
            "data": [
                {
                    # 标识
                    "id": 1,
                    # 类型
                    "types": ["A"],
                },
            ],
            # 错误
            "errors": [],
        }
"""


@pytest.mark.parametrize("decorator", ("field_validator('value')", "model_validator(mode='before')", "validator('value')", "root_validator(pre=True)"))
@pytest.mark.parametrize("kind", ("direct", "alias", "module"))
def test_validator_cls_annotations_are_rejected_for_all_pydantic_decorators(decorator, kind):
    name = decorator.split("(", 1)[0]
    if kind == "direct":
        imports = f"from pydantic import {name}\n"
    elif kind == "alias":
        imports = f"from pydantic import {name} as validate\n"
        decorator = decorator.replace(name, "validate", 1)
    else:
        imports = "import pydantic as pd\n"
        decorator = "pd." + decorator
    source = imports + f"class Model:\n    @{decorator}\n    @classmethod\n    def check(\n        cls: type[Model],\n        value: object,\n    ) -> object:\n        return value\n"
    assert any("VALIDATOR_CLS" in issue for issue in rules.validator_cls_issues(source))
    assert rules.validator_cls_issues(source.replace("cls: type[Model]", "cls")) == []


@pytest.mark.parametrize("imports,decorator", (("from pydantic.v1 import root_validator as rv", "rv(pre=True)"), ("import pydantic.v1 as pv", "pv.validator('value')"), ("import pydantic.v1", "pydantic.v1.root_validator(pre=True)"), ("from pydantic import v1 as legacy", "legacy.validator('value')")))
def test_legacy_pydantic_imports_and_posonly_cls_are_checked(imports, decorator):
    source = f"{imports}\nclass Model:\n    @classmethod\n    @{decorator}\n    def check(cls: type[Model], /, value: object) -> object:\n        return value\n"
    assert any("VALIDATOR_CLS" in issue for issue in rules.validator_cls_issues(source))


def test_self_ordinary_classmethods_and_non_pydantic_decorators_are_untouched():
    source = textwrap.dedent('''
        from pydantic import model_validator
        from another_library import field_validator
        class Model:
            @model_validator(mode="after")
            def check(self: Model, cls: type[Model]) -> Model:
                return self
            @classmethod
            def build(cls: type[Model], value: object) -> Model:
                return cls()
            @field_validator("value")
            def custom(cls: type[Model], value: object) -> object:
                return value
    ''')
    assert rules.validator_cls_issues(source) == []


def test_cls_scan_covers_nested_schema_parameter_files_without_api_registration(tmp_path):
    files = [tmp_path / "src/lingxingapi" / module / child for module in ("ads", "basic", "fba") for child in ("sub/schema.py", "sub/parameters/models.py")]
    for path in files:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("from pydantic import field_validator\nclass Model:\n    @field_validator('value')\n    def check(cls: type[Model], value: object) -> object: return value\n")
    assert rules.validator_sources(tmp_path) == sorted(files)
    assert all(rules.validator_cls_issues(path.read_text()) for path in rules.validator_sources(tmp_path))


def example_source(value):
    doc = "Existing call.\n\n.. code-block:: python\n\n    result = await client.Rows()\n\n.. code-block:: python\n\n    " + repr(value).replace("Ellipsis", "...")
    return "def Rows():\n    " + repr(doc) + "\n"


def test_gap_restore_accepts_only_empty_or_missing_values_and_single_first_representatives():
    before = {"data": [{"items": [], "text": "", "nullable": None, "zero": 0, "flag": False}, {"second": "omitted display"}], "count": 2}
    after = {"data": [{"items": [{"value": "historical"}], "text": "historical", "nullable": "historical", "zero": 0, "flag": False, "missing": "historical"}], "count": 2}
    assert rules.example_gap_issues(example_source(before), example_source(after)) == []
    assert rules.example_gap_issues(example_source({"data": ["A", Ellipsis]}), example_source({"data": ["A"]})) == []


@pytest.mark.parametrize("before,after", (({"v": 0}, {"v": False}), ({"v": False}, {"v": 0}), ({"v": "current"}, {"v": "historical"}), ({"data": [{"v": "current"}]}, {"data": [{"v": "historical"}]}), ({"v": ""}, {}), ({"data": ["A"]}, {"data": []}), ({"data": ["A"]}, {"data": ["A", "B"]}), ({"v": '{"items":[]}'}, {"v": '{"items":[1]}'})))
def test_gap_restore_rejects_overwriting_nonempty_values_or_dropping_keys(before, after):
    assert any("EXAMPLE_GAP" in issue for issue in rules.example_gap_issues(example_source(before), example_source(after)))


def test_valid_field_layout_and_short_simple_example_are_accepted():
    assert rules.model_source_issues(MODEL) == []
    assert (
        rules.model_source_issues(
            MODEL.replace(
                '        # - - - - - - - - - -\n        validation_alias="wire",\n', ""
            )
        )
        == []
    )


@pytest.mark.parametrize(
    "change,code",
    [
        (lambda s: s.replace("        # - - - - - - - - - -\n", ""), "FIELD_SEPARATOR"),
        (
            lambda s: s.replace("# - - - - - - - - - -", "# ----------"),
            "FIELD_SEPARATOR",
        ),
        (
            lambda s: s.replace(
                "description=\"字段说明 [原字段 'wire']\",",
                'description="line1\\nline2",',
            ),
            "FIELD_DESCRIPTION",
        ),
        (
            lambda s: s.replace(
                "description=\"字段说明 [原字段 'wire']\",",
                'description="line1\\\\nline2",',
            ),
            "FIELD_DESCRIPTION",
        ),
        (
            lambda s: s.replace(
                'examples=["example"]', 'examples=["example", "other"]'
            ),
            "FIELD_EXAMPLES",
        ),
        (
            lambda s: s.replace('examples=["example"]', "examples=[...]"),
            "FIELD_EXAMPLES",
        ),
        (
            lambda s: s.replace("    value:", "    # fmt: off\n    value:"),
            "FMT_CONTROL",
        ),
        (lambda s: s.replace("    value:", "    # fmt: on\n    value:"), "FMT_CONTROL"),
        (
            lambda s: s.replace(
                '        description="字段说明 [原字段 \'wire\']",\n        examples=["example"],',
                '        examples=["example"],\n        description="字段说明 [原字段 \'wire\']",',
            ),
            "FIELD_ORDER",
        ),
        (
            lambda s: s.replace(
                "description=\"字段说明 [原字段 'wire']\"",
                'description="本次实测的字段"',
            ),
            "PUBLIC_WORDING",
        ),
    ],
)
def test_field_violations_are_rejected(change, code):
    assert any(code in issue for issue in rules.model_source_issues(change(MODEL)))


def test_source_scope_ignores_unconnected_class_but_not_connected_parent():
    invalid = MODEL.replace("class Row", "class Legacy").replace(
        "        # - - - - - - - - - -\n", ""
    )
    assert rules.model_source_issues(MODEL + invalid, {"Row"}) == []
    assert rules.model_source_issues(MODEL + invalid, {"Row", "Legacy"})


@pytest.mark.parametrize(
    "control", ["# fmt: off", "# fmt: off  # legacy region", "#fmt:off"]
)
def test_formatter_control_cannot_be_hidden_before_the_selected_class(control):
    assert any(
        "FMT_CONTROL" in issue
        for issue in rules.model_source_issues(control + "\n" + MODEL, {"Row"})
    )


def test_formatter_tokens_inside_string_values_are_not_control_comments():
    assert (
        rules.model_source_issues(
            MODEL.replace('examples=["example"]', 'examples=["# fmt: off"]')
        )
        == []
    )


@pytest.mark.parametrize(
    "value",
    [
        [[]],
        [[1]],
        [[[]]],
        [{"left": [0], "right": [False], "empty": [], "nested": [{"items": [1]}]}],
        ['{"ids":[1,2],"values":["a","b"]}'],
    ],
)
def test_field_examples_accept_single_elements_at_every_depth_and_empty_lists(value):
    source = MODEL.replace('examples=["example"]', f"examples={value!r}")
    assert rules.model_source_issues(source) == []


@pytest.mark.parametrize(
    "value",
    [
        [[1, 2, 3]],
        [{"items": [{"id": 1}, {"id": 2}]}],
        [{"items": [{"children": [[1, 2]]}]}],
        [{"first": [], "second": [[[], []]]}],
    ],
)
def test_field_examples_reject_multiple_elements_at_any_list_depth(value):
    source = MODEL.replace('examples=["example"]', f"examples={value!r}")
    assert any("FIELD_EXAMPLES" in issue for issue in rules.model_source_issues(source))


def test_no_config_field_does_not_keep_an_unused_separator():
    source = MODEL.replace('        validation_alias="wire",\n', "")
    assert any(
        "FIELD_SEPARATOR" in issue for issue in rules.model_source_issues(source)
    )


def test_formatter_controls_for_unconnected_following_class_do_not_belong_to_completed_class():
    source = (
        MODEL + '\n# fmt: off\nclass Legacy:\n    value: str = "untouched"\n# fmt: on\n'
    )
    assert rules.model_source_issues(source, {"Row"}) == []


def test_class_variables_and_private_attributes_are_not_model_fields():
    source = "from typing import ClassVar as Shared\n" + MODEL.replace(
        "    value:",
        "    cache: Shared[str] = 'unchanged'\n    _private: list[str] = []\n    value:",
    )
    assert rules.model_source_issues(source) == []


@pytest.mark.parametrize("name", ["sdk_doc", "unit", "source_declaration", "ordinal"])
def test_unapproved_extra_documentation_metadata_is_rejected(name):
    source = MODEL.replace(
        '        validation_alias="wire",',
        f'        validation_alias="wire",\n        {name}="extra",',
    )
    assert any(
        "FIELD_REDUNDANT_METADATA" in issue
        for issue in rules.model_source_issues(source)
    )


def test_valid_doc_layout_empty_lists_and_short_simple_lists_are_accepted():
    assert rules.docstring_issues(DOC) == []


def test_existing_trailing_ellipsis_is_a_marker_not_a_second_representative():
    assert (
        rules.docstring_issues(DOC.replace('"types": ["A"]', '"types": ["A", ...]'))
        == []
    )


@pytest.mark.parametrize(
    "change,code",
    [
        (lambda s: s.replace('"types": ["A"]', '"types": ["A", "B"]'), "DOC_LIST"),
        (lambda s: s.replace('"types": ["A"]', '"types": [...]'), "DOC_LIST"),
        (lambda s: s.replace('"types": ["A"]', '"types": [..., "A"]'), "DOC_LIST"),
        (lambda s: s.replace("                    # 标识\n", ""), "DOC_FIELD_COMMENT"),
        (
            lambda s: s.replace(
                '                    # 标识\n                    "id": 1,',
                '                    "id": 1,  # 标识',
            ),
            "DOC_FIELD_COMMENT",
        ),
        (
            lambda s: s.replace(
                '                    "id": 1,\n                    # 类型\n                    "types": ["A"],',
                '                    "id": 1, "types": ["A"],',
            ),
            "DOC_FIELD_LAYOUT",
        ),
        (lambda s: s.replace("    basic.schema.Rows:", "    Rows:"), "DOC_RETURNS"),
        (lambda s: s.replace("## Docs", "## Other"), "DOC_SECTIONS"),
        (
            lambda s: s.replace(
                "https://apidoc.lingxing.com/example/", "https://example.com/"
            ),
            "DOC_LINK",
        ),
        (
            lambda s: s.replace("    查看返回值。", "    本次实测已验收通过。"),
            "PUBLIC_WORDING",
        ),
        (lambda s: s.replace("        result =", "    result ="), "DOC_BLOCK_INDENT"),
    ],
)
def test_documentation_violations_are_rejected(change, code):
    assert any(code in issue for issue in rules.docstring_issues(change(DOC)))


def test_methods_without_business_parameters_do_not_need_args():
    doc = DOC.replace("Args:\n    sid (int): 店铺ID。\n\n", "")
    assert rules.docstring_issues(doc, has_parameters=False) == []
    assert any("DOC_SECTIONS" in issue for issue in rules.docstring_issues(doc))


def test_structure_scan_does_not_invent_nonempty_values_from_a_shared_model():
    from pydantic import BaseModel, Field
    from documentation_contract import (
        validate_output_structure,
        validate_public_example,
    )

    class Row(BaseModel):
        value: str = Field(examples=["a different endpoint has this value"])

    assert validate_output_structure({"value": ""}, Row) == {"value": ""}
    with pytest.raises(AssertionError, match="非空"):
        validate_public_example({"value": ""}, Row)


@pytest.mark.parametrize(
    "shown", [{"wire": "x"}, {"value": 1}, {"value": "x", "extra": 1}, {}]
)
def test_static_structure_still_rejects_wrong_public_fields_and_types(shown):
    from pydantic import BaseModel, Field
    from documentation_contract import validate_output_structure

    class Row(BaseModel):
        value: str = Field(validation_alias="wire")

    with pytest.raises((AssertionError, ValueError, TypeError)):
        validate_output_structure(shown, Row)


def test_sd_campaign_bidding_no_example_exception_is_exactly_scoped() -> None:
    source = '''class SdCampaign(BaseModel):
    bidding: StrOrNone2Blank = Field(
        description="SD 广告活动的竞价配置（JSON 字符串）",
        # - - - - - - - - - -
        default="",
    )
'''
    path = "src/lingxingapi/ads/schema.py"
    assert not rules.model_source_issues(source, source_path=path)
    assert rules.model_source_issues(source, source_path="src/lingxingapi/ads/param.py")
    assert rules.model_source_issues(source.replace("SdCampaign", "SbCampaign"), source_path=path)
    assert rules.model_source_issues(source.replace('default=""', 'default="x"'), source_path=path)
    assert rules.model_source_issues(source.replace("        # -", '        examples=[""],\n        # -'), source_path=path)
