#!/usr/bin/env bash
# SDM verify — run the repo's configured checks and print candidate evidence.
# Usage: bash .agents/skills/sdm/scripts/verify.sh   Exit 0 = PASS.   Details: references/verification.md
root=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "SDM-VERIFY: FAIL — not a git repository"; exit 1; }
cd "$root" || exit 1
SKILL=.agents/skills/sdm; LOG=$(mktemp -d "${TMPDIR:-/tmp}/sdm-verify.XXXXXX") || exit 1
checks=(); rows=(); warns=(); kinds=" "; fail=0

# Pin the candidate before preflight. Checks may share a checkout with another session.
sha=$(git rev-parse --verify 'HEAD^{commit}') || { echo "SDM-VERIFY: FAIL — no candidate commit"; exit 1; }
branch=$(git symbolic-ref -q HEAD || echo detached)
# Lowercase tags indicate assume-unchanged. S indicates skip-worktree. Check
# gitlinks as well as files within populated submodules, without changing flags.
index_is_visible() (
  set -o pipefail
  {
    git ls-files -v || exit 1
    if [ -f .gitmodules ]; then git -c submodule.active=. ls-files -v --recurse-submodules; fi
  } | { LC_ALL=C grep -E '^[a-zS] ' >/dev/null; [ "$?" = 1 ]; }
)
candidate_status() {
  if ! index_is_visible; then
    echo "SDM: cannot validate the index. Check for assume-unchanged or skip-worktree entries with git ls-files -v and use a full checkout." >&2
    return 1
  fi
  # Override repository ignore settings. Only CI may leave untracked setup outputs.
  if [ -n "${CI:-}" ]; then
    git --no-optional-locks status --porcelain --untracked-files=no --ignore-submodules=untracked
  else
    git --no-optional-locks status --porcelain --untracked-files=normal --ignore-submodules=none
  fi
}

# 1 · Gate: require a clean candidate. CI does not need a work branch or local hooks.
if [ -z "${CI:-}" ]; then
  bash "$SKILL/scripts/preflight.sh" >"$LOG/preflight.txt" 2>&1 || { cat "$LOG/preflight.txt"; echo "SDM-VERIFY: FAIL — preflight not OK"; exit 1; }
fi
changes=$(candidate_status) || { echo "SDM-VERIFY: FAIL — cannot inspect working tree"; exit 1; }
if [ -n "$changes" ]; then
  printf '%s\n' "$changes" | head -n 20
  echo "SDM-VERIFY: FAIL — uncommitted changes; isolate the candidate and preserve unrelated work"
  exit 1
fi

# A requested comparison must be possible; a shallow/missing base is not a clean scan.
base=${SDM_BASE_SHA:-}; mb=""
if [ -n "$base" ]; then
  if ! [[ $base =~ ^([[:xdigit:]]{40}|[[:xdigit:]]{64})$ ]] || ! mb=$(git merge-base "$sha" "$base" 2>/dev/null); then
    echo "SDM-VERIFY: FAIL — SDM_BASE_SHA must be a full commit ID with available shared history." >&2
    exit 1
  fi
elif [ -z "${CI:-}" ] && base=$(bash "$SKILL/scripts/review-target.sh" --base-ref); then
  mb=$(git merge-base "$sha" "$base") || { echo "SDM-VERIFY: FAIL — no shared history with $base"; exit 1; }
fi

# 2 · Discover checks. A root Makefile defining test/lint/build wins; otherwise every detected stack contributes.
add() { checks+=("$1|$2"); }
if [ -f Makefile ] && grep -Eq '^(test|lint|build)[[:space:]]*:' Makefile; then
  for t in test lint build; do grep -Eq "^$t[[:space:]]*:" Makefile && add $t "make $t"; done
