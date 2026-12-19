"""项目规范的正反例及全部已登记接口扫描；不读采集数据、不联网。"""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import socket
import stat
import subprocess
import sys
import tarfile
import textwrap
import tomllib
import zipfile
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import Mock

import pytest
from support import conventions, hygiene_checks as hygiene
from support import source_checks as rules

PRIVATE_ROOT = "tools" + "/"
ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "check_project_rules", ROOT / "scripts/check_project_rules.py"
)
assert spec is not None and spec.loader is not None
rules_cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rules_cli)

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


@pytest.mark.parametrize(
    "decorator",
    (
        "field_validator('value')",
        "model_validator(mode='before')",
        "validator('value')",
        "root_validator(pre=True)",
    ),
)
@pytest.mark.parametrize("kind", ("direct", "alias", "module"))
def test_validator_cls_annotations_are_rejected_for_all_pydantic_decorators(
    decorator: str, kind: str
) -> None:
    name = decorator.split("(", 1)[0]
    if kind == "direct":
        imports = f"from pydantic import {name}\n"
    elif kind == "alias":
        imports = f"from pydantic import {name} as validate\n"
        decorator = decorator.replace(name, "validate", 1)
    else:
        imports = "import pydantic as pd\n"
        decorator = "pd." + decorator
    source = (
        imports
        + f"class Model:\n    @{decorator}\n    @classmethod\n    def check(\n        cls: type[Model],\n        value: object,\n    ) -> object:\n        return value\n"
    )
    assert any("VALIDATOR_CLS" in issue for issue in rules.validator_cls_issues(source))
    assert rules.validator_cls_issues(source.replace("cls: type[Model]", "cls")) == []


@pytest.mark.parametrize(
    "imports,decorator",
    (
        ("from pydantic.v1 import root_validator as rv", "rv(pre=True)"),
        ("import pydantic.v1 as pv", "pv.validator('value')"),
        ("import pydantic.v1", "pydantic.v1.root_validator(pre=True)"),
        ("from pydantic import v1 as legacy", "legacy.validator('value')"),
    ),
)
def test_legacy_pydantic_imports_and_posonly_cls_are_checked(
    imports: str, decorator: str
) -> None:
    source = f"{imports}\nclass Model:\n    @classmethod\n    @{decorator}\n    def check(cls: type[Model], /, value: object) -> object:\n        return value\n"
    assert any("VALIDATOR_CLS" in issue for issue in rules.validator_cls_issues(source))


def test_self_ordinary_classmethods_and_non_pydantic_decorators_are_untouched() -> None:
    source = textwrap.dedent("""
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
    """)
    assert rules.validator_cls_issues(source) == []


def test_cls_scan_covers_nested_schema_parameter_files_without_api_registration(
    tmp_path: Path,
) -> None:
    files = [
        tmp_path / "src/lingxingapi" / module / child
        for module in (*rules_cli._load_api_modules(ROOT), "base")
        for child in ("sub/schema.py", "sub/parameters/models.py", "other.py")
    ]
    for path in files:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "from pydantic import field_validator\nclass Model:\n    @field_validator('value')\n    def check(cls: type[Model], value: object) -> object: return value\n"
        )
    assert rules.validator_sources(tmp_path) == sorted(files)
    assert all(
        rules.validator_cls_issues(path.read_text())
        for path in rules.validator_sources(tmp_path)
    )


def example_source(value: object) -> str:
    doc = (
        "Existing call.\n\n.. code-block:: python\n\n    result = await client.Rows()\n\n.. code-block:: python\n\n    "
        + repr(value).replace("Ellipsis", "...")
    )
    return "def Rows():\n    " + repr(doc) + "\n"


def test_gap_restore_accepts_only_empty_or_missing_values_and_single_first_representatives() -> (
    None
):
    before = {
        "data": [
            {"items": [], "text": "", "nullable": None, "zero": 0, "flag": False},
            {"second": "omitted display"},
        ],
        "count": 2,
    }
    after = {
        "data": [
            {
                "items": [{"value": "historical"}],
                "text": "historical",
                "nullable": "historical",
                "zero": 0,
                "flag": False,
                "missing": "historical",
            }
        ],
        "count": 2,
    }
    assert rules.example_gap_issues(example_source(before), example_source(after)) == []
    assert (
        rules.example_gap_issues(
            example_source({"data": ["A", Ellipsis]}), example_source({"data": ["A"]})
        )
        == []
    )


@pytest.mark.parametrize(
    "before,after",
    (
        ({"v": 0}, {"v": False}),
        ({"v": False}, {"v": 0}),
        ({"v": "current"}, {"v": "historical"}),
        ({"data": [{"v": "current"}]}, {"data": [{"v": "historical"}]}),
        ({"v": ""}, {}),
        ({"data": ["A"]}, {"data": []}),
        ({"data": ["A"]}, {"data": ["A", "B"]}),
        ({"v": '{"items":[]}'}, {"v": '{"items":[1]}'}),
    ),
)
def test_gap_restore_rejects_overwriting_nonempty_values_or_dropping_keys(
    before: object, after: object
) -> None:
    assert any(
        "EXAMPLE_GAP" in issue
        for issue in rules.example_gap_issues(
            example_source(before), example_source(after)
        )
    )


def test_valid_field_layout_and_short_simple_example_are_accepted() -> None:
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
def test_field_violations_are_rejected(change: str, code: str) -> None:
    assert any(code in issue for issue in rules.model_source_issues(change(MODEL)))


def test_source_scope_ignores_unconnected_class_but_not_connected_parent() -> None:
    invalid = MODEL.replace("class Row", "class Legacy").replace(
        "        # - - - - - - - - - -\n", ""
    )
    assert rules.model_source_issues(MODEL + invalid, {"Row"}) == []
    assert rules.model_source_issues(MODEL + invalid, {"Row", "Legacy"})


@pytest.mark.parametrize(
    "control", ["# fmt: off", "# fmt: off  # legacy region", "#fmt:off"]
)
def test_formatter_control_cannot_be_hidden_before_the_selected_class(
    control: str,
) -> None:
    assert any(
        "FMT_CONTROL" in issue
        for issue in rules.model_source_issues(control + "\n" + MODEL, {"Row"})
    )


def test_formatter_tokens_inside_string_values_are_not_control_comments() -> None:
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
def test_field_examples_accept_single_elements_at_every_depth_and_empty_lists(
    value: object,
) -> None:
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
def test_field_examples_reject_multiple_elements_at_any_list_depth(
    value: object,
) -> None:
    source = MODEL.replace('examples=["example"]', f"examples={value!r}")
    assert any("FIELD_EXAMPLES" in issue for issue in rules.model_source_issues(source))


def test_no_config_field_does_not_keep_an_unused_separator() -> None:
    source = MODEL.replace('        validation_alias="wire",\n', "")
    assert any(
        "FIELD_SEPARATOR" in issue for issue in rules.model_source_issues(source)
    )


def test_formatter_controls_for_unconnected_following_class_do_not_belong_to_completed_class() -> (
    None
):
    source = (
        MODEL + '\n# fmt: off\nclass Legacy:\n    value: str = "untouched"\n# fmt: on\n'
    )
    assert rules.model_source_issues(source, {"Row"}) == []


def test_class_variables_and_private_attributes_are_not_model_fields() -> None:
    source = "from typing import ClassVar as Shared\n" + MODEL.replace(
        "    value:",
        "    cache: Shared[str] = 'unchanged'\n    _private: list[str] = []\n    value:",
    )
    assert rules.model_source_issues(source) == []


@pytest.mark.parametrize("name", ["sdk_doc", "unit", "source_declaration", "ordinal"])
def test_unapproved_extra_documentation_metadata_is_rejected(name: str) -> None:
    source = MODEL.replace(
        '        validation_alias="wire",',
        f'        validation_alias="wire",\n        {name}="extra",',
    )
    assert any(
        "FIELD_REDUNDANT_METADATA" in issue
        for issue in rules.model_source_issues(source)
    )


def test_valid_doc_layout_empty_lists_and_short_simple_lists_are_accepted() -> None:
    assert rules.docstring_issues(DOC) == []


def test_existing_trailing_ellipsis_is_a_marker_not_a_second_representative() -> None:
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
def test_documentation_violations_are_rejected(change: str, code: str) -> None:
    assert any(code in issue for issue in rules.docstring_issues(change(DOC)))


def test_methods_without_business_parameters_do_not_need_args() -> None:
    doc = DOC.replace("Args:\n    sid (int): 店铺ID。\n\n", "")
    assert rules.docstring_issues(doc, has_parameters=False) == []
    assert any("DOC_SECTIONS" in issue for issue in rules.docstring_issues(doc))


def test_structure_scan_does_not_invent_nonempty_values_from_a_shared_model() -> None:
    from documentation_contract import (
        validate_output_structure,
        validate_public_example,
    )
    from pydantic import BaseModel, Field

    class Row(BaseModel):
        value: str = Field(examples=["a different endpoint has this value"])

    assert validate_output_structure({"value": ""}, Row) == {"value": ""}
    with pytest.raises(AssertionError, match="非空"):
        validate_public_example({"value": ""}, Row)


@pytest.mark.parametrize(
    "shown", [{"wire": "x"}, {"value": 1}, {"value": "x", "extra": 1}, {}]
)
def test_static_structure_still_rejects_wrong_public_fields_and_types(
    shown: object,
) -> None:
    from documentation_contract import validate_output_structure
    from pydantic import BaseModel, Field

    class Row(BaseModel):
        value: str = Field(validation_alias="wire")

    with pytest.raises((AssertionError, ValueError, TypeError)):
        validate_output_structure(shown, Row)


def test_sd_campaign_bidding_requires_regular_examples() -> None:
    source = """class SdCampaign(BaseModel):
    bidding: StrOrNone2Blank = Field(
        description="SD 广告活动的竞价配置（JSON 字符串）",
        # - - - - - - - - - -
        default="",
    )
"""
    assert any("FIELD_ORDER" in issue for issue in rules.model_source_issues(source))
    complete = source.replace("        # -", '        examples=[""],\n        # -')
    assert not rules.model_source_issues(complete)


def test_project_gate_rejects_cls_annotation_on_an_unregistered_ads_validator(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = ROOT / "src/lingxingapi/ads/param.py"
    original = Path.read_text
    extra = "\nclass Unregistered:\n    @field_validator('value')\n    def check(cls: type[Unregistered], value: object) -> object: return value\n"
    monkeypatch.setattr(
        Path,
        "read_text",
        lambda selected, *args, **kwargs: (
            original(selected, *args, **kwargs) + extra
            if selected == path
            else original(selected, *args, **kwargs)
        ),
    )
    assert any(
        "ads/param.py" in issue and "VALIDATOR_CLS" in issue
        for issue in rules_cli.scan_project(ROOT)["issues"]
    )


def test_gap_restore_rejects_call_or_prose_changes_and_requires_a_baseline() -> None:
    before = example_source({"v": ""})
    assert rules.example_gap_issues(
        before, example_source({"v": "filled"}).replace("Existing call", "Changed call")
    )
    assert any(
        "空缺回补" in issue
        for issue in rules_cli.scan_project(ROOT, example_gaps_only=True)["issues"]
    )


def test_gap_comparison_is_opt_in_and_implies_documentation_only(
    tmp_path: Path,
) -> None:
    before = tmp_path / "before"
    shutil.copytree(ROOT / "tests/fixtures", before / "tests/fixtures")
    shutil.copytree(
        ROOT / "src/lingxingapi",
        before / "src/lingxingapi",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    assert rules_cli.scan_project(ROOT)["example_gap_check"] == "not_run"
    result = rules_cli.scan_project(ROOT, baseline=before, example_gaps_only=True)
    assert result["issues"] == []
    assert result["example_gap_check"] == "with_baseline"
    path = before / "src/lingxingapi/fba/api.py"
    original = path.read_text()
    anchor = '"message": "操作成功"'
    assert anchor in original
    path.write_text(original.replace(anchor, '"message": "synthetic baseline"', 1))
    assert rules_cli.scan_project(ROOT, baseline=before, docs_only=True)["issues"] == []
    assert any(
        "EXAMPLE_GAP" in issue
        for issue in rules_cli.scan_project(
            ROOT, baseline=before, example_gaps_only=True
        )["issues"]
    )
    path.write_text(original + "\nRUNTIME_CHANGE = 1\n")
    assert any(
        "SEMANTICS" in issue
        for issue in rules_cli.scan_project(
            ROOT, baseline=before, example_gaps_only=True
        )["issues"]
    )


def test_registered_project_has_no_objective_convention_violations() -> None:
    result = rules_cli.scan_project(ROOT)
    assert result["registered_scenes"] > result["registered_methods"] > 0
    assert result["models"]
    assert result["unconnected_methods"]
    assert result["issues"] == [], "\n".join(result["issues"])


def test_registered_scope_includes_models_called_by_validators() -> None:
    from lingxingapi.basic.param import RenameSeller

    _, models, _ = rules_cli.registered_scope(ROOT)
    assert RenameSeller in models
    assert all(model.__name__ != "DspReports" for model in models)


def test_project_scan_checks_fields_of_a_validator_model_dependency(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = ROOT / "src/lingxingapi/basic/param.py"
    original = Path.read_text
    source = original(path)
    anchor = 'description="新的店铺名称",'
    assert anchor in source
    changed = source.replace(anchor, 'description="新的\\n店铺名称",', 1)

    def read_text(selected: Path, *args: object, **kwargs: object) -> str:
        if selected == path:
            return changed
        return original(selected, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read_text)
    assert any(
        "basic/param.py" in issue and "FIELD_DESCRIPTION" in issue
        for issue in rules_cli.scan_project(ROOT)["issues"]
    )


@pytest.mark.parametrize(
    "change,code", [("argument", "DOC_PARAMETERS"), ("return", "DOC_RETURNS")]
)
def test_project_scan_checks_documented_parameter_and_return_model_names(
    monkeypatch: pytest.MonkeyPatch, change: str, code: str
) -> None:
    from lingxingapi.basic.api import BasicAPI

    method = BasicAPI.States
    doc = method.__doc__
    if change == "argument":
        assert "country_code (" in doc
        doc = doc.replace("country_code (", "nonexistent_parameter (")
    else:
        assert "basic.schema.States:" in doc
        doc = doc.replace("basic.schema.States:", "basic.schema.DoesNotExist:")
    monkeypatch.setattr(method, "__doc__", doc)
    assert any(
        code in issue and "States" in issue
        for issue in rules_cli.scan_project(ROOT)["issues"]
    )


def test_documentation_only_scan_rejects_a_sdk_file_deleted_since_baseline(
    tmp_path: Path,
) -> None:
    before = tmp_path / "before"
    sdk = before / "src/lingxingapi"
    shutil.copytree(
        ROOT / "src/lingxingapi", sdk, ignore=shutil.ignore_patterns("__pycache__")
    )
    deleted = sdk / "deleted_only_in_before.py"
    deleted.write_text("VALUE = 1\n")
    result = rules_cli.scan_project(ROOT, baseline=before, docs_only=True)
    assert any(
        "deleted_only_in_before.py" in issue and "SEMANTICS" in issue
        for issue in result["issues"]
    )


def put(path: Path, content: str = "") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def synthetic_sdk(root: Path) -> None:
    modules = rules_cli._load_api_modules(ROOT)
    entries = ", ".join(f"{name!r}: {cls}" for name, cls in modules.items())
    future = "from __future__ import annotations\n"
    put(root / "src/lingxingapi/api.py", future + f"API_MODULES = MappingProxyType({{{entries}}})\n")
    for module in modules:
        body = f"class {modules[module]}:\n    async def States(self): ...\n" if module == "basic" else ""
        put(root / "src/lingxingapi" / module / "api.py", future + body)


MANUAL_HEADER = "| 编号 | 适用方法 | 忽略建模路径 | 边界 | 决定及证据 |\n| --- | --- | --- | --- | --- |"
MANUAL_BANNED = (
    "**受控停用名**。门禁直接读取下表。\n\n"
    "| 匹配方式 | 停用名 |\n| --- | --- |\n"
    "| `exact` | `sku`, `skus`, `currency_icon`, `remark` |\n"
    "| `suffix` | `_time_local`, `_time_cnt`, `_remark` |\n"
)


def manual_text(
    a: tuple[str, ...] | None = None,
    b: tuple[str, ...] | None = None,
    c: tuple[str, ...] | None = None,
    *,
    banned: str = MANUAL_BANNED,
    header: str = MANUAL_HEADER,
) -> str:
    """合法的手册模板：每个附录至少一行；未给出的附录用无授权的最小行，显式 ``()`` 表示空表体。"""
    titles = conventions.APPENDICES
    minimal = {
        "A": ("| A01 | basic.States | — | 边界 | 决定 |",),
        "B": ("| B01 | basic.States | — | 边界 | 决定 |",),
        "C": ("| C01 | basic.States | — | 边界 | 决定 |",),
    }
    a, b, c = (minimal[k] if rows is None else rows for k, rows in zip("ABC", (a, b, c), strict=True))
    sections = [f"## {titles[k]}\n\n{header}\n" + "".join(f"{row}\n" for row in rows)
                for k, rows in zip("ABC", (a, b, c), strict=True)]
    return f"# 手册\n\n## 2. 词典\n\n{banned}\n## 3. 其他\n\n" + "\n".join(sections)


def governance(root: Path) -> None:
    for name in hygiene.REQUIRED:
        path = put(root / name)
        if path.name == "SKILL.md":
            put(path, f"---\nname: {path.parent.name}\ndescription: public\n---\n")
    put(root / hygiene.CONVENTIONS, manual_text())
    put(
        root / "orca.yaml",
        "scripts:\n  setup: bash scripts/orca_setup.sh\nsetupAgentStartupPolicy: wait-for-setup\n",
    )
    (root / "scripts/orca_setup.sh").chmod(0o755)
    put(root / "AGENTS.md", "[docs](docs/architecture.md#overview)")
    put(root / "CLAUDE.md", "@AGENTS.md\n")
    skills = root / ".claude/skills"
    skills.mkdir(parents=True)
    for skill in hygiene.SKILLS:
        (skills / skill).symlink_to(f"../../.agents/skills/{skill}", target_is_directory=True)


def git(root: Path, *args: str) -> None:
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Tester",
            "-c",
            "user.email=test@example.org",
            "-c",
            "commit.gpgsign=false",
            *args,
        ],
        cwd=root,
        check=True,
    )


@pytest.mark.parametrize("with_git", [False, True])
def test_claude_skill_links(tmp_path: Path, with_git: bool) -> None:
    governance(tmp_path)
    if with_git:
        git(tmp_path, "init", "-q")
        git(tmp_path, "add", "-f", ".")
    assert hygiene.hygiene_issues(tmp_path) == []
    skills = tmp_path / ".claude/skills"
    for skill in hygiene.SKILLS:
        link = skills / skill
        link.unlink()
        assert hygiene.hygiene_issues(tmp_path) == [f".claude/skills/{skill}: MISSING_FILE"]
        link.symlink_to(f"../../.agents/skills/{skill}", target_is_directory=True)
    (skills / "extra").symlink_to(tmp_path / "docs", target_is_directory=True)
    assert hygiene.hygiene_issues(tmp_path) == [".claude/skills/extra: SYMLINK"]


@pytest.mark.parametrize(
    "replacement",
    ["file", "directory", "absolute", "equivalent", "wrong", "outside", "private", "local"],
)
def test_claude_skill_replacement(tmp_path: Path, replacement: str) -> None:
    governance(tmp_path)
    skill = hygiene.SKILLS[0]
    relative = Path(".claude/skills") / skill
    link = tmp_path / relative
    link.unlink()
    if replacement == "file":
        put(link)
    elif replacement == "directory":
        link.mkdir()
    else:
        targets = {
            "absolute": str(tmp_path / ".agents/skills" / skill),
            "equivalent": f"./../../.agents/skills/{skill}",
            "wrong": f"../../.agents/skills/{hygiene.SKILLS[1]}",
            "outside": "../../../outside",
            "private": f"../../{PRIVATE_ROOT}demo",
            "local": "../../.agents/skills/local-demo",
        }
        link.symlink_to(targets[replacement], target_is_directory=True)
    assert hygiene.hygiene_issues(tmp_path) == [f"{relative}: SYMLINK"]


@pytest.mark.parametrize(
    "folder", [".claude", ".claude/skills", ".agents", ".agents/skills", f".agents/skills/{hygiene.SKILLS[0]}"]
)
def test_claude_rejects_linked_directories(tmp_path: Path, folder: str) -> None:
    root = tmp_path / "repo"
    governance(root)
    directory = root / folder
    moved = directory.rename(tmp_path / "moved")
    directory.symlink_to(moved, target_is_directory=True)
    assert f".claude/skills/{hygiene.SKILLS[0]}: SYMLINK" in hygiene.hygiene_issues(root)


@pytest.mark.parametrize("content", ["", "other\n", "@AGENTS.md\n# extra", "@AGENTS.md\n\n", "@AGENTS.md\x00\n"])
def test_claude_import_must_stand_alone(tmp_path: Path, content: str) -> None:
    governance(tmp_path)
    put(tmp_path / "CLAUDE.md", content)
    assert hygiene.hygiene_issues(tmp_path) == ["CLAUDE.md: expected only @AGENTS.md"]


def test_governance_requires_every_entry(tmp_path: Path) -> None:
    governance(tmp_path)
    assert hygiene.hygiene_issues(tmp_path) == []
    for name in hygiene.REQUIRED:
        path = tmp_path / name
        saved = path.rename(tmp_path / "backup")
        assert hygiene.hygiene_issues(tmp_path)
        saved.rename(path)
    (tmp_path / "scripts/orca_setup.sh").chmod(0o644)
    if sys.platform != "win32":
        assert hygiene.hygiene_issues(tmp_path)


@pytest.mark.parametrize(
    "name,content",
    [
        (hygiene.CONVENTIONS, f"{PRIVATE_ROOT}private"),
        ("AGENTS.md", "\n" * 151),
        ("AGENTS.md", "[old](PROJECT_RULES.md)"),
        ("README.md", "[bad][ref]\n\n[ref]: missing.md"),
        ("docs/guide.md", f"[bad](../{PRIVATE_ROOT}private)"),
        (".agents/more.md", "[missing](gone.md)"),
        (
            "orca.yaml",
            "scripts: {setup: scripts/orca_setup.sh}\nsetupAgentStartupPolicy: wait-for-setup\nsharedDirectories: [tools]",
        ),
        ("orca.yaml", "scripts: {}"),
        (
            f".agents/skills/{hygiene.SKILLS[0]}/SKILL.md",
            "---\nname: wrong\ndescription: valid\n---",
        ),
        (
            f".agents/skills/{hygiene.SKILLS[0]}/SKILL.md",
            f"---\nname: {hygiene.SKILLS[0]}\ndescription: ''\n---",
        ),
        (f".agents/skills/{hygiene.SKILLS[0]}/SKILL.md", "---\nname: [\n---"),
    ],
)
def test_invalid_governance(tmp_path: Path, name: str, content: str) -> None:
    governance(tmp_path)
    put(tmp_path / name, content)
    assert hygiene.hygiene_issues(tmp_path)


def test_mypy_sdk_scope() -> None:
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]
    mypy = config["mypy"]
    assert mypy["files"] == ["src/lingxingapi"]
    assert "overrides" not in mypy
    assert mypy["plugins"] == ["pydantic.mypy"]
    assert config["pydantic-mypy"] == {"init_typed": True, "init_forbid_extra": True}


@pytest.mark.parametrize("cache", [
    Path(".pytest_cache/v/cache/nodeids"),
    Path(".mypy_cache/3.13/example.meta.json"),
])
def test_local_cache_ignored_only_without_git(tmp_path: Path, cache: Path) -> None:
    governance(tmp_path)
    nodeids = ["test_example[/Us" + "ers/alice]", "test_example[Mac" + "Book]"]
    put(tmp_path / cache, json.dumps(nodeids))
    assert hygiene.hygiene_issues(tmp_path) == []

    git(tmp_path, "init", "-q")
    git(tmp_path, "add", "-f", str(cache))
    assert hygiene.hygiene_issues(tmp_path) == [f"{cache}:1: PRIVATE_TEXT"]

    put(tmp_path / cache, json.dumps(["test_example"]))
    git(tmp_path, "add", "-f", str(cache))
    assert hygiene.hygiene_issues(tmp_path) == []


@pytest.mark.parametrize("cache", [
    Path(".mypy_cache/3.13/cache.0.db"),
    Path("nested/.PYTEST_CACHE/v/cache/data.bin"),
    Path("src/__pycache__/mod.cpython-313.pyc"),
])
def test_tracked_binary_cache_rejected_by_path(tmp_path: Path, cache: Path) -> None:
    governance(tmp_path)
    database = b"SQLite format 3\x00" + b"/Us" + b"ers/alice/project"
    put(tmp_path / cache).write_bytes(database)
    assert hygiene.hygiene_issues(tmp_path) == []

    git(tmp_path, "init", "-q")
    git(tmp_path, "add", "-f", str(cache))
    assert hygiene.hygiene_issues(tmp_path) == [f"{cache}: FORBIDDEN_PATH"]


def test_tracked_binary_outside_cache_is_skipped(tmp_path: Path) -> None:
    governance(tmp_path)
    asset = Path("assets/example.bin")
    put(tmp_path / asset).write_bytes(b"\x00/Us" + b"ers/alice/project")
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", str(asset))
    assert hygiene.hygiene_issues(tmp_path) == []


