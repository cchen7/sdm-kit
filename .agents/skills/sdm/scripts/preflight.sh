#!/usr/bin/env bash
# SDM preflight — where am I in the lifecycle, and may I write code now? Read-only.
# Small items keep their scope in the commit. Other items need a plan.
root=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "SDM: not a git repository. PM: run install.sh from the SDM kit."; exit 1; }
cd "$root" || exit 1
SKILL=.agents/skills/sdm; rc=0; warns=""
warn() { warns="$warns  ! $1"$'\n'; }
same() { [ -f "$1" ] && [ "$(git hash-object --no-filters "$1")" = "$(git hash-object --no-filters "$2")" ]; }   # portable cmp
base=$(bash "$SKILL/scripts/review-target.sh" --base-ref)
br=$(git symbolic-ref -q HEAD) || br="(detached)"
br=${br#refs/heads/}
head=$(git rev-parse -q --verify HEAD) || head="(unborn)"
changes=$(git --no-optional-locks status --porcelain --untracked-files=normal --ignore-submodules=none) || exit 1
dirty=$(printf '%s' "$changes" | grep -c .)
[ "$dirty" = 0 ] || warn "Inspect staged, unstaged and untracked files; preserve work outside this task."
hooks=$(git rev-parse --git-path hooks)
for h in pre-commit pre-push; do
  [ -x "$hooks/$h" ] && same "$hooks/$h" "$SKILL/hooks/guard.sh" || { rc=1; warn "guard hook '$h' missing, disabled or modified → bash $SKILL/scripts/setup.sh"; }
done
[ -z "$(git ls-files | grep -vE '^(AGENTS\.md|CLAUDE\.md|\.gitignore|\.agents/|\.claude/|\.codex/|\.github/|docs/)' | head -n 1)" ] &&
  warn "no product code yet → the first work item is chore/bootstrap (references/templates.md#bootstrap)"
re='^(small|feature|fix|chore|refactor|docs)/[a-z0-9][a-z0-9._-]*$'
case $br in
  main|master)
    rc=1; phase=PLAN; next="Confirm scope in a 需求回执; once authorized, git switch -c <type>/<id>"
    [ "$dirty" != 0 ] && next="Check ownership before switching branches. Never commit on $br." ;;
  "(detached)")
    rc=1; phase="-"; next="git switch <work-branch>   (review sessions don't need preflight)" ;;
  *)
    id=${br#*/}; plan=docs/work/$id/plan.md
    [[ $br =~ $re ]] || warn "branch name should be <type>/<id>"
    if [ -n "$base" ]; then
      ahead=$(git rev-list --count "$base..HEAD"); behind=$(git rev-list --count "HEAD..$base")
      [ "$behind" != 0 ] && warn "$base has $behind newer commit(s) → check before integrating"
    fi
    phase=IMPLEMENT
    if [ "$(git cat-file -t "HEAD:$plan" 2>/dev/null)" = blob ]; then
      title=$(git show "HEAD:$plan" | head -n 1)
    elif [[ $br == small/* && $br =~ $re ]]; then
      plan=@commit
      [ "${ahead:-0}" = 0 ] || title=$(git log -1 --format=%s)
    else
      rc=1; phase=ISOLATE; next="Commit $plan before implementation"
    fi
    if [ "$phase" = IMPLEMENT ]; then
      [ "${ahead:-0}" = 0 ] || next=$(git log -1 --format=%B | sed -n 's/^Next:[[:space:]]*//p' | head -n 1)
      next=${next:-"Commit the scoped change and run verify.sh"}
    fi ;;
esac
tree=clean
[ "$dirty" = 0 ] || tree="$dirty uncommitted change(s)"
if ! coverage=$(bash "$SKILL/scripts/check-index.sh"); then
  rc=1; tree=unknown
  next="Inspect hidden changes and preserve the existing index before continuing."
elif [ "$coverage" = sparse ]; then
  tree="sparse ($tree within visible paths)"
  warn "Work only within the visible scope. Use a full checkout for complete verification."
fi
echo "SDM preflight"
echo "  Branch:  $br${base:+   (base: $base)}"
echo "  Commit:  $head"
[ -n "${plan:-}" ] && echo "  Plan:    $plan${title:+   — $title}"
echo "  Tree:    $tree${ahead:+   · $ahead commit(s) on this branch}"
echo "  Phase:   $phase"
echo "  Next:    $next"
printf '%s' "$warns"
if [ $rc = 0 ]; then echo "PREFLIGHT: OK — you may write code on $br"; else echo "PREFLIGHT: NOT READY to write code"; fi
exit $rc
