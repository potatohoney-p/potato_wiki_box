#!/usr/bin/env python3
"""Measure how much of a revision is unchanged from the LLM Wiki baseline.

Usage (from the repository root, standard library only):

    python scripts/measure-upstream-overlap.py [BASE] [HEAD] [--cross-check]
        [--per-file PATH ...]

BASE defaults to d0437e84 (LLM Wiki v0.4.24, the import point) and HEAD
defaults to HEAD. Both revisions must exist in this repository; they do,
because the upstream history was kept.

Primary method (always run), per path present at HEAD:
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

--cross-check adds two methods with different blind spots. Both use the
same file selection (no lockfiles, no binary files) and the same
code/non-code split as the primary method.
  - Token match per path: the whole file, with the product name replaced,
    is split into tokens (runs of word characters, or single other
    non-space characters); whitespace and line breaks are ignored. Tokens
    are matched with difflib.SequenceMatcher (autojunk off) against the
    file at the same path in BASE; new paths match 0 tokens. Re-wrapped or
    re-indented code counts as unchanged.
  - Distinctive lines, any path: BASE lines are normalized as in the
    primary method and kept as a multiset over all BASE text files
    (lockfiles excluded). Each "distinctive" HEAD line (at least 12
    characters after stripping, with at least one ASCII letter) counts as
    unchanged if an unused copy of it exists anywhere in BASE; each match
    uses up one copy, and HEAD files are visited in sorted path order.
    Moved code counts as unchanged. Short or generic lines are not counted
    at all.

--per-file PATH ... also prints, for each PATH at HEAD, the primary
method's result for that one file: "+N / M lines (status)", where M is the
number of lines at HEAD and N the number of new or changed lines. For a
new file N equals M.

docs/DIFFERENCES_FROM_UPSTREAM.md quotes the output of
`python scripts/measure-upstream-overlap.py d0437e84 0067878 --cross-check`
and, for its per-file figures, of the same command with --per-file.
"""

import argparse
import collections
import difflib
import re
import subprocess

BASE_DEFAULT = "d0437e84bf9b634b66553e4321ac462e974e5e0e"
LOCKFILES = {"package-lock.json", "Cargo.lock", "pnpm-lock.yaml", "yarn.lock"}
BRAND = re.compile(r"(llm[\s_\-]?wiki|potato[\s_\-]?box)", re.I)
TOKEN = re.compile(r"\w+|[^\w\s]")
CODE_AREAS = {"ts-src", "ts-tests", "rust", "i18n", "extension", "mcp-server", "scripts"}
VERBATIM_LICENSE_COPIES = {"mcp-server/LICENSE"}
DISTINCTIVE_MIN_LENGTH = 12


def git(*args, stdin=None):
    return subprocess.run(["git", *args], input=stdin, capture_output=True, check=True).stdout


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


def read_blobs(shas):
    """Read many blobs with one `git cat-file --batch` call."""
    shas = list(dict.fromkeys(shas))
    if not shas:
        return {}
    data = git("cat-file", "--batch", stdin=("\n".join(shas) + "\n").encode())
    blobs, pos = {}, 0
    for sha in shas:
        header_end = data.index(b"\n", pos)
        size = int(data[pos:header_end].split()[2])
        blobs[sha] = data[header_end + 1:header_end + 1 + size]
        pos = header_end + 1 + size + 1
    return blobs


def is_binary(data):
    return b"\0" in data[:8000]


def is_lockfile(path):
    return path.split("/")[-1] in LOCKFILES


def norm_lines(data):
    return [BRAND.sub("BRAND", line.strip()) for line in data.decode("utf-8", "replace").splitlines()]


def tokens(data):
    return TOKEN.findall(BRAND.sub("BRAND", data.decode("utf-8", "replace")))


def is_distinctive(line):
    return len(line) >= DISTINCTIVE_MIN_LENGTH and re.search(r"[A-Za-z]", line) is not None


def area(path):
    if is_lockfile(path):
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


def report(label, unit, total, unchanged):
    changed = total - unchanged
    print(f"{label}: {total} {unit}, {unchanged} unchanged ({pct(unchanged, total)}), "
          f"{changed} new or changed ({pct(changed, total)})")


def match_lines(path, sha, base_tree, blobs):
    """Primary method for one text file at HEAD: (lines at HEAD, unchanged lines, status)."""
    head_lines = norm_lines(blobs[sha])
    if path not in base_tree:
        return len(head_lines), 0, "new"
    if base_tree[path] == sha:
        return len(head_lines), len(head_lines), "identical"
    base_lines = norm_lines(blobs[base_tree[path]])
    matcher = difflib.SequenceMatcher(None, base_lines, head_lines, autojunk=False)
    matched = sum(block.size for block in matcher.get_matching_blocks())
    return len(head_lines), matched, "brand-only" if base_lines == head_lines else "modified"


