"""Source and documentation assertions with no fixture or maintainer dependencies."""

from __future__ import annotations

import ast
import io
import re
import textwrap
import tokenize
from pathlib import Path
import inspect
import json

DEFAULT_FIELDS = {
    ("src/lingxingapi/ads/schema.py", "SdCampaign", "bidding"): (
        "StrOrNone2Blank", "SD 广告活动的竞价配置（JSON 字符串）", ""
    )
}

SEPARATOR = "# - - - - - - - - - -"
PYDANTIC_VALIDATORS = {"field_validator", "model_validator", "validator", "root_validator"}
INTERNAL_WORDING = re.compile(
    r"本次实测|当前样本|采集次数|验收通过|已采集[0-9一二三四五六七八九十]+次"
)


def validator_cls_issues(source: str | ast.Module) -> list[str]:
    """只读识别 Pydantic 装饰器及导入别名，拒绝首 cls 的类型注解。"""
    issues = []

    def qualified(node: ast.expr, names: dict[str, str]) -> str:
        if isinstance(node, ast.Name):
            return names.get(node.id, "")
        if isinstance(node, ast.Attribute):
            parent = qualified(node.value, names)
            return parent + "." + node.attr if parent else ""
        return ""

    def visit(node: ast.AST, names: dict[str, str]) -> None:
        if isinstance(node, ast.ImportFrom) and node.module:
            for alias in node.names:
                names[alias.asname or alias.name] = node.module + "." + alias.name
        elif isinstance(node, ast.Import):
            for alias in node.names:
                names[alias.asname or alias.name.split(".")[0]] = (
                    alias.name if alias.asname else alias.name.split(".")[0]
                )
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            decorators = [
                qualified(d.func if isinstance(d, ast.Call) else d, names)
                for d in node.decorator_list
            ]
            first = (node.args.posonlyargs + node.args.args)[:1]
            if (
                any(d.startswith("pydantic.") and d.rsplit(".", 1)[-1] in PYDANTIC_VALIDATORS for d in decorators)
                and first and first[0].arg == "cls" and first[0].annotation is not None
            ):
                issues.append(f"{first[0].lineno}: VALIDATOR_CLS {node.name} 首个 cls 参数不加类型注解")
            names = names.copy()
            for arg in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs):
                names.pop(arg.arg, None)
        elif isinstance(node, ast.ClassDef):
            names = names.copy()
        for child in ast.iter_child_nodes(node):
            visit(child, names)

    visit(ast.parse(source) if isinstance(source, str) else source, {})
    return issues


def validator_sources(root: Path) -> list[Path]:
    return sorted((root / "src/lingxingapi").rglob("*.py"))


def sdk_source_issues(source: str) -> list[str]:
    tree = ast.parse(source)
    issues = validator_cls_issues(tree)
    if not any(
        isinstance(node, ast.ImportFrom) and node.module == "__future__"
        and not node.level and any(alias.name == "annotations" for alias in node.names)
        for node in tree.body
    ):
        issues.append("ANNOTATION 缺少 from __future__ import annotations")
    for line, switch, _ in _fmt_controls(source):
        issues.append(f"{line}: FMT_CONTROL 禁止 fmt: {switch}")
    return issues


