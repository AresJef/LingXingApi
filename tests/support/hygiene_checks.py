"""Public repository and distribution checks. Distribution checks need only Python."""

from __future__ import annotations

import ast
import json
import os
import re
import shlex
import stat
import subprocess
import tarfile
import zipfile
from collections import Counter
from html import unescape
from pathlib import Path
from urllib.parse import unquote, urlsplit

SKILLS = (
    "lingxing-read-only-api",
    "lingxing-write-api",
    "lingxing-schema-and-docs",
    "lingxing-redaction",
    "lingxing-review-and-ship",
)
EXCEPTIONS = ".agents/references/approved-exceptions.md"
REQUIRED = (
    "AGENTS.md",
    "orca.yaml",
    "scripts/orca_setup.sh",
    EXCEPTIONS,
    "docs/architecture.md",
    "docs/contributing.md",
    *(f".agents/skills/{skill}/SKILL.md" for skill in SKILLS),
)
TUNNEL_LINES = {
    '# client_keys=["/ho' + 'me/app/.ssh/id_ed25519"]',
    '# known_hosts="/ho' + 'me/app/.ssh/known_hosts"',
}
FBA_FILES = {
    f"tests/test_fba_{name}_documentation.py"
    for name in ("packing_group_boxes", "packing_groups", "placement_options")
}
FBA_LINE = (
    '@pytest.mark.parametrize("directory", ("tools/'
    'data_raw", "tools/'
    'data_pass", "tests/fixtures"))'
)
PRIVATE = re.compile(
    r"/(?:Users|home)/|[Cc]:[\\/]+[Uu]sers[\\/]+|Mac[\s_-]*mini|Mac[B]ook|Resilio[S]ync|lingxing-air[-]sync"
    r"|-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----",
    re.IGNORECASE,
)
TOKEN_FIELDS = ("access_token", "refresh_token")
CREDENTIAL_FIELDS = {"app_secret", *TOKEN_FIELDS}
TEST_TOKENS = {"offline-test", "unit-sdk-token", "refresh_token"}
CREDENTIAL = re.compile(
    r"""\b(?:authorization["']?\s*:\s*["']?bearer\s+|app_secret["']?\s*[:=]\s*["']?)"""
    r"""(?P<secret>[a-z0-9_./+=~-]{8,})"""
    # Quoted literals, bare hex and hyphenated values, excluding variable references.
    rf"""|\b(?:{'|'.join(TOKEN_FIELDS)})["']?\s*[:=]\s*"""
    r"""(?:["']|(?=[a-f0-9]{16,}\b)|(?=[a-z0-9_]+-[a-z0-9_]))"""
    r"""(?P<token>[a-z0-9_./+=~-]+)""",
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
        or any(part.casefold() == ".ds_store" for part in path.parts)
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
        return [Path(os.fsdecode(item)) for item in data.split(b"\0") if item]
    paths = []
    for directory, dirs, files in root.walk():
        dirs[:] = [
            name for name in dirs
            if name not in {".git", ".venv", "__pycache__", ".pytest_cache"}
        ]
        for name in dirs.copy():
            relative = (directory / name).relative_to(root)
            if forbidden(relative):
                dirs.remove(name)
                paths.append(relative)
        paths.extend((directory / name).relative_to(root) for name in files)
    return paths


def _annotated_credential(node: ast.AnnAssign) -> bool:
    if isinstance(node.target, ast.Name):
        field = node.target.id
    elif isinstance(node.target, ast.Attribute):
        field = node.target.attr
    else:
        return False
    field = field.casefold()
    if field not in CREDENTIAL_FIELDS:
        return False
    if not isinstance(node.value, ast.Constant) or not isinstance(node.value.value, str):
        return False
    value = node.value.value
    return (
        bool(value.strip())
        and not (field in TOKEN_FIELDS and value in TEST_TOKENS)
        and not PLACEHOLDER.fullmatch(value)
    )


def _annotation_spans(text: str, annotations: list[ast.expr]) -> list[tuple[int, int]]:
    """Convert AST UTF-8 byte columns to character offsets for regex matches."""
    if not annotations:
        return []
    starts = [0]
    starts.extend(match.end() for match in re.finditer(r"\r\n?|\n", text))
    starts.append(len(text))

    def offset(line: int, column: int) -> int:
        start = starts[line - 1]
        encoded = text[start:starts[line]].encode("utf-8")
        return start + len(encoded[:column].decode("utf-8"))

    spans = []
    for expr in annotations:
        if expr.end_lineno is None or expr.end_col_offset is None:
            continue
        start = offset(expr.lineno, expr.col_offset)
        end = offset(expr.end_lineno, expr.end_col_offset)
        spans.append((start, end))
    return spans


def _text_issues(relative: Path, text: str) -> list[str]:
    name = relative.as_posix()
    issues = []
    check_private_references = (
        relative.parts[0] in {"src", "scripts", "tests"} and relative.suffix == ".py"
    )
    credential_lines: set[int] = set()
    annotations: list[ast.expr] = []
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
            if isinstance(node, ast.AnnAssign) and _annotated_credential(node):
                credential_lines.add(node.lineno)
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
                "app_secret",
                *TOKEN_FIELDS,
            )
        ):
            return []
    # A JSON value can start on a different line from its key.
    spans = _annotation_spans(text, annotations)
    offset = 0
    number = 1
    for match in CREDENTIAL.finditer(text):
        token = match["token"]
        if token in TEST_TOKENS:
            continue
        if PLACEHOLDER.fullmatch(token or match["secret"]):
            continue
        # Only the value can be a mistaken type name. Keep credentials embedded
        # in annotation metadata and other matches on the same line visible.
        start, end = match.span("token" if token else "secret")
        if any(match.start() < left <= start and end <= right for left, right in spans):
            continue
        number += text.count("\n", offset, match.start())
        offset = match.start()
        credential_lines.add(number)
    allowed = Counter()
    if name == "src/lingxingapi/tunnel.py":
        allowed.update(TUNNEL_LINES)
    if name in FBA_FILES:
        allowed[FBA_LINE] = 1
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if allowed[stripped]:
            allowed[stripped] -= 1
            continue
        if PRIVATE.search(line) or number in credential_lines:
            issues.append(f"{name}:{number}: PRIVATE_TEXT")
        if check_private_references and re.search(r"tools/data_(?:raw|pass)", line):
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
_QUOTED = re.compile(r"""'(?:[^']|'')*'|"(?:[^"\\]|\\.)*" """.strip())
_KEY = re.compile(r"""([\w.-]+|"[\w.-]+"|'[\w.-]+'):(?:\s+(.*)|$)""")


