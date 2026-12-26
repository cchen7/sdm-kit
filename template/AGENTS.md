# AGENTS.md

## Project
<!-- Record the product, local run command, checks and important constraints here. -->

<!-- SDM:BEGIN · delivery rules · change only with PM approval -->
## Delivery rules (SDM)

Use [sdm](.agents/skills/sdm/SKILL.md) for implementation, resuming, review and integration. Follow the project's own engineering conventions. Speak the user's language.

- Keep questions, planning and status read-only. For a clear implementation request, state scope and acceptance briefly and proceed within existing authority. Ask only about material ambiguity, changed scope or additional risk.
- Run `bash .agents/skills/sdm/scripts/preflight.sh` before implementation and on resume. Preserve existing work. One work branch and committed plan per item. Never commit directly to main/master.
- Checkpoint meaningful progress. Run `bash .agents/skills/sdm/scripts/verify.sh` on the committed candidate. Preserve checks and report actual evidence and gaps.
- On 评审 use an independent, read-only reviewer (`sdm-reviewer`, Codex `fork_turns="none"` when available). If isolation is unavailable, use a fresh session or /clear with a clean context. Return findings in chat.
- Require authorization for publishing, merging, destructive actions and changes outside the project.
<!-- SDM:END -->
