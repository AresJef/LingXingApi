"""SDK 命名与类型规范手册的唯一解析器与校验器。

仅用标准库，不导入 lingxingapi，也不依赖 ``support`` 下的其他模块。公开门禁、
知识库和私有脚本共用它，也可在 ``python -B -I -S`` 下按路径独立加载。

手册 ``.agents/references/sdk-conventions.md`` 的机器可读部分：

* 第 2 章的受控停用名表，经 ``BannedNames`` 按区分大小写的精确名与后缀匹配。
* 附录 A、B、C 的唯一五列表，经 ``Manual`` 按精确 ``module.Method`` 查询条目与已批准忽略路径。

表缺失、表头不符、数据行为空、列数或取值非法、编号或授权重复时一律抛出带行号的
``ConventionsError``，不降级为空特例。
"""

from __future__ import annotations

import ast
import os
import re
import stat
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from pathlib import Path

MANUAL = Path(".agents/references/sdk-conventions.md")
REGISTRY = Path("src/lingxingapi/api.py")
MAX_BYTES = 8 * 1024 * 1024
NONE = "—"
HEADER = ("编号", "适用方法", "忽略建模路径", "边界", "决定及证据")
LEGACY_HEADER = ("边界", "适用决定及证据")
BANNED_HEADER = ("匹配方式", "停用名")
BANNED_ANCHOR = "**受控停用名**"
APPENDICES = {
    "A": "附录 A 正式批准特例",
    "B": "附录 B 已知存量待改",
    "C": "附录 C 暂留技术债与官方形态缺口",
}

_EXACT_NAME = re.compile(r"[a-z][a-z0-9_]*")
_SUFFIX_NAME = re.compile(r"_[a-z][a-z0-9_]*")
_NAME_LIST = re.compile(r"`[^`]+`(?:,\s*`[^`]+`)*")
_METHOD = re.compile(r"([a-z][a-z0-9_]*)\.([A-Za-z][A-Za-z0-9_]*)")
_SEGMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_SEPARATOR = re.compile(r"-{3,}")
_FENCE = re.compile(r"\s{0,3}(```|~~~)")


class ConventionsError(ValueError):
    """手册或注册表不符合契约；``issues`` 逐条带行号。"""

    def __init__(self, issues: list[str]) -> None:
        self.issues = tuple(issues)
        super().__init__("; ".join(self.issues))


# ---------------------------------------------------------------------------
# 物理读取与 API_MODULES 注册表
# ---------------------------------------------------------------------------


def _linked(root: Path, relative: Path) -> bool:
    if root.is_symlink():
        return True
    path = root
    for part in relative.parts:
        path /= part
        if path.is_symlink():
            return True
    return False


def read_regular(root: Path, relative: Path) -> str:
    """逐级拒绝符号链接，只读普通文件，按 UTF-8 严格解码。"""
    if relative.is_absolute() or ".." in relative.parts or _linked(root, relative):
        raise ValueError(f"{relative.as_posix()}: linked or invalid path")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
    try:
        descriptor = os.open(root / relative, flags)
    except OSError as error:
        raise ValueError(f"{relative.as_posix()}: unreadable") from error
    with os.fdopen(descriptor, "rb") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
            raise ValueError(f"{relative.as_posix()}: not a regular file or too large")
        data = handle.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f"{relative.as_posix()}: too large")
    return data.decode("utf-8")


def _check_registry_bindings(node: ast.AST, declaration: ast.Name) -> None:
    """拒绝模块作用域内除声明目标外的注册表绑定和删除。"""
    if node is declaration:
        return
    binding: str | None
    match node:
        case ast.Name(id=name, ctx=ast.Store() | ast.Del()):
            binding = name
        case ast.alias(name=name, asname=alias):
            binding = alias or name.partition(".")[0]
        case ast.FunctionDef() | ast.AsyncFunctionDef() | ast.ClassDef():
            binding = node.name
        case ast.ExceptHandler() | ast.MatchAs() | ast.MatchStar():
            binding = node.name
        case ast.MatchMapping():
            binding = node.rest
        case _:
            binding = None
    if binding == "API_MODULES":
        raise ValueError("unexpected API_MODULES binding")

    for child in ast.iter_child_nodes(node):
        # 定义头仍在外层求值，函数和类的语句体、lambda 的表达式体另有作用域。
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if isinstance(child, ast.stmt):
                continue
        if isinstance(node, ast.Lambda) and child is node.body:
            continue
        # 推导式循环变量是局部的，但赋值表达式绑定到外层作用域。
        if isinstance(node, ast.comprehension) and child is node.target:
            continue
        _check_registry_bindings(child, declaration)


