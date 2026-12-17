"""按公开规范扫描有离线证据的接口；不加载凭据或私有原文。"""

from __future__ import annotations

import argparse
import ast
import hashlib
import importlib
import inspect
import json
import re
import subprocess
import sys
import textwrap
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path
from types import MappingProxyType
from typing import get_args, get_type_hints

ROOT = Path(__file__).parents[1]

EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
GATES = {
    Path("scripts/check_project_rules.py"),
    Path("tests/test_project_rules.py"),
    Path("tests/support/source_semantics.py"),
    Path("tests/support/source_checks.py"),
    Path("tests/support/hygiene_checks.py"),
}


def _check_registry_bindings(node: ast.AST, declaration: ast.Name) -> None:
    """拒绝模块作用域内除声明目标外的注册表绑定和删除。"""
    if node is declaration:
        return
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


def _load_api_modules(root: Path) -> dict[str, str]:
    """仅解析被检树的注册声明，不执行 SDK 代码。"""
    from support.hygiene_checks import linked

    relative = Path("src/lingxingapi/api.py")
    if root.is_symlink() or linked(root, relative) or not (root / relative).is_file():
        raise ValueError("missing or linked api.py")
    tree = ast.parse((root / relative).read_text(encoding="utf-8"))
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
    modules = {}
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


def fixture_inventory(
    root: Path, issues: list[str], modules: dict[str, str]
) -> tuple[set[str], dict[str, object]]:
    from response_contract import load_json_bytes
    from support.hygiene_checks import linked

    manifests = {}
    envelopes = {}
    sources = {
        "local_raw": 0,
        "lingxing_official_example_adapted_offline": 0,
        "manifest_inherited": 0,
        "undetermined": 0,
    }
    declared = set()
    legacy = other = entries = 0
    for path in sorted((root / "tests/fixtures").rglob("*.json")):
        relative = path.relative_to(root)
        if linked(root, relative):
            issues.append(f"{relative}: SYMLINK")
            continue
        try:
            data = path.read_bytes()
            value = load_json_bytes(data)
        except (AssertionError, ValueError, OSError, RecursionError):
            issues.append(f"{relative}: FIXTURE invalid JSON")
            continue
        if re.search(
            rb'"endpoint"\s*:\s*"([a-z]+\.[A-Za-z][A-Za-z_0-9]*)"', data[:16384]
        ):
            legacy += 1
        if isinstance(value, dict) and isinstance(value.get("samples"), list):
            manifests[relative] = value
        elif isinstance(value, dict) and "response" in value and "endpoint" in value:
            envelopes[relative] = (
                value["endpoint"],
                value.get("source"),
                hashlib.sha256(data).hexdigest(),
            )
        else:
            other += 1
        if isinstance(value, dict) and "endpoint" in value:
            if isinstance(value["endpoint"], str):
                declared.add(value["endpoint"])
            else:
                issues.append(f"{relative}: FIXTURE invalid endpoint")
    inherited = defaultdict(set)
    for path, manifest in manifests.items():
        entries += len(manifest["samples"])
        for row in manifest["samples"]:
            if not isinstance(row, dict):
                issues.append(f"{path}: FIXTURE invalid sample")
                continue
            fixture = row.get("fixture")
            sha = row.get("sha256")
            if isinstance(fixture, dict):
                sha = fixture.get("sha256")
                fixture = fixture.get("path")
            if not isinstance(fixture, str):
                issues.append(f"{path}: FIXTURE missing path")
                continue
            target = Path(fixture)
            if target.parts[:2] != ("tests", "fixtures"):
                target = path.parent / target
            if target not in envelopes:
                issues.append(f"{path}: FIXTURE missing envelope {target}")
                continue
            endpoint = row.get("endpoint", manifest.get("endpoint"))
            if isinstance(endpoint, str):
                declared.add(endpoint)
            actual, _, digest = envelopes[target]
            source = row.get("source", manifest.get("source"))
            if (
                endpoint == actual
                and sha == digest
                and source in ("local_raw", "lingxing_official_example_adapted_offline")
            ):
                inherited[target].add(source)
    endpoints = set()
    for path, (endpoint, source, _) in envelopes.items():
        if isinstance(endpoint, str):
            endpoints.add(endpoint)
        if source in ("local_raw", "lingxing_official_example_adapted_offline"):
            sources[source] += 1
        elif source is None and len(inherited[path]) == 1:
            sources["manifest_inherited"] += 1
        else:
            sources["undetermined"] += 1
    for endpoint in sorted(declared):
        module, _, name = endpoint.partition(".")
        if module in modules and name and not name.startswith("_"):
            api = importlib.import_module(f"lingxingapi.{module}.api")
            owner = getattr(api, modules[module], None)
            if owner and callable(vars(owner).get(name)):
                continue
        issues.append(f"FIXTURE unknown endpoint {endpoint}")
        endpoints.discard(endpoint)
    return endpoints, {
        "manifest_files": len(manifests),
        "manifest_entries": entries,
        "envelope_files": len(envelopes),
        "other_json_files": other,
        "legacy_fixture_hits": legacy,
        "source_breakdown": sources,
    }


