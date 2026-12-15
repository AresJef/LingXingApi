"""Pure source checks for documentation edits."""

from __future__ import annotations

import ast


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