else
  # An explicit Shell suite owns its individual tests. Never sweep arbitrary product scripts.
  shell_suite=""
  for entry in tests/run.sh test/run.sh scripts/test.sh test.sh; do
    [ -f "$entry" ] || continue
    shell_suite=$entry; add test "./$entry"; break
  done
  if [ -z "$shell_suite" ]; then
    for dir in tests test; do
      for file in "$dir"/*.sh; do
        [ -f "$file" ] || continue
        case ${file##*/} in test_*.sh|*_test.sh) printf -v quoted '%q' "./$file"; add test "$quoted";; esac
      done
      for file in "$dir"/*.bats; do
        [ -f "$file" ] || continue
        add test "bats $dir"; break
      done
    done
  fi
  if [ -f package.json ]; then
    pm=npm; [ -f pnpm-lock.yaml ] && pm=pnpm; [ -f yarn.lock ] && pm=yarn; { [ -f bun.lock ] || [ -f bun.lockb ]; } && pm=bun
    command -v node >/dev/null || warns+=("package.json found but node is not installed")
    for k in $(node -e 'const s=require("./package.json").scripts||{};for(const k of ["test","lint","typecheck","build"])if(s[k]&&!/no test specified/.test(s[k]))console.log(k)' 2>/dev/null); do
      case $k in typecheck) add lint "$pm run typecheck" ;; *) add $k "$pm run $k" ;; esac
    done
  fi
  py=python3; [ -x .venv/bin/python ] && py=.venv/bin/python
  [ -f poetry.lock ] && py="poetry run python"; [ -f uv.lock ] && py="uv run python"
  if [ -f conftest.py ] || [ -f tests/conftest.py ] || [ -f pytest.ini ] || [ -f .pytest.ini ] ||
     [ -f pytest.toml ] || [ -f .pytest.toml ] ||
     grep -Eiq '(^|[^[:alnum:]_-])pytest([^[:alnum:]_-]|$)' pyproject.toml setup.py setup.cfg tox.ini requirements*.txt requirements/*.txt 2>/dev/null; then
    add test "$py -m pytest -q"
  else
    for dir in tests test .; do
      candidates=("$dir"/test*.py)
      [ "$dir" = . ] || candidates+=("$dir/__init__.py")
      for file in "${candidates[@]}"; do
        [ -f "$file" ] || continue
        add test "$py $SKILL/scripts/unittest-discover.py $dir"; break 2
      done
    done
  fi
  { [ -f ruff.toml ] || [ -f .ruff.toml ] || grep -q '^\[tool\.ruff' pyproject.toml 2>/dev/null; } && add lint "$py -m ruff check ."
  if [ -f Cargo.toml ]; then
    add test "cargo test"
    if cargo clippy --version >/dev/null 2>&1; then add lint "cargo clippy --all-targets -- -D warnings"
    else warns+=("Cargo Clippy unavailable for this toolchain; Rust lint not run."); fi
    add build "cargo build"
  fi
  if [ -f go.work ] && [ "${GOWORK:-}" != off ]; then
    add test "bash $SKILL/scripts/go-workspace.sh test"; add lint "bash $SKILL/scripts/go-workspace.sh vet"; add build "bash $SKILL/scripts/go-workspace.sh build"
  elif [ -f go.mod ]; then
    add test "go test ./..."; add lint "go vet ./..."; add build "go build ./..."
  fi
  for manifest in ./Package.swift Packages/*/Package.swift; do
    [ -f "$manifest" ] || continue
    printf -v package_path '%q' "${manifest%/Package.swift}"
    add test "swift test --package-path $package_path"
  done
  for project in *.xcodeproj *.xcworkspace; do
    [ -d "$project" ] || continue
    warns+=("Xcode project detected: package checks do not cover app builds, native UI, signing or project guardrails. Use the documented host checks.")
    break
  done
fi
printf '%s\n' "${checks[@]}" | grep -q '^test|' || {
  echo "SDM-VERIFY: FAIL — no supported test entry point was discovered."
  echo "Check this project's instructions and CI; expose existing checks through a root Makefile test target. Bootstrap only if no tests exist."
  exit 1; }

