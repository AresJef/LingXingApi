"""Source and documentation assertions with no fixture or maintainer dependencies."""

from __future__ import annotations

import ast
from datetime import datetime, time
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
import io
import re
import textwrap
import tokenize
from pathlib import Path
import inspect
import json

from .conventions import REGISTRY, BannedNames, parse_api_modules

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


def sdk_source_issues(source: str, path: Path = Path("src/lingxingapi/schema.py"), index: SourceIndex | None = None) -> list[str]:
    index = index or SourceIndex({path: source})
    tree = index.trees.get(path) or ast.parse(source)
    issues = validator_cls_issues(tree)
    if path in index.trees:
        issues.extend(_type_issues(index, path))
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
        if any(INTERNAL_WORDING.search(row) for row in _prose(text))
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


BARE_CONTAINERS = {
    "list",
    "dict",
    "set",
    "tuple",
    "ListOrNone2Empty",
    "CommaSeparatedList",
}
SCALARS = {
    "int",
    "float",
    "str",
    "bool",
    "StrOrNone2Blank",
    "IntOrNone2Zero",
    "FloatOrNone2Zero",
}
# Pydantic 的公开 Annotated 标量别名，按完整导入路径识别，避免误判同名业务类。
_PYDANTIC_SCALARS = {
    f"{module}.{name}": base
    for module in ("pydantic", "pydantic.types")
    for base, names in {
        "int": (
            "PositiveInt",
            "NegativeInt",
            "NonPositiveInt",
            "NonNegativeInt",
            "StrictInt",
        ),
        "float": (
            "PositiveFloat",
            "NegativeFloat",
            "NonPositiveFloat",
            "NonNegativeFloat",
            "StrictFloat",
            "FiniteFloat",
        ),
        "str": ("StrictStr",),
        "bool": ("StrictBool",),
    }.items()
    for name in names
}


def _name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return _name(node.value) + "." + node.attr
    if isinstance(node, ast.Subscript):
        return _name(node.value)
    return ""


def _forward(node: ast.expr) -> ast.expr:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        try:
            return ast.parse(node.value, mode="eval").body
        except SyntaxError:
            pass
    return node


def _arguments(node: ast.Subscript) -> list[ast.expr]:
    return node.slice.elts if isinstance(node.slice, ast.Tuple) else [node.slice]


def _module_name(path: Path) -> str:
    module = path.parent if path.name == "__init__.py" else path.with_suffix("")
    return ".".join(module.parts[1:])


