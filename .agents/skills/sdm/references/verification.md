# Verification and review (SDM)

Read before the first verify in a project, when verify fails or finds nothing, and when reviewing.

## What verify.sh does
1. Pin the full commit ID and branch. Locally require preflight and a clean checkout. CI skips branch and hook prerequisites and tolerates untracked setup files. Both modes check tracked files, the index and checked-out submodules before and after checks, overriding submodule ignore settings. Preflight and verification refuse an index with `assume-unchanged` or `skip-worktree` entries because status can omit edits. For sparse checkouts use a separate full checkout. Preserve the user's index flags.
2. Discover the repo's own checks:
   - A root `Makefile` defining any of `test:` `lint:` `build:` → only those targets. Use this for multi-stack repos or unusual commands.
   - Otherwise every detected stack contributes:
     - Shell: use the first of `tests/run.sh`, `test/run.sh`, `scripts/test.sh`, `test.sh`. Without a suite runner, run `test_*.sh` / `*_test.sh` and Bats suites (`*.bats`) directly under `tests/` and `test/`. Shell entry scripts must be executable; the shebang selects the interpreter. Bats must be on PATH for a Bats suite. Source or syntax checks alone are not tests.
     - `package.json` scripts `test`, `lint`, `typecheck`, `build`, run with npm / pnpm / yarn / bun (chosen by lockfile)
     - Python: use `python -m pytest -q` for a pytest configuration, conftest or declared pytest dependency. Otherwise discover unittest cases from the first conventional test root (`tests/`, `test/`, then the project root) containing `test*.py`; a `tests/` or `test/` package can also contain nested test modules. Empty unittest collection fails. Use a Makefile for other layouts or multiple independent roots. Configured Ruff runs as lint. The runner prefers a uv lock, Poetry lock, local `.venv`, then `python3`.
     - Rust: a root `Cargo.toml` runs `cargo test`, available Clippy, and `cargo build`; Cargo's default workspace member selection is preserved. Use a Makefile for custom features, targets or all members when the workspace specifies a subset.
     - Go: a root `go.mod` runs `go test ./...`, `go vet ./...` and `go build ./...`. With a root `go.work` and workspace mode enabled, run each check over the workspace's in-repository modules, including layouts without a root module. A workspace referencing another checkout requires an explicit scope; use a Makefile.
     - Swift manifests at `Package.swift` or `Packages/*/Package.swift`: `swift test --package-path <dir>` for each. Native app builds, UI runs, signing and project-specific guardrails require the project's own entry points and host.
   - No test command → FAIL. A detected test runner that is unavailable or exits unsuccessfully also fails verification. Missing optional lint/build is reported, not fatal.
3. Run each check with `CI=true` and no stdin (no watch modes); print the tail of any failure; full logs go to a temp folder.
4. When a comparison base is available, scan its merge base with HEAD: referee changes (AGENTS.md, sdm files, CI, Makefile, check scripts and configs), deleted tests, added skip/only markers and lint suppressions, size (> 30 files or > 1000 changed lines, lockfiles excluded).
5. Recheck the branch, HEAD and checkout before printing EVIDENCE. A changed candidate fails even if all commands passed. Local non-ignored untracked files count as changes. These start/end checks cannot detect edits that are undone during a run. Keep other writers out of the checkout during verification.

Preflight and local verification share the resolver's `--base-ref` mode. It selects refs/heads/main or refs/heads/master, preferring its locally known origin ref when strictly ahead, and falls back to refs/remotes/origin/main or refs/remotes/origin/master. It never fetches. The comparison starts at the merge base (`BASE`). The selected branch tip (`BASE_TIP`) can be newer. In CI use `SDM_BASE_SHA=<full base commit>` with both histories available. An invalid explicit base fails. Without a comparison base the scan is marked NOT RUN. Record a separate comparison before concluding checks were preserved.

Match the complete evidence range to review-target.sh. Any new commit requires fresh verification. CI may exercise a synthetic merge commit. Record the exact commit tested and the PR head separately. Reconcile the difference before integration.

## When verify fails or finds nothing
- Read the failing log and fix the cause, not the check.
- For missing dependencies, check the project's toolchain and existing isolated environments. Use only authorized setup steps. Report skipped tests and unavailable runtimes explicitly, even when the suite exits successfully.
- No discovered test entry: inspect the project's instructions and CI. Reuse existing commands via a thin root Makefile (e.g. `test:` invokes the documented package and tool suites). List checks needing a desktop or special host separately. Bootstrap a runner only if the project actually has no tests.
- Tests must run from a fresh clone: put dependency installation in the CI workflow (or a `make setup` target, which the workflow calls), and keep build outputs in `.gitignore`.

