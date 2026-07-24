---
activation: always
---

# Rule: Enforce Conventional Commits and Staging

Agents must ensure that any code modifications are properly staged and committed using the Conventional Commits format with an appropriate scope.

## Scope Determination
- Files under the `app/` directory → use scope **(app)**.
- Files under the `server/` directory → use scope **(server)**.
- If a change touches both areas, create two separate commits, one for each scope, or a combined commit with a combined scope `(app, server)`.

## Commit Message Format
```
<type>(<scope>): <short description>

<body>

<footer>
```
- **type**: `feat`, `fix`, `chore`, `refactor`, `docs`, etc.
- **scope**: `app` or `server` as determined above.
- **description**: concise, present‑tense summary.

## Actions
1. **Stage Files**: Run `git add <paths>` for all modified files.
2. **Generate Commit Message**:
   - Infer `<type>` from the nature of the change (e.g., new feature → `feat`, bug fix → `fix`).
   - Use the correct `<scope>` based on the directory of the changed files.
3. **Commit**: Execute `git commit -m "<type>(<scope>): <description>"`.
4. **Push**: After a successful commit, run `git push` to push the commit to the remote repository.

## Verification
- Ensure `git status` shows a clean working tree after the commit.
- Verify the remote has the new commit via `git log -1`.

By following these steps, the project history stays clean, traceable, and aligns with conventional commit standards.