def test_local_files_rejected_before_read_only_in_public_inventory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    governance(tmp_path)
    put(tmp_path / ".gitignore", ".DS_Store\n")
    put(tmp_path / "src/.gitignore", "test_*.py\ntest.py\n")
    for name in (
        "src/lingxingapi/tools/api.py",
        "src/lingxingapi/test_example.py",
        "src/test_data.json",
        "tests/test_tools_new.py",
    ):
        put(tmp_path / name)
    names = (
        "src/test.py",
        "src/test_sales.py",
        "src/TEST_custom.py",
        "src/testLegacy.PY",
        "src/.DS_Store",
        "tests/.DS_Store",
        "tests/fixtures/.DS_Store",
        "docs/nested/.ds_store",
    )
    private = {put(tmp_path / name) for name in names}
    original = Path.read_bytes

    def guard(path: Path) -> bytes:
        assert path not in private
        return original(path)

    monkeypatch.setattr(Path, "read_bytes", guard)
    expected = sorted(f"{name}: FORBIDDEN_PATH" for name in names)
    assert hygiene.hygiene_issues(tmp_path) == expected

    git(tmp_path, "init", "-q")
    assert hygiene.hygiene_issues(tmp_path) == []
    git(tmp_path, "add", "-f", ".")
    assert hygiene.hygiene_issues(tmp_path) == expected


def test_markdown_rejects_existing_local_files(tmp_path: Path) -> None:
    governance(tmp_path)
    git(tmp_path, "init", "-q")
    names = ("src/test_sales.py", "src/.DS_Store")
    for name in names:
        put(tmp_path / name)
    put(tmp_path / "README.md", "".join(f"[local]({name})\n" for name in names))
    assert hygiene.hygiene_issues(tmp_path) == [
        f"README.md: BROKEN_LINK {name}" for name in names
    ]


def test_git_inventory_rejects_only_private_roots(tmp_path: Path) -> None:
    governance(tmp_path)
    git(tmp_path, "init", "-q")
    for name in (
        "src/lingxingapi/tools/api.py",
        "tests/fixtures/tools/example.json",
        "tests/test_tools_new.py",
    ):
        put(tmp_path / name)
    git(tmp_path, "add", "-f", ".")
    names = [
        f"{PRIVATE_ROOT}a.py",
        "tasks/note",
        "PROJECT_RULES.md",
        ".env",
        ".env.dev",
        ".DS_Store",
        "conftest.py",
        "orca.local.yaml",
        ".agents/skills/local-demo/SKILL.md",
    ]
    for name in names:
        put(tmp_path / name)
    assert hygiene.hygiene_issues(tmp_path) == []
    git(tmp_path, "add", "-f", ".")
    assert set(hygiene.hygiene_issues(tmp_path)) == {
        f"{name}: FORBIDDEN_PATH" for name in names
    }


@pytest.mark.parametrize(
    "name",
    [
        ".env-prod", ".envrc", "docs/.ENVlocal", "nested/.EnV-data/config.txt",
        "CLAUDE.local.md", "docs/CLAUDE.local.md", "src/CLAUDE.local.md",
        "nested/claude.LOCAL.md",
        ".claude/settings.local.json", "nested/.claude/settings.local.json",
        "nested/.CLAUDE/Settings.Local.JSON",
    ],
)
def test_private_config_rejected_before_read(
    tmp_path: Path, name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    governance(tmp_path)
    git(tmp_path, "init", "-q")
    private = put(tmp_path / name, "MODE=demo\n")
    git(tmp_path, "add", "-f", name)
    original = Path.read_bytes

    def guard(path: Path) -> bytes:
        assert path != private
        return original(path)

    monkeypatch.setattr(Path, "read_bytes", guard)
    assert hygiene.hygiene_issues(tmp_path) == [f"{name}: FORBIDDEN_PATH"]


@pytest.mark.parametrize("with_git", [False, True])
@pytest.mark.parametrize(
    "name",
    [
        "CLAUDE.local.md",
        "src/CLAUDE.local.md",
        ".claude/skills/CLAUDE.local.md",
        ".claude/settings.local.json",
        "nested/.claude/settings.local.json",
        "orca.local.yaml",
    ],
)
def test_forbidden_symlinks_stop_project_scan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str, with_git: bool
) -> None:
    root = tmp_path / "repo"
    governance(root)
    private = put(root / name, "synthetic")
    target = put(tmp_path / "outside", "synthetic")
    if with_git:
        git(root, "init", "-q")
        git(root, "add", "-f", ".")

    original = Path.open

    def guarded(path: Path, *args: object, **kwargs: object) -> io.IOBase:
        assert path not in {private, target}
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded)
    forbidden = f"{name}: FORBIDDEN_PATH"
    assert hygiene.hygiene_issues(root) == [forbidden]

    private.unlink()
    private.symlink_to(target)
    if with_git:
        git(root, "add", "-f", name)
    for stage in ("compare_sources", "_load_api_modules", "fixture_inventory"):
        monkeypatch.setattr(rules_cli, stage, Mock(side_effect=AssertionError(stage)))
    report = rules_cli.scan_project(root)
    assert report["issues"] == [forbidden, f"{name}: SYMLINK"]
    assert report["registered_methods"] == 0
    assert report["annotation_check"] == "incomplete"


def test_forbidden_tracked_file_with_linked_parent(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    governance(root)
    name = "nested/.claude/settings.local.json"
    private = put(root / name, "synthetic")
    git(root, "init", "-q")
    git(root, "add", "-f", ".")
    moved = private.parent.rename(tmp_path / "outside")
    private.parent.symlink_to(moved, target_is_directory=True)
    assert hygiene.hygiene_issues(root) == [f"{name}: FORBIDDEN_PATH", f"{name}: SYMLINK"]


def test_symlinks_rejected_before_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    governance(tmp_path)
    link = tmp_path / "AGENTS.md"
    link.unlink()
    link.symlink_to(tmp_path / "docs/architecture.md")
    original = Path.read_bytes

    def guard(path: Path) -> bytes:
        assert path != link
        return original(path)

    monkeypatch.setattr(Path, "read_bytes", guard)
    assert hygiene.hygiene_issues(tmp_path) == ["AGENTS.md: SYMLINK"]


def test_private_paths_have_no_file_exemptions(tmp_path: Path) -> None:
    governance(tmp_path)
    tunnel = "src/lingxingapi/tunnel.py"
    put(
        tmp_path / tunnel,
        '# client_keys=["/ho' 'me/app/.ssh/id_ed25519"]\n'
        '# known_hosts="/ho' 'me/app/.ssh/known_hosts"',
    )
    expected = [f"{tunnel}:1: PRIVATE_TEXT", f"{tunnel}:2: PRIVATE_TEXT"]
    for name in ("packing_group_boxes", "packing_groups", "placement_options"):
        file = f"tests/test_fba_{name}_documentation.py"
        put(
            tmp_path / file,
            f'@pytest.mark.parametrize("directory", ("{PRIVATE_ROOT}data_raw", '
            f'"{PRIVATE_ROOT}data_pass", "tests/fixtures"))\n'
            'def case(): pass',
        )
        expected.append(f"{file}:1: PRIVATE_DATA")
        for directory in ("data_raw", "data_pass"):
            assert hygiene._text_issues(Path(file), f'# {PRIVATE_ROOT}{directory}') == [
                f"{file}:1: PRIVATE_DATA"
            ]
    assert hygiene.hygiene_issues(tmp_path) == expected


@pytest.mark.parametrize(
    "value",
    [
        "/Us" + "ers/test",
        "/ho" + "me/x",
        "C:" + "\\Users\\x",
        "c:" + "\\users\\x",
        "Mac" + "mini",
        "Mac" + " mini",
        "Mac" + "-mini",
        "Mac" + "_mini",
        "Demo-Mac" + "-mini.local",
        "Demo-Mac" + "_Mini.local",
        "Mac" + "Book",
        "同步Mac" + "BookAir",
        "Res" + "ilioSync",
        "lin" + "gxing-air-sync",
        "---" + "--BEGIN RSA PRIVATE KEY-----",
        "Aut" + "horization: Bearer abcd1234567890",
        "app" + "_secret=abcdefghijk123",
    ],
)
def test_leak_anywhere_including_gate(tmp_path: Path, value: str) -> None:
    governance(tmp_path)
    put(tmp_path / "tests/support/hygiene_checks.py", "# " + value)
    assert any("PRIVATE_TEXT" in item for item in hygiene.hygiene_issues(tmp_path))


def test_platform_descriptions_are_public() -> None:
    text = "macOS 15 and Mac platform"
    assert hygiene._text_issues(Path("docs/platform.md"), text) == []


def test_annotated_credentials_outside_sdk_and_gate_directories() -> None:
    source = f'import tools\n# {PRIVATE_ROOT}data_raw\naccess_token: str = (\n    "x"\n)'
    assert hygiene._text_issues(Path("sample.py"), source) == [
        "sample.py:2: PRIVATE_DATA",
        "sample.py:3: PRIVATE_TEXT"
    ]


@pytest.mark.parametrize(
    "value",
    [
        "state.access_token",
        '""',
        '"   "',
        '"synthetic-example-token"',
        '"dummy-secret"',
        '"test-token"',
        '"access_token"',
        '"app_secret"',
        '"refresh_token"',
        '"offline-test"',
        '"unit-sdk-token"',
    ],
)
def test_public_annotated_values(value: str) -> None:
    source = f'access_token: str = {value}\nrefresh_token: str\ntoken_kind: str = "bearer"'
    assert hygiene._text_issues(Path("tests/sample.py"), source) == []


def test_public_class_and_instance_annotations() -> None:
    path = Path("tests/offline_sample.py")
    field = "app_secret"
    minimal = f"""from __future__ import annotations
from typing import Optional
class Config:
    {field}: Optional[str]
"""
    combined = f"""from __future__ import annotations
import typing
from typing import Annotated, ClassVar, Optional
class Config:
    {field}: Optional[str]
class Credentials:
    {field.upper()}: Annotated[str, 1] = state.app_secret
class Defaults:
    {field}: typing.Final[str] = ""
class Offline:
    {field}: ClassVar[str] = "synthetic-example"
class Local:
    def __init__(self) -> None:
        self.{field}: Optional[str] = state.app_secret
"""
    for source in (minimal, combined):
        assert hygiene._text_issues(path, source) == []


@pytest.mark.parametrize("field", ["app_secret", "access_token", "refresh_token"])
@pytest.mark.parametrize(
    "annotation",
    ["Optional[str]", "Annotated[str, 1]", "typing.Final[str]", "ClassVar[str]"],
)
def test_long_credential_annotations(field: str, annotation: str) -> None:
    path = Path("tests/sample.py")
    target = f"{field}: {annotation}"
    source = (
        f"{target}\n"
        f"self.{target} = state.{field}\n"
        f'{target} = ""\n'
        f'{target} = "synthetic-example"\n'
        f"def connect({target}) -> None: ...\n"
    )
    assert hygiene._text_issues(path, source) == []
    value = hashlib.sha256(field.encode()).hexdigest()[:32]
    source = f'{target} = "{value}"\nself.{target} = "{value}"'
    assert hygiene._text_issues(path, source) == [
        "tests/sample.py:1: PRIVATE_TEXT",
        "tests/sample.py:2: PRIVATE_TEXT",
    ]


def test_credential_annotation_offsets_and_independent_matches() -> None:
    path = Path("tests/sample.py")
    field = "app_secret"
    declaration = f"中文变量 = 1; {field}: Optional[str] = None"
    signature = f'def 连接({field}: "Optional[str]") -> None: ...'
    multiline = f"self.{field}: Annotated[\n    str, 1\n] = state.app_secret"
    public = f"# 注释\n{declaration}\n{signature}\n{multiline}"
    assert hygiene._text_issues(path, public) == []
    value = hashlib.sha256(b"sample").hexdigest()[:32]
    token_field = "access_token"
    credential = f'{token_field} = "{value}"'
    device = "# Demo-Mac" + "-mini.local"
    for other in [f"; {credential}", device, f"; {credential} {device}"]:
        assert hygiene._text_issues(path, f"{declaration} {other}") == [
            "tests/sample.py:1: PRIVATE_TEXT"
        ]
    metadata = f"""label: Annotated[str, '{credential}']"""
    assert hygiene._text_issues(path, metadata) == ["tests/sample.py:1: PRIVATE_TEXT"]


@pytest.mark.parametrize("marker", ["offline-test", "unit-sdk-token", "refresh_token"])
@pytest.mark.parametrize("field", ["app_secret", "access_token", "refresh_token"])
def test_fixed_markers_only_exempt_token_fields(field: str, marker: str) -> None:
    path = Path("tests/sample.py")
    expected = ["tests/sample.py:1: PRIVATE_TEXT"] if field == "app_secret" else []
    for annotation in ["", ": str", ": Optional[str]"]:
        source = f'{field}{annotation} = "{marker}"'
        assert hygiene._text_issues(path, source) == expected


@pytest.mark.parametrize("field", ["access_token", "refresh_token"])
@pytest.mark.parametrize("name", ["docs/example.json", "docs/example.md"])
def test_native_token_literal(tmp_path: Path, field: str, name: str) -> None:
    governance(tmp_path)
    value = hashlib.sha256(field.encode()).hexdigest()[:32]
    example = json.dumps({field: value})
    if name.endswith(".md"):
        example = f"```json\n{example}\n```"
    put(tmp_path / name, example)
    line = 2 if name.endswith(".md") else 1
    assert hygiene.hygiene_issues(tmp_path) == [f"{name}:{line}: PRIVATE_TEXT"]


def test_native_token_response(tmp_path: Path) -> None:
    from lingxingapi.base.schema import Token

    governance(tmp_path)
    token = Token(
        access_token=hashlib.sha256(b"access").hexdigest()[:32],
        refresh_token=hashlib.sha256(b"refresh").hexdigest()[:32],
        expires_in=3600,
    )
    path = put(tmp_path / "docs/example.json", token.model_dump_json(indent=2))
    assert hygiene.hygiene_issues(tmp_path) == [
        "docs/example.json:2: PRIVATE_TEXT",
        "docs/example.json:3: PRIVATE_TEXT",
    ]
    put(path, json.dumps({"data": token.model_dump()}))
    assert hygiene.hygiene_issues(tmp_path) == ["docs/example.json:1: PRIVATE_TEXT"]
    path.unlink()
    refresh_field = "refresh_token"
    put(
        tmp_path / "docs/example.md",
        f'{{"access_token":\n  "{token.access_token}",\n'
        f' "{refresh_field}": "{token.refresh_token}"}}\n',
    )
    assert hygiene.hygiene_issues(tmp_path) == [
        "docs/example.md:1: PRIVATE_TEXT",
        "docs/example.md:3: PRIVATE_TEXT",
    ]
    put(tmp_path / "docs/example.md", f"REFRESH_TOKEN={token.refresh_token}")
    assert hygiene.hygiene_issues(tmp_path) == ["docs/example.md:1: PRIVATE_TEXT"]


def test_native_token_examples_and_references(tmp_path: Path) -> None:
    governance(tmp_path)
    put(
        tmp_path / "docs/example.json",
        json.dumps(
            {"access_token": "your_access_token", "refresh_token": "your_refresh_token"}
        ),
    )
    put(
        tmp_path / "tests/example.py",
        "access_token: str = state.access_token\n"
        "refresh_token = NEXT_TOKEN\n"
        "data = {'access_token': token, 'refresh_token': 'synthetic-bearer-refresh'}\n"
        "access_token = 'offline-test'\n"
        "access_token = 'unit-sdk-token'\n",
    )
    assert hygiene.hygiene_issues(tmp_path) == []


@pytest.mark.parametrize(
    "source",
    [
        "imp" + "ort tools",
        "fro" + "m tools.x import y",
        "import os, tools.x",
        f'directory="{PRIVATE_ROOT}data_raw"',
        f'directory="{PRIVATE_ROOT}data_pass"',
    ],
)
def test_private_python_dependency(tmp_path: Path, source: str) -> None:
    governance(tmp_path)
    put(tmp_path / "scripts/sample.py", source)
    assert hygiene.hygiene_issues(tmp_path)


def test_project_guards_apply_without_a_baseline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from lingxingapi.basic import route

    governance(tmp_path)
    synthetic_sdk(tmp_path)
    put(tmp_path / "src/lingxingapi/base/other.py", '\"from __future__ import annotations\"\n# fmt: off\n# fmt: on\n')
    monkeypatch.setattr(route, "MARKETPLACES", "/bad")
    result = rules_cli.scan_project(tmp_path)
    assert result["annotation_check"] == "static_future_annotations"
    assert any("ROUTE_TYPE MARKETPLACES" in issue for issue in result["issues"])
    assert any("base/other.py:ANNOTATION" in issue for issue in result["issues"])
    assert sum("FMT_CONTROL" in issue for issue in result["issues"]) == 2
    assert rules.sdk_source_issues('from __future__ import annotations\ntext = "# fmt: off"') == []


def test_scope_tracks_all_modules(tmp_path: Path) -> None:
    governance(tmp_path)
    assert len(rules_cli._load_api_modules(ROOT)) == 10
    assert rules_cli._load_api_modules(ROOT)["sales"] == "SalesAPI"
    synthetic_sdk(tmp_path)
    assert rules_cli.scan_project(tmp_path)["issues"] == []
    (tmp_path / "src/lingxingapi/sales/api.py").unlink()
    put(tmp_path / "src/lingxingapi/new/api.py")
    assert any(
        "MODULE_SCOPE" in issue and "sales" in issue and "new" in issue
        for issue in rules_cli.scan_project(tmp_path)["issues"]
    )


def test_fixture_inventory(tmp_path: Path) -> None:
    folder = tmp_path / "tests/fixtures"
    modules = {"basic": "BasicAPI"}
    endpoint = "basic.States"
    official = "lingxing_official_example_adapted_offline"
    for name, source in (
        ("local", "local_raw"),
        ("official", official),
        ("bound", None),
        ("loose", None),
    ):
        envelope = {"endpoint": endpoint, "response": {}}
        if source:
            envelope["source"] = source
        put(folder / f"{name}.json", json.dumps(envelope))
    digest = hashlib.sha256((folder / "bound.json").read_bytes()).hexdigest()
    manifest = {
        "endpoint": endpoint,
        "source": "local_raw",
        "samples": [
            {"fixture": "bound.json", "sha256": digest},
            {"fixture": "loose.json", "sha256": "invalid"},
        ],
    }
    put(folder / "index.json", json.dumps(manifest))
    put(folder / "other.json", "{}")
    issues = []
    methods, counts = rules_cli.fixture_inventory(tmp_path, issues, modules)
    assert issues == [] and methods == {endpoint}
    assert counts == {
        "manifest_files": 1,
        "manifest_entries": 2,
        "envelope_files": 4,
        "other_json_files": 1,
        "legacy_fixture_hits": 5,
        "source_breakdown": {
            "local_raw": 1,
            official: 1,
            "manifest_inherited": 1,
            "undetermined": 1,
        },
    }
    (folder / "bound.json").unlink()
    put(folder / "bad.json", '{"response":1,"response":2}')
    put(folder / "broken.json", "{")
    put(folder / "unknown.json", '{"endpoint":"basic.NoSuchMethod","response":{}}')
    rules_cli.fixture_inventory(tmp_path, issues, modules)
    assert sum("invalid JSON" in issue for issue in issues) == 2
    assert any("unknown endpoint" in issue for issue in issues)
    assert any("missing envelope" in issue for issue in issues)


def test_git_and_directory_baselines_match(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    sdk = root / "src/lingxingapi"
    deleted = put(sdk / "deleted.py", "x=1")
    changed = put(sdk / "api.py", "x=1")
    for name in rules_cli.GATES:
        put(root / name, "x=1")
    shutil.copytree(root, tmp_path / "before")
    git(root, "init", "-q")
    git(root, "add", ".")
    git(root, "commit", "-qm", "first")
    issues = []
    assert rules_cli.compare_sources(
        root, None, rules_cli.EMPTY_TREE, False, False, issues
    ) == ([], "empty_tree_initial_import")
    assert not issues
    deleted.unlink()
    put(changed, "x=2")
    put(sdk / "new.py", "x: int=1")
    for name in rules_cli.GATES:
        put(root / name, "x: str='abc'")
    old = []
    rules_cli.compare_sources(root, tmp_path / "before", None, True, False, old)
    rules_cli.compare_sources(root, None, "HEAD", True, False, issues)
    assert issues == old
    for name in ("deleted.py", "api.py", "new.py"):
        assert any(name in issue and "SEMANTICS" in issue for issue in issues)
    assert all("SEMANTICS" in issue for issue in issues)
    for directory, ref in (
        (root, "missing"),
        (tmp_path, "HEAD"),
        (tmp_path, rules_cli.EMPTY_TREE),
    ):
        failures = []
        rules_cli.compare_sources(directory, None, ref, False, False, failures)
        assert failures[0].startswith("BASELINE: INPUT_ERROR")
    cli = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/check_project_rules.py"),
            "--baseline",
            str(root),
            "--baseline-ref",
            "HEAD",
        ],
        check=False,
        capture_output=True,
    )
    assert cli.returncode == 2


@pytest.mark.parametrize(
    "bad", ["", "tests/a.py", "AGENTS.md", ".agents/x", "src/lingxingapi/../../secret"]
)
def test_dist_allowlist(tmp_path: Path, bad: str) -> None:
    sdk_files = [
        file.relative_to(ROOT / "src").as_posix()
        for file in (ROOT / "src/lingxingapi").rglob("*")
        if file.is_file() and file.suffix in {".py", ".pyi"}
    ]
    sdk_files.append("lingxingapi/py.typed")
    with tarfile.open(tmp_path / "lingxingapi-1.tar.gz", "w:gz") as archive:
        for name in ("LICENSE", *("src/" + file for file in sdk_files), bad):
            if name:
                archive.addfile(tarfile.TarInfo("lingxingapi-1/" + name), io.BytesIO())
    assert hygiene.validate_dist_dir(tmp_path)
    wheel = tmp_path / "lingxingapi-1-py3-none-any.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        for file in sdk_files:
            archive.writestr(file, "")
        archive.writestr("lingxingapi-1.dist-info/METADATA", "")
    assert bool(hygiene.validate_dist_dir(tmp_path)) == bool(bad)
    command = [
        sys.executable,
        "-I",
        "-S",
        "-B",
        str(ROOT / "scripts/check_project_rules.py"),
        "--check-dist",
        str(tmp_path),
    ]
    assert subprocess.run(command, check=False).returncode == int(bool(bad))
    with zipfile.ZipFile(wheel, "a") as archive:
        archive.writestr("tests/bad.py", "")
    assert any("wheel" in issue for issue in hygiene.validate_dist_dir(tmp_path))


SDK_FILES = ("api.py", "api.pyi", "py.typed")


def make_dist(
    root: Path,
    *,
    sdist_files: tuple[str, ...] = SDK_FILES,
    wheel_files: tuple[str, ...] = SDK_FILES,
    tar_marker_type: bytes = tarfile.REGTYPE,
    zip_marker_link: bool = False,
    configs: tuple[bytes, ...] = (),
    link: bytes | None = None,
) -> Path:
    sdk = root / "src/lingxingapi"
    sdk.mkdir(parents=True)
    for file in SDK_FILES:
        (sdk / file).touch()
    dist = root / "dist"
    dist.mkdir()
    with tarfile.open(dist / "lingxingapi-1.tar.gz", "w:gz") as archive:
        for file in sdist_files:
            member = tarfile.TarInfo("lingxingapi-1/src/lingxingapi/" + file)
            if file == "py.typed":
                member.type = tar_marker_type
                if member.islnk() or member.issym():
                    member.linkname = "api.py"
            archive.addfile(member)
        for content in configs:
            config = tarfile.TarInfo("lingxingapi-1/setup.cfg")
            config.size = len(content)
            archive.addfile(config, io.BytesIO(content))
        if link:
            config = tarfile.TarInfo("lingxingapi-1/setup.cfg")
            config.type = link
            config.linkname = "lingxingapi-1/src/lingxingapi/api.py"
            archive.addfile(config)
    with zipfile.ZipFile(dist / "lingxingapi-1-py3-none-any.whl", "w") as archive:
        for file in wheel_files:
            if file == "py.typed" and zip_marker_link:
                entry = zipfile.ZipInfo("lingxingapi/py.typed")
                entry.external_attr = stat.S_IFLNK << 16
                archive.writestr(entry, "api.py")
            else:
                archive.writestr("lingxingapi/" + file, "")
    return dist


@pytest.fixture
def clean_dist(tmp_path: Path) -> Path:
    return make_dist(tmp_path)


@pytest.mark.parametrize("kind", ["sdist", "wheel"])
@pytest.mark.parametrize(
    "files, issue",
    [
        (("api.py", "py.typed"), "missing"),
        ((*SDK_FILES, "extra.py"), "extra"),
        ((*SDK_FILES, "api.py"), "duplicate"),
    ],
)
def test_dist_sdk_inventory(tmp_path: Path, kind: str, files: tuple[str, ...], issue: str) -> None:
    if kind == "wheel" and issue == "duplicate":
        with pytest.warns(UserWarning, match="Duplicate name"):
            dist = make_dist(tmp_path, wheel_files=files)
    else:
        dist = make_dist(tmp_path, **{f"{kind}_files": files})
    problems = hygiene.validate_dist_dir(dist, root=tmp_path)
    assert len(problems) == 1 and f"{issue} {kind}" in problems[0]


def assert_marker_check(dist: Path, expected: str) -> None:
    root = dist.parent
    problems = hygiene.validate_dist_dir(dist, root=root)
    if expected == "PASS":
        assert problems == []
    else:
        assert any(expected in problem for problem in problems)

    # The CLI resolves the source inventory relative to its own script.
    script = Path("scripts/check_project_rules.py")
    for relative in (script, Path("tests/support/hygiene_checks.py")):
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, root / relative)
    result = subprocess.run(
        [sys.executable, "-I", "-S", "-B", str(script), "--check-dist", str(dist)],
        cwd=root, capture_output=True, text=True, check=False,
    )
    assert result.returncode == int(bool(problems)), result.stderr
    assert result.stdout.splitlines() == (problems or ["PASS"])


@pytest.mark.parametrize("name", ["PY.TYPED", "Py.Typed"])
def test_dist_source_marker_case(clean_dist: Path, name: str) -> None:
    marker = clean_dist.parent / "src/lingxingapi/py.typed"
    marker.rename(marker.with_name(name))
    assert_marker_check(clean_dist, "DIST: missing or unsafe SDK source file py.typed")