class SourceIndex:
    """解析本树导入、类型别名和继承关系，不导入被检模块。"""

    def __init__(self, sources: dict[Path, str]) -> None:
        self.trees = {}
        self.paths = {}
        self.imports = {}
        self.classes = {}
        self.aliases = {}
        self.orders = {}
        for path, source in sources.items():
            if path.parts[:2] != ("src", "lingxingapi") or path.suffix != ".py":
                continue
            module = _module_name(path)
            self.paths[module] = path
            tree = self.trees[path] = ast.parse(source)
            names = self.imports[module] = {}
            for node in tree.body:
                if isinstance(node, ast.ImportFrom):
                    prefix = node.module or ""
                    if node.level:
                        prefix = ".".join(
                            list(path.parts[1 : -node.level])
                            + ([prefix] if prefix else [])
                        )
                    for item in node.names:
                        names[item.asname or item.name] = prefix + "." + item.name
                elif isinstance(node, ast.Import):
                    for item in node.names:
                        root = item.name.partition(".")[0]
                        names[item.asname or root] = item.name if item.asname else root
                elif isinstance(node, ast.ClassDef):
                    self.classes[module + "." + node.name] = node
                elif isinstance(node, (ast.TypeAlias, ast.AnnAssign, ast.Assign)):
                    if isinstance(node, ast.Assign):
                        target = node.targets[0]
                    else:
                        target = (
                            node.name
                            if isinstance(node, ast.TypeAlias)
                            else node.target
                        )
                    if isinstance(target, ast.Name) and node.value is not None:
                        self.aliases[module + "." + target.id] = node.value

    def resolve(self, module: str, node: ast.AST) -> str:
        name = _name(node)
        first, _, tail = name.partition(".")
        prefix = self.imports[module].get(first, module + "." + first)
        key = prefix + ("." + tail if tail else "")
        seen = set()
        while key not in self.classes and key not in self.aliases:
            owner = key.rpartition(".")[0]
            # 模块别名后还可有属性，先定位最长的仓内模块前缀。
            while owner and owner not in self.imports:
                owner = owner.rpartition(".")[0]
            if not owner:
                break
            attr, dot, tail = key[len(owner) + 1 :].partition(".")
            target = self.imports[owner].get(attr)
            if target is None or (owner, attr) in seen:
                break
            seen.add((owner, attr))
            key = target + dot + tail
        return key

    def order(self, key: str) -> list[str]:
        """按 Python 的 C3 顺序找到实际继承的首个同名字段。"""
        if key in self.orders:
            return self.orders[key]
        if key not in self.classes:
            return [key]
        module = key.rpartition(".")[0]
        parents = [self.resolve(module, base) for base in self.classes[key].bases]
        queues = [self.order(parent)[:] for parent in parents] + [parents]
        result = [key]
        while any(queues):
            head = next(
                q[0]
                for q in queues
                if q and all(q[0] not in other[1:] for other in queues)
            )
            result.append(head)
            for queue in queues:
                if queue and queue[0] == head:
                    queue.pop(0)
        self.orders[key] = result
        return result

    def is_model(self, key: str) -> bool:
        return any(base.endswith(".BaseModel") for base in self.order(key))

    def members(
        self, module: str, node: ast.expr, seen: frozenset[str] = frozenset()
    ) -> set[str]:
        node = _forward(node)
        if isinstance(node, ast.Constant) and node.value is None:
            return {"None"}
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
            return self.members(module, node.left, seen) | self.members(
                module, node.right, seen
            )
        key = self.resolve(module, node)
        name = key.split(".")[-1]
        if isinstance(node, ast.Subscript):
            args = _arguments(node)
            if name == "Annotated":
                return self.members(module, args[0], seen)
            if name == "Optional":
                return {"None"} | self.members(module, args[0], seen)
            if name == "Union":
                return set().union(*(self.members(module, arg, seen) for arg in args))
        elif key in self.aliases and key not in seen:
            return self.members(key.rpartition(".")[0], self.aliases[key], seen | {key})
        if key in self.classes:
            return {key}
        return {_PYDANTIC_SCALARS.get(key, name)}

    def bare(self, module: str, node: ast.expr) -> Iterator[str]:
        node = _forward(node)
        name = self.resolve(module, node).split(".")[-1]
        if isinstance(node, ast.Subscript):
            if name != "Literal":
                args = _arguments(node)
                for arg in args[:1] if name == "Annotated" else args:
                    yield from self.bare(module, arg)
        elif isinstance(node, (ast.Name, ast.Attribute)):
            if name in BARE_CONTAINERS:
                yield name
        elif isinstance(node, (ast.BinOp, ast.List, ast.Tuple, ast.Starred)):
            for child in ast.iter_child_nodes(node):
                yield from self.bare(module, child)

    def field_options(self, module: str, field: ast.AnnAssign) -> dict[str, ast.expr]:
        """先展开别名，按内层、外层、赋值侧的顺序逐属性合并。"""
        options = {}

        def merge(owner: str, item: ast.expr) -> bool:
            if not isinstance(item, ast.Call) or not self.resolve(
                owner, item.func
            ).endswith(".Field"):
                return False
            values = {kw.arg: kw.value for kw in item.keywords if kw.arg}
            if item.args:
                values["default"] = item.args[0]
            default = values.get("default")
            if isinstance(default, ast.Constant) and default.value is Ellipsis:
                del values["default"]
            options.update(values)
            return True

        seen = set()

        def collect(owner: str, annotation: ast.expr) -> None:
            annotation = _forward(annotation)
            key = self.resolve(owner, annotation)
            if isinstance(annotation, ast.Subscript) and key.endswith(".Annotated"):
                inner, *metadata = _arguments(annotation)
                collect(owner, inner)
                for item in metadata:
                    merge(owner, item)
            elif key in self.aliases and key not in seen:
                seen.add(key)
                collect(key.rpartition(".")[0], self.aliases[key])

        collect(module, field.annotation)
        if field.value is not None and not merge(module, field.value):
            options["default"] = field.value
        return options


