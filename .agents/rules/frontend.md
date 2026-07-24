---
activation: glob
glob: "app/**/*"
---

# Frontend Rules

Always follow these rules when working in the `app/` directory:

1. **Use `bun` for Package Management and Command Execution**:
   - Do NOT use `npm`, `yarn`, `pnpm`, or `npx`.
   - Use `bun` to manage dependencies, run package scripts, and run command-line tools.
   - To install dependencies, use `bun install` or `bun add <package>`.
   - To run scripts defined in `package.json`, use `bun run <script>` (e.g., `bun run dev`, `bun run build`).
   - To run bin tools or CLI commands, use `bun x <tool>` or `bunx <tool>`.
