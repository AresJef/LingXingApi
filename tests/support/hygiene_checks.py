"""Public repository and distribution checks. Distribution checks need only Python."""

from __future__ import annotations

import ast
import hashlib
import io
import os
import posixpath
import re
import shlex
import stat
import subprocess
import tarfile
import tokenize
import zipfile
from html import unescape
from pathlib import Path
from urllib.parse import unquote, urlsplit

LOCAL_CACHES = frozenset({".mypy_cache", ".pytest_cache", "__pycache__"})
SKILLS = (
    "lingxing-read-only-api",
    "lingxing-write-api",
    "lingxing-schema-and-docs",
    "lingxing-redaction",
    "lingxing-review-and-ship",
)
CLAUDE_SKILLS = Path(".claude/skills")
SKILL_LINKS = {CLAUDE_SKILLS / skill for skill in SKILLS}
CONVENTIONS = ".agents/references/sdk-conventions.md"
REQUIRED = (
    "AGENTS.md",
    "CLAUDE.md",
    "orca.yaml",
    "scripts/orca_setup.sh",
    CONVENTIONS,
    "docs/architecture.md",
    "docs/project-blueprint.md",
    "docs/contributing.md",
    *(f".agents/skills/{skill}/SKILL.md" for skill in SKILLS),
)
PRIVATE = re.compile(
    r"/(?:Users|home)/|[Cc]:[\\/]+[Uu]sers[\\/]+|Mac[\s_-]*mini|Mac[B]ook|Resilio[S]ync|lingxing-air[-]sync"
    r"|-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----",
    re.IGNORECASE,
)
ROOT_TOOLS = re.compile(
    r"(?<![a-z0-9_./-])(?:\$(?:PWD|\{PWD\})/|/+)?(?P<prefix>(?:[\w.-]+/+)*?)tools[/]",
    re.IGNORECASE,
)
PRIVATE_DATA = re.compile(r"tools[/]+data_(?:raw|pass)", re.IGNORECASE)
# Pin the original documents, including the location and value of every digest.
FROZEN_MANIFESTS = {
    "tests/fixtures/fba/nonempty_coverage/PlacementOptions-manifest.json":
        "682bd07f235612e596dcaebcb967cab05c2f3cb41ea25bc5dc8f168185693358",
    "tests/fixtures/fba/nonempty_coverage/ShipmentBoxes-manifest.json":
        "32d51940416ff1862d16eb18f1e82d705da4685e94eaaf581803d488884a31c9",
    "tests/fixtures/fba/nonempty_coverage/ShipmentDetails-manifest.json":
        "f1e06326ec52b8c4f6b13cd6da35ff949fbbf674efb7d029a4e35940055e9b2e",
    "tests/fixtures/fba/nonempty_coverage/Shipments-manifest.json":
        "54af90f530a66835bd881e7d905b1a579d50b5b4d1bcd111d74221cfe9ef2e5c",
    "tests/fixtures/fba/sta/placement_options_history/manifest.json":
        "3f7d701baaa2eef8b7a8ebb087a74ae5fc4f1003019646419522ff619fe0a843",
}
DIGEST_ENTRY = re.compile(
    r'\s*"tools[/]redaction(?:/(?:global|fba)\.json|(?:_formats)?\.py)": "[0-9a-f]{64}",?\s*'
)
TOKEN_FIELDS = ("access_token", "refresh_token", "accesstoken", "refreshtoken")
CREDENTIAL_FIELDS = {"app_secret", "appsecret", *TOKEN_FIELDS}
TEST_TOKENS = {"offline-test", "unit-sdk-token", "refresh_token"}
BARE_CHAR = r"(?:[a-z0-9_./+=~-]|%[0-9a-f]{2})"
CREDENTIAL = re.compile(
    rf"""(?=\bauthorization["']?\s*:\s*["']?bearer\s+(?P<secret>{BARE_CHAR}{{8,}})"""
    rf"""|\b(?P<field>{'|'.join(TOKEN_FIELDS)}|app_?secret)["']?\s*[:=]\s*"""
    r"""(?:(?P<quote>["'])(?P<quoted>(?:\\.|(?!(?P=quote))[^\\\r\n])*)(?P=quote)"""
    rf"""|(?P<bare>{BARE_CHAR}+)))""",
    re.IGNORECASE,
)
PLACEHOLDER = re.compile(
    r"(?:synthetic|dummy|placeholder|example|your|fake|test|mock)(?:[-_].*)?$|access_token$|app_secret$",
    re.IGNORECASE,
)


