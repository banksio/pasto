---
trigger: always_on
---

# Rule: Version Bumping on Project Changes

To maintain proper version history and release tracking across the project, agents MUST bump the project version in the respective configuration files whenever making code changes.

## Requirements

1. **Target Version Files**:
   - **Frontend (`app/`)**: Bump `"version"` in [package.json](file:///Users/nathan/Local/pasto/app/package.json).
   - **Backend (`server/`)**: Bump `version` in [pyproject.toml](file:///Users/nathan/Local/pasto/server/pyproject.toml).

2. **Semantic Versioning Guidelines**:
   - **Patch Bump (e.g. `0.1.0` -> `0.1.1`)**: For bug fixes, minor tweaks, refactoring, or small updates.
   - **Minor Bump (e.g. `0.1.0` -> `0.2.0`)**: For new features, API additions, or non-breaking UI/UX enhancements.
   - **Major Bump (e.g. `0.1.0` -> `1.0.0`)**: For breaking changes, major architectural overhauls, or incompatible API updates.

3. **Execution**:
   - Always bump the relevant project version before completing a task or submitting changes for a feature or fix.
   - If changes span both frontend and backend, bump versions in both `app/package.json` and `server/pyproject.toml`.
