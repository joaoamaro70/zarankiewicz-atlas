#!/usr/bin/env python3
"""Checker for Zarankiewicz z(m,n;3,3) submissions. Pure Python, no deps.

Usage:
    python3 checker.py [--registry registry.csv] submission.json [more.json ...]

Validates, per submission (see submission.schema.json):
  * lower_bound: matrix dimensions, ones count == claimed value, and no
    triple of rows / triple of columns shares >= 3 positions. Prints the
    SHA-256 of the normalized matrix (rows joined by '\\n', trailing '\\n').
  * upper_bound with certificate.type == "deletion": base cell must be
    (m, n-1) or (m-1, n), must exist in the registry with a known upper
    bound <= base.value, and the claimed value must be >= the deletion
    bound floor(n*z(m,n-1)/(n-1)) resp. floor(m*z(m-1,n)/(m-1)).
    (Claiming less than the arithmetic gives is not justified by deletion.)
  * other upper bound certificate types: reported as CLAIMED (not machine
    checked here), with the declared checker/code/log echoed for review.

Exit code 0 iff every submission is APPROVED or CLAIMED; 1 if any REJECTED.
"""
import argparse
import csv
import hashlib
import itertools
import json
import sys
from pathlib import Path


def load_registry(path):
    """Return {(m, n): row-dict} from registry.csv, or {} if missing."""
    p = Path(path)
    if not p.exists():
        return {}
    reg = {}
    with p.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            try:
                reg[(int(row["m"]), int(row["n"]))] = row
            except (KeyError, TypeError, ValueError):
                continue
    return reg


def matrix_rows(sub, sub_path):
    """Return list of row strings from inline matrix or matrix_file."""
    if "matrix" in sub:
        return [str(r).strip() for r in sub["matrix"]]
    if "matrix_file" in sub:
        fpath = (sub_path.parent / sub["matrix_file"]).resolve()
        text = fpath.read_text(encoding="utf-8")
        return [ln.strip() for ln in text.splitlines() if ln.strip()]
    raise ValueError("lower_bound submission needs 'matrix' or 'matrix_file'")


def check_lower(sub, sub_path):
    m, n, value = sub["m"], sub["n"], sub["value"]
    rows = matrix_rows(sub, sub_path)
    if len(rows) != m:
        return False, f"matrix has {len(rows)} rows, expected m={m}"
    for i, r in enumerate(rows):
        if len(r) != n:
            return False, f"row {i} has length {len(r)}, expected n={n}"
        if set(r) - {"0", "1"}:
            return False, f"row {i} contains characters other than 0/1"
    ones = sum(r.count("1") for r in rows)
    if ones != value:
        return False, f"matrix has {ones} ones, claimed value is {value}"
    row_sets = [frozenset(j for j, c in enumerate(r) if c == "1") for r in rows]
    for a, b, c in itertools.combinations(range(m), 3):
        common = row_sets[a] & row_sets[b] & row_sets[c]
        if len(common) >= 3:
            return False, (
                f"rows {a},{b},{c} share {len(common)} columns "
                f"{sorted(common)}: contains a 3x3 all-ones submatrix"
            )
    col_sets = [
        frozenset(i for i in range(m) if rows[i][j] == "1") for j in range(n)
    ]
    for a, b, c in itertools.combinations(range(n), 3):
        common = col_sets[a] & col_sets[b] & col_sets[c]
        if len(common) >= 3:
            return False, (
                f"columns {a},{b},{c} share {len(common)} rows "
                f"{sorted(common)}: contains a 3x3 all-ones submatrix"
            )
    normalized = "\n".join(rows) + "\n"
    digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    return True, f"valid {m}x{n} matrix, {ones} ones, sha256={digest}"


def check_upper_deletion(sub, registry):
    m, n, value = sub["m"], sub["n"], sub["value"]
    cert = sub.get("certificate") or {}
    base = cert.get("base")
    if not base:
        return False, "deletion certificate needs 'base' {m, n, value}"
    bm, bn, bval = base["m"], base["n"], base["value"]
    if (bm, bn) == (m, n - 1) and n > 1:
        bound = (n * bval) // (n - 1)
        formula = f"floor({n}*{bval}/{n - 1})"
    elif (bm, bn) == (m - 1, n) and m > 1:
        bound = (m * bval) // (m - 1)
        formula = f"floor({m}*{bval}/{m - 1})"
    else:
        return False, (
            f"base cell ({bm},{bn}) is neither (m,n-1)=({m},{n - 1}) "
            f"nor (m-1,n)=({m - 1},{n})"
        )
    row = registry.get((bm, bn))
    if row is None:
        return False, f"base cell ({bm},{bn}) not found in registry"
    try:
        reg_upper = int(row["upper"])
    except (KeyError, TypeError, ValueError):
        return False, f"base cell ({bm},{bn}) has no numeric upper in registry"
    if reg_upper > bval:
        return False, (
            f"registry upper for ({bm},{bn}) is {reg_upper}, "
            f"which does not justify base value {bval}"
        )
    if value < bound:
        return False, (
            f"claimed upper {value} is stronger than deletion gives: "
            f"{formula} = {bound}"
        )
    tight = " (tight)" if value == bound else f" (deletion gives {bound})"
    return True, f"deletion from z({bm},{bn})<={bval}: {formula} = {bound}{tight}"


def check_submission(path, registry):
    """Return (status, message); status in APPROVED/CLAIMED/REJECTED."""
    sub_path = Path(path)
    try:
        sub = json.loads(sub_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001 - report any parse failure
        return "REJECTED", f"cannot read/parse JSON: {exc}"
    for field in ("kind", "m", "n", "value", "author", "date"):
        if field not in sub:
            return "REJECTED", f"missing required field '{field}'"
    kind = sub["kind"]
    try:
        if kind == "lower_bound":
            ok, msg = check_lower(sub, sub_path)
            return ("APPROVED" if ok else "REJECTED"), msg
        if kind == "upper_bound":
            cert = sub.get("certificate") or {}
            ctype = cert.get("type")
            if ctype == "deletion":
                ok, msg = check_upper_deletion(sub, registry)
                return ("APPROVED" if ok else "REJECTED"), msg
            if ctype in ("farkas", "drat_lrat", "lean"):
                checker = cert.get("checker", "NOT DECLARED")
                return "CLAIMED", (
                    f"certificate type '{ctype}' is machine-checkable but not "
                    f"by this script; declared checker: {checker}"
                )
            if ctype == "exhaustive_search":
                return "CLAIMED", (
                    "exhaustive search enters as claimed until independently "
                    f"confirmed; code={cert.get('code', 'NOT DECLARED')} "
                    f"log={cert.get('log', 'NOT DECLARED')}"
                )
            return "REJECTED", f"unknown certificate type: {ctype!r}"
        return "REJECTED", f"unknown kind: {kind!r}"
    except Exception as exc:  # noqa: BLE001
        return "REJECTED", f"validation error: {exc}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("submissions", nargs="+", help="submission JSON files")
    ap.add_argument(
        "--registry",
        default=str(Path(__file__).with_name("registry.csv")),
        help="path to registry.csv (default: alongside checker.py)",
    )
    args = ap.parse_args(argv)
    registry = load_registry(args.registry)
    worst = 0
    for path in args.submissions:
        status, msg = check_submission(path, registry)
        print(f"{status}: {path}: {msg}")
        if status == "REJECTED":
            worst = 1
    return worst


if __name__ == "__main__":
    sys.exit(main())
