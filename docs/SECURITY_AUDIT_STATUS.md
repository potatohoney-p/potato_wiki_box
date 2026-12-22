# Dependency audit status

Last updated: 2026-12-22. This file records the state of the npm dependency
audit that CI runs (`.github/workflows/ci.yml`, step "Dependency audit") and
what is still open. Advisory databases change daily, so re-run the commands
below before relying on these numbers.

## Measurement

- Revisions: `0067878` (before), then after the commit
  `fix(deps): clear high/critical npm audit findings`, then after the
  commit `fix(deps): raise @hono/node-server override to 2.1.13`
  (item 4 below). The 2026-12-21 commits are named by subject because
  their commit IDs depend on how they are merged into `main`; find them
  with `git log --grep`.
- Environment: Windows 11, Node 26.1.0, npm 11.13.0, after a clean `npm ci` and
  `npm ci --prefix mcp-server`. CI uses Node 22 on ubuntu-22.04. The first CI
  run of these changes failed the audit step (item 5); the next run, with the
  item 5 fix, passed it.
- Re-run on 2026-12-21 on macOS 27 (arm64), Node 26.15.1, npm 11.21.3,
  with all changes described here applied, after a clean `npm ci` in both
  package roots: the same result as the last column (root: exit 0, 6 low;
  `mcp-server/`: exit 0, none).
- Commands:

```bash
npm audit --audit-level=high
npm --prefix mcp-server audit --audit-level=high
```

| Package root | `0067878` (exit code, findings) | After the dependency fix | After the override was raised |
| --- | --- | --- | --- |
| `/` | 1: 40 (3 critical, 17 high, 13 moderate, 7 low) | 0: 6 low | 0: 6 low |
| `mcp-server/` | 1: 10 (2 critical, 5 high, 3 moderate) | 0: 2 moderate | 0: none |

## What changed

1. `shadcn` moved from `dependencies` to `devDependencies`. The application
   uses only its stylesheet: `src/index.css` contains
   `@import "shadcn/tailwind.css";`. Tailwind resolves that import during
   `vite build`. No JavaScript or TypeScript file imports `shadcn`, and the
   built `dist/assets/*.js` files contain neither `shadcn` nor `ts-morph`.
   Tauri ships `dist/` and the bundled MCP server, not `node_modules`. All
   workflows install with `npm ci`, which includes dev dependencies, so the
   build is unaffected. On `0067878`, this move alone reduced
   `npm audit --omit=dev` from 38 to 18 vulnerabilities (all severities;
   `--audit-level` changes only the exit code). To reproduce: check out
   `0067878`, move the `shadcn` entry (range unchanged) to
   `devDependencies`, run `npm install --package-lock-only --ignore-scripts`,
   then `npm audit --package-lock-only --omit=dev`.