def _type_issues(index: SourceIndex, path: Path) -> Iterator[str]:
    module = _module_name(path)
    for node in ast.walk(index.trees[path]):
        annotations = []
        if isinstance(node, (ast.arg, ast.AnnAssign)):
            annotations.append(node.annotation)
            if isinstance(node, ast.AnnAssign) and index.resolve(
                module, _forward(node.annotation)
            ).endswith(".TypeAlias"):
                annotations.append(node.value)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            annotations.append(node.returns)
        elif isinstance(node, ast.TypeAlias):
            annotations.append(node.value)
        elif isinstance(node, ast.ClassDef):
            annotations.extend(
                base for base in node.bases if isinstance(base, ast.Subscript)
            )
        elif isinstance(node, ast.type_param):
            if isinstance(node, ast.TypeVar):
                annotations.append(node.bound)
            annotations.append(node.default_value)
        for annotation in annotations:
            if annotation is None:
                continue
            for name in index.bare(module, annotation):
                yield f"{node.lineno}: BARE_CONTAINER {name} 缺少泛型参数"
        if not isinstance(node, ast.ClassDef):
            continue
        if not index.is_model(module + "." + node.name):
            continue
        for field in node.body:
            if not isinstance(field, ast.AnnAssign) or not isinstance(
                field.target, ast.Name
            ):
                continue
            types = index.members(module, field.annotation)
            if "ClassVar" in types or field.target.id.startswith("_"):
                continue
            default = index.field_options(module, field).get("default")
            if (
                isinstance(default, ast.Constant)
                and default.value is None
                and not types & {"None", "Any", "object"}
            ):
                yield f"{field.lineno}: NONE_DEFAULT {field.target.id} 非可选字段默认值为 None"
            if path.name == "schema.py" and "None" in types and types & SCALARS:
                yield f"{field.lineno}: OPTIONAL_SCALAR {field.target.id} 响应标量不可选"


_SECTION_TITLES = {
    "主键与联合索引",
    "店铺、站点、仓库与关联实体",
    "商品标识与描述属性",
    "业务状态、分类与标志",
    "业务日期与时间范围",
    "数量、金额、费用与派生指标",
    "备注、创建更新信息与其他辅助字段",
}
_PROCESS = re.compile(
    r"盲审|双盲|自治\s*L[0-3](?![a-z0-9_])|(?<![a-z0-9_])"
    r"(?:phase\s*\d+|stage\s*\d+|S\d+[a-z]?|wave\s+[a-z]|spec\s+gate|approved-exceptions)"
    r"(?![a-z0-9_])",
    re.I,
)
_PLACEHOLDER = re.compile(
    r"A{4,}|a{4,}|0{4,}|示{2,}|TESTASIN|SDK-DEMO|FXAMPLE|12345|\btest_\w+"
)
_ORIGINAL = re.compile(r"""\[原字段\s*['"]([^'"]+)['"]\]""")


def _prose(text: str) -> Iterator[str]:
    text = re.sub(r"```.*?```|`[^`\n]*`", " ", text, flags=re.S)
    indent = None
    for line in text.splitlines():
        depth = len(line) - len(line.lstrip())
        if indent is not None:
            if not line.strip() or depth > indent:
                continue
            indent = None
        if line.lstrip().startswith(".. code-block::"):
            indent = depth
        else:
            line = re.sub(
                r"https?://[A-Za-z0-9\-._~:/?#\[\]@!$&'*+,;=%]+", " ", line, flags=re.I
            )
            yield re.sub(
                r"(?:Amazon|AWS)\s+S3(?![a-z0-9_])|S3(?=\s*(?:对象|存储|链接|地址|服务|桶|下载|上传|bucket|object))",
                " ",
                line,
                flags=re.I,
            )


def _is_placeholder(value: str) -> bool:
    if not _PLACEHOLDER.search(value):
        return False
    text = value.strip()
    if re.fullmatch(r"[+-]?\d+\.\d+", text):
        return False
    if re.fullmatch(r"[1-9]\d{9}(?:\d{3})?", text):
        return False
    if ":" in text:
        try:
            if re.match(r"\d{4}-\d{2}-\d{2}[T ]", text):
                datetime.fromisoformat(text)
            else:
                time.fromisoformat(text)
        except ValueError:
            return True
        return False
    return True


