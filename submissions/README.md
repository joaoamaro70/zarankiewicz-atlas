# Submissions

Accepted results live here, one JSON file per claimed bound, following
`../submission.schema.json`. To contribute, open a pull request adding your
file — name it like `lower-13x23-141-yourname.json` or
`upper-11x26-133-yourname.json`.

Run `python3 ../checker.py <file>` before opening the PR; CI runs the same
checker on the files your PR touches and fails the PR if the submission is
invalid. Merge = accepted and published: the merge timestamp is the
publication timestamp, and the aggregator page picks the result up
automatically from this folder.
