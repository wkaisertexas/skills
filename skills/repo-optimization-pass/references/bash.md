# Bash

- Add `set -euo pipefail` to Bash scripts that are intended to fail fast and already assume strict mode compatibility.
- Ensure shell scripts have an appropriate shebang before making them executable.
- If the repository expects executable scripts, normalize permissions with a targeted pass such as `find . -name '*.sh' -exec chmod +x {} +`.
- Avoid changing permissions on files that are intentionally sourced rather than executed.
