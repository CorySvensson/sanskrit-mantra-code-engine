"""Positional grid / coordinate (registry key: positional_grid).

Definition: a letter is addressed by its position in the mātṛkā laid out as rows (vargas)
and columns (ordinals): "the fifth of the ka-group" = ṅa, "the sixth vowel" = ū. Registry
sources: Svacchanda-tantra vv. 73-75 with Kṣemarāja's Udyota (the Aghoreśvarī uddhāra),
Tantrarāja-tantra Paṭala 2 (the drawn 5 x 10 grid), Netra-tantra ch. 2.

D2 scanner. Site kinds (see _positional.py):
  ORD_VARGA   ordinal within 14 characters of a varga name (kavarga, kādivarga, ... śavarga)
  ORD_VOWEL   ordinal within 14 characters of svara
  LETTER_REL  a letter name with pūrva / para / uttara (the letter before / after) or
              ādi / anta (first / last of that letter's varga)
`decode(site)` returns the letter the descriptor resolves to.
Null (`null_test`): circular shift of ordinal positions against varga and svara positions.
LETTER_REL is one compound word and has no co-location null; it is reported as a count.
Limits: the drawn grid of Tantrarāja Paṭala 2 needs the figure; "para" also means "highest",
so LETTER_REL over-counts. Sites are candidates. Character level (unspaced texts covered).
"""
from ..scanners import sites
from . import _positional as P

KEY = "positional_grid"
NAME = "Positional-Grid / Coordinate (mātṛkā 5×10)"
HAS_SCANNER = True
KINDS = ("ORD_VARGA", "ORD_NVARGA", "ORD_VOWEL", "LETTER_REL")


def encode(letter, style="varga"):
    """Positional descriptor for a letter: 'fifth of the ka-group' style (IAST, plain)."""
    names = {n: (s if s.endswith("a") else s + "a") for s, n in P.ORD_STEMS}
    if letter in P.VOWELS:
        return f"{names[P.VOWELS.index(letter) + 1]}ḥ svaraḥ"
    for v, row in P.VARGAS.items():
        if letter in row:
            return f"{v}avargasya {names[row.index(letter) + 1]}ḥ"
    return None


def decode(site):
    """A site dict from `scan`, or a descriptor string -> letter (or None)."""
    if isinstance(site, str):
        h = P.detect(sites.Flat(site))
        return h[0]["letter"] if h else None
    return site.get("letter")


def scan(text):
    f = sites.Flat(text)
    return [dict(h, method=KEY) for h in P.detect(f) if h["kind"] in KINDS]


def null_test(text, reps=100, seed=0, name=""):
    f = sites.Flat(text)
    null, real = P.null_counts(f, {"ORD_VARGA", "ORD_VOWEL"}, reps, sites.text_rng(seed, name))
    return {"sites": {"real": real, "null": null}}
