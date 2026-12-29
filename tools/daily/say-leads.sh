#!/usr/bin/env bash
# One notice for the leads that nobody was told about yet. Without leads it does nothing. If the notice fails, the next run tries again.
set -euo pipefail
robot="$(dirname "$0")/robot.py"
python3 "$robot" leads --state "$1" > "$1.leads.md"
grep -q '^### ' "$1.leads.md" || exit 0
gh issue create --title "Leads to check, $(date -u +%F)" --body-file "$1.leads.md"
python3 "$robot" told --state "$1"