@pytest.mark.parametrize("state", ["regular", "missing", "directory", "symlink"])
def test_dist_source_marker(clean_dist: Path, state: str) -> None:
    marker = clean_dist.parent / "src/lingxingapi/py.typed"
    if state != "regular":
        marker.unlink()
    if state == "directory":
        marker.mkdir()
    elif state == "symlink":
        marker.symlink_to("api.py")
    assert_marker_check(
        clean_dist, "PASS" if state == "regular" else "DIST: missing or unsafe SDK source file py.typed"
    )


@pytest.mark.parametrize("kind", ["sdist", "wheel"])
@pytest.mark.parametrize(
    "member",
    [None, "py.typed", "sub/py.typed", "foo.typed", "PY.TYPED", "py.typed/", "py.typed/a.py"],
)
def test_dist_archive_marker(tmp_path: Path, kind: str, member: str | None) -> None:
    if member is None:
        files = ("api.py", "api.pyi")
        expected = f"DIST: missing {kind} SDK file py.typed"
    else:
        files = (*SDK_FILES, member)
        issue = "duplicate" if member == "py.typed" else "invalid"
        expected = f"DIST: {issue} {kind} member"
    if kind == "wheel" and member == "py.typed":
        with pytest.warns(UserWarning, match="Duplicate name"):
            dist = make_dist(tmp_path, wheel_files=files)
    else:
        dist = make_dist(tmp_path, **{f"{kind}_files": files})
    assert_marker_check(dist, expected)


@pytest.mark.parametrize("marker_type", [tarfile.DIRTYPE, tarfile.SYMTYPE, tarfile.LNKTYPE])
def test_dist_tar_marker_type(tmp_path: Path, marker_type: bytes) -> None:
    dist = make_dist(tmp_path, tar_marker_type=marker_type)
    assert_marker_check(dist, "DIST: invalid sdist member")


def test_dist_zip_marker_link(tmp_path: Path) -> None:
    dist = make_dist(tmp_path, zip_marker_link=True)
    assert_marker_check(dist, "DIST: invalid wheel member")


EGG_CONFIG = b"[egg_info]\ntag_build = \ntag_date = 0\n"


@pytest.mark.parametrize(
    "configs, link, valid",
    [
        ((EGG_CONFIG,), None, True),
        ((EGG_CONFIG + b"tag_svn_revision = 0",), None, True),
        ((EGG_CONFIG, EGG_CONFIG), None, False),
        ((EGG_CONFIG + b"[options]\n",), None, False),
        ((EGG_CONFIG + b"other = 1",), None, False),
        ((EGG_CONFIG + b"tag_date = 1",), None, False),
        ((b"[DEFAULT]\n" + EGG_CONFIG,), None, False),
        ((b"[egg_info] garbage",), None, False),
        ((b"not ini",), None, False),
        ((b"\xff",), None, False),
        ((), tarfile.SYMTYPE, False),
        ((), tarfile.LNKTYPE, False),
    ],
)
def test_dist_setup_cfg(tmp_path: Path, configs: tuple[bytes, ...], link: bytes | None, valid: bool) -> None:
    dist = make_dist(tmp_path, configs=configs, link=link)
    problems = hygiene.validate_dist_dir(dist, root=tmp_path)
    assert (not problems) == valid
    assert all("setup.cfg" in problem for problem in problems)


def test_wheel_root_setup_cfg(clean_dist: Path) -> None:
    with zipfile.ZipFile(next(clean_dist.glob("*.whl")), "a") as archive:
        archive.writestr("setup.cfg", EGG_CONFIG)
    assert hygiene.validate_dist_dir(clean_dist, root=clean_dist.parent) == [
        "DIST: invalid wheel member setup.cfg"
    ]


@pytest.mark.parametrize("content", ["*", "# Automatically created by uv.\n*\n", "\n*\n\n"])
def test_dist_uv_ignore(clean_dist: Path, content: str) -> None:
    (clean_dist / ".gitignore").write_text(content, encoding="utf-8")
    assert hygiene.validate_dist_dir(clean_dist, root=clean_dist.parent) == []


@pytest.mark.parametrize("content", [b"", b"*.py", b"*\n*.py", b"*\n*", b"\xff"])
def test_dist_invalid_ignore(clean_dist: Path, content: bytes) -> None:
    (clean_dist / ".gitignore").write_bytes(content)
    assert hygiene.validate_dist_dir(clean_dist, root=clean_dist.parent) == [
        "DIST: expected exactly one sdist and one wheel"
    ]


def test_dist_ignore_symlink(clean_dist: Path) -> None:
    target = clean_dist.parent / "ignore"
    target.write_text("*", encoding="utf-8")
    (clean_dist / ".gitignore").symlink_to(target)
    assert hygiene.validate_dist_dir(clean_dist, root=clean_dist.parent) == [
        "DIST: expected exactly one sdist and one wheel"
    ]


@pytest.mark.parametrize("name", ["extra.txt", ".DS_Store", "second.whl"])
def test_dist_extra_file(clean_dist: Path, name: str) -> None:
    (clean_dist / ".gitignore").write_text("*", encoding="utf-8")
    (clean_dist / name).touch()
    assert hygiene.validate_dist_dir(clean_dist, root=clean_dist.parent) == [
        "DIST: expected exactly one sdist and one wheel"
    ]


@pytest.mark.parametrize(
    "mount",
    [
        "worktree:\n  sharedDirectories:\n    - tools",
        "worktree:\n  sharedDirectories: 'tools'",
        'worktree:\n  sharedDirectories: [cache, "./tools"]',
        "sharedDirectories:\n  - cache\n  - tools",
        'sharedDirectories: "tools"',
        "worktree: {sharedDirectories: [tools]}",
    ],
)
def test_private_shared_directories(tmp_path: Path, mount: str) -> None:
    governance(tmp_path)
    path = tmp_path / "orca.yaml"
    put(path, path.read_text() + mount + "\n")
    assert hygiene.hygiene_issues(tmp_path) == [
        "orca.yaml: invalid setup or sharedDirectories"
    ]


@pytest.mark.parametrize(
    "codepoint",
    [*range(9), 11, 12, *range(14, 32), *range(127, 133), *range(134, 160)],
)
def test_yaml_rejects_raw_controls(codepoint: int) -> None:
    control: str = chr(codepoint)
    config: str = (
        "scripts:\n  setup: bash scripts/orca_setup.sh\n"
        "setupAgentStartupPolicy: wait-for-setup\ndefaultTabs:\n"
    )
    for item in ("title: Agent", "command: |\n      echo hi"):
        assert hygiene._governance("orca.yaml", f"{config}  - {item}{control}\n") == [
            "orca.yaml: invalid YAML or required fields"
        ]
    skill: str = ".agents/skills/demo/SKILL.md"
    meta: str = f"---\nname: demo\ndescription: 说明{control}\n---\n"
    assert hygiene._governance(skill, meta) == [f"{skill}: invalid YAML or required fields"]


@pytest.mark.parametrize("newline", ["\n", "\r", "\r\n", "\x85"])
def test_yaml_accepts_unicode_and_line_breaks(newline: str) -> None:
    config: str = (
        "scripts:\n  setup: bash scripts/orca_setup.sh\n"
        "setupAgentStartupPolicy: wait-for-setup\ndefaultTabs:\n"
        "  - title: 中文\n    command: |\n      echo 你好\n"
    )
    meta: str = "---\nname: demo\ndescription: 中文\n---\n"
    assert hygiene._governance("orca.yaml", config.replace("\n", newline)) == []
    assert hygiene._governance(".agents/skills/demo/SKILL.md", meta.replace("\n", newline)) == []


VALID_ORCA = (
    "scripts: {setup: scripts/orca_setup.sh}\n"
    "setupAgentStartupPolicy: wait-for-setup\n"
)


@pytest.mark.parametrize(
    "extra",
    [
        "scripts: {setup: scripts/orca_setup.sh}",
        "extra: [{key: first, 'key': second}]",
        'extra: {"key": first, "k\\u0065y": second}',
        "extra: !!str text",
        "extra: !!map {}",
        "extra: !custom text",
        "extra: ! text",
        "extra: !!python/object:builtins.object {}",
        "extra: &a text",
        "extra: *a",
        "extra: [&a text, *a]",
        "extra: {<<: {key: value}}",
        "extra: {'<<': {key: value}}",
        "---\n{}",
        "extra: {1: text}",
        "extra: {true: text}",
        "extra: {null: text}",
        "extra: {[key]: text}",
        "extra: {{key: value}: text}",
        "sharedDirectories: null",
        "sharedDirectories: [cache, 42]",
        "worktree: {sharedDirectories: {path: cache}}",
    ],
)
def test_reject_unsafe_yaml_without_echoing_input(extra: str) -> None:
    assert hygiene._governance("orca.yaml", VALID_ORCA + extra) == [
        "orca.yaml: invalid YAML or required fields"
    ]


@pytest.mark.parametrize(
    "config",
    [
        "[]",
        "scalar",
        VALID_ORCA.replace("{setup: scripts/orca_setup.sh}", "[]"),
        VALID_ORCA.replace("scripts/orca_setup.sh", "true"),
        VALID_ORCA.replace("scripts/orca_setup.sh", "'  '"),
        VALID_ORCA.replace("wait-for-setup", "other"),
        VALID_ORCA + "worktree: []",
    ],
)
def test_invalid_orca_shape(config: str) -> None:
    assert hygiene._governance("orca.yaml", config)


@pytest.mark.parametrize(
    "text",
    [
        "name: demo\ndescription: valid\n---",
        "---\nname: demo\ndescription: valid\n--- ",
        "---\n[]\n---",
        "---\nname: other\ndescription: valid\n---",
        "---\nname: demo\ndescription: !!str valid\n---",
        "---\nname: demo\ndescription: '  '\n---",
    ],
)
def test_invalid_skill_frontmatter(text: str) -> None:
    skill = ".agents/skills/demo/SKILL.md"
    assert hygiene._governance(skill, text) == [f"{skill}: invalid YAML or required fields"]


@pytest.mark.parametrize(
    "item", ["title: |-\n      \tcontent", "key with spaces: Agent", "title: # empty"]
)
def test_optional_tab_fields_allow_yaml_syntax(item: str) -> None:
    config = VALID_ORCA + f"defaultTabs:\n  - {item}\n"
    assert hygiene._governance("orca.yaml", config) == []
    assert hygiene._governance("orca.yaml", config + "    sharedDirectories: [tools]") == [
        "orca.yaml: invalid setup or sharedDirectories"
    ]


@pytest.mark.parametrize("style", ["|", "|-", ">", ">-"])
def test_yaml_leading_blank_indentation(style: str) -> None:
    header: str = (
        "scripts:\n  setup: bash scripts/orca_setup.sh\n"
        "setupAgentStartupPolicy: wait-for-setup\ndefaultTabs:\n"
        f"  - title: Agent\n    command: {style}\n"
    )
    body: str = "      echo hi\n    steps:\n      - sharedDirectories: [cache]\n"
    for leading in ("        \n", "  \n        \n    \n"):
        assert hygiene._governance("orca.yaml", header + leading + body) == [
            "orca.yaml: invalid YAML or required fields"
        ]
    for leading in ("\n", "      \n", "  \n      \n\n"):
        config: str = header + leading + body
        assert hygiene._governance("orca.yaml", config) == []
        assert hygiene._governance("orca.yaml", config.replace("[cache]", "[tools]")) == [
            "orca.yaml: invalid setup or sharedDirectories"
        ]
    # A block with only blank lines is a valid optional command.
    for blank in ("        \n", "     \n"):
        assert hygiene._governance("orca.yaml", header + blank) == []
    skill: str = ".agents/skills/demo/SKILL.md"
    meta: str = f"---\nname: demo\ndescription: {style}\n \n---\n"
    assert hygiene._governance(skill, meta) == [f"{skill}: invalid YAML or required fields"]


@pytest.mark.parametrize("style", ["|", ">", "|-", ">-"])
def test_orca_sequence_mappings(tmp_path: Path, style: str) -> None:
    governance(tmp_path)
    config: str = f"""scripts:
  setup: bash scripts/orca_setup.sh
  archive: echo archived
setupAgentStartupPolicy: wait-for-setup
defaultTabs:
  - title: Agent # single key
  - title: "Git #1" # comment
    command: git status --short
  -
    title: Logs
environmentRecipes:
  - environment:
      variables:
        MODE: local
      steps:
        - name: check
          run: {style}
            echo first
            echo second
        - # nested list
          - cache
        - - reports
        - |-
          echo done
    name: local
"""
    put(tmp_path / "orca.yaml", config)
    assert hygiene.hygiene_issues(tmp_path) == []
    parsed: dict[str, object] = hygiene._yaml_mapping(config)
    assert parsed["defaultTabs"] == [
        {"title": "Agent"},
        {"title": "Git #1", "command": "git status --short"},
        {"title": "Logs"},
    ]
    separator: str = " " if style.startswith(">") else "\n"
    run: str = "echo first" + separator + "echo second" + ("" if style.endswith("-") else "\n")
    assert parsed["environmentRecipes"] == [
        {
            "environment": {
                "variables": {"MODE": "local"},
                "steps": [{"name": "check", "run": run}, ["cache"], ["reports"], "echo done"],
            },
            "name": "local",
        }
    ]


@pytest.mark.parametrize(
    "item",
    [
        "title: Agent\n    'title': duplicate",
        "title: Agent\n   command: misplaced",
        "title: Agent\n     command: misplaced",
        "title: Agent\n    - mixed",
        "title: Agent\n  command: mixed",
        "title: Agent\n\tcommand: tab",
        "\ttitle: Agent",
        ": Agent",
        "title: !tag Agent",
        "title: &anchor Agent",
        "title: *alias",
        "title: 'unfinished",
        "title: [a, {b: c]",
        "title: bad\x01",
    ],
)
def test_invalid_orca_sequence_mapping(tmp_path: Path, item: str) -> None:
    governance(tmp_path)
    path: Path = tmp_path / "orca.yaml"
    put(path, path.read_text() + f"defaultTabs:\n  - {item}\n")
    assert hygiene.hygiene_issues(tmp_path) == ["orca.yaml: invalid YAML or required fields"]


@pytest.mark.parametrize(
    "mount",
    [
        "sharedDirectories: [tools]",
        "worktree:\n  sharedDirectories:\n    - ../private",
        "worktree.sharedDirectories: [/private]",
        "sharedDirectories: [C:/private]",
        r"worktree: {sharedDirectories: ['D:\private']}",
        "nested: [{WORKTREE.SHAREDDIRECTORIES: [./ToOlS]}]",
        "nested: [{SharedDirectories: [../private]}]",
        "environmentRecipes:\n  - name: local\n    worktree: {sharedDirectories: [tools]}",
        "environmentRecipes:\n  - sharedDirectories:\n      - |-\n        ../private",
    ],
)
def test_orca_tabs_do_not_hide_private_mounts(tmp_path: Path, mount: str) -> None:
    governance(tmp_path)
    path: Path = tmp_path / "orca.yaml"
    put(path, path.read_text() + "defaultTabs:\n  - title: Agent\n" + mount + "\n")
    assert hygiene.hygiene_issues(tmp_path) == [
        "orca.yaml: invalid setup or sharedDirectories"
    ]


@pytest.mark.parametrize("style", ["|", ">", ">-", "|-"])
def test_governance_yaml_scalars(tmp_path: Path, style: str) -> None:
    governance(tmp_path)
    skill = hygiene.SKILLS[0]
    put(
        tmp_path / f".agents/skills/{skill}/SKILL.md",
        f'---\nname: "{skill}" # comment\ndescription: {style}\n  First: line\n  second line\n---\n',
    )
    put(
        tmp_path / "orca.yaml",
        "scripts:\n  setup: |-\n    bash scripts/orca_setup.sh\n"
        "setupAgentStartupPolicy: 'wait-for-setup'\nworktree:\n  sharedDirectories:\n    - cache\n    - 'work #1'\n",
    )
    assert hygiene.hygiene_issues(tmp_path) == []


@pytest.mark.parametrize(
    "value",
    [
        "true",
        "null",
        "12",
        "[]",
        "{}",
        "[foo]",
        "\n  - title: Agent\n    command: echo",
        "'unterminated",
        '"broken" extra',
        "valid\ndescription: duplicate",
        "valid\n  bad: indent",
        "|\n   text\n  bad",
        "|\n  ",
    ],
)
def test_malformed_or_non_string_description(tmp_path: Path, value: str) -> None:
    governance(tmp_path)
    skill = hygiene.SKILLS[0]
    put(
        tmp_path / f".agents/skills/{skill}/SKILL.md",
        f"---\nname: {skill}\ndescription: {value}\n---\n",
    )
    assert any("invalid YAML" in issue for issue in hygiene.hygiene_issues(tmp_path))


def test_markdown_code_links_and_images(tmp_path: Path) -> None:
    governance(tmp_path)
    path = tmp_path / "README.md"
    put(tmp_path / "docs/with space.md")
    put(
        path,
        """````md
[skip](gone.md)
```
[skip](gone.md)
````
~~~
[skip]: missing
~~~
`[skip](gone.md)` and ``[skip](also-gone.md) ``

[docs](docs/architecture.md#overview) [local](<docs/with space.md> "title")
[text][ref]
[ref]: docs/contributing.md
![external](https://example.org/img.png)
""",
    )
    assert hygiene.hygiene_issues(tmp_path) == []
    put(
        path,
        path.read_text()
        + f"`code` ![x](gone.png) [bad](%2e%2e/a) [ref]: test\n[bad]: {PRIVATE_ROOT}a\n",
    )
    assert len(hygiene.hygiene_issues(tmp_path)) == 4
    link = tmp_path / "alias.md"
    link.symlink_to(tmp_path / "docs/architecture.md")
    put(path, "[link](alias.md)")
    assert any("BROKEN_LINK" in issue for issue in hygiene.hygiene_issues(tmp_path))


def test_rules_loaded_from_this_checkout() -> None:
    assert Path(rules_cli.__file__).resolve() == ROOT / "scripts/check_project_rules.py"
    assert rules_cli.ROOT == ROOT


@pytest.mark.parametrize("archive_kind", ["sdist", "wheel"])
@pytest.mark.parametrize(
    "payload",
    [
        "tests/test_smoke.py",
        "nested/test/check.py",
        "test_feature.py",
        "nested/feature_test.py",
        "sub/conftest.py",
        ".env",
        ".env.local",
        "AGENTS.md",
        "docs/example.py",
        ".agents/skills/example.py",
        "keys.txt",
        f"{PRIVATE_ROOT}tests/check.py",
        "metadata/notes.md",
        f"{PRIVATE_ROOT}api.pxd",
        f"{PRIVATE_ROOT}api.pyx",
        "nested/setup.cfg",
    ],
)
def test_distribution_member_policy(
    tmp_path: Path, archive_kind: str, payload: str
) -> None:
    if payload.startswith("metadata/"):
        sdist_bad = "lingxingapi.egg-info/notes.md"
        wheel_bad = "lingxingapi-1.dist-info/notes.md"
    else:
        sdist_bad = wheel_bad = "lingxingapi/" + payload
    allowed = [
        "lingxingapi/tools/api." + suffix for suffix in ("py", "pyi")
    ]
    allowed.append("lingxingapi/py.typed")
    for name in allowed:
        source = tmp_path / "src" / name
        source.parent.mkdir(parents=True, exist_ok=True)
        source.touch()
    dist = tmp_path / "dist"
    dist.mkdir()
    with tarfile.open(dist / "lingxingapi-1.tar.gz", "w:gz") as archive:
        members = [*allowed, "lingxingapi.egg-info/PKG-INFO"]
        if archive_kind == "sdist":
            members.append(sdist_bad)
        for name in members:
            archive.addfile(tarfile.TarInfo("lingxingapi-1/src/" + name))
    with zipfile.ZipFile(dist / "lingxingapi-1-py3-none-any.whl", "w") as archive:
        for name in [*allowed, "lingxingapi-1.dist-info/licenses/LICENSE"]:
            archive.writestr(name, "")
        if archive_kind == "wheel":
            archive.writestr(wheel_bad, "")
    problems = hygiene.validate_dist_dir(dist, root=tmp_path)
    assert len(problems) == 1 and f"invalid {archive_kind} member" in problems[0]
    assert problems[0].endswith(sdist_bad if archive_kind == "sdist" else wheel_bad)


@pytest.mark.parametrize("tracked", [False, True])
@pytest.mark.parametrize("as_directory", [False, True])
def test_source_links_rejected_before_runtime(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, tracked: bool, as_directory: bool
) -> None:
    root = tmp_path / "repo"
    governance(root)
    synthetic_sdk(root)
    git(root, "init", "-q")
    git(root, "add", "-f", ".")
    target = put(tmp_path / "outside/param_link.py", "VALUE = 1")
    link = (
        root / "src/lingxingapi/basic" / ("params" if as_directory else "param_link.py")
    )
    link.symlink_to(
        target.parent if as_directory else target, target_is_directory=as_directory
    )
    if tracked:
        git(root, "add", "-f", str(link))
    original = Path.open

    def guarded(path: Path, *args: object, **kwargs: object) -> io.IOBase:
        assert path.resolve() != target
        return original(path, *args, **kwargs)

    def unexpected_import(*args: object) -> None:
        pytest.fail("SDK discovery ran before source link checks")

    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", guarded)
        patch.setattr(rules_cli, "fixture_inventory", unexpected_import)
        first = rules_cli.scan_project(root)["issues"]
    assert first == [f"{link.relative_to(root)}: SYMLINK"]
    put(target, "def invalid(:\n")
    assert rules_cli.scan_project(root)["issues"] == first


def test_case_insensitive_private_root_and_normalized_mounts(tmp_path: Path) -> None:
    governance(tmp_path)
    git(tmp_path, "init", "-q")
    config = tmp_path / "orca.yaml"
    setup = config.read_text()
    for shared in (
        "src/lingxingapi/tools",
        "tests/fixtures/tools",
        "./cache",
        "tools-public",
    ):
        put(config, setup + f"worktree:\n  sharedDirectories: [{shared}]\n")
        assert hygiene.hygiene_issues(tmp_path) == []
    for shared in ("Tools", "./tOoLs", "cache/../TOOLS", f"./{PRIVATE_ROOT.title()}nested"):
        put(config, setup + f"worktree:\n  sharedDirectories: [{shared}]\n")
        expected = ["orca.yaml: invalid setup or sharedDirectories"]
        if shared.endswith("/nested"):
            expected.insert(0, "orca.yaml:5: PRIVATE_DATA")
        assert hygiene.hygiene_issues(tmp_path) == expected
    put(config, setup)
    put(tmp_path / f"{PRIVATE_ROOT.title()}example.txt")
    put(tmp_path / "docs/.env.local")
    git(tmp_path, "add", "-f", ".")
    assert set(hygiene.hygiene_issues(tmp_path)) == {
        f"{PRIVATE_ROOT.title()}example.txt: FORBIDDEN_PATH",
        "docs/.env.local: FORBIDDEN_PATH",
    }


def test_metadata_endpoints_are_checked_without_registering_methods(
    tmp_path: Path,
) -> None:
    relative = Path(
        "tests/fixtures/ads/reports/sd/sd_matched_target_reports-evidence-source.json"
    )
    modules = {"ads": "AdsAPI"}
    data = json.loads((ROOT / relative).read_bytes())
    issues = []
    put(tmp_path / relative, json.dumps(data))
    methods, counts = rules_cli.fixture_inventory(tmp_path, issues, modules)
    assert not issues and not methods
    assert counts["other_json_files"] == 1 and counts["envelope_files"] == 0
    data["endpoint"] = "ads.NoSuchMethod"
    put(tmp_path / relative, json.dumps(data))
    assert rules_cli.fixture_inventory(tmp_path, issues, modules) == (methods, counts)
    assert issues == ["FIXTURE unknown endpoint ads.NoSuchMethod"]


def baseline_repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    governance(root)
    shutil.copytree(
        ROOT / "src/lingxingapi",
        root / "src/lingxingapi",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    for name in [
        *rules_cli.GATES,
        Path("tests/support/__init__.py"),
        Path("tests/response_contract.py"),
        Path("tests/documentation_contract.py"),
    ]:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, root / name)
    git(root, "init", "-q")
    git(root, "add", "-f", ".")
    git(root, "commit", "-qm", "before")
    return root


def test_annotated_credentials_fail_project_gate(tmp_path: Path) -> None:
    root = baseline_repo(tmp_path)
    path = Path("tests/offline_sample.py")
    value = hashlib.sha256(b"sample").hexdigest()[:32]
    declarations = [
        "APP_SECRET: str",
        "access_token: str",
        "refresh_token: str",
        "App_Secret: Final[str]",
        "self.access_token: str",
        "self.REFRESH_TOKEN: str | None",
    ]
    source = "from typing import Final\n" + "".join(
        f'{target} = "{value}"\n' for target in declarations
    )
    expected = [
        f"{path.as_posix()}:{number}: PRIVATE_TEXT"
        for number in range(2, len(declarations) + 2)
    ]
    assert hygiene._text_issues(path, source) == expected
    put(root / path, source)
    git(root, "add", path.as_posix())
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "scripts/check_project_rules.py",
            "--baseline-ref",
            "HEAD",
            "--json",
        ],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert value not in result.stdout + result.stderr
    assert json.loads(result.stdout)["issues"] == expected


def test_imported_sdk_deletion_keeps_cli_json_and_semantics(tmp_path: Path) -> None:
    root = baseline_repo(tmp_path)
    missing = "src/lingxingapi/basic/param.py"
    (root / missing).unlink()
    for option, baseline in [("--baseline", str(ROOT)), ("--baseline-ref", "HEAD")]:
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "scripts/check_project_rules.py",
                "--json",
                "--docs-only",
                option,
                baseline,
            ],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 1
        issues = json.loads(result.stdout)["issues"]
        assert any(issue.startswith(missing + ": SEMANTICS") for issue in issues)
        assert any(issue.startswith("SDK_IMPORT:") for issue in issues)