def forbidden(path: Path) -> bool:
    first = path.parts[0].casefold()
    if first == "src" and len(path.parts) == 2:
        name = path.name.casefold()
        if name.startswith("test") and name.endswith(".py"):
            return True
    return (
        first
        in {
            "tools",
            "project_rules.md",
            "tasks",
            "conftest.py",
            "orca.local.yaml",
        }
        or any(part.casefold() in {".ds_store", "claude.local.md"} for part in path.parts)
        or (
            path.parent.name.casefold() == ".claude"
            and path.name.casefold() == "settings.local.json"
        )
        or any(part.casefold().startswith(".env") for part in path.parts)
        or path.as_posix().casefold().startswith(".agents/skills/local-")
    )


def linked(root: Path, relative: Path) -> bool:
    path = root
    for part in relative.parts:
        path /= part
        if path.is_symlink():
            return True
    return False


def _skill_link_issue(root: Path, relative: Path) -> str | None:
    path = root / relative
    target = Path(".agents/skills") / relative.name
    try:
        if linked(root, relative.parent):
            return "SYMLINK"
        if not path.is_symlink():
            return "SYMLINK" if path.exists() else "MISSING_FILE"
        if (
            os.readlink(path) == f"../../{target.as_posix()}"
            and not forbidden(target)
            and not linked(root, target)
            and (root / target).is_dir()
        ):
            return None
    except OSError:
        pass
    return "SYMLINK"


def _source_links(root: Path) -> set[Path]:
    """Git omits new files that discovery and SDK imports can already read."""
    links = set()
    for folder in ("src", "scripts", "tests"):
        base = root / folder
        if base.is_symlink():
            links.add(Path(folder))
            continue
        # Path.walk lists linked directories among files without descending.
        for directory, dirs, files in base.walk(follow_symlinks=False):
            dirs[:] = [name for name in dirs if name != "__pycache__"]
            for name in files:
                path = directory / name
                if path.is_symlink():
                    links.add(path.relative_to(root))
    return links


def _inventory(root: Path) -> list[Path]:
    if (root / ".git").exists():
        data = subprocess.check_output(["git", "ls-files", "-z"], cwd=root)
        paths = [Path(os.fsdecode(item)) for item in data.split(b"\0") if item]
        # Skill discovery also sees untracked links.
        if not linked(root, CLAUDE_SKILLS) and (root / CLAUDE_SKILLS).is_dir():
            for path in (root / CLAUDE_SKILLS).iterdir():
                if path.is_symlink():
                    paths.append(path.relative_to(root))
        return paths
    paths = []
    for directory, dirs, files in root.walk():
        for name in dirs.copy():
            path = directory / name
            relative = path.relative_to(root)
            if path.is_symlink() or forbidden(relative):
                dirs.remove(name)
                paths.append(relative)
            elif name in {".git", ".venv"} or name.casefold() in LOCAL_CACHES:
                dirs.remove(name)
        paths.extend((directory / name).relative_to(root) for name in files)
    return paths


def _credential(field: str, value: str) -> bool:
    return (
        bool(value.strip())
        and not (field == "appsecret" and value == "hidden")
        and not (field in TOKEN_FIELDS and value in TEST_TOKENS)
        and not PLACEHOLDER.fullmatch(value)
    )


def _bare_credential_shape(field: str, value: str) -> bool:
    if field in {"appsecret", "app_secret"} and len(value) >= 8:
        return True
    # Decode after extraction so encoded delimiters stay inside this value.
    decoded = unquote(value).rstrip(".")
    if any(
        re.match(r"(?i)(?:[a-f0-9]{16,}\b|[a-z0-9_]+-[a-z0-9_])", candidate)
        for candidate in (value, decoded)
    ):
        return True
    if len(decoded) < 16:
        return False
    if "+" in decoded or "=" in decoded:
        return True

    # A field path can include version components. Require every other
    # component to look like words, including snake, camel and Pascal case.
    parts = re.split(r"[./]", decoded.strip("/"))
    for part in parts:
        if len(parts) > 1 and re.fullmatch(r"[vV][0-9]{1,3}", part):
            continue
        for word in part.split("_"):
            if word.isalpha() and (word.islower() or word.isupper() or word.istitle()):
                continue
            if not re.fullmatch(r"[A-Z]?[a-z]+(?:[A-Z][a-z]+)*", word):
                return True
            # Frequent case switches suggest random data even without digits.
            if sum(char.isupper() for char in word) * 3 > len(word):
                return True
    return False


