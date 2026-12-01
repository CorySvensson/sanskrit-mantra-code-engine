"""Element-class varga constraint (registry key: varga_element_constraint).

Definition (registry; Rudrayāmala / Svatantra varṇa-saṃjñā as printed in the Tantrābhidhāna):
a code-word's element class fixes the group of the letter it encodes, collapsing the search from
50 letters to 5-10. Registry mapping (tested here as stated, not assumed true):
  vāyu -> ka-varga + ya ra la va;  agni -> ca-varga;  pṛthvī -> ṭa-varga;
  jala -> ta-varga;               ākāśa -> pa-varga + śa ṣa sa ha.
The Svatantra verses give ten code-words per element "in bhūtalipi order"; that word list is in
a Muktabodha e-text and is DATA, not shipped. Pass it as `element_words` ({element: [words]}).

Status note: before this module no scanner existed for this method.

Scanner, two parts:
  1. `concordance(entries, element_words)`: over a cipher table's (code-word, letter) entries,
     how many element-class code-words map to a letter inside the registry group for their
     element? Null: letters permuted among the same entries (label null). This is the direct
     test of the constraint on the code tables (data/cipher_entries.csv). Entries whose value is not one of the 50
     mātṛkā letters (placeholders such as "agni-1", bīja values) are dropped.
  2. `scan(text)`: attestation of the apparatus: an element name compounded with a letter noun
     (vāyuvarṇa, vahnyarṇa, bhūmivarṇa, jalavarṇa, ākāśavarṇa, vyomavarṇa ...) or the word
     varṇasaṃjñā. Null: none (compound attestation); reported as a count.
Limits: the registry mapping does not cover vowels, which the bhūtalipi groups include; entries
that decode to vowels count as non-concordant. Character level.
"""
import random
import re

from ..scanners import sites
from . import _cooc
from ._positional import MATRKA, VARGAS

KEY = "varga_element_constraint"
NAME = "Element-Class Varga Constraint (Sva-tantra-tantra varṇa-saṃjñā)"
HAS_SCANNER = True
encode = None

MAPPING = {"vayu": set(VARGAS["k"]) | {"ya", "ra", "la", "va"},
           "agni": set(VARGAS["c"]),
           "prthvi": set(VARGAS["ṭ"]),
           "jala": set(VARGAS["t"]),
           "akasa": set(VARGAS["p"]) | {"śa", "ṣa", "sa", "ha"}}
# "agnivarṇa" alone means "fire-coloured", so the bare varṇa compound is not read; plural letter
# forms (vahnyarṇāḥ, bhūmivarṇānām, vāyujānām) and varṇasaṃjñā are.
ATTEST_RE = re.compile(r"((vāyu|vāta|vahni|vahny|agni|agny|bhūmi|pṛthv|dharā|jala|vāri|toya|vyoma|ākāś|nabh)"
                       r"(arṇ[aā]|akṣar|jān[aā]ṃ|varṇānāṃ|varṇāḥ|varṇais)|varṇasaṃjñ|varṇasañjñ)")


def decode(word, element_words, mapping=MAPPING):
    """Code-word -> the set of letters the constraint allows (empty if not an element word)."""
    el = _element_of(word, element_words)
    return set(mapping.get(el, ())) if el else set()


def _norm(w):
    return re.sub(r"[ḥṃm]$", "", w.lower().strip())


def _element_of(term, element_words):
    t = _norm(term)
    for el, ws in element_words.items():
        if any(t == _norm(x) for x in ws):
            return el
    return None


def concordance(entries, element_words, mapping=MAPPING, reps=1000, seed=0):
    """entries: iterable of (term, letter). Returns dict with n, real concordant count, null."""
    valid = set(MATRKA)
    rows = [(_element_of(t, element_words), L) for t, L in entries]
    rows = [(e, L) for e, L in rows if e and L in valid]       # drop non-letter values (placeholders)
    els, lets = [e for e, _ in rows], [L for _, L in rows]

    def stat(xa, xb):
        return sum(1 for e, L in zip(xa, xb) if L in mapping.get(e, ()))
    null = sites.label_null(els, lets, stat, reps, random.Random(seed))
    return {"n": len(rows), "real": stat(els, lets), "null": null,
            "by_element": {e: sum(1 for x, L in rows if x == e and L in mapping[e]) for e in mapping},
            "n_by_element": {e: sum(1 for x, _ in rows if x == e) for e in mapping}}


def scan(text):
    f = sites.Flat(text)
    return [_cooc.site_dict(f, p, KEY, "attestation", match=m.group(0))
            for p, m in sites.find(f, ATTEST_RE, False)]


def null_test(text, reps=100, seed=0, name=""):
    return {"attestation": {"real": len(scan(text)), "null": None}}
