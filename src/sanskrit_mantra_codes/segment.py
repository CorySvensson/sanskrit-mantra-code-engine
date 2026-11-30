"""Word segmenter for unspaced (scriptio continua) IAST e-texts.

Purpose: give word-level instruments a usable token stream for e-texts transcribed without
spaces. The output is a DERIVED copy: line numbers are kept (each word is written on the source
line where it starts), punctuation and verse marks are kept, and the source is never altered.

Method: unigram (word-frequency) Viterbi segmentation over a lexicon you supply, with sandhi:
  * vowel fusion: a fused vowel may be split into final + initial vowel
      ā <- a/ā + a/ā   e <- a/ā + i/ī   o <- a/ā + u/ū   ai <- a/ā + e/ai   au <- a/ā + o/au
      ī <- i/ī + i/ī   ū <- u/ū + u/ū
    ("cāpi" -> "ca api"; both words are written out in their unfused form);
  * glides: final y / v before a vowel may stand for i/ī / u/ū ("ityādi" -> "iti ādi");
  * elided initial a after a final e / o (avagraha written or omitted: "so'pi", "sopi" -> "so api");
  * visarga and consonant sandhi are left to the lexicon: a lexicon built from spaced e-texts holds
    the surface forms (namas, tato, rāmo, tac, ity ...) because those texts space after sandhi.
  * bīja strings in the lexicon ("aiṃhrīṃśrīṃklīṃ", "kaṃkhaṃgaṃghaṃṅaṃ") are counted as their seed
    syllables, so mantra strings in unspaced text come out one seed per token;
  * lookup key: a class nasal before a stop is read as anusvāra (saṅkara = saṃkara), so the two
    spellings found in e-texts share counts. The output keeps the source spelling.
Unknown stretches are allowed at a per-character cost and are written as one token.

The module holds no lexicon. Build one with `Lexicon.from_texts` from spaced e-texts you may use.
Accuracy depends on the lexicon and on the spacing convention of the texts it was built from;
`evaluate` scores boundary precision / recall on a spaced text with its spaces removed.
"""
import collections
import math
import re

from .iast import NORM, as_lines

LETTERS = "a-zāīūṛṝḷḹṅñṭḍṇśṣḻṃḥ"
_NONLET = re.compile(f"[^{LETTERS}]+")
_APOS = re.compile(r"['’‘`@]")          # avagraha spellings (GRETIL uses @ in some files)
_LETTER = re.compile(f"[{LETTERS}]")
VOWELS = set("aāiīuūṛṝḷḹeo")
STOPS = set("kgcjṭḍtdpb")
_NASAL = re.compile(r"[ṅñṇnm](?=[kgcjṭḍtdpb])")

# fused surface -> list of (final vowel of word 1, initial vowel of word 2)
FUSION = {
    "ā": [("a", "a"), ("a", "ā"), ("ā", "a"), ("ā", "ā")],
    "e": [("a", "i"), ("a", "ī"), ("ā", "i"), ("ā", "ī")],
    "o": [("a", "u"), ("a", "ū"), ("ā", "u"), ("ā", "ū")],
    "ī": [("i", "i"), ("i", "ī"), ("ī", "i")],
    "ū": [("u", "u"), ("u", "ū"), ("ū", "u")],
    "ai": [("a", "e"), ("ā", "e"), ("a", "ai")],
    "au": [("a", "o"), ("ā", "o"), ("a", "au")],
}
GLIDE = {"y": ("i", "ī"), "v": ("u", "ū")}

# tuned on one held-out GRETIL text (Toḍalatantra) with a corpus lexicon
DEFAULTS = {"max_len": 30, "word_pen": -2.0, "fuse_cost": 3.0, "glide_cost": 3.0, "elide_cost": 3.0,
            "unk_base": 6.0, "unk_char": 2.0, "unk_max": 12, "long_from": 10, "long_pen": 0.5}


