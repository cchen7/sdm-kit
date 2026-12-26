# Verification and review

## Verification

First read the project's instructions and CI. Run documented commands that apply, including native or manual checks outside the script. Match evidence to the user action. A build alone cannot establish runtime behavior.

`verify.sh` runs checks with `CI=true` and no stdin. Use the root Makefile's `test` target to express the project's suite. Existing `lint` and `build` targets run too. Without `make test`, discovery is a fallback, including when a Makefile only defines lint or build.

- Shell suite runners, individual test scripts and Bats, package.json scripts by lockfile, configured pytest or unittest, Ruff, Cargo, Go modules/workspaces and Swift packages are supported. See [the implementation](../scripts/verify.sh) for exact detection. Prefer a project entry point over adding framework rules.
- Verify a clean committed candidate. The script checks branch, HEAD, index and checkout before and after execution, including tracked submodule changes. CI permits untracked setup output. These checks cannot detect edits reverted mid-run. Avoid concurrent writers.
- Local comparison uses the merge base with main/master, preferring a strictly newer known origin ref. CI can supply `SDM_BASE_SHA` with full history. If the scan was skipped, inspect the diff before drawing conclusions. Identify synthetic merge commits separately.

| Result | Decision |
|---|---|
| PASS (0) | Configured checks passed. Report skips and remaining acceptance gaps. |
| FAIL (1) | A check failed, a guard failed or the candidate changed. Resolve before integration. |
| GAP (2) | No supported test entry or sparse checkout. Report what ran and what is missing. Never label this a pass. |

For a gap, use the actual project checks or verify in a full checkout. For a small non-executable change with no applicable suite, show a targeted check and disclose the gap for user acceptance. A gap cannot override required tests, project CI or high-impact verification. Never disable checks or change index flags to obtain a pass.

Size and referee warnings prompt inspection. Explain relevant risks. A warning alone does not require a new work item.

## Review

Use an independent context. Inspect only Git objects. No modifying files or Git state, running checkout scripts, installing dependencies or posting comments. If execution evidence is missing, request a specific check from the developer.

1. Use the supplied branch, full SHA, BASE and scope. If missing, use full refs from `git for-each-ref`, preferring unmerged local work branches then origin. Resolve the target tip and candidate with `git rev-parse --verify` and compute BASE with `git merge-base`. Ask which item if ambiguous. Never execute output as commands.
2. Read `git show "$SHA:$PLAN"` for a plan, or `git log --format=full "$BASE..$SHA"` for a small brief (`PLAN=@commit`). Check against the user's request. A missing ordinary plan, unclear intent or understated risk needs clarification.
3. Inspect `git diff --no-ext-diff --no-textconv "$BASE" "$SHA"`. Check scope, user paths, material counterexamples and any changes to tests or safeguards. Compare actual evidence with the promise. Separate observations from inference.
4. Reserve **必须改** for a violated criterion, concrete regression or material risk such as data loss or misleading evidence. Give the input, impact and file:line. Keep speculative edge cases, style and unrelated improvements advisory. Do not expand the item to fix them.
5. Return 可以验收 / 需修改 / 证据不足 in chat with gaps, next owner and pinned identifiers. The developer fixes blockers and re-verifies. Recheck the affected paths on the new pinned candidate. Never describe a developer self-check as independent review.
