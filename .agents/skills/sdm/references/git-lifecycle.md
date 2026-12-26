# Git lifecycle

## Start or resume

One work item has one work branch, one `docs/work/<id>/` directory and at most one PR. Use the project's main or master branch. Commands below use main. Keep recovery independent of the chat window.

1. Inspect `git status --short --branch`, staged and unstaged diffs, the current plan and recent commits. If resuming the same goal, stay on its branch. For a new item, make sure switching will preserve existing work. Avoid moving user edits, implicit stashes and bulk staging. If necessary use an authorized separate checkout or resolve ownership with the user.
2. Start from the current base. On a clean checkout, `git switch main`, then `git pull --ff-only` when tracking a remote and synchronization is appropriate. Stop on divergent history. Use `git switch -c <type>/<id>` with type feature, fix, chore, refactor or docs and a short kebab-case id unused under docs/work/.
3. Commit only the [plan](templates.md) as the branch's first commit. Check the staged diff first. If other work is already staged, keep it out of every commit. Run `bash .agents/skills/sdm/scripts/preflight.sh`. For a fresh clone, restore missing project links and guards with `bash .agents/skills/sdm/scripts/setup.sh` within installation authority. Preserve custom hooks and respect sandbox limits.
4. Commit coherent steps as `<type>: <what changed>`. Include `Next: <remaining work>` in the body when interrupted. Use `git merge refs/heads/main` on the work branch to reconcile changes when necessary. Resolve conflicts there, preserving others' work. Avoid rewriting published history.

## Handoff

Use local mode unless publication to the intended repository is authorized. A configured remote or authenticated CLI establishes capability only. Share the first reviewable commit, scope, evidence, gaps and next owner in chat or an authorized draft PR. Keep independent work moving while awaiting decisions.

Before integration, compare `review-target.sh` with verification and the independent review. `BASE` is the merge base and `BASE_TIP` the selected target commit. If the target has advanced, inspect the combined changes, retest the combined tree and record its tree ID where paths interact. A new work head needs fresh verification and review. Obtain acceptance and merge authority for the candidate.

### GitHub

1. When authorized, push the work branch (`git push origin HEAD`) and open a draft via `gh pr create --draft --base main --title "<type>: <标题>" --body-file <file>`. Keep the same PR for fixes and the final 验收包. Do not send local logs, private data or review comments beyond the authorized scope.
2. Check the actual PR head and target. Run `gh pr checks --watch`. Resolve failures and blocking findings. Update the published evidence after each verified change within authorization.
3. After acceptance and merge authorization, mark the draft ready if needed. Use `gh pr merge <PR> --merge --match-head-commit "$REVIEWED_HEAD"` with the full SHA (omit the strategy for a merge queue). On mismatch review the new head. Wait for the merge, verify what landed and compare any tested tree ID before syncing locally.

### Local

Keep the final verdict and reviewed SHA in the merge message with the 验收包. The developer may record findings alongside their fixes in `docs/work/<id>/review.md`. Keep review-only output out of the working tree.

    # Set WORK_BRANCH, REVIEWED_HEAD and BASE_TIP from the checked handoff.
    # MESSAGE_FILE contains the approved merge message outside the checkout.
    if changes=$(git status --porcelain --untracked-files=normal --ignore-submodules=none) &&
       [ -z "$changes" ] &&
       [ "$(git rev-parse --verify "refs/heads/$WORK_BRANCH^{commit}")" = "$REVIEWED_HEAD" ] &&
       [ "$(git rev-parse --verify refs/heads/main)" = "$BASE_TIP" ]; then
      git switch main && git merge --no-ff "$REVIEWED_HEAD" -F "$MESSAGE_FILE"
    else
      echo "Recheck the checkout, work head and target before merging."
    fi

Check the resulting parents, tree and relevant behavior. On conflict, abort only a merge you started on a clean checkout, reconcile on the work branch and repeat verification and review.

## Cleanup and permissions

Stop only previews started for the item. Clean up only authorized, fully merged branches after verifying the result. Use a fresh chat or `/clear` if useful. Never infer permission for a release, destructive cleanup, force-push, rebase of published commits, discarding changes or altering remotes, hooks or configuration.

## CLI capabilities

Check the installed harness, project trust and effective permissions. Avoid hard-coded models and global settings. Use one developer session plus a fresh reviewer, or two consoles sharing the same objects. Do not run two writers in one checkout.

- [Codex](https://developers.openai.com/codex/subagents) loads `.codex/agents/sdm-reviewer.toml` in supported trusted projects. Discovery can succeed while spawning fails. Codex 0.180.0 [opens the role](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/core/src/agent/role.rs) with [no-follow semantics](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/exec-server/src/regular_file.rs). Keep the generated entry a regular file. Use a fresh context (`fork_turns="none"` where available). The role requests read-only access, but 0.180.0 does not apply sandbox mode among its role overrides. Check actual permissions and use a read-only host session for enforced isolation.
- [Claude Code](https://code.claude.com/docs/en/sub-agents) and [Copilot CLI](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference) share `.claude/agents/sdm-reviewer.md`. Use a fresh subagent without coding history. The tool list retains Read and Bash for Git inspection. Bash can write, so the prompt and tool list alone do not enforce a read-only filesystem. Use a read-only environment when strict enforcement is required. Check for a higher-priority role of the same name.
- If the role, fresh context or required restrictions are unavailable, use a clean independent console with the right permissions. Report any remaining verification gap.