def example_gap_issues(before: str, after: str) -> list[str]:
    """显式空缺回补任务的前后示例比较；不判断历史来源或真实覆盖。"""
    def methods(source: str) -> dict[tuple[str, ...], str]:
        found = {}

        def visit(node: ast.AST, scope: tuple[str, ...]) -> None:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                scope += (node.name,)
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    found[scope] = ast.get_docstring(node) or ""
            for child in ast.iter_child_nodes(node):
                visit(child, scope)

        visit(ast.parse(source), ())
        return found

    def changed(old, new, path: str) -> list[str]:
        if old is None or type(old) is str and old == "" or type(old) is list and not old:
            return []
        if type(old) is not type(new):
            return [path]
        if isinstance(old, dict):
            return [p for key, value in old.items() for p in (
                changed(value, new[key], f"{path}.{key}") if key in new else [f"{path}.{key}"]
            )]
        if isinstance(old, list):
            old_items = [value for value in old if value is not Ellipsis]
            new_items = [value for value in new if value is not Ellipsis]
            if not old_items or len(new_items) != 1:
                return [path]
            return changed(old_items[0], new_items[0], f"{path}[0]")
        return [] if old == new else [path]

    previous, current = methods(before), methods(after)
    issues = []
    for name in previous.keys() | current.keys():
        old, new = previous.get(name, ""), current.get(name, "")
        if old == new:
            continue
        label = ".".join(name)
        try:
            old_parts, new_parts = old.split(".. code-block:: python"), new.split(".. code-block:: python")
            if len(old_parts) != 3 or len(new_parts) != 3 or old_parts[:2] != new_parts[:2]:
                raise ValueError
            old_value = ast.literal_eval(textwrap.dedent(old_parts[2]).strip())
            new_value = ast.literal_eval(textwrap.dedent(new_parts[2]).strip())
        except (ValueError, TypeError, SyntaxError):
            issues.append(f"EXAMPLE_GAP {label} 无法比较两块式示例，或调用/说明有变化")
            continue
        issues.extend(f"EXAMPLE_GAP {label} 已有非空内容或键被覆盖: {path}" for path in changed(old_value, new_value, "$"))
    return issues


def _wording(text: str, line: int) -> list[str]:
    return (
        [f"{line}: PUBLIC_WORDING 公开文案含内部过程措辞"]
        if INTERNAL_WORDING.search(text)
        else []
    )


def _fmt_controls(source: str) -> list[tuple[int, str, int]]:
    controls = []
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.COMMENT:
            match = re.match(r"#\s*fmt:\s*(off|on)\b", token.string)
            if match:
                controls.append((token.start[0], match.group(1), token.start[1]))
    return controls


