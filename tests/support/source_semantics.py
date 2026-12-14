"""Pure source checks for documentation edits and gradual annotation rules."""

from __future__ import annotations

import ast
from collections import Counter


def _parse(source: str, label: str) -> tuple[ast.Module | None, list[str]]:
    try:
        return ast.parse(source, type_comments=True), []
    except (SyntaxError, ValueError, TypeError, RecursionError):
        return None, [f"{label}: invalid Python syntax"]


def _dump(node: ast.AST) -> str:
    return ast.dump(node, include_attributes=False)


def _is_docstring(node: ast.stmt) -> bool:
    return (
        isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    )


def _without_documentation(tree: ast.Module) -> ast.Module:
    for node in ast.walk(tree):
        if isinstance(
            node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            if node.body and _is_docstring(node.body[0]):
                node.body = node.body[1:]

    # TypeIgnore.lineno is an AST field, unlike other location information.
    # Replace it with its owning statement's structural index so adding lines
    # is harmless, while moving an ignore onto another statement is detected.
    statements = [node for node in ast.walk(tree) if isinstance(node, ast.stmt)]
    for ignore in tree.type_ignores:
        owners = [
            (node.end_lineno - node.lineno, -index, index + 1)
            for index, node in enumerate(statements)
            if node.end_lineno is not None
            and node.lineno <= ignore.lineno <= node.end_lineno
        ]
        ignore.lineno = min(owners)[2] if owners else 0
    return tree


def _field_arguments(tree: ast.Module) -> list[str]:
    names = {"Field"}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            names.update(
                alias.asname or alias.name
                for alias in node.names
                if alias.name == "Field"
            )
    signatures = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if (
            isinstance(node.func, ast.Name)
            and node.func.id in names
            or isinstance(node.func, ast.Attribute)
            and node.func.attr == "Field"
        ):
            # The surrounding AST separately preserves the callee and field
            # target. This check retains every argument, unpacking and order.
            call = ast.Call(
                func=ast.Name(id="Field", ctx=ast.Load()),
                args=node.args,
                keywords=node.keywords,
            )
            signatures.append(_dump(call))
    return signatures


def documentation_only_changes(before: str, after: str) -> list[str]:
    """Compare complete ASTs except true docstrings and source positions.

    Type comments, ordinary string expressions, Field metadata, annotations,
    defaults, aliases and argument order remain part of the comparison. This
    is a conservative structural check; it does not execute either source.
    Diagnostics contain categories only, never source fragments or values.
    """
    old_tree, old_issues = _parse(before, "before")
    new_tree, new_issues = _parse(after, "after")
    if old_tree is None or new_tree is None:
        return old_issues + new_issues
    old_tree = _without_documentation(old_tree)
    new_tree = _without_documentation(new_tree)
    issues = []
    if _field_arguments(old_tree) != _field_arguments(new_tree):
        issues.append("Field arguments changed")
    if _dump(old_tree) != _dump(new_tree):
        issues.append("non-docstring Python AST changed")
    return issues


_Scope = tuple[tuple[str, str, int], ...]
_AnnotationKey = tuple[_Scope, str, str, int]


class _Annotations(ast.NodeVisitor):
    """Match declarations by named scope and target rather than line number."""

    def __init__(self) -> None:
        self.scope: _Scope = ()
        self.occurrences: Counter[tuple[_Scope, str, str]] = Counter()
        self.items: dict[_AnnotationKey, ast.expr] = {}

    def _record(self, kind: str, target: str, annotation: ast.expr | None) -> None:
        if annotation is not None:
            identity = (self.scope, kind, target)
            occurrence = self.occurrences[identity]
            self.occurrences[identity] += 1
            self.items[(*identity, occurrence)] = annotation

    def _definition(
        self, node: ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef
    ) -> None:
        previous = self.scope
        identity = (previous, type(node).__name__, node.name)
        occurrence = self.occurrences[identity]
        self.occurrences[identity] += 1
        self.scope = (*previous, (type(node).__name__, node.name, occurrence))
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            arguments = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
            if node.args.vararg is not None:
                arguments.append(node.args.vararg)
            if node.args.kwarg is not None:
                arguments.append(node.args.kwarg)
            for argument in arguments:
                self._record("argument", argument.arg, argument.annotation)
            self._record("return", "", node.returns)
        for statement in node.body:
            self.visit(statement)
        self.scope = previous

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._definition(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._definition(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._definition(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self._record("variable", _dump(node.target), node.annotation)


def _annotations(tree: ast.Module) -> dict[_AnnotationKey, ast.expr]:
    collector = _Annotations()
    collector.visit(tree)
    return collector.items


def _future_annotations(tree: ast.Module) -> tuple[bool, list[str]]:
    permitted: set[int] = set()
    body = tree.body[1:] if tree.body and _is_docstring(tree.body[0]) else tree.body
    for statement in body:
        if (
            not isinstance(statement, ast.ImportFrom)
            or statement.module != "__future__"
            or statement.level
        ):
            break
        permitted.add(id(statement))
    found = False
    issues = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.ImportFrom)
            and node.module == "__future__"
            and not node.level
            and any(alias.name == "annotations" for alias in node.names)
        ):
            if id(node) in permitted:
                found = True
            else:
                issues.append(
                    f"line {node.lineno}: misplaced future annotations import"
                )
    return found, issues


def _typing_names(tree: ast.Module) -> tuple[dict[str, str], set[str]]:
    names = {"Literal": "Literal", "Annotated": "Annotated"}
    modules = {"typing", "typing_extensions"}
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.ImportFrom)
            and node.module in {"typing", "typing_extensions"}
            and not node.level
        ):
            for alias in node.names:
                if alias.name in {"Literal", "Annotated"}:
                    names[alias.asname or alias.name] = alias.name
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name in {"typing", "typing_extensions"}:
                    modules.add(alias.asname or alias.name)
    return names, modules