def parse_api_modules(source: str) -> dict[str, str]:
    """仅解析注册声明，不执行 SDK 代码；返回 ``模块名 -> 板块类名``。"""
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
        elif isinstance(node, ast.AnnAssign):
            target = node.target
        else:
            continue
        if isinstance(target, ast.Name) and target.id == "API_MODULES":
            _check_registry_bindings(tree, target)
            registry = node.value
            break
    else:
        raise ValueError("missing direct API_MODULES declaration")

    if not (
        isinstance(registry, ast.Call)
        and isinstance(registry.func, ast.Name)
        and registry.func.id == "MappingProxyType"
        and not registry.keywords
        and len(registry.args) == 1
        and isinstance(registry.args[0], ast.Dict)
        and registry.args[0].keys
    ):
        raise ValueError("expected nonempty API_MODULES mapping")
    mapping = registry.args[0]
    modules: dict[str, str] = {}
    for key, value in zip(mapping.keys, mapping.values, strict=True):
        if (
            not isinstance(key, ast.Constant)
            or not isinstance(key.value, str)
            or key.value in modules
            or not isinstance(value, ast.Name)
        ):
            raise ValueError("invalid API_MODULES entry")
        modules[key.value] = value.id
    return modules


def load_api_modules(root: Path) -> dict[str, str]:
    """读取被检树 ``src/lingxingapi/api.py`` 的注册声明。"""
    try:
        source = read_regular(root, REGISTRY)
    except ValueError as error:
        raise ValueError("missing or linked api.py") from error
    return parse_api_modules(source)


def public_methods(
    root: Path, modules: Mapping[str, str] | None = None
) -> dict[str, frozenset[str]]:
    """静态枚举各板块注册类直接定义的公开方法；缺少 ``api.py`` 的板块为空集。"""
    registry = load_api_modules(root) if modules is None else modules
    result: dict[str, frozenset[str]] = {}
    for module, class_name in registry.items():
        if not module.isidentifier():
            raise ValueError(f"invalid module name {module!r}")
        relative = Path("src/lingxingapi") / module / "api.py"
        if not _linked(root, relative) and not (root / relative).exists():
            result[module] = frozenset()
            continue
        tree = ast.parse(read_regular(root, relative))
        result[module] = frozenset(
            item.name
            for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name == class_name
            for item in node.body
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
            and not item.name.startswith("_")
        )
    return result


# ---------------------------------------------------------------------------
# 手册模型与查询
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class BannedNames:
    """第 2 章受控停用名：``exact`` 全名相等，``suffix`` 以后缀结尾，均区分大小写。"""

    exact: frozenset[str]
    suffix: tuple[str, ...]

    def match(self, name: str) -> tuple[str, str] | None:
        """返回命中的 ``(匹配方式, 规则)``；未命中为 ``None``。"""
        if name in self.exact:
            return "exact", name
        for suffix in self.suffix:
            if name.endswith(suffix):
                return "suffix", suffix
        return None

    def is_banned(self, name: str) -> bool:
        return self.match(name) is not None


@dataclass(frozen=True)
class Entry:
    """附录 A、B、C 的一行。"""

    id: str
    appendix: str
    line: int
    methods: tuple[str, ...]
    ignored: tuple[str, ...]
    boundary: str
    decision: str


