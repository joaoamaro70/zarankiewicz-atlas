# Zarankiewicz results registry — contribute by pull request

A public, verifiable registry of results for the Zarankiewicz numbers
`z(m,n;3,3)`: the maximum number of ones in a binary `m×n` matrix with no
all-ones `3×3` submatrix (equivalently, no three rows share 3 or more
columns, and no three columns share 3 or more rows).

There is no separate platform and no account to create. **Contributions are
pull requests to this repository**, and the public page is only an
aggregator: it reads the seed registry plus every accepted submission and
renders one table. Results today live scattered — one person's ledger,
another's Zenodo record, a third person's email — and priority questions
arise because there is no single record with date, author, certificate and
confirmations. This repository is that record: anyone submits by PR, the
machine checks what is checkable, and credit is recorded with the merge
timestamp and the submission hash.

> Status: skeleton prepared locally for review. Nothing has been published
> or merged yet. Whether this lives in a folder of
> [joaoamaro70/zarankiewicz](https://github.com/joaoamaro70/zarankiewicz) or
> in a new neutral repository under the same account is an open decision —
> see [INTEGRACAO.md](INTEGRACAO.md) for both paths. The contribution flow
> below is identical either way.

## How to contribute a result

1. Fork the repository and create **one JSON file** in `submissions/`,
   named like `lower-13x23-141-yourname.json` or
   `upper-11x26-133-yourname.json`, following
   [`submission.schema.json`](submission.schema.json). Working examples are
   in [`examples/`](examples/).
2. Run the checker locally before opening the PR:
   `python3 checker.py submissions/your-file.json`
3. Open the pull request. CI
   ([`.github/workflows/check-submission.yml`](.github/workflows/check-submission.yml))
   runs the same checker on the submission files your PR touches.
   **An invalid submission fails the PR.**
4. **Merge = accepted and published.** The merge timestamp is the
   publication timestamp for priority purposes, and the merged file (with
   the matrix/certificate hash the checker prints) is the record. No extra
   registration step, no queue beyond review.
5. After merge, the aggregator page is regenerated automatically from
   `registry.csv` + `submissions/*.json` by `build_table.py`, and your
   result appears in the table and in the accepted-submissions list.

Maintainers review PRs only for format, source and declared level; what the
checker approves needs no human judgement.

### Lower bound (witness matrix)

Submit the matrix inline in the JSON or as a text file (one row per line,
`0`/`1`, same format as `results/Z_m_n.txt` in the Amaro repository). The
checker validates dimensions, counts the ones, tests every triple of rows
and every triple of columns, and prints the SHA-256 of the normalized
matrix (rows joined by `\n`, trailing `\n`). Approved = machine-checked,
level **automatic**.

### Upper bound (certificate)

There is no single proof format, so each type has its own path:

| Type | How it is checked | Level |
|---|---|---|
| Deletion/counting from a known cell | Arithmetic checked by `checker.py` against the registry: `z(m,n) ≤ floor(n·z(m,n-1)/(n-1))` and the symmetric bound in `m` | automatic |
| LP with Farkas certificate | Exact-arithmetic checker validates the certificate | automatic |
| SAT with DRAT/LRAT proof | Standard checker (e.g. `drat-trim`, `lrat-check`); **checker name and version are recorded** in the submission | automatic |
| Own exhaustive search (orderly generation, enumeration) | Not re-runnable at submission time: enters with log, code and parameters | claimed |
| Confirmation by an independent second engine | Another contributor reproduces it via their own PR; the confirmation is recorded as separate credit | confirmed |
| Lean formalization (kernel) | Kernel checks it | formal |

Large certificate artifacts (Farkas certificates, DRAT/LRAT proofs, search
logs) go in `certificates/`, or are linked from an archived copy (Zenodo
DOI) when too large to review in a PR.

## Confidence levels

- **automatic** — the machine verified it: valid matrix, checked deletion,
  validated Farkas certificate, or DRAT/LRAT accepted by a recorded checker.
- **claimed** — the author published the result with reproducible log and
  code, but nobody has re-run it yet.
- **confirmed** — an independent second engine/team reproduced the result
  (the model is the level-by-level confirmation by Brierley et al. of
  Amaro's engine in Dec 2026).
- **formal** — proof checked by a proof-assistant kernel (Lean).

A result can move up a level over time; the registry keeps the history, not
just the current state.

## Credit and priority

- **Priority belongs to whoever publishes first**, with timestamp and hash.
  For submissions here, that is the PR merge timestamp plus the checker
  hash. A result that was generated but not published earns no priority —
  publish the output together with the program.
- **Confirmation is separate credit**: whoever confirms a claimed result is
  recorded as confirmer, without taking credit from the original author.
- Attribution corrections are welcome by PR and are recorded; disputes are
  settled by the oldest verifiable timestamp/hash.
- Each registry cell records value or interval, status (exact/open), author
  of each bound, date, source and confidence level.

## Minimal governance

- No result enters without a traceable source (link, DOI, commit, or the
  submission itself in this repository).
- Unverified values are marked as such, never mixed with verified ones.
- Changes to the schema or the confidence levels are discussed in a public
  issue before being applied.

## Layout

```
registry.csv                  seed registry (known cells and bounds)
submission.schema.json        submission format (lower and upper bound)
checker.py                    validator, pure Python, no dependencies
build_table.py                aggregator: registry.csv + submissions/ -> page
index.html                    generated aggregator page
examples/                     valid example submissions
submissions/                  accepted submissions (one JSON per bound)
certificates/                 large certificates (Farkas, DRAT/LRAT, logs)
tests/                        checker and aggregator tests
.github/workflows/            CI: check PR submissions, rebuild the page
INTEGRACAO.md                 the two hosting paths and file mapping
```

## Open decisions

- Host repository: folder in `joaoamaro70/zarankiewicz` vs. new neutral
  repository (e.g. `zarankiewicz-registry`) — see
  [INTEGRACAO.md](INTEGRACAO.md).
- Page name/title and whether GitHub Pages is enabled.
- License for code and registry data (the Amaro repository still has no
  LICENSE; without one, third parties cannot safely reuse the code).