def registered_scope(
    root: Path = ROOT,
) -> tuple[list[Callable[..., object]], set[type], int]:
    from support.hygiene_checks import _source_links

    if root.is_symlink() or _source_links(root):
        raise ValueError("linked source")
    modules = _load_api_modules(root)
    issues = []
    endpoints, counts = fixture_inventory(root, issues, modules)
    if issues:
        raise ValueError(issues)
    methods, models = _resolve(endpoints, modules)
    return methods, models, counts["envelope_files"]


def _resolve(endpoints: set[str], modules: dict[str, str]) -> tuple[list[Callable[..., object]], set[type]]:
    from pydantic import BaseModel

    methods: dict[str, Callable[..., object]] = {}
    models: set[type[BaseModel]] = set()
    business_prefixes = tuple(
        f"lingxingapi.{module}." for module in modules
    )

    def visit(annotation: object) -> None:
        if isinstance(annotation, type) and issubclass(annotation, BaseModel):
            if annotation in models:
                return
            models.add(annotation)
            for parent in annotation.__mro__[1:]:
                if issubclass(parent, BaseModel):
                    visit(parent)
            for field in annotation.model_fields.values():
                visit(field.annotation)
            if annotation.__module__.startswith(business_prefixes):
                namespace = vars(importlib.import_module(annotation.__module__))
                source = ast.parse(textwrap.dedent(inspect.getsource(annotation)))
                for node in ast.walk(source):
                    candidate = None
                    if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                        candidate = namespace.get(node.id)
                    elif isinstance(node, ast.Attribute) and isinstance(
                        node.value, ast.Name
                    ):
                        owner = namespace.get(node.value.id)
                        if inspect.ismodule(owner):
                            candidate = getattr(owner, node.attr, None)
                    if isinstance(candidate, type) and issubclass(candidate, BaseModel):
                        visit(candidate)
        for argument in get_args(annotation):
            visit(argument)

    for endpoint in sorted(endpoints):
        module, name = endpoint.split(".")
        api = importlib.import_module(f"lingxingapi.{module}.api")
        method = getattr(getattr(api, modules[module]), name)
        methods[endpoint] = method
        visit(get_type_hints(method)["return"])
        parameters = importlib.import_module(f"lingxingapi.{module}.param")
        for node in ast.walk(ast.parse(textwrap.dedent(inspect.getsource(method)))):
            if (
                isinstance(node, ast.Attribute)
                and isinstance(node.value, ast.Name)
                and node.value.id == "param"
            ):
                candidate = getattr(parameters, node.attr, None)
                if isinstance(candidate, type) and issubclass(candidate, BaseModel):
                    visit(candidate)
    business = {
        model for model in models if model.__module__.startswith(business_prefixes)
    }
    return list(methods.values()), business


def _sources(root: Path, unchanged: set[Path] | None = None) -> dict[Path, str]:
    from support.hygiene_checks import linked

    if not root.is_dir() or linked(root, Path("src/lingxingapi")):
        raise ValueError("missing or linked SDK directory")
    paths = {
        p.relative_to(root) for p in (root / "src/lingxingapi").rglob("*.py")
    } | GATES
    fixtures = Path("tests/fixtures")
    if root.is_symlink() or linked(root, fixtures):
        raise ValueError("linked snapshot")
    for folder, _, files in (root / fixtures).walk():
        for name in files:
            file = folder / name
            if file.is_symlink():
                raise ValueError(f"symlink {file.relative_to(root)}")
            if file.suffix == ".json":
                paths.add(file.relative_to(root))
    sources = {}
    for path in paths:
        if unchanged and path in unchanged:
            continue
        if linked(root, path):
            raise ValueError(f"symlink {path}")
        if (root / path).is_file():
            sources[path] = (root / path).read_text(encoding="utf-8")
    return sources