@pytest.mark.parametrize(
    "setup,worktree",
    [
        ("echo [setup] && bash scripts/orca_setup.sh", "[cache]"),
        ("bash scripts/orca_setup.sh", "[cache[1]]"),
        ("bash scripts/orca_setup.sh", "[path{other}]"),
        ("echo scripts/orca_setup.sh", "[cache]"),
    ],
)
def test_invalid_flow_and_nonexecuting_setup(setup: str, worktree: str) -> None:
    config = (
        f"scripts: {{setup: {setup}}}\nworktree: {{sharedDirectories: {worktree}}}\n"
        "setupAgentStartupPolicy: wait-for-setup\n"
    )
    assert hygiene._governance("orca.yaml", config)
    valid = config.replace(
        setup, '"echo [setup] && bash scripts/orca_setup.sh"'
    ).replace(worktree, '["cache[1]", "path{other}"]')
    assert not hygiene._governance("orca.yaml", valid)


def test_wrapped_nested_and_quoted_markdown(tmp_path: Path) -> None:
    governance(tmp_path)
    put(
        tmp_path / "README.md",
        f"""> ~~~md
> [sample](missing.md)
> ~~~
[Long link
text]({PRIVATE_ROOT}nowhere.md)
[![badge](https://example.org/img)]({PRIVATE_ROOT}outer.md)
> > ```python
> > [sample](missing.md)
> > ```
[![badge](inner.png)](docs/architecture.md)
[real](after.md)
""",
    )
    assert hygiene.hygiene_issues(tmp_path) == [
        "README.md:5: PRIVATE_DATA",
        "README.md:6: PRIVATE_DATA",
    ] + [
        f"README.md: BROKEN_LINK {name}"
        for name in (f"{PRIVATE_ROOT}nowhere.md", f"{PRIVATE_ROOT}outer.md", "inner.png", "after.md")
    ]


def test_collection_network_guard_and_cleanup(monkeypatch: pytest.MonkeyPatch) -> None:
    from conftest import pytest_configure

    entries = (
        (socket.socket, "connect"),
        (socket.socket, "connect_ex"),
        (socket.socket, "sendto"),
        (socket, "create_connection"),
        (socket, "getaddrinfo"),
        (socket, "gethostbyname"),
        (socket, "gethostbyname_ex"),
        (socket, "gethostbyaddr"),
        (socket, "getnameinfo"),
    )
    # 外层会话已经封网，用独立替身验证本次配置确实拦截并逐一恢复。
    originals = {entry: Mock() for entry in entries}
    for (target, name), original in originals.items():
        monkeypatch.setattr(target, name, original)

    config = Mock(spec=pytest.Config)
    pytest_configure(config)
    config.add_cleanup.assert_called_once()
    cleanup = config.add_cleanup.call_args.args[0]
    try:
        for target, name in entries:
            with pytest.raises(pytest.fail.Exception, match="正式回归禁止网络和 DNS"):
                getattr(target, name)()
    finally:
        cleanup()
    for (target, name), original in originals.items():
        original.assert_not_called()
        assert getattr(target, name) is original


def test_blueprint_is_required(tmp_path: Path) -> None:
    governance(tmp_path)
    (tmp_path / "docs/project-blueprint.md").unlink()
    assert "docs/project-blueprint.md: MISSING_FILE" in hygiene.hygiene_issues(tmp_path)


@pytest.mark.parametrize("assignment", [
    "",
    "API_MODULES = (",
    "API_MODULES = MappingProxyType({})",
    "API_MODULES = MappingProxyType({'a': A, 'a': B})",
    "API_MODULES = MappingProxyType({**entries})",
    "API_MODULES = MappingProxyType({k: v for k, v in entries})",
    "API_MODULES = MappingProxyType({1: A})",
    "API_MODULES = MappingProxyType({key: A})",
    "API_MODULES = MappingProxyType({'a': mod.A})",
    "API_MODULES = MappingProxyType({'a': factory()})",
    "API_MODULES = MappingProxyType({'a': classes[0]})",
    "API_MODULES = MappingProxyType(dict(a=A))",
    "API_MODULES = MappingProxyType({'a': A}, other)",
    "API_MODULES = MappingProxyType(mapping={'a': A})",
    "API_MODULES = {'a': A}",
    "API_MODULES = alias = MappingProxyType({'a': A})",
    "API_MODULES = MappingProxyType({'a': A})\nAPI_MODULES: T = MappingProxyType({'b': B})",
    "if True:\n    API_MODULES = MappingProxyType({'a': A})",
])
def test_invalid_registry_fails_closed(tmp_path: Path, assignment: str) -> None:
    governance(tmp_path)
    put(tmp_path / "src/lingxingapi/api.py", assignment)
    result = rules_cli.scan_project(tmp_path)
    assert "MODULE_SCOPE: invalid or missing API_MODULES" in result["issues"]
    assert result["annotation_check"] == "incomplete"


@pytest.mark.parametrize("change", ["missing", "extra", "wrong", "writable", "unknown"])
def test_client_registry_mismatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, change: str
) -> None:
    from lingxingapi.api import API

    governance(tmp_path)
    synthetic_sdk(tmp_path)
    if change == "missing":
        monkeypatch.delattr(API, "basic")
    elif change == "extra":
        monkeypatch.setattr(API, "other", API.basic, raising=False)
    elif change == "wrong":
        monkeypatch.setattr(API, "basic", API.sales)
    elif change == "writable":
        monkeypatch.setattr(API, "basic", API.basic.setter(lambda self, value: None))
    else:
        monkeypatch.setattr(API, "basic", property(lambda self: None))
        monkeypatch.setitem(API.basic.fget.__annotations__, "return", "UnknownSection")
    result = rules_cli.scan_project(tmp_path)
    assert result["annotation_check"] == "incomplete"
    if change == "unknown":
        assert result["issues"] == ["SDK_IMPORT: NameError"]
    else:
        assert any(issue.startswith("MODULE_SCOPE:") for issue in result["issues"])


def incomplete_report(mode: str) -> dict[str, object]:
    return {
        "baseline_mode": mode,
        "registered_scenes": 0,
        "registered_methods": 0,
        "methods": [],
        "models": [],
        "unconnected_methods": {},
        "annotation_check": "incomplete",
        "example_gap_check": "not_run",
        "documentation_only_files_compared": [],
        "validator_cls_sources_checked": [],
    }