def _yaml_content(line: str) -> str:
    """Strip a trailing comment outside quoted values."""
    index = 0
    while index < len(line):
        if line[index] == "#" and (not index or line[index - 1].isspace()):
            return line[:index].rstrip()
        if line[index] in "'\"" and (not index or line[index - 1] in " \t[{,"):
            quoted = _QUOTED.match(line, index)
            if quoted:
                index = quoted.end()
                continue
        index += 1
    return line.rstrip()


def _yaml_value(value: str, *, flow: bool = False) -> object:
    if not value:
        raise ValueError
    if value[0] in "'\"":
        if not _QUOTED.fullmatch(value):
            raise ValueError
        if value.startswith("'"):
            return value[1:-1].replace("''", "'")
        return json.loads(value)
    if value[0] in "[{":
        if not value.endswith("]" if value[0] == "[" else "}"):
            raise ValueError
        # Split flow entries only at commas outside quotes or nested collections.
        body = value[1:-1].strip()
        fields = []
        closing = []
        start = index = 0
        while index < len(body):
            quoted = _QUOTED.match(body, index)
            if quoted:
                index = quoted.end()
                continue
            if body[index] in "[{":
                closing.append("]" if body[index] == "[" else "}")
            elif body[index] in "]}":
                if not closing or closing.pop() != body[index]:
                    raise ValueError
            elif body[index] == "," and not closing:
                fields.append(body[start:index].strip())
                start = index + 1
            index += 1
        if closing:
            raise ValueError
        if body[start:].strip():
            fields.append(body[start:].strip())
        if value[0] == "[":
            return [_yaml_value(field, flow=True) for field in fields]
        mapping = {}
        for field in fields:
            key, raw = _yaml_pair(field)
            if key in mapping:
                raise ValueError
            mapping[key] = _yaml_value(raw, flow=True)
        return mapping
    if flow and any(ch in value for ch in "[]{},"):
        raise ValueError
    if value[0] in "]},!&*#|>@%`" or re.search(r":(?:\s|$)|^[-?](?:\s|$)", value):
        raise ValueError
    if re.fullmatch(
        r"null|~|true|false|yes|no|on|off|[-+]?(?:[0-9][0-9_]*(?:\.[0-9_]*)?|\.\d+)(?:e[+-]?\d+)?|[-+]?\.(?:inf|nan)|0[xob][0-9a-f_]+|\d{4}-\d\d-\d\d",
        value,
        re.IGNORECASE,
    ):
        # Only string values are accepted for the public fields.
        return None
    return value


