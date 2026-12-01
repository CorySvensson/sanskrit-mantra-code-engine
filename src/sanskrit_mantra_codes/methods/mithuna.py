"""Mithuna, the deity-pair cipher (registry key: mithuna).

Definition (registry, Śrīvidyā lineage): a divine couple (a god and goddess named together)
stands for one letter; the pair, not either name, is the unit.

Table status. The shipped `mithuna` table (table 10 of data/cipher_entries.csv, 5 rows) maps single deity
names (viṣṇu, rudra, brahmā, pṛthivī, rudrāṇī), not couples, so it does not match the definition. But the corpus does
hold couple -> letter tables in plain sight: the mātṛkā nyāsa series in which each letter is
installed with a god-goddess pair in the dual dative, "<letter>ṃ <god><goddess>(ā|ī|ū)bhyāṃ namaḥ"
(the śrīkaṇṭhādi Rudra-Śakti series, the keśavādi Viṣṇu-Śakti series, the 51 Kāma-Rati
couples). `extract_couples` reads such lines; the caller builds a table from what is attested.
No table is invented here.

What is built:
  * `extract_couples(text)`: (letter, couple, line) triples from the nyāsa form above;
  * attestation: "mithuna" within 40 characters of a letter / bīja / mantra / writing word
    (the method named in a cipher context); null: circular shift of the context words;
  * the generic code-word cluster scanner (methods/_table.py) for a caller-supplied couple table
    (keys such as "umāmaheśvara"), k = 2 distinct couples, gap 60. It runs only when a table
    is given.
Limits: "mithuna" is also the zodiac sign Gemini and the ordinary word for a sexual pair;
the context requirement and the null address the base rate. Character level.
"""
import re

from ..scanners import sites
from . import _cooc, _table

KEY = "mithuna"
NAME = "Mithuna"
HAS_SCANNER = True
GAP, K = 60, 2
TERM_RE = re.compile(r"mithun")
_L = "a-zāīūṛṝḷḹṅñṭḍṇśṣ"
# form A: one dual-dative couple ("kaṃ krodhīśamahākālībhyāṃ namaḥ", spaces allowed inside)
COUPLE_RE = re.compile(r"(?<![" + _L + r"])([" + _L + r"]{1,3})ṃ\s?([" + _L + r"ṃ ]{4,40}?[āīū])bhyāṃ\s?nam[aoā]")
# form B: god and goddess in separate datives ("kaṃ krodhīśāya mahākālyai namaḥ")
COUPLE_B_RE = re.compile(r"(?<![" + _L + r"])([" + _L + r"]{1,3})ṃ\s?([" + _L + r"ṃ]{3,25}?)(?:āya|aye|e)\s?"
                         r"([" + _L + r"ṃ]{2,25}?)(?:yai|āyai|āyāḥ)\s?nam[aoā]")
# kara-nyāsa duals ("aṅguṣṭhābhyāṃ namaḥ": to both thumbs) are body parts, not couples
NOT_COUPLE = re.compile(r"guṣṭh|guṣṭ|tarjan|madhyam|anāmik|kaniṣṭh|karatal|karapṛṣṭh|pād|hast|netr|karṇ|stan|"
                        r"bāhu|jaṅgh|ūru|gulph|nāsik|kapol|oṣṭh|dant|bhuj|skandh|śrot|cakṣu")
CTX_RE = re.compile(r"(varṇ|akṣar|bīj|mantr|likh|lipi|uddhār|mātṛk)")
W = 40


def _letter(b):
    """Letter of the nyāsa bīja. "oṃ" is skipped: it is far more often the praṇava opening a line
    than the letter o of a series (so the o-couple of each series is not recovered)."""
    from ._positional import MATRKA
    return b if b in MATRKA and b != "o" else None


def extract_couples(text):
    """(letter, couple, line) from nyāsa lines in form A ("<letter>ṃ <couple>bhyāṃ namaḥ") or
    form B ("<letter>ṃ <god>āya <goddess>yai namaḥ"; returned as "god+goddess" stems).
    Kara-nyāsa body-part duals are excluded."""
    f = sites.Flat(text)
    out = []
    for p, m in sites.find(f, COUPLE_RE):
        L, c = _letter(m.group(1)), m.group(2).replace(" ", "")
        if L and "ṃ" not in c and not NOT_COUPLE.search(c):
            out.append((L, c, f.line(p)))
    for p, m in sites.find(f, COUPLE_B_RE):
        L, c = _letter(m.group(1)), m.group(2) + "+" + m.group(3)
        if L and "ṃ" not in c and not NOT_COUPLE.search(c):
            out.append((L, c, f.line(p)))
    return sorted(out, key=lambda x: x[2])


def table_from_attestations(triples_by_text, min_texts=2, min_share=0.8):
    """Couple -> letter, keeping couples attested in >= min_texts texts whose majority letter
    holds >= min_share of their attestations. triples_by_text: {text: [(letter, couple, line)]}."""
    import collections
    by = collections.defaultdict(collections.Counter)
    texts = collections.defaultdict(set)
    for t, trs in triples_by_text.items():
        for L, c, _ in trs:
            by[c][L] += 1
            texts[c].add(t)
    table = {}
    for c, cnt in by.items():
        L, n = cnt.most_common(1)[0]
        if len(texts[c]) >= min_texts and n / sum(cnt.values()) >= min_share:
            table[c] = L
    return table


def encode(letters, table):
    inv = {v: k for k, v in table.items()}
    return [inv[L] for L in letters if L in inv]


def decode(couples, table):
    return [table[c] for c in couples if c in table]


def scan(text, table=None):
    f = sites.Flat(text)
    pairs, _, _ = _cooc.pair_sites(f, TERM_RE, CTX_RE, W, False)
    out = [_cooc.site_dict(f, p, KEY, "attestation", ctx_word=bm.group(0)) for p, _, (_, bm) in pairs]
    if table:
        out += _table.scan_clusters(text, table, GAP, K, None, 0, 0, KEY)
    return out


def null_test(text, reps=100, seed=0, name=""):
    f = sites.Flat(text)
    real, null = _cooc.pair_test(f, TERM_RE, CTX_RE, W, reps, sites.text_rng(seed, name), False)
    return {"attestation": {"real": real, "null": null}}
