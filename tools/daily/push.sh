#!/usr/bin/env bash
# Sends what is committed in a folder to the branch `daily`. Two robots may write on the same day: if the other one was first, this one goes on top of it.
set -euo pipefail
cd "$1"
for turn in 1 2 3 4; do
  git push -q origin HEAD:refs/heads/daily && exit 0
  sleep $((turn * 5))
  git fetch -q origin refs/heads/daily && git rebase -q FETCH_HEAD
done
exit 1