def _literal_strings(node, path=()):
    if isinstance(node, ast.Dict):
        for key, value in zip(node.keys, node.values, strict=True):
            yield from _literal_strings(value, (*path, ast.dump(key) if key else "**"))
    elif isinstance(node, ast.Constant) and isinstance(node.value, str):
        yield path, node.value
    elif node is not None:
        for position, child in enumerate(ast.iter_child_nodes(node)):
            yield from _literal_strings(child, (*path, position))


def _example_strings(doc: str):
    match = re.search(r"(?m)^\s*Examples?:\s*", doc)
    if not match:
        return
    examples = doc[match.end() :]
    blocks = re.split(r"\.\. code-block::\s*python\b|```(?:python|py)?", examples)
    for position, block in enumerate(blocks):
        try:
            tree = ast.parse(textwrap.dedent(block).strip())
        except SyntaxError:
            for i, value in enumerate(
                re.findall(r"""(?:'[^'\n]*'|"[^"\n]*")""", block)
            ):
                yield (position, i), value[1:-1]
        else:
            yield from _literal_strings(tree, (position,))


def _new_placeholder(old, new):
    prior = dict(old)
    return any(value != prior.get(key) and _is_placeholder(value) for key, value in new)


def _leaves(value, path=()):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from _leaves(item, (*path, key))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _leaves(item, (*path, index))
    elif isinstance(value, str):
        yield path, value


def _declarations(index: SourceIndex, path: Path, source: str):
    module = _module_name(path)
    tree = index.trees[path]
    lines = source.splitlines()
    for owner in tree.body:
        if isinstance(owner, ast.ClassDef):
            body = owner.body
            cls = owner.name
        elif isinstance(owner, (ast.FunctionDef, ast.AsyncFunctionDef)):
            body = [owner]
            cls = ""
        else:
            continue
        for node in body:
            if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                name = node.target.id
                options = index.field_options(module, node)
                properties = {key: ast.dump(value) for key, value in options.items()}
                description = options.get("description")
                properties["text"] = (
                    description.value if isinstance(description, ast.Constant) else ""
                )
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = node.name
                options = {}
                properties = {"doc": ast.get_docstring(node) or ""}
            else:
                continue
            start = min(
                [node.lineno, *(d.lineno for d in getattr(node, "decorator_list", []))]
            )
            comments = []
            for number in range(start - 2, -1, -1):
                line = lines[number]
                if not line.strip().startswith("#"):
                    break
                comments.append(line.strip()[1:].strip())
            if (
                comments
                and comments[-1] in _SECTION_TITLES
                and start - len(comments) >= 2
                and not lines[start - len(comments) - 2].strip()
            ):
                comments.pop()
            properties["comment"] = "\n".join(reversed(comments))
            yield (cls, name), (node.lineno, properties, options)


def _wire_names(options, name):
    alias = options.get("validation_alias")
    if alias is None or (isinstance(alias, ast.Constant) and alias.value is None):
        alias = options.get("alias")
    if isinstance(alias, ast.Call) and _name(alias.func).endswith("AliasChoices"):
        return {arg.value for arg in alias.args if isinstance(arg, ast.Constant)}
    if isinstance(alias, ast.Constant) and isinstance(alias.value, str):
        return {alias.value}
    return {name}


def _flatten_key(index: SourceIndex, cls: str) -> str | None:
    order = index.order(cls)
    if "lingxingapi.base.schema.FlattenDataMixin" not in order:
        return None
    for key in order:
        if key not in index.classes:
            continue
        for node in reversed(index.classes[key].body):
            if isinstance(node, ast.Assign):
                targets = node.targets
            elif isinstance(node, ast.AnnAssign) and node.value is not None:
                targets = [node.target]
            else:
                continue
            if any(isinstance(t, ast.Name) and t.id == "_flatten_key" for t in targets):
                value = node.value
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    return value.value
                return None
    return None


def _duplicate_notes(props, name):
    return set(props.get("comment", "").splitlines()) & {name, props.get("text")} - {""}


