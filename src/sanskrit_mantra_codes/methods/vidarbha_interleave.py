"""Vidarbha, 1:2 interleave (registry key: vidarbha_interleave).

Definition: each name letter stands between PAIRS of mantra letters (MM N MM N ...).
Śāradātilaka v.138; Tantrarāja v.72 ("vidarbho dvyantarīkṛtaḥ"); Kubjikāmata 4.33;
Agni Purāṇa 342.32 (vidarbha among the duṣkara figures).

Ported from an earlier scanner (M2): a fixed PAIR in every third slot for at
least R_INTER periods; the variable slot must vary and rarely repeat the pair.
"""
from ..iast import as_lines, iast_units, stream_of
from ._yojana import interleave

KEY = "vidarbha_interleave"
NAME = "Vidarbha (1:2 interleave)"
HAS_SCANNER = True


def encode(pair, name):
    """pair: two syllables (a, c); name: IAST string. Returns a c n1 a c n2 ..."""
    a, c = pair
    out = []
    for u in iast_units(name):
        out += [a, c, u]
    return out


def decode(units):
    units = list(units)
    return "".join(units[2::3])


def scan(text):
    U, L = stream_of(as_lines(text))
    return [dict(h, method=KEY) for h in interleave(U, L) if h["m"] == "vidarbha"]
