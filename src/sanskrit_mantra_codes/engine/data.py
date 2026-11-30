"""Release dataset loader.

Every table the engine needs is a CSV file in the package's ``data/`` directory (CSV is the source of truth;
``tools/csv_to_sqlite.py`` builds an SQLite copy for people who prefer SQL). The directory is found with
``importlib.resources``; set ``SMC_DATA`` to use another copy.

Third-party data that is not bundled is looked up in a user cache directory:

* Monier-Williams headwords (Cologne CDSL, CC BY-SA 4.0): built by ``tools/fetch_mw.py``.
  Location: ``SMC_MW`` (a directory) or ``<cache>/mw``.
* vidyut 0.4.0 linguistic data (MIT): downloaded by ``tools/fetch_vidyut_data.py``.
  Location: ``SMC_VIDYUT_DATA`` or ``<cache>/vidyut-0.4.0``.
* DCS CoNLL-U files (CC BY 4.0), needed only by the sentence-level sandhi benchmarks: ``SMC_DCS``
  (the ``dcs/data/conllu/files`` directory of a DCS checkout) or ``<cache>/dcs/dcs/data/conllu/files``.

``<cache>`` is ``SMC_CACHE``, else ``$XDG_CACHE_HOME/sanskrit_mantra_codes``, else
``~/.cache/sanskrit_mantra_codes``.
"""
import csv, functools, json, os

try:
    from importlib.resources import files as _files
except ImportError:  # pragma: no cover
    _files = None


def data_dir():
    env = os.environ.get("SMC_DATA")
    if env:
        return env
    if _files is not None:
        return str(_files("sanskrit_mantra_codes") / "data")
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def cache_dir():
    env = os.environ.get("SMC_CACHE")
    if env:
        return env
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(base, "sanskrit_mantra_codes")


def path(*parts):
    return os.path.join(data_dir(), *parts)


@functools.lru_cache(None)
def rows(name):
    """all rows of a CSV table as dicts (strings)."""
    with open(path(name), encoding="utf-8", newline="") as f:
        return tuple(csv.DictReader(f))


def _int(x):
    return int(x) if x not in (None, "") else None


def _float(x):
    return float(x) if x not in (None, "") else None


@functools.lru_cache(None)
def inline_keys():
    """the shipped inline-key rows with their presence audit (dicts of strings)."""
    return rows("inline_keys.csv")


