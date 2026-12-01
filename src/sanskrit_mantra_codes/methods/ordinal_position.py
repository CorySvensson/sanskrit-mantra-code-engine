"""Ordinal position (registry key: ordinal_position).

Definition: an ordinal number word stands for the letter at that place in the 50-letter
varṇamālā ("tṛtīya" = the 3rd letter = i). Attested in the Mātṛkārṇanighaṇṭu table (table 92): 23 of 25 ordinals exact
(research corpus count).

Two parts:
  * `decode(words)` is the decode-pipeline layer, from an earlier scanner
    (word index i -> ATBASH_ALPHABET[i mod 50]). It depends only on the word count and is kept
    for parity with the pipeline.
  * `scan(text)` is the corpus scanner for the method as the registry defines it:
    an ordinal (1 to 16) within 14 characters of a letter noun (varṇa / akṣara / -ārṇa / lipi;
    varṇana and varṇita, "description", excluded),
    with no varga name or svara next to it (those are positional_grid sites). Each site is
    decoded by position (`decode_ordinal`). Character level, so unspaced texts are covered.
    Null (`null_test`): circular shift of ordinal positions against letter-noun positions.
Limits: "tṛtīyo varṇaḥ" can also mean "the third caste" or "the third colour"; a site is a
candidate. Ordinals above 16 and the bare ādya / antya are not read.
"""
from ..scanners import sites
from . import _positional as P
from .atbash import ATBASH_ALPHABET

KEY = "ordinal_position"
NAME = "Ordinal-Position (Mātṛkārṇanighaṇṭu)"
HAS_SCANNER = True
encode = None


def ordinal_letters(n_words):
    return ''.join(ATBASH_ALPHABET[i % len(ATBASH_ALPHABET)] for i in range(n_words))


def decode(words):
    """List of words -> the ordinal letter string (one letter per word; pipeline layer)."""
    return ordinal_letters(len(list(words)))


def decode_ordinal(word):
    """Ordinal word (any case form) -> the mātṛkā letter at that place, or None."""
    m = P.ORD_RE.match(word.lower())
    return P.MATRKA[P.ORD_N[m.group(1)] - 1] if m else None


def scan(text):
    f = sites.Flat(text)
    return [dict(h, method=KEY) for h in P.detect(f) if h["kind"] == "ORD_LETTER"]


def null_test(text, reps=100, seed=0, name=""):
    f = sites.Flat(text)
    null, real = P.null_counts(f, {"ORD_LETTER"}, reps, sites.text_rng(seed, name))
    return {"sites": {"real": real, "null": null}}
