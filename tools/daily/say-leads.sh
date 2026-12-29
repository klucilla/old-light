#!/usr/bin/env bash
# One notice for the leads that nobody was told about yet, and one a week for the known asteroids that were seen again.
# With nothing new it does nothing. If a notice fails, the next run tries again.
# When the weekly notice is on (docs/rhythm.md), only the leads that lose their worth in days go out from here. All the others are in that one.
set -euo pipefail
robot="$(dirname "$0")/robot.py"
soon=() # no notice of the week yet: every lead goes out here
[ "$(python3 "$(dirname "$0")/../week/week.py" on)" != yes ] || soon=(--soon)
tell() { # what to print, what marks it as told, the title
  python3 "$robot" "$1" --state "$4" "${soon[@]}" > "$4.$1.md"
  grep -q '^### ' "$4.$1.md" || return 0
  gh issue create --title "$3, $(date -u +%F)" --body-file "$4.$1.md"
  python3 "$robot" "$2" --state "$4" "${soon[@]}"
}
tell leads told 'Leads to check' "$1"
[ ${#soon[@]} != 0 ] || tell known known-told 'Known asteroids in older photos, the week' "$1"
