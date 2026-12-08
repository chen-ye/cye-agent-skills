---
name: runtime-loc-history
description: This skill should be used when the user asks to "plot LOC over time", "plot runtime LOC", "count lines of code over time", "measure codebase growth", "chart code size history", "runtime lines excluding tests", or wants a read-only historical breakdown of shipped runtime code across git commits.
---

# Runtime LOC History

Measure and plot a repository's runtime lines of code (excluding tests, dev/build scripts, docs, vendored dependencies, and static data blobs) across git history, presenting the trend with an `openui-lang` chart and paired commit table.

## Core Invariants

1. **Stay strictly read-only.** Never modify tracked files, switch branches, stash, create commits, or write temporary artifacts inside the target repository.
2. **Verify runtime boundaries against project manifests before trusting defaults.** Read `pyproject.toml`, `package.json`, `Cargo.toml`, `go.mod`, or build manifests to confirm which directories ship at runtime and which hold tooling, docs, fixtures, or vendored assets.
3. **Audit the largest counted files.** Inspect the top runtime files output by the measurement script to ensure no generated bundles, minified assets, icon dumps, or static data files were mistakenly included.
4. **Separate committed history from dirty working trees.** Keep `HEAD` as a distinct committed milestone and append `Working*` (`WT*`) only when uncommitted changes exist, labeling it explicitly as uncommitted.
5. **Pair charts with tabular evidence.** Present the time series via a fenced `openui-lang` `LineChart` (`root = Stack([...])`) alongside a paired `Table` and concise inflection-point highlights.

---

## Workflow

### Step 1: Confirm Runtime vs. Non-Runtime Boundaries

Inspect the repository root and manifests (`pyproject.toml`, `package.json`, `Cargo.toml`, `go.mod`, `CMakeLists.txt`) to determine:

- **Runtime paths:** e.g., `src/`, `web/src/`, `app/`, `cmd/`, `pkg/`, `internal/`, `crates/`, `web/index.html`, `web/style.css`.
- **Excluded test paths & suffixes:** `tests/`, `test/`, `__tests__/`, `spec/`, `e2e/`, `fixtures/`, `testdata/`, `*.test.*`, `*.spec.*`, `*_test.go`, `test_*.py`.
- **Excluded non-runtime paths:** `scripts/`, `tools/`, `hack/`, `docs/`, `examples/`, `benchmarks/`, `node_modules/`, `vendor/`, `dist/`, `build/`, `target/`, lockfiles, config files, and static data/assets (`*.json` datablocks, `*.sqlite`, binaries).

If the repository uses non-standard directories (e.g., `packages/*/src` alongside `packages/*/scripts`, or generated files inside `src/`), prepare explicit `--include-dir` and `--exclude-pattern` flags for Step 2.

---

### Step 2: Run the Measurement Script

Execute `scripts/runtime_loc.py` from this skill's directory against the target repository. The script uses `git ls-tree -r` and `git cat-file --batch` with blob-SHA memoization, making it fast even on large histories.

For a quick readable summary and largest-file sanity check:

```bash
python3 scripts/runtime_loc.py --repo <repo-path>
```

For machine-readable JSON ready to populate `openui-lang` blocks:

```bash
python3 scripts/runtime_loc.py --repo <repo-path> --format json
```

Useful flags:

- `--ref <ref>`: Trace history from a specific branch or tag (default: `HEAD`).
- `--all-commits`: Walk all reachable commits instead of `--first-parent` (use only when branch merges should not be collapsed onto the mainline timeline).
- `--include-dir <prefix>`: Restrict runtime measurement to specific directory prefixes (repeatable).
- `--exclude-pattern <regex>`: Exclude additional path regexes from runtime counts (repeatable).
- `--sample <auto|all|day|week|month>`: Control commit sampling. `auto` (default) emits every first-parent commit up to `--max-points` (`35`), then downsamples evenly while preserving the first and last commits. Use `day`, `week`, or `month` for multi-month repositories to align points to calendar boundaries.
- `--max-points <int>`: Cap sampled points (default: `35`).
- `--no-working-tree`: Omit the uncommitted working-tree (`WT*`) data point.
- `--top-files <int>`: Number of largest runtime files to list for boundary verification (default: `12`).

---

### Step 3: Validate the Numbers

Before building the chart, verify three checks against the script output:

1. **Sanity-check `top_runtime_files`:** Confirm every top file is genuine authored runtime source code. If a generated file, vendored dependency, or large fixture appears, re-run with `--exclude-pattern` and note the exclusion.
2. **Check timestamp spacing:** Note whether history spans hours/days (keep `%m/%d %H:%M` labels across commits) or weeks/months (use `--sample week` or `--sample month` with `YYYY-MM-DD` labels so the x-axis stays uniform and legible).
3. **Inspect large deltas:** For the biggest step changes between consecutive points, check `git show --stat <sha>` or `git log` subjects so the summary explains *why* the codebase jumped (e.g., module split, new subsystem, refactor, or vendoring removal).

---

### Step 4: Present Chart, Paired Table, and Inflection Points

Render the output using an `openui-lang` block (`root = Stack([...])`) surrounded by brief Markdown explanation:

1. **Scope statement (Markdown):** Name the included runtime paths, excluded test/script/data paths (quoting excluded test LOC at `HEAD`), and whether `Working*` reflects uncommitted changes.
2. **Top KPI `Row` (`Stat` cards):**
   - `HEAD` runtime lines (and delta vs. initial commit)
   - `Working Tree` lines (only when dirty, showing delta vs. `HEAD`)
   - Top 1–2 runtime language/layer shares (e.g., TypeScript vs. Python)
3. **`LineChart` inside a `Card`:**
   - Plot `Total Runtime` plus the top 2–3 language/layer `Series` in physical lines (keep series count `<= 4` so lines stay legible).
   - State in a `Callout` whether values represent physical lines and cite the corresponding non-blank/non-comment code LOC (`RT_Code`) at `HEAD`.
4. **Paired `Table` inside a `Card`:**
   - Include columns `["Commit", "Timestamp", "Runtime (lines)", "Code (no comments)", <Top Languages...>, "Files"]` for all plotted points (or put `> 25` rows inside `Details` if space is tight).
5. **Key Inflection Points (Markdown):** List 3–5 concrete commits with the largest jumps or architectural shifts, citing exact SHAs, timestamps, line deltas, and verified commit subjects.
