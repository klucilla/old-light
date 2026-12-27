# Claims

One YAML file per finding. Each file says what we claim, which data it rests on and how it could be wrong, so that anyone can try to knock it down.

Copy `_template.yaml` to `<module>-<short-name>.yaml`. The site tests read every file here and fail if a field is missing or if `status` is not on the list.

`status` is one of:

- `candidate`: we found something that may be new
- `possible-error`: a published number does not add up
- `withdrawn`: we checked further and it does not hold

There is no `confirmed`. Other people confirm, we don't. When someone else does, list them in `confirmed_by`, with a link to what they published. The scoreboard on the site counts these files: every claim that is not withdrawn, and those that have a `confirmed_by`.