@functools.lru_cache(None)
def json_file(*parts):
    with open(path(*parts), encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------ key tables
@functools.lru_cache(None)
def traditions():
    """(id, key, name, entry_count, method_type, text_id) per key table, in id order."""
    return tuple((int(r["id"]), r["key"], r["name"], _int(r["entry_count"]), r["method_type"], _int(r["text_id"]))
                 for r in rows("traditions.csv"))


@functools.lru_cache(None)
def tradition_families():
    """id -> family (e.g. 'pancaratra'); empty string when not recorded."""
    return {int(r["id"]): (r.get("family") or "") for r in rows("traditions.csv")}


@functools.lru_cache(None)
def cipher_entries():
    """(tradition_id, term, letter, confidence) in file order."""
    return tuple((int(r["tradition_id"]), r["term"], r["letter"], _float(r["confidence"])) for r in rows("cipher_entries.csv"))


@functools.lru_cache(None)
def method_keys():
    return tuple(r["key"] for r in sorted(rows("cipher_methods.csv"), key=lambda r: int(r["id"])))


@functools.lru_cache(None)
def codeword_cribs():
    return tuple((r["term"], r["stated_letter"], _int(r["text_id"])) for r in sorted(rows("codeword_cribs.csv"), key=lambda r: int(r["id"])))


@functools.lru_cache(None)
def paroksa_names():
    return tuple((r["direct_form"], r["cover_name"]) for r in rows("paroksa_names.csv"))


@functools.lru_cache(None)
def mantra_strings():
    return tuple(r["mantra_iast"] for r in rows("mantra_inventory.csv"))


@functools.lru_cache(None)
def seed_counts():
    """(seed word, count) in file order: how many mantra strings of the full source inventory contain the word."""
    return tuple((r["seed"], int(r["count"])) for r in rows("seed_counts.csv"))


@functools.lru_cache(None)
def inline_mappings():
    """(key_id, text_id, key_type, letter, term) for every shipped inline-key mapping row.
    Each key shipped here was checked by hand against the verses it cites (column checked_against of
    inline_keys.csv; per mapping, verified = 1 stated by the verse, 0 inferred, with the reason in the verse/notes).
    No default benchmark reads them."""
    keys = {int(r["id"]): (_int(r["text_id"]), r["key_type"]) for r in rows("inline_keys.csv")}
    out = []
    for r in rows("inline_key_mappings.csv"):
        k = int(r["key_id"])
        if k in keys:
            out.append((k, keys[k][0], keys[k][1], r["letter"], r["term"]))
    return tuple(out)


@functools.lru_cache(None)
def known_constants():
    """digits -> description, the decoder's fixed list of numeric constants."""
    return {r["digits"]: r["description"] for r in rows("known_constants.csv")}


@functools.lru_cache(None)
def name_lexicon(name="name_lexicon.csv"):
    """[(name, bija, n, n_sources, {source_id: count})] in file order."""
    out = []
    for r in rows(name):
        src = {}
        for x in r["sources"].split(";"):
            if x:
                s, n = x.rsplit(":", 1); src[s] = int(n)
        out.append((r["name"], r["bija"], int(r["n"]), int(r["files"]), src))
    return tuple(out)


@functools.lru_cache(None)
def nighantu_segments():
    return tuple((r["label"], r["text"], r["ref"]) for r in rows("nighantu_segments.csv"))


@functools.lru_cache(None)
def text_source_ids():
    """text id -> source id (the id the learned tables use to say where a pair was seen)."""
    return {int(r["id"]): r["source_id"] for r in rows("texts.csv")}


@functools.lru_cache(None)
def epic_vocabulary():
    return tuple(r["form"] for r in sorted(rows("dcs_epic_vocab_4000.csv"), key=lambda r: int(r["rank"])))


@functools.lru_cache(None)
def prose_units():
    return tuple(r["unit"] for r in sorted(rows("nulls/prose_units.csv"), key=lambda r: int(r["order"])))


@functools.lru_cache(None)
def visnupurana_verses():
    return tuple((r["line_a"], r["line_b"], r["ref"]) for r in rows("nulls/visnupurana_600.csv"))


# ------------------------------------------------------------------ third-party data (user cache)
def mw_dir():
    return os.environ.get("SMC_MW") or os.path.join(cache_dir(), "mw")


def have_mw():
    return os.path.exists(os.path.join(mw_dir(), "headwords.txt"))


class MissingData(RuntimeError):
    pass


@functools.lru_cache(None)
def mw_headwords_raw():
    p = os.path.join(mw_dir(), "headwords.txt")
    if not os.path.exists(p):
        raise MissingData("Monier-Williams headwords not found: run `python tools/fetch_mw.py` "
                          "(downloads Cologne CDSL mwxml.zip, CC BY-SA 4.0) or set SMC_MW")
    with open(p, encoding="utf-8") as f:
        return tuple(ln.rstrip("\n") for ln in f if ln.strip())


@functools.lru_cache(None)
def mw_meanings_raw():
    """headword -> [meaning, ...] (approximate rendering of the Cologne entries; used only by the optional
    synonym bridge, which is off by default)."""
    p = os.path.join(mw_dir(), "meanings.tsv")
    if not os.path.exists(p):
        raise MissingData("Monier-Williams meanings not found: run `python tools/fetch_mw.py`")
    out = {}
    with open(p, encoding="utf-8") as f:
        for ln in f:
            h, _, m = ln.rstrip("\n").partition("\t")
            out.setdefault(h, []).append(m)
    return out


def vidyut_dir():
    return os.environ.get("SMC_VIDYUT_DATA") or os.path.join(cache_dir(), "vidyut-0.4.0")


def have_vidyut():
    try:
        import vidyut  # noqa: F401
    except ImportError:
        return False
    d = vidyut_dir()
    return os.path.exists(os.path.join(d, "sandhi", "rules.csv")) and os.path.exists(os.path.join(d, "chandas", "meters.tsv"))


def dcs_dir():
    return os.environ.get("SMC_DCS") or os.path.join(cache_dir(), "dcs", "dcs", "data", "conllu", "files")


def have_dcs():
    return os.path.isdir(os.path.join(dcs_dir(), "Mahābhārata"))
