#!/usr/bin/env bash
# Brings the daily stories into the site before the build. Without them the site is built all the same.
set -uo pipefail
cd "$(dirname "$0")/../.."
here="$PWD/site/.daily"
rm -rf "$PWD/site/.daily"
for branch in daily daily-photos; do
  mkdir -p "$here/$branch"
  git fetch -q --depth=1 origin "refs/heads/$branch" && git archive FETCH_HEAD | tar -x -C "$here/$branch" || echo "::warning::no branch $branch, so the site has no daily stories yet"
done
uv run --no-project --with pillow==13.0.0 python tools/daily/robot.py site --state "$here/daily" --photos "$here/daily-photos" --out site/public/daily || echo "::warning::the daily stories stay out of this build"
