---
activation: glob
glob: "server/**/*"
---

# Python Backend Rules

Always follow these rules when working in the `server/` directory:

1. **Use `uv` for Project & Package Management**:
   - Do NOT use standard `pip`, `pip-tools`, `poetry`, `pipenv`, or `virtualenv`.
   - Use `uv` to manage python environments, dependencies, and tools.
   - To run python commands or tools within the virtual environment, use `uv run <command>`.
   - To add/remove packages, use `uv add <package>` or `uv remove <package>`.

2. **Use `ruff` for Linting & Formatting**:
   - Format Python files using `ruff format` (or `uv run ruff format`).
   - Lint and check Python files using `ruff check` (or `uv run ruff check`).
   - Ensure all new and modified code passes linting and formatting standards.

3. **Use `ty` for Static Type Checking**:
   - Use `ty` (Astral's fast static type checker) for all type checking tasks.
   - Run type checks using `uv run ty check` or `uvx ty check` to verify code correctness and type safety.
   - Do NOT use `mypy` or `pyright` unless specifically configured or requested.
