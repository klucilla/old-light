# Claims

One YAML file per finding. Each file says what we claim, which data it rests on and how it could be wrong, so that anyone can try to knock it down.

Copy `_template.yaml` to `<module>-<short-name>.yaml`. The site tests read every file here and fail if a field is missing or if `status` is not on the list.

`status` is one of:

- `candidate`: we found something that may be new
- `possible-error`: a published number does not add up
- `withdrawn`: we checked further and it does not hold. The file stays, with `withdrawn: { date, why: { en, pt } }`, and the page [What we have found](https://oldlight.refute.science/findings/) shows it under "Knocked down"

There is no `confirmed`. Other people confirm, we don't. When someone else does, list them in `confirmed_by`, with a link to what they published. A public note of the catalog that explains the same cause counts too, even when the wrong number is still there. When a catalog corrects its own numbers after our notice, the entry also says when, how many `rows` `of` how many, and `which`. What is still open goes to `could_be_wrong`. A row that changed to another wrong value does not count. Say "corrected by the catalog after our notice", which is what the dates show, and never that the catalog gave us credit, unless it did.

`checks` lists each time somebody measured it, or read it in the paper, again. Every finding also has a card on that page: see [docs/findings.md](../docs/findings.md).

The scoreboard on the site counts these files: every claim that is not withdrawn, those that have a `confirmed_by`, and the rows that a catalog corrected.