def _assignment_credentials(
    target: ast.expr | ast.arg, value: ast.expr, targets: list[ast.expr], lines: set[int]
) -> None:
    if isinstance(target, (ast.Tuple, ast.List)):
        if isinstance(value, (ast.Tuple, ast.List)):
            position = 0
            for index, item in enumerate(target.elts):
                if isinstance(item, ast.Starred):
                    position = len(value.elts) - (len(target.elts) - index - 1)
                elif 0 <= position < len(value.elts):
                    _assignment_credentials(item, value.elts[position], targets, lines)
                    position += 1
        return
    if isinstance(target, ast.Name):
        field = target.id.casefold()
    elif isinstance(target, ast.Attribute):
        field = target.attr.casefold()
    elif isinstance(target, ast.arg):
        field = target.arg.casefold()
    elif (
        isinstance(target, ast.Subscript)
        and isinstance(target.slice, ast.Constant)
        and isinstance(target.slice.value, str)
    ):
        field = target.slice.value.casefold()
    else:
        return
    if field not in CREDENTIAL_FIELDS:
        return
    if isinstance(value, ast.Constant) and isinstance(value.value, str):
        # Only names and attributes end at a regex field boundary. An arg
        # can end at its annotation, and a subscript ends at the bracket.
        if isinstance(target, (ast.Name, ast.Attribute)):
            targets.append(target)
        elif value.value == "***":
            return
        if _credential(field, value.value):
            lines.add(target.lineno)


def _path_lines(text: str, python: bool) -> list[str]:
    # A backslash in a comment or raw string is literal. Protect ordinary
    # Python escape sequences before treating separators uniformly.
    if python and "\\" in text and "tools" in text.casefold():
        lines = text.split("\n")
        raw_fstrings: list[bool] = []
        for token in tokenize.generate_tokens(io.StringIO(text).readline):
            if token.type == tokenize.FSTRING_START:
                raw_fstrings.append("r" in token.string.casefold())
                continue
            elif token.type == tokenize.FSTRING_END:
                raw_fstrings.pop()
                continue
            elif token.type == tokenize.FSTRING_MIDDLE:
                if raw_fstrings[-1]:
                    continue
            elif token.type != tokenize.STRING or re.match(r"(?i)[buf]*r", token.string):
                continue
            for index, part in enumerate(token.string.split("\n")):
                row = token.start[0] - 1 + index
                col = token.start[1] if not index else 0
                cleaned = re.sub(
                    r"""\\(\\|[abfnrtv'"0-7]|x[\da-fA-F]{2}|u[\da-fA-F]{4}|U[\da-fA-F]{8}|N\{[^}]+\})""",
                    lambda m: "//" if m[1] == "\\" else " " * len(m[0]),
                    part,
                )
                lines[row] = lines[row][:col] + cleaned + lines[row][col + len(part):]
        text = "\n".join(lines)
    return text.replace("\\", "/").splitlines()


def _root_tools(line: str) -> bool:
    if "tools" not in line.casefold():
        return False
    for match in ROOT_TOOLS.finditer(line):
        prefix = posixpath.normpath(match["prefix"])
        if all(part in {".", ".."} for part in prefix.split("/")):
            return True
    return False


def _expression_spans(text: str, expressions: list[ast.expr]) -> list[tuple[int, int]]:
    """Convert AST UTF-8 byte columns to character offsets for regex matches."""
    if not expressions:
        return []
    starts = [0]
    starts.extend(match.end() for match in re.finditer(r"\r\n?|\n", text))
    starts.append(len(text))

    def offset(line: int, column: int) -> int:
        start = starts[line - 1]
        encoded = text[start:starts[line]].encode("utf-8")
        return start + len(encoded[:column].decode("utf-8"))

    spans = []
    for expr in expressions:
        if expr.end_lineno is None or expr.end_col_offset is None:
            continue
        start = offset(expr.lineno, expr.col_offset)
        end = offset(expr.end_lineno, expr.end_col_offset)
        spans.append((start, end))
    return spans