## Warnings need PM attention
verify can PASS with warnings. Each goes into the 验收包 under 风险与注意 with a one-line reason. Some are expected (bootstrap touches CI, Makefile and configs). Unexplained weakening — deleted or skipped tests, loosened lint, edited sdm scripts, hooks or AGENTS.md — is a 必须改 in review.

## Acceptance evidence
For each criterion in plan.md, record the candidate or artifact, evidence source (test, native interaction, PM observation or independent reference), actual result and any gap. A 12-minute sample of a required 30-minute observation is incomplete even if the PM accepts the risk for this release. Preserve that result and record who accepted it, for which version, and when to revisit. A source build alone does not verify the published artifact.

For unattended desktop QA, verify the test process and isolated data location before interacting. If a tool might start the ordinary app or the target cannot be confirmed, leave that case blocked. Separate fixture-based checks from actual input; a PM grant does not change host permissions.

## Review

Use a fresh reviewer or an independent console. Inspect one pinned candidate against the user's promise. The reviewer returns a report in chat only. No edits, staging, commits, checkouts, stashes, worktrees, installs, execution of candidate code or publication. If extra testing is necessary, specify the case for an authorized developer to run in isolation.

1. Prefer supplied `BRANCH`, full `SHA`, `BASE` and `PLAN`. Never run scripts from the reviewed checkout. For a developer handoff only, an independently trusted, self-contained copy of `review-target.sh` outside that checkout can resolve these values from the project directory. Never evaluate the output as shell input. For a review without a handoff, use Git directly.
   - List full refs with `git for-each-ref --format='%(refname)' refs/heads refs/remotes/origin`. Select the base as above, checking ancestry with `git merge-base --is-ancestor`. Resolve its full tip with `git rev-parse --verify "$BASE_REF^{commit}"`.
   - For an unnamed item use `git for-each-ref --no-merged="$BASE_TIP" --format='%(refname)' refs/heads`. Exclude main/master. If empty, try refs/remotes/origin excluding HEAD/main/master. If multiple remain, show committed plan titles and ask which to review.
   - Resolve the selected full branch ref or commit to `SHA` with `git rev-parse --verify --end-of-options "$REF^{commit}"`. Compute `BASE` with `git merge-base "$BASE_TIP" "$SHA"`. Use `docs/work/<id>/plan.md` for a work branch. For a bare commit require exactly one added or modified plan in the comparison. Report missing or ambiguous identifiers without guessing.
2. Check that the supplied commits exist and the plan is readable at the pinned SHA. Inspect Git objects even if the checkout is on another branch. Commands below use the resolved values.

       git rev-parse --verify "$SHA^{commit}"
       git rev-parse --verify "$BASE^{commit}"
       git merge-base --is-ancestor "$BASE" "$SHA"
       git show "$SHA:$PLAN"
       git diff --no-ext-diff --no-textconv --stat "$BASE" "$SHA"
       git log --oneline "$BASE..$SHA"

3. Before reading the developer's tests, derive a counterexample from any important persistence, permissions, privacy or accounting promise. For example, replaying a cumulative total after an upgrade must not double-count earlier calls. Trace the input and expected outcome through the pinned implementation with `git diff --no-ext-diff --no-textconv "$BASE" "$SHA"` and `git show "$SHA:<path>"`. Distinguish static reasoning from execution.
4. Check scope, user-path errors, privacy, data loss and the evidence for each criterion. Inspect changes to tests, CI, hooks, SDM and project rules. Unexplained weakening is a 必须改. Flag missing or mismatched results. A proposed demo alone proves nothing.
5. Give a verdict (可以验收 / 需修改 / 证据不足), concrete impact and findings by severity (必须改 / 建议改 / 可忽略) with `file:line`. List untested cases and next owner. End with BRANCH, full BASE and SHA. Never imply you ran the checks yourself.

The developer relays the report unchanged, records fixes with their tests, and obtains a fresh verdict on a changed candidate. Keep the final verdict in chat, an authorized PR or the merge message. Committing a report alone would change the reviewed SHA.
