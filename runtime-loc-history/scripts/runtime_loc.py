#!/usr/bin/env python3
"""Measure runtime LOC (excluding tests, docs, scripts, and data/vendor blobs) over git history.

Uses git ls-tree + git cat-file --batch with blob-SHA memoization so even large
histories run quickly without modifying the repository.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

LANGUAGE_MAP: dict[str, tuple[str, str]] = {
    ".py": ("Python", "hash"),
    ".pyi": ("Python", "hash"),
    ".ts": ("TypeScript", "cstyle"),
    ".tsx": ("TypeScript", "cstyle"),
    ".mts": ("TypeScript", "cstyle"),
    ".cts": ("TypeScript", "cstyle"),
    ".js": ("JavaScript", "cstyle"),
    ".jsx": ("JavaScript", "cstyle"),
    ".mjs": ("JavaScript", "cstyle"),
    ".cjs": ("JavaScript", "cstyle"),
    ".rs": ("Rust", "cstyle"),
    ".go": ("Go", "cstyle"),
    ".c": ("C/C++", "cstyle"),
    ".cc": ("C/C++", "cstyle"),
    ".cpp": ("C/C++", "cstyle"),
    ".cxx": ("C/C++", "cstyle"),
    ".h": ("C/C++", "cstyle"),
    ".hh": ("C/C++", "cstyle"),
    ".hpp": ("C/C++", "cstyle"),
    ".java": ("Java", "cstyle"),
    ".kt": ("Kotlin", "cstyle"),
    ".kts": ("Kotlin", "cstyle"),
    ".swift": ("Swift", "cstyle"),
    ".cs": ("C#", "cstyle"),
    ".zig": ("Zig", "slash"),
    ".rb": ("Ruby", "hash"),
    ".sh": ("Shell", "hash"),
    ".bash": ("Shell", "hash"),
    ".zsh": ("Shell", "hash"),
    ".sql": ("SQL", "sql"),
    ".html": ("HTML/CSS", "html"),
    ".htm": ("HTML/CSS", "html"),
    ".css": ("HTML/CSS", "css"),
    ".scss": ("HTML/CSS", "cstyle"),
    ".svelte": ("HTML/CSS", "html"),
    ".vue": ("HTML/CSS", "html"),
    ".astro": ("HTML/CSS", "html"),
}

DEFAULT_TEST_PATTERNS = [
    r"(^|/)tests?(/|$)",
    r"(^|/)__tests__(/|$)",
    r"(^|/)spec(/|$)",
    r"(^|/)e2e(/|$)",
    r"(^|/)fixtures?(/|$)",
    r"(^|/)testdata(/|$)",
    r"(^|/)__mocks__(/|$)",
    r"\.(test|spec)\.[^/]+$",
    r"_test\.[^/]+$",
    r"(^|/)test_[^/]+\.py$",
    r"(^|/)conftest\.py$",
]

DEFAULT_NON_RUNTIME_PATTERNS = [
    r"(^|/)(node_modules|vendor|third_party|\.venv|venv|dist|build|target|out|coverage|__pycache__)(/|$)",
    r"(^|/)(docs?|examples?|samples?|benchmarks?|benches)(/|$)",
    r"(^|/)(scripts?|tools?|hack)(/|$)",
    r"(^|/)(data|assets)/.*\.(json|sqlite|sqlite3|db|csv|tsv|parquet|bin|png|jpg|jpeg|webp|gif|ico|woff2?|ttf|otf)$",
    r"\.(min|bundle)\.[^/]+$",
    r"\.d\.ts$",
    r"(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|bun\.lock|uv\.lock|Cargo\.lock|poetry\.lock)$",
    r"(^|/)(vite|vitest|jest|playwright|webpack|rollup|tsup|eslint|oxlint|prettier|tsconfig|babel|tailwind|postcss).*\.[^/]+$",
    r"(^|/)(setup\.py|hatch_build\.py|noxfile\.py|fabfile\.py|conanfile\.py)$",
]


def run_git(repo: Path, args: list[str]) -> str:
    res = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout


def compile_patterns(patterns: list[str]) -> list[re.Pattern[str]]:
    return [re.compile(p) for p in patterns]


def classify_path(
    path: str,
    include_prefixes: list[str],
    test_re: list[re.Pattern[str]],
    non_runtime_re: list[re.Pattern[str]],
    extra_exclude_re: list[re.Pattern[str]],
) -> tuple[str, str] | None:
    """Return ('test' | 'runtime', language) or None if ignored/non-code."""
    ext = Path(path).suffix.lower()
    if ext not in LANGUAGE_MAP:
        return None
    lang, _ = LANGUAGE_MAP[ext]

    if any(r.search(path) for r in test_re):
        return ("test", lang)

    if include_prefixes and not any(path == p or path.startswith(p.rstrip("/") + "/") for p in include_prefixes):
        return None

    if any(r.search(path) for r in non_runtime_re):
        return None
    if any(r.search(path) for r in extra_exclude_re):
        return None

    return ("runtime", lang)


def count_lines(raw_bytes: bytes, ext: str) -> tuple[int, int]:
    """Return (physical_lines, non_blank_non_comment_lines)."""
    if b"\x00" in raw_bytes[:8192]:
        return (0, 0)
    text = raw_bytes.decode("utf-8", errors="replace")
    lines = text.splitlines()
    phys = len(lines)
    _, style = LANGUAGE_MAP.get(ext, ("Other", "none"))

    code = 0
    in_block = False
    py_doc: str | None = None

    for raw in lines:
        s = raw.strip()
        if not s:
            continue

        if style == "hash":
            if ext in (".py", ".pyi"):
                if py_doc is not None:
                    if py_doc in s:
                        py_doc = None
                    continue
                if s.startswith("#"):
                    continue
                if s.startswith(('"""', "'''")):
                    q = s[:3]
                    if s.count(q) == 1:
                        py_doc = q
                    continue
            elif s.startswith("#"):
                continue
            code += 1
        elif style in ("cstyle", "css"):
            if in_block:
                if "*/" in s:
                    in_block = False
                    after = s.split("*/", 1)[1].strip()
                    if after and (style == "css" or not after.startswith("//")):
                        code += 1
                continue
            if s.startswith("/*"):
                if "*/" not in s:
                    in_block = True
                else:
                    after = s.split("*/", 1)[1].strip()
                    if after and (style == "css" or not after.startswith("//")):
                        code += 1
                continue
            if style == "cstyle" and s.startswith("//"):
                continue
            code += 1
        elif style == "slash":
            if s.startswith("//"):
                continue
            code += 1
        elif style == "sql":
            if s.startswith("--"):
                continue
            code += 1
        elif style == "html":
            if in_block:
                if "-->" in s:
                    in_block = False
                    after = s.split("-->", 1)[1].strip()
                    if after:
                        code += 1
                continue
            if s.startswith("<!--"):
                if "-->" not in s:
                    in_block = True
                else:
                    after = s.split("-->", 1)[1].strip()
                    if after:
                        code += 1
                continue
            code += 1
        else:
            code += 1

    return (phys, code)


