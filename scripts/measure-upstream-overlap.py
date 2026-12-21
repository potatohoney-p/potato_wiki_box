#!/usr/bin/env python3
"""Measure how much of a revision is unchanged from the LLM Wiki baseline.

Usage (from the repository root, standard library only):

    python scripts/measure-upstream-overlap.py [BASE] [HEAD]

BASE defaults to d0437e84 (LLM Wiki v0.4.24, the import point) and HEAD
defaults to HEAD. Both revisions must exist in this repository; they do,
because the upstream history was kept.

Method, per path present at HEAD:
  - Read both blobs from git (not the working tree, so line-ending
    conversion does not matter).
  - Strip each line and replace the product name
    (llm wiki / llm-wiki / llm_wiki / potato box / potato-box / potato_box,
    case-insensitive) with one placeholder, so rename-only lines count as
    unchanged.
  - Count matching lines with difflib.SequenceMatcher (autojunk off)
    against the file at the same path in BASE. New paths match 0 lines.
  - Skip binary files (a NUL byte in the first 8000 bytes) and lockfiles.

Limits: matching is per path and line based. Moved or re-wrapped code
counts as new, so the "new or changed" share is an upper bound for
authored work. Pure formatting or renaming churn also counts as changed.
"""

import collections
import difflib
import re
import subprocess
import sys

BASE_DEFAULT = "d0437e84bf9b634b66553e4321ac462e974e5e0e"
LOCKFILES = {"package-lock.json", "Cargo.lock", "pnpm-lock.yaml", "yarn.lock"}
BRAND = re.compile(r"(llm[\s_\-]?wiki|potato[\s_\-]?box)", re.I)
CODE_AREAS = {"ts-src", "ts-tests", "rust", "i18n", "extension", "mcp-server", "scripts"}
VERBATIM_LICENSE_COPIES = {"mcp-server/LICENSE"}


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, check=True).stdout


def tree(rev):
    blobs = {}
    for entry in git("ls-tree", "-r", "-z", rev).split(b"\0"):
        if not entry:
            continue
        meta, path = entry.split(b"\t", 1)
        _mode, kind, sha = meta.split()
        if kind == b"blob":
            blobs[path.decode("utf-8")] = sha.decode()
    return blobs


def blob(sha):
    return git("cat-file", "blob", sha)


def is_binary(data):
    return b"\0" in data[:8000]


def norm_lines(data):
    return [BRAND.sub("BRAND", line.strip()) for line in data.decode("utf-8", "replace").splitlines()]


def area(path):
    name = path.split("/")[-1]
    if name in LOCKFILES:
        return "lockfile"
    if re.search(r"\.(test|spec)\.(ts|tsx)$", path) or path.startswith("tests/"):
        return "ts-tests"
    if path.startswith("src-tauri/src/"):
        return "rust"
    if path.startswith("src/i18n") or (path.startswith("src/") and path.endswith(".json")):
        return "i18n"
    if path.startswith("src/"):
        return "ts-src"
    if path.startswith("extension/"):
        return "extension"
    if path.startswith("mcp-server/") and not path.endswith("LICENSE"):
        return "mcp-server"
    if path.startswith("scripts/"):
        return "scripts"
    if path.startswith(".github/"):
        return "ci"
    if path.startswith("plans/"):
        return "plans"
    if path.startswith("docs/") or path.endswith(".md"):
        return "docs"
    return "other"


def pct(part, whole):
    return f"{100.0 * part / whole:.1f}%" if whole else "n/a"


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else BASE_DEFAULT
    head = sys.argv[2] if len(sys.argv) > 2 else "HEAD"
    base_sha = git("rev-parse", f"{base}^{{commit}}").decode().strip()
    head_sha = git("rev-parse", f"{head}^{{commit}}").decode().strip()
    base_tree, head_tree = tree(base_sha), tree(head_sha)

    status = collections.Counter()
    by_area = collections.defaultdict(lambda: [0, 0])  # area -> [lines at HEAD, new or changed]
    for path, sha in sorted(head_tree.items()):
        data = blob(sha)
        if is_binary(data):
            status["binary"] += 1
            continue
        head_lines = norm_lines(data)
        if path not in base_tree:
            matched, kind = 0, "new"
        elif base_tree[path] == sha:
            matched, kind = len(head_lines), "identical"
        else:
            base_lines = norm_lines(blob(base_tree[path]))
            matcher = difflib.SequenceMatcher(None, base_lines, head_lines, autojunk=False)
            matched = sum(block.size for block in matcher.get_matching_blocks())
            kind = "brand-only" if base_lines == head_lines else "modified"
        status[kind] += 1
        totals = by_area[area(path)]
        totals[0] += len(head_lines)
        totals[1] += len(head_lines) - matched
        if path in VERBATIM_LICENSE_COPIES:
            by_area["(verbatim license copies)"][0] += len(head_lines)
            by_area["(verbatim license copies)"][1] += len(head_lines) - matched

    def summarize(label, areas, minus=None):
        total = sum(by_area[a][0] for a in areas)
        changed = sum(by_area[a][1] for a in areas)
        if minus:
            total -= by_area[minus][0]
            changed -= by_area[minus][1]
        print(f"{label}: {total} lines at HEAD, {total - changed} unchanged ({pct(total - changed, total)}), "
              f"{changed} new or changed ({pct(changed, total)})")

    non_lock = [a for a in by_area if a not in ("lockfile", "(verbatim license copies)")]
    print(f"base {base_sha}")
    print(f"head {head_sha}")
    print("text files at HEAD by status:", dict(sorted(status.items())))
    summarize("non-lockfile text", non_lock)
    summarize("non-lockfile text without verbatim license copies", non_lock, minus="(verbatim license copies)")
    summarize("code only (" + ", ".join(sorted(CODE_AREAS)) + ")", [a for a in non_lock if a in CODE_AREAS])
    print("by area: lines at HEAD / new or changed")
    for name in sorted(by_area):
        print(f"  {name}: {by_area[name][0]} / {by_area[name][1]}")


if __name__ == "__main__":
    main()