def norm(s):
    """Lower-case IAST, avagraha removed, other non-letters -> single spaces."""
    s = _APOS.sub("", s.lower().translate(NORM))
    return _NONLET.sub(" ", s).strip()


def key(s):
    """Lookup key: class nasal before a stop -> anusvāra. Length-preserving."""
    return _NASAL.sub("ṃ", s)


# bīja strings: e-texts often write a mantra's seed syllables without spaces ("aiṃhrīṃśrīṃklīṃ"),
# so the spaced corpus holds such strings as single tokens. They are split into syllables.
_BU = r"(?:[kgcjṭḍtdpbṅñṇnmyrlvśṣsh]*(?:ai|au|[aāiīuūṛṝḷḹeo])[ṃḥ]|phaṭ|svāhā|vaṣaṭ|vauṣaṭ)"
_BIJA_UNIT = re.compile(_BU)
_BIJA_STRING = re.compile(f"(?:{_BU}){{2,}}")
BIJA_SEEDS = set("oṃ hrīṃ klīṃ śrīṃ aiṃ krīṃ strīṃ hūṃ huṃ hrūṃ hraṃ hrauṃ hsauḥ sauḥ glauṃ blūṃ hlīṃ "
                 "kṣmrīṃ phreṃ krauṃ namaḥ svāhā phaṭ vaṣaṭ vauṣaṭ".split())


def bija_units(w, protect=()):
    """Seed syllables of a bīja string, or None. A string of 2+ units qualifies if one unit is a
    known seed / terminator, a string of 3+ units always, unless its stem (final ṃ / ḥ dropped)
    is a protected word (e.g. a dictionary headword such as saṃbaṃdha)."""
    if not _BIJA_STRING.fullmatch(w):
        return None
    u = _BIJA_UNIT.findall(w)
    if len(u) < 3 and not any(x in BIJA_SEEDS for x in u):
        return None
    if w[:-1] in protect or w[:-1] + "a" in protect:
        return None
    return u


class Lexicon:
    """Word -> count, with log-probabilities and a prefix set for the segmenter."""

    def __init__(self, counts, min_count=1, max_len=DEFAULTS["max_len"], variants=True,
                 split_bija=True, protect=()):
        """protect: words (any spelling) never treated as bīja strings, e.g. dictionary headwords."""
        protect = {key(p) for p in protect}
        c = collections.Counter()
        self.bija_split = 0
        for w, n in counts.items():
            if n >= min_count and 0 < len(w) <= max_len:
                k = key(w)
                u = bija_units(k, protect) if split_bija else None
                if u:
                    self.bija_split += 1
                    for x in u:
                        c[x] += n
                    continue
                c[k] += n
                if variants and w[-1] == "m" and len(w) > 1:        # final m written as ṃ before a consonant
                    c[key(w[:-1] + "ṃ")] += n
        self.counts = c
        self.total = sum(c.values()) or 1
        self.max_len = max_len
        lt = math.log(self.total)
        self.cost = {w: lt - math.log(n) for w, n in c.items()}
        self.prefixes = set()
        for w in c:
            for i in range(1, len(w) + 1):
                self.prefixes.add(w[:i])

    @classmethod
    def from_texts(cls, texts, **kw):
        """Count tokens of spaced texts (strings or (line, text) pairs)."""
        c = collections.Counter()
        for t in texts:
            for _, line in as_lines(t):
                c.update(norm(line).split())
        return cls(c, **kw)

    def save(self, path):
        with open(path, "w", encoding="utf-8") as fh:
            for w, n in self.counts.most_common():
                fh.write(f"{w}\t{n}\n")

    @classmethod
    def load(cls, path, **kw):
        c = {}
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                w, n = line.rstrip("\n").split("\t")
                c[w] = int(n)
        return cls(c, **kw)

    def __contains__(self, w):
        return w in self.cost

    def __len__(self):
        return len(self.cost)