@dataclass(frozen=True)
class Manual:
    """已通过全部校验的手册机器可读部分。"""

    banned: BannedNames
    entries: tuple[Entry, ...]

    def appendix(self, letter: str) -> tuple[Entry, ...]:
        return tuple(entry for entry in self.entries if entry.appendix == letter)

    def lookup(self, method: str) -> tuple[Entry, ...]:
        """按精确 ``module.Method`` 返回命中的全部附录 A、B、C 条目。"""
        return tuple(entry for entry in self.entries if method in entry.methods)

    def ignored_paths(self, method: str) -> frozenset[str]:
        """按精确 ``module.Method`` 返回已批准忽略建模的有方向 wire 路径。"""
        return frozenset(
            path for entry in self.lookup(method) for path in entry.ignored
        )


# ---------------------------------------------------------------------------
# 解析与校验
# ---------------------------------------------------------------------------


def _split_row(line: str) -> list[str] | None:
    """按未转义的管道切分一行表格；``\\|`` 属于单元格内容。格式损坏时返回 ``None``。"""
    text = line.strip()
    if not text.startswith("|"):
        return None
    cells: list[str] = []
    buffer: list[str] = []
    index = 1
    while index < len(text):
        char = text[index]
        if char == "\\" and text[index + 1 : index + 2] == "|":
            buffer.append("|")
            index += 2
            continue
        if char == "|":
            cells.append("".join(buffer).strip())
            buffer = []
        else:
            buffer.append(char)
        index += 1
    return cells if not "".join(buffer).strip() else None


