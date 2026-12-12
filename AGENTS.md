# SDM Kit

This repository ships the `sdm` skill and its installer. `.agents/skills/sdm/` is the source of truth; `.claude/skills/sdm`, `.claude/agents/sdm-reviewer.md` and `.codex/agents/sdm-reviewer.toml` link to it. `template/` contains files for downstream projects. Keep the installer project-local and test it in a disposable Git repository before shipping changes.
