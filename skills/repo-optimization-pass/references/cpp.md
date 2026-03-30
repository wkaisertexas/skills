# C++

- Consider replacing include guards with `#pragma once` only if the repo already accepts that convention or the user explicitly wants it.
- Use formatter or linter-driven changes before hand-editing style issues.
- Prefer moving large inline definitions out of headers when that reduces compile noise and improves readability.
