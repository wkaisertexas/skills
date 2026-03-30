---
name: repo-optimization-pass
description: Standardize and clean up an existing repository with a low-risk optimization pass before deeper refactors. Use when Codex is dropped into an unfamiliar codebase and needs to audit repo hygiene, naming, formatting, linters, file conventions, and mechanical cleanup opportunities across Python, C++, ROS, Bash, Docker, Markdown, or mixed-language repos.
---

# Repo Optimization Pass

## Overview

Use this skill to make a repository easier to own before attempting larger architectural or behavioral changes. Focus on low-risk standardization work that reduces entropy, improves consistency, and makes later refactors cheaper.

## Workflow

1. Build a repo profile before proposing edits.
   - Identify primary languages, build systems, test commands, container files, CI config, and existing formatter or linter config.
   - Inspect naming conventions already in use before changing anything.
   - Prefer the repo's existing standards over introducing new ones.

2. Choose passes that are both relevant and low risk.
   - Start with mechanical cleanups: formatting, naming normalization, file naming consistency, obvious helper replacements, and dead-simple API modernizations.
   - Skip speculative style churn that touches many lines without improving maintainability.
   - Do not add a new toolchain or repo-wide config unless the user asked for it or the repo already signals intent.

3. Execute changes in a reviewable order.
   - Apply formatter and linter autofixes first when they are already configured.
   - Apply language-specific mechanical refactors next.
   - Keep semantic changes out of scope unless they are required to complete the cleanup safely.
   - Batch edits by subsystem so diffs stay understandable.

4. Validate after each meaningful batch.
   - Re-run the relevant formatter, linter, build, or test command for the files you changed.
   - If the repo has no automated checks, use the narrowest available validation, such as syntax checks or targeted builds.
   - Call out unvalidated areas explicitly in the final report.

5. Summarize the pass in operational terms.
   - State which conventions were normalized.
   - List commands run for formatting, linting, build, or test validation.
   - Separate completed cleanup work from follow-up refactors that are larger in scope.

## Decision Rules

- Prefer changes that can be justified as standardization, not taste.
- Preserve established local conventions when the repo is already internally consistent.
- Avoid repo-wide rewrites that mix formatting, renaming, and behavioral changes in one pass.
- Treat generated files, vendored code, lockfiles, and external snapshots as off-limits unless the task clearly requires touching them.
- When a cleanup idea is language- or framework-specific, confirm the repo actually uses that stack before applying it.

## Reference Use

Use progressive disclosure. After identifying the repo's stack, load only the reference files that match the technologies you actually found:

- Read [references/cross-repo.md](references/cross-repo.md) for repo-wide hygiene and naming cleanup.
- Read [references/linters-and-formatters.md](references/linters-and-formatters.md) when the repo already has formatter or linter signals, or when you need to suggest adopting one.
- Read [references/python.md](references/python.md) only for Python repos or Python subtrees.
- Read [references/cpp.md](references/cpp.md) only for C or C++ repos.
- Read [references/ros.md](references/ros.md) only for ROS packages or `rclcpp` code.
- Read [references/bash.md](references/bash.md) only for shell-script cleanup.
- Read [references/docker.md](references/docker.md) only when the repo contains Dockerfiles or container build workflows.
- Read [references/markdown-and-docs.md](references/markdown-and-docs.md) only when documentation cleanup is in scope.

Do not load every reference file by default. Keep the skill body lean and pull in only the files that are relevant to the current repository.

## Output Shape

When reporting the result of an optimization pass:

- Lead with the highest-value standardization changes you made.
- Mention the validation that succeeded and any checks you could not run.
- Call out larger cleanup opportunities you intentionally left for a later refactor.
