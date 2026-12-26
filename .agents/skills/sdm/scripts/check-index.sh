#!/usr/bin/env bash
# Lowercase tags indicate assume-unchanged. S indicates skip-worktree. Check
# gitlinks as well as files within populated submodules, without changing flags.
set -o pipefail
hidden='^[a-zS] '
if [ "$(git config --bool core.sparseCheckout)" = true ]; then
  # Sparse checkout deliberately omits paths. Never certify full coverage here.
  hidden='^[a-z] '
  echo sparse
fi
if {
  git ls-files -v || exit 1
  if [ -f .gitmodules ]; then git -c submodule.active=. ls-files -v --recurse-submodules; fi
} | { LC_ALL=C grep -E "$hidden" >/dev/null; [ "$?" = 1 ]; }; then
  exit 0
fi
echo "SDM: cannot validate the index. Check for assume-unchanged or skip-worktree entries with git ls-files -v and use a full checkout." >&2
exit 1
