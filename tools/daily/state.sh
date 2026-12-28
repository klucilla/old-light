#!/usr/bin/env bash
# Puts the branch `daily` in a folder. On the first day there is no branch, and the folder starts empty.
set -euo pipefail
code=0
git ls-remote --exit-code origin refs/heads/daily >/dev/null || code=$?
case $code in
  0) git fetch -q --depth=1 origin refs/heads/daily && git worktree add -q --detach "$1" FETCH_HEAD ;;
  2) git worktree add -q --orphan -b daily "$1" ;;
  *) exit "$code" ;;
esac
