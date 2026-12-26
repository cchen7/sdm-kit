# SDM Kit

This repository ships the `sdm` delivery skill and a project-local installer. Use [.agents/skills/sdm/SKILL.md](.agents/skills/sdm/SKILL.md) for work items, handoffs and reviews. Respect the requested mode and existing authorization.

- Edit `.agents/skills/sdm/` directly. The Claude entries are links. Codex requires a regular `.codex/agents/sdm-reviewer.toml`. Regenerate it with `bash .agents/skills/sdm/scripts/setup.sh` after role changes and commit the copy with its source. Keep reviewer behavior in the shared verification reference.
- `template/` is for downstream projects. Keep its managed AGENTS.md block short. Preserve project-owned instructions, agents, workflows and hooks on installation and update.
- Run `make test` for the disposable Git repository tests, then `bash .agents/skills/sdm/scripts/verify.sh` on the committed candidate. Exercise fresh installation and repeated upgrade before shipping. Report skipped tools and distinguish role discovery from an actual review.
