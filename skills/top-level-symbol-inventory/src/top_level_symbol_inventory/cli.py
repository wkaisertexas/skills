from __future__ import annotations

import argparse
import glob
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import tree_sitter_bash
import tree_sitter_c
import tree_sitter_cpp
import tree_sitter_go
import tree_sitter_javascript
import tree_sitter_python
import tree_sitter_rust
import tree_sitter_typescript
from tree_sitter import Language, Parser, Query, QueryCursor


ROOT_NODE_TYPES = {"module", "program", "source_file", "translation_unit"}
BLOCKING_ANCESTOR_TYPES = {
    "block",
    "statement_block",
    "class_body",
    "class_definition",
    "class_declaration",
    "function_definition",
    "function_declaration",
    "method_definition",
    "method_declaration",
    "lambda",
    "lambda_expression",
    "arrow_function",
    "compound_statement",
    "declaration_list",
    "namespace_definition",
    "enum_body",
    "field_declaration_list",
    "object",
    "dictionary",
    "array",
    "call_expression",
}
LANGUAGE_BY_SUFFIX = {
    ".py": "python",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".jsx": "jsx",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".go": "go",
    ".rs": "rust",
    ".sh": "bash",
    ".bash": "bash",
    ".zsh": "bash",
    ".c": "c",
    ".h": "c",
    ".cc": "cpp",
    ".cpp": "cpp",
    ".cxx": "cpp",
    ".hh": "cpp",
    ".hpp": "cpp",
    ".hxx": "cpp",
}
LANGUAGE_BUILDERS = {
    "python": tree_sitter_python.language,
    "javascript": tree_sitter_javascript.language,
    "jsx": tree_sitter_javascript.language,
    "typescript": tree_sitter_typescript.language_typescript,
    "tsx": tree_sitter_typescript.language_tsx,
    "go": tree_sitter_go.language,
    "rust": tree_sitter_rust.language,
    "bash": tree_sitter_bash.language,
    "c": tree_sitter_c.language,
    "cpp": tree_sitter_cpp.language,
}
DEFAULT_IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    "coverage",
    ".next",
    ".turbo",
    ".mypy_cache",
    ".pytest_cache",
    "__pycache__",
    "target",
}
PURPLE = "\033[35m"
GREEN = "\033[32m"
BOLD = "\033[1m"
RESET = "\033[0m"


@dataclass(frozen=True)
class Symbol:
    path: Path
    line: int
    name: str
    kind: str
    language: str