def _overrides(index: SourceIndex, module: str, cls: str, name: str) -> bool:
    for key in index.order(module + "." + cls)[1:]:
        if key not in index.classes:
            continue
        for field in index.classes[key].body:
            if isinstance(field, ast.AnnAssign) and _name(field.target) == name:
                return _wire_names(
                    index.field_options(key.rpartition(".")[0], field), name
                ) != {name}
    return False


_DOC_OPTIONS = {"description", "examples", "title", "json_schema_extra"}


@dataclass(frozen=True)
class PublicName:
    """一处公开声明的名称及其生效契约。

    ``kind`` 为 ``param``（注册业务 API 类公开实例方法的形参，``owner`` 形如
    ``lingxingapi.<模块>.api.<类>.<方法>``）或 ``field``（业务 Parameter/Schema 模型的公开实例字段，
    ``owner`` 形如 ``lingxingapi.<模块>.<文件>.<类>``）。``path``、``line`` 指向报告位置。
    ``contract`` 汇总有效注解、默认值与必填性、传参方式等影响接受域的声明，格式、注释与文案不计入。
    """

    kind: str
    owner: str
    name: str
    path: Path
    line: int
    contract: str = ""

    @property
    def key(self) -> tuple[str, str, str]:
        return self.kind, self.owner, self.name


def _effective(index: SourceIndex, module: str, node: ast.expr, seen: tuple[str, ...] = ()) -> str:
    """把注解展开成与排版无关的有效形式：类型别名内联，``Field`` 元数据交给选项比较。"""
    node = _forward(node)
    if isinstance(node, (ast.Name, ast.Attribute)):
        key = index.resolve(module, node)
        if key in index.aliases and key not in seen:
            inner = _effective(index, key.rpartition(".")[0], index.aliases[key], (*seen, key))
            return "{" + inner + "}"
        return key
    if isinstance(node, ast.Subscript):
        return f"{_effective(index, module, node.value, seen)}[{_effective(index, module, node.slice, seen)}]"
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return f"({_effective(index, module, node.left, seen)}|{_effective(index, module, node.right, seen)})"
    if isinstance(node, (ast.Tuple, ast.List)):
        return "(" + ",".join(_effective(index, module, item, seen) for item in node.elts) + ")"
    if isinstance(node, ast.Call):
        function = _effective(index, module, node.func, seen)
        if function.endswith(".Field"):
            return "Field"
        arguments = [_effective(index, module, arg, seen) for arg in node.args]
        arguments += [f"{kw.arg}={_effective(index, module, kw.value, seen)}" for kw in node.keywords]
        return f"{function}({','.join(arguments)})"
    return ast.dump(node)


def _field_contract(index: SourceIndex, owner: str, stmt: ast.AnnAssign) -> str:
    module = owner.rpartition(".")[0]
    options = index.field_options(module, stmt)
    items = sorted((k, ast.dump(v)) for k, v in options.items() if k not in _DOC_OPTIONS)
    return f"{_effective(index, module, stmt.annotation)}|{items}"


def _visible_fields(index: SourceIndex, key: str) -> dict[str, tuple[str, int, str]]:
    """沿 C3 顺序自基类向子类累计公开实例字段，返回 ``名称 -> (声明类, 行号, 生效契约)``。"""
    fields: dict[str, tuple[str, int, str]] = {}
    for owner in reversed(index.order(key)):
        node = index.classes.get(owner)
        if node is None:
            continue
        module = owner.rpartition(".")[0]
        for stmt in node.body:
            if not (isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name)):
                continue
            name = stmt.target.id
            if name.startswith("_") or "ClassVar" in index.members(module, stmt.annotation):
                fields.pop(name, None)
            else:
                fields[name] = (owner, stmt.lineno, _field_contract(index, owner, stmt))
    return fields