def primary(base_tree, head_tree, blobs):
    status = collections.Counter()
    by_area = collections.defaultdict(lambda: [0, 0])  # area -> [lines at HEAD, new or changed]
    for path, sha in sorted(head_tree.items()):
        if is_binary(blobs[sha]):
            status["binary"] += 1
            continue
        total, matched, kind = match_lines(path, sha, base_tree, blobs)
        status[kind] += 1
        totals = by_area[area(path)]
        totals[0] += total
        totals[1] += total - matched
        if path in VERBATIM_LICENSE_COPIES:
            by_area["(verbatim license copies)"][0] += total
            by_area["(verbatim license copies)"][1] += total - matched

    def summarize(label, areas, minus=None):
        total = sum(by_area[a][0] for a in areas)
        changed = sum(by_area[a][1] for a in areas)
        if minus:
            total -= by_area[minus][0]
            changed -= by_area[minus][1]
        print(f"{label}: {total} lines at HEAD, {total - changed} unchanged ({pct(total - changed, total)}), "
              f"{changed} new or changed ({pct(changed, total)})")

    non_lock = [a for a in by_area if a not in ("lockfile", "(verbatim license copies)")]
    print("text files at HEAD by status:", dict(sorted(status.items())))
    summarize("non-lockfile text", non_lock)
    summarize("non-lockfile text without verbatim license copies", non_lock, minus="(verbatim license copies)")
    summarize("code only (" + ", ".join(sorted(CODE_AREAS)) + ")", [a for a in non_lock if a in CODE_AREAS])
    print("by area: lines at HEAD / new or changed")
    for name in sorted(by_area):
        print(f"  {name}: {by_area[name][0]} / {by_area[name][1]}")


def per_file(paths, base_tree, head_tree, blobs):
    print("per file (primary method): +new or changed / lines at HEAD")
    for path in paths:
        sha = head_tree.get(path)
        if sha is None:
            print(f"  {path}: not present at HEAD")
        elif is_binary(blobs[sha]):
            print(f"  {path}: binary, not counted")
        else:
            total, matched, kind = match_lines(path, sha, base_tree, blobs)
            print(f"  {path}: +{total - matched} / {total} lines ({kind})")


def counted_head_files(head_tree, blobs):
    """(path, sha, is_code) for the files every cross-check method counts."""
    for path, sha in sorted(head_tree.items()):
        if is_lockfile(path) or is_binary(blobs[sha]):
            continue
        yield path, sha, area(path) in CODE_AREAS


def token_cross_check(base_tree, head_tree, blobs):
    total = collections.Counter()
    unchanged = collections.Counter()
    for path, sha, is_code in counted_head_files(head_tree, blobs):
        head_tokens = tokens(blobs[sha])
        matched = 0
        base_sha = base_tree.get(path)
        if base_sha == sha:
            matched = len(head_tokens)
        elif base_sha is not None and not is_binary(blobs[base_sha]):
            matcher = difflib.SequenceMatcher(None, tokens(blobs[base_sha]), head_tokens, autojunk=False)
            matched = sum(block.size for block in matcher.get_matching_blocks())
        for scope in ("all", "code") if is_code else ("all",):
            total[scope] += len(head_tokens)
            unchanged[scope] += matched
    report("cross-check, tokens per path, non-lockfile text", "tokens", total["all"], unchanged["all"])
    report("cross-check, tokens per path, code only", "tokens", total["code"], unchanged["code"])


def distinctive_line_cross_check(base_tree, head_tree, blobs):
    available = collections.Counter()
    for path, sha in base_tree.items():
        if is_lockfile(path) or is_binary(blobs[sha]):
            continue
        available.update(norm_lines(blobs[sha]))
    total = collections.Counter()
    unchanged = collections.Counter()
    for path, sha, is_code in counted_head_files(head_tree, blobs):
        for line in norm_lines(blobs[sha]):
            if not is_distinctive(line):
                continue
            found = available[line] > 0
            if found:
                available[line] -= 1
            for scope in ("all", "code") if is_code else ("all",):
                total[scope] += 1
                unchanged[scope] += found
    report("cross-check, distinctive lines in any BASE path, non-lockfile text", "lines",
           total["all"], unchanged["all"])
    report("cross-check, distinctive lines in any BASE path, code only", "lines",
           total["code"], unchanged["code"])


def main():
    parser = argparse.ArgumentParser(description="Measure how much of HEAD is unchanged from BASE.")
    parser.add_argument("base", nargs="?", default=BASE_DEFAULT, help="baseline revision (default: LLM Wiki v0.4.24)")
    parser.add_argument("head", nargs="?", default="HEAD", help="revision to measure (default: HEAD)")
    parser.add_argument("--cross-check", action="store_true",
                        help="also run the token and distinctive-line methods described in the docstring")
    parser.add_argument("--per-file", nargs="+", metavar="PATH", default=[],
                        help="also print the primary method's result for each of these paths at HEAD")
    args = parser.parse_args()

    base_sha = git("rev-parse", f"{args.base}^{{commit}}").decode().strip()
    head_sha = git("rev-parse", f"{args.head}^{{commit}}").decode().strip()
    base_tree, head_tree = tree(base_sha), tree(head_sha)
    blobs = read_blobs(list(head_tree.values()) + list(base_tree.values()))

    print(f"base {base_sha}")
    print(f"head {head_sha}")
    primary(base_tree, head_tree, blobs)
    if args.cross_check:
        token_cross_check(base_tree, head_tree, blobs)
        distinctive_line_cross_check(base_tree, head_tree, blobs)
    if args.per_file:
        per_file(args.per_file, base_tree, head_tree, blobs)


if __name__ == "__main__":
    main()
