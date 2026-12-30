# The daily stories

This branch is written every day by a robot, [daily.yml](https://github.com/klucilla/old-light/blob/main/.github/workflows/daily.yml). Please do not edit it by hand.

- `stories/<day>/<project>.json`: what the site shows for that day. `kind` is `new` or `archive`.
- `state/<project>/`: the tables that each collector keeps from one day to the next.
- `searches/<day>/<project>.json`: how much the robot searched that day, and its leads. A lead is automatic and nobody has checked it yet.
- `searches/<day>/<project>.md`: why there is no table that day. Most often there was nothing to search, for example after a cloudy night. If the search did not work, it says so.
- `index.json`: when each project was last read, and what went wrong if it was not.

The photos are in the branch `daily-photos`, in a single commit that is rewritten every day. Each story says where its photos come from and who to credit.