def _parameters(
    index: SourceIndex, module: str, method: ast.FunctionDef | ast.AsyncFunctionDef
) -> Iterator[tuple[ast.arg, str]]:
    """公开形参及其传参方式、有效注解和默认值；``self`` 与 ``_*`` 私有形参不计。"""
    arguments = method.args
    positional = [*arguments.posonlyargs, *arguments.args]
    defaults = [None] * (len(positional) - len(arguments.defaults)) + list(arguments.defaults)
    candidates = [
        ("posonly" if i < len(arguments.posonlyargs) else "arg", arg, default)
        for i, (arg, default) in enumerate(zip(positional, defaults, strict=True))
    ][1:]
    candidates += [
        ("kwonly", arg, default)
        for arg, default in zip(arguments.kwonlyargs, arguments.kw_defaults, strict=True)
    ]
    if arguments.vararg:
        candidates.append(("vararg", arguments.vararg, None))
    if arguments.kwarg:
        candidates.append(("kwarg", arguments.kwarg, None))
    for kind, arg, default in candidates:
        if arg.arg.startswith("_"):
            continue
        annotation = _effective(index, module, arg.annotation) if arg.annotation else ""
        value = "" if default is None else ast.dump(default)
        yield arg, f"{kind}|{annotation}|{value}"


def public_names(index: SourceIndex, modules: Mapping[str, str]) -> dict[tuple[str, str, str], PublicName]:
    """统一枚举注册业务板块的公开声明名，供增量与全量停用名检查复用。

    只含：注册 API 类直接定义的公开实例方法（不含 ``_*``、静态方法与类方法）的公开形参
    （不含 ``self``、``_*``、内部嵌套函数与 validator），以及业务板块内 ``BaseModel`` 子类的
    公开实例字段（含继承与覆写，不含 ``_*``、``ClassVar`` 和 wire 别名）。
    """
    names: dict[tuple[str, str, str], PublicName] = {}
    for module, class_name in modules.items():
        key = f"lingxingapi.{module}.api.{class_name}"
        node = index.classes.get(key)
        if node is None:
            continue
        for method in node.body:
            if not isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)) or method.name.startswith("_"):
                continue
            if any(_name(d) in {"staticmethod", "classmethod"} for d in method.decorator_list):
                continue
            owner = f"{key}.{method.name}"
            api_module = key.rpartition(".")[0]
            for arg, contract in _parameters(index, api_module, method):
                item = PublicName("param", owner, arg.arg, index.paths[api_module], arg.lineno, contract)
                names[item.key] = item
    for key, node in index.classes.items():
        module = key.rpartition(".")[0]
        parts = module.split(".")
        if len(parts) < 3 or parts[1] not in modules:
            continue
        if not index.is_model(key):
            continue
        for name, (owner, line, contract) in _visible_fields(index, key).items():
            item = PublicName("field", key, name, index.paths[module], line if owner == key else node.lineno, contract)
            names[item.key] = item
    return names


def banned_name_issues(names: Iterable[PublicName], banned: BannedNames, reason: str = "") -> Iterator[str]:
    """逐项报告命中受控停用名的公开声明；``reason`` 说明增量判定依据。"""
    for item in sorted(names, key=lambda n: (str(n.path), n.line, n.key)):
        rule = banned.match(item.name)
        if rule is None:
            continue
        owner = ".".join(item.owner.split(".")[-(2 if item.kind == "param" else 1) :])
        yield (
            f"{item.path}:{item.line}: {owner}.{item.name} BANNED_NAME "
            f"公开名命中受控停用名（{rule[0]} {rule[1]}）{reason}，须改用手册第 2 章词典名"
        )