@pytest.mark.parametrize("linked", [False, True])
def test_gate_runpy_paths(tmp_path: Path, linked: bool) -> None:
    probe = 'import runpy; runpy.run_path("scripts/check_project_rules.py", run_name="__main__")'
    if linked:
        link = tmp_path / "repo"
        link.symlink_to(ROOT, target_is_directory=True)
        # Preload the SDK from its physical path before loading the gate via the link.
        probe = (
            "import runpy, lingxingapi; "
            f"runpy.run_path({str(link / 'scripts/check_project_rules.py')!r}, run_name='__main__')"
        )
    result = subprocess.run(
        [sys.executable, "-B", "-c", probe],
        cwd=ROOT, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[-1] == "PASS"


def test_gate_import_does_not_resolve_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    forbidden = Mock(side_effect=AssertionError("resolved path during import"))
    monkeypatch.setattr(Path, "resolve", forbidden)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(importlib.util.module_from_spec(spec))
    forbidden.assert_not_called()


@pytest.mark.parametrize("annotation, issue", [
    ("MissingClass", "SDK_IMPORT: NameError"),
    ("schema.BasicAPI", "SDK_IMPORT: AttributeError"),
    ("BasicAPI[int]", "SDK_IMPORT: TypeError"),
    ("SalesAPI", "MODULE_SCOPE: API.basic class mismatch"),
])
def test_property_annotation_cli_json(tmp_path: Path, annotation: str, issue: str) -> None:
    root = baseline_repo(tmp_path)
    api = root / "src/lingxingapi/api.py"
    signature = "def basic(self) -> BasicAPI:"
    assert api.read_text().count(signature) == 1
    api.write_text(api.read_text().replace(signature, f"def basic(self) -> {annotation}:"))
    result = subprocess.run(
        [sys.executable, "-B", "-W", "ignore:DSA is deprecated:Warning:asyncssh.crypto.misc",
         "-W", "ignore:DSA is deprecated:Warning:asyncssh.crypto.dsa",
         "scripts/check_project_rules.py", "--json"],
        cwd=root, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 1
    assert result.stderr == ""
    assert json.loads(result.stdout) == {**incomplete_report("none"), "issues": [issue]}


def test_top_level_deletion_keeps_complete_json(tmp_path: Path) -> None:
    root = baseline_repo(tmp_path)
    missing = "src/lingxingapi/api.py"
    (root / missing).unlink()
    for option, baseline, mode in [
        ("--baseline", str(ROOT), "directory"),
        ("--baseline-ref", "HEAD", "git_commit"),
    ]:
        result = subprocess.run(
            [sys.executable, "-B", "scripts/check_project_rules.py", "--json",
             "--docs-only", option, baseline],
            cwd=root, capture_output=True, text=True, check=False,
        )
        assert result.returncode == 1
        report = json.loads(result.stdout)
        issues = report.pop("issues")
        assert any(issue.startswith(missing + ": SEMANTICS") for issue in issues)
        assert any(issue.startswith("MODULE_SCOPE:") for issue in issues)
        assert report == incomplete_report(mode)


@pytest.mark.parametrize("relative", ["src/lingxingapi/api.py", "src/lingxingapi"])
def test_cli_rejects_registry_links_before_open(tmp_path: Path, relative: str) -> None:
    root = baseline_repo(tmp_path)
    link = root / relative
    target = link.rename(tmp_path / "outside")
    link.symlink_to(target, target_is_directory=target.is_dir())
    probe = """
import runpy
import sys
from pathlib import Path

target = Path(sys.argv.pop(1)).resolve()

def guard(event, args):
    if event == "open" and isinstance(args[0], str):
        if Path(args[0]).resolve().is_relative_to(target):
            raise AssertionError("opened linked source")

sys.addaudithook(guard)
runpy.run_path("scripts/check_project_rules.py", run_name="__main__")
"""
    result = subprocess.run(
        [sys.executable, "-B", "-c", probe, str(target), "--baseline-ref", "HEAD", "--json"],
        cwd=root, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 1
    report = json.loads(result.stdout)
    assert relative + ": SYMLINK" in report["issues"]
    assert report["baseline_mode"] == "none"
    assert report["annotation_check"] == "incomplete"
    with pytest.raises(ValueError):
        rules_cli.registered_scope(root)
    with pytest.raises(ValueError):
        rules_cli._load_api_modules(root)


def test_dist_never_loads_registry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    forbidden = Mock(side_effect=AssertionError("registry accessed"))
    monkeypatch.setattr(rules_cli, "_load_api_modules", forbidden)
    monkeypatch.setattr(sys, "argv", ["gate", "--check-dist", str(tmp_path)])
    monkeypatch.setattr(sys, "path", sys.path.copy())
    assert rules_cli.main() == 1  # Empty distribution directory.
    forbidden.assert_not_called()


def test_syntax_error_skips_example_parser(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    governance(tmp_path)
    put(tmp_path / "src/lingxingapi/api.py", "API_MODULES = (")
    forbidden = Mock(side_effect=AssertionError("parsed invalid source twice"))
    monkeypatch.setattr(rules, "example_gap_issues", forbidden)
    result = rules_cli.scan_project(tmp_path, baseline=ROOT, example_gaps_only=True)
    assert any("SEMANTICS after: invalid Python syntax" in issue for issue in result["issues"])
    assert any(issue.startswith("MODULE_SCOPE:") for issue in result["issues"])
    forbidden.assert_not_called()


@pytest.mark.parametrize("value", ["MappingProxyType(dict(sorted(API_MODULES.items())))", "None"])
def test_cli_rejects_conditional_registry_before_sdk_import(tmp_path: Path, value: str) -> None:
    root = baseline_repo(tmp_path)
    package = root / "src/lingxingapi"
    put(package / "__init__.py", 'raise AssertionError("unexpected SDK import")\n')
    with (package / "api.py").open("a", encoding="utf-8") as source:
        source.write(f"\nif sys.version_info >= (3, 13):\n    API_MODULES = {value}\n")
    result = subprocess.run(
        [sys.executable, "-B", "scripts/check_project_rules.py", "--json"],
        cwd=root, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 1
    assert result.stderr == ""
    assert json.loads(result.stdout) == {
        **incomplete_report("none"),
        "issues": ["MODULE_SCOPE: invalid or missing API_MODULES"],
    }


@pytest.mark.parametrize("binding", [
    "if flag:\n    API_MODULES: T = other",
    "while flag:\n    API_MODULES |= other",
    "for _, API_MODULES in entries: pass",
    "async for API_MODULES in entries: pass",
    "with manager as API_MODULES: pass",
    "async with manager as API_MODULES: pass",
    "try:\n    if flag: del API_MODULES\nfinally: pass",
    "try: pass\nexcept Error as API_MODULES: pass",
    "try: pass\nexcept* Error as API_MODULES: pass",
    "if (API_MODULES := other): pass",
    "import pkg as API_MODULES",
    "import API_MODULES.submodule",
    "from pkg import other as API_MODULES",
    "from pkg import API_MODULES",
    "match obj:\n    case API_MODULES: pass",
    "match obj:\n    case [*API_MODULES]: pass",
    "match obj:\n    case {**API_MODULES}: pass",
    "def API_MODULES(): pass",
    "async def API_MODULES(): pass",
    "class API_MODULES: pass",
    "@(API_MODULES := decorator)\ndef f(): pass",
    "def f(x=(API_MODULES := other)): pass",
    "def f() -> (API_MODULES := other): pass",
    "class C((API_MODULES := base)): pass",
    "f = lambda x=(API_MODULES := other): x",
    "items = [(API_MODULES := x) for x in entries]",
])
def test_module_registry_rebinding(tmp_path: Path, binding: str) -> None:
    put(tmp_path / "src/lingxingapi/api.py", "API_MODULES = MappingProxyType({'a': A})\n" + binding)
    with pytest.raises(ValueError):
        rules_cli._load_api_modules(tmp_path)


def test_local_registry_names_do_not_rebind_module(tmp_path: Path) -> None:
    put(tmp_path / "src/lingxingapi/api.py", """
API_MODULES: T = MappingProxyType({'a': A})
def f():
    API_MODULES = None
async def g(API_MODULES):
    del API_MODULES
class C:
    API_MODULES = other
local = lambda: (API_MODULES := other)
items = [API_MODULES for API_MODULES in entries]
obj.API_MODULES = API_MODULES
""")
    assert rules_cli._load_api_modules(tmp_path) == {"a": "A"}


@pytest.mark.parametrize("replacement", [None, {}])
def test_runtime_registry_requires_mapping_proxy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, replacement: object
) -> None:
    from lingxingapi import api

    governance(tmp_path)
    synthetic_sdk(tmp_path)
    if isinstance(replacement, dict):
        replacement = dict(api.API_MODULES)
    monkeypatch.setattr(api, "API_MODULES", replacement)
    result = rules_cli.scan_project(tmp_path)
    assert result["annotation_check"] == "incomplete"
    assert any(issue.startswith("MODULE_SCOPE:") for issue in result["issues"])


def test_conventions_replaces_old_register(tmp_path: Path) -> None:
    assert hygiene.CONVENTIONS == ".agents/references/sdk-conventions.md"
    assert not (ROOT / ".agents/references/approved-exceptions.md").exists()
    governance(tmp_path)
    (tmp_path / hygiene.CONVENTIONS).unlink()
    assert hygiene.hygiene_issues(tmp_path) == [f"{hygiene.CONVENTIONS}: MISSING_FILE"]


@pytest.mark.parametrize("field", [
    "appSecret", "APPSECRET", "AccessToken", "refreshToken", "rEfReShToKeN",
    "access_token", "refresh_token",
])
def test_short_credential_literals(field: str) -> None:
    value = "abc1234"
    for name, source in (
        ("docs/example.json", json.dumps({field: value})),
        ("tests/example.py", f'self.{field}: str = ("{value}")'),
        ("tests/example.py", f'{field} = "{value}"'),
    ):
        assert hygiene._text_issues(Path(name), source) == [f"{name}:1: PRIVATE_TEXT"]
    assert hygiene._text_issues(Path("tests/example.py"), f"{field}: str = state.value") == []


def test_camel_placeholders() -> None:
    path = Path("docs/example.json")
    for field, value in (("AppSecret", "hidden"), ("accessToken", "synthetic-example")):
        assert hygiene._text_issues(path, json.dumps({field: value})) == []
    field = "AppSecret"
    assert hygiene._text_issues(path, json.dumps({field: "hidden!more"})) == [
        "docs/example.json:1: PRIVATE_TEXT"
    ]
    for field in ("accessToken", "refreshToken", "access_token"):
        assert hygiene._text_issues(path, json.dumps({field: "hidden"})) == [
            "docs/example.json:1: PRIVATE_TEXT"
        ]


@pytest.mark.parametrize("name", ["docs/guide.md", "scripts/example.py", "tests/example.json"])
def test_root_tools_references(name: str) -> None:
    for prefix in ("", "./", "../", "/"):
        assert hygiene._text_issues(Path(name), f"# 引用 {prefix}{PRIVATE_ROOT}private") == [
            f"{name}:1: PRIVATE_DATA"
        ]
    for directory in ("src/lingxingapi/tools/", "tests/fixtures/tools/", "mytools/"):
        assert hygiene._text_issues(Path(name), f"# {directory}example") == []


def test_private_paths_and_frozen_digests() -> None:
    path = Path("tests/fixtures/example/manifest.json")
    digest = hashlib.sha256(b"example").hexdigest()
    entry = f'"{PRIVATE_ROOT}redaction/global.json": "{digest}"'
    assert hygiene._text_issues(path, entry) == [f"{path}:1: PRIVATE_DATA"]
    for text in (entry.replace(digest, "invalid"), entry.replace("global", "private")):
        assert hygiene._text_issues(path, text) == [f"{path}:1: PRIVATE_DATA"]
    assert hygiene._text_issues(Path("docs/guide.md"), entry) == [
        "docs/guide.md:1: PRIVATE_DATA"
    ]
    source = Path("tests/sample.py")
    assert hygiene._text_issues(source, 'value = "import tools' + r'\n"') == []
    assert hygiene._text_issues(source, f"# nested/{PRIVATE_ROOT}data_raw") == [
        "tests/sample.py:1: PRIVATE_DATA"
    ]


@pytest.mark.parametrize("field", ["appSecret", "accessToken", "refresh_token", "app_secret"])
def test_assignment_credential_boundaries(field: str) -> None:
    path = Path("tests/sample.py")
    value = '"abc" "1234"'
    for source in (
        f"{field} = ({value})",
        f"self.{field} = (\n {value}\n)",
        f"copy = self.{field} = {value}",
        f"{field} = other = {value}",
        f"first, [self.{field}, last] = (0, [{value}, 1])",
        f"*rest, {field} = 1, 2, {value}",
        f"{field}: str = ({value})",
    ):
        assert hygiene._text_issues(path, source) == [f"{path}:1: PRIVATE_TEXT"]
    for rhs in ("variable", "config.app_secret", "self.app_secret", "os.getenv('APP_SECRET')"):
        for annotation in ("", ": str"):
            source = f"中文 = 1; self.{field}{annotation} = {rhs}"
            assert hygiene._text_issues(path, source) == []
    for other in (
        f"read({field}='!abc12345')",
        f"read({{{field!r}: 'abc1234'}})",
        f"config.value  # {field}='abc1234'",
    ):
        assert hygiene._text_issues(path, f"{field} = {other}") == [f"{path}:1: PRIVATE_TEXT"]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("access_token", "abc1234"),
        ("accessToken", "abc1234"),
        ("app_secret", "real_secret_1234"),
        ("appSecret", "real_secret_1234"),
    ],
)
@pytest.mark.parametrize(
    "suffix", [".strip()", ".encode()", " + suffix", ' + "5678"', " or fallback", " if flag else other"]
)
def test_credential_literal_in_expression(field: str, value: str, suffix: str) -> None:
    path = Path("tests/sample.py")
    source = f'{field} = "{value}"{suffix}'
    assert hygiene._text_issues(path, source) == [f"{path}:1: PRIVATE_TEXT"]


@pytest.mark.parametrize("field", ["AppSecret", "appSecret", "app_secret"])
def test_python_bare_credential_context(field: str) -> None:
    path = Path("tests/sample.py")
    for reference in ("NEXT_TOKEN", "self.app_secret", "config.app_secret", 'os.getenv("APP_SECRET")'):
        for source in (
            f"{field} = {reference}",
            f'd = {{"{field}": {reference}}}',
            f"Client({field}={reference})",
            f"return_value = [Client(\n    {field}={reference}\n)]",
        ):
            assert hygiene._text_issues(path, source) == []
    assert hygiene._text_issues(path, f"a, {field} = config.pair") == []
    bare = f"{field}=abcdefghijk123"
    for source in (
        f"# {bare}",
        f's = "{bare}"',
        f's = f"{{name}} {bare}"',
        f"中文 = Client({field}=config.app_secret)  # {bare}",
    ):
        assert hygiene._text_issues(path, source) == [f"{path}:1: PRIVATE_TEXT"]
    assert hygiene._text_issues(path, f's = """\n{bare}\n"""') == [f"{path}:2: PRIVATE_TEXT"]


@pytest.mark.parametrize("prefix", ["rf", "fr", "RF", "Fr"])
def test_raw_fstring_root_path(prefix: str) -> None:
    path = Path("tests/sample.py")
    for tail in (r"\redaction\{x}.json", r"\test_{x}.py"):
        source = f'path = {prefix}"tools{tail}"'
        assert hygiene._text_issues(path, source) == [f"{path}:1: PRIVATE_DATA"]
    escape = r"\test_{x}.py"
    assert hygiene._text_issues(path, f'path = f"tools{escape}"') == []


@pytest.mark.parametrize("name", ["docs/example.json", "docs/example.md", "tests/sample.py"])
def test_complete_quoted_credentials(name: str) -> None:
    for value in ("hidden'more", 'hidden"more', "!abc12345", "***more", "hidden "):
        source = json.dumps({"AppSecret": value}, indent=2)
        assert hygiene._text_issues(Path(name), source) == [f"{name}:2: PRIVATE_TEXT"]
    assert hygiene._text_issues(Path(name), json.dumps({"AppSecret": "hidden"})) == []


@pytest.mark.parametrize(
    "field",
    ["accessToken", "refreshToken", "appSecret", "access_token", "refresh_token", "app_secret"],
)
def test_subscript_and_parameter_credentials(tmp_path: Path, field: str) -> None:
    governance(tmp_path)
    path = Path("src/lingxingapi/tools/sample.py")
    literal = repr("demoAbcD")
    target = f"obj.headers[{field!r}]"
    leaks = [
        f"{target} = {literal}",
        f"d[{field.swapcase()!r}]: str = {literal}",
        f"first, [*rest, {target}] = 1, [2, {literal}]",
        f"def f(first, {field}: str = {literal}, /, last=None): pass",
        f"def f(first, {field.swapcase()}: str = {literal}): pass",
        f"async def f(*, required, {field}: str = {literal}): pass",
        f"f = lambda first, {field}=({literal}): None",
        f"f = lambda *, {field}=({literal}): None",
        f"{target} = '***'; call({field}={literal})",
        f"def f({field}: str = '***', other=call({field}={literal})): pass",
        f"{field} = 'abcd'",
    ]
    source = "\n".join(leaks)
    expected = [f"{path}:{line}: PRIVATE_TEXT" for line in range(1, len(leaks) + 1)]
    put(tmp_path / path, source)
    assert hygiene._text_issues(path, source) == expected
    assert hygiene.hygiene_issues(tmp_path) == expected

    safe = ["token_var", "config.value", "''", "'***'", "'your_token'"]
    if field.casefold() in hygiene.TOKEN_FIELDS:
        safe.extend(repr(token) for token in sorted(hygiene.TEST_TOKENS))
    statements = [f"call({field}=longVariableName1234)", f"def f({field}, other={literal}): pass"]
    for value in safe:
        statements.extend([
            f"{target} = {value}",
            f"def f({field}: str = {value}, *, required): pass",
            f"f = lambda *, {field}={value}: None",
        ])
    source = "\n".join(statements)
    put(tmp_path / path, source)
    assert hygiene._text_issues(path, source) == []
    assert hygiene.hygiene_issues(tmp_path) == []


@pytest.mark.parametrize("name", ["docs/example.md", "docs/example.yaml", "tests/example.py"])
def test_long_bare_tokens_in_public_text(tmp_path: Path, name: str) -> None:
    governance(tmp_path)
    path = Path(name)
    token = "q6aTBv1Dab9uH2VpJkQz"
    query = f"GET https://example.com/api?accessToken={token}&page=1"
    yaml = f"refreshToken: {token}"
    source = f"{query}\n{yaml}"
    lines = [1, 2]
    if path.suffix == ".py":
        source = f'# {query}\nexample = """\n{yaml}\n{query}\n"""'
        lines = [1, 3, 4]
    put(tmp_path / path, source)
    expected = [f"{path}:{line}: PRIVATE_TEXT" for line in lines]
    assert hygiene._text_issues(path, source) == expected
    assert hygiene.hygiene_issues(tmp_path) == expected

    public = [
        "accessToken: string", "refreshToken: str", "access_token: optional",
        "access_token=None", "accessToken: Internationalization", "refresh_token=refresh_token",
        "accessToken=your_token_123456789", "refreshToken: offline-test",
    ]
    prefix = "# " if path.suffix == ".py" else ""
    source = "\n".join(prefix + line for line in public)
    put(tmp_path / path, source)
    assert hygiene._text_issues(path, source) == []
    assert hygiene.hygiene_issues(tmp_path) == []


@pytest.mark.parametrize("name", ["docs/sample.md", "docs/sample.yaml", "tests/sample.py"])
def test_encoded_tokens_and_field_descriptions(tmp_path: Path, name: str) -> None:
    governance(tmp_path)
    path = Path(name)
    encoded = "q6aT%2BBv1Dab9uH2VpJkQ"
    query = f"GET https://example.com/api?accessToken={encoded}&page=1"
    values = [
        "qUaT_BvJDabHuHVpJkQz", "qUaT+BvJDabHuHVpJkQz", "qUaT/BvJDabHuHVpJkQz",
        "qUaTBvJDabHuHVpJkQo=", "qUaTBvJDabHuHVpJkQz.", "qUaT%2fBvJDabHuHVpJkQz",
        "abcdefghijklmno1", "ABCDEFGHIJKLMNO1", "aBaBaBaBaBaBaBaBa",
        "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjMifQ.YWJjZA",
        "response.v2.qUaTBvJDabHuHVpJkQz", "data/qUaTBvJDabHuHVpJkQz/token",
    ]
    leaks = [query, f"Authorization: Bearer {encoded}"]
    leaks.extend(f"refresh_token: {value}" for value in values)
    source = "\n".join(leaks)
    lines = list(range(1, len(leaks) + 1))
    if path.suffix == ".py":
        source = f'# {query}\nexample = """\n{source}\n"""'
        lines = [1, *range(3, len(leaks) + 3)]
    put(tmp_path / path, source)
    expected = [f"{path}:{line}: PRIVATE_TEXT" for line in lines]
    assert hygiene._text_issues(path, source) == expected
    assert hygiene.hygiene_issues(tmp_path) == expected

    fields = [
        "authenticationToken", "DocumentationOnly", "response.v2.accessToken",
        "refreshAccessToken", "CustomerAccountDetails", "data.v1.refreshToken",
        "result/v12/customer_id", "string&page=1234567890123456", "str#1234567890123456",
    ]
    descriptions = [f"accessToken: {field}" for field in fields]
    source = "\n".join(descriptions)
    if path.suffix == ".md":
        source = "字段说明\n- " + "\n- ".join(descriptions)
    elif path.suffix == ".py":
        args = "\n        ".join(descriptions)
        comments = "\n# ".join(descriptions)
        source = f'def example():\n    """Args:\n        {args}\n    """\n# {comments}'
    put(tmp_path / path, source)
    assert hygiene._text_issues(path, source) == []
    assert hygiene.hygiene_issues(tmp_path) == []


def test_root_path_file_boundaries(tmp_path: Path) -> None:
    governance(tmp_path)
    path = Path("tests/sample.py")
    windows = PRIVATE_ROOT.replace("/", "\\") + "private.json"
    for source in (f"# {windows}", f'path = r"{windows}"', f"path = {windows!r}"):
        put(tmp_path / path, source)
        assert hygiene.hygiene_issues(tmp_path) == [f"{path}:1: PRIVATE_DATA"]
    private = "nested/" + windows.replace("private.json", "data_raw")
    put(tmp_path / path, f"path = {private!r}")
    assert hygiene.hygiene_issues(tmp_path) == [f"{path}:1: PRIVATE_DATA"]
    for escape in (r"\n", r"\t", r"\r"):
        put(tmp_path / path, f'value = "import tools{escape}"')
        assert hygiene.hygiene_issues(tmp_path) == []
    guide = Path("docs/example.md")
    for prefix in ("$PWD/", "${PWD}/", "./", "/", "docs/../", "a/b/../../"):
        put(tmp_path / guide, f'python "{prefix}{PRIVATE_ROOT.title()}private.py"')
        assert hygiene.hygiene_issues(tmp_path) == [f"{guide}:1: PRIVATE_DATA"]
    for prefix in ("my", "a/", "a/b/../", "src/lingxingapi/", "tests/fixtures/"):
        put(tmp_path / guide, f"{prefix}{PRIVATE_ROOT}public.py")
        assert hygiene.hygiene_issues(tmp_path) == []


def test_frozen_digest_contexts(tmp_path: Path) -> None:
    governance(tmp_path)
    count = 0
    assert len(hygiene.FROZEN_MANIFESTS) == 5
    for name in hygiene.FROZEN_MANIFESTS:
        text = (ROOT / name).read_text()
        manifest = json.loads(text)
        if "redaction_sha256" in manifest:
            groups = [manifest["redaction_sha256"]]
        else:
            groups = [sample["config_sha256"] for sample in manifest["samples"]]
        entries = [key for group in groups for key in group if key.startswith(PRIVATE_ROOT)]
        assert len(entries) == text.count(PRIVATE_ROOT)
        count += len(entries)
        path = put(tmp_path / name, text)
        assert hygiene.hygiene_issues(tmp_path) == []
        for changed in (groups[0], {"business": groups[0]}, {entries[0]: "0" * 64}):
            put(path, json.dumps(changed, indent=2))
            assert any("PRIVATE_DATA" in issue for issue in hygiene.hygiene_issues(tmp_path))
        path.unlink()
        for copy in ("notmanifest.json", "new-manifest.json"):
            other = put(tmp_path / "tests/fixtures/example" / copy, text)
            assert len(hygiene.hygiene_issues(tmp_path)) == len(entries)
            other.unlink()
    assert count == 38


def test_public_sample_contract() -> None:
    for name in (hygiene.CONVENTIONS, ".agents/skills/lingxing-redaction/SKILL.md"):
        text = (ROOT / name).read_text()
        paragraph = next(line for line in text.splitlines() if "`endpoint`" in line)
        for key in ("endpoint", "source", "arguments", "request", "response"):
            assert f"`{key}`" in paragraph
        assert "不含私有路径或原文" in paragraph


GOVERNANCE_DOCS = (
    "AGENTS.md",
    *(f".agents/skills/{skill}/SKILL.md" for skill in hygiene.SKILLS),
    "docs/project-blueprint.md",
)
SAMPLE_KEYS = ("endpoint", "source", "arguments", "request", "response")
INTERNAL_CODE = re.compile(r"(?<![A-Za-z0-9])(?:[SQ]\d+[a-z]?|Item\s*\d+)(?![A-Za-z0-9])")
LINK = re.compile(r"\]\((?!https?:|mailto:)([^)#\s]*)(?:#([^)\s]+))?\)")


def internal_code(text: str) -> bool:
    """Chinese text has no word boundary, so only ASCII neighbours are excluded."""
    return INTERNAL_CODE.search(text) is not None


def _without_fences(text: str) -> str:
    return re.sub(r"^(```|````).*?^\1", "", text, flags=re.MULTILINE | re.DOTALL)


def _prose(text: str) -> str:
    return re.sub(r"`[^`\n]*`", "", _without_fences(text))


def _slugs(path: Path) -> set[str]:
    text = _without_fences(path.read_text())
    headings = re.findall(r"^#{1,6}\s+(.+?)\s*#*$", text, re.MULTILINE)
    return {re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-") for title in headings}


def broken_links(name: str) -> list[str]:
    """Relative links must reach an existing file and, when anchored, a real heading."""
    source = ROOT / name
    issues = []
    for target, anchor in LINK.findall(_prose(source.read_text())):
        path = (source.parent / target).resolve() if target else source
        if not path.is_file():
            issues.append(f"{name}: {target}")
        elif anchor and path.suffix == ".md" and anchor not in _slugs(path):
            issues.append(f"{name}: {target}#{anchor}")
    return issues


def test_agents_entry_routes_to_manual_knowledge_base_and_skills() -> None:
    text = (ROOT / "AGENTS.md").read_text()
    assert len(text.splitlines()) <= 100
    assert "(.agents/references/sdk-conventions.md)" in text
    for term in (
        "本地官方文档知识库",
        "单页现查",
        "字段差异对照",
        "未接入接口盘点",
        "特例查询",
        "必须先查",
        "命名词典",
        "受控停用名",
        "七区排序",
        "五键样本",
        "附录 A、B、C",
        "静默降级",
        "亚马逊公开技术文档页",
        "登录墙",
        "立即停步",
        "维护者提供脱敏材料",
        "禁用钥匙串",
    ):
        assert term in text, term
    for skill in hygiene.SKILLS:
        assert f"(.agents/skills/{skill}/SKILL.md" in text


def test_governance_docs_match_current_foundation() -> None:
    retired = ("文档快照", "HTTP 401", "静默变化", "正文历史", "基" + "石")
    assert internal_code("进入S4阶段，按Q17执行") and internal_code("见Item 78")
    assert not internal_code("SHA256 与 UTF-8")
    for name in GOVERNANCE_DOCS:
        text = (ROOT / name).read_text()
        assert hygiene._text_issues(Path(name), text) == [], name
        assert PRIVATE_ROOT not in text.casefold(), name
        assert not internal_code(text), name
        assert broken_links(name) == [], name
        for term in retired:
            assert term not in text, (name, term)
        if name != "AGENTS.md":
            for key in SAMPLE_KEYS:
                assert f"`{key}`" in text, (name, key)
    assert hygiene.hygiene_issues(ROOT) == []
    for skill in (*hygiene.SKILLS[:3], hygiene.SKILLS[4]):
        text = (ROOT / f".agents/skills/{skill}/SKILL.md").read_text()
        assert "禁用钥匙串" in text and "全量本地" in text and "零失败" in text, skill
    read_only = (ROOT / f".agents/skills/{hygiene.SKILLS[0]}/SKILL.md").read_text()
    for term in ("单页现查", "字段差异对照", "未接入接口盘点", "特例查询", "登录墙"):
        assert term in read_only, term
    blueprint = (ROOT / "docs/project-blueprint.md").read_text()
    for term in ("轻量目录与更新日志", "按需单页现查", "类型与含义并排", "未接入接口盘点"):
        assert term in blueprint, term
    # Offline exception lookup never compares fields; the field comparison is two-way.
    for name in ("AGENTS.md", f".agents/skills/{hygiene.SKILLS[0]}/SKILL.md",
                 f".agents/skills/{hygiene.SKILLS[2]}/SKILL.md", "docs/project-blueprint.md"):
        text = (ROOT / name).read_text()
        assert "不比对字段契约" in text and "SDK 有而官方未列" in text, name
    assert "纯离线特例查询核对" not in (ROOT / f".agents/skills/{hygiene.SKILLS[2]}/SKILL.md").read_text()


def test_redaction_skill_covers_current_implementation() -> None:
    text = (ROOT / f".agents/skills/{hygiene.SKILLS[3]}/SKILL.md").read_text()
    for term in (
        "路径 `*` 只匹配列表下标",
        "`@` 匹配动态字典键对应的值子树",
        "末段 `@key`",
        "父字典须在同方向登记末段 `@key`",
        "`request_id`、`requestId`、`traceId`",
        "`response_time`、`responseTime`",
        "日差平移",
        "嵌套时间字段按各自路径规则独立处理",
        "/dp/{映射后的 ASIN}",
        "/stores/page/{映射后的页面标识}",
        "`.de` 商品页和 `.co.uk` 品牌店页",
        "预检在锁内完成",
        "同一把锁内读回核对摘要",
    ):
        assert term in text, term


def test_conventions_decisions() -> None:
    text = (ROOT / hygiene.CONVENTIONS).read_text()
    shared, naming = text.split("## 2.", 1)
    assert all(term in shared for term in ("core_schema", "正常非空", "空值或稀疏", "均不得退化"))
    dictionary = naming.split("## 3.")[0]
    for term in ("category_id", "brand_id", "uid_md5", "uid_idx", "amount", "quantity",
                 "_rate", "_ratio", "小数尺度", "_pct", "百分数尺度"):
        assert term in dictionary
    docs = text.split("## 6.")[1].split("## 7.")[0]
    rows = [line for line in docs.splitlines() if line.startswith("| ")]
    assert len(rows[2:]) == 10
    assert any(rules.SEPARATOR in row and "无配置" in row for row in rows)
    assert any("句号" in row and "不作硬门禁" in row for row in rows)


@dataclass(frozen=True)
class FrozenCase:
    rule: str
    case_id: str
    verdict: str
    path: str
    source: str


_SCHEMA = "src/lingxingapi/finance/schema.py"
_PARAM = "src/lingxingapi/finance/param.py"
_API = "src/lingxingapi/finance/api.py"
_SAMPLE = "tests/fixtures/finance/receivables.json"
_SECTIONS = (
    "主键与联合索引",
    "店铺、站点、仓库与关联实体",
    "商品标识与描述属性",
    "业务状态、分类与标志",
    "业务日期与时间范围",
    "数量、金额、费用与派生指标",
    "备注、创建更新信息与其他辅助字段",
)


def _row(declaration: str, comment: str = "") -> str:
    prefix = f"    # {comment}\n" if comment else ""
    return f"class Row(BaseModel):\n\n{prefix}    value: str = Field({declaration})\n"


RULE4_FROZEN_CASES = (
    *(
        FrozenCase("4", f"redundant-{key}", "violation", _PARAM, _row(f'{key}="value"'))
        for key in ("alias", "validation_alias")
    ),
    FrozenCase(
        "4",
        "mro",
        "allow",
        _PARAM,
        """
class FinanceShare(BaseModel):
    mids: list[int] = Field(alias="countryCodes")

class Receivables(FinanceShare):
    mids: list[int] = Field(alias="mids")
""",
    ),
    *(
        FrozenCase(
            "4",
            f"mapping-{key}-{wire}",
            verdict,
            _SCHEMA,
            _row(f"""{key}="wire", description="金额 [原字段 '{wire}']" """),
        )
        for key in ("alias", "validation_alias")
        for wire, verdict in (("wire", "allow"), ("other", "violation"))
    ),
    *(
        FrozenCase(
            "4",
            f"duplicate-{note}",
            "violation",
            _SCHEMA,
            _row('description="金额"', note),
        )
        for note in ("value", "金额")
    ),
    *(
        FrozenCase(
            "4", f"section-{title}", "allow", _SCHEMA, _row('description="金额"', title)
        )
        for title in _SECTIONS
    ),
    FrozenCase(
        "4",
        "parameter-note",
        "allow",
        _PARAM,
        _row('description="金额"', "金额按店铺币种填写"),
    ),
)


def _method(prose: str) -> str:
    return 'class Client:\n    async def query(self):\n        """' + prose + '"""\n'


RULE5_FROZEN_CASES = (
    FrozenCase(
        "5", "description-cn", "violation", _SCHEMA, _row('description="仅供内部盲审"')
    ),
    FrozenCase("5", "method-en", "violation", _API, _method("通过 Spec Gate 后使用。")),
    FrozenCase(
        "5", "comment-stage", "violation", _PARAM, _row("", "Stage " + "3 回补")
    ),
    FrozenCase(
        "5",
        "code-block",
        "allow",
        _API,
        _method(
            "示例。\n\n        .. code-block:: python\n\n            label = 'Spec Gate'"
        ),
    ),
    FrozenCase(
        "5",
        "identifier",
        "allow",
        _SCHEMA,
        _row('description="返回 spec_gate_id 字段"'),
    ),
    FrozenCase("5", "business", "allow", _PARAM, _row("", "订单审核通过后可发货")),
)


def _example(path: str, value: object) -> str:
    if path == _SAMPLE:
        return json.dumps({"data": [{"value": value}]}, ensure_ascii=False)
    if path == _SCHEMA:
        return _row(f"examples=[{value!r}]")
    return _method(
        f"Examples:\n\n        .. code-block:: python\n\n            value = {value!r}"
    )


RULE6_FROZEN_CASES = tuple(
    FrozenCase("6", f"{Path(path).stem}-{value}", verdict, path, _example(path, value))
    for path in (_SAMPLE, _SCHEMA, _API)
    for verdict, values in (
        (
            "violation",
            (
                "AAAA",
                "aaaa",
                "0000",
                "示示",
                "TESTASIN",
                "SDK-DEMO",
                "FXAMPLE",
                "12345",
                "test_item",
            ),
        ),
        ("allow", ("UK", "US", "DE", "example.com", "example.org", 0, 100, 12.34)),
    )
    for value in values
)


@dataclass(frozen=True)
class IncrementalCase:
    case_id: str
    verdict: str
    before: dict[str, str]
    current: dict[str, str]
    mode: str = "git"
    flags: tuple[str, ...] = ()
    renames: tuple[tuple[str, str], ...] = ()
    rule: str = "H6"


_BAD_SAMPLE = {_SAMPLE: _example(_SAMPLE, "AAAA")}
_GOOD_SAMPLE = {_SAMPLE: _example(_SAMPLE, "UK")}
_OLD_SAMPLE = "tests/fixtures/finance/previous.json"
_OLD_EXAMPLE = {_API: example_source({"v": "existing"})}
_NEW_EXAMPLE = {_API: example_source({"v": "updated"})}
_RUNTIME_CHANGE = {_API: _OLD_EXAMPLE[_API] + "\nLIMIT = 2\n"}

INCREMENTAL_H6_FROZEN_CASES = (
    *(
        IncrementalCase(f"{mode}-{action}", verdict, before, current, mode)
        for mode in ("directory", "git")
        for action, verdict, before, current in (
            ("add", "violation", {}, _BAD_SAMPLE),
            ("modify", "violation", _GOOD_SAMPLE, _BAD_SAMPLE),
            ("delete", "allow", _BAD_SAMPLE, {}),
            ("unchanged", "allow", _BAD_SAMPLE, _BAD_SAMPLE),
        )
    ),
    IncrementalCase(
        "rename",
        "allow",
        {_OLD_SAMPLE: _BAD_SAMPLE[_SAMPLE]},
        _BAD_SAMPLE,
        renames=((_OLD_SAMPLE, _SAMPLE),),
    ),
    IncrementalCase(
        "rename-edit",
        "violation",
        {_OLD_SAMPLE: _GOOD_SAMPLE[_SAMPLE]},
        _BAD_SAMPLE,
        renames=((_OLD_SAMPLE, _SAMPLE),),
    ),
    IncrementalCase(
        "unchanged-declaration",
        "allow",
        {_PARAM: _row('alias="value"')},
        {_PARAM: _row('alias="value"') + "\nLIMIT = 3\n"},
    ),
    IncrementalCase(
        "unchanged-json-path",
        "allow",
        _BAD_SAMPLE,
        {_SAMPLE: '{"data":[{"value":"AAAA","currency":"USD"}]}'},
    ),
    IncrementalCase(
        "uncontrolled-json", "allow", {}, {"tests/metrics.json": _BAD_SAMPLE[_SAMPLE]}
    ),
    IncrementalCase(
        "uncommitted",
        "violation",
        {_PARAM: _row("")},
        {_PARAM: _row('alias="value"')},
        "worktree",
    ),
    IncrementalCase("untracked", "violation", {}, _BAD_SAMPLE, "worktree"),
    IncrementalCase("empty-incremental", "allow", {}, _BAD_SAMPLE, "empty_tree"),
    IncrementalCase(
        "empty-global",
        "violation",
        {},
        {_SCHEMA: "class Row(BaseModel):\n    tags: list\n"},
        "empty_tree",
    ),
    IncrementalCase("default-runtime", "allow", _OLD_EXAMPLE, _RUNTIME_CHANGE),
    IncrementalCase(
        "docs-runtime",
        "violation",
        _OLD_EXAMPLE,
        _RUNTIME_CHANGE,
        flags=("--docs-only",),
    ),
    IncrementalCase(
        "docs-example", "allow", _OLD_EXAMPLE, _NEW_EXAMPLE, flags=("--docs-only",)
    ),
    IncrementalCase(
        "gap-overwrite",
        "violation",
        _OLD_EXAMPLE,
        _NEW_EXAMPLE,
        flags=("--example-gaps-only",),
    ),
    IncrementalCase(
        "gap-runtime",
        "violation",
        _OLD_EXAMPLE,
        _RUNTIME_CHANGE,
        flags=("--example-gaps-only",),
    ),
    IncrementalCase(
        "gap-fill",
        "allow",
        {_API: example_source({"v": ""})},
        _NEW_EXAMPLE,
        flags=("--example-gaps-only",),
    ),
)


def test_frozen_rule_contracts() -> None:
    seen = set()
    for rule, cases, violations, allowed in (
        ("4", RULE4_FROZEN_CASES, 6, 11),
        ("5", RULE5_FROZEN_CASES, 3, 3),
        ("6", RULE6_FROZEN_CASES, 27, 24),
        ("H6", INCREMENTAL_H6_FROZEN_CASES, 11, 12),
    ):
        assert sum(case.verdict == "violation" for case in cases) == violations
        assert sum(case.verdict == "allow" for case in cases) == allowed
        for case in cases:
            assert case.rule == rule and case.verdict in {"violation", "allow"}
            assert case.case_id and case.case_id not in seen
            seen.add(case.case_id)
            if isinstance(case, IncrementalCase):
                for old, new in case.renames:
                    assert old in case.before and new in case.current
                snapshots = (case.before, case.current)
            else:
                snapshots = ({case.path: case.source},)
            for snapshot in snapshots:
                for path, source in snapshot.items():
                    if path.endswith(".json"):
                        assert json.loads(source)["data"]
                    else:
                        assert path.endswith(".py") and ast.parse(source).body


@pytest.mark.parametrize("path", ["python", "json"])
def test_csv_hotpath_rejections(path: str, monkeypatch: pytest.MonkeyPatch) -> None:
    from argparse import Namespace
    from typing import Annotated

    from pydantic import BeforeValidator, TypeAdapter, ValidationError

    from lingxingapi.finance.schema import (
        IncomeStatementAsin,
        IncomeStatementLsku,
        IncomeStatementMsku,
    )
    from scripts import bench_sdk_hotpaths as bench

    name = "CommaSeparatedList"
    args = Namespace(warmup=1, rounds=2, batch_size=3)

    def validator(adapter):
        return adapter.validate_json if path == "json" else adapter.validate_python

    def encode(value):
        return json.dumps(value) if path == "json" else value

    monkeypatch.delattr(bench.fields, name, raising=False)
    scenarios = {row[0]: row[1:] for row in bench.scenarios()}
    mode, adapter, dense, sparse, reject = scenarios[name]
    assert mode == "baseline"
    assert dense == ["red,blue", "a,, a,a"] and sparse == [None, ""]
    assert reject == [1, False, []]
    baseline = validator(adapter)
    for model in (IncomeStatementAsin, IncomeStatementMsku, IncomeStatementLsku):
        finance = validator(TypeAdapter(model.model_fields["operator_names"].rebuild_annotation()))
        for value in dense + sparse:
            assert baseline(encode(value)) == finance(encode(value))
        for value in reject:
            with pytest.raises(ValidationError):
                finance(encode(value))
            with pytest.raises(AttributeError):
                baseline(encode(value))
    key = f"{name}/{path}/reject"
    assert bench.run(args)[key]["rejected_per_batch"] == len(reject)
    for distribution in ("dense", "sparse-null", "mixed"):
        assert bench.rejection_type(name, mode, distribution) is ValidationError

    def guarded(value):
        if value is not None and not isinstance(value, str):
            raise ValueError("需要字符串")
        return bench.split_csv(value)

    candidate = Annotated[list[str], BeforeValidator(guarded)]
    monkeypatch.setattr(bench.fields, name, candidate, raising=False)
    candidate_adapter = next(row[2] for row in bench.scenarios() if row[0] == name)
    validate_candidate = validator(candidate_adapter)
    result = bench.run(args)[key]
    assert result["mode"] == "candidate"
    assert result["rejected_per_batch"] == len(reject)
    for value in reject:
        with pytest.raises(ValidationError):
            validate_candidate(encode(value))

    def broken(value):
        raise AttributeError("unexpected")

    for scenario, version, *_ in bench.scenarios():
        for distribution in ("dense", "sparse-null", "mixed", "reject"):
            expected = bench.rejection_type(scenario, version, distribution)
            with pytest.raises(AttributeError, match="unexpected"):
                bench.measure(broken, [encode(1)], args, expected)


def test_offline_hotpath_cli(tmp_path: Path) -> None:
    script = ROOT / "scripts/bench_sdk_hotpaths.py"
    config = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert config["tool"]["pytest"]["ini_options"]["testpaths"] == ["tests"]
    assert not script.is_relative_to(ROOT / "tests")
    command = [sys.executable, "-B", str(script)]
    options = dict(cwd=tmp_path, capture_output=True, text=True)
    help_text = subprocess.run([*command, "--help"], check=True, **options).stdout
    assert "--compare" in help_text and "--quick" in help_text
    snapshot = tmp_path / "baseline.json"
    subprocess.run(
        [*command, "--quick", "--output", str(snapshot)], check=True, **options
    )
    data = json.loads(snapshot.read_text())
    for key in (
        "git_head",
        "python_version",
        "pydantic_version",
        "pydantic_core_version",
    ):
        assert data[key]
    assert data["config"] == dict(rounds=2, warmup=1, batch_size=500)
    names = """IntOrNone2Zero FloatOrNone2Zero StrOrNone2Blank ListOrNone2Empty
        NonNegativeInt NonBoolNonNegativeInt NonBoolInt NonNegativeFloat FiniteNumber
        FiniteNumberOrStr ResponseDateStr CommaSeparatedList FlattenDataRecords""".split()
    assert data["scenarios"].keys() == {
        f"{name}/{path}/{distribution}"
        for name in names
        for path in ("python", "json")
        for distribution in ("dense", "sparse-null", "mixed", "reject")
    }
    for result in data["scenarios"].values():
        assert result["mode"] in {"baseline", "candidate"}
        assert 0 < result["min_ms"] <= result["median_ms"] <= result["p95_ms"]
        assert result["ops_per_sec"] > 0
    for path in ("python", "json"):
        rejected = data["scenarios"][f"ListOrNone2Empty/{path}/reject"]
        assert rejected["rejected_per_batch"] == data["config"]["batch_size"]
    compare = [*command, "--quick", "--compare", str(snapshot)]
    table = subprocess.run(compare, check=True, **options).stdout
    assert "regressions=" in table and all(key in table for key in data["scenarios"])
    # 用相距足够远的基线隔离计时噪声，仅验证分组与退出码。
    gated = [*compare, "--fail-on-regression"]
    for scenario in data["scenarios"].values():
        scenario["median_ms"] = 1e12
    snapshot.write_text(json.dumps(data))
    passed = subprocess.run(gated, check=True, **options)
    assert "same_mode_regressions=0/104 cross_mode_regressions=0/0" in passed.stdout

    numeric = data["scenarios"]["NonBoolInt/python/dense"]
    numeric["median_ms"] = 1e-12
    numeric["mode"] = "baseline"
    snapshot.write_text(json.dumps(data))
    mixed = subprocess.run(gated, check=True, **options)
    assert "NonBoolInt/python/dense  baseline->candidate" in mixed.stdout
    assert "same_mode_regressions=0/103 cross_mode_regressions=1/1" in mixed.stdout

    numeric["mode"] = "candidate"
    snapshot.write_text(json.dumps(data))
    failure = subprocess.run(gated, **options)
    assert failure.returncode == 1
    assert "same_mode_regressions=1/104 cross_mode_regressions=0/0" in failure.stdout


@pytest.mark.parametrize(
    "case",
    (*RULE4_FROZEN_CASES, *RULE5_FROZEN_CASES, *RULE6_FROZEN_CASES),
    ids=lambda case: case.case_id,
)
def test_public_declaration_rules(case: FrozenCase) -> None:
    issues = list(rules.incremental_issues({}, {Path(case.path): case.source}, {}))
    assert bool(issues) == (case.verdict == "violation"), issues


@pytest.mark.parametrize(
    "case", INCREMENTAL_H6_FROZEN_CASES, ids=lambda case: case.case_id
)
def test_incremental_snapshots(tmp_path: Path, case: IncrementalCase) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    directory = tmp_path / "before" if case.mode == "directory" else None
    for name, source in case.before.items():
        put(root / name, source)
    if directory:
        shutil.copytree(root, directory)
        ref = None
    else:
        git(root, "init", "-q")
        git(root, "add", ".")
        git(root, "commit", "--allow-empty", "-qm", "before")
        ref = rules_cli.EMPTY_TREE if case.mode == "empty_tree" else "HEAD"
    for name in case.before.keys() - case.current.keys():
        (root / name).unlink()
    for name, source in case.current.items():
        put(root / name, source)
    if case.mode == "git":
        git(root, "add", "-A")
        git(root, "commit", "--allow-empty", "-qm", "after")
        ref = "HEAD^"
    issues = []
    _, mode = rules_cli.compare_sources(
        root,
        directory,
        ref,
        "--docs-only" in case.flags,
        "--example-gaps-only" in case.flags,
        issues,
    )
    assert mode != "input_error", issues
    if case.mode == "empty_tree":
        assert mode == "empty_tree_initial_import" and not issues
        for name, source in case.current.items():
            if name.endswith(".py"):
                issues.extend(
                    issue
                    for issue in rules.sdk_source_issues(source, Path(name))
                    if "BARE_CONTAINER" in issue
                )
    assert bool(issues) == (case.verdict == "violation"), issues


def test_model_nullability() -> None:
    source = """from __future__ import annotations
from typing import Annotated as Mark
type Count = Mark[Mark[int, 1], 2]
class Child(BaseModel):
    value: str
class Row(Child):
    count: Count = Field(default=None)
    text: str = None
    items: list[int | None] = None
    n: Count | None
    other: Mark[Optional[StrOrNone2Blank], 1]
    child: Child | None = None
    data: object = None
    anything: Any = None
class Plain:
    x: int = None
"""
    issues = rules.sdk_source_issues(source, Path(_SCHEMA))
    assert sum("NONE_DEFAULT" in issue for issue in issues) == 3
    assert sum("OPTIONAL_SCALAR" in issue for issue in issues) == 2
    assert len(issues) == 5
    assert len(rules.sdk_source_issues(source, Path(_PARAM))) == 3


@pytest.mark.parametrize("name", sorted(rules.BARE_CONTAINERS))
def test_bare_container_positions(name: str) -> None:
    source = f"""from __future__ import annotations
class Row:
    a: {name}
def query(a: {name}, /, *args: {name}, b: {name}, **kwargs: {name}) -> {name}:
    value: dict[str, '{name} | None']
Alias: TypeAlias = Annotated[{name}, Field(default_factory=list)]
type Another = tuple[{name}, ...]
"""
    assert len(rules.sdk_source_issues(source, Path(_API))) == 9
    for path in ("tests/test_reader.py", "scripts/check.py"):
        assert rules.sdk_source_issues(source, Path(path)) == []
    assert not rules.sdk_source_issues(
        "from __future__ import annotations\n"
        "v: Annotated[tuple[list[object], dict[str, object], set[str], "
        "ListOrNone2Empty[str], CommaSeparatedList[int]], list]\nx: Literal['dict']"
    )


@pytest.mark.parametrize(
    "name",
    ["asin", "asins", "transitions", "transition_rules", "shipment_plan_numbers"],
)
def test_type_only_changes_preserve_existing_metadata(name: str) -> None:
    source = _row(
        f'validation_alias="{name}", description="说明", examples=["AAAA"]', "说明"
    )
    source = source.replace("value:", name + ":")
    path = Path(_SCHEMA)
    current = source.replace(": str", ": list[object]").replace(
        "Field(", "Field(default_factory=list, "
    )
    assert not list(rules.incremental_issues({path: source}, {path: current}, {}))


def test_incremental_property_boundaries() -> None:
    path = Path(_SCHEMA)
    source = _row(
        'validation_alias=AliasChoices("a", "b"), description="金额 [原字段 \'b\']", examples=["AAAA", 1]'
    )
    assert not list(
        rules.incremental_issues({}, {path: source.replace("AAAA", "UK")}, {})
    )
    for changed in (
        source.replace('"b"', '"c"'),
        source.replace(", 1]", ', "test_sku"]'),
    ):
        assert list(rules.incremental_issues({path: source}, {path: changed}, {}))
    assert not list(
        rules.incremental_issues(
            {path: source}, {path: source.replace(", 1]", ", 2]")}, {}
        )
    )
    for text in (
        "审核状态与阶段结算",
        "`Spec Gate`",
        "```python\nlabel='双盲'\n```",
        "my_S" + "1a_flag",
    ):
        assert not list(rules.incremental_issues({}, {Path(_API): _method(text)}, {}))
    for text in (
        "双盲",
        "Phase " + "1",
        "Wave " + "A",
        "自治 L2",
        "approved-exceptions",
    ):
        assert list(rules.incremental_issues({}, {Path(_API): _method(text)}, {}))


def test_joint_declaration_probe() -> None:
    path = Path(_SCHEMA)
    source = """from __future__ import annotations
from typing import Annotated as Mark
from pydantic import BaseModel, Field as F, PositiveInt, StrictStr
import lingxingapi.fields
class Probe(BaseModel):
    x: PositiveInt | None
    y: StrictStr | None
    z: Mark[int, F(default=None)]
    a: Mark[str, F(alias="a", description="双盲", examples=["AAAA"])]
    b: lingxingapi.fields.NonBoolInt | None
type Batch[T: tuple] = list[T]
"""
    fields = Path("src/lingxingapi/fields.py")
    sources = {path: source, fields: (ROOT / fields).read_text()}
    issues = rules.sdk_source_issues(source, path, rules.SourceIndex(sources))
    assert sorted(issue.split(": ")[1].split(" ")[:2] for issue in issues) == [
        ["BARE_CONTAINER", "tuple"],
        ["NONE_DEFAULT", "z"],
        ["OPTIONAL_SCALAR", "b"],
        ["OPTIONAL_SCALAR", "x"],
        ["OPTIONAL_SCALAR", "y"],
    ]
    issues = list(rules.incremental_issues({}, sources, {}))
    assert sorted(issue.split(" ")[2] for issue in issues) == [
        "INTERNAL_TERM",
        "PLACEHOLDER",
        "REDUNDANT_ALIAS",
    ]
    assert all("Probe.a " in issue for issue in issues)


@pytest.mark.parametrize(
    ("statement", "prefix"),
    [
        ("import lingxingapi.finance.shared", "lingxingapi.finance.shared."),
        ("import lingxingapi.finance.shared as mod", "mod."),
        ("from lingxingapi.finance.shared import Row, Count", ""),
    ],
)
@pytest.mark.parametrize("alias", ["id", "x", None])
def test_import_bindings(statement: str, prefix: str, alias: str | None) -> None:
    shared = Path("src/lingxingapi/finance/shared.py")
    path = Path(_SCHEMA)
    parent = f"""from typing import Annotated as A
from pydantic import Field as Attr, BaseModel
Count = A[int, Attr(gt=0)]
Key = A[str, Attr(alias={alias!r})]
class Row(BaseModel):
    x: Key
"""
    source = f"""from __future__ import annotations
{statement}
class Child({prefix}Row):
    x: str = Field(alias="x")
    y: {prefix}Count | None
"""
    sources = {path: source, shared: parent}
    issues = rules.sdk_source_issues(source, path, rules.SourceIndex(sources))
    assert len(issues) == 1 and "OPTIONAL_SCALAR y" in issues[0]
    issues = list(rules.incremental_issues({shared: parent}, sources, {}))
    assert sum("REDUNDANT_ALIAS" in issue for issue in issues) == (alias != "id")


@pytest.mark.parametrize(
    ("statement", "prefix"),
    [
        ("from lingxingapi.fields import NonNegativeInt, FiniteFloat", ""),
        ("import lingxingapi.fields", "lingxingapi.fields."),
        ("from lingxingapi import fields", "fields."),
    ],
)
def test_reexported_scalars(statement: str, prefix: str) -> None:
    path = Path(_SCHEMA)
    source = f"""from __future__ import annotations
{statement}
class Row(BaseModel):
    count: {prefix}NonNegativeInt | None
    price: {prefix}FiniteFloat | None
"""
    sources = {
        path: source,
        Path(
            "src/lingxingapi/fields.py"
        ): "from pydantic import NonNegativeInt, FiniteFloat",
    }
    issues = rules.sdk_source_issues(source, path, rules.SourceIndex(sources))
    assert [issue.split()[1:3] for issue in issues] == [
        ["OPTIONAL_SCALAR", "count"],
        ["OPTIONAL_SCALAR", "price"],
    ]


@pytest.mark.parametrize("alias", ["id", "x"])
def test_package_reexports_and_inherited_alias(alias: str) -> None:
    path = Path(_SCHEMA)
    package = Path("src/lingxingapi/shared")
    previous = {
        package / "__init__.py": "from .bridge import Parent, types as public",
        package / "bridge.py": "from . import types\nfrom .types import Row as Parent",
        package / "types.py": f"""from pydantic import NonNegativeInt
Count = NonNegativeInt
class Row(BaseModel):
    x: str = Field(alias={alias!r})
""",
    }
    source = """from __future__ import annotations
from lingxingapi.shared import Parent, public
class Child(Parent):
    x: str = Field(alias="x")
    y: public.Count | None
"""
    sources = {**previous, path: source}
    issues = rules.sdk_source_issues(source, path, rules.SourceIndex(sources))
    assert len(issues) == 1 and "OPTIONAL_SCALAR y" in issues[0]
    issues = list(rules.incremental_issues(previous, sources, {}))
    assert sum("REDUNDANT_ALIAS" in issue for issue in issues) == (alias == "x")


def test_circular_reexports() -> None:
    path = Path(_SCHEMA)
    source = """from __future__ import annotations
from lingxingapi.left import Unknown, Count
class Row(BaseModel):
    x: Unknown | None
    y: Count | None
"""
    sources = {
        path: source,
        Path("src/lingxingapi/left.py"): "from .right import Unknown, Count",
        Path("src/lingxingapi/right.py"): (
            "from .left import Unknown\nfrom pydantic import PositiveInt as Count"
        ),
    }
    issues = rules.sdk_source_issues(source, path, rules.SourceIndex(sources))
    assert len(issues) == 1 and "OPTIONAL_SCALAR y" in issues[0]


def test_pydantic_scalar_origins() -> None:
    names = """PositiveInt NegativeInt NonPositiveInt PositiveFloat NegativeFloat
        NonPositiveFloat StrictInt StrictFloat StrictStr StrictBool NonNegativeInt
        NonNegativeFloat FiniteFloat""".split()
    source = """from __future__ import annotations
import pydantic.types as pt
from pydantic import StrictInt as Integer
class StrictStr(BaseModel): pass
class Row(BaseModel):
    child: StrictStr | None
    items: list[Integer] | None
    count: Integer | None
""" + "".join(f"    v{i}: pt.{name} | None\n" for i, name in enumerate(names))
    issues = rules.sdk_source_issues(source, Path(_SCHEMA))
    assert len(issues) == len(names) + 1
    assert all("OPTIONAL_SCALAR" in issue for issue in issues)
    assert not rules.sdk_source_issues(source, Path(_PARAM))


@pytest.mark.parametrize(
    ("declaration", "invalid"),
    [
        ("M[int, F(None)]", True),
        ("M[int, F(...)]", False),
        ("M[M[int, F(default=1)], F(default=None)]", True),
        ("M[M[int, F(default=None)], F(default=1)]", False),
        ("M[int, F(1)] = None", True),
        ("M[int, F(None)] = 1", False),
        ("M[int, F(None)] = F(...)", True),
        ("M[int, F(None)] = ...", False),
        ("M[int, F(None)] = F(default=1)", False),
        ("M[int, F(1)] = F(None)", True),
    ],
)
def test_field_default_precedence(declaration: str, invalid: bool) -> None:
    source = f"""from __future__ import annotations
from typing import Annotated as M
from pydantic import Field as F, BaseModel
class Row(BaseModel):
    x: {declaration}
"""
    issues = rules.sdk_source_issues(source)
    assert sum("NONE_DEFAULT" in issue for issue in issues) == invalid


def test_metadata_precedence_across_modules() -> None:
    shared = Path("src/lingxingapi/finance/shared.py")
    path = Path(_SCHEMA)
    bad = 'alias="x", description="双盲", examples=["AAAA"]'
    good = 'alias="id", description="编号", examples=["UK"]'
    parent = """from typing import Annotated as A
from pydantic import Field as Attr
Key = A[str, Attr({})]
"""
    source = """from typing import Annotated as M
from pydantic import Field as F
from .shared import Key
class Row(BaseModel):
    x: M[Key, F({})]
"""
    consumer = source.format("")
    before = {shared: parent.format(good), path: consumer}
    after = {shared: parent.format(bad), path: consumer}
    assert len(list(rules.incremental_issues(before, after, {}))) == 3
    for inner, outer in ((bad, good), (good, bad)):
        sources = {shared: parent.format(inner), path: source.format(outer)}
        issues = list(rules.incremental_issues({}, sources, {}))
        assert len(issues) == (3 if outer == bad else 0)
        assigned = {**sources, path: sources[path].rstrip() + f" = F({inner})"}
        assert len(list(rules.incremental_issues({}, assigned, {}))) == (
            3 if inner == bad else 0
        )
        changed = {
            shared: sources[shared].replace("A[str", "A[int"),
            path: sources[path].rstrip() + " = 1",
        }
        assert not list(rules.incremental_issues(sources, changed, {}))


@pytest.mark.parametrize(
    "template",
    [
        "type Batch[T: {}] = list[T]",
        "def f[T: {}](x: T) -> T: return x",
        "class X[T: (int, {})]: pass",
        "class X(dict[str, {}]): pass",
        "type Batch[T = {}] = list[T]",
        "type Batch[**P = [{}]] = Callable[P, int]",
        "type Batch[*Ts = *tuple[{}, ...]] = tuple[*Ts]",
        'Batch: "TypeAlias" = {}',
    ],
)
def test_generic_declarations(template: str) -> None:
    source = "from __future__ import annotations\n" + template
    issues = rules.sdk_source_issues(source.format("tuple"))
    assert len(issues) == 1 and "BARE_CONTAINER tuple" in issues[0]
    assert not rules.sdk_source_issues(source.format("tuple[int, ...]"))
    for path in ("tests/test_reader.py", "scripts/check.py"):
        assert not rules.sdk_source_issues(source.format("tuple"), Path(path))


def test_public_service_names() -> None:
    allowed = (
        "返回 Amazon S3 对象的下载地址。",
        "AWS S3",
        "S3 对象",
        "S3 存储桶",
        "S3 链接",
        "https://s3.amazonaws.com",
        "https://example.org/S1a",
        "详见[文档](https://example.org/S1a?q=S4a#S3b)下载说明",
    )
    forbidden = (
        "S1a",
        "S2b",
        "S3b",
        "S4a",
        "Stage 2",
        "Phase 1",
        "Wave A",
        "Spec Gate",
        "approved-exceptions",
        "双盲",
        "盲审",
        "自治 L0",
        "自治 L1",
        "自治 L2",
        "自治 L3",
        "Amazon S3，Stage 2",
        "详见（https://example.org）双盲",
        "详见[文档](https://example.org)双盲",
        "https://example.org、Stage 2",
    )
    for text in (*allowed, *forbidden):
        for source in (_method(text), _row(f"description={text!r}"), _row("", text)):
            issues = list(rules.incremental_issues({}, {Path(_SCHEMA): source}, {}))
            assert any("INTERNAL_TERM" in issue for issue in issues) == (
                text in forbidden
            ), text


@pytest.mark.parametrize("name", [_SCHEMA, _API, _SAMPLE])
def test_precision_and_padding(name: str) -> None:
    path = Path(name)
    for value in (
        "0.0000",
        "12.000000",
        "-0.0000",
        "+3.0000",
        "00:00:00.000000",
        "2026-12-01T00:00:00.000000Z",
        "1700000000",
        "1700000000000",
        "0000",
        "000000",
        "SKU0000",
        "12345",
        "0.0000x",
    ):
        current = {path: _example(name, value)}
        for previous in ({}, {path: _example(name, "1.7553")}):
            issues = list(rules.incremental_issues(previous, current, {}))
            assert bool(issues) == (
                value in {"0000", "000000", "SKU0000", "12345", "0.0000x"}
            )


def test_git_rename_with_changed_leaf(tmp_path: Path) -> None:
    git(tmp_path, "init", "-q")
    data = {"unchanged": "AAAA", "price": "1.7553", "name": "UK", "currency": "GBP"}
    put(tmp_path / _OLD_SAMPLE, json.dumps(data, indent=2))
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "before")
    git(tmp_path, "mv", _OLD_SAMPLE, _SAMPLE)
    put(tmp_path / _SAMPLE, json.dumps({**data, "name": "SKU0000"}, indent=2))
    status = subprocess.check_output(
        ["git", "diff", "--name-status", "-M", "HEAD"], cwd=tmp_path, text=True
    )
    assert status.startswith("R") and status.split()[1:] == [_OLD_SAMPLE, _SAMPLE]
    issues = []
    rules_cli.compare_sources(tmp_path, None, "HEAD", False, False, issues)
    assert len(issues) == 1 and "PLACEHOLDER ('name',)" in issues[0]


@pytest.mark.parametrize("mode", ["git_commit", "directory"])
def test_flattened_data_original_fields(tmp_path: Path, mode: str) -> None:
    root = baseline_repo(tmp_path)
    baseline = ROOT if mode == "directory" else None
    ref = "HEAD" if mode == "git_commit" else None
    for module, count in (("fba", 8), ("finance", 6), ("product", 3)):
        path = root / f"src/lingxingapi/{module}/schema.py"
        source = path.read_text()
        marker = "[原字段 'data."
        assert source.count(marker) == count
        path.write_text(source.replace(marker, "查询结果" + marker))

    issues = []
    _, actual = rules_cli.compare_sources(root, baseline, ref, False, False, issues)
    assert actual == mode
    assert issues == []

    path = root / "src/lingxingapi/fba/schema.py"
    source = path.read_text()
    for key, wrong in (
        ("data.records", "data.list"),
        ("data.list", "data.records"),
        ("data.packingGroupList", "data"),
        ("data.shipmentList", "data.shipmentLis"),
    ):
        source = source.replace(f"查询结果[原字段 '{key}']", f"[原字段 '{wrong}']", 1)
    path.write_text(source)
    rules_cli.compare_sources(root, baseline, ref, False, False, issues)
    assert len(issues) == 4
    for cls in ("StaPlans", "Shipments", "PackingGroups", "ShipmentDetails"):
        assert any(f"{cls}.data ORIGINAL_FIELD" in issue for issue in issues)


@pytest.mark.parametrize("mode", ["git_commit", "directory"])
def test_effective_flatten_key_changes(tmp_path: Path, mode: str) -> None:
    root = tmp_path / "repo"
    before = tmp_path / "before"
    base = Path("src/lingxingapi/base/schema.py")
    schema = Path(_SCHEMA)
    mixins = """class FlattenDataMixin:
    _flatten_key = "list"

class FlattenDataRecords(FlattenDataMixin):
    _flatten_key = "records"
"""
    models = """from lingxingapi.base.schema import FlattenDataMixin, FlattenDataRecords

class Shipments(FlattenDataMixin):
    _flatten_key = "list"
    data: list = Field(description="[原字段 'data.list']")
    other: str = Field(description="[原字段 'legacy']")

class Plans(FlattenDataRecords):
    data: list = Field(description="[原字段 'data.records']")

class Plain:
    data: list = Field(description="[原字段 'data']")

class Legacy(FlattenDataMixin):
    data: list = Field(description="[原字段 'legacy']")

class Aliased(FlattenDataRecords):
    data: list = Field(alias="rows", description="[原字段 'legacy']")

class Validated(FlattenDataRecords):
    data: list = Field(validation_alias="rows", description="[原字段 'legacy']")
"""
    for folder in (root, before):
        put(folder / base, mixins)
        put(folder / schema, models)
    baseline = before
    ref = None
    if mode == "git_commit":
        git(root, "init", "-q")
        git(root, "add", ".")
        git(root, "commit", "-qm", "before")
        baseline = None
        ref = "HEAD"

    def check(source: str, expected: str | None, shared: str = mixins) -> None:
        put(root / base, shared)
        put(root / schema, source)
        issues = []
        _, actual = rules_cli.compare_sources(root, baseline, ref, False, False, issues)
        assert actual == mode
        if expected is None:
            assert issues == []
        else:
            assert len(issues) == 1 and f"{expected}.data ORIGINAL_FIELD" in issues[0]

    changed = models.replace('_flatten_key = "list"', '_flatten_key = "records"')
    check(changed, "Shipments")
    check(changed.replace("data.list", "data.records"), None)
    check(models, "Plans", mixins.replace('"records"', '"rows"'))
    check(models.replace("Plans(FlattenDataRecords)", "Plans(FlattenDataMixin)"), "Plans")
    check(models.replace("Plans(FlattenDataRecords)", "Plans"), "Plans")
    check(models.replace("Plain:", "Plain(FlattenDataMixin):"), "Plain")
    extracted = models.replace("Legacy(", "Shared(") + "\nclass Legacy(Shared): pass\n"
    check(extracted, None)
    check(
        extracted.replace("Shared(FlattenDataMixin)", "Shared(FlattenDataRecords)"),
        "Shared",
    )

    renamed = Path("src/lingxingapi/moved/schema.py")
    assert not list(
        rules.incremental_issues(
            {base: mixins, schema: models},
            {base: mixins, renamed: extracted},
            {renamed: schema},
        )
    )


def test_duplicate_comment_created_by_description() -> None:
    path = Path(_SCHEMA)
    before = _row('description="旧说明"', "金额")
    after = before.replace("旧说明", "金额")
    issues = list(rules.incremental_issues({path: before}, {path: after}, {}))
    assert len(issues) == 1 and "DUPLICATE_COMMENT" in issues[0]
    for current in (after.replace(": str", ": int"), after.replace("    # 金额\n", "")):
        assert not list(rules.incremental_issues({path: after}, {path: current}, {}))
    for title in _SECTIONS:
        source = _row(f'description="{title}"', title)
        assert not list(rules.incremental_issues({}, {path: source}, {}))


@pytest.mark.parametrize("ending", ["\n", "\n\n"])
def test_first_line_section_has_no_preceding_blank(ending: str) -> None:
    path = Path(_API)
    source = f"# {_SECTIONS[0]}\ndef query(): pass{ending}"
    index = rules.SourceIndex({path: source})
    declarations = dict(rules._declarations(index, path, source))
    assert declarations["", "query"][1]["comment"] == _SECTIONS[0]


@pytest.mark.parametrize(
    "snippet",
    [".. code-block:: python\n\n    label = '当前样本'", "```python\nlabel = '当前样本'\n```", "`当前样本`"],
)
def test_wording_excludes_code_in_both_scans(snippet: str) -> None:
    doc = "说明。\n\n" + snippet + "\n\n结束。"
    for text, expected in ((doc, False), (doc + "当前样本", True)):
        assert any("PUBLIC_WORDING" in issue for issue in rules.docstring_issues(text)) == expected
        issues = list(rules.incremental_issues({}, {Path(_API): _method(text)}, {}))
        assert any("INTERNAL_TERM" in issue for issue in issues) == expected


# ---------------------------------------------------------------------------
# 手册：受控停用名与附录 A/B/C 五列表
# ---------------------------------------------------------------------------

FROZEN_EXACT = {"sku", "skus", "currency_icon", "remark"}
FROZEN_SUFFIX = ("_time_local", "_time_cnt", "_remark")
APPROVED_PATHS = {
    "A05": "response.data.records.*.otherFbaTransactionFees",
    "A08": "response.data.*.line_number",
    "A22": "response.data.records.*.customerCountryCode",
    "A24": "response.data.list.*.item_list.*.zid",
    "A28": "response.data.*.new_source",
    "A29": "response.data.*.type",
    "A30": "response.total",
    "A38": "response.data.*.is_parent",
}
METHODS = {"basic": {"States", "Sellers"}, "finance": {"Receivables", "IncomeStatementSellers"}}


def entry(
    identifier: str = "A01",
    methods: str = "basic.States",
    ignored: str = "—",
    boundary: str = "边界",
    decision: str = "决定",
) -> str:
    return f"| {identifier} | {methods} | {ignored} | {boundary} | {decision} |"


def real_manual() -> conventions.Manual:
    return conventions.load_conventions(ROOT)


def test_banned_names_are_frozen_in_the_manual() -> None:
    banned = real_manual().banned
    assert banned.exact == FROZEN_EXACT
    assert banned.suffix == FROZEN_SUFFIX


def test_banned_names_match_case_sensitively_by_kind() -> None:
    banned = real_manual().banned
    for name in ("sku", "skus", "currency_icon", "remark", "create_time_cnt", "x_time_local", "item_remark", "_remark"):
        assert banned.is_banned(name), name
    for name in ("SKU", "Remark", "msku", "lsku", "fnsku", "sku_id", "currency_symbol", "remarks", "time_local", "note", "x_time_Local"):
        assert not banned.is_banned(name), name
    assert banned.match("remark") == ("exact", "remark")
    assert banned.match("pair_time_cnt") == ("suffix", "_time_cnt")


def test_real_manual_tables_are_exactly_the_approved_set() -> None:
    manual = real_manual()
    sizes = [len(manual.appendix(letter)) for letter in "ABC"]
    assert sizes == [57, 1, 3]
    assert [e.id for e in manual.appendix("A")] == [f"A{i:02d}" for i in range(1, 58)]
    assert [e.id for e in manual.appendix("B")] == ["B01"]
    assert [e.id for e in manual.appendix("C")] == ["C01", "C02", "C03"]
    assert sum(len(e.ignored) for e in manual.entries) == 71
    assert all(not e.ignored for letter in "BC" for e in manual.appendix(letter))
    by_id = {e.id: e for e in manual.entries}
    for identifier, path in APPROVED_PATHS.items():
        assert path in by_id[identifier].ignored
    assert sum(len(by_id[f"A{i}"].ignored) for i in range(39, 53)) == 51
    assert sum(len(by_id[f"A{i}"].ignored) for i in range(53, 58)) == 12
    assert len(by_id["A23"].methods) == 14 and len(by_id["A36"].methods) == 5
    assert len(by_id["A37"].methods) == 10 and len(by_id["B01"].methods) == 46
    assert all(len(by_id[f"A0{i}"].methods) == 5 for i in range(1, 6))
    assert "AdsInvoiceDetailData | None" in by_id["A10"].decision
    # 排除项不得出现在忽略列。
    ignored = {path for e in manual.entries for path in e.ignored}
    assert not any(p.endswith(("next_token", ".gmt_modified", ".item_purchase_remark")) for p in ignored)
    assert "response.data.*.list" not in ignored and "response.total" not in {
        p for e in manual.entries if e.id != "A30" for p in e.ignored
    }


def test_real_manual_appendix_b01_lists_every_token_response_method() -> None:
    from typing import get_type_hints

    from lingxingapi.api import API_MODULES
    from lingxingapi.base.schema import ResponseV1Token

    expected = {
        f"{module}.{name}"
        for module, cls in API_MODULES.items()
        for name, function in vars(cls).items()
        if not name.startswith("_") and callable(function)
        and isinstance(ret := get_type_hints(function)["return"], type) and issubclass(ret, ResponseV1Token)
    }
    b01 = next(e for e in real_manual().appendix("B") if e.id == "B01")
    assert set(b01.methods) == expected and len(b01.methods) == len(expected) == 46
    assert "ResponseV1Token" in b01.decision and "同步核对" in b01.decision


def test_real_manual_decisions_stay_public() -> None:
    for e in real_manual().entries:
        text = e.boundary + e.decision
        assert not hygiene._root_tools(text) and not hygiene.PRIVATE.search(text), e.id
    for e in real_manual().appendix("A")[38:]:
        assert not any(word in e.decision for word in ("REPORT", "verification", "验收.md", "诊断", "私有")), e.id
        assert "tests/" in e.decision and "维护者" in e.decision, e.id
    for letter in ("A53", "A54", "A55", "A56", "A57"):
        decision = next(e for e in real_manual().entries if e.id == letter).decision
        assert "强校验" in decision and "不降级" in decision


def test_manual_wording_matches_the_registered_strong_checks() -> None:
    text = (ROOT / conventions.MANUAL).read_text(encoding="utf-8")
    assert "另行强校验本身不授予忽略建模许可" in text and "专用契约继续强校验" in text
    assert "有条件放行、缺键补值和另行强校验的键不属于忽略建模" not in text
    assert "同名声明的类型、必填性、默认值、传参方式发生实质变更" in text


def test_split_row_is_escape_aware() -> None:
    assert conventions._split_row("| a | b \\| c | d |") == ["a", "b | c", "d"]
    assert conventions._split_row("| `AdsInvoiceDetailData \\| None` |") == ["`AdsInvoiceDetailData | None`"]
    assert conventions._split_row("| a | b") is None
    assert conventions._split_row("| a | b \\|") is None
    assert conventions._split_row("a | b |") is None


def test_valid_manual_and_query_api() -> None:
    a = (
        entry("A01", "basic.States, basic.Sellers", "response.data.*.x, response.total", "含 \\| 的边界"),
        entry("A02", "basic.States", "response.data.records.*.y"),
        entry("A03", "finance.Receivables"),
    )
    manual = conventions.parse_manual(
        manual_text(a, (entry("B01", "basic.Sellers"),), (entry("C01", "finance.Receivables"),)),
        methods=METHODS,
    )
    assert manual.lookup("basic.States") == manual.entries[:2]
    assert [e.id for e in manual.lookup("basic.Sellers")] == ["A01", "B01"]
    assert manual.ignored_paths("basic.States") == {"response.data.*.x", "response.total", "response.data.records.*.y"}
    assert manual.ignored_paths("basic.Sellers") == {"response.data.*.x", "response.total"}
    assert manual.ignored_paths("finance.Receivables") == frozenset()
    assert manual.lookup("States") == () and manual.lookup("basic") == ()
    assert manual.entries[0].boundary == "含 | 的边界"
    # 不提供方法全集时只校验格式。
    assert conventions.parse_manual(manual_text((entry(methods="x.Unknown"),))).entries[0].methods == ("x.Unknown",)


BROKEN = {
    "legacy_header": (manual_text(header="| 边界 | 适用决定及证据 |\n| --- | --- |"), "旧两列表头"),
    "bad_header": (manual_text(header=MANUAL_HEADER.replace("忽略建模路径", "路径")), "表头须为"),
    "missing_separator": (manual_text(header=MANUAL_HEADER.splitlines()[0]), "分隔行"),
    "bad_separator": (manual_text(header=MANUAL_HEADER.replace("| --- | --- | --- | --- | --- |", "| - | --- | --- | --- | --- |")), "分隔行"),
    "four_columns": (manual_text(("| A01 | basic.States | — | 边界 |",)), "5 列"),
    "six_columns": (manual_text((entry() + " 多 |",)), "5 列"),
    "unescaped_pipe": (manual_text((entry(boundary="Data | None"),)), "5 列"),
    "empty_column": (manual_text((entry(decision=" "),)), "空列"),
    "duplicate_id": (manual_text((entry("A01"), entry("A01"))), "编号 A01 重复"),
    "duplicate_id_across": (manual_text((entry("A01"),), (entry("A01", "basic.Sellers"),)), "须形如 B01"),
    "id_format": (manual_text((entry("a1"),)), "须形如 A01"),
    "wrong_letter": (manual_text((entry("B01"),)), "须形如 A01"),
    "wildcard_method": (manual_text((entry(methods="finance.*"),)), "禁止通配符"),
    "short_name": (manual_text((entry(methods="States"),)), "完整 module.Method"),
    "class_name": (manual_text((entry(methods="finance.IncomeStatement"),)), "不存在或归属错误"),
    "missing_method": (manual_text((entry(methods="basic.NoSuch"),)), "不存在或归属错误"),
    "wrong_module": (manual_text((entry(methods="finance.States"),)), "归属错误，该方法属于 basic.States"),
    "unregistered_module": (manual_text((entry(methods="nomod.States"),)), "未在 API_MODULES 注册"),
    "duplicate_method": (manual_text((entry(methods="basic.States, basic.States"),)), "重复项"),
    "empty_method_item": (manual_text((entry(methods="basic.States,"),)), "完整 module.Method"),
    "no_direction": (manual_text((entry(ignored="data.x"),)), "request. 或 response."),
    "bare_direction": (manual_text((entry(ignored="response."),)), "至少一段"),
    "empty_segment": (manual_text((entry(ignored="response.data..x"),)), "空段"),
    "trailing_dot": (manual_text((entry(ignored="response.data.x."),)), "空段"),
    "repeated_segment": (manual_text((entry(ignored="response.data.data.x"),)), "重复段"),
    "swallowing_wildcard": (manual_text((entry(ignored="response.data.*"),)), "通配符结尾"),
    "partial_wildcard": (manual_text((entry(ignored="response.data.*x.y"),)), "非法段"),
    "double_wildcard": (manual_text((entry(ignored="response.data.**.y"),)), "非法段"),
    "illegal_character": (manual_text((entry(ignored="response.data.a-b"),)), "非法段"),
    "duplicate_path_in_row": (manual_text((entry(ignored="response.a, response.a"),)), "重复项"),
    "dash_mixed": (manual_text((entry(ignored="—, response.a"),)), "须以 request. 或 response. 开头"),
    "b_nonempty": (manual_text(b=(entry("B01", ignored="response.data.x"),)), "只能为 —"),
    "c_nonempty": (manual_text(c=(entry("C01", ignored="response.total"),)), "只能为 —"),
    "duplicate_grant": (
        manual_text((entry("A01", "basic.States, basic.Sellers", "response.total"), entry("A02", "basic.Sellers", "response.total"))),
        "已由 A01 授权",
    ),
    "missing_appendix": (manual_text().replace("## 附录 C 暂留技术债与官方形态缺口", "## 附录 D 其他"), "附录 A、B、C"),
    "reordered_appendix": (
        manual_text().replace("附录 A 正式批准特例", "附录 X").replace("附录 B 已知存量待改", "附录 A 正式批准特例").replace("附录 X", "附录 B 已知存量待改"),
        "附录 A、B、C",
    ),
    "extra_appendix": (manual_text() + "\n## 附录 D 其他\n\n| x |\n", "附录 A、B、C"),
    "no_table": (manual_text().replace(MANUAL_HEADER, "正文"), "缺少表格"),
    "trailing_prose": (manual_text((entry(),)) + "\n补充说明。\n", "表后存在多余内容"),
    "broken_row": (manual_text(("| A01 | basic.States | — | 边界 | 决定",)), "格式损坏"),
    "banned_missing": (manual_text(banned=""), "须恰有一处受控停用名表"),
    "banned_twice": (manual_text(banned=MANUAL_BANNED + "\n" + MANUAL_BANNED), "须恰有一处受控停用名表"),
    "banned_header": (manual_text(banned=MANUAL_BANNED.replace("匹配方式", "方式")), "表头须为"),
    "banned_without_table": (manual_text(banned="**受控停用名**。\n\n正文\n"), "受控停用名表缺失"),
    "banned_no_separator": (manual_text(banned=MANUAL_BANNED.replace("| --- | --- |\n", "")), "分隔行"),
    "banned_no_suffix_row": (manual_text(banned="\n".join(MANUAL_BANNED.splitlines()[:-1]) + "\n"), "`exact` 与 `suffix` 两行"),
    "banned_swapped": (
        manual_text(banned=MANUAL_BANNED.replace("`exact`", "`tmp`").replace("`suffix`", "`exact`").replace("`tmp`", "`suffix`")),
        "`exact` 与 `suffix` 两行",
    ),
    "banned_empty_cell": (manual_text(banned=MANUAL_BANNED.replace("`sku`, `skus`, `currency_icon`, `remark`", " ")), "条目为空或格式损坏"),
    "banned_unquoted": (manual_text(banned=MANUAL_BANNED.replace("`sku`, ", "sku, ")), "条目为空或格式损坏"),
    "banned_uppercase": (manual_text(banned=MANUAL_BANNED.replace("`sku`", "`SKU`")), "非法或重复条目"),
    "banned_duplicate": (manual_text(banned=MANUAL_BANNED.replace("`skus`", "`sku`")), "非法或重复条目"),
    "banned_suffix_shape": (manual_text(banned=MANUAL_BANNED.replace("`_remark`", "`remark`")), "非法或重复条目"),
    "empty_a": (manual_text(a=()), "只有表头和分隔行"),
    "empty_b": (manual_text(b=()), "只有表头和分隔行"),
    "empty_c": (manual_text(c=()), "只有表头和分隔行"),
    "empty_all": (manual_text(a=(), b=(), c=()), "只有表头和分隔行"),
    "chapter_missing": (manual_text().replace("## 2. 词典", "## 2x 词典"), "第 2 章"),
}


@pytest.mark.parametrize("case", sorted(BROKEN))
def test_broken_manual_is_blocked_with_line_numbers(case: str) -> None:
    text, message = BROKEN[case]
    with pytest.raises(conventions.ConventionsError) as caught:
        conventions.parse_manual(text, methods=METHODS)
    issues = caught.value.issues
    assert issues and any(message in issue for issue in issues), issues
    assert all(issue.startswith(f"{conventions.MANUAL.as_posix()}:") and ": CONVENTIONS " in issue for issue in issues)
    assert all(issue.split(":")[1].isdigit() and int(issue.split(":")[1]) >= 1 for issue in issues)


def test_error_line_points_at_the_broken_row() -> None:
    text = manual_text((entry("A01"), entry("A02", methods="basic.NoSuch")))
    line = text.split("\n").index(entry("A02", methods="basic.NoSuch")) + 1
    with pytest.raises(conventions.ConventionsError) as caught:
        conventions.parse_manual(text, methods=METHODS)
    assert caught.value.issues[0].startswith(f"{conventions.MANUAL.as_posix()}:{line}: ")


def test_real_manual_file_is_validated_from_disk(tmp_path: Path) -> None:
    with pytest.raises(conventions.ConventionsError, match="手册缺失"):
        conventions.load_manual(tmp_path)
    put(tmp_path / conventions.MANUAL, manual_text())
    assert [e.id for e in conventions.load_manual(tmp_path).entries] == ["A01", "B01", "C01"]
    (tmp_path / conventions.MANUAL).unlink()
    (tmp_path / conventions.MANUAL).symlink_to(ROOT / conventions.MANUAL)
    with pytest.raises(conventions.ConventionsError, match="手册缺失"):
        conventions.load_manual(tmp_path)


def test_public_methods_come_from_registered_classes(tmp_path: Path) -> None:
    put(tmp_path / "src/lingxingapi/api.py", "API_MODULES = MappingProxyType({'a': A, 'b': B})\n")
    put(
        tmp_path / "src/lingxingapi/a/api.py",
        "class Helper:\n    async def Other(self): ...\n"
        "class A:\n    async def One(self): ...\n    def Two(self): ...\n    def _hidden(self): ...\n"
        "    x = 1\n    def Nested(self):\n        def inner(): ...\n",
    )
    assert conventions.public_methods(tmp_path) == {"a": {"One", "Two", "Nested"}, "b": frozenset()}
    (tmp_path / "src/lingxingapi/a/api.py").unlink()
    (tmp_path / "src/lingxingapi/a/api.py").symlink_to(tmp_path / "src/lingxingapi/api.py")
    with pytest.raises(ValueError):
        conventions.public_methods(tmp_path)
    assert conventions.public_methods(ROOT)["tools"] == {"MonitorAsins", "MonitorKeywords", "ProductAlerts", "InventoryAlerts"}
    assert sum(len(v) for v in conventions.public_methods(ROOT).values()) == 192


def test_conventions_module_is_stdlib_only_and_loads_in_isolated_mode() -> None:
    tree = ast.parse((ROOT / "tests/support/conventions.py").read_text(encoding="utf-8"))
    imported = {
        (node.module or "").split(".")[0] if isinstance(node, ast.ImportFrom) else alias.name.split(".")[0]
        for node in ast.walk(tree)
        for alias in (node.names if isinstance(node, (ast.Import, ast.ImportFrom)) else [])
        if not (isinstance(node, ast.ImportFrom) and node.level)
    } | {"os" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.level}
    assert imported <= set(sys.stdlib_module_names)
    assert not any(isinstance(n, ast.ImportFrom) and n.level for n in ast.walk(tree))
    probe = textwrap.dedent(
        """
        import importlib.util, json, sys
        from pathlib import Path
        root = Path(sys.argv[1])
        before = set(sys.modules)
        spec = importlib.util.spec_from_file_location("isolated_conventions", root / "tests/support/conventions.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        manual = module.load_conventions(root)
        loaded = {name.split(".")[0] for name in set(sys.modules) - before}
        print(json.dumps({
            "loaded": sorted(loaded),
            "rows": len(manual.entries),
            "stdlib": sorted(loaded - set(sys.stdlib_module_names) - {spec.name}),
            "modules": module.load_api_modules(root)["sales"],
        }))
        """
    )
    result = subprocess.run(
        [sys.executable, "-B", "-I", "-S", "-c", probe, str(ROOT)],
        capture_output=True, text=True, check=False, cwd=ROOT / "scripts",
    )
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["rows"] == len(real_manual().entries) and report["modules"] == "SalesAPI"
    assert report["stdlib"] == [] and "lingxingapi" not in report["loaded"]
    assert "support" not in report["loaded"] and "pydantic" not in report["loaded"]


def test_gate_never_imports_support_at_module_level() -> None:
    tree = ast.parse((ROOT / "scripts/check_project_rules.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [node.module or ""] if isinstance(node, ast.ImportFrom) else [a.name for a in node.names]
            assert not any(name.split(".")[0] in {"support", "lingxingapi"} for name in names)
    wrapper = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_load_api_modules")
    assert any(isinstance(n, ast.ImportFrom) and n.module == "support.conventions" for n in ast.walk(wrapper))
    assert Path("tests/support/conventions.py") in rules_cli.GATES


def test_load_api_modules_wrapper_matches_the_shared_parser() -> None:
    assert rules_cli._load_api_modules(ROOT) == conventions.load_api_modules(ROOT)
    assert not hasattr(rules_cli, "_check_registry_bindings")


@pytest.mark.parametrize(
    "state", ["missing", "legacy", "unknown_method", "wrong_module", "no_banned_table", "empty_a", "empty_b", "empty_c"]
)
def test_project_scan_blocks_a_broken_manual(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, state: str
) -> None:
    governance(tmp_path)
    synthetic_sdk(tmp_path)
    texts = {
        "legacy": manual_text(header="| 边界 | 适用决定及证据 |\n| --- | --- |"),
        "unknown_method": manual_text((entry(methods="basic.NoSuch"),)),
        "wrong_module": manual_text((entry(methods="sales.States"),)),
        "no_banned_table": manual_text(banned=""),
        "empty_a": manual_text(a=()),
        "empty_b": manual_text(b=()),
        "empty_c": manual_text(c=()),
    }
    if state == "missing":
        (tmp_path / hygiene.CONVENTIONS).unlink()
    else:
        put(tmp_path / hygiene.CONVENTIONS, texts[state])
    for stage in ("compare_sources", "fixture_inventory"):
        monkeypatch.setattr(rules_cli, stage, Mock(side_effect=AssertionError(stage)))
    for options in ({}, {"baseline_ref": rules_cli.EMPTY_TREE}, {"docs_only": True}):
        result = rules_cli.scan_project(tmp_path, **options)
        assert any("CONVENTIONS" in issue for issue in result["issues"]), result["issues"]
        assert result["annotation_check"] == "incomplete" and result["registered_methods"] == 0


def test_project_scan_accepts_the_real_manual_and_passes_banned_names(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    governance(tmp_path)
    synthetic_sdk(tmp_path)
    seen = []

    def spy(*args: object, **kwargs: object) -> tuple[list[str], str]:
        seen.append(kwargs["banned_names"])
        return [], "none"

    monkeypatch.setattr(rules_cli, "compare_sources", spy)
    assert rules_cli.scan_project(tmp_path)["issues"] == []
    assert seen[0].exact == FROZEN_EXACT and seen[0].suffix == FROZEN_SUFFIX


# ---------------------------------------------------------------------------
# 停用名增量门禁
# ---------------------------------------------------------------------------

BANNED = conventions.BannedNames(frozenset(FROZEN_EXACT), FROZEN_SUFFIX)
SYNTH_REGISTRY = (
    "from types import MappingProxyType\n"
    "from lingxingapi.demo.api import DemoAPI\n"
    "API_MODULES = MappingProxyType({'demo': DemoAPI})\n"
)
SYNTH_BASE = "from pydantic import BaseModel\n\n\nclass Base(BaseModel):\n    sid: int = 0\n"


def synth(api: str = "", schema: str = "", param: str = "", base: str = SYNTH_BASE) -> dict[Path, str]:
    """最小合成树：注册一个 demo 板块，方法体 ``api`` 缩进进板块类。"""
    header = "from __future__ import annotations\nfrom typing import Annotated, ClassVar\nfrom pydantic import BaseModel, Field\nfrom lingxingapi.base.schema import Base\n\n"
    return {
        Path("src/lingxingapi/api.py"): SYNTH_REGISTRY,
        Path("src/lingxingapi/base/schema.py"): base,
        Path("src/lingxingapi/demo/api.py"): "class DemoAPI:\n" + textwrap.indent(api or "pass\n", "    "),
        Path("src/lingxingapi/demo/schema.py"): header + schema,
        Path("src/lingxingapi/demo/param.py"): header + param,
    }


def banned_issues(previous: dict[Path, str], current: dict[Path, str], renames: dict[Path, Path] | None = None) -> list[str]:
    issues = list(rules.incremental_issues(previous, current, renames or {}, banned_names=BANNED))
    return [issue for issue in issues if "BANNED_NAME" in issue]


def test_public_names_enumeration() -> None:
    sources = synth(
        api=(
            "async def Query(self, sid, /, mid, *args, remark=None, _hidden=None, **extra):\n"
            "    def inner(sku): ...\n"
            "async def _private(self, sku): ...\n"
            "@staticmethod\n"
            "def Static(first, second): ...\n"
            "@classmethod\n"
            "def Factory(cls, third): ...\n"
            "async def Keywords(self, *, only, _item_time_cnt=None, **_rest): ...\n"
            "async def Variadic(self, *_args, **options): ...\n"
        ),
        schema=(
            "class Row(Base):\n"
            "    name: str = ''\n"
            "    _hidden: str = ''\n"
            "    kind: ClassVar[str] = 'x'\n"
            "    alias_field: str = Field(default='', alias='sku', validation_alias='remark')\n"
            "    def helper(self, sku): ...\n"
            "    class Inner(BaseModel):\n"
            "        nested: int = 0\n"
            "class Child(Row):\n"
            "    kind: str = ''\n"
            "    name: ClassVar[str] = ''\n"
            "class Plain:\n"
            "    sku: str = ''\n"
        ),
    )
    names = rules.public_names(rules.SourceIndex(sources), {"demo": "DemoAPI"})
    params = {(o.rpartition(".")[2], n) for k, o, n in names if k == "param"}
    assert params == {
        ("Query", "sid"), ("Query", "mid"), ("Query", "args"), ("Query", "remark"), ("Query", "extra"),
        ("Keywords", "only"), ("Variadic", "options"),
    }
    fields = {(o.rpartition(".")[2], n) for k, o, n in names if k == "field"}
    assert fields == {
        ("Row", "sid"), ("Row", "name"), ("Row", "alias_field"),
        ("Child", "sid"), ("Child", "alias_field"), ("Child", "kind"),
    }
    # 共享 base 目录自身不枚举，只经继承暴露在业务模型上。
    assert not any(".base." in o for _, o, _ in names)


@pytest.mark.parametrize(
    "api_before, api_after, expected",
    [
        ("async def Q(self, msku): ...", "async def Q(self, sku): ...", 1),
        ("async def Q(self): ...", "async def Q(self, remark=None): ...", 1),
        ("async def Q(self): ...", "async def Q(self, *, skus=None): ...", 1),
        ("async def Q(self): ...", "async def Q(self, sku, /): ...", 1),
        ("async def Q(self): ...", "async def Q(self, *remark): ...", 1),
        ("async def Q(self): ...", "async def Q(self, **currency_icon): ...", 1),
        ("async def Q(self): ...", "async def Q(self, item_remark=None, create_time_cnt=None): ...", 2),
        ("async def Q(self): ...", "async def Q(self, order_time_local=None): ...", 1),
        ("async def Q(self): ...", "async def Q(self, msku=None, SKU=None, remarks=None, note=None): ...", 0),
        ("async def Q(self): ...", "async def Q(self):\n    def inner(sku): ...\n    return inner", 0),
        ("async def Q(self): ...", "async def Q(self): ...\nasync def _P(self, sku): ...", 0),
        ("async def Q(self): ...", "async def Q(self): ...\nasync def R(self, sku): ...", 1),
        ("async def _Q(self, sku): ...", "async def Q(self, sku): ...", 1),
        ("async def Q(self, sku): ...", "async def Q(self, sku): ...", 0),
        ("async def Q(self, sku): ...", "async def Q(\n    self,\n    sku,  # 备注\n): ...", 0),
        ("async def Q(self, sku): ...", "async def Q(self, sku, extra=None): ...", 0),
        ("async def Q(self, sku): ...", "async def Renamed(self, sku): ...", 1),
        ("async def Q(self, sku): ...", "async def Q(self, remark): ...", 1),
    ],
)
def test_incremental_banned_api_parameters(api_before: str, api_after: str, expected: int) -> None:
    assert len(banned_issues(synth(api=api_before + "\n"), synth(api=api_after + "\n"))) == expected


@pytest.mark.parametrize(
    "api_before, api_after, expected",
    [
        # 同名停用参数的类型、默认值、必填性或传参方式变化。
        ("async def Q(self, sku: str): ...", "async def Q(self, sku: int): ...", 1),
        ("async def Q(self, sku: str): ...", "async def Q(self, sku: str | None): ...", 1),
        ("async def Q(self, sku: str): ...", "async def Q(self, sku: str = ''): ...", 1),
        ("async def Q(self, sku: str = ''): ...", "async def Q(self, sku: str = 'x'): ...", 1),
        ("async def Q(self, sku: str = ''): ...", "async def Q(self, sku: str): ...", 1),
        ("async def Q(self, sku: str): ...", "async def Q(self, *, sku: str): ...", 1),
        ("async def Q(self, sku: str): ...", "async def Q(self, sku: str, /): ...", 1),
        ("async def Q(self, *sku: str): ...", "async def Q(self, **sku: str): ...", 1),
        ("async def Q(self, sku): ...", "async def Q(self, sku: str): ...", 1),
        # 无实质变化。
        ("async def Q(self, sku: str = ''): ...", "async def Q(\n    self,\n    sku:   str='',  # 备注\n): ...", 0),
        ("async def Q(self, sku: str): ...", "async def Q(self, other: int, sku: str): ...", 0),
        ("async def Q(self, sku: 'str'): ...", "async def Q(self, sku: str): ...", 0),
        ("async def Q(self, msku: str): ...", "async def Q(self, msku: int): ...", 0),
        ("async def Q(self, _sku: str): ...", "async def Q(self, _sku: int): ...", 0),
        ("async def Q(self, sku: str): ...", "@staticmethod\nasync def Q(sku: int): ...", 0),
    ],
)
def test_incremental_banned_parameter_contract_changes(api_before: str, api_after: str, expected: int) -> None:
    issues = banned_issues(synth(api=api_before + "\n"), synth(api=api_after + "\n"))
    assert len(issues) == expected
    assert all("实质变更" in issue or expected == 0 for issue in issues)


ALIAS_SCHEMA = "Name = Annotated[str, Field(description='旧')]\nOther = Annotated[int, Field(ge=0)]\n"


@pytest.mark.parametrize(
    "before, after, expected",
    [
        ("class Row(Base):\n    remark: str\n", "class Row(Base):\n    remark: str = ''\n", 1),
        ("class Row(Base):\n    remark: str = ''\n", "class Row(Base):\n    remark: str\n", 1),
        ("class Row(Base):\n    remark: str = ''\n", "class Row(Base):\n    remark: int = 0\n", 1),
        ("class Row(Base):\n    remark: str = ''\n", "class Row(Base):\n    remark: str = Field(default='', max_length=3)\n", 1),
        ("class Row(Base):\n    remark: str = ''\n", "class Row(Base):\n    remark: str = Field(default_factory=str)\n", 1),
        ("class Row(Base):\n    remark: str = ''\n", "class Row(Base):\n    remark: str = Field('', validation_alias='old_remark')\n", 1),
        ("class Row(Base):\n    remark: str | None = None\n", "class Row(Base):\n    remark: str = ''\n", 1),
        ("class Row(Base):\n    remark: str = ''\n", "class Row(Base):\n    remark: ClassVar[str] = ''\n", 0),
        # 类型别名内联：别名定义改变，使用它的存量字段接受域随之改变。
        (ALIAS_SCHEMA + "class Row(Base):\n    remark: Other = 0\n", ALIAS_SCHEMA.replace("ge=0", "ge=1") + "class Row(Base):\n    remark: Other = 0\n", 1),
        (ALIAS_SCHEMA + "class Row(Base):\n    remark: Name = ''\n", ALIAS_SCHEMA.replace("旧", "新") + "class Row(Base):\n    remark: Name = ''\n", 0),
        (ALIAS_SCHEMA + "class Row(Base):\n    remark: Name = ''\n", ALIAS_SCHEMA + "class Row(Base):\n    remark: str = ''\n", 1),
        # 仅文案、排版、注释、示例变化不报。
        ("class Row(Base):\n    remark: str = Field(default='', description='甲', examples=['a'])\n", "class Row(Base):\n    # 说明\n    remark:   str = Field(\n        default='',\n        description='乙',\n        examples=['b'],\n    )\n", 0),
        ("class Row(Base):\n    remark: Annotated[str, Field(description='甲')] = ''\n", "class Row(Base):\n    remark: Annotated[str, Field(description='乙')] = ''\n", 0),
        ("class Row(Base):\n    remark: str = ''\n", "class Row(Base):\n    remark: 'str' = Field(...)\n", 1),
        # 继承生效的契约：父类字段变化影响子类，等价覆写不报。
        ("class Row(Base):\n    remark: str = ''\nclass Kid(Row):\n    pass\n", "class Row(Base):\n    remark: int = 0\nclass Kid(Row):\n    pass\n", 2),
        ("class Row(Base):\n    remark: str = ''\nclass Kid(Row):\n    pass\n", "class Row(Base):\n    remark: str = ''\nclass Kid(Row):\n    remark: str = ''\n", 0),
        ("class Row(Base):\n    remark: str = ''\nclass Kid(Row):\n    pass\n", "class Row(Base):\n    remark: str = ''\nclass Kid(Row):\n    remark: int = 0\n", 1),
    ],
)
def test_incremental_banned_field_contract_changes(before: str, after: str, expected: int) -> None:
    assert len(banned_issues(synth(schema=before), synth(schema=after))) == expected


@pytest.mark.parametrize(
    "before, after, expected",
    [
        ("class Row(Base):\n    msku: str = ''\n", "class Row(Base):\n    sku: str = ''\n", 1),
        ("class Row(Base):\n    name: str = ''\n", "class Row(Base):\n    name: str = ''\n    remark: str = ''\n", 1),
        ("class Row(Base):\n    name: str = ''\n", "class Row(Base):\n    name: str = ''\n    create_time_cnt: str = ''\n    memo_remark: str = ''\n", 2),
        ("class Row(Base):\n    name: str = ''\n", "class Row(Base):\n    name: str = ''\n    paid_time_local: str = ''\n    skus: list[str] = []\n", 2),
        ("class Row(Base):\n    name: str = ''\n", "class Row(Base):\n    name: str = ''\n\nclass New(Base):\n    currency_icon: str = ''\n", 1),
        ("class Row(Base):\n    _sku: str = ''\n", "class Row(Base):\n    sku: str = ''\n", 1),
        ("class Row(Base):\n    name: str = ''\n", "class Row(Base):\n    name: str = ''\n    _sku: str = ''\n    _remark: str = ''\n", 0),
        ("class Row(Base):\n    sku: ClassVar[str] = ''\n", "class Row(Base):\n    sku: ClassVar[str] = 'x'\n", 0),
        ("class Row(Base):\n    sku: ClassVar[str] = ''\n", "class Row(Base):\n    sku: str = ''\n", 1),
        ("class Row(Base):\n    name: str = ''\n", "class Row(Base):\n    name: str = ''\n    kind: ClassVar[str] = ''\n    remark: ClassVar[str] = ''\n", 0),
        ("class Row(Base):\n    name: str = ''\n", "class Row(Base):\n    name: str = Field(default='', alias='remark')\n    symbol: str = Field(default='', validation_alias='currency_icon')\n", 0),
        ("class Row(Base):\n    name: str = ''\n", "class Row(Base):\n    name: str = ''\n    symbol: str = Field('', alias='sku', validation_alias='remark')\n", 0),
        ("class Row(Base):\n    remark: str = ''\n", "class Row(Base):\n    remark: str = ''\n    other: int = 0\n", 0),
        ("class Row(Base):\n    remark: str = ''\n", "class Row(Base):\n    # 备注说明\n    remark:   str   =   ''\n", 0),
        ("class Row(Base):\n    remark: str = ''\n", "class Row(Base):\n    remark: str = Field(default='', description='备注')\n", 0),
        ("class Row(Base):\n    remark: str = ''\n", "class Row(Base):\n    remark: str = ''\n\nclass Other(Row):\n    pass\n", 1),
        ("class Row(Base):\n    remark: str = ''\nclass Kid(Row):\n    pass\n", "class Row(Base):\n    remark: str = ''\nclass Kid(Row):\n    remark: str = ''\n", 0),
    ],
)
def test_incremental_banned_model_fields(before: str, after: str, expected: int) -> None:
    assert len(banned_issues(synth(schema=before), synth(schema=after))) == expected


def test_incremental_banned_inheritance_and_parent_changes() -> None:
    schema = "class Plain(Base):\n    name: str = ''\nclass Rich(Base):\n    name: str = ''\n    remark: str = ''\n"
    # 换父类后新暴露。
    before = synth(schema=schema + "class Kid(Plain):\n    pass\n")
    after = synth(schema=schema + "class Kid(Rich):\n    pass\n")
    issues = banned_issues(before, after)
    assert len(issues) == 1 and "Kid.remark" in issues[0]
    # 共享基类新增停用名，所有子类新暴露。
    base = SYNTH_BASE + "    remark: str = ''\n"
    issues = banned_issues(synth(schema=schema), synth(schema=schema, base=base))
    assert [i.split(" ")[1] for i in issues] == ["Plain.remark"]  # Rich 原有该字段，不是新暴露。
    # 子类继承已有父类的停用名并重新声明，不是新暴露。
    kid = "class Kid(Rich):\n    pass\n"
    assert not banned_issues(synth(schema=schema + kid), synth(schema=schema + kid.replace("pass", "remark: str = ''")))
    # 抽出共享父类，子类原有存量仍由父类提供。
    owned = "class Kid(Base):\n    remark: str = ''\n"
    moved = "class Mid(Base):\n    remark: str = ''\nclass Kid(Mid):\n    pass\n"
    issues = banned_issues(synth(schema=owned), synth(schema=moved))
    assert len(issues) == 1 and "Mid.remark" in issues[0]


def test_incremental_banned_validator_and_nested_models_are_covered() -> None:
    schema = (
        "class Item(Base):\n    name: str = ''\n"
        "class Row(Base):\n    items: list[Item] = []\n"
        "    @field_validator('items')\n    @classmethod\n    def check(cls, value, remark=None): ...\n"
    )
    added = schema.replace("class Item(Base):\n    name: str = ''\n", "class Item(Base):\n    name: str = ''\n    sku: str = ''\n")
    issues = banned_issues(synth(schema=schema), synth(schema=added))
    assert len(issues) == 1 and "Item.sku" in issues[0]  # validator 形参不属于公开声明。


def test_incremental_banned_file_rename_keeps_stock() -> None:
    old = synth(schema="class Row(Base):\n    remark: str = ''\n")
    new = dict(old)
    moved = Path("src/lingxingapi/demo/schema_moved.py")
    new[moved] = new.pop(Path("src/lingxingapi/demo/schema.py"))
    # 是否传入 Git 改名表都不影响结论：纯移动按两份快照的内容识别。
    assert banned_issues(old, new, {moved: Path("src/lingxingapi/demo/schema.py")}) == []
    assert banned_issues(old, new) == []
    # 移动并实质改变声明、复制新增、歧义的相同内容均不豁免。
    changed = dict(new)
    changed[moved] = changed[moved].replace("remark: str", "remark: int")
    assert len(banned_issues(old, changed)) == 1
    copied = dict(old)
    copied[moved] = old[Path("src/lingxingapi/demo/schema.py")]
    assert len(banned_issues(old, copied)) == 1
    twin = dict(new)
    twin[Path("src/lingxingapi/demo/schema_twin.py")] = new[moved]
    assert len(banned_issues(old, twin)) == 2
    # 引用同文件内类型的存量在移动后契约保持一致。
    local = synth(schema="class Item(Base):\n    name: str = ''\nclass Row(Base):\n    remark: Item\n")
    relocated = dict(local)
    relocated[moved] = relocated.pop(Path("src/lingxingapi/demo/schema.py"))
    assert banned_issues(local, relocated) == []


def test_incremental_banned_names_are_opt_in_and_pure_memory(monkeypatch: pytest.MonkeyPatch) -> None:
    before = synth(schema="class Row(Base):\n    name: str = ''\n")
    after = synth(schema="class Row(Base):\n    name: str = ''\n    remark: str = ''\n")
    assert [i for i in rules.incremental_issues(before, after, {}) if "BANNED_NAME" in i] == []
    monkeypatch.setattr(Path, "read_text", Mock(side_effect=AssertionError("disk")))
    monkeypatch.setattr(Path, "read_bytes", Mock(side_effect=AssertionError("disk")))
    monkeypatch.setattr(Path, "open", Mock(side_effect=AssertionError("disk")))
    assert len(banned_issues(before, after)) == 1


def test_incremental_banned_names_need_both_registries() -> None:
    with_registry = synth()
    without = {k: v for k, v in with_registry.items() if k != Path("src/lingxingapi/api.py")}
    for previous, current in ((without, with_registry), (with_registry, without)):
        with pytest.raises(ValueError):
            list(rules.incremental_issues(previous, current, {}, banned_names=BANNED))


def test_directory_and_git_baselines_report_the_same_banned_names(tmp_path: Path) -> None:
    before = synth(schema="class Row(Base):\n    remark: str = ''\n    name: str = ''\n")
    after = synth(
        schema="class Row(Base):\n    remark: str = ''\n    name: str = ''\n    sku: str = ''\n",
        api="async def Q(self, remark): ...\n",
    )
    repo = tmp_path / "repo"
    for path, source in before.items():
        put(repo / path, source)
    for gate in rules_cli.GATES:
        put(repo / gate, "x = 1\n")
    shutil.copytree(repo, tmp_path / "before")
    git(repo, "init", "-q")
    git(repo, "add", "-f", ".")
    git(repo, "commit", "-qm", "before")
    for path, source in after.items():
        put(repo / path, source)
    banned = conventions.BannedNames(frozenset(FROZEN_EXACT), FROZEN_SUFFIX)
    by_directory: list[str] = []
    by_git: list[str] = []
    rules_cli.compare_sources(repo, tmp_path / "before", None, False, False, by_directory, banned_names=banned)
    rules_cli.compare_sources(repo, None, "HEAD", False, False, by_git, banned_names=banned)
    assert by_directory == by_git
    assert sorted(i.split(" ")[1] for i in by_git) == ["DemoAPI.Q.remark", "Row.sku"]
    # 初始导入基线（空树）没有比较对象，不做增量拦截。
    initial: list[str] = []
    assert rules_cli.compare_sources(
        repo, None, rules_cli.EMPTY_TREE, False, False, initial, banned_names=banned
    ) == ([], "empty_tree_initial_import")
    assert initial == []
    # 未提供停用名时不做该检查。
    quiet: list[str] = []
    rules_cli.compare_sources(repo, None, "HEAD", False, False, quiet)
    assert quiet == []


def baseline_pair(tmp_path: Path, before: dict[Path, str]) -> tuple[Path, Path]:
    """同一原树：一份目录基线，一份已提交的 Git 仓库。"""
    repo = tmp_path / "repo"
    for path, source in before.items():
        put(repo / path, source)
    for gate in rules_cli.GATES:
        put(repo / gate, "x = 1\n")
    shutil.copytree(repo, tmp_path / "before")
    git(repo, "init", "-q")
    git(repo, "add", "-f", ".")
    git(repo, "commit", "-qm", "before")
    return repo, tmp_path / "before"


def both_baselines(repo: Path, directory: Path) -> tuple[list[str], list[str]]:
    banned = conventions.BannedNames(frozenset(FROZEN_EXACT), FROZEN_SUFFIX)
    by_directory: list[str] = []
    by_git: list[str] = []
    rules_cli.compare_sources(repo, directory, None, False, False, by_directory, banned_names=banned)
    rules_cli.compare_sources(repo, None, "HEAD", False, False, by_git, banned_names=banned)
    return [i for i in by_directory if "BANNED_NAME" in i], [i for i in by_git if "BANNED_NAME" in i]


def test_pure_move_keeps_stock_in_both_baseline_entrances(tmp_path: Path) -> None:
    repo, directory = baseline_pair(tmp_path, synth(schema="class Row(Base):\n    remark: str = ''\n"))
    git(repo, "mv", "src/lingxingapi/demo/schema.py", "src/lingxingapi/demo/rows.py")
    assert git_renames(repo) == ["R100"]
    assert both_baselines(repo, directory) == ([], [])


def git_renames(repo: Path) -> list[str]:
    output = subprocess.check_output(["git", "diff", "--cached", "--name-status", "-M", "HEAD"], cwd=repo, text=True)
    return [line.split("\t")[0] for line in output.splitlines()]


@pytest.mark.parametrize("change", ["type", "default", "rename"])
def test_move_with_substantive_change_is_blocked_in_both_baseline_entrances(tmp_path: Path, change: str) -> None:
    repo, directory = baseline_pair(tmp_path, synth(schema="class Row(Base):\n    remark: str = ''\n    name: str = ''\n"))
    git(repo, "mv", "src/lingxingapi/demo/schema.py", "src/lingxingapi/demo/rows.py")
    moved = repo / "src/lingxingapi/demo/rows.py"
    text = moved.read_text(encoding="utf-8")
    edits = {
        "type": text.replace("remark: str = ''", "remark: int = 0"),
        "default": text.replace("remark: str = ''", "remark: str"),
        "rename": text.replace("remark: str = ''", "item_remark: str = ''"),
    }
    moved.write_text(edits[change], encoding="utf-8")
    git(repo, "add", "-A")
    by_directory, by_git = both_baselines(repo, directory)
    assert by_directory == by_git and len(by_git) == 1 and "remark" in by_git[0]


def test_copy_and_ambiguous_duplicates_are_not_exempted_in_either_entrance(tmp_path: Path) -> None:
    repo, directory = baseline_pair(tmp_path, synth(schema="class Row(Base):\n    remark: str = ''\n"))
    shutil.copyfile(repo / "src/lingxingapi/demo/schema.py", repo / "src/lingxingapi/demo/copy.py")
    git(repo, "add", "-A")
    by_directory, by_git = both_baselines(repo, directory)
    assert by_directory == by_git and len(by_git) == 1
    git(repo, "mv", "src/lingxingapi/demo/schema.py", "src/lingxingapi/demo/rows.py")
    by_directory, by_git = both_baselines(repo, directory)
    assert by_directory == by_git and len(by_git) == 2


@pytest.mark.parametrize("mode", [{}, {"docs_only": True}, {"example_gaps_only": True}])
def test_project_scan_reports_new_banned_names_in_every_baseline_mode(tmp_path: Path, mode: dict[str, bool]) -> None:
    root = tmp_path / "repo"
    governance(root)
    synthetic_sdk(root)
    put(root / "src/lingxingapi/basic/api.py", "from __future__ import annotations\nclass BasicAPI:\n    async def States(self, sid): ...\n")
    shutil.copytree(root, tmp_path / "before")
    put(root / "src/lingxingapi/basic/api.py", "from __future__ import annotations\nclass BasicAPI:\n    async def States(self, sid, remark=None): ...\n")
    result = rules_cli.scan_project(root, baseline=tmp_path / "before", **mode)
    assert any("BANNED_NAME" in issue and "BasicAPI.States.remark" in issue for issue in result["issues"]), result["issues"]
    unchanged = rules_cli.scan_project(root, baseline=root)
    assert not any("BANNED_NAME" in issue for issue in unchanged["issues"])


def test_non_sales_cleanup_snapshot_includes_unregistered_names() -> None:
    """仅核对本次非 sales 存量清理范围。运行时门禁按登记关系检查所有板块。"""
    modules = rules_cli._load_api_modules(ROOT)
    sources = {p.relative_to(ROOT): p.read_text() for p in rules.validator_sources(ROOT)}
    names = rules.public_names(rules.SourceIndex(sources), modules)
    non_sales = (item for item in names.values() if item.owner.split(".")[1] != "sales")
    assert list(rules.banned_name_issues(non_sales, real_manual().banned)) == []


def test_registered_names_are_checked_in_the_scanned_tree_and_cli(tmp_path: Path) -> None:
    root = baseline_repo(tmp_path)
    for endpoint in ("basic.States", "fba.PlacementOptions"):
        put(root / f"tests/fixtures/{endpoint}.json", json.dumps({"endpoint": endpoint, "response": {}}))

    def replace(relative: str, anchor: str, replacement: str) -> None:
        path = root / "src/lingxingapi" / relative
        source = path.read_text()
        assert source.count(anchor) == 1
        path.write_text(source.replace(anchor, replacement))

    replace("basic/api.py", "def States(self, country_code: str)", "def States(self, skus: str)")
    replace("basic/schema.py", "class State(BaseModel):", "class State(BaseModel):\n    remark: str")
    replace("basic/param.py", "class CountryCode(Parameter):", "class CountryCode(Parameter):\n    edit_time_cnt: str")
    replace("fba/schema.py", "class BaseItem(BaseModel):", "class BaseItem(BaseModel):\n    event_time_local: str")
    replace("ads/schema.py", "class DspReport(BaseModel):", "class DspReport(BaseModel):\n    remark: str")
    git(root, "add", "-f", ".")
    git(root, "commit", "-qm", "stock names")

    def check(issues: list[str]) -> None:
        hits = [issue for issue in issues if " BANNED_NAME " in issue]
        for declaration in ("BasicAPI.States.skus", "State.remark", "CountryCode.edit_time_cnt", "BaseItem.event_time_local"):
            assert sum(f": {declaration} BANNED_NAME " in hit for hit in hits) == 1, hits
        assert not any("DspReport." in hit or "/sales/" in hit for hit in hits)

    for ref in (None, "HEAD"):
        check(rules_cli.scan_project(root, baseline_ref=ref)["issues"])
        args = ["--baseline-ref", ref] if ref else []
        result = subprocess.run(
            [sys.executable, "-B", "scripts/check_project_rules.py", "--json", *args],
            cwd=root, capture_output=True, text=True, check=False,
        )
        assert result.returncode == 1, result.stderr
        check(json.loads(result.stdout)["issues"])

    for module, model in (("basic", "State"), ("ads", "DspReport")):
        anchor = f"class {model}(BaseModel):\n    remark: str"
        replace(f"{module}/schema.py", anchor, anchor.replace("remark: str", "remark: int\n    skus: str"))
    issues = rules_cli.scan_project(root, baseline_ref="HEAD")["issues"]
    for model in ("State", "DspReport"):
        for name in ("remark", "skus"):
            hits = [issue for issue in issues if f": {model}.{name} BANNED_NAME " in issue]
            assert len(hits) == 1
            assert ("实质变更" in hits[0]) == (name == "remark")


def test_registered_owners_match_runtime_on_current_tree() -> None:
    modules = rules_cli._load_api_modules(ROOT)
    methods, models, _ = rules_cli.registered_scope(ROOT)
    registered = {f"{method.__module__.split('.')[-2]}.{method.__name__}" for method in methods}
    sources = {p.relative_to(ROOT): p.read_text() for p in rules.validator_sources(ROOT)}
    owners = rules.registered_owners(rules.SourceIndex(sources), modules, registered)
    assert owners == {f"{obj.__module__}.{obj.__qualname__}" for obj in (*methods, *models)}


def test_registered_owners_follow_aliases_forward_refs_and_parameter_imports() -> None:
    sources = synth(
        api=(
            "async def Query(self) -> Result:\n"
            "    BaseAPI._validate_params(QueryParams, args, url)\n"
            "    BaseAPI._validate_params(PageOffsetAndLength, args, url)\n"
        ),
        schema=(
            "from typing import Union\n"
            "class Row(Base): pass\n"
            "class Other(Base): pass\n"
            "class Unused(Base): pass\n"
            "type Result = Union[list['Row'], dict[str, Other | None]]\n"
        ),
        param="class QueryParams(Base): pass\nclass PageItem(Base): pass\n",
    )
    api = Path("src/lingxingapi/demo/api.py")
    sources[api] = (
        "from .schema import Result\n"
        "from .param import QueryParams\n"
        "from lingxingapi.base.param import PageOffsetAndLength\n"
        + sources[api]
    )
    sources[Path("src/lingxingapi/base/param.py")] = (
        "from pydantic import BaseModel\n"
        "from lingxingapi.demo.param import PageItem\n"
        "class PageOffsetAndLength(BaseModel):\n    data: list['PageItem']\n"
    )
    owners = rules.registered_owners(rules.SourceIndex(sources), {"demo": "DemoAPI"}, {"demo.Query"})
    assert owners == {
        "lingxingapi.demo.api.DemoAPI.Query",
        "lingxingapi.demo.schema.Row",
        "lingxingapi.demo.schema.Other",
        "lingxingapi.demo.param.QueryParams",
        "lingxingapi.demo.param.PageItem",
    }


@pytest.mark.parametrize("kind", ["param", "schema"])
def test_cross_tree_registration_follows_added_and_removed_references(tmp_path: Path, kind: str) -> None:
    from lingxingapi.basic import param, schema

    root = baseline_repo(tmp_path)
    put(root / "tests/fixtures/states.json", json.dumps({"endpoint": "basic.States", "response": {}}))
    basic = root / "src/lingxingapi/basic"
    if kind == "param":
        model = "StateQuery"
        source = basic / "param.py"
        source.write_text(source.read_text() + '''
class StateQuery(CountryCode):
    remark: str = Field(
        description="备注",
        examples=["a"],
        # - - - - - - - - - -
        default="",
    )
''')
        link = basic / "api.py"
        before, after = "param.CountryCode, args, url", "param.StateQuery, args, url"
    else:
        model = "Province"
        source = link = basic / "schema.py"
        anchor = "class States(ResponseV1):"
        source.write_text(source.read_text().replace(anchor, '''class Province(State):
    remark: str = Field(
        description="备注",
        examples=["a"],
    )


''' + anchor))
        before, after = "data: list[State]", "data: list[Province]"

    original = link.read_text()
    assert original.count(before) == 1
    owner = f"lingxingapi.basic.{kind}.{model}"
    for connected in (True, False):
        link.write_text(original.replace(before, after) if connected else original)
        scanned = rules_cli.scan_project(root)
        result = subprocess.run(
            [sys.executable, "-B", "scripts/check_project_rules.py", "--json"],
            cwd=root, capture_output=True, text=True, check=False,
        )
        assert result.returncode == int(connected), result.stderr
        cli = json.loads(result.stdout)
        assert scanned["models"] == cli["models"]
        assert (owner in scanned["models"]) == connected
        hits = [issue for issue in scanned["issues"] if " BANNED_NAME " in issue]
        assert hits == [issue for issue in cli["issues"] if " BANNED_NAME " in issue]
        assert len(hits) == int(connected)
        if connected:
            assert hits[0].startswith(f"src/lingxingapi/basic/{kind}.py:")
            assert f": {model}.remark BANNED_NAME " in hits[0]
        assert not hasattr(param, "StateQuery") and not hasattr(schema, "Province")
