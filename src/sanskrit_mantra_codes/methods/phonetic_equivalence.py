"""Phonetic-equivalence tolerance class (registry key: phonetic_equivalence).

Definition (registry, Uddhārakośa, compiled by Dakṣiṇāmūrti; cited, not quoted): pa and pha
are not distinguished when a mantra is extracted orally, while the written table keeps them
apart. The registry generalises to other paired classes (ba/va, śa/ṣa/sa, ḷa/la).

The rule is a reading tolerance, not a concealment layout, so its corpus signature is the
statement itself. D2 scanner:
  site   a named letter pair in a dual or paired-genitive form, with an equivalence word
         within 40 characters:
           "X-kārasya Y-kārasya", "X-kāra-Y-kārayoḥ", "ralayoḥ", "bavayor" ...
           equivalence words: abheda, bhedo nāsti, na bhedaḥ, aikya, sāmya, samāna, sāvarṇya,
           ekatva, abhinna, tulya
  test 1 site count against a circular-shift null of the equivalence words
  test 2 class test: are the paired letters phonetically related (same place of articulation,
         or a classical pair ba/va, ra/la, ḍa/la, ja/ya, ṇa/na, śa/ṣa/sa) more often than
         when the second letters are permuted among the sites?
`decode(a, b, cls)` merges letters under a class (for consensus voting).
Limits: the bare dual "X-Y-yoḥ" is also an ordinary dual of two-syllable words (balayoḥ); the
equivalence word and the null control this, single sites can still be grammar. Character level.
"""
import re

from ..scanners import sites
from . import _cooc

KEY = "phonetic_equivalence"
NAME = "Phonetic-equivalence tolerance class"
HAS_SCANNER = True
encode = None

_C = r"(?:kṣ|kh|gh|ch|jh|ṭh|ḍh|th|dh|ph|bh|[kgṅcjñṭḍṇtdnpbmyrlvśṣsh])"
PAIR_RE = re.compile(r"(" + _C + r")akārasya\s?(" + _C + r")akārasya"
                     r"|(" + _C + r")akāra\s?(" + _C + r")akārayo"
                     r"|(" + _C + r")a(" + _C + r")ayo[rḥsś]?\b")
EQUIV_RE = re.compile(r"(abhed|bhedo nāst|bhedonāst|bhedaḥ nāst|bhedanāst|na bhed|nabhed|aiky|sāmy|samān|"
                      r"sāvarṇ|ekatv|abhinn|tuly)")
W = 40
PLACE = {"velar": "k kh g gh ṅ h", "palatal": "c ch j jh ñ y ś", "retroflex": "ṭ ṭh ḍ ḍh ṇ r ṣ",
         "dental": "t th d dh n l s", "labial": "p ph b bh m v"}
PLACE_OF = {c: k for k, v in PLACE.items() for c in v.split()}
CLASSIC = {frozenset(p) for p in (("b", "v"), ("r", "l"), ("ḍ", "l"), ("j", "y"), ("ṇ", "n"),
                                  ("ś", "ṣ"), ("ś", "s"), ("ṣ", "s"))}
DEFAULT_CLASS = [{"p", "ph"}, {"b", "v"}, {"ś", "ṣ", "s"}, {"ḷ", "l"}]


def related(a, b):
    if a == b:
        return False
    return frozenset((a, b)) in CLASSIC or (a in PLACE_OF and PLACE_OF.get(a) == PLACE_OF.get(b))


def decode(a, b, cls=None):
    """True if consonants a, b are equivalent under the class (default: the registry pa/pha
    statement plus its listed generalisations)."""
    return any(a in s and b in s for s in (cls or DEFAULT_CLASS))


def _sites(f):
    eq = [p for p, _ in sites.find(f, EQUIV_RE, False)]
    out = []
    for p, m in sites.find(f, PAIR_RE):
        g = [x for x in m.groups() if x]
        if len(g) != 2 or g[0] == g[1]:
            continue
        out.append((p, g[0], g[1], sites.near(p, eq, W) is not None))
    return out, eq


def scan(text):
    f = sites.Flat(text)
    s, _ = _sites(f)
    return [_cooc.site_dict(f, p, KEY, "equivalence_statement", pair=(a, b), related=related(a, b))
            for p, a, b, ok in s if ok]


def null_test(text, reps=100, seed=0, name=""):
    f = sites.Flat(text)
    rng = sites.text_rng(seed, name)
    s, eq = _sites(f)
    ppos = [p for p, _, _, _ in s]
    good = [(a, b) for _, a, b, ok in s if ok]

    def stat(xa, xb):
        return sum(1 for a, b in zip(xa, xb) if related(a, b))
    la, lb = [a for a, _ in good], [b for _, b in good]
    return {"sites": {"real": sites.cooc_count(ppos, eq, W),
                      "null": sites.shift_null(ppos, eq, W, len(f), reps, rng)},
            "related_pairs": {"real": stat(la, lb), "null": sites.label_null(la, lb, stat, reps, rng)}}