def model_source_issues(
    source: str,
    names: set[str] | None = None,
    *,
    source_path: str | None = None,
    default_fields: dict[tuple[str, str, str], tuple[str, str, str]] | None = None,
) -> list[str]:
    """核对选中模型的 Field 元数据、参数区、换行和 formatter 注释。"""
    tree = ast.parse(source)
    lines = source.splitlines()
    controls = _fmt_controls(source)
    class_vars = {"ClassVar"}
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module in {
            "typing",
            "typing_extensions",
        }:
            class_vars.update(
                alias.asname or alias.name
                for alias in node.names
                if alias.name == "ClassVar"
            )
    issues = []
    for index, cls in enumerate(tree.body):
        if (
            not isinstance(cls, ast.ClassDef)
            or names is not None
            and cls.name not in names
        ):
            continue
        end = (
            tree.body[index + 1].lineno
            if index + 1 < len(tree.body)
            else len(lines) + 1
        )
        previous = [text for line, text, _ in controls if line < cls.lineno]
        if (
            previous
            and previous[-1] == "off"
            or any(
                cls.lineno <= line <= cls.end_lineno
                or cls.end_lineno < line < end
                and column > cls.col_offset
                for line, _, column in controls
            )
        ):
            issues.append(
                f"{cls.lineno}: FMT_CONTROL {cls.name} 完成区域含 fmt 开关或受 fmt: off 影响"
            )
        issues.extend(_wording(ast.get_docstring(cls) or "", cls.lineno))
        for field in cls.body:
            if not isinstance(field, ast.AnnAssign):
                continue
            annotation = (
                field.annotation.value
                if isinstance(field.annotation, ast.Subscript)
                else field.annotation
            )
            if (
                isinstance(field.target, ast.Name)
                and field.target.id.startswith("_")
                or isinstance(annotation, ast.Name)
                and annotation.id in class_vars
                or isinstance(annotation, ast.Attribute)
                and annotation.attr == "ClassVar"
            ):
                continue
            call = field.value
            if not isinstance(call, ast.Call) or ast.unparse(call.func) != "Field":
                issues.append(
                    f"{field.lineno}: FIELD_METADATA {cls.name} 字段缺少 Field 文档"
                )
                continue
            keywords = call.keywords
            if any(
                kw.arg in {"sdk_doc", "unit", "source_declaration", "ordinal"}
                for kw in keywords
            ):
                issues.append(
                    f"{field.lineno}: FIELD_REDUNDANT_METADATA 不增加冗余文档元数据"
                )
            key = (source_path, cls.name, field.target.id) if isinstance(field.target, ast.Name) else None
            if default_fields and key in default_fields:
                field_type, text, expected_default = default_fields[key]
                label = f"{cls.name}.{field.target.id}"
                if [kw.arg for kw in keywords] != ["description", "default"]:
                    issues.append(f"{field.lineno}: FIELD_METADATA {label} 按已批准配置不设 examples")
                    continue
                description, default = keywords
                if (
                    ast.unparse(field.annotation) != field_type
                    or not isinstance(description.value, ast.Constant)
                    or description.value.value != text
                    or not isinstance(default.value, ast.Constant)
                    or default.value.value != expected_default
                    or call.lineno == description.lineno
                    or description.lineno == default.lineno
                    or any(kw.col_offset != field.col_offset + 4 for kw in keywords)
                    or SEPARATOR not in (line.strip() for line in lines[description.value.end_lineno : default.lineno - 1])
                ):
                    issues.append(f"{field.lineno}: FIELD_METADATA {label} 不符合已批准的无示例字段配置")
                continue
            if [kw.arg for kw in keywords[:2]] != ["description", "examples"]:
                issues.append(
                    f"{field.lineno}: FIELD_ORDER {cls.name} 文档参数须依次为 description、examples"
                )
                continue
            description, examples = keywords[:2]
            try:
                text = ast.literal_eval(description.value)
                values = ast.literal_eval(examples.value)
            except (ValueError, TypeError, SyntaxError):
                issues.append(
                    f"{field.lineno}: FIELD_EXAMPLES 文档元数据不是静态字面量"
                )
                continue
            if not isinstance(text, str) or not text or "\n" in text or "\\n" in text:
                issues.append(
                    f"{field.lineno}: FIELD_DESCRIPTION description 须为单行连续说明"
                )
            else:
                issues.extend(_wording(text, field.lineno))
            try:
                assert type(values) is list and len(values) == 1
                json.dumps(values, allow_nan=False)
            except (AssertionError, TypeError, ValueError):
                issues.append(
                    f"{field.lineno}: FIELD_EXAMPLES 每字段须有一个可序列化典型值"
                )
            for node in ast.walk(examples.value):
                if isinstance(node, ast.List) and len(node.elts) > 1:
                    issues.append(
                        f"{node.lineno}: FIELD_EXAMPLES 每层非空列表只保留一个完整代表元素"
                    )
            if (
                call.lineno == description.lineno
                or len({kw.lineno for kw in keywords}) != len(keywords)
                or any(kw.col_offset != field.col_offset + 4 for kw in keywords)
            ):
                issues.append(f"{field.lineno}: FIELD_LAYOUT Field 参数须逐行缩进")
            if len(keywords) > 2:
                boundary = [
                    line.strip()
                    for line in lines[
                        examples.value.end_lineno : keywords[2].lineno - 1
                    ]
                ]
                if SEPARATOR not in boundary:
                    issues.append(
                        f"{keywords[2].lineno}: FIELD_SEPARATOR 文档参数与配置参数之间缺少标准分界线"
                    )
            elif SEPARATOR in (
                line.strip()
                for line in lines[examples.value.end_lineno : call.end_lineno - 1]
            ):
                issues.append(
                    f"{field.lineno}: FIELD_SEPARATOR 无配置参数时不保留分界线"
                )
    return issues


