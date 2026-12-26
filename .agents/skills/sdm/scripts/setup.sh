#!/usr/bin/env bash
# Reinstall the project Git guards, CLI skill and reviewer entries.
root=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "SDM setup: not a git repository" >&2; exit 1; }
cd "$root" || exit 1
G=.agents/skills/sdm/hooks/guard.sh
hooks=$(git rev-parse --git-path hooks) || exit 1
rc=0
if git config --get core.hooksPath >/dev/null 2>&1; then
  echo "SDM setup: core.hooksPath is set; existing hooks were left intact. Resolve the hook configuration before installing the guard." >&2
  rc=1
elif [ -L "$hooks" ] || ! mkdir -p "$hooks"; then
  echo "SDM setup: cannot use the repository hooks directory: $hooks" >&2
  rc=1
else
  for h in pre-commit pre-push; do
    f=$hooks/$h
    if [ -L "$f" ] || { [ -e "$f" ] && { [ ! -f "$f" ] || ! grep -q '^# SDM-GUARD' "$f"; }; }; then
      echo "SDM setup: $f belongs to another tool and was not replaced." >&2
      rc=1
    elif cmp -s "$f" "$G" && [ -x "$f" ]; then
      echo "SDM setup: $h guard OK"
    elif cp "$G" "$f" && chmod +x "$f"; then
      echo "SDM setup: installed $h guard"
    else
      rc=1
    fi
  done
fi

link=.claude/skills/sdm
target=../../.agents/skills/sdm
if [ -L .claude ] || [ -L .claude/skills ]; then
  echo "SDM setup: use a project-local directory for .claude/skills." >&2
  rc=1
elif [ -L "$link" ] && [ "$(readlink "$link")" = "$target" ] && [ -f "$link/SKILL.md" ]; then
  echo "SDM setup: Claude Code skill link OK"
elif [ -e "$link" ] || [ -L "$link" ]; then
  echo "SDM setup: $link already exists and was not replaced. Use it or move it before installing the SDM link." >&2
  rc=1
elif [ -f .agents/skills/sdm/SKILL.md ] && mkdir -p .claude/skills && ln -s "$target" "$link"; then
  echo "SDM setup: linked $link → .agents/skills/sdm"
else
  echo "SDM setup: could not link the Claude Code skill." >&2
  rc=1
fi

reviewer=.claude/agents/sdm-reviewer.md
reviewer_target=../../.agents/skills/sdm/agents/sdm-reviewer.md
if [ -L .claude ] || [ -L .claude/agents ]; then
  echo "SDM setup: use a project-local directory for .claude/agents." >&2
  rc=1
elif [ -L "$reviewer" ] && [ "$(readlink "$reviewer")" = "$reviewer_target" ] && [ -f "$reviewer" ]; then
  echo "SDM setup: reviewer subagent link OK"
elif [ -e "$reviewer" ] || [ -L "$reviewer" ]; then
  echo "SDM setup: $reviewer already exists and was not replaced. Use it or move it before installing the SDM link." >&2
  rc=1
elif [ -f .agents/skills/sdm/agents/sdm-reviewer.md ] && mkdir -p .claude/agents && ln -s "$reviewer_target" "$reviewer"; then
  echo "SDM setup: linked $reviewer → .agents/skills/sdm/agents/sdm-reviewer.md"
else
  echo "SDM setup: could not link the reviewer subagent." >&2
  rc=1
fi

# Codex opens the role with no-follow at spawn time. The first line identifies an
# unedited generated copy so upgrades never replace a project-owned role.
install_codex_reviewer() {
  local dest=.codex/agents/sdm-reviewer.toml src=.agents/skills/sdm/agents/sdm-reviewer.toml
  local marker='# SDM generated reviewer ' hash old tmp
  if [ -L .codex ] || [ -L .codex/agents ] || [ -L "$src" ] || [ ! -f "$src" ]; then
    echo "SDM setup: expected project-local .codex/agents and a regular $src." >&2
    return 1
  fi
  hash=$(git hash-object --no-filters "$src") || return 1
  if [ -L "$dest" ] && [ "$(readlink "$dest")" = "../../$src" ]; then
    echo "SDM setup: migrating the legacy Codex reviewer link"
  elif [ -f "$dest" ] && [ ! -L "$dest" ] &&
       old=$(tail -n +2 "$dest" | git hash-object --stdin) &&
       [ "$(head -n 1 "$dest")" = "$marker$old" ]; then
    [ "$hash" != "$old" ] || { echo "SDM setup: Codex reviewer OK"; return 0; }
  elif [ -e "$dest" ] || [ -L "$dest" ]; then
    echo "SDM setup: $dest already exists and was not replaced. Preserve local edits before installing the SDM copy." >&2
    return 1
  fi
  mkdir -p .codex/agents || return 1
  tmp=$(mktemp "$dest.XXXXXX") || return 1
  if { printf '%s%s\n' "$marker" "$hash" && cat "$src"; } > "$tmp" && mv -f "$tmp" "$dest"; then
    echo "SDM setup: installed $dest"
  else
    rm -f "$tmp"
    echo "SDM setup: could not install $dest." >&2
    return 1
  fi
}
install_codex_reviewer || rc=1
exit "$rc"
