---
name: top-level-symbol-inventory
description: Inventory top-level functions, variables, and type declarations across mixed-language repositories with a bundled tree-sitter script. Use when Codex needs to find duplicate helpers, cleanup candidates, or naming collisions across Python, JavaScript, JSX, TypeScript, TSX, Go, Rust, Bash, Zsh, C, and C++ files.
---

# Top Level Symbol Inventory

## Overview

Use this skill when a cleanup pass needs a fast symbol index before reading implementations. The bundled script prints ripgrep-style grouped output so duplicate helper names and suspicious one-off utilities stand out quickly.

## Workflow

1. Run [scripts/top_level_symbols.py](scripts/top_level_symbols.py) with one or more quoted glob patterns.
2. Start with the default kinds to survey the repo, then narrow with `--kinds function,variable` when looking for AI-generated helpers.
3. Read only the files that surface repeated or suspicious names before proposing deduplication edits.

## Usage

Use quoted patterns so `uv` receives the glob instead of the shell expanding it too early.

```bash
cd skills/top-level-symbol-inventory
uv run scripts/top_level_symbols.py "~/code/project/**/*.{py,ts,tsx,js}"
uv run top-level-symbols "**/*.py" --kinds function,variable
uv run top-level-symbols "src/**/*.{go,rs}" --ignore-dir vendor
uv run ty check
```

The script:

- resolves `~` and environment variables in globs before matching
- installs project dependencies through `uv`
- groups matches by file with purple headings
- prints `line:name` entries for top-level symbols and appends `:: type-or-signature` when reliable type info is available
- skips files ignored by the Git repo that contains each matched path
- skips common generated and dependency directories by default

## Decision Rules

- Use this tool as an index, not proof of duplication. Similar names still require reading the implementations.
- Prefer narrowing by subtree or language when the repo is large, then expand once the likely cleanup area is clear.
- Treat repeated helper names as a review queue for consolidation, shared utilities, or deletion.
