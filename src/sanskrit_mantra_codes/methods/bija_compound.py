"""Bīja-compound (registry key: bija_compound).

Definition: code-names stand for whole seed syllables (māyā = hrīṃ, lakṣmī = śrīṃ, kāma = klīṃ),
not single letters. Registry source: the Devīrahasya Uddhārakośa compiled by Dakṣiṇāmūrti from
15+ tantras, which marks such names as anṛta / kṛtrima ("artificial"). Printed bīja lexicons of
the same kind: the Bījābhidhāna and Bīja-nighaṇṭu (Tantrābhidhāna, Avalon).

The code-name tables ship as tables 83 and 85 of data/cipher_entries.csv (from Muktabodha e-texts, CC BY-NC 4.0).
Pass one as
`table` (code-name -> bīja). The decode pipeline does the per-word lookup; this module adds the
corpus scanner, built on methods/_table.py:
  * clusters of >= 3 distinct code-names with gaps <= 40 characters, decoded to a bīja string;
  * key-permutation test when a `score` is given (the drain uses literal bīja-bigram counts from
    the corpus: does the true table give bīja sequences that occur literally elsewhere more often
    than random tables do?);
  * term-shift null for the cluster count;
  * attestation: anṛta / kṛtrima within 40 characters of bīja.
Limits: most code-names are ordinary words (māyā, lakṣmī, kāma); clusters in praise lists decode
to noise, which the key-permutation test is meant to separate. Character level.
"""
import re

from ..scanners import sites
from . import _table

KEY = "bija_compound"
NAME = "Bīja-compound"
HAS_SCANNER = True
GAP, K = 40, 3
LABEL_RE = re.compile(r"(anṛt|kṛtrim)")
BIJA_RE = re.compile(r"(bīj|bīja)")


def encode(bijas, table):
    inv = {}
    for k, v in table.items():
        inv.setdefault(v, k)
    return [inv[b] for b in bijas if b in inv]


def decode(names, table):
    return [table[n] for n in names if n in table]


def scan(text, table=None, score=None, reps=200, seed=0, compiled=None):
    out = []
    if table:
        out += _table.scan_clusters(text, table, GAP, K, score, reps, seed, KEY, compiled)
    f = sites.Flat(text)
    b = [p for p, _ in sites.find(f, BIJA_RE, False)]
    for p, m in sites.find(f, LABEL_RE, False):
        if sites.near(p, b, 40) is not None:
            out.append({"method": KEY, "kind": "attestation", "pos": p, "line_start": f.line(p),
                        "line_end": f.line(p), "match": m.group(0), "context": f.snippet(p)})
    return out


def null_test(text, table, reps=100, seed=0, name="", compiled=None):
    real, null = _table.cluster_null(text, table, GAP, K, reps, seed, name, compiled)
    return {"clusters": {"real": real, "null": null}}