def _python_text_spans(text: str) -> list[tuple[int, int]]:
    """Token columns already count characters, unlike AST byte offsets."""
    starts = [0, *(match.end() for match in re.finditer("\n", text))]
    spans = []
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type in {tokenize.COMMENT, tokenize.STRING, tokenize.FSTRING_MIDDLE}:
            row, col = token.start
            end_row, end_col = token.end
            spans.append((starts[row - 1] + col, starts[end_row - 1] + end_col))
    return spans


def _text_issues(relative: Path, text: str) -> list[str]:
    name = relative.as_posix()
    issues = []
    check_private_references = (
        relative.parts[0] in {"src", "scripts", "tests"} and relative.suffix == ".py"
    )
    credential_lines: set[int] = set()
    annotations: list[ast.expr] = []
    targets: list[ast.expr] = []
    tree = None
    if relative.suffix == ".py":
        try:
            tree = ast.parse(text)
        except SyntaxError as error:
            if check_private_references:
                return [f"{name}:{error.lineno}: PYTHON syntax error"]
    if tree is not None:
        for node in ast.walk(tree):
            if isinstance(node, (ast.AnnAssign, ast.arg)) and node.annotation:
                annotations.append(node.annotation)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.returns:
                annotations.append(node.returns)
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    _assignment_credentials(target, node.value, targets, credential_lines)
            elif isinstance(node, ast.AnnAssign) and node.value is not None:
                _assignment_credentials(node.target, node.value, targets, credential_lines)
            elif isinstance(node, ast.arguments):
                positional = node.posonlyargs + node.args
                for arg, default in zip(reversed(positional), reversed(node.defaults), strict=False):
                    _assignment_credentials(arg, default, targets, credential_lines)
                for arg, keyword_default in zip(node.kwonlyargs, node.kw_defaults, strict=True):
                    if keyword_default is not None:
                        _assignment_credentials(arg, keyword_default, targets, credential_lines)
            if not check_private_references:
                continue
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and not node.level:
                modules = [node.module or ""]
            else:
                continue
            if any(module.split(".")[0] == "tools" for module in modules):
                issues.append(f"{name}:{node.lineno}: PRIVATE_IMPORT")
    if not check_private_references and not credential_lines:
        lower = text.lower()
        if not any(
            marker in lower
            for marker in (
                "/us" + "ers/",
                "/ho" + "me/",
                "c:",
                "mac",
                "resilio",
                "lingxing-air",
                "-----begin",
                "authorization",
                "tools",
                *CREDENTIAL_FIELDS,
            )
        ):
            return []
    # A JSON value can start on a different line from its key.
    spans = _expression_spans(text, annotations)
    # Only the final name of each assignment target belongs to the AST check.
    assigned = {end for _, end in _expression_spans(text, targets)}
    text_spans = None
    offset = 0
    number = 1
    for match in CREDENTIAL.finditer(text):
        field = (match["field"] or "").casefold()
        if match["quoted"] is not None and match.end("field") in assigned:
            continue
        bare = match["bare"]
        if bare and not _bare_credential_shape(field, bare):
            continue
        if bare and tree is not None:
            if text_spans is None:
                text_spans = _python_text_spans(text)
            start, end = match.span("bare")
            if not any(left <= start and end <= right for left, right in text_spans):
                continue
        group = "quoted"
        if bare:
            group = "bare"
        elif match["secret"]:
            group = "secret"
        # Public error snapshots contain the SDK's literal redaction mask.
        if tree is not None and match["quoted"] == "***":
            continue
        if not _credential(field, match[group]):
            continue
        start, end = match.span(group)
        if any(match.start() < left <= start and end <= right for left, right in spans):
            continue
        number += text.count("\n", offset, match.start())
        offset = match.start()
        credential_lines.add(number)
    frozen = name in FROZEN_MANIFESTS and (
        hashlib.sha256(text.encode()).hexdigest() == FROZEN_MANIFESTS[name]
    )
    paths = _path_lines(text, tree is not None)
    for number, line in enumerate(text.splitlines(), 1):
        if PRIVATE.search(line) or number in credential_lines:
            issues.append(f"{name}:{number}: PRIVATE_TEXT")
        normalized = paths[number - 1]
        if _root_tools(normalized) or (
            check_private_references and PRIVATE_DATA.search(normalized)
        ):
            if frozen and DIGEST_ENTRY.fullmatch(line):
                continue
            issues.append(f"{name}:{number}: PRIVATE_DATA")
    return issues