class _Parser:
    def __init__(self, text: str, methods: Mapping[str, Collection[str]] | None) -> None:
        self.lines = text.replace("\r\n", "\n").split("\n")
        self.methods = methods
        self.issues: list[str] = []
        self.headings = self._headings()

    def fail(self, line: int, message: str) -> None:
        self.issues.append(f"{MANUAL.as_posix()}:{max(line, 1)}: CONVENTIONS {message}")

    def _headings(self) -> list[tuple[int, str]]:
        result = []
        fence = ""
        for number, line in enumerate(self.lines, 1):
            marker = _FENCE.match(line)
            if marker:
                fence = "" if fence == marker[1] else fence or marker[1]
            elif not fence and line.startswith("## "):
                result.append((number, line[3:].strip()))
        return result

    def section(self, number: int) -> tuple[int, int]:
        """标题行 ``number`` 之后到下一个二级标题之前的行号范围（含首不含尾）。"""
        later = [n for n, _ in self.headings if n > number]
        return number + 1, (later[0] if later else len(self.lines) + 1)

    def table(self, start: int, stop: int, title: str) -> list[tuple[int, list[str]]] | None:
        """返回 ``[start, stop)`` 内唯一表的 ``(行号, 单元格)``，含表头与分隔行。"""
        first = start
        while first < stop and not self.lines[first - 1].strip():
            first += 1
        if first >= stop or not self.lines[first - 1].lstrip().startswith("|"):
            self.fail(first if first < stop else start, f"{title}缺少表格")
            return None
        rows = []
        last = first
        while last < stop and self.lines[last - 1].lstrip().startswith("|"):
            cells = _split_row(self.lines[last - 1])
            if cells is None:
                self.fail(last, f"{title}表格行格式损坏")
                return None
            rows.append((last, cells))
            last += 1
        for number in range(last, stop):
            if self.lines[number - 1].strip():
                self.fail(number, f"{title}表后存在多余内容")
                return None
        return rows

    # -- 第 2 章受控停用名 ---------------------------------------------------

    def banned(self) -> BannedNames | None:
        chapters = [n for n, title in self.headings if re.match(r"2\.\s", title)]
        if len(chapters) != 1:
            self.fail(1, "须恰有一个第 2 章二级标题")
            return None
        start, stop = self.section(chapters[0])
        anchors = [
            n
            for n in range(start, stop)
            if self.lines[n - 1].startswith(BANNED_ANCHOR)
        ]
        if len(anchors) != 1:
            self.fail(chapters[0], "第 2 章须恰有一处受控停用名表")
            return None
        anchor = anchors[0]
        # 表自锚点后的第一个非空行开始，到首个非表行结束。
        first = anchor + 1
        while first < stop and not self.lines[first - 1].strip():
            first += 1
        last = first
        while last < stop and self.lines[last - 1].lstrip().startswith("|"):
            last += 1
        if first >= stop or first == last:
            self.fail(anchor, "受控停用名表缺失")
            return None
        rows = []
        for number in range(first, last):
            cells = _split_row(self.lines[number - 1])
            if cells is None:
                self.fail(number, "受控停用名表行格式损坏")
                return None
            rows.append((number, cells))
        before = len(self.issues)
        number, header = rows[0]
        if tuple(header) != BANNED_HEADER:
            self.fail(number, f"受控停用名表表头须为 {' | '.join(BANNED_HEADER)}")
        if len(rows) < 2 or len(rows[1][1]) != 2 or not all(
            _SEPARATOR.fullmatch(cell) for cell in rows[1][1]
        ):
            self.fail(rows[1][0] if len(rows) > 1 else number, "受控停用名表缺少合法分隔行")
        body = rows[2:]
        if [cells[0] if cells else "" for _, cells in body] != ["`exact`", "`suffix`"]:
            self.fail(number, "受控停用名表须依次恰有 `exact` 与 `suffix` 两行")
        if len(self.issues) > before:
            return None
        values: dict[str, tuple[str, ...]] = {}
        for number, cells in body:
            kind = cells[0].strip("`")
            if len(cells) != 2 or not _NAME_LIST.fullmatch(cells[1]):
                self.fail(number, f"{kind} 行条目为空或格式损坏")
                continue
            names = tuple(re.findall(r"`([^`]+)`", cells[1]))
            pattern = _EXACT_NAME if kind == "exact" else _SUFFIX_NAME
            bad = [name for name in names if not pattern.fullmatch(name)]
            if bad or len(set(names)) != len(names):
                self.fail(number, f"{kind} 行含非法或重复条目 {bad or '重复'}")
                continue
            values[kind] = names
        if len(self.issues) > before:
            return None
        return BannedNames(frozenset(values["exact"]), values["suffix"])

    # -- 附录 A、B、C -----------------------------------------------------------

    def appendices(self) -> list[Entry]:
        found = [(n, title) for n, title in self.headings if title.startswith("附录")]
        if [title for _, title in found] != list(APPENDICES.values()):
            self.fail(found[0][0] if found else 1, "须依次恰有附录 A、B、C 三个二级标题")
            return []
        entries: list[Entry] = []
        for (number, _), letter in zip(found, APPENDICES, strict=True):
            entries.extend(self._appendix(number, letter))
        self._unique(entries)
        return entries

    def _appendix(self, heading: int, letter: str) -> list[Entry]:
        start, stop = self.section(heading)
        title = APPENDICES[letter]
        rows = self.table(start, stop, title)
        if rows is None:
            return []
        number, header = rows[0]
        if tuple(header) == LEGACY_HEADER:
            self.fail(number, f"{title}仍为旧两列表头，须升级为 {' | '.join(HEADER)}")
            return []
        if tuple(header) != HEADER:
            self.fail(number, f"{title}表头须为 {' | '.join(HEADER)}")
            return []
        if len(rows) < 2 or len(rows[1][1]) != 5 or not all(
            _SEPARATOR.fullmatch(cell) for cell in rows[1][1]
        ):
            self.fail(rows[1][0] if len(rows) > 1 else number, f"{title}缺少合法分隔行")
            return []
        if len(rows) == 2:
            self.fail(number, f"{title}只有表头和分隔行，没有数据行")
            return []
        result = []
        for number, cells in rows[2:]:
            if len(cells) != 5:
                self.fail(number, f"{title}须为 5 列，实为 {len(cells)} 列")
                continue
            if not all(cells):
                self.fail(number, f"{title}存在空列")
                continue
            entry = self._entry(number, letter, cells)
            if entry is not None:
                result.append(entry)
        return result

    def _entry(self, number: int, letter: str, cells: list[str]) -> Entry | None:
        identifier, applicable, ignored, boundary, decision = cells
        before = len(self.issues)
        if not re.fullmatch(rf"{letter}\d{{2,}}", identifier):
            self.fail(number, f"编号 {identifier!r} 须形如 {letter}01")
        methods = self._methods(number, applicable)
        paths = self._paths(number, letter, ignored)
        if len(self.issues) > before:
            return None
        return Entry(identifier, letter, number, methods, paths, boundary, decision)

    def _methods(self, number: int, cell: str) -> tuple[str, ...]:
        names = [name.strip() for name in cell.split(",")]
        known: dict[str, list[str]] = {}
        for module, members in (self.methods or {}).items():
            for member in members:
                known.setdefault(member, []).append(module)
        for name in names:
            match = _METHOD.fullmatch(name)
            if match is None:
                self.fail(number, f"适用方法 {name!r} 须为完整 module.Method，禁止通配符、短名、类名或前缀")
            elif self.methods is not None:
                module, member = match.groups()
                if module not in self.methods:
                    self.fail(number, f"适用方法 {name} 的模块 {module} 未在 API_MODULES 注册")
                elif member not in self.methods[module]:
                    owners = [f"{m}.{member}" for m in known.get(member, [])]
                    detail = f"，该方法属于 {', '.join(owners)}" if owners else ""
                    self.fail(number, f"适用方法 {name} 在当前树不存在或归属错误{detail}")
        if len(set(names)) != len(names):
            self.fail(number, "适用方法含重复项")
        return tuple(names)

    def _paths(self, number: int, letter: str, cell: str) -> tuple[str, ...]:
        if cell == NONE:
            return ()
        if letter != "A":
            self.fail(number, f"附录 {letter} 的忽略建模路径只能为 {NONE}")
            return ()
        paths = [path.strip() for path in cell.split(",")]
        for path in paths:
            problem = _path_problem(path)
            if problem:
                self.fail(number, f"忽略建模路径 {path!r} {problem}")
        if len(set(paths)) != len(paths):
            self.fail(number, "忽略建模路径含重复项")
        return tuple(paths)

    def _unique(self, entries: list[Entry]) -> None:
        identifiers: dict[str, int] = {}
        grants: dict[tuple[str, str], str] = {}
        for entry in entries:
            if entry.id in identifiers:
                self.fail(entry.line, f"编号 {entry.id} 重复，首见于第 {identifiers[entry.id]} 行")
            identifiers.setdefault(entry.id, entry.line)
            for method in entry.methods:
                for path in entry.ignored:
                    owner = grants.setdefault((method, path), entry.id)
                    if owner != entry.id:
                        self.fail(entry.line, f"{method} 的忽略路径 {path} 已由 {owner} 授权，不得重复")


