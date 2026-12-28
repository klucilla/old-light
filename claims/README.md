# Claims

One YAML file per finding. Each file says what we claim, which data it rests on and how it could be wrong, so that anyone can try to knock it down.

Copy `_template.yaml` to `<module>-<short-name>.yaml`. The site tests read every file here and fail if a field is missing or if `status` is not on the list.

`status` is one of:

- `candidate`: we found something that may be new
- `possible-error`: a published number does not add up
- `corrected`: the source corrected every row of it after our notice
- `withdrawn`: we checked further and it does not hold

There is no `confirmed`. Other people confirm, we don't. When someone else does, list them in `confirmed_by`, with a link to what they published. A public note of the catalog that explains the same cause counts too, even when the wrong number is still there: `could_be_wrong` then says so. When the source corrects its own numbers after our notice, list it in `corrected_by`, with the date and how many rows of how many. A correction of a part leaves the `status` as it was, and `could_be_wrong` says what is still open. A row that changed to another wrong value does not count. Say "corrected by the catalog after our notice", which is what the dates show, and never that the catalog gave us credit, unless it did.

The scoreboard on the site counts these files: every claim that still stands, those that have a `confirmed_by`, and, apart from both, the rows in `corrected_by`.