def _markdown_prose(text: str) -> str:
    lines = []
    fence = ""
    fence_depth = 0
    for line in text.splitlines():
        quote = re.match(r"(?: {0,3}>[ \t]?)*", line)
        depth = quote[0].count(">")
        line = line[quote.end() :]
        if depth < fence_depth:
            fence = ""

        if fence:
            if re.fullmatch(
                r" {0,3}" + fence[0] + "{" + str(len(fence)) + r",}\s*", line
            ):
                fence = ""
            continue
        opening = re.match(r" {0,3}(`{3,}|~{3,})(.*)", line)
        if opening and (opening[1][0] == "~" or "`" not in opening[2]):
            fence = opening[1]
            fence_depth = depth
            lines.append("")
        else:
            lines.append(line)
    # Only a matching run of backticks closes a code span. Leave unmatched
    # delimiters in prose so that they cannot hide subsequent links.
    return re.sub(
        r"(?<![\\`])(`+)(?!`)(?:(?!\n\s*\n).)*?(?<!`)\1(?!`)",
        "code",
        "\n".join(lines),
        flags=re.DOTALL,
    )


_DESTINATION = r"<([^>\n]+)>|((?:\\.|[^()\s\\]|\([^()\n]*\))+)"
_INLINE_LINK = re.compile(
    r"\(\s*(?:" + _DESTINATION + r""")(?:\s+(?:"[^"]*"|'[^']*'|\([^)]*\)))?\s*\)"""
)
_REFERENCE = re.compile(
    r"^ {0,3}\[[^\]\n]+\]:\s*(?:" + _DESTINATION + ")", re.MULTILINE
)


def _destinations(prose: str) -> list[str]:
    # Match closing brackets against open labels, including wrapped labels
    # and images nested inside links. Check both the image and its parent.
    destinations = [match[1] or match[2] for match in _REFERENCE.finditer(prose)]
    depth = 0
    for token in re.finditer(r"\\.|\[|\]|\n[ \t]*\n", prose):
        if token[0].startswith("\n"):
            depth = 0
        elif token[0] == "[":
            depth += 1
        elif token[0] == "]" and depth:
            depth -= 1
            match = _INLINE_LINK.match(prose, token.end())
            if match:
                destinations.append(match[1] or match[2])
    return destinations


def _links(root: Path, relative: Path, text: str) -> list[str]:
    issues = []
    for destination in _destinations(_markdown_prose(text)):
        destination = re.sub(r"\\([()])", r"\1", destination)
        url = urlsplit(unescape(destination))
        if url.scheme or url.netloc or not url.path:
            continue
        path = unquote(url.path).replace("\\", "/")
        target = Path(os.path.normpath(relative.parent / path))
        if (
            target.is_absolute()
            or not target.parts
            or target.parts[0] == ".."
            or target.name.casefold() == "project_rules.md"
            or forbidden(target)
            or linked(root, target)
            or not (root / target).is_file()
        ):
            issues.append(f"{relative}: BROKEN_LINK {target}")
    return issues


# Deliberately restrict YAML to the public configuration and frontmatter
# grammar. Unsupported constructs (including tags and aliases) fail closed.
def _yaml_mapping(text: str) -> dict[str, object]:
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x84\x86-\x9f]", text):
        raise ValueError
    # Distribution checks must also run in a standard-library-only environment.
    import yaml

    class StrictLoader(yaml.SafeLoader):
        def compose_node(self, parent, index):
            # Composition resolves implicit tags and discards anchors.
            event = self.peek_event()
            if event.anchor is not None or event.tag is not None:
                raise ValueError
            return super().compose_node(parent, index)

        def construct_mapping(self, node, deep=False):
            # Inspect keys before SafeLoader can flatten merges or overwrite duplicates.
            mapping = {}
            for key_node, value_node in node.value:
                if key_node.tag != "tag:yaml.org,2002:str":
                    raise ValueError
                key = self.construct_object(key_node, deep=deep)
                if key == "<<" or key in mapping:
                    raise ValueError
                mapping[key] = self.construct_object(value_node, deep=deep)
            return mapping

    try:
        # load() requires a single document.
        config = yaml.load(text, Loader=StrictLoader)
    except yaml.YAMLError:
        raise ValueError from None
    if not isinstance(config, dict):
        raise ValueError
    return config


