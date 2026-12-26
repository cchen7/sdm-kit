#!/usr/bin/env bash
# Use the same local references for preflight, verification and review. Never fetch.
for ref in main master origin/main origin/master; do
  local_sha=$(git rev-parse -q --verify "$ref^{commit}") || continue
  case "$ref" in
    main|master)
      if remote_sha=$(git rev-parse -q --verify "origin/$ref^{commit}") &&
         [ "$local_sha" != "$remote_sha" ] && git merge-base --is-ancestor "$local_sha" "$remote_sha"; then
        ref=origin/$ref
      fi ;;
  esac
  echo "$ref"
  exit 0
done
exit 1