QUERY_PATTERNS: dict[str, list[tuple[str, str]]] = {
    "python": [
        ("function", "(function_definition name: (identifier) @symbol.name) @symbol.definition"),
        ("type", "(class_definition name: (identifier) @symbol.name) @symbol.definition"),
        ("variable", "(assignment left: (identifier) @symbol.name) @symbol.definition"),
    ],
    "javascript": [
        ("function", "(function_declaration name: (identifier) @symbol.name) @symbol.definition"),
        ("type", "(class_declaration name: (identifier) @symbol.name) @symbol.definition"),
        ("variable", "(variable_declarator name: (identifier) @symbol.name) @symbol.definition"),
    ],
    "jsx": [
        ("function", "(function_declaration name: (identifier) @symbol.name) @symbol.definition"),
        ("type", "(class_declaration name: (identifier) @symbol.name) @symbol.definition"),
        ("variable", "(variable_declarator name: (identifier) @symbol.name) @symbol.definition"),
    ],
    "typescript": [
        ("function", "(function_declaration name: (identifier) @symbol.name) @symbol.definition"),
        ("type", "(class_declaration name: (type_identifier) @symbol.name) @symbol.definition"),
        ("type", "(interface_declaration name: (type_identifier) @symbol.name) @symbol.definition"),
        ("type", "(type_alias_declaration name: (type_identifier) @symbol.name) @symbol.definition"),
        ("variable", "(variable_declarator name: (identifier) @symbol.name) @symbol.definition"),
    ],
    "tsx": [
        ("function", "(function_declaration name: (identifier) @symbol.name) @symbol.definition"),
        ("type", "(class_declaration name: (type_identifier) @symbol.name) @symbol.definition"),
        ("type", "(interface_declaration name: (type_identifier) @symbol.name) @symbol.definition"),
        ("type", "(type_alias_declaration name: (type_identifier) @symbol.name) @symbol.definition"),
        ("variable", "(variable_declarator name: (identifier) @symbol.name) @symbol.definition"),
    ],
    "go": [
        ("function", "(function_declaration name: (identifier) @symbol.name) @symbol.definition"),
        ("function", "(method_declaration name: (field_identifier) @symbol.name) @symbol.definition"),
        ("type", "(type_spec name: (type_identifier) @symbol.name) @symbol.definition"),
        ("variable", "(var_spec name: (identifier) @symbol.name) @symbol.definition"),
        ("variable", "(const_spec name: (identifier) @symbol.name) @symbol.definition"),
    ],
    "rust": [
        ("function", "(function_item name: (identifier) @symbol.name) @symbol.definition"),
        ("type", "(struct_item name: (type_identifier) @symbol.name) @symbol.definition"),
        ("type", "(enum_item name: (type_identifier) @symbol.name) @symbol.definition"),
        ("type", "(trait_item name: (type_identifier) @symbol.name) @symbol.definition"),
        ("type", "(type_item name: (type_identifier) @symbol.name) @symbol.definition"),
        ("variable", "(const_item name: (identifier) @symbol.name) @symbol.definition"),
        ("variable", "(static_item name: (identifier) @symbol.name) @symbol.definition"),
    ],
    "bash": [
        ("function", "(function_definition name: (word) @symbol.name) @symbol.definition"),
        ("variable", "(variable_assignment name: (variable_name) @symbol.name) @symbol.definition"),
    ],
    "c": [
        ("function", "(function_definition declarator: (function_declarator declarator: (identifier) @symbol.name)) @symbol.definition"),
        ("variable", "(init_declarator declarator: (identifier) @symbol.name) @symbol.definition"),
        ("type", "(type_definition declarator: (type_identifier) @symbol.name) @symbol.definition"),
        ("type", "(struct_specifier name: (type_identifier) @symbol.name) @symbol.definition"),
        ("type", "(enum_specifier name: (type_identifier) @symbol.name) @symbol.definition"),
    ],
    "cpp": [
        ("function", "(function_definition declarator: (function_declarator declarator: (identifier) @symbol.name)) @symbol.definition"),
        ("variable", "(init_declarator declarator: (identifier) @symbol.name) @symbol.definition"),
        ("type", "(type_definition declarator: (type_identifier) @symbol.name) @symbol.definition"),
        ("type", "(class_specifier name: (type_identifier) @symbol.name) @symbol.definition"),
        ("type", "(struct_specifier name: (type_identifier) @symbol.name) @symbol.definition"),
        ("type", "(enum_specifier name: (type_identifier) @symbol.name) @symbol.definition"),
    ],
}

QUERY_CACHE: dict[str, tuple[Query, list[str]]] = {}
LANGUAGE_CACHE: dict[str, Language] = {}
PARSER_CACHE: dict[str, Parser] = {}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="List top-level symbols across many languages to spot duplicate helpers."
    )
    parser.add_argument(
        "patterns",
        nargs="+",
        help='One or more glob patterns, for example "**/*.{py,ts,tsx}"',
    )
    parser.add_argument(
        "--kinds",
        default="function,variable,type",
        help="Comma-separated symbol kinds to include: function,variable,type",
    )
    parser.add_argument(
        "--hidden",
        action="store_true",
        help="Include hidden files and directories.",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable ANSI colors.",
    )
    parser.add_argument(
        "--ignore-dir",
        action="append",
        default=[],
        help="Additional directory name to skip. Repeat as needed.",
    )
    return parser.parse_args()


def brace_expand(pattern: str) -> list[str]:
    start = pattern.find("{")
    if start == -1:
        return [pattern]
    depth = 0
    end = -1
    for index in range(start, len(pattern)):
        char = pattern[index]
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                end = index
                break
    if end == -1:
        return [pattern]

    prefix = pattern[:start]
    suffix = pattern[end + 1 :]
    body = pattern[start + 1 : end]
    parts: list[str] = []
    current: list[str] = []
    depth = 0
    for char in body:
        if char == "," and depth == 0:
            parts.append("".join(current))
            current = []
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
        current.append(char)
    parts.append("".join(current))

    expanded: list[str] = []
    for part in parts:
        expanded.extend(brace_expand(f"{prefix}{part}{suffix}"))
    return expanded


def expand_pattern(pattern: str) -> str:
    return os.path.expandvars(os.path.expanduser(pattern))


def is_hidden(path: Path) -> bool:
    return any(part.startswith(".") for part in path.parts if part not in {".", ".."})


def should_skip(path: Path, include_hidden: bool, ignored_dirs: set[str]) -> bool:
    if not include_hidden and is_hidden(path):
        return True
    return any(part in ignored_dirs for part in path.parts[:-1])