class BlobCounter:
    def __init__(self, repo: Path) -> None:
        self.repo = repo
        self.cache: dict[tuple[str, str], tuple[int, int]] = {}
        self.proc = subprocess.Popen(
            ["git", "-C", str(repo), "cat-file", "--batch"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

    def count(self, blob_sha: str, ext: str) -> tuple[int, int]:
        key = (blob_sha, ext)
        cached = self.cache.get(key)
        if cached is not None:
            return cached

        assert self.proc.stdin is not None and self.proc.stdout is not None
        self.proc.stdin.write(f"{blob_sha}\n".encode("ascii"))
        self.proc.stdin.flush()
        header = self.proc.stdout.readline().decode("utf-8", errors="replace").strip()
        parts = header.split()
        if len(parts) < 3 or parts[1] == "missing":
            self.cache[key] = (0, 0)
            return (0, 0)
        size = int(parts[2])
        payload = self.proc.stdout.read(size)
        self.proc.stdout.read(1)  # trailing LF
        counts = count_lines(payload, ext)
        self.cache[key] = counts
        return counts

    def close(self) -> None:
        if self.proc.stdin:
            self.proc.stdin.close()
        self.proc.wait()


def parse_commits(repo: Path, ref: str, all_commits: bool) -> list[tuple[str, str, str]]:
    args = ["log", "--reverse", "--format=%H|%ci|%s"]
    if not all_commits:
        args.insert(1, "--first-parent")
    args.append(ref)
    out = run_git(repo, args)
    commits: list[tuple[str, str, str]] = []
    for line in out.splitlines():
        if not line.strip():
            continue
        sha, cdate, subj = line.split("|", 2)
        commits.append((sha, cdate, subj))
    return commits


def sample_commits(
    commits: list[tuple[str, str, str]],
    mode: str,
    max_points: int,
) -> list[tuple[str, str, str]]:
    if not commits:
        return []
    n = len(commits)
    if mode == "all" or (mode == "auto" and n <= max_points):
        return commits

    if mode in ("day", "week", "month"):
        buckets: dict[str, tuple[str, str, str]] = {}
        for item in commits:
            dt = datetime.fromisoformat(item[1])
            if mode == "day":
                key = dt.strftime("%Y-%m-%d")
            elif mode == "week":
                iso = dt.isocalendar()
                key = f"{iso.year}-W{iso.week:02d}"
            else:
                key = dt.strftime("%Y-%m")
            buckets[key] = item
        sampled = list(buckets.values())
        if sampled[0][0] != commits[0][0]:
            sampled.insert(0, commits[0])
        if sampled[-1][0] != commits[-1][0]:
            sampled.append(commits[-1])
        if len(sampled) <= max_points:
            return sampled
        commits = sampled
        n = len(commits)

    # Evenly spaced sampling preserving first and last commit
    if max_points <= 2:
        return [commits[0], commits[-1]] if n > 1 else [commits[0]]
    indices = sorted({0, n - 1, *(round(i * (n - 1) / (max_points - 1)) for i in range(max_points))})
    return [commits[i] for i in indices]


def measure_tree(
    repo: Path,
    sha: str,
    counter: BlobCounter,
    include_prefixes: list[str],
    test_re: list[re.Pattern[str]],
    non_runtime_re: list[re.Pattern[str]],
    extra_exclude_re: list[re.Pattern[str]],
) -> tuple[dict, list[tuple[int, str, str]]]:
    raw = run_git(repo, ["ls-tree", "-r", "-z", sha])
    entries = [e for e in raw.split("\0") if e]

    rt_phys = 0
    rt_code = 0
    rt_files = 0
    test_phys = 0
    by_lang: dict[str, int] = defaultdict(int)
    file_sizes: list[tuple[int, str, str]] = []

    for entry in entries:
        meta, path = entry.split("\t", 1)
        parts = meta.split()
        if len(parts) < 3 or parts[1] != "blob":
            continue
        blob_sha = parts[2]
        cls = classify_path(path, include_prefixes, test_re, non_runtime_re, extra_exclude_re)
        if cls is None:
            continue
        bucket, lang = cls
        ext = Path(path).suffix.lower()
        phys, code = counter.count(blob_sha, ext)
        if bucket == "test":
            test_phys += phys
        else:
            rt_phys += phys
            rt_code += code
            rt_files += 1
            by_lang[lang] += phys
            file_sizes.append((phys, path, lang))

    return (
        {
            "runtime_lines": rt_phys,
            "runtime_code": rt_code,
            "runtime_files": rt_files,
            "test_lines": test_phys,
            "by_lang": dict(sorted(by_lang.items(), key=lambda kv: (-kv[1], kv[0]))),
        },
        sorted(file_sizes, reverse=True),
    )


def measure_working_tree(
    repo: Path,
    include_prefixes: list[str],
    test_re: list[re.Pattern[str]],
    non_runtime_re: list[re.Pattern[str]],
    extra_exclude_re: list[re.Pattern[str]],
) -> tuple[bool, dict, list[tuple[int, str, str]]]:
    dirty = bool(run_git(repo, ["status", "--short"]).strip())
    if not dirty:
        return False, {}, []

    files = run_git(repo, ["ls-files", "-z", "--cached", "--others", "--exclude-standard"]).split("\0")
    rt_phys = 0
    rt_code = 0
    rt_files = 0
    test_phys = 0
    by_lang: dict[str, int] = defaultdict(int)
    file_sizes: list[tuple[int, str, str]] = []

    for rel in files:
        if not rel:
            continue
        full = repo / rel
        if not full.is_file():
            continue
        cls = classify_path(rel, include_prefixes, test_re, non_runtime_re, extra_exclude_re)
        if cls is None:
            continue
        bucket, lang = cls
        ext = Path(rel).suffix.lower()
        phys, code = count_lines(full.read_bytes(), ext)
        if bucket == "test":
            test_phys += phys
        else:
            rt_phys += phys
            rt_code += code
            rt_files += 1
            by_lang[lang] += phys
            file_sizes.append((phys, rel, lang))

    return (
        True,
        {
            "runtime_lines": rt_phys,
            "runtime_code": rt_code,
            "runtime_files": rt_files,
            "test_lines": test_phys,
            "by_lang": dict(sorted(by_lang.items(), key=lambda kv: (-kv[1], kv[0]))),
        },
        sorted(file_sizes, reverse=True),
    )


def format_label(cdate: str, multi_month: bool) -> str:
    dt = datetime.fromisoformat(cdate)
    if multi_month:
        return dt.strftime("%Y-%m-%d")
    return dt.strftime("%m/%d %H:%M")


def main() -> int:
    parser = argparse.ArgumentParser(description="Plot/measure runtime LOC (excluding tests) across git history.")
    parser.add_argument("--repo", default=".", help="Path to git repository (default: .)")
    parser.add_argument("--ref", default="HEAD", help="Git ref to trace history from (default: HEAD)")
    parser.add_argument("--all-commits", action="store_true", help="Include merged branch commits instead of --first-parent")
    parser.add_argument("--include-dir", action="append", default=[], help="Only count runtime files under prefix (repeatable)")
    parser.add_argument("--exclude-pattern", action="append", default=[], help="Extra regex path exclusion (repeatable)")
    parser.add_argument(
        "--sample",
        choices=["auto", "all", "day", "week", "month"],
        default="auto",
        help="Sampling mode (default: auto)",
    )
    parser.add_argument("--max-points", type=int, default=35, help="Max commit points to emit in auto/sampled modes (default: 35)")
    parser.add_argument("--no-working-tree", action="store_true", help="Do not append uncommitted working tree point")
    parser.add_argument("--top-files", type=int, default=12, help="Show top N largest runtime files for sanity check (default: 12)")
    parser.add_argument("--format", choices=["table", "json"], default="table", help="Output format")
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    commits = parse_commits(repo, args.ref, args.all_commits)
    if not commits:
        print("No commits found.", file=sys.stderr)
        return 1

    sampled = sample_commits(commits, args.sample, args.max_points)
    first_dt = datetime.fromisoformat(sampled[0][1])
    last_dt = datetime.fromisoformat(sampled[-1][1])
    multi_month = (last_dt - first_dt).days > 14

    test_re = compile_patterns(DEFAULT_TEST_PATTERNS)
    non_runtime_re = compile_patterns(DEFAULT_NON_RUNTIME_PATTERNS)
    extra_exclude_re = compile_patterns(args.exclude_pattern)

    counter = BlobCounter(repo)
    points: list[dict] = []
    latest_files: list[tuple[int, str, str]] = []
    try:
        for sha, cdate, subj in sampled:
            stats, files = measure_tree(
                repo,
                sha,
                counter,
                args.include_dir,
                test_re,
                non_runtime_re,
                extra_exclude_re,
            )
            latest_files = files
            points.append(
                {
                    "sha": sha[:7],
                    "timestamp": cdate[:16],
                    "label": format_label(cdate, multi_month),
                    "subject": subj,
                    **stats,
                }
            )
    finally:
        counter.close()

    if not args.no_working_tree:
        dirty, wt_stats, wt_files = measure_working_tree(
            repo,
            args.include_dir,
            test_re,
            non_runtime_re,
            extra_exclude_re,
        )
        if dirty:
            latest_files = wt_files
            points.append(
                {
                    "sha": "WT*",
                    "timestamp": "uncommitted",
                    "label": "Working*",
                    "subject": "Uncommitted working tree",
                    **wt_stats,
                }
            )

    # Top languages across final point
    final_langs = list(points[-1]["by_lang"].keys())

    if args.format == "json":
        payload = {
            "repo": str(repo),
            "ref": args.ref,
            "total_first_parent_commits": len(commits),
            "sampled_points": len(points),
            "languages": final_langs,
            "points": points,
            "top_runtime_files": [
                {"lines": lines, "path": path, "language": lang}
                for lines, path, lang in latest_files[: args.top_files]
            ],
        }
        print(json.dumps(payload, indent=2))
        return 0

    top_langs = final_langs[:4]
    lang_hdr = " | ".join(f"{l[:10]:>10}" for l in top_langs)
    print(f"Repo: {repo} | Total commits: {len(commits)} | Sampled points: {len(points)}")
    print(f"{'SHA':7} | {'Timestamp':16} | {'RT_Lines':8} | {'RT_Code':8} | {'Files':5} | {'Tests_Excl':10} | {lang_hdr} | Subject")
    print("-" * (82 + 13 * len(top_langs) + 32))
    for p in points:
        lang_vals = " | ".join(f"{p['by_lang'].get(l, 0):10d}" for l in top_langs)
        print(
            f"{p['sha']:7} | {p['timestamp']:16} | {p['runtime_lines']:8d} | {p['runtime_code']:8d} | "
            f"{p['runtime_files']:5d} | {p['test_lines']:10d} | {lang_vals} | {p['subject'][:40]}"
        )

    if args.top_files > 0 and latest_files:
        print(f"\nTop {min(args.top_files, len(latest_files))} largest runtime files (sanity-check for vendored/generated blobs):")
        for lines, path, lang in latest_files[: args.top_files]:
            print(f"  {lines:6d}  {lang:12s}  {path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