def _fused_at(s, k):
    """Fused vowels that END at position k (exclusive) of s, longest first: list of (len, surface)."""
    out = []
    if k >= 2 and s[k - 2:k] in FUSION:
        out.append((2, s[k - 2:k]))
    if k >= 1 and s[k - 1] in FUSION:
        out.append((1, s[k - 1]))
    return out


def segment_run(run, lex, **params):
    """Segment one letter run (no spaces). Returns a list of tokens
    (start, end, word, kind): [start, end) is the surface span (the spans of two words split from
    one fused vowel overlap by that vowel), word is the restored form in the source spelling,
    kind in lex / fuse / glide / elide / unk (kind describes how the word ENDS; a word that
    begins with a restored vowel or a restored elided a follows a fuse or elide token)."""
    p = dict(DEFAULTS, **params)
    s = key(run)
    n = len(s)
    if n == 0:
        return []
    L = min(p["max_len"], lex.max_len)
    cost, prefixes, wp = lex.cost, lex.prefixes, p["word_pen"]
    lf, lp = p["long_from"], p["long_pen"]

    def wc(w):                                # word cost: -log p + per-word + long-word penalty
        return cost[w] + wp + (lp * (len(w) - lf) if len(w) > lf else 0.0)
    # state at position i: (pre, off): next word starts with the restored vowel `pre`, whose
    # surface is the `off` characters before i (off = 0 for a restored elided a)
    best = [dict() for _ in range(n + 1)]     # best[pos][state] = (cost, back)
    best[0][("", 0)] = (0.0, None)
    for i in range(n):
        for (pre, off), (c0, _) in list(best[i].items()):
            st = (pre, off)

            def relax(k, nxt, c, tok):
                cur = best[k].get(nxt)
                if cur is None or c < cur[0]:
                    best[k][nxt] = (c, (i, st, tok))
            for k in range(i + 1, min(n, i + L) + 1):
                stem = pre + s[i:k - 1]
                if stem and stem not in prefixes:
                    break
                w = pre + s[i:k]
                if w in cost:
                    cw = c0 + wc(w)
                    relax(k, ("", 0), cw, (k, "", "lex"))
                    if w[-1] in "eo" and k < n and s[k] not in VOWELS:
                        relax(k, ("a", 0), cw + p["elide_cost"], (k, "", "elide"))
                for fl, fs in _fused_at(s, k):
                    if k - fl < i or (k - fl == i and not pre):
                        continue
                    base = pre + s[i:k - fl]
                    for v1, v2 in FUSION[fs]:
                        if base + v1 in cost:
                            relax(k, (v2, fl), c0 + wc(base + v1) + p["fuse_cost"],
                                  (k - fl, v1, "fuse"))
                ch = s[k - 1]
                if ch in GLIDE and k < n and s[k] in VOWELS and (k - 1 > i or pre):
                    for v in GLIDE[ch]:
                        if pre + s[i:k - 1] + v in cost:
                            relax(k, ("", 0), c0 + wc(pre + s[i:k - 1] + v) + p["glide_cost"],
                                  (k - 1, v, "glide"))
            if not pre:
                for k in range(i + 1, min(n, i + p["unk_max"]) + 1):
                    relax(k, ("", 0), c0 + p["unk_base"] + p["unk_char"] * (k - i), (k, "", "unk"))
    if ("", 0) not in best[n]:
        return [(0, n, run, "unk")]
    toks, pos, state = [], n, ("", 0)
    while pos > 0:
        _, (i, pst, (core_end, suffix, kind)) = best[pos][state]
        pre, off = pst
        word = pre + run[i:core_end] + suffix          # source spelling, sandhi undone
        toks.append((i - off, pos, word, kind))
        pos, state = i, pst
    toks.reverse()
    out = []                                           # merge adjacent unknown pieces
    for a, b, w, kind in toks:
        if kind == "unk" and out and out[-1][3] == "unk" and out[-1][1] == a:
            pa, _, pw, _ = out.pop()
            out.append((pa, b, pw + w, "unk"))
        else:
            out.append((a, b, w, kind))
    return out


