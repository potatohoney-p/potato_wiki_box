# Differences from upstream LLM Wiki

potato box is a modified version of LLM Wiki. This document records what
was taken from upstream, what was changed, and how the share of new work
was measured.

## Upstream

| Item | Value |
| --- | --- |
| Project | [LLM Wiki](https://github.com/nashsu/llm_wiki) |
| Copyright notice | `LLM Wiki — Copyright (C) 2024-2026 Yong Su` (first line of the upstream LICENSE) |
| License | GPL-3.0. The upstream `mcp-server/package.json` declares MIT (see [NOTICE](../NOTICE)). |
| Baseline | Tag `v0.4.24`, commit `d0437e84bf9b634b66553e4321ac462e974e5e0e`, 2026-06-16 |
| History | All 596 upstream commits up to the baseline are in this repository with unchanged SHAs (`git rev-list --count d0437e84`). |
| GitHub fork relationship | None. The repository was created as a separate repository on 2026-07-23, so GitHub shows no "forked from" link. |
| Later upstream work | Not merged. Upstream had 311 more commits after the baseline as of 2026-12-21 (HEAD `e08cfce`, v0.6.13, 2026-10-21). |

The general idea of an LLM-maintained personal wiki was described by
Andrej Karpathy; see [NOTICE](../NOTICE).

## Share of new or changed work

Measured with [`scripts/measure-upstream-overlap.py`](../scripts/measure-upstream-overlap.py)
on 2026-12-21, comparing baseline `d0437e84` with commit `0067878`, the
last commit of the July 2026 relaunch. Every figure in this section is
printed by this command. It was run with Python 3.12 on macOS 27 (arm64);
an earlier run without `--cross-check`, with Python 3.14 on Windows 11,
printed the same line-based figures.

```bash
python scripts/measure-upstream-overlap.py d0437e84 0067878 --cross-check
```

Method: for every text file at `0067878`, lines are stripped, the product
name (`llm wiki` or `potato box` in any spelling) is replaced by a
placeholder, and matching lines are counted with `difflib.SequenceMatcher`
against the same path at the baseline. Lockfiles and binary files are
excluded. The script docstring has the details.

| Scope | Lines at `0067878` | Unchanged from v0.4.24 | New or changed |
| --- | --- | --- | --- |
| Non-lockfile text | 100,316 | 88,478 (88.2%) | 11,838 (11.8%) |
| Same, without `mcp-server/LICENSE` (a verbatim copy of the GPL text) | 99,636 | 88,478 (88.8%) | 11,158 (11.2%) |
| Code only (TS/React, TS tests, Rust, i18n JSON, extension, mcp-server, scripts) | 95,474 | 86,606 (90.7%) | 8,868 (9.3%) |

File status at `0067878` (403 text files): 203 identical to the baseline,
18 differ only in the product name, 128 modified, 54 new. In addition there
are 23 binary files.

Limits of the method:

- Matching is per path and per line. Moved code, re-wrapped code (for
  example after `rustfmt`), and renamed identifiers count as new, so the
  "new or changed" share overstates authored work. One example:
  `constant_time_eq` in `src-tauri/src/clip_server.rs` is a copy of the
  same function in upstream `src-tauri/src/api_server.rs` (v0.4.24) with
  one variable renamed, but it counts as new.

Cross-check: `--cross-check` adds two methods with different blind spots.
Both use the same files (no lockfiles, no binary files) and the same code
scope as above; the script docstring has the details.

- Tokens per path: whitespace and line breaks are ignored, so re-wrapped
  or re-indented code counts as unchanged. Moved code still counts as new.
- Distinctive lines anywhere in the baseline: only lines of at least 12
  characters (after stripping) that contain a letter are counted, and a
  line counts as unchanged if an unused copy of it exists in any baseline
  file. Moved code counts as unchanged.

| Method | Scope | Units at `0067878` | Unchanged from v0.4.24 | New or changed |
| --- | --- | --- | --- | --- |
| Tokens per path | Non-lockfile text | 900,566 tokens | 795,603 (88.3%) | 104,963 (11.7%) |
| Tokens per path | Code only | 851,474 tokens | 778,042 (91.4%) | 73,432 (8.6%) |
| Distinctive lines, any baseline path | Non-lockfile text | 65,609 lines | 57,352 (87.4%) | 8,257 (12.6%) |
| Distinctive lines, any baseline path | Code only | 62,176 lines | 56,055 (90.2%) | 6,121 (9.8%) |

All three methods put new or changed code at 8.6% to 9.8%. An independent
audit on 2026-12-21 ran the same two methods with its own scripts. It got
the same token figures, and 12.7% and 9.9% for distinctive lines, because
its version also let lines in the lockfiles at `0067878` use up baseline
copies; the script here leaves lockfiles out on both sides.

## Changes after the baseline

Generated with:

```bash
git log --reverse --numstat --date=short --format='%h %ad %an %s' d0437e84..HEAD
```

"Files" counts non-lockfile text files. Lockfile lines are listed
separately because they are machine-generated. Commits up to `0067878`
are identified by commit ID. The 2026-12-21 commits are identified by
their subject line, because their commit IDs depend on how they are merged
into `main`; find them with `git log --grep`.

| Commit | Date | Summary | Files | Lines +/- | Lockfiles +/- | Binary files |
| --- | --- | --- | --- | --- | --- | --- |
| `1c000df` | 2026-07-23 | Relaunch as potato box (squashed: features in the next table) | 190 | +11,760 / -4,295 | +947 / -1,179 | 19 |
| `79ec220` | 2026-07-23 | CI: build the bundled MCP resource before Rust checks | 10 | +57 / -35 | +4 / -1 | 0 |
| `d5f83ed` | 2026-07-23 | Remove the potato box header and the upstream notice from LICENSE so LICENSE is the plain GPLv3 text; NOTICE keeps a reworded credit (verbatim line added to NOTICE on 2026-12-21) | 2 | +2 / -8 | 0 | 0 |
| `d509fdd` | 2026-07-23 | Dependency advisory patches (`@hono/node-server` override, Cargo.lock) | 2 | +6 / -0 | +26 / -39 | 0 |
| `2979a99` | 2026-07-23 | CodeQL findings: MinerU, embedding, extension link handling | 15 | +362 / -52 | 0 | 0 |
| `0067878` | 2026-07-23 | README workspace screenshots (#10) | 6 | +15 / -13 | 0 | 5 |
| `fix(deps): clear high/critical npm audit findings` | 2026-12-21 | Clear high/critical npm audit findings; move `shadcn` to devDependencies ([audit status](SECURITY_AUDIT_STATUS.md)) | 3 | +71 / -1 | +1,665 / -2,454 | 0 |
| `docs: describe the real install path and drop unverified claims` | 2026-12-21 | README install section: no release exists; remove unverified screenshot claim | 5 | +29 / -15 | 0 | 0 |
| `fix(deps): raise @hono/node-server override to 2.1.13` | 2026-12-21 | Raise the `@hono/node-server` override from 2.0.11 to 2.1.13 in both `package.json` files ([audit status](SECURITY_AUDIT_STATUS.md)) | 3 | +25 / -9 | +4 / -4 | 0 |
| `docs(readme): build the MCP resource before running tauri dev` | 2026-12-21 | README install section: run `npm run mcp:build` before `npm run tauri dev`, because Tauri bundles the generated `mcp-server/dist/index.js` | 4 | +18 / -2 | 0 | 0 |

The other 2026-12-21 commits change no program logic. They add or edit
this document, the measurement script, the documentation link checker, the
READMEs (including `mcp-server/README.md`), `CHANGELOG.md`, NOTICE,
`GOVERNANCE.md`, the relaunch plan, the audit status document,
`mcp-server/LICENSE`, `extension/LICENSE`, `extension/NOTICE`, and
`extension/LICENSE-Readability`; add comment notices at the top of
`extension/Readability.js` and `extension/Turndown.js`; make the MCP
server build append the license files of its bundled npm dependencies to
`mcp-server/dist/index.js`, with a smoke-test check; and change the
upstream copyright string in `src/lib/brand.ts` to match upstream exactly.
Run the command above for the current list.

## What was added or changed

Line counts are at `0067878`. "N lines" is the size of a new file. "+N / M"
means N new or changed lines in a file that is now M lines long, using the
primary (line-based) method above. The script prints these figures with
`--per-file` and the full paths, for example:

```bash
python scripts/measure-upstream-overlap.py d0437e84 0067878 --per-file src-tauri/src/clip_server.rs src-tauri/src/api_server.rs
```

| Area | Change | Main files |
| --- | --- | --- |
| Rebrand | Product name, identifiers, icons, and docs changed from LLM Wiki to potato box | `src/lib/brand.ts` (15 lines), `package.json`, `src-tauri/tauri.conf.json`, `docs/BRAND.md` (76 lines), 18 files with name-only changes |
| State migration | Moves `.llm-wiki` project state to `.potato-box` and keeps conflicting files | `src-tauri/src/migration.rs` (439 lines, 2 tests), `src/lib/project-identity.ts` (+42 / 159), `project-identity.test.ts` (70 lines) |
| Browser clipper queue | Token-authenticated clip queue with durable acknowledgements and idempotency receipts | `src-tauri/src/clip_server.rs` (+832 / 935, 6 tests; the baseline file had none), `extension/popup.js` (+216 / 330), `extension/popup.html` (+119 / 170), `src/lib/clip-watcher.ts` (+46 / 68), `clip-watcher.test.ts` (111 lines) |
| Local API | Removed the unauthenticated mode, query-string tokens, and path-based project IDs; project IDs are UUIDs | `src-tauri/src/api_server.rs` (+205 / 1,767), `mcp-server/` |
| Backup and restore | ZIP backup with a SHA-256 manifest; restore validates the inventory and installs into a new directory | `src-tauri/src/commands/backup.rs` (909 lines, 6 tests), `src/lib/backup-coordinator.ts` (71 lines) |
| Knowledge Health | View that checks provenance, orphans, collisions, failed tasks, pending clips, and services | `src/components/health/knowledge-health-view.tsx` (376 lines), `src/lib/knowledge-health.ts` (126 lines), test (83 lines) |
| Durability | Atomic saves, a save coordinator, stale-stream and late-write guards, ingest-runner overlap fixes | `document-save-coordinator.ts` (98 lines) and test (80), `durable-json.ts` (86), `durability-lock.ts` (16), `persist.ts` (+192 / 290), `ingest-queue.ts` (+282 / 829), `ingest-queue.test.ts` (+121 / 793), `dedup-queue.ts` (+117 / 436), `dedup-runner.ts` (+85 / 523), `dedup-runner-transaction.test.ts` (99 lines) |
| Review actions | Closed set of review actions | `src/lib/review-actions.ts` (53 lines) and test (26) |
| Path and input safety | Storage IDs, wiki page IDs, YAML strings; Tauri asset scope narrowed from `["**"]` to `[]` | `safe-storage-id.ts` (10), `wiki-page-id.ts` (38), `yaml-string.ts` (8) with tests, `src-tauri/src/commands/fs.rs` (+168 / 2,318), `src/commands/fs.ts` (+71 / 219) |
| Native dialogs | Folder picker and runtime detection | `native-dialog.ts` (50 lines), `tauri-runtime.ts` (3 lines), with tests |
| CodeQL fixes | Commit `2979a99` | `src/lib/mineru.ts` (+218 / 859), embedding, `extension/Readability.js`, `extension/Turndown.js` |
| Lazy loading | Workspace views split into separate chunks | `src/App.tsx` (+236 / 631), layout and panel components |
| CI and governance | CodeQL, CI and release workflow changes, Dependabot, contribution and security docs, threat model | `.github/workflows/codeql.yml` (40 lines), `ci.yml` (+74 / 96), `CONTRIBUTING.md`, `GOVERNANCE.md`, `SECURITY.md`, `docs/*.md`, `scripts/check-doc-links.mjs` |
| READMEs | Rewritten in four languages with new screenshots | `README*.md`, `assets/readme/` |
| Design record | Relaunch plan | `plans/potato-box-relaunch.md` (742 lines) |

Removed from upstream: `llm-wiki.md`, `logo.jpg`, and 9 README images.

### Relation to later upstream work

Upstream continued after v0.4.24 and some of its later changes cover
similar ground. The potato box code was written against v0.4.24 and does
not include these upstream commits:

- Backup: upstream added a simpler project archive export and import in
  `b509a09` (2026-07-16, `src-tauri/src/commands/project_maintenance.rs`),
  after the baseline. `src-tauri/src/commands/backup.rs` here is a
  separate implementation. It adds the SHA-256 manifest and restore into a
  new directory.
- Local API CORS: upstream hardened it in `9a17552` (2026-06-28, new
  `src-tauri/src/cors.rs`). The changes here to `api_server.rs` were made
  independently on the v0.4.24 code.
- Chat store races: upstream added `src/stores/chat-store.test.ts` with
  related fixes in `055b254` (2026-07-05). The fixes here are separate.

So these are independent changes on a v0.4.24 base, not features that are
unavailable upstream.

## What remains upstream code

Everything not listed above comes from LLM Wiki v0.4.24, including the
ingest pipeline, wiki page generation, Markdown editor, chat, deep
research, search and retrieval, graph view and community detection, lint,
document extraction, provider integrations, the MCP server tools, and the
browser extension's content extraction. By the measurement above, that is
88.2% of the non-lockfile text lines and 90.7% of code lines at `0067878`.
