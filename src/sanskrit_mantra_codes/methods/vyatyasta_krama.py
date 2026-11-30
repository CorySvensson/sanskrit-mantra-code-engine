"""Vyatyasta-krama / vyākula-krama, scrambled syllable order (registry key: vyatyasta_krama).

Definition: Tantrarāja-tantra 3.55-57 (the verse describes its own method; Woodroffe's
1919 edition prints the key). The 8 syllables of each pāda are permuted by the involution
1<->8, 2<->4, 3<->6, 5<->7, which is its own inverse.

Ported unchanged:
  * PERM8 and `unscramble` from an earlier scanner script;
  * BAD_ONSET, `bad_onsets`, `mw_cov`, `score`, `evaluate` (the PRONG B fingerprint) from
    an earlier scanner script.
Changed: `scan` works on text you pass in, splits on danda / newline as the project does for
passages, and takes an optional lexicon. Without a lexicon only the onset test is used.
A string that improves under the swap is a candidate; the project found most flagged sites
were method discussion, not scrambled strings.
"""
import re

from ..iast import aksaras, as_lines
from ..scanners.attestation import census_scan

KEY = "vyatyasta_krama"
NAME = "Vyatyasta-krama (positional swap-permutation transposition)"
HAS_SCANNER = True

# the involution permutation on 8-syllable pādas (0-indexed): swap (0,7)(1,3)(2,5)(4,6)
PERM8 = {0: 7, 7: 0, 1: 3, 3: 1, 2: 5, 5: 2, 4: 6, 6: 4}
BAD_ONSET = ("ṅ", "ṇ", "ṃ", "ḥ")     # tokens that cannot begin a normal Sanskrit word


def unscramble(aks):
    """apply the involution swap to each 8-syllable block."""
    out = []
    for b in range(0, len(aks), 8):
        block = aks[b:b + 8]
        if len(block) == 8:
            nb = [None] * 8
            for k in range(8):
                nb[PERM8[k]] = block[k]
            out.extend(nb)
        else:
            out.extend(block)   # ragged tail: leave as-is
    return out


encode = unscramble
decode = unscramble


def bad_onsets(tokens):
    return sum(1 for t in tokens if t and t[0] in BAD_ONSET)


def mw_cov(s, mw):
    """greedy longest-match MW coverage of a spaceless IAST string (0..1)."""
    s = re.sub(r"[\s'’|.,\-ṃḥ]", "", s.lower())
    if not s:
        return 0.0
    i, covered = 0, 0
    while i < len(s):
        best = 0
        for L in range(min(18, len(s) - i), 2, -1):   # words ≥3 chars
            if s[i:i + L] in mw:
                best = L; break
        if best:
            covered += best; i += best
        else:
            i += 1
    return covered / len(s)


def reverse_aks(aks):
    return list(reversed(aks))


def score(tokens, mw):
    joined = "".join(tokens)
    return bad_onsets(tokens), mw_cov(joined, mw)


def evaluate(aks, mw):
    """try transposition + reversal; return the best-improving transform's stats."""
    b_on, b_cov = score(aks, mw)
    results = []
    for name, fn in [("transpose8", unscramble), ("reverse", reverse_aks)]:
        out = fn(aks)
        o_on, o_cov = score(out, mw)
        results.append((name, out, o_on, o_cov))
    best = max(results, key=lambda r: ((b_on - r[2]), (r[3] - b_cov)))
    return (b_on, b_cov), best


def scan(text, lexicon=None, with_attestation=False):
    """Segments (split on danda / newline, >= 4 tokens) with an impossible onset whose
    best transform lowers the onset count (or raises lexicon coverage)."""
    mw = set(lexicon or ())
    hits = []
    for ln, t in as_lines(text):
        for seg in re.split(r"[|।॥]+", t):
            toks = [x for x in seg.split() if x]
            if len(toks) < 4 or bad_onsets(toks) < 1:
                continue
            aks = aksaras(seg)
            (b_on, b_cov), (name, out, o_on, o_cov) = evaluate(aks, mw)
            if o_on < b_on or (mw and o_cov > b_cov):
                hits.append({"method": KEY, "transform": name, "before_onsets": b_on,
                             "after_onsets": o_on, "before_cov": round(b_cov, 3),
                             "after_cov": round(o_cov, 3), "output": " ".join(out),
                             "line_start": ln, "line_end": ln})
    if with_attestation:
        hits += census_scan(text, "vyatyasta_krama", method_key=KEY)
    return hits
