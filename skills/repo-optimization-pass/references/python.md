# Python

- Replace brittle `os.path` patterns with `pathlib` when the change is clearly mechanical.
- Use `vermin` to sanity-check whether the documented minimum Python version matches actual code usage.
- Use `pyupgrade` selectively when the repo's target Python version is known.
- Avoid broad Python syntax upgrades if the supported runtime is unclear.