def _shared_tools(config: object) -> bool:
    if isinstance(config, list):
        return any(_shared_tools(item) for item in config)
    if not isinstance(config, dict):
        return False
    for key, value in config.items():
        if key.casefold() in {"shareddirectories", "worktree.shareddirectories"}:
            if _private_mount(value):
                return True
        elif _shared_tools(value):
            return True
    return False


def _private_mount(shared: object) -> bool:
    if isinstance(shared, str):
        shared = [shared]
    if not isinstance(shared, list):
        raise TypeError
    for directory in shared:
        if not isinstance(directory, str):
            raise TypeError
        normalized: str = directory.strip().replace("\\", "/")
        path: Path = Path(os.path.normpath(normalized))
        if path.is_absolute() or re.match(r"^[A-Za-z]:", normalized):
            return True
        if path.parts and path.parts[0].casefold() in {"tools", ".."}:
            return True
    return False


def _calls_setup(setup: str) -> bool:
    for line in setup.splitlines():
        lexer = shlex.shlex(line, posix=True, punctuation_chars=";&|")
        lexer.whitespace_split = True
        command = []
        for word in [*lexer, ";"]:
            if word not in {";", "&&", "||", "|", "&"}:
                command.append(word)
                continue
            if command and command[0] in {"exec", "bash", "sh"}:
                command.pop(0)
            if command and command[0] in {
                "scripts/orca_setup.sh",
                "./scripts/orca_setup.sh",
            }:
                return True
            command.clear()
    return False


def _governance(name: str, text: str) -> list[str]:
    if name == "CLAUDE.md" and text not in {"@AGENTS.md\n", "@AGENTS.md\r\n"}:
        return [f"{name}: expected only @AGENTS.md"]
    if name == "AGENTS.md" and len(text.splitlines()) > 150:
        return [f"{name}: over 150 lines"]
    if name != "orca.yaml" and not name.endswith("/SKILL.md"):
        return []
    try:
        if name == "orca.yaml":
            config = _yaml_mapping(text)
            scripts = config["scripts"]
            if not isinstance(scripts, dict):
                raise TypeError
            setup = scripts["setup"]
            worktree = config.get("worktree", {})
            if (
                not isinstance(worktree, dict)
                or not isinstance(setup, str)
                or not setup.strip()
                or _shared_tools(config)
                or not _calls_setup(setup)
                or config.get("setupAgentStartupPolicy") != "wait-for-setup"
            ):
                return [f"{name}: invalid setup or sharedDirectories"]
        else:
            # splitlines() would erase forbidden controls before YAML validation.
            lines = re.split(r"\r\n|[\r\n\x85\u2028\u2029]", text)
            if lines[0] != "---":
                raise ValueError
            meta = _yaml_mapping("\n".join(lines[1 : lines.index("---", 1)]))
            if (
                meta["name"] != Path(name).parent.name
                or not isinstance(meta["description"], str)
                or not meta["description"].strip()
            ):
                raise ValueError
    except (RecursionError, OverflowError, ValueError, KeyError, TypeError, IndexError):
        return [f"{name}: invalid YAML or required fields"]
    return []


