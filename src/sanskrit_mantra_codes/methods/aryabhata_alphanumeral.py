"""Āryabhaṭa alphabetic numerals (registry key: aryabhata_alphanumeral).

Definition: Āryabhaṭīya, Gītikāpāda 2 (Clark 1930 translation; GRETIL e-text). Stop
consonants ka..ma count 1..25, ya..ha count 30, 40 .. 100; the vowel multiplies by a power of
100 (a = 1, i = 100, u = 100^2 ...). Example: khyughṛ = 4,320,000.

Ported from an earlier scanner (M5): V_MUL, VARGA, AVARGA, CVAL, ab_value,
tokens, TriLM. The project scan keeps a token only if it decodes fully, has value >= 1000,
and is improbable under a character-trigram model of ordinary Sanskrit (threshold set at
80 % recall on the Āryabhaṭīya's own marked numeral words). Here the model is built from
texts you pass in (`TriLM.from_texts`); without a model `scan` returns every decodable
token, which in ordinary text is mostly noise.

Toolkit addition (marked): `encode`, one syllable per nonzero base-100 group.
"""
import collections
import math
import re

from ..iast import NORM, as_lines

KEY = "aryabhata_alphanumeral"
NAME = "Āryabhaṭa alphabetic numerals"
HAS_SCANNER = True

V_MUL = {"a": 0, "ā": 0, "i": 2, "ī": 2, "u": 4, "ū": 4, "ṛ": 6, "ṝ": 6, "ḷ": 8, "ḹ": 8,
         "e": 10, "ai": 12, "o": 14, "au": 16}
VARGA = ["k", "kh", "g", "gh", "ṅ", "c", "ch", "j", "jh", "ñ", "ṭ", "ṭh", "ḍ", "ḍh", "ṇ",
         "t", "th", "d", "dh", "n", "p", "ph", "b", "bh", "m"]
AVARGA = ["y", "r", "l", "v", "ś", "ṣ", "s", "h"]
CVAL = {c: i + 1 for i, c in enumerate(VARGA)}
CVAL.update({c: 30 + 10 * i for i, c in enumerate(AVARGA)})
C_SORT = sorted(CVAL, key=len, reverse=True)
V_SORT = sorted(V_MUL, key=len, reverse=True)
TOK = re.compile(r"[a-zāīūṛṝḷḹṅñṭḍṇśṣṃḥ]+")


def ab_value(tok):
    """Aryabhata value of a token, or None if it is not a pure (C+V)+ string."""
    i, n, val, cl = 0, len(tok), 0, []
    while i < n:
        c = next((c for c in C_SORT if tok.startswith(c, i)), None)
        if c:
            cl.append(CVAL[c]); i += len(c); continue
        v = next((v for v in V_SORT if tok.startswith(v, i)), None)
        if v and cl:
            val += sum(cl) * 10 ** V_MUL[v]; cl = []; i += len(v); continue
        return None
    return None if cl else val


def tokens(text):
    return TOK.findall(text.lower().translate(NORM))


class TriLM:
    def __init__(self, cnt):
        self.c3 = cnt
        self.c2 = collections.Counter()
        for k, v in cnt.items():
            self.c2[k[:2]] += v
        self.V = 60

    @classmethod
    def from_texts(cls, texts):
        """Character-trigram counts over the tokens of the given texts (strings)."""
        cnt = collections.Counter()
        for t in texts:
            for w in tokens(t):
                s = "^^" + w + "$"
                for k in range(2, len(s)):
                    cnt[s[k - 2:k + 1]] += 1
        return cls(cnt)

    def score(self, w):
        s = "^^" + w + "$"
        lp = [math.log((self.c3.get(s[k - 2:k + 1], 0) + 0.1) / (self.c2.get(s[k - 2:k], 0) + 0.1 * self.V))
              for k in range(2, len(s))]
        return sum(lp) / len(lp)


def calibrate_threshold(lm, gold_words, recall=0.8):
    """Threshold that keeps `recall` of known numeral words (project rule: 80 %)."""
    sc = sorted(lm.score(w) for w in gold_words)
    return sc[min(len(sc) - 1, int(recall * len(sc)))] + 1e-6


_VOW_FOR_EXP = {0: "a", 2: "i", 4: "u", 6: "ṛ", 8: "ḷ", 10: "e", 12: "ai", 14: "o", 16: "au"}


def _group(g):
    if g <= 25:
        return VARGA[g - 1]
    t = (g // 10) * 10
    if t >= 30:
        r = g - t
        return AVARGA[(t - 30) // 10] + (VARGA[r - 1] if r else "")
    return VARGA[19] + VARGA[g - 21]          # 26..29 = 20 + 6..9


def encode(n):
    """Positive integer < 10**18 -> one Āryabhaṭa token (toolkit addition)."""
    n = int(n)
    if n < 1 or n >= 10 ** 18:
        raise ValueError("encode supports 1 <= n < 10**18")
    out, k = [], 0
    while n:
        n, g = divmod(n, 100)
        if g:
            out.append(_group(g) + _VOW_FOR_EXP[2 * k])
        k += 1
    return "".join(out)


def decode(token):
    return ab_value(token)


def scan(text, lm=None, threshold=None, min_value=1000):
    """Tokens (len >= 4, no ṃ/ḥ) that decode fully with value >= min_value; if a model and
    threshold are given, only those scoring below the threshold (project rule)."""
    out = []
    for ln, t in as_lines(text):
        for w in tokens(t):
            if len(w) < 4 or "ṃ" in w or "ḥ" in w:
                continue
            v = ab_value(w)
            if v is None or v < min_value:
                continue
            if lm is not None and threshold is not None:
                sc = lm.score(w)
                if sc >= threshold:
                    continue
            else:
                sc = None
            out.append({"method": KEY, "token": w, "value": v,
                        "lm": None if sc is None else round(sc, 3), "line_start": ln, "line_end": ln})
    return out
