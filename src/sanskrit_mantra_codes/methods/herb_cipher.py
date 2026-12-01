"""Varṇauṣadhi, the herb-letter cipher (registry key: herb_cipher).

Definition: Prapañcasāra 3.53 (as cited and expanded in the Śrīvidyārṇava) assigns one plant to
each of the 51 letters a .. kṣa, in order ("ādīnām iti kathitā varṇānāṃ kramavaśād athauṣadhayaḥ").
A list of plants in sequence can then carry a letter string.

The kośa (plant -> letter) ships as table 87 of data/cipher_entries.csv (51 names, from a Muktabodha e-text,
CC BY-NC 4.0). Pass it as `table` (plant name -> letter, e.g. {"candana": "a", ...}).

D2 scanner, built on methods/_table.py:
  * clusters of >= 4 distinct kośa plants with gaps <= 40 characters;
  * each cluster decoded with the kośa, letters assembled into an IAST string (`assemble`);
  * key-permutation test with a character-trigram model (`lm.score`): is the true kośa's decode
    more Sanskrit-like than the decodes under random kośas? p per cluster; corpus test = share
    of clusters with p <= 0.05 against 5 %.
  * attestation: lines naming varṇauṣadhi (method statement).
`encode(letters, table)` writes a plant list for a letter string (positive controls).
Limits: medical and offering lists are full of these plants; they decode to noise and the
key-permutation test is what separates them. A message shorter than 4 letters, or one spread
over plant names with gaps over 40 characters, is not seen. Character level.
"""
import re

from ..scanners import sites
from . import _table
from .atbash import ATBASH_ALPHABET

KEY = "herb_cipher"
NAME = "Varṇauṣadhi"
HAS_SCANNER = True
GAP, K = 40, 4
ATTEST_RE = re.compile(r"(varṇauṣadh|varṇauṣadhī|varṇoṣadh|varṇānāṃ\s?\S{0,20}oṣadh|auṣadhayo\s?varṇ)")
VOWEL_LETTERS = set(ATBASH_ALPHABET[:16])


def assemble(letters):
    """Letter names -> IAST string. A consonant letter (ka) gives its consonant plus inherent a,
    unless a vowel letter follows (then the vowel replaces a). aṃ / aḥ after a vowel become ṃ / ḥ."""
    out = []
    for i, L in enumerate(letters):
        nxt = letters[i + 1] if i + 1 < len(letters) else None
        if L in ("aṃ", "aḥ") and out:
            out.append(L[1]); continue
        if L in VOWEL_LETTERS:
            out.append(L); continue
        c = L[:-1] if L.endswith("a") else L
        out.append(c if (nxt in VOWEL_LETTERS and nxt not in ("aṃ", "aḥ")) else c + "a")
    return "".join(out)


def letters_of(iast):
    """IAST string -> letter names (inverse of `assemble` for C V and V syllables)."""
    from ..iast import aksaras
    out = []
    for ak in aksaras(iast):
        tail = ak[-1] if ak[-1] in "ṃḥ" else ""
        core = ak[:-1] if tail else ak
        v = next((x for x in ("ai", "au", "ā", "ī", "ū", "ṛ", "ṝ", "ḷ", "ḹ", "a", "i", "u", "e", "o")
                  if core.endswith(x)), "")
        cons = core[:len(core) - len(v)]
        if cons:
            out.append(cons + "a")
            if v and v != "a":
                out.append(v)
        else:
            out.append(v)
        if tail:
            out.append("a" + tail)
    return out


def encode(iast, table):
    inv = {v: k for k, v in table.items()}
    return [inv[L] for L in letters_of(iast) if L in inv]


def decode(plants, table):
    return assemble([table[p] for p in plants if p in table])


def scan(text, table=None, lm=None, reps=200, seed=0, compiled=None):
    out = []
    if table:
        score = (lambda L: lm.score(assemble(L))) if lm is not None else None
        for h in _table.scan_clusters(text, table, GAP, K, score, reps, seed, KEY, compiled):
            h["decode_iast"] = assemble(h["decode"])
            out.append(h)
    f = sites.Flat(text)
    for p, m in sites.find(f, ATTEST_RE, False):
        out.append({"method": KEY, "kind": "attestation", "pos": p, "line_start": f.line(p),
                    "line_end": f.line(p), "match": m.group(0), "context": f.snippet(p)})
    return out


def null_test(text, table, reps=100, seed=0, name="", compiled=None):
    real, null = _table.cluster_null(text, table, GAP, K, reps, seed, name, compiled)
    return {"clusters": {"real": real, "null": null}}