def boundaries(tokens):
    """Boundary positions inside a run, as (position, kind). A fused split is reported at the
    fused vowel's start position (the right-hand word's span start). kind = how the left word ends."""
    return [(tokens[j][0], tokens[j - 1][3]) for j in range(1, len(tokens))]


def segment_lines(text, lex, hard_linebreaks=False, **params):
    """Segment a text. Returns [(line_number, derived_line)], one per source line.

    Letters are joined across line breaks (soft) unless hard_linebreaks; in-line spaces and
    punctuation are hard boundaries. Each word is written on the line where it starts;
    non-letter marks (dandas, verse numbers) are kept in place. Lines with no letters are
    copied unchanged."""
    lines = as_lines(text)
    stream, owner = [], []                      # characters and their line index
    for li, (ln, t) in enumerate(lines):
        t = _APOS.sub("", t.lower().translate(NORM))
        for ch in t:
            stream.append(ch)
            owner.append(li)
        if hard_linebreaks:
            stream.append(" ")
            owner.append(li)
    s = "".join(stream)
    items = [[] for _ in lines]
    for m in re.finditer(f"[{LETTERS}]+|[^{LETTERS}\\s]+", s):
        a = m.start()
        if not _LETTER.match(m.group()):
            items[owner[a]].append(m.group())
            continue
        for ta, tb, w, kind in segment_run(m.group(), lex, **params):
            items[owner[a + ta]].append(w)
    out = []
    for li, (ln, t) in enumerate(lines):
        if items[li]:
            out.append((ln, " ".join(items[li])))
        else:
            out.append((ln, t if not re.search(f"[{LETTERS}]", t.lower().translate(NORM)) else ""))
    return out


def evaluate(text, lex, **params):
    """Score segmentation of a SPACED text with its spaces removed.

    Gold boundaries = positions inside each letter run of the de-spaced text where the spaced text
    had a space (or a hyphen / line break). Boundaries at punctuation are not scored (they are
    given to the segmenter). Returns counts, precision, recall, F1, plus the same with fused-vowel
    splits excluded (spaced e-texts usually leave vowel sandhi fused, so a correct split there is
    still counted as a false positive in the plain score)."""
    tp = fp = fn = fp_fuse = tp_fuse = 0
    kinds = collections.Counter()
    joined = "\n".join(t for _, t in as_lines(text))
    joined = _APOS.sub("", joined.lower().translate(NORM))
    # hard segments: split at punctuation (anything that is not a letter or whitespace or hyphen)
    for seg in re.split(f"[^{LETTERS}\\s-]+", joined):
        words = [w for w in re.split(r"[\s-]+", seg) if w]
        if not words:
            continue
        run = "".join(words)
        gold, pos = set(), 0
        for w in words[:-1]:
            pos += len(w)
            gold.add(pos)
        toks = segment_run(run, lex, **params)
        pred = boundaries(toks)
        for b, k in pred:
            kinds[k] += 1
            if b in gold:
                tp += 1
                if k == "fuse":
                    tp_fuse += 1
            else:
                fp += 1
                if k == "fuse":
                    fp_fuse += 1
        fn += len(gold - {b for b, _ in pred})
    P = tp / (tp + fp) if tp + fp else 0.0
    R = tp / (tp + fn) if tp + fn else 0.0
    P2 = (tp - tp_fuse) / (tp - tp_fuse + fp - fp_fuse) if (tp - tp_fuse + fp - fp_fuse) else 0.0
    f1 = 2 * P * R / (P + R) if P + R else 0.0
    return {"gold_boundaries": tp + fn, "pred_boundaries": tp + fp, "tp": tp, "fp": fp, "fn": fn,
            "precision": round(P, 4), "recall": round(R, 4), "f1": round(f1, 4),
            "fused_splits": kinds["fuse"], "precision_excluding_fused": round(P2, 4),
            "pred_kinds": dict(kinds)}
