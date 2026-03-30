from __future__ import annotations

import argparse
import glob
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import pathspec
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
    detail: str | None = None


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
        ("function", "(declaration declarator: (function_declarator declarator: (identifier) @symbol.name) @symbol.definition)"),
        ("function", "(declaration declarator: (pointer_declarator declarator: (function_declarator declarator: (identifier) @symbol.name) @symbol.definition))"),
        ("variable", "(init_declarator declarator: (identifier) @symbol.name) @symbol.definition"),
        ("type", "(type_definition declarator: (type_identifier) @symbol.name) @symbol.definition"),
        ("type", "(struct_specifier name: (type_identifier) @symbol.name) @symbol.definition"),
        ("type", "(enum_specifier name: (type_identifier) @symbol.name) @symbol.definition"),
    ],
    "cpp": [
        ("function", "(function_definition declarator: (function_declarator declarator: (identifier) @symbol.name)) @symbol.definition"),
        ("function", "(declaration declarator: (function_declarator declarator: (identifier) @symbol.name) @symbol.definition)"),
        ("function", "(declaration declarator: (pointer_declarator declarator: (function_declarator declarator: (identifier) @symbol.name) @symbol.definition))"),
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
GIT_REPO_CACHE: dict[Path, Path | None] = {}
GITIGNORE_SPEC_CACHE: dict[Path, pathspec.GitIgnoreSpec | None] = {}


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


def find_git_repo_root(path: Path) -> Path | None:
    directory = path if path.is_dir() else path.parent
    directory = directory.resolve()
    current = directory

    while True:
        if current in GIT_REPO_CACHE:
            return GIT_REPO_CACHE[current]

        if (current / ".git").exists():
            GIT_REPO_CACHE[directory] = current
            return current

        parent = current.parent
        if parent == current:
            GIT_REPO_CACHE[directory] = None
            return None
        current = parent


def get_gitignore_spec(ignore_file: Path) -> pathspec.GitIgnoreSpec | None:
    ignore_file = ignore_file.resolve()
    if ignore_file in GITIGNORE_SPEC_CACHE:
        return GITIGNORE_SPEC_CACHE[ignore_file]

    if not ignore_file.is_file():
        GITIGNORE_SPEC_CACHE[ignore_file] = None
        return None

    lines = ignore_file.read_text(encoding="utf-8", errors="ignore").splitlines()
    spec = pathspec.GitIgnoreSpec.from_lines(lines)
    GITIGNORE_SPEC_CACHE[ignore_file] = spec
    return spec


def is_gitignored(path: Path) -> bool:
    resolved = path.resolve()
    repo_root = find_git_repo_root(resolved)
    if repo_root is None:
        return False

    include: bool | None = None

    info_exclude = repo_root / ".git" / "info" / "exclude"
    info_spec = get_gitignore_spec(info_exclude)
    if info_spec is not None:
        result = info_spec.check_file(resolved.relative_to(repo_root).as_posix())
        if result.include is not None:
            include = result.include

    target_dir = resolved.parent
    directories = [repo_root]
    current = repo_root
    for part in target_dir.relative_to(repo_root).parts:
        current = current / part
        directories.append(current)

    for current in directories:
        ignore_file = current / ".gitignore"
        spec = get_gitignore_spec(ignore_file)
        if spec is not None:
            result = spec.check_file(resolved.relative_to(current).as_posix())
            if result.include is not None:
                include = result.include

    return include is True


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
                if is_gitignored(path):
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


def is_top_level_for_language(node, language_name: str) -> bool:
    current = node.parent
    while current is not None:
        node_type = current.type
        if node_type in ROOT_NODE_TYPES:
            return True
        if language_name in {"c", "cpp"}:
            if node_type == "namespace_definition":
                current = current.parent
                continue
            if node_type == "declaration_list" and current.parent is not None and current.parent.type == "namespace_definition":
                current = current.parent
                continue
        if node_type in BLOCKING_ANCESTOR_TYPES:
            return False
        current = current.parent
    return False


def node_text(source: bytes, node) -> str:
    return source[node.start_byte : node.end_byte].decode("utf-8", "ignore")


def compact_text(text: str) -> str:
    return " ".join(text.replace("\n", " ").split())


def clean_detail(detail: str | None) -> str | None:
    if detail is None:
        return None
    normalized = compact_text(detail).strip().rstrip(";")
    return normalized or None


def find_ancestor(node, node_types: set[str]):
    current = node
    while current is not None:
        if current.type in node_types:
            return current
        current = current.parent
    return None


def first_child_of_type(node, node_type: str):
    for child in node.children:
        if child.type == node_type:
            return child
    return None


def extract_typescript_detail(kind: str, definition, name_node, source: bytes) -> str | None:
    if kind == "variable":
        annotation = first_child_of_type(definition, "type_annotation")
        if annotation is None:
            return None
        return clean_detail(node_text(source, annotation).removeprefix(":"))

    if kind == "function":
        parameters = first_child_of_type(definition, "formal_parameters")
        return_annotation = first_child_of_type(definition, "type_annotation")
        if parameters is None and return_annotation is None:
            return None
        detail = node_text(source, parameters) if parameters is not None else "()"
        if return_annotation is not None:
            return_type = clean_detail(node_text(source, return_annotation).removeprefix(":"))
            if return_type:
                detail = f"{detail}: {return_type}"
        return clean_detail(detail)

    if kind == "type":
        if definition.type == "type_alias_declaration":
            text = node_text(source, definition).rstrip(";")
            equals_index = text.find("=")
            if equals_index != -1:
                return clean_detail(text[equals_index + 1 :])
        if definition.type == "interface_declaration":
            return "interface"
        if definition.type == "class_declaration":
            return "class"

    return None


def extract_c_family_detail(kind: str, definition, name_node, source: bytes) -> str | None:
    declaration = find_ancestor(definition, {"declaration", "function_definition", "type_definition"})

    if kind == "variable":
        if declaration is None:
            return None
        return clean_detail(source[declaration.start_byte : name_node.start_byte].decode("utf-8", "ignore"))

    if kind == "function":
        if declaration is None:
            return None
        signature = find_ancestor(name_node, {"function_declarator"})
        prefix = clean_detail(source[declaration.start_byte : name_node.start_byte].decode("utf-8", "ignore")) or ""
        suffix = ""
        if signature is not None:
            suffix = clean_detail(source[name_node.end_byte : signature.end_byte].decode("utf-8", "ignore")) or ""
        if prefix and suffix:
            separator = " " if prefix[-1].isalnum() and suffix.startswith("(") else ""
            return clean_detail(f"{prefix}{separator}{suffix}")
        return clean_detail(prefix or suffix)

    if kind == "type":
        if definition.type in {"class_specifier", "struct_specifier", "enum_specifier"}:
            return definition.type.removesuffix("_specifier")
        if definition.type == "type_definition":
            return clean_detail(source[definition.start_byte : name_node.start_byte].decode("utf-8", "ignore"))

    return None


def extract_detail(language_name: str, kind: str, definition, name_node, source: bytes) -> str | None:
    if language_name in {"typescript", "tsx"}:
        return extract_typescript_detail(kind, definition, name_node, source)
    if language_name in {"c", "cpp"}:
        return extract_c_family_detail(kind, definition, name_node, source)
    return None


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
        if not is_top_level_for_language(definition, language_name):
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
            detail = extract_detail(language_name, kind, definition, name_node, source)
            found.append(
                Symbol(
                    path=path,
                    line=line,
                    name=name,
                    kind=kind,
                    language=language_name,
                    detail=detail,
                )
            )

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
        suffix = f" :: {symbol.detail}" if symbol.detail else ""
        print(f"{line}:{symbol.name}{suffix}")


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
