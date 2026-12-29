#!/usr/bin/env bash
# Checks what the searches left, keeps what passed in the branch `daily`, and tells what is new. Called by daily.yml and by slow-search.yml.
#   bash tools/daily/keep-searches.sh <branch daily> <results> [the hour in which the search began]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$2"
python3 "$here/robot.py" keep --state "$1" --results "$2" ${3:+--now "$3"} | tee -a "${GITHUB_STEP_SUMMARY:-/dev/null}"
bash "$here/say-leads.sh" "$1" || echo '::warning::the notice of the leads did not go out'
cd "$1"
git add -A
git diff --cached --quiet && exit 0
git commit -q -m "The search of the day, $(date -u '+%F %H:%M') UTC"
bash "$here/push.sh" .