def hygiene_issues(root: Path) -> list[str]:
    issues = []
    try:
        inventory = set(_inventory(root)) | _source_links(root)
    except (OSError, subprocess.CalledProcessError):
        issues.append("HYGIENE: git inventory failed")
        inventory = _source_links(root)
    required = set(map(Path, REQUIRED))
    documents = {Path("README.md"), Path("AGENTS.md")}
    for folder in (".agents", "docs"):
        if not (root / folder).is_symlink():
            documents.update(
                path.relative_to(root)
                for path in (root / folder).rglob("*.md")
                if not forbidden(path.relative_to(root))
            )
    for relative in sorted(inventory | required | documents | SKILL_LINKS):
        path = root / relative
        if forbidden(relative):
            issues.append(f"{relative}: FORBIDDEN_PATH")
            if linked(root, relative):
                issues.append(f"{relative}: SYMLINK")
            continue
        if relative in SKILL_LINKS:
            if issue := _skill_link_issue(root, relative):
                issues.append(f"{relative}: {issue}")
            continue
        if linked(root, relative):
            issues.append(f"{relative}: SYMLINK")
            continue
        if not path.is_file():
            if relative in required or relative in inventory:
                issues.append(f"{relative}: MISSING_FILE")
            continue
        if (
            relative == Path("scripts/orca_setup.sh")
            and os.name == "posix"
            and not os.access(path, os.X_OK)
        ):
            issues.append(f"{relative}: not executable")
        try:
            data = path.read_bytes()
            if data.startswith((b"\xff\xfe", b"\xfe\xff")):
                text = data.decode("utf-16")
            elif (
                b"\x00" in data
                and relative not in required
                and relative not in documents
            ):
                if any(part.casefold() in LOCAL_CACHES for part in relative.parts):
                    issues.append(f"{relative}: FORBIDDEN_PATH")
                continue
            else:
                text = data.decode("utf-8", errors="replace")
            issues.extend(_text_issues(relative, text))
            if relative in required:
                issues.extend(_governance(relative.as_posix(), text))
            if relative in documents:
                issues.extend(_links(root, relative, text))
        except (OSError, ValueError):
            issues.append(f"{relative}: unreadable content or link")
    return issues


METADATA = {
    "LICENSE",
    "README.md",
    "pyproject.toml",
    "MANIFEST.in",
    "PKG-INFO",
}


EGG_INFO = {
    "PKG-INFO",
    "SOURCES.txt",
    "dependency_links.txt",
    "requires.txt",
    "top_level.txt",
    "entry_points.txt",
    "not-zip-safe",
    "zip-safe",
}
DIST_INFO = {
    "METADATA",
    "WHEEL",
    "RECORD",
    "top_level.txt",
    "entry_points.txt",
    "LICENSE",
    "licenses/LICENSE",
}


def _sdk_member(parts: list[str], directory: bool) -> bool:
    if not parts:
        return directory
    if parts == ["py.typed"]:
        return not directory
    directories = parts if directory else parts[:-1]
    for name in directories:
        if not name.isidentifier() or name.casefold() in {
            "tests",
            "test",
            "docs",
            "scripts",
            "tasks",
            "data_raw",
            "data_pass",
            "__pycache__",
        }:
            return False
    if directory:
        return True
    module, _, extension = parts[-1].rpartition(".")
    stem = module.casefold()
    return (
        extension in {"py", "pyi"}
        and module.isidentifier()
        and stem not in {"conftest", "test", "tests"}
        and not stem.startswith("test_")
        and not stem.endswith("_test")
    )


def _allowed(name: str, directory: bool, prefix: str | None) -> bool:
    if not directory and name.endswith("/"):
        return False
    parts = name.removesuffix("/").split("/")
    if any(part in {"", ".", ".."} or "\\" in part for part in parts):
        return False
    if prefix is not None:
        if parts.pop(0) != prefix:
            return False
        if not parts or parts == ["src"]:
            return directory
        if len(parts) == 1:
            return not directory and parts[0] in METADATA
        if parts.pop(0) != "src":
            return False
        if parts[0] == "lingxingapi.egg-info":
            return len(parts) == 1 if directory else "/".join(parts[1:]) in EGG_INFO
    elif re.fullmatch(r"lingxingapi-[\w.+-]+\.dist-info", parts[0]):
        member = "/".join(parts[1:])
        return member in {"", "licenses"} if directory else member in DIST_INFO
    return parts[0] == "lingxingapi" and _sdk_member(parts[1:], directory)


