#!/usr/bin/env bash
# Resolve the review target (BRANCH, SHA, BASE, PLAN) without modifying the working copy.
# Run a trusted copy against the repository in the current directory. Keep it self-contained.
set -e -o pipefail
[ "$#" -le 1 ] || { echo "Usage: bash review-target.sh [--base-ref|branch-or-commit]" >&2; exit 2; }
root=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "SDM review: not a git repository" >&2; exit 1; }
cd "$root" || exit 1

# Share this selection with preflight and verify without executing helpers from the checkout.
base_ref=""
for ref in refs/heads/main refs/heads/master refs/remotes/origin/main refs/remotes/origin/master; do
  base_tip=$(git rev-parse -q --verify "$ref^{commit}") || continue
  base_ref=$ref
  remote=refs/remotes/origin/${ref##*/}
  if [[ $ref == refs/heads/* ]] && remote_tip=$(git rev-parse -q --verify "$remote^{commit}") &&
     [ "$base_tip" != "$remote_tip" ] && git merge-base --is-ancestor "$base_tip" "$remote_tip"; then
    base_ref=$remote
    base_tip=$remote_tip
  fi
  break
done
[ -n "$base_ref" ] || { echo "SDM review: no main/master base branch found" >&2; exit 1; }
if [ "${1:-}" = --base-ref ]; then echo "$base_ref"; exit 0; fi

display_name() {
  local name=${1#refs/heads/}
  printf '%s\n' "${name#refs/remotes/}"
}

plan_for() {
  local ref=$1 sha=$2 mb=$3 clean id p
  clean=${ref#refs/heads/}
  clean=${clean#refs/remotes/}
  clean=${clean#origin/}
  if [[ $clean == */* ]]; then
    id=${clean#*/}
    p="docs/work/$id/plan.md"
    if git cat-file -e "$sha:$p" 2>/dev/null; then printf '%s\n' "$p"; fi
    return 0
  fi
  p=$(git diff --no-ext-diff --no-textconv --name-only --diff-filter=AM "$mb" "$sha" -- 'docs/work/*/plan.md')
  if [ "$(printf '%s\n' "$p" | sed '/^$/d' | wc -l | tr -d ' ')" = 1 ]; then
    printf '%s\n' "$p"
  fi
}

title_for() {
  local sha=$1 p=$2
  [ -n "$p" ] && git cat-file -e "$sha:$p" 2>/dev/null || return 0
  git cat-file blob "$sha:$p" | sed -n '1s/^#[[:space:]]*//; 1p'
}

if [ "$#" -eq 1 ]; then
  # Never fall through to Git's short-name resolution, which can select a tag.
  if [[ $1 == refs/heads/* || $1 == refs/remotes/* || $1 == HEAD ]]; then
    ref=$1
  elif git show-ref --verify --quiet "refs/heads/$1"; then
    ref=refs/heads/$1
  elif git show-ref --verify --quiet "refs/remotes/$1"; then
    ref=refs/remotes/$1
  elif git show-ref --verify --quiet "refs/remotes/origin/$1"; then
    ref=refs/remotes/origin/$1
  elif [[ $1 =~ ^[[:xdigit:]]{4,64}$ ]]; then
    ref=$(git rev-parse --disambiguate="$1")
    [[ $ref =~ ^([[:xdigit:]]{40}|[[:xdigit:]]{64})$ ]] || {
      echo "SDM review: missing or ambiguous commit: $1" >&2; exit 1; }
  else
    echo "SDM review: unknown branch or commit: $1" >&2; exit 1
  fi
  branch=$(display_name "$ref")
  sha=$(git rev-parse -q --verify --end-of-options "$ref^{commit}") || { echo "SDM review: unknown branch or commit: $branch" >&2; exit 1; }
  mb=$(git merge-base "$base_tip" "$sha") || { echo "SDM review: no shared history between $base_ref and $branch" >&2; exit 1; }
else
  candidates=()
  while IFS= read -r b; do
    [ -n "$b" ] || continue
    case $b in refs/heads/main|refs/heads/master) continue ;; esac
    git merge-base --is-ancestor "$b" "$base_tip" 2>/dev/null || candidates+=("$b")
  done < <(git for-each-ref --sort=-committerdate --format='%(refname)' refs/heads)

  if [ "${#candidates[@]}" -eq 0 ]; then
    while IFS= read -r b; do
      [ -n "$b" ] || continue
      case $b in refs/remotes/origin/HEAD|refs/remotes/origin/main|refs/remotes/origin/master) continue ;; esac
      git merge-base --is-ancestor "$b" "$base_tip" 2>/dev/null || candidates+=("$b")
    done < <(git for-each-ref --sort=-committerdate --format='%(refname)' refs/remotes/origin)
  fi

  if [ "${#candidates[@]}" -eq 0 ]; then
    echo "SDM review: no unmerged work branch found (base: $base_ref). Pass a branch or commit explicitly." >&2
    exit 1
  elif [ "${#candidates[@]}" -gt 1 ]; then
    cur=$(git symbolic-ref -q HEAD || true)
    echo "SDM review: multiple unmerged work branches found — ask the PM which item to review:" >&2
    for b in "${candidates[@]}"; do
      s=$(git rev-parse --verify "$b^{commit}")
      m=$(git merge-base "$base_tip" "$s" 2>/dev/null || printf '%s' "$s")
      p=$(plan_for "$b" "$s" "$m")
      t=$(title_for "$s" "$p")
      mark=""; [ "$b" = "$cur" ] && mark=" (checked out)"
      echo "  - $(display_name "$b")${t:+ — $t}$mark" >&2
    done
    exit 1
  fi
  ref=${candidates[0]}
  branch=$(display_name "$ref")
  sha=$(git rev-parse --verify "$ref^{commit}")
  mb=$(git merge-base "$base_tip" "$sha")
fi

plan=$(plan_for "$branch" "$sha" "$mb")
if [ -z "$plan" ] || [ "$(git cat-file -t "$sha:$plan" 2>/dev/null)" != blob ]; then
  echo "SDM review: no unambiguous committed plan for $branch at $sha. Check docs/work/<id>/plan.md." >&2
  exit 1
fi
title=$(title_for "$sha" "$plan")
echo "BRANCH=$branch"
echo "SHA=$sha"
echo "BASE=$mb"
echo "BASE_REF=$base_ref"
echo "BASE_TIP=$base_tip"
echo "PLAN=$plan"
[ -n "$title" ] && echo "TITLE=$title" || true