def collect_files(patterns: list[str], include_hidden: bool, ignored_dirs: set[str]) -> list[Path]:
    matches: set[Path] = set()
    for raw_pattern in patterns:
        expanded_pattern = expand_pattern(raw_pattern)
        for pattern in brace_expand(expanded_pattern):
            for candidate in glob.glob(pattern, recursive=True, include_hidden=include_hidden):
                path = Path(candidate)
                if not path.is_file():
                    continue
                if should_skip(path, include_hidden, ignored_dirs):
                    continue
                matches.add(path)
    return sorted(matches)


def get_query(language_name: str) -> tuple[Query, list[str]] | None:
    if language_name in QUERY_CACHE:
        return QUERY_CACHE[language_name]

    patterns = QUERY_PATTERNS.get(language_name)
    if not patterns:
        return None

    language = LANGUAGE_CACHE.setdefault(language_name, Language(LANGUAGE_BUILDERS[language_name]()))
    source = "\n".join(pattern for _, pattern in patterns)
    query = Query(language, source)
    kinds = [kind for kind, _ in patterns]
    QUERY_CACHE[language_name] = (query, kinds)
    return query, kinds


def detect_language(path: Path) -> str | None:
    name = path.name.lower()
    if name.endswith(".d.ts"):
        return "typescript"
    for suffix in reversed(path.suffixes):
        language_name = LANGUAGE_BY_SUFFIX.get(suffix.lower())
        if language_name:
            return language_name
    return None


def is_top_level(node) -> bool:
    current = node.parent
    while current is not None:
        node_type = current.type
        if node_type in ROOT_NODE_TYPES:
            return True
        if node_type in BLOCKING_ANCESTOR_TYPES:
            return False
        current = current.parent
    return False


def node_text(source: bytes, node) -> str:
    return source[node.start_byte : node.end_byte].decode("utf-8", "ignore")


def iter_symbols(path: Path, requested_kinds: set[str]) -> list[Symbol]:
    language_name = detect_language(path)
    if language_name is None:
        return []

    compiled = get_query(language_name)
    if compiled is None:
        return []

    query, kinds = compiled
    try:
        source = path.read_bytes()
    except OSError:
        return []

    parser = PARSER_CACHE.setdefault(
        language_name,
        Parser(LANGUAGE_CACHE.setdefault(language_name, Language(LANGUAGE_BUILDERS[language_name]()))),
    )
    tree = parser.parse(source)
    cursor = QueryCursor(query)

    found: list[Symbol] = []
    seen: set[tuple[int, str, str]] = set()

    for pattern_index, captures in cursor.matches(tree.root_node):
        kind = kinds[pattern_index]
        if kind not in requested_kinds:
            continue
        definitions = captures.get("symbol.definition", [])
        names = captures.get("symbol.name", [])
        if not definitions or not names:
            continue
        definition = definitions[0]
        if not is_top_level(definition):
            continue
        for name_node in names:
            name = node_text(source, name_node).strip()
            if not name:
                continue
            line = name_node.start_point.row + 1
            key = (line, name, kind)
            if key in seen:
                continue
            seen.add(key)
            found.append(Symbol(path=path, line=line, name=name, kind=kind, language=language_name))

    return sorted(found, key=lambda item: (item.line, item.name))


def colorize(text: str, *codes: str, enabled: bool) -> str:
    if not enabled:
        return text
    return "".join(codes) + text + RESET


def print_symbols(symbols: list[Symbol], use_color: bool) -> None:
    current_path: Path | None = None
    for symbol in symbols:
        if symbol.path != current_path:
            if current_path is not None:
                print()
            current_path = symbol.path
            print(colorize(str(symbol.path), BOLD, PURPLE, enabled=use_color))
        line = colorize(str(symbol.line), GREEN, enabled=use_color)
        print(f"{line}:{symbol.name}")


def main() -> int:
    args = parse_args()
    requested_kinds = {kind.strip() for kind in args.kinds.split(",") if kind.strip()}
    invalid_kinds = requested_kinds - {"function", "variable", "type"}
    if invalid_kinds:
        print(
            f"unsupported kind(s): {', '.join(sorted(invalid_kinds))}",
            file=sys.stderr,
        )
        return 2

    ignored_dirs = DEFAULT_IGNORED_DIRS | set(args.ignore_dir)
    files = collect_files(args.patterns, include_hidden=args.hidden, ignored_dirs=ignored_dirs)
    if not files:
        expanded = ", ".join(expand_pattern(pattern) for pattern in args.patterns)
        print(f"no files matched: {expanded}", file=sys.stderr)
        return 1

    all_symbols: list[Symbol] = []
    for path in files:
        all_symbols.extend(iter_symbols(path, requested_kinds))

    if not all_symbols:
        print("matched files, but found no supported top-level symbols", file=sys.stderr)
        return 1

    print_symbols(all_symbols, use_color=not args.no_color)
    return 0
