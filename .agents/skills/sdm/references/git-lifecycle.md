# Git lifecycle

## Start or resume

Inspect the checkout, staged and unstaged changes before switching. Stay on a matching work branch. Keep unrelated work out of commits. Avoid automatic stashes, history rewriting and force pushes.

Start from an up-to-date main or master. Use `git pull --ff-only` where appropriate. Isolate one goal on a branch with an unused short id.

- Small change — `git switch -c small/<id>`. Commit the change with its [brief](templates.md#small-change).
- Other work — use `feature/`, `fix/`, `chore/`, `refactor/` or `docs/` and commit the [short plan](templates.md#short-plan) first. Keep an existing plan when resuming.

Preflight must pass before editing product files. Restore missing guards with `bash .agents/skills/sdm/scripts/setup.sh` only within installation authority. Preserve custom hooks. Use meaningful checkpoint commits and `Next:` when interrupted. If switching or staging would disturb other work, isolate it first.

## Integration

Use local mode unless publishing is authorized. Share the first reviewable candidate before stacking dependent work. Record the verified head and target tip. Compare them with the accepted version and any review. Reverify a changed head and renew required reviews. If the target advanced, inspect the combined changes and test the combined tree where paths interact.

### GitHub

Push the work branch and use one PR for the item. Check the actual head, target and required CI. After acceptance and authorization, use `gh pr merge <PR> --merge --match-head-commit "$ACCEPTED_HEAD"` (omit the strategy for a merge queue). Wait until merged. Verify the result before syncing locally.

### Local

Use full branch refs. Check the index and require a clean checkout. With acceptance and merge authority, pin the merge to the accepted SHA. Commands below assume main.

    bash .agents/skills/sdm/scripts/check-index.sh &&
    changes=$(git status --porcelain --untracked-files=normal --ignore-submodules=none) &&
    [ -z "$changes" ] &&
    [ "$(git rev-parse --verify "refs/heads/$WORK_BRANCH^{commit}")" = "$ACCEPTED_HEAD" ] &&
    [ "$(git rev-parse --verify refs/heads/main)" = "$BASE_TIP" ] &&
    git switch main && git merge --no-ff "$ACCEPTED_HEAD"

Record the accepted SHA and any verdict in the merge message. Check parents, tree and behavior. Resolve conflicts on the work branch and repeat verification. Stop previews you started. Clean up only authorized, fully merged branches.

## CLI capabilities

Use a fresh reviewer or a separate console. Check effective permissions. [Codex 0.180.0](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/core/src/agent/role.rs) requires a [regular file](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/exec-server/src/regular_file.rs) for the generated role and can inherit write access. [Claude Code](https://code.claude.com/docs/en/sub-agents) and [Copilot CLI](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference) share a role with Bash for Git inspection. Use a read-only host for enforced isolation.
