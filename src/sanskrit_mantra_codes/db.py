"""Optional, read-only SQLite adapter.

The methods and scanners take plain text and plain Python data. This module builds the
decode pipeline's `Codebook` and `MWDict` from a SQLite file with `traditions` and
`cipher_entries` tables: the bundled `data/mantra_codes.sqlite` (built from the CSV files by
tools/csv_to_sqlite.py; `default_db()`), or your own. The database is opened read-only.

The completeness check is Ported from an earlier scanner: the mantroddhāra layer must see
every tradition in the database, never a filtered subset.
"""
import sqlite3
from pathlib import Path

from .decode import Codebook, MWDict


def connect_ro(path):
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"database not found: {p}")
    return sqlite3.connect(f"file:{p.resolve()}?mode=ro", uri=True)


def _has_table(conn, name):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE name=? AND type IN ('table','view')",
                        (name,)).fetchone() is not None


def load_codebook(path, exclude_families=None):
    conn = connect_ro(path)
    try:
        trads = conn.execute(
            "SELECT id, key, name, method_type, family, entry_count FROM traditions").fetchall()
        total = conn.execute("SELECT COUNT(*) FROM traditions").fetchone()[0]
        assert len(trads) == total, (
            f"tradition load is INCOMPLETE: loaded {len(trads)} of {total}. "
            "The mantroddhāra layer must be DB-complete (no filter).")
        entries = conn.execute("""
            SELECT ce.term, ce.letter, t.key, t.method_type, t.family
            FROM cipher_entries ce JOIN traditions t ON ce.tradition_id = t.id""").fetchall()
        trunk = []
        if _has_table(conn, "conserved_mappings"):
            trunk = conn.execute("""SELECT term, letter, family_count, families
                FROM conserved_mappings WHERE family_count >= 2""").fetchall()
    finally:
        conn.close()
    return Codebook(trads, entries, trunk, exclude_families=exclude_families)


def load_mwdict(path):
    """Headwords and first meanings from mw_entries / mw_meanings, if present (the MW
    dictionary is a separate, separately licensed resource; it is not bundled). When the
    database has no MW tables, the headwords built by tools/fetch_mw.py are used if present."""
    conn = connect_ro(path)
    try:
        if not _has_table(conn, "mw_entries"):
            return _mwdict_from_cache()
        heads = [h for (h,) in conn.execute(
            "SELECT headword FROM mw_entries WHERE length(headword) >= 2") if h]
        meanings = {}
        if _has_table(conn, "mw_meanings"):
            for hw, meaning in conn.execute("""
                SELECT e.headword, m.meaning
                FROM mw_entries e
                JOIN mw_meanings m ON m.entry_id = e.id
                JOIN (SELECT entry_id, MIN(COALESCE(sense_num,0)*100000 + id) AS pick
                      FROM mw_meanings GROUP BY entry_id) f
                  ON f.entry_id = m.entry_id
                 AND f.pick = COALESCE(m.sense_num,0)*100000 + m.id"""):
                if hw and meaning and hw.lower() not in meanings:
                    meanings[hw.lower()] = meaning
    finally:
        conn.close()
    return MWDict(heads, meanings)


def default_db():
    """the bundled dataset as SQLite (data/mantra_codes.sqlite), or None if it has not been built."""
    from .engine import data
    p = Path(data.data_dir()) / "mantra_codes.sqlite"
    return str(p) if p.exists() else None


def _mwdict_from_cache():
    from .engine import data
    if not data.have_mw():
        return MWDict()
    heads = [h for h in data.mw_headwords_raw() if len(h) >= 2]
    meanings = {}
    try:
        for h, ms in data.mw_meanings_raw().items():
            if ms and h.lower() not in meanings: meanings[h.lower()] = ms[0]
    except data.MissingData:
        pass
    return MWDict(heads, meanings)


def load_headwords(path, min_len=3):
    """Plain headword set (for the acrostic, block-census and scramble scanners)."""
    conn = connect_ro(path)
    try:
        if not _has_table(conn, "mw_entries"):
            return set()
        return {h.strip().lower() for (h,) in conn.execute("SELECT headword FROM mw_entries")
                if h and len(h.strip()) >= min_len}
    finally:
        conn.close()
