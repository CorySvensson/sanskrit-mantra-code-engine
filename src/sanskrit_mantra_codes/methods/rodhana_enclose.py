"""Rodhana, three-point enclosure (registry key: rodhana_enclose).

Definition: the mantra stands at the beginning, middle and end of the name
(S x.. S y.. S). Śāradātilaka v.140; Kubjikāmata 4.32; Netratantra commentary.

Ported from an earlier scanner (M3): a bīja-like syllable (ending in ṃ)
exactly three times, evenly spaced (gaps 3 to 9 syllables, second gap within one of the
first), enclosing two different segments, and not part of a longer periodic run.
"""
from ..iast import as_lines, iast_units, stream_of
from ._yojana import rodhana

KEY = "rodhana_enclose"
NAME = "Rodhana (3-point enclosure)"
HAS_SCANNER = True


def encode(bija, name):
    """Split the name's syllables in two halves and enclose: S h1 S h2 S."""
    u = iast_units(name)
    h = len(u) // 2
    return [bija] + u[:h] + [bija] + u[h:] + [bija]


def decode(units, bija):
    """Remove the three enclosing bījas and return the name."""
    return "".join(x for x in units if x != bija)


def scan(text):
    U, L = stream_of(as_lines(text))
    return [dict(h, method=KEY) for h in rodhana(U, L)]