def _git_sources(
    root: Path, ref: str
) -> tuple[dict[Path, str], set[Path], dict[Path, Path]]:
    def git(*args: str) -> str:
        return subprocess.check_output(
            ["git", *args], cwd=root, stderr=subprocess.PIPE
        ).decode()

    if git("rev-parse", "--show-toplevel").strip() != str(root.resolve()):
        raise ValueError("not the repository root")
    if ref == EMPTY_TREE:
        git("cat-file", "-e", EMPTY_TREE)
        return {}, set(), {}
    sha = git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip()
    changes = iter(git("diff", "--name-status", "-M", "-z", sha, "--").split("\0")[:-1])
    renames = {}
    for status in changes:
        old = Path(next(changes))
        if status.startswith("R"):
            new = Path(next(changes))
            renames[new] = old

    # 只在基线与索引的 blob 相同且工作树无改动时省略样本内容。
    # 未跟踪文件和索引删除后重新创建的文件仍由实际目录清单发现。
    dirty = set(
        git("diff-files", "--name-only", "-z", "--", "tests/fixtures").split("\0")
    )
    clean = {}
    for entry in git("ls-files", "--stage", "-z", "--", "tests/fixtures").split("\0")[
        :-1
    ]:
        metadata, name = entry.split("\t", 1)
        _, oid, stage = metadata.split()
        if stage == "0" and name not in dirty:
            clean[name] = oid
    unchanged = set()
    blobs = {}
    for entry in git("ls-tree", "-r", "-z", sha).split("\0")[:-1]:
        metadata, name = entry.split("\t", 1)
        mode, _, oid = metadata.split()
        path = Path(name)
        sample = name.startswith("tests/fixtures/") and name.endswith(".json")
        if not (
            sample
            or path in GATES
            or (name.startswith("src/lingxingapi/") and name.endswith(".py"))
        ):
            continue
        if mode == "120000":
            raise ValueError(f"symlink {path}")
        if sample and clean.get(name) == oid:
            unchanged.add(path)
        else:
            blobs[path] = oid
    output = subprocess.check_output(
        ["git", "cat-file", "--batch"],
        cwd=root,
        stderr=subprocess.PIPE,
        input="".join(oid + "\n" for oid in blobs.values()).encode(),
    )
    sources = {}
    offset = 0
    for path in blobs:
        end = output.index(b"\n", offset)
        size = int(output[offset:end].split()[-1])
        sources[path] = output[end + 1 : end + 1 + size].decode()
        offset = end + size + 2
    return sources, unchanged, renames


def compare_sources(
    root: Path,
    baseline: Path | None,
    baseline_ref: str | None,
    docs_only: bool,
    example_gaps_only: bool,
    issues: list[str],
) -> tuple[list[str], str]:
    from support.source_checks import example_gap_issues, incremental_issues
    from support.source_semantics import documentation_only_changes

    compared = []
    docs_only = docs_only or example_gaps_only
    if baseline is None and baseline_ref is None:
        if docs_only:
            issues.append(
                "BASELINE: INPUT_ERROR 纯文档或空缺回补核查必须提供修改前源码"
            )
        return [], "none"
    try:
        if baseline_ref is not None:
            if baseline is not None:
                raise ValueError("mutually exclusive baselines")
            previous, unchanged, renames = _git_sources(root, baseline_ref)
            mode = (
                "empty_tree_initial_import"
                if baseline_ref == EMPTY_TREE
                else "git_commit"
            )
        else:
            unchanged, renames = set(), {}
            previous = _sources(baseline)
            mode = "directory"
        current = _sources(root, unchanged)
    except (OSError, SyntaxError, ValueError, subprocess.CalledProcessError) as error:
        issues.append(f"BASELINE: INPUT_ERROR {error}")
        return [], "input_error"
    for path in sorted(current.keys() | previous.keys()):
        if path.suffix == ".json":
            continue
        before = previous.get(path)
        source = current.get(path)
        if source is None:
            if docs_only and path not in GATES:
                issues.append(f"{path}: SEMANTICS 纯文档核查不允许删除 SDK 文件")
            continue
        if not docs_only or path in GATES or source == before:
            continue
        if before is None:
            issues.append(f"{path}: SEMANTICS 纯文档核查不允许新增 SDK 文件")
            continue
        compared.append(str(path))
        changes = documentation_only_changes(before, source)
        issues.extend(f"{path}: SEMANTICS {issue}" for issue in changes)
        if any(change.endswith(": invalid Python syntax") for change in changes):
            continue
        if example_gaps_only and path.name == "api.py":
            issues.extend(
                f"{path}: {issue}" for issue in example_gap_issues(before, source)
            )
    if baseline_ref != EMPTY_TREE:
        try:
            issues.extend(incremental_issues(previous, current, renames))
        except (SyntaxError, ValueError) as error:
            issues.append(f"BASELINE: INPUT_ERROR {error}")
            return compared, "input_error"
    return compared, mode


