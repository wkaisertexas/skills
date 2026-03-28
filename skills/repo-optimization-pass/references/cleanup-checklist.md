# Cleanup Checklist

## Table of Contents

- Cross-repo hygiene
- Linters and formatters
- Python
- C++
- ROS
- Bash
- Docker
- Markdown and docs

## Cross-repo Hygiene

- Normalize core docs to `README.md` rather than `README`, `readme.md`, or other variants.
- Standardize extension choices that should be consistent repo-wide, such as `.yaml` versus `.yml`.
- Add language identifiers to fenced Markdown code blocks when they are missing.
- Avoid mass renames or formatting churn unless the repository has a clear dominant convention.

## Linters and Formatters

- Use existing formatter and linter config first. If the repo already has config files or CI steps, run those tools before introducing anything new.
- Favor autofix-capable tools for the first pass.
- Useful tools to consider when they match the repo:
  - `clang-tidy` for C or C++ linting and safe mechanical fixes
  - `clang-format` for C or C++ formatting
  - `ruff format` for Python formatting
  - `ruff check --fix` for Python lint cleanup
  - `pyupgrade` for targeted Python modernizations
- Treat new tool adoption as a separate choice. If the repo does not already use a linter or formatter, suggest it before wiring it in.

## Python

- Replace brittle `os.path` patterns with `pathlib` when the change is clearly mechanical.
- Use `vermin` to sanity-check whether the documented minimum Python version matches actual code usage.
- Use `pyupgrade` selectively when the repo's target Python version is known.
- Avoid broad Python syntax upgrades if the supported runtime is unclear.

## C++

- Consider replacing include guards with `#pragma once` only if the repo already accepts that convention or the user explicitly wants it.
- Use formatter or linter-driven changes before hand-editing style issues.
- Prefer moving large inline definitions out of headers when that reduces compile noise and improves readability.

## ROS

- Check that each ROS package directory name matches the package name declared in `package.xml`.
- Normalize gtest naming to `test_<name>` when the repo wants that convention.
- For files defining `class ... : public rclcpp::Node`, prefer filenames ending in `_node` when the repo uses that pattern.
- Replace unnecessary `this->` prefixes on common `rclcpp::Node` helpers when the change is purely mechanical:
  - `create_subscription`
  - `create_publisher`
  - `get_clock`
  - `create_timer`
  - `get_logger`
  - `declare_parameter`
- Replace `rclcpp::Time(msg.header.stamp).seconds()` style conversions in place of manual `sec + nanosec * 1e-9` arithmetic.
- Replace `get_clock().now()` with `now()` when the surrounding API supports it.
- Replace `.set__field(...)` message builder syntax with direct assignment when the codebase has already standardized on assignment.
- Prefer a CMake toolchain configuration over repeated `--cmake-args` flags when the repo is formalizing build setup.
- Treat ROS-wide naming or CMake changes as higher impact than local mechanical fixes. Scope carefully.

## Bash

- Add `set -euo pipefail` to Bash scripts that are intended to fail fast and already assume strict mode compatibility.
- Ensure shell scripts have an appropriate shebang before making them executable.
- If the repository expects executable scripts, normalize permissions with a targeted pass such as `find . -name '*.sh' -exec chmod +x {} +`.
- Avoid changing permissions on files that are intentionally sourced rather than executed.

## Docker

- Add a `.dockerignore` if the repo builds Docker images without one, especially to avoid sending `.git` and other large local artifacts into the build context.
- Consider multi-stage or builder Dockerfiles to reduce final image size.
- Prefer read-only container filesystem settings for services when the runtime model supports it.
- Keep Docker cleanup changes separate from application behavior changes.

## Markdown and Docs

- Normalize headings, file casing, and fenced code block language tags.
- Keep repo instructions operational and current with the actual commands in the project.
- Avoid rewriting docs for style alone during an optimization pass unless the change also fixes accuracy or consistency.
