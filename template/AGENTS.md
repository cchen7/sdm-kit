# AGENTS.md

## Project
<!-- Filled in by the first work item (chore/bootstrap): what this product is, the stack, how to run it locally. Keep it short. -->

<!-- SDM:BEGIN · delivery rules · change only with PM approval -->
## Delivery rules (SDM)

The user is the PM (product owner, not a developer). You own the engineering; these rules govern only the delivery process. Details: `.agents/skills/sdm/SKILL.md` — read it at the start of every work item, when resuming, and before saying "done".

1. One work item = one branch = one PR = one chat: PLAN → ISOLATE → IMPLEMENT → VERIFY → INTEGRATE. Run `bash .agents/skills/sdm/scripts/preflight.sh` at the start of every session; after merging, have the PM `/clear` (single window) or open a new chat.
2. Never commit to main. Before coding, send the PM a 需求回执 (goal / scope / out of scope / acceptance) and wait for "开工". For a tiny, unambiguous change a one-line 回执 is enough.
3. Stay in scope. Decide reversible things yourself; ask the PM before anything irreversible, costly or outside the plan. Record assumptions and unrelated findings in the PR; don't fix unrelated things.
4. Commit each logical checkpoint. Hand off the first reviewable candidate in the shared PR or local plan before stacking dependent work.
5. Run `bash .agents/skills/sdm/scripts/verify.sh` on the final candidate (and check CI on GitHub). Show the evidence and criterion results; record any PM-accepted gap separately for that version. Never weaken the referee — tests, checks, sdm scripts, hooks, CI, these rules — to get green.
6. Ask the PM before force-push, `reset --hard`, rebasing pushed commits, or deleting unmerged work.
7. Reviews are read-only and context-isolated: in a second window, review the pinned commit directly against plan.md; in a single-window dev session, never self-review in place — delegate to an isolated read-only subagent (`sdm-reviewer`; in Codex pass `agent_type="sdm-reviewer"` with `fork_turns="none"` / `fork_context=false`). Post findings on the PR (local mode: `docs/work/<id>/review.md`).
8. Talk to the PM in Chinese, in plain product language.
<!-- SDM:END -->