def registered_owners(
    index: SourceIndex, modules: Mapping[str, str], registered: Iterable[str]
) -> set[str]:
    """从被检树的登记方法追踪模型，不使用调用进程缓存的 SDK 类型。"""
    owners: set[str] = set()
    visited: set[str] = set()
    business = tuple(f"lingxingapi.{module}." for module in modules)

    def visit(key: str) -> None:
        if key in visited:
            return
        visited.add(key)
        module = key.rpartition(".")[0]
        if key in index.aliases:
            annotation(module, index.aliases[key])
            return
        if key not in index.classes or not index.is_model(key):
            return
        for parent in index.order(key)[1:]:
            visit(parent)
        model = index.classes[key]
        for field in model.body:
            if isinstance(field, ast.AnnAssign):
                annotation(module, field.annotation)
        # 共享父类参与追踪，公开字段由业务子类继承。业务校验器也可直接引用模型。
        if key.startswith(business):
            owners.add(key)
            references(module, model)

    def annotation(module: str, node: ast.expr) -> None:
        node = _forward(node)
        if isinstance(node, ast.Subscript):
            key = index.resolve(module, node.value)
            visit(key)
            name = key.rpartition(".")[2]
            if name != "Literal":
                args = _arguments(node)
                for arg in args[:1] if name == "Annotated" else args:
                    annotation(module, arg)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
            annotation(module, node.left)
            annotation(module, node.right)
        elif isinstance(node, (ast.Name, ast.Attribute)):
            visit(index.resolve(module, node))

    def references(module: str, tree: ast.AST) -> None:
        for node in ast.walk(tree):
            if isinstance(node, (ast.Name, ast.Attribute)) and isinstance(node.ctx, ast.Load):
                visit(index.resolve(module, node))

    for endpoint in registered:
        section, method = endpoint.split(".")
        module = f"lingxingapi.{section}.api"
        api = f"{module}.{modules[section]}"
        owners.add(f"{api}.{method}")
        if api not in index.classes:
            continue
        for node in index.classes[api].body:
            if isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)) and node.name == method:
                if node.returns is not None:
                    annotation(module, node.returns)
                for statement in node.body:
                    references(module, statement)
    return owners


def registered_banned_name_issues(
    index: SourceIndex,
    modules: Mapping[str, str],
    owners: set[str],
    banned: BannedNames,
    previous_issues: Iterable[str],
) -> Iterator[str]:
    """按完整限定名选取已登记声明，保留增量检查对同一位置给出的具体变更原因。"""
    names = public_names(index, modules)
    registered = (item for item in names.values() if item.owner in owners)
    marker = " BANNED_NAME "
    reported = {issue.partition(marker)[0] for issue in previous_issues if marker in issue}
    for issue in banned_name_issues(registered, banned):
        if issue.partition(marker)[0] not in reported:
            yield issue


def _registry(sources: Mapping[Path, str], path: Path) -> dict[str, str]:
    source = sources.get(path)
    if source is None:
        raise ValueError(f"missing {path}")
    return parse_api_modules(source)


def _moved_modules(previous: Mapping[Path, str], current: Mapping[Path, str]) -> dict[Path, Path]:
    """按内容识别 SDK 源文件的纯移动（``新路径 -> 旧路径``）。

    只认删除与新增文件之间内容完全相同且双方各唯一的一对；歧义、复制新增或相似文件不视为移动。
    只看两份快照本身，目录基线与 Git 基线因此得出相同结论。
    """

    def sdk(path: Path) -> bool:
        return path.parts[:2] == ("src", "lingxingapi") and path.suffix == ".py"

    removed: dict[str, list[Path]] = {}
    added: dict[str, list[Path]] = {}
    for path, source in previous.items():
        if sdk(path) and path not in current:
            removed.setdefault(source, []).append(path)
    for path, source in current.items():
        if sdk(path) and path not in previous:
            added.setdefault(source, []).append(path)
    return {
        new[0]: removed[source][0]
        for source, new in added.items()
        if len(new) == 1 and len(removed.get(source, ())) == 1
    }


def _new_banned_names(
    previous: dict[Path, str],
    current: dict[Path, str],
    old_index: SourceIndex,
    index: SourceIndex,
    banned: BannedNames,
) -> Iterator[str]:
    """拦新增、改名、私有转公开、换父类新暴露，以及同名声明的接受域实质变更；基线存量不报。"""
    moved = _moved_modules(previous, current)
    old_names = public_names(old_index, _registry(previous, moved.get(REGISTRY, REGISTRY)))
    renamed = {_module_name(old): _module_name(new) for new, old in moved.items()}
    pattern = (
        re.compile(r"(?<![\w.])(" + "|".join(re.escape(m) for m in sorted(renamed, key=len, reverse=True)) + r")(?!\w)")
        if renamed
        else None
    )

    def translated(text: str) -> str:
        return pattern.sub(lambda m: renamed[m[1]], text) if pattern else text

    existing = {
        (item.kind, translated(item.owner), item.name): translated(item.contract)
        for item in old_names.values()
    }
    names = public_names(index, _registry(current, REGISTRY))
    yield from banned_name_issues(
        (item for key, item in names.items() if key not in existing), banned
    )
    yield from banned_name_issues(
        (item for key, item in names.items() if key in existing and existing[key] != item.contract),
        banned,
        "，同名声明的类型、必填性、默认值或传参方式发生实质变更",
    )


