# Linters and Formatters

- Use existing formatter and linter config first. If the repo already has config files or CI steps, run those tools before introducing anything new.
- Favor autofix-capable tools for the first pass.
- Useful tools to consider when they match the repo:
  - `clang-tidy` for C or C++ linting and safe mechanical fixes
  - `clang-format` for C or C++ formatting
  - `ruff format` for Python formatting
  - `ruff check --fix` for Python lint cleanup
  - `pyupgrade` for targeted Python modernizations
- Treat new tool adoption as a separate choice. If the repo does not already use a linter or formatter, suggest it before wiring it in.