def _path_problem(path: str) -> str | None:
    direction, _, rest = path.partition(".")
    if direction not in {"request", "response"} or not rest:
        return "须以 request. 或 response. 开头并带至少一段路径"
    segments = rest.split(".")
    for index, segment in enumerate(segments):
        if not segment:
            return "含空段"
        if segment != "*" and not _SEGMENT.fullmatch(segment):
            return f"含非法段 {segment!r}"
        if index and segment == segments[index - 1]:
            return f"含重复段 {segment!r}"
    if segments[-1] == "*":
        return "不得以通配符结尾，通配符只匹配单层数组下标"
    return None


def parse_manual(
    text: str, *, methods: Mapping[str, Collection[str]] | None = None
) -> Manual:
    """解析并校验手册文本。

    ``methods`` 为 ``模块名 -> 公开方法名集合``；提供时逐项核验适用方法真实存在且归属正确，
    不提供时只做格式校验。
    """
    parser = _Parser(text, methods)
    banned = parser.banned()
    entries = parser.appendices()
    if parser.issues or banned is None:
        raise ConventionsError(parser.issues or [f"{MANUAL.as_posix()}:1: CONVENTIONS 受控停用名表缺失"])
    return Manual(banned, tuple(entries))


def load_manual(
    root: Path, *, methods: Mapping[str, Collection[str]] | None = None
) -> Manual:
    """读取并校验 ``root`` 下的手册。"""
    try:
        text = read_regular(root, MANUAL)
    except ValueError as error:
        raise ConventionsError(
            [f"{MANUAL.as_posix()}:1: CONVENTIONS 手册缺失、为链接或不可读"]
        ) from error
    return parse_manual(text, methods=methods)


def load_conventions(root: Path) -> Manual:
    """按当前树注册表枚举公开方法并校验手册，供知识库与私有脚本一步调用。"""
    return load_manual(root, methods=public_methods(root))
