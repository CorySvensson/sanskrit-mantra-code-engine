"""Grathana, 1:1 interleave (registry key: grathana_interleave).

Definition: the name's letters are placed one between one among the mantra's letters
(M N M N ...). Śāradātilaka vv.136-137 (six yojanā verse); Tantrarāja v.72
("ekāntaraṃ tu grathanam"); Kubjikāmata 4.32. Agni Purāṇa 342 lists the related vidarbha.
Registry worked example: a Gāyatrī with oṃ between every syllable.

Ported from an earlier scanner (M1). The detector finds one fixed syllable in
every second slot for at least R_INTER periods, with at least three different syllables in
the variable slots. `encode`/`decode` follow the same layout (fixed unit + name stream).
"""
from ..iast import as_lines, iast_units, stream_of
from ._yojana import interleave

KEY = "grathana_interleave"
NAME = "Grathana (1:1 interleave)"
HAS_SCANNER = True


def encode(fixed, name):
    """fixed: one syllable (e.g. 'oṃ'); name: IAST string. Returns syllables F n1 F n2 ..."""
    out = []
    for u in iast_units(name):
        out += [fixed, u]
    return out


def decode(units):
    """Recover the name stream from F n1 F n2 ... (the variable slots)."""
    units = list(units)
    return "".join(units[1::2])


def scan(text):
    U, L = stream_of(as_lines(text))
    return [dict(h, method=KEY) for h in interleave(U, L) if h["m"] == "grathana"]