# 3 · Run each check non-interactively (CI=true, no stdin) and keep the logs.
i=0
for c in "${checks[@]}"; do
  i=$((i+1)); kind=${c%%|*}; cmd=${c#*|}; t0=$SECONDS; kinds="$kinds$kind "
  if CI=true bash -c "$cmd" </dev/null >"$LOG/$i-$kind.log" 2>&1; then st=PASS; else st=FAIL; fail=1; fi
  rows+=("$(printf '  %-4s  %-5s  %s  (%ss)' $st $kind "$cmd" $((SECONDS-t0)))")
  [ $st = PASS ] || { echo "---- FAILED: $cmd (last 40 lines; full log: $LOG/$i-$kind.log)"; tail -n 40 "$LOG/$i-$kind.log"; }
done

# 4 · Diff scan: referee changes, weakened tests, size.
if [ -n "$mb" ]; then
  f=$(git diff --name-only "$mb" "$sha" | grep -E '^(AGENTS\.md|CLAUDE\.md|\.agents/|\.claude/|\.codex/|\.github/|Makefile$)|(^|/)(\.eslintrc[^/]*|eslint\.config\.[^/]*|ruff\.toml|pytest\.ini|tox\.ini|setup\.cfg|tsconfig[^/]*\.json|\.golangci[^/]*)$' | head -n 8 | tr '\n' ' ')
  [ -n "$f" ] && warns+=("referee/check config changed: $f")
  git diff "$mb" "$sha" -- package.json | grep -Eq '^[-+][[:space:]]*"(test|lint|typecheck|build)"[[:space:]]*:' && warns+=("package.json check scripts changed")
  f=$(git diff --name-only --diff-filter=D "$mb" "$sha" | grep -E '(^|/)(tests?|__tests__|spec)/|[._-](test|spec)\.[A-Za-z]+$|_test\.go$|(^|/)test_[^/]*\.py$' | head -n 5 | tr '\n' ' ')
  [ -n "$f" ] && warns+=("test files deleted: $f")
  added=$(git diff -U0 "$mb" "$sha" -- . ':(exclude).agents' ':(exclude).claude' ':(exclude).codex' | grep -E '^\+([^+]|$)')
  n=$(printf '%s\n' "$added" | grep -cE '\.(skip|only)\(|(^|[^A-Za-z0-9_])x(it|describe|test)\(|@pytest\.mark\.(skip|xfail)|pytest\.skip\(|@unittest\.skip|t\.Skip\(|#\[ignore\]')
  [ "$n" -gt 0 ] && warns+=("$n added test skip/only/xfail marker(s)")
  n=$(printf '%s\n' "$added" | grep -cE 'eslint-disable|@ts-(ignore|nocheck|expect-error)|#[[:space:]]*noqa|#[[:space:]]*type:[[:space:]]*ignore|pragma: no cover|#\[allow\(|//[[:space:]]*nolint')
  [ "$n" -gt 0 ] && warns+=("$n added lint/type suppression(s)")
  set -- $(git diff --numstat "$mb" "$sha" -- . ':(exclude)*.lock' ':(exclude)*-lock.*' ':(exclude)*.lockb' ':(exclude)*go.sum' | awk '{a+=$1; d+=$2; n++} END {print n+0, a+0, d+0}')
  size="$(git rev-list --count "$mb..$sha") commit(s), $1 file(s), +$2/-$3 lines (lockfiles excluded)"
  { [ "$1" -gt 30 ] || [ $(($2+$3)) -gt 1000 ]; } && warns+=("large change — consider splitting the work item")
fi

# A passing command cannot vouch for a different commit, branch or changed checkout.
if [ "$(git rev-parse --verify HEAD)" != "$sha" ]; then
  fail=1; warns+=("HEAD changed during verification — verify the new candidate separately")
fi
if [ "$(git symbolic-ref -q HEAD || echo detached)" != "$branch" ]; then
  fail=1; warns+=("branch changed during verification — recheck the intended candidate")
fi
if ! changes=$(candidate_status) || [ -n "$changes" ]; then
  fail=1; warns+=("working tree changed or could not be inspected — check git status and re-run on a clean candidate")
elif [ -n "${CI:-}" ] && [ -n "$mb" ] && [ -n "$(git ls-files --others --exclude-standard | head -n 1)" ]; then
  warns+=("untracked files present in CI — check setup and generated outputs")
fi

# 5 · Evidence — paste this block into the 验收包.
res=PASS; [ $fail = 0 ] || res=FAIL
echo "===== SDM VERIFY EVIDENCE ====="
echo "Result:  $res"
echo "Commit:  $sha on ${branch#refs/heads/} · $(date '+%Y-%m-%d %H:%M %z')"
if [ -n "$mb" ]; then
  echo "Diff scan: compared $mb..$sha — $size"
else
  echo "Diff scan: NOT RUN (no comparison base; provide SDM_BASE_SHA with both histories available)"
fi
echo "Checks:"; printf '%s\n' "${rows[@]}"
for k in test lint build; do case $kinds in *" $k "*) ;; *) printf '  %-4s  %-5s  %s\n' "--" $k "not configured" ;; esac; done
[ ${#warns[@]} -gt 0 ] && { echo "Warnings (explain each in the 验收包 under 风险与注意):"; printf '  ! %s\n' "${warns[@]}"; }
echo "Logs:    $LOG"
echo "==============================="
echo "SDM-VERIFY: $res"
exit $fail
