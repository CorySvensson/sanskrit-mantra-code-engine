#!/usr/bin/env python3
"""Build data/mantra_codes.sqlite from the CSV files (the CSV files are the source of truth). Each CSV becomes one
table named after the file (nulls/prose_units.csv -> nulls_prose_units). A column is INTEGER when every non-empty value
parses as an integer, REAL when every value reads back exactly as written (so 10.120 stays text), otherwise TEXT.

  python tools/csv_to_sqlite.py [--out PATH]
"""
import argparse, csv, glob, os, sqlite3, sys
import _paths  # noqa: F401
from sanskrit_mantra_codes.engine import data

def _is(cast, v):
    try: cast(v); return True
    except ValueError: return False

def column_types(rows, ncol):
    out = []
    for j in range(ncol):
        vals = [r[j] for r in rows if j < len(r) and r[j] != ""]
        exact = lambda v: _is(float, v) and repr(float(v)) == v   # 10.120 is a verse number, not 10.12: keep it as text
        out.append(int if vals and all(_is(int, v) for v in vals) else float if vals and all(exact(v) for v in vals) else str)
    return out

def build(out):
    if os.path.exists(out): os.remove(out)
    con = sqlite3.connect(out); n = 0
    root = data.data_dir()
    for f in sorted(glob.glob(os.path.join(root, "**", "*.csv"), recursive=True)):
        table = os.path.relpath(f, root)[:-4].replace(os.sep, "_").replace("-", "_")
        with open(f, encoding="utf-8", newline="") as fh:
            r = csv.reader(fh); hdr = next(r); rows = list(r)
            ty = column_types(rows, len(hdr)); sql = {int: "INTEGER", float: "REAL", str: "TEXT"}
            con.execute(f'CREATE TABLE "{table}" ({", ".join(chr(34) + h + chr(34) + " " + sql[t] for h, t in zip(hdr, ty))})')
            con.executemany(f'INSERT INTO "{table}" VALUES ({",".join("?" * len(hdr))})',
                            ([None if v == "" else t(v) for v, t in zip(row, ty)] for row in rows))
        n += 1
    con.commit(); con.close(); return n

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=os.path.join(data.data_dir(), "mantra_codes.sqlite"))
    a = ap.parse_args(); n = build(a.out); print(f"{n} tables -> {a.out}")

if __name__ == "__main__":
    sys.exit(main())
