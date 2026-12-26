---
name: sdm
description: Deliver a repository change, resume work, report progress, review a pinned candidate or integrate an accepted version. Use for 开工, 继续上次的工作, 进度, 评审, 验收 and 合并.
---

# SDM delivery

The user decides the outcome and acceptance. Follow project conventions for implementation. Keep questions, status and “先出方案” read-only. For clear execution requests, state the intended result and proceed within existing authority. “开工” confirms a proposal.

## Choose by impact

Choose the lightest path that fits the actual consequences. Reassess if scope changes. No mode selection or scoring required from the user.

| Change | Durable scope | Review |
|---|---|---|
| Small, local and easily reversed, e.g. a label or isolated fix | `small/<id>` branch. Describe intent and expected behavior in the change commit. No separate plan. | On request |
| Ordinary feature or multi-step work | Work branch and short `docs/work/<id>/plan.md` with goal, boundaries and acceptance checks | When useful or requested |
| High impact, including migrations, access control, money, destructive changes, major architecture or delivery safeguards | Confirm scope and recovery with the user before the risky step. Record both in the plan and verify in stages. | Independent review required before merge |

A one-line change can be high impact. If a small item grows, commit its plan before continuing. Stricter project checks always apply.

## Deliver

1. Run `bash .agents/skills/sdm/scripts/preflight.sh` on start and resume. [Isolate the item](references/git-lifecycle.md) on a work branch. Preserve existing edits. Resume from the user's latest request, actual diff, plan or commit messages and any `Next:` checkpoint.
2. Try the user action. Run `bash .agents/skills/sdm/scripts/verify.sh` on the committed candidate and cover any project checks it missed. [Verification](references/verification.md) distinguishes failed checks, incomplete coverage and warnings. Never weaken a check.
3. Report the outcome, how it was checked and remaining gaps. One sentence can suffice for a small change. Use [templates](references/templates.md) for bootstrap and larger handoffs. Publish or merge only with authorization for the intended destination and version.

## Independent review

On 评审 or required review, use the pinned commit and its plan or small-change brief. Follow [Review](references/verification.md#review). Never execute the candidate's scripts. A separate review console reads Git objects directly. A developer delegates to an isolated `sdm-reviewer` (Codex `fork_turns="none"` when supported) with identifiers and evidence only. If unavailable, use a clean session or `/clear` where supported. Return findings in chat. Self-checks cannot replace required independent review.