def _yaml_pair(line: str) -> tuple[str, str]:
    match = _KEY.fullmatch(line)
    if not match:
        raise ValueError
    return match[1].strip("'\""), match[2] or ""


def _yaml_mapping(text: str) -> dict[str, object]:
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x84\x86-\x9f]", text):
        raise ValueError
    lines: list[str] = text.splitlines()
    index: int = 0

    def peek() -> tuple[int, str]:
        nonlocal index
        while index < len(lines):
            line = lines[index]
            if line.lstrip(" ").startswith("\t"):
                raise ValueError
            content = _yaml_content(line)
            if content:
                return len(content) - len(content.lstrip(" ")), content.lstrip(" ")
            index += 1
        return -1, ""

    def value(raw: str, indent: int) -> object:
        nonlocal index
        if not raw:
            child_depth, _ = peek()
            if child_depth <= indent:
                raise ValueError
            return block(child_depth)
        if raw not in {"|", ">", "|-", ">-"}:
            return _yaml_value(raw)

        values: list[str] = []
        width: int | None = None
        max_leading_spaces: int = 0
        while index < len(lines):
            part: str = lines[index]
            if part.lstrip(" ").startswith("\t"):
                raise ValueError
            spaces: int = len(part) - len(part.lstrip(" "))
            if part.strip():
                if spaces <= indent:
                    break
                if width is None:
                    if spaces < max_leading_spaces:
                        raise ValueError
                    width = spaces
                if spaces < width:
                    raise ValueError
            elif width is None:
                max_leading_spaces = max(max_leading_spaces, spaces)
            values.append(part[width:] if width else "")
            index += 1
        # Without content, the implicit indentation is one beyond the parent.
        if width is None and max_leading_spaces > indent + 1:
            raise ValueError
        separator: str = " " if raw.startswith(">") else "\n"
        return separator.join(values).rstrip("\n") + ("" if raw.endswith("-") else "\n")

    def block(indent: int, first: str = "") -> dict[str, object] | list[object]:
        nonlocal index
        mapping: dict[str, object] = {}
        sequence: list[object] = []
        while True:
            if first:
                line, first = first, ""
            else:
                depth, line = peek()
                if depth < indent:
                    break
                if depth != indent:
                    raise ValueError
                index += 1
            if line == "-" or line.startswith("- "):
                if mapping:
                    raise ValueError
                item: str = line[1:].lstrip(" ")
                if item.startswith("\t"):
                    raise ValueError
                if _KEY.fullmatch(item) or item == "-" or item.startswith("- "):
                    # The first key or dash fixes the column for sibling entries.
                    column: int = indent + len(line) - len(item)
                    sequence.append(block(column, item))
                else:
                    sequence.append(value(item, indent))
                continue
            key, raw = _yaml_pair(line)
            if sequence or key in mapping:
                raise ValueError
            mapping[key] = value(raw, indent)
        return sequence or mapping

    result = block(0)
    if not isinstance(result, dict):
        raise TypeError
    return result


def _shared_tools(config: object) -> bool:
    if isinstance(config, list):
        return any(_shared_tools(item) for item in config)
    if not isinstance(config, dict):
        return False
    for key, value in config.items():
        if key in {"sharedDirectories", "worktree.sharedDirectories"}:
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
        if path.is_absolute() or re.match(r"^[A-Za-z]:/", normalized):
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
    if name == "AGENTS.md" and len(text.splitlines()) > 150:
        return [f"{name}: over 150 lines"]
    if name == EXCEPTIONS and "tools/" in text:
        return [f"{name}: private reference"]
    if name != "orca.yaml" and not name.endswith("/SKILL.md"):
        return []
    try:
        if name == "orca.yaml":
            config = _yaml_mapping(text)
            setup = config["scripts"]["setup"]
            worktree = config.get("worktree", {})
            if (
                not isinstance(worktree, dict)
                or not isinstance(setup, str)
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
    except (RecursionError, ValueError, KeyError, TypeError, IndexError):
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
    for relative in sorted(inventory | required | documents):
        path = root / relative
        if forbidden(relative):
            issues.append(f"{relative}: FORBIDDEN_PATH")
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
    expected = {
        file.relative_to(sdk).as_posix()
        for file in sdk.rglob("*")
        if file.is_file() and file.suffix in {".py", ".pyi"}
    }
    if not expected:
        return ["DIST: missing SDK source files"]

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
