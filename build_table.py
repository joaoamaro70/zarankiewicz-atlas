#!/usr/bin/env python3
"""Aggregator page generator for the Zarankiewicz z(m,n;3,3) registry.

The page is only an aggregator: it reads the seed registry (registry.csv)
plus every accepted submission in submissions/*.json (accepted = merged into
the repository via pull request) and renders one static HTML table.

Merge rules:
  * A submission is included only if checker.py reports APPROVED or CLAIMED;
    REJECTED submissions are skipped and reported on stderr.
  * lower_bound raises the cell's lower bound if strictly better;
    upper_bound lowers the cell's upper bound if strictly better.
  * Author/date/source/level of the improved side come from the submission.
    Level: APPROVED -> automatic, CLAIMED -> claimed (lean -> formal).
  * Status becomes "exact" when lower == upper, otherwise "open".
  * Every accepted submission is also listed verbatim at the bottom of the
    page, even if it does not improve a bound (e.g. an independent
    confirmation of a known value).

Usage:
    python3 build_table.py [--registry registry.csv]
                           [--submissions submissions] [--out index.html]
Pure Python, no dependencies.
"""
import argparse
import csv
import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import checker  # noqa: E402

FIELDS = [
    "m", "n", "lower", "upper", "status", "lower_author", "upper_author",
    "date", "source", "level", "notes",
]


def load_registry_rows(path):
    rows = {}
    p = Path(path)
    if not p.exists():
        return rows
    with p.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            try:
                key = (int(row["m"]), int(row["n"]))
            except (KeyError, TypeError, ValueError):
                continue
            rows[key] = {f: (row.get(f) or "") for f in FIELDS}
    return rows


def submission_level(sub, status):
    if status == "APPROVED":
        return "automatic"
    cert = sub.get("certificate") or {}
    if cert.get("type") == "lean":
        return "formal"
    return "claimed"


def _int_or_none(text):
    try:
        return int(text)
    except (TypeError, ValueError):
        return None


def merge_submissions(rows, submissions_dir, registry_path):
    """Merge accepted submissions into rows (dict keyed by (m, n)).

    Returns list of dicts describing each accepted submission, for the
    page's submission list. Rejected submissions are skipped with a warning.
    """
    registry = checker.load_registry(registry_path)
    accepted = []
    sub_dir = Path(submissions_dir)
    if not sub_dir.is_dir():
        return accepted
    for path in sorted(sub_dir.glob("*.json")):
        status, msg = checker.check_submission(path, registry)
        if status == "REJECTED":
            print(f"warning: skipping rejected submission {path}: {msg}",
                  file=sys.stderr)
            continue
        sub = json.loads(path.read_text(encoding="utf-8"))
        m, n, value = int(sub["m"]), int(sub["n"]), int(sub["value"])
        level = submission_level(sub, status)
        accepted.append({
            "file": path.name, "kind": sub["kind"], "m": m, "n": n,
            "value": value, "author": sub.get("author", ""),
            "date": sub.get("date", ""), "level": level, "status": status,
        })
        row = rows.setdefault((m, n), {f: "" for f in FIELDS})
        row["m"], row["n"] = str(m), str(n)
        improved = False
        if sub["kind"] == "lower_bound":
            current = _int_or_none(row["lower"])
            if current is None or value > current:
                row["lower"] = str(value)
                row["lower_author"] = sub.get("author", "")
                improved = True
        elif sub["kind"] == "upper_bound":
            current = _int_or_none(row["upper"])
            if current is None or value < current:
                row["upper"] = str(value)
                row["upper_author"] = sub.get("author", "")
                improved = True
        if improved:
            row["date"] = sub.get("date", row["date"])
            row["source"] = sub.get("source") or f"submissions/{path.name}"
            row["level"] = level
        lo, hi = _int_or_none(row["lower"]), _int_or_none(row["upper"])
        row["status"] = "exact" if lo is not None and lo == hi else "open"
    return accepted


def render(rows, accepted):
    body = []
    for (m, n) in sorted(rows):
        r = rows[(m, n)]
        if r["status"] == "exact":
            value = html.escape(r["lower"] or r["upper"])
            cls = "exact"
        else:
            value = f"{html.escape(r['lower'] or '?')}–{html.escape(r['upper'] or '?')}"
            cls = "open"
        authors = " / ".join(
            a for a in (r["lower_author"], r["upper_author"]) if a
        )
        body.append(
            f'<tr class="{cls}"><td>z({m},{n})</td>'
            f"<td>{value}</td><td>{html.escape(r['status'])}</td>"
            f"<td>{html.escape(authors)}</td>"
            f"<td>{html.escape(r['level'])}</td>"
            f"<td>{html.escape(r['date'])}</td>"
            f"<td>{html.escape(r['source'])}</td></tr>"
        )
    subs = []
    for s in accepted:
        sign = ">=" if s["kind"] == "lower_bound" else "<="
        subs.append(
            f"<li><code>submissions/{html.escape(s['file'])}</code>: "
            f"z({s['m']},{s['n']}) {sign} {s['value']} — "
            f"{html.escape(s['author'])}, {html.escape(s['date'])} "
            f"({html.escape(s['level'])})</li>"
        )
    subs_html = (
        "<h2>Accepted submissions</h2>\n<ul>\n" + "\n".join(subs) + "\n</ul>"
        if subs else
        "<h2>Accepted submissions</h2>\n<p>None yet — open a pull request "
        "adding a JSON file to <code>submissions/</code>.</p>"
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Zarankiewicz z(m,n;3,3) — results aggregator</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 2rem auto; max-width: 1100px; padding: 0 1rem; }}
table {{ border-collapse: collapse; width: 100%; font-size: 0.9rem; }}
th, td {{ border: 1px solid #ccc; padding: 0.35rem 0.5rem; text-align: left; vertical-align: top; }}
tr.exact td:nth-child(2) {{ font-weight: 700; }}
tr.open td:nth-child(2) {{ color: #a33; }}
</style>
</head>
<body>
<h1>Zarankiewicz numbers z(m,n;3,3) — results aggregator</h1>
<p>This page only aggregates: it is generated by <code>build_table.py</code>
from <code>registry.csv</code> plus every accepted submission in
<code>submissions/</code> (merged via pull request into
<a href="https://github.com/joaoamaro70/zarankiewicz">joaoamaro70/zarankiewicz</a>).
To contribute a result, open a pull request adding one JSON file to
<code>submissions/</code>; CI runs the checker on it.
Levels: automatic (machine-checked), claimed (published with log/code, not
yet reproduced), confirmed (independent second engine), formal (Lean kernel).</p>
<table>
<thead><tr><th>Cell</th><th>Value / interval</th><th>Status</th>
<th>Author(s)</th><th>Level</th><th>Date</th><th>Source</th></tr></thead>
<tbody>
{chr(10).join(body)}
</tbody>
</table>
{subs_html}
</body>
</html>
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--registry", default=str(HERE / "registry.csv"))
    ap.add_argument("--submissions", default=str(HERE / "submissions"))
    ap.add_argument("--out", default=str(HERE / "index.html"))
    args = ap.parse_args(argv)
    rows = load_registry_rows(args.registry)
    accepted = merge_submissions(rows, args.submissions, args.registry)
    Path(args.out).write_text(render(rows, accepted), encoding="utf-8")
    print(f"wrote {args.out} with {len(rows)} cells and "
          f"{len(accepted)} accepted submissions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