def incremental_issues(
    previous: dict[Path, str],
    current: dict[Path, str],
    renames: dict[Path, Path],
    *,
    banned_names: BannedNames | None = None,
) -> Iterator[str]:
    """按同名声明的被检属性和样本叶子对照，忽略无关的源码变化。"""
    old_index = SourceIndex(previous)
    index = SourceIndex(current)
    if banned_names is not None:
        yield from _new_banned_names(previous, current, old_index, index, banned_names)
    for path, source in sorted(current.items()):
        old_path = renames.get(path, path)
        before = previous.get(old_path)
        if source == before and path not in index.trees:
            continue
        if path.suffix == ".json" and path.parts[:2] == ("tests", "fixtures"):
            prior = dict(_leaves(json.loads(before))) if before is not None else {}
            for key, value in _leaves(json.loads(source)):
                if value != prior.get(key) and _is_placeholder(value):
                    yield f"{path}: PLACEHOLDER {key} 样本含机械占位"
            continue
        if path not in index.trees:
            continue
        module = _module_name(path)
        old = (
            dict(_declarations(old_index, old_path, before))
            if old_path in old_index.trees
            else {}
        )
        declarations = dict(_declarations(index, path, source))
        for (cls, name), (line, props, options) in declarations.items():
            label = f"{path}:{line}: {cls}.{name}"
            old_cls = cls
            previous_field = old.get((cls, name))
            if not previous_field and cls and "doc" not in props:
                # 提取共享父类时，子类原有的同名字段仍由该父类提供。
                for (child, field), record in old.items():
                    if (
                        field == name
                        and (child, field) not in declarations
                        and module + "." + cls in index.order(module + "." + child)[1:]
                    ):
                        old_cls = child
                        previous_field = record
                        break
            _, prior, old_options = previous_field or (None, {}, {})
            changed = {
                key
                for key in props.keys() | prior.keys()
                if props.get(key) != prior.get(key)
            }
            for key in changed & {"text", "doc", "comment"}:
                if any(
                    _PROCESS.search(row) or INTERNAL_WORDING.search(row)
                    for row in _prose(props.get(key) or "")
                ):
                    yield f"{label} INTERNAL_TERM 公开文案含内部术语"
            if "doc" in props:
                if "doc" in changed and _new_placeholder(
                    _example_strings(prior.get("doc", "")),
                    _example_strings(props["doc"]),
                ):
                    yield f"{label} PLACEHOLDER 方法示例含机械占位"
                continue
            if "examples" in changed and "examples" in options:
                if _new_placeholder(
                    _literal_strings(old_options.get("examples")),
                    _literal_strings(options["examples"]),
                ):
                    yield f"{label} PLACEHOLDER 字段示例含机械占位"
            for key in changed & {"alias", "validation_alias"}:
                alias = options.get(key)
                if (
                    isinstance(alias, ast.Constant)
                    and alias.value == name
                    and not _overrides(index, module, cls, name)
                ):
                    yield f"{label} REDUNDANT_ALIAS {key} 与字段名重复"
            if path.name != "schema.py":
                continue
            description = props["text"] or ""
            originals = _ORIGINAL.findall(description)
            if originals:
                names = _wire_names(options, name)
                flatten_key = old_flatten_key = None
                if name == "data" and names == {name}:
                    flatten_key = _flatten_key(index, module + "." + cls)
                    if previous_field:
                        old_flatten_key = _flatten_key(
                            old_index, _module_name(old_path) + "." + old_cls
                        )
                    if flatten_key:
                        names = {f"data.{flatten_key}"}
                if (
                    changed & {"description", "validation_alias", "alias"}
                    or flatten_key != old_flatten_key
                ) and any(wire not in names for wire in originals):
                    yield f"{label} ORIGINAL_FIELD 原字段与输入映射不符"
            if changed & {"comment", "description"} and (
                _duplicate_notes(props, name) - _duplicate_notes(prior, name)
            ):
                yield f"{label} DUPLICATE_COMMENT 注释与字段重复"