2. `npm audit fix` (without `--force`) in the root and in `mcp-server/`. It
   updated packages only within the semver ranges in `package.json`. Notable
   results: dompurify 3.4.12 to 3.5.2 (shipped in the webview through mermaid),
   prosemirror-view 1.41.8 to 1.44.4, vite 8.1.4 to 8.4.5, cross-spawn 7.0.6 to
   7.1.2, `@modelcontextprotocol/sdk` 1.29.0 to 1.32.3 (in `mcp-server/`), and
   shadcn 4.14.0 to 4.24.1. In shadcn 4.24.1, `tailwind.css` only adds a
   `prefers-reduced-motion` rule to the shimmer utility.
   `vue` and `@vue/server-renderer` went from 3.5.32 to 3.5.48, outside the
   range of the high-severity advisory
   [GHSA-g2v6-rqmx-r4w6](https://github.com/advisories/GHSA-g2v6-rqmx-r4w6)
   (affected: `<3.5.42`). This is what cleared the `vue` finding. Both packages are
   still in the production dependency tree, through `@milkdown/kit` ->
   `@milkdown/components` -> `vue`. The app imports no Milkdown component
   module, and the built `dist/assets/*.js` files contain no Vue code (no
   `__v_isRef` marker, which Vue's reactivity runtime includes).
3. `npm update @milkdown/kit @milkdown/theme-nord`. `npm audit fix` moved
   `@milkdown/react` to 7.26.1, which no longer depends on `@milkdown/crepe`.
   That left two copies of `@milkdown/core` (7.20.0 and 7.26.1), and
   `npm run typecheck` failed with TS2322 in
   `src/components/editor/wiki-editor.tsx`. Updating the rest of the Milkdown
   family to 7.26.1, still inside the declared `^7.20.0` ranges, gives one
   `@milkdown/core` again.
4. In a follow-up commit, the `@hono/node-server` override (added in
   `d509fdd`) was raised from 2.0.11 to 2.1.13 in both `package.json` files.
   2.0.11 was inside the ranges of GHSA-rmxm-3fg6-px4f (`>=1.19.10 <2.1.3`),
   GHSA-jpvv-r467-5p4w and GHSA-qv5m-9pm6-hqp3 (both `>=2.0.0 <2.1.6`), and
   the override kept `npm audit fix` from moving it. 2.1.13 is inside the
   range `^1.19.9 || ^2.0.5` that `@modelcontextprotocol/sdk` 1.32.3 declares,
   and its peer range `hono ^4 || ^5.0.0-0` accepts the installed hono 4.13.27.
   The MCP server uses only `StdioServerTransport` (`mcp-server/src/index.ts`),
   and the bundled `mcp-server/dist/index.js` contains no `hono` code: it is
   byte-identical when built with either version. In the root package, the
   override currently has no effect, because after the dependency fix
   (item 2) the root tree contains no `@hono/node-server` (shadcn 4.24.1
   no longer pulls in `@modelcontextprotocol/sdk`). It is kept at the same version so that a
   dependency which brings the package back cannot resolve to a vulnerable
   release.
5. On 2026-12-22 the first CI run of this branch failed the root audit:
   [GHSA-wp8c-jm64-5g84](https://github.com/advisories/GHSA-wp8c-jm64-5g84)
   (parse5 7.0.0 - 8.1.0, high), reached through `hast-util-from-html`
   2.0.3. The advisory was published on 2026-11-19, but GitHub reviewed it
   only at 2026-12-21 19:30 UTC, after the 2026-12-21 measurement, which did
   not report it.
   `npm audit fix --package-lock-only` (without `--force`) moved
   `hast-util-from-html` to 2.1.0, which is inside its declared range and
   depends on parse5 8.1.1 (and entities 9.0.0). Only `package-lock.json`
   changed. Afterwards `npm audit --audit-level=high` exits 0 again with the
   same 6 low findings, and `npm run typecheck`, `npm test`, `npm run build`
   and `node --check extension/popup.js` exit 0 (macOS 27, Node 26.15.1, after
   `npm ci` in both package roots).

No TypeScript major version, Rust crate, or version field was changed.

After these changes, all of these exit 0: `npm run typecheck`, `npm run test:mocks`
(114 files, 1,580 tests passed), `npm run mcp:test` (14 passed), `npm run docs:check`,
`npm run build`, and `node --check extension/popup.js`.

Not verified at runtime: the change also updates code that runs in the
webview, including `@milkdown/*` 7.20.0 to 7.26.1, mermaid 11.16.0 to
11.17.2, and dompurify 3.4.12 to 3.5.2. The checks above cover type checking,
unit tests, and the production build only. No test exercises the Milkdown
editor (`src/components/editor/wiki-editor.tsx`), and the desktop app was not
run, because `protoc` is not installed in the environment used here and the
app needs a GUI session. Before a release, open a project with
`npm run tauri dev` and check editing, saving, and a mermaid diagram.

## Still open

| Finding | Severity | Why it remains | Review by |
| --- | --- | --- | --- |
| `katex` 0.11.0 - 0.18.1, [GHSA-238p-pmpm-9mq7](https://github.com/advisories/GHSA-238p-pmpm-9mq7), reached directly and through `mermaid`, `rehype-katex`, `remark-math`, `micromark-extension-math`, and `@milkdown/plugin-math` | low (6 entries) | The advisory is fixed in katex 0.18.2, but the root `package.json` (`^0.16.45`), mermaid 11.17.2 (`^0.16.47`), `rehype-katex`, `micromark-extension-math`, and `@milkdown/plugin-math` (`^0.16.0`) all declare a `^0.16` range, which excludes 0.18, so `npm audit` reports "No fix available" for katex. The fixes npm suggests for the dependents are a mermaid major upgrade (13.0.0) and a `rehype-katex` downgrade (1.2.0); both, and an override that forces katex 0.18 onto packages declaring `^0.16`, are out of scope here. | 2027-03-31 |
| Rust crates (`src-tauri/Cargo.lock`) | not measured | `cargo audit` is not installed in the environment used here. The Rust dependency group update is blocked by an API break (`error::Error::Http`, E0599) and was not attempted. | 2027-03-31 |
| Open Dependabot pull requests | n/a | Not merged or closed by this change. Many target packages updated here. The grouped frontend update, which raises `typescript` to `^7.0.2`, fails with TS5102 (`baseUrl` removed, `tsconfig.app.json`) and needs a separate change. | 2027-03-31 |