def docstring_issues(
    doc: str,
    has_parameters: bool = True,
    *,
    parameters: tuple[str, ...] | None = None,
    return_model: str | None = None,
) -> list[str]:
    """核对方法版式及输出示例；不推断业务命名、语义或短列表长度阈值。"""
    doc = inspect.cleandoc(doc)
    issues = _wording(doc, 1)
    sections = [
        "## Docs",
        *(["Args:"] if has_parameters else []),
        "Returns:",
        "Examples:",
    ]
    positions = [doc.find(section) for section in sections]
    if -1 in positions or positions != sorted(positions):
        issues.append("1: DOC_SECTIONS 缺少或错排 Docs/Args/Returns/Examples")
    if not re.search(
        r"领星接口文档:\s*[^\n]+\[[^\]]+\]\(https://apidoc\.lingxing\.com/[^)]+\)", doc
    ):
        issues.append("1: DOC_LINK 须使用实际板块、接口名称及领星官方文档链接")
    returns = re.search(r"^Returns:\n\s+(\w+\.schema\.\w+):\s*\S", doc, re.M)
    if not returns:
        issues.append("1: DOC_RETURNS 须使用模块.schema.模型及简短说明")
    elif return_model is not None and returns.group(1) != return_model:
        issues.append("1: DOC_RETURNS 模型名与实际返回注解不符")
    if parameters is not None:
        args = re.search(r"^Args:\n(.*?)(?=^\S|\Z)", doc, re.M | re.S)
        names = (
            re.findall(r"^    \*{0,2}(\w+)\s*\([^\n]+\):", args.group(1), re.M)
            if args
            else []
        )
        if len(names) != len(parameters) or set(names) != set(parameters):
            issues.append("1: DOC_PARAMETERS 参数名与实际签名不符")
    lines = doc.splitlines()
    directives = [
        i for i, line in enumerate(lines) if line.strip() == ".. code-block:: python"
    ]
    if len(directives) != 2:
        return [*issues, "1: DOC_BLOCKS 须有调用与输出两个 Python code-block"]
    for index, start in enumerate(directives):
        end = directives[index + 1] if index + 1 < len(directives) else len(lines)
        indent = len(lines[start]) - len(lines[start].lstrip())
        code = lines[start + 1 : end]
        if (
            not code
            or code[0].strip()
            or any(
                len(line) - len(line.lstrip()) <= indent
                for line in code
                if line.strip()
            )
        ):
            issues.append(
                f"{start + 1}: DOC_BLOCK_INDENT 指令后须空行，代码须加一级缩进"
            )
    try:
        output = textwrap.dedent("\n".join(lines[directives[1] + 1 :])).strip()
        nodes = ast.parse(output)
        assert (
            len(nodes.body) == 1
            and isinstance(nodes.body[0], ast.Expr)
            and isinstance(nodes.body[0].value, ast.Dict)
        )
        ast.literal_eval(nodes.body[0].value)
    except (SyntaxError, ValueError, TypeError, AssertionError):
        return [*issues, "1: DOC_OUTPUT 输出须为完整可解析字典"]
    output_lines = output.splitlines()
    for node in ast.walk(nodes):
        if isinstance(node, ast.List):
            markers = [
                item
                for item in node.elts
                if isinstance(item, ast.Constant) and item.value is Ellipsis
            ]
            concrete = [item for item in node.elts if item not in markers]
            if (
                len(concrete) > 1
                or markers
                and (
                    len(markers) != 1
                    or len(concrete) != 1
                    or node.elts[-1] not in markers
                )
            ):
                issues.append(
                    f"{node.lineno}: DOC_LIST 每列表至多一个完整代表项，空列表保持为空"
                )
            if (
                concrete
                and isinstance(concrete[0], ast.Dict)
                and node.lineno == concrete[0].lineno
            ):
                issues.append(f"{node.lineno}: DOC_FIELD_LAYOUT 对象列表须展开换行")
        if isinstance(node, ast.Dict) and node.keys:
            if node.lineno == node.keys[0].lineno or len(
                {key.lineno for key in node.keys}
            ) != len(node.keys):
                issues.append(f"{node.lineno}: DOC_FIELD_LAYOUT 字典字段须逐行展示")
            for key in node.keys:
                if key.lineno < 2 or not output_lines[
                    key.lineno - 2
                ].lstrip().startswith("# "):
                    issues.append(
                        f"{key.lineno}: DOC_FIELD_COMMENT 字段说明须独占字段上一行"
                    )
    return issues