def validate_dist_dir(
    dist_dir: Path, root: Path | None = None
) -> list[str]:
    import configparser

    def valid_setup_cfg(content: bytes) -> bool:
        parser = configparser.ConfigParser(interpolation=None)
        parser.optionxform = str
        try:
            text = content.decode("utf-8")
            parser.read_string(text)
        except (UnicodeDecodeError, configparser.Error):
            return False
        # ConfigParser accepts DEFAULT sections, header suffixes and continuations.
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        return (
            parser.sections() == ["egg_info"]
            and lines[0] == "[egg_info]"
            and len(lines) == len(parser["egg_info"]) + 1
            and parser["egg_info"].keys() <= {"tag_build", "tag_date", "tag_svn_revision"}
        )

    if dist_dir.is_symlink() or not dist_dir.is_dir():
        return ["DIST: missing or unsafe directory"]
    paths = list(dist_dir.iterdir())
    invalid_layout = ["DIST: expected exactly one sdist and one wheel"]
    if any(p.is_symlink() or not p.is_file() for p in paths):
        return invalid_layout
    # uv build may add a catch-all ignore file beside the two artifacts.
    ignore = dist_dir / ".gitignore"
    if ignore in paths:
        try:
            lines = ignore.read_text(encoding="utf-8").split("\n")
        except (OSError, UnicodeDecodeError):
            return invalid_layout
        rules = [line for line in lines if line.strip() and not line.startswith("#")]
        if rules != ["*"]:
            return invalid_layout
        paths.remove(ignore)
    if (
        len(paths) != 2
        or sum(p.name.endswith(".tar.gz") for p in paths) != 1
        or sum(p.suffix == ".whl" for p in paths) != 1
    ):
        return invalid_layout
    if root is None:
        root = Path(__file__).resolve().parents[2]
    sdk = root / "src" / "lingxingapi"
    marker = sdk / "py.typed"
    try:
        # On case-insensitive volumes only the directory entry gives the actual spelling.
        valid_marker = (
            not linked(root, marker.relative_to(root))
            and marker.is_file()
            and any(entry.name == marker.name for entry in sdk.iterdir())
        )
    except OSError:
        valid_marker = False
    if not valid_marker:
        return ["DIST: missing or unsafe SDK source file py.typed"]
    expected = {
        file.relative_to(sdk).as_posix()
        for file in sdk.rglob("*")
        if file.is_file() and file.suffix in {".py", ".pyi"}
    }
    if not expected:
        return ["DIST: missing SDK source files"]
    expected.add(marker.name)

    issues = []

    def check_archive(path: Path) -> None:
        seen = set()
        actual = set()
        kind = "wheel" if path.suffix == ".whl" else "sdist"

        def check_member(name: str, directory: bool, prefix: str | None) -> None:
            normalized = name.removesuffix("/")
            if normalized in seen:
                issues.append(f"DIST: duplicate {kind} member {normalized}")
            seen.add(normalized)
            if not _allowed(name, directory, prefix):
                issues.append(f"DIST: invalid {kind} member {name}")
                return
            base = "lingxingapi/" if prefix is None else f"{prefix}/src/lingxingapi/"
            if not directory and name.startswith(base):
                actual.add(name.removeprefix(base))

        try:
            if kind == "wheel":
                with zipfile.ZipFile(path) as wheel:
                    for item in wheel.infolist():
                        mode = stat.S_IFMT(item.external_attr >> 16)
                        expected_mode = stat.S_IFDIR if item.is_dir() else stat.S_IFREG
                        if mode not in (0, expected_mode):
                            issues.append(f"DIST: invalid wheel member {item.filename}")
                        else:
                            check_member(item.filename, item.is_dir(), None)
            else:
                with tarfile.open(path, "r:gz") as archive:
                    prefix = path.name.removesuffix(".tar.gz")
                    if not re.fullmatch(r"lingxingapi-[\w.+-]+", prefix):
                        issues.append("DIST: invalid sdist")
                    for member in archive:
                        if member.isfile() and member.name == f"{prefix}/setup.cfg":
                            if member.name in seen:
                                issues.append(f"DIST: duplicate sdist member {member.name}")
                            seen.add(member.name)
                            with archive.extractfile(member) as stream:
                                if not valid_setup_cfg(stream.read()):
                                    issues.append("DIST: invalid sdist setup.cfg")
                        elif member.isfile() or member.isdir():
                            check_member(member.name, member.isdir(), prefix)
                        else:
                            issues.append(f"DIST: invalid sdist member {member.name}")
        except (OSError, EOFError, tarfile.TarError, zipfile.BadZipFile):
            issues.append(f"DIST: cannot read {path.name}")
            return
        for name in sorted(expected - actual):
            issues.append(f"DIST: missing {kind} SDK file {name}")
        for name in sorted(actual - expected):
            issues.append(f"DIST: extra {kind} SDK file {name}")

    for path in paths:
        check_archive(path)
    return issues