def scan_project(
    root: Path = ROOT,
    baseline: Path | None = None,
    baseline_ref: str | None = None,
    docs_only: bool = False,
    example_gaps_only: bool = False,
) -> dict[str, object]:
    """扫描有离线验收证据的范围；无公开样本的方法单列，基线用于可选源码对照，常规注解规范由 Ruff 检查。"""
    from support.hygiene_checks import hygiene_issues
    from support.source_checks import (
        SourceIndex, docstring_issues, model_source_issues, sdk_source_issues, validator_sources,
    )

    if example_gaps_only:
        docs_only = True
    root = root.resolve()
    compared, mode = [], "none"
    issues = hygiene_issues(root)

    def incomplete() -> dict[str, object]:
        return {
            "issues": sorted(issues),
            "baseline_mode": mode,
            "registered_scenes": 0,
            "registered_methods": 0,
            "methods": [],
            "models": [],
            "unconnected_methods": {},
            "annotation_check": "incomplete",
            "example_gap_check": "not_run",
            "documentation_only_files_compared": compared,
            "validator_cls_sources_checked": [],
        }

    if any(issue.endswith(": SYMLINK") for issue in issues):
        return incomplete()
    compared, mode = compare_sources(
        root, baseline, baseline_ref, docs_only, example_gaps_only, issues
    )

    try:
        modules = _load_api_modules(root)
    except (OSError, SyntaxError, ValueError, RecursionError):
        issues.append("MODULE_SCOPE: invalid or missing API_MODULES")
        return incomplete()
    paths = sorted((root / "src/lingxingapi").glob("*/api.py"))
    actual = {p.parent.name for p in paths if p.parent.name != "base"}
    expected = set(modules)
    if actual != expected:
        issues.append(
            f"MODULE_SCOPE: missing={sorted(expected - actual)} extra={sorted(actual - expected)}"
        )
        return incomplete()

    # SDK imports may fail after deletion. Keep the static comparison in JSON.
    try:
        from lingxingapi.base.route import Route
        from lingxingapi.api import API, API_MODULES

        properties = {
            name: prop for name, prop in inspect.getmembers(API)
            if not name.startswith("_") and isinstance(prop, property)
            and prop.fget is not None and prop.fset is None and prop.fdel is None
        }
        if (
            not isinstance(API_MODULES, MappingProxyType)
            or properties.keys() != modules.keys()
            or API_MODULES.keys() != modules.keys()
        ):
            issues.append("MODULE_SCOPE: API properties and registry differ")
            return incomplete()
        for name, class_name in modules.items():
            section = importlib.import_module(f"lingxingapi.{name}.api")
            cls = API_MODULES[name]
            valid_class = isinstance(cls, type) and getattr(section, class_name, None) is cls
            if valid_class:
                try:
                    valid_class = get_type_hints(properties[name].fget).get("return") is cls
                except (NameError, AttributeError, TypeError) as error:
                    issues.append(f"SDK_IMPORT: {type(error).__name__}")
                    return incomplete()
            if not valid_class:
                issues.append(f"MODULE_SCOPE: API.{name} class mismatch")
                return incomplete()

        for module in sorted(modules):
            routes = importlib.import_module(f"lingxingapi.{module}.route")
            for name, value in vars(routes).items():
                if name.isupper() and not name.startswith("_") and not isinstance(value, Route):
                    issues.append(f"{module}/route.py: ROUTE_TYPE {name} 必须为 Route 实例")

        registered, counts = fixture_inventory(root, issues, modules)
        methods, models = _resolve(registered, modules)
        from documentation_contract import (
            documentation_example,
            validate_output_structure,
        )
    except NameError:
        issues.append("SDK_IMPORT: NameError")
        return incomplete()
    except (ImportError, SyntaxError) as error:
        issues.append(
            f"SDK_IMPORT: {type(error).__name__} {getattr(error, 'name', None) or ''}".rstrip()
        )
        return incomplete()

    by_file = defaultdict(set)
    validator_paths = validator_sources(root)
    sources = {path.relative_to(root): path.read_text() for path in validator_paths}
    index = SourceIndex(sources)
    for path, source in sources.items():
        issues.extend(
            f"{path}:{issue}"
            for issue in sdk_source_issues(source, path, index)
        )
    resolved_root = ROOT.resolve()
    for model in models:
        source = Path(inspect.getfile(model)).resolve().relative_to(resolved_root)
        by_file[root / source].add(model.__name__)
    for path, names in sorted(by_file.items()):
        issues.extend(
            f"{path.relative_to(root)}:{issue}"
            for issue in model_source_issues(path.read_text(), names)
        )
    endpoints = set()
    for method in methods:
        module = method.__module__.split(".")[-2]
        endpoint = module + "." + method.__name__
        endpoints.add(endpoint)
        source = Path(inspect.getfile(method)).resolve().relative_to(resolved_root)
        signature = inspect.signature(method)
        parameters = tuple(name for name in signature.parameters if name != "self")
        return_model = get_type_hints(method)["return"]
        return_module = return_model.__module__.split(".")[-2]
        doc = inspect.getdoc(method) or ""
        issues.extend(
            f"{source}:{method.__name__}:{issue}"
            for issue in docstring_issues(
                doc,
                bool(parameters),
                parameters=parameters,
                return_model=f"{return_module}.schema.{return_model.__name__}",
            )
        )
        try:
            _, shown = documentation_example(method)
            validate_output_structure(shown, return_model)
        except (AssertionError, ValueError, TypeError, SyntaxError):
            issues.append(
                f"{source}:{method.__name__}: DOC_CONTRACT 公开调用、字段或输出类型不符；见对应文档测试"
            )
    unconnected = {}
    for path in paths:
        if path.parent.name == "base":
            continue
        names = [
            node.name
            for cls in ast.parse(path.read_text()).body
            if isinstance(cls, ast.ClassDef)
            for node in cls.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and not node.name.startswith("_")
        ]
        unconnected[path.parent.name] = [
            name for name in names if path.parent.name + "." + name not in endpoints
        ]
    return {
        **counts,
        "baseline_mode": mode,
        "registered_scenes": counts["envelope_files"],
        "registered_methods": len(methods),
        "methods": sorted(registered),
        "models": sorted(model.__module__ + "." + model.__name__ for model in models),
        "unconnected_methods": unconnected,
        "issues": sorted(issues),
        "annotation_check": "static_future_annotations",
        "documentation_only_files_compared": compared,
        "validator_cls_sources_checked": [
            str(path.relative_to(root)) for path in validator_paths
        ],
        "example_gap_check": "with_baseline"
        if example_gaps_only and mode in {"directory", "git_commit"}
        else "not_run",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--baseline-ref")
    parser.add_argument("--check-dist", type=Path)
    group.add_argument(
        "--baseline", type=Path, help="修改前的完整源码目录，按仓库相对路径保存"
    )
    parser.add_argument(
        "--docs-only",
        action="store_true",
        help="同时证明 SDK 仅注释/docstring 变化（需 --baseline 或 --baseline-ref）",
    )
    parser.add_argument("--json", action="store_true", help="输出完整机器可读清单")
    parser.add_argument(
        "--example-gaps-only",
        action="store_true",
        help="显式历史示例空缺回补任务：同时检查 SDK 仅文档变化及不覆盖已有非空值（需 --baseline 或 --baseline-ref）",
    )
    args = parser.parse_args()
    if args.check_dist is not None:
        sys.path.insert(0, str(ROOT / "tests"))
        from support.hygiene_checks import validate_dist_dir

        result = {"issues": validate_dist_dir(args.check_dist)}
    else:
        sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "src")]
        result = scan_project(
            baseline=args.baseline,
            baseline_ref=args.baseline_ref,
            docs_only=args.docs_only,
            example_gaps_only=args.example_gaps_only,
        )
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if "envelope_files" in result:
            print(
                f"基线 {result['baseline_mode']}，响应封套 {result['envelope_files']}，接口 {result['registered_methods']}，业务模型 {len(result['models'])}"
            )
            print(
                f"注解 {result['annotation_check']}，示例空缺 {result['example_gap_check']}"
            )
        print("\n".join(result["issues"]) or "PASS")
    return int(bool(result["issues"]))


if __name__ == "__main__":
    raise SystemExit(main())
