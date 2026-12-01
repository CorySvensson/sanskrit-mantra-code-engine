"""Dataset: the CSV files load, the SQLite copy built from them has the same rows, the decode adapter reads it
read-only, and every data file is listed in data/LICENSES.md."""
import csv
import glob
import os
import sqlite3
import sys

import pytest

from sanskrit_mantra_codes.engine import data
from sanskrit_mantra_codes.db import load_codebook, connect_ro
from sanskrit_mantra_codes.decode import decode_verse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import csv_to_sqlite  # noqa: E402

CSV = sorted(glob.glob(os.path.join(data.data_dir(), "**", "*.csv"), recursive=True))


def test_every_data_file_has_a_licence_row():
    lic = open(data.path("LICENSES.md"), encoding="utf-8").read()
    files = CSV + sorted(glob.glob(os.path.join(data.data_dir(), "gold", "*.json")))
    for f in files:
        name = os.path.relpath(f, data.data_dir()).replace(os.sep, "/")
        if name == "gold/SHA256SUMS.json":
            continue
        assert name in lic or os.path.basename(name) in lic, name


def test_gold_files_match_their_checksums():
    import hashlib, json
    sums = json.load(open(data.path("gold", "SHA256SUMS.json")))
    for name, h in sums.items():
        assert hashlib.sha256(open(data.path("gold", name), "rb").read()).hexdigest() == h, name


def test_csv_to_sqlite_round_trip(tmp_path):
    out = tmp_path / "m.sqlite"
    n = csv_to_sqlite.build(str(out))
    assert n == len(CSV)
    con = sqlite3.connect(out)
    for f in CSV:
        table = os.path.relpath(f, data.data_dir())[:-4].replace(os.sep, "_")
        with open(f, encoding="utf-8", newline="") as fh:
            rows = sum(1 for _ in csv.reader(fh)) - 1
        assert con.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0] == rows, table
    con.close()
    cb = load_codebook(str(out))
    assert len(cb.traditions) == len(data.traditions())
    c = connect_ro(out)
    with pytest.raises(sqlite3.OperationalError):
        c.execute("INSERT INTO traditions (id) VALUES (-1)")
    c.close()


def test_bundled_sqlite_matches_csv():
    from sanskrit_mantra_codes.db import default_db
    p = default_db()
    if not p:
        pytest.skip("data/mantra_codes.sqlite not built (python tools/csv_to_sqlite.py)")
    con = connect_ro(p)
    for f in CSV:
        table = os.path.relpath(f, data.data_dir())[:-4].replace(os.sep, "_")
        with open(f, encoding="utf-8", newline="") as fh:
            rows = sum(1 for _ in csv.reader(fh)) - 1
        assert con.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0] == rows, table
    con.close()


def test_sqlite_keeps_every_value_as_written(tmp_path):
    """A value read back from the sqlite copy must print exactly as in the CSV (verse 10.120 must not become 10.12)."""
    out = tmp_path / "m.sqlite"; csv_to_sqlite.build(str(out)); con = sqlite3.connect(out)
    for f in CSV:
        table = os.path.relpath(f, data.data_dir())[:-4].replace(os.sep, "_").replace("-", "_")
        rows = list(__import__("csv").reader(open(f, encoding="utf-8", newline="")))[1:]
        got = con.execute(f'SELECT * FROM "{table}"').fetchall()
        for a, b in zip(rows, got):
            for x, y in zip(a, b):
                assert (x == "" and y is None) or str(y) == x, (table, x, y)
