"""Generate a small, static map of Python modules and public symbols.

This tool parses source with ``ast`` and never imports or executes the target code. The map is
an inventory aid, not a complete call graph or a correctness proof.
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

TAG_PATTERN = re.compile(r"\[([A-Z][A-Z0-9_-]*)\]")
SKIP_DIRECTORIES = {".git", ".venv", "__pycache__", "node_modules"}


@dataclass
class Symbol:
    name: str
    kind: str
    line: int
    end_line: int | None = None
    tags: list[str] = field(default_factory=list)
    has_docstring: bool = False
    argument_annotations: int = 0
    argument_count: int = 0
    has_return_annotation: bool = False
    calls: list[str] = field(default_factory=list)


@dataclass
class ModuleMap:
    path: Path
    tags: list[str] = field(default_factory=list)
    imports: list[str] = field(default_factory=list)
    symbols: list[Symbol] = field(default_factory=list)
    parse_error: str | None = None


def _tags(text: str | None) -> list[str]:
    if not text:
        return []
    return list(dict.fromkeys(TAG_PATTERN.findall(text)))


def _dotted_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        parent = _dotted_name(node.value)
        return f"{parent}.{node.attr}" if parent else node.attr
    return ""


class _CallCollector(ast.NodeVisitor):
    def __init__(self) -> None:
        self.names: set[str] = set()

    def visit_Call(self, node: ast.Call) -> None:
        name = _dotted_name(node.func)
        if name:
            self.names.add(name)
        self.generic_visit(node)


def _arguments(node: ast.FunctionDef | ast.AsyncFunctionDef) -> tuple[int, int]:
    arguments = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
    annotated = sum(argument.annotation is not None for argument in arguments)
    if node.args.vararg and node.args.vararg.annotation is not None:
        annotated += 1
        arguments.append(node.args.vararg)
    if node.args.kwarg and node.args.kwarg.annotation is not None:
        annotated += 1
        arguments.append(node.args.kwarg)
    return annotated, len(arguments)


def _function_symbol(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    name: str,
) -> Symbol:
    annotated, count = _arguments(node)
    calls = _CallCollector()
    calls.visit(node)
    return Symbol(
        name=name,
        kind="async function" if isinstance(node, ast.AsyncFunctionDef) else "function",
        line=node.lineno,
        end_line=getattr(node, "end_lineno", None),
        tags=_tags(ast.get_docstring(node, clean=False)),
        has_docstring=ast.get_docstring(node) is not None,
        argument_annotations=annotated,
        argument_count=count,
        has_return_annotation=node.returns is not None,
        calls=sorted(calls.names),
    )


def _collect_symbols(body: list[ast.stmt], prefix: str = "") -> list[Symbol]:
    symbols: list[Symbol] = []
    for node in body:
        if isinstance(node, ast.ClassDef):
            symbols.append(
                Symbol(
                    name=f"{prefix}{node.name}",
                    kind="class",
                    line=node.lineno,
                    end_line=getattr(node, "end_lineno", None),
                    tags=_tags(ast.get_docstring(node, clean=False)),
                    has_docstring=ast.get_docstring(node) is not None,
                )
            )
            symbols.extend(_collect_symbols(node.body, f"{prefix}{node.name}."))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            symbols.append(_function_symbol(node, f"{prefix}{node.name}"))
    return symbols


def _imports(tree: ast.Module) -> list[str]:
    names: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            names.update(f"{module}.{alias.name}" for alias in node.names)
    return sorted(names)


def inspect_file(path: Path, root: Path) -> ModuleMap:
    relative_path = path.relative_to(root)
    try:
        source = path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as error:
        return ModuleMap(
            path=relative_path,
            parse_error=f"line {error.lineno}: {error.msg}",
        )

    module_docstring = ast.get_docstring(tree, clean=False)
    return ModuleMap(
        path=relative_path,
        tags=_tags(module_docstring),
        imports=_imports(tree),
        symbols=_collect_symbols(tree.body),
    )


def python_files(root: Path) -> list[Path]:
    return sorted(
        path
        for path in root.rglob("*.py")
        if not any(part in SKIP_DIRECTORIES for part in path.parts)
    )


def _format_symbol(symbol: Symbol) -> list[str]:
    lines = [f"### `{symbol.name}`", f"- kind: {symbol.kind}", f"- line: {symbol.line}"]
    if symbol.end_line and symbol.end_line != symbol.line:
        lines.append(f"- span: {symbol.end_line - symbol.line + 1} lines")
    if symbol.tags:
        lines.append(f"- tags: {', '.join(symbol.tags)}")
    lines.append(f"- docstring: {'yes' if symbol.has_docstring else 'no'}")
    if symbol.kind in {"function", "async function"}:
        lines.append(
            "- annotations: "
            f"{symbol.argument_annotations}/{symbol.argument_count} arguments, "
            f"return {'yes' if symbol.has_return_annotation else 'no'}"
        )
        lines.append(
            f"- calls detected: {', '.join(symbol.calls) if symbol.calls else 'none'}"
        )
    return lines


def render_markdown(root: Path, modules: list[ModuleMap]) -> str:
    lines = [
        "# Code Map",
        "",
        f"Generated from `{root}`.",
        "",
        "> Static inventory only. Calls are syntactically detected and may be incomplete; this",
        "> report is not a correctness proof or a complete runtime call graph.",
        "",
    ]
    for module in modules:
        lines.extend([f"## `{module.path.as_posix()}`", ""])
        if module.parse_error:
            lines.extend([f"- parse error: {module.parse_error}", ""])
            continue
        lines.append(f"- module tags: {', '.join(module.tags) if module.tags else 'none'}")
        lines.append(f"- imports: {', '.join(module.imports) if module.imports else 'none'}")
        lines.append("")
        if not module.symbols:
            lines.extend(["No classes or functions detected.", ""])
            continue
        for symbol in module.symbols:
            lines.extend(_format_symbol(symbol))
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--src", type=Path, required=True, help="directory containing Python source"
    )
    parser.add_argument("--output", type=Path, help="write Markdown to this file instead of stdout")
    args = parser.parse_args()

    root = args.src.resolve()
    if not root.is_dir():
        parser.error(f"source directory does not exist: {root}")

    modules = [inspect_file(path, root) for path in python_files(root)]
    report = render_markdown(root, modules)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")

    return 1 if any(module.parse_error for module in modules) else 0


if __name__ == "__main__":
    sys.exit(main())