def _has_quoted_type(node: ast.AST, names: dict[str, str], modules: set[str]) -> bool:
    if isinstance(node, ast.Constant):
        return isinstance(node.value, str)
    if isinstance(node, ast.Call):
        # A factory's arguments are runtime values, such as a constrained
        # string pattern or a NewType name, rather than annotation syntax.
        return _has_quoted_type(node.func, names, modules)
    if isinstance(node, ast.Subscript):
        name = None
        if isinstance(node.value, ast.Name):
            name = names.get(node.value.id)
        elif (
            isinstance(node.value, ast.Attribute)
            and isinstance(node.value.value, ast.Name)
            and node.value.value.id in modules
        ):
            name = node.value.attr
        if name == "Literal":
            return False
        if name == "Annotated":
            if isinstance(node.slice, ast.Tuple) and not node.slice.elts:
                return False
            inner = (
                node.slice.elts[0] if isinstance(node.slice, ast.Tuple) else node.slice
            )
            return _has_quoted_type(inner, names, modules)
    return any(
        _has_quoted_type(child, names, modules) for child in ast.iter_child_nodes(node)
    )


def annotation_issues(source: str, before: str | None = None) -> list[str]:
    """Check actual annotation expressions, optionally only changed declarations.

    Match unchanged annotations by named scopes, targets and occurrence, so
    comments and docstrings cannot trigger old annotation debt. Literal values
    and Annotated metadata are values; runtime bases and alias assignments are
    outside annotation expressions. Direct typing imports and aliases are
    recognized statically, without importing or executing the checked source.
    """
    tree, issues = _parse(source, "source")
    if tree is None:
        return issues
    previous: dict[_AnnotationKey, ast.expr] = {}
    previous_future = False
    if before is not None:
        old_tree, issues = _parse(before, "before")
        if old_tree is None:
            return issues
        previous = _annotations(old_tree)
        previous_future, _ = _future_annotations(old_tree)
    changed = [
        annotation
        for key, annotation in _annotations(tree).items()
        if key not in previous or _dump(annotation) != _dump(previous[key])
    ]
    future, issues = _future_annotations(tree)
    if changed and not future and not issues:
        issues.append("new or modified annotations require a future annotations import")
    elif previous_future and not future and not issues:
        issues.append("previously adopted future annotations import was removed")
    names, modules = _typing_names(tree)
    for annotation in changed:
        if _has_quoted_type(annotation, names, modules):
            issues.append(f"line {annotation.lineno}: quoted type expression")
    return issues
