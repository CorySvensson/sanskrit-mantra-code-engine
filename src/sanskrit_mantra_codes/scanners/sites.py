"""Character-level site detection with position-shift and label nulls.

Shared by the scanners of the methods that had no corpus scanner before this release. Design rules,
taken from an audit of earlier scanners:
  * Work on characters, not words, so unspaced (scriptio continua) e-texts are not invisible.
    A text is "spaced" when less than half of its letters sit in tokens of 20+ characters
    (a length rule, robust to short page and verse markers such as "pṛ0 11a)" or "/ap_1.1/").
    In spaced texts a term must start a token; in unspaced texts it may start anywhere.
  * No fixed target lists beyond the terms the method's defining verse names, no unit caps.
  * Every count comes with a null appropriate to the claim:
      shift_null   circular shift of one class of positions against another. Keeps each class's
                   frequency and internal spacing, breaks their co-location. Null for
                   "term A occurs near term B more often than chance".
      label_null   positions fixed, labels permuted among sites. Null for "the specific
                   pairing (A_i with B_i) follows the rule more often than chance".
      term_shift   each term's positions shifted independently. Null for "distinct terms cluster".
  * A site is a candidate location, never a decoded message.

Devanagari and other non-Latin lines are blank to this module (they hold no IAST letters).
"""
import bisect
import collections
import math
import random
import re

from ..iast import NORM, as_lines

LETTERS = "a-zāīūṛṝḷḹṅñṭḍṇśṣḻṃḥ"
NONLET = re.compile(f"[^{LETTERS}]+")
LONG_TOKEN = 20


class Flat:
    """A text flattened to one lower-case IAST string with a line map.

    Non-letters become single spaces. `spaced` says whether word boundaries are usable."""

    def __init__(self, text):
        parts, self.starts, self.lns = [], [], []
        pos = 0
        for ln, t in as_lines(text):
            s = NONLET.sub(" ", t.lower().translate(NORM)).strip()
            if not s:
                continue
            self.starts.append(pos)
            self.lns.append(ln)
            parts.append(s)
            pos += len(s) + 1
        self.s = " ".join(parts)
        toks = self.s.split()
        tot = sum(map(len, toks))
        self.mean_tok = (tot / len(toks)) if toks else 0.0
        self.long_share = (sum(len(t) for t in toks if len(t) >= LONG_TOKEN) / tot) if tot else 0.0
        self.spaced = self.long_share < 0.5

    def __len__(self):
        return len(self.s)

    def line(self, pos):
        i = bisect.bisect_right(self.starts, pos) - 1
        return self.lns[max(i, 0)] if self.lns else 0

    def snippet(self, a, b=None, pad=50):
        b = a if b is None else b
        return self.s[max(0, a - pad):b + pad]


def find(flat, rx, word_start=None):
    """Matches of compiled regex `rx` -> list of (pos, match). In spaced texts (or when
    word_start is True) a match must begin a token."""
    ws = flat.spaced if word_start is None else word_start
    out = []
    for m in rx.finditer(flat.s):
        p = m.start()
        if ws and p > 0 and flat.s[p - 1] != " ":
            continue
        out.append((p, m))
    return out


def near(a_pos, b_sorted, w):
    """Index of the B position nearest to a_pos within w characters, or None."""
    i = bisect.bisect_left(b_sorted, a_pos - w)
    best, bd = None, w + 1
    while i < len(b_sorted) and b_sorted[i] <= a_pos + w:
        d = abs(b_sorted[i] - a_pos)
        if d < bd:
            best, bd = i, d
        i += 1
    return best


def cooc_count(A, B, w):
    """Number of A positions with at least one B position within w characters."""
    B = sorted(B)
    return sum(1 for a in A if near(a, B, w) is not None)


def shift_null(A, B, w, n, reps, rng):
    """Circular-shift null for cooc_count: B shifted by a random offset modulo n."""
    if not A or not B or n <= 0:
        return [0] * reps
    out = []
    for _ in range(reps):
        off = rng.randrange(n)
        out.append(cooc_count(A, [(b + off) % n for b in B], w))
    return out


def label_null(labels_a, labels_b, stat, reps, rng):
    """Permute labels_b across sites; return the statistic per replicate.
    stat(labels_a, labels_b) -> number."""
    lb = list(labels_b)
    out = []
    for _ in range(reps):
        rng.shuffle(lb)
        out.append(stat(labels_a, lb))
    return out


def chains(hits, gap):
    """hits: sorted list of (pos, term, ...). Maximal runs with consecutive gaps <= gap."""
    out, cur = [], []
    for h in hits:
        if cur and h[0] - cur[-1][0] > gap:
            out.append(cur)
            cur = []
        cur.append(h)
    if cur:
        out.append(cur)
    return out


def clusters(hits, gap, k):
    """Runs of hits (sorted by position) holding at least k distinct terms."""
    return [c for c in chains(sorted(hits), gap) if len({h[1] for h in c}) >= k]


def term_shift_null(hits, n, gap, k, reps, rng):
    """Each term's positions shifted independently (circularly); count clusters per replicate."""
    by = collections.defaultdict(list)
    for h in hits:
        by[h[1]].append(h[0])
    out = []
    for _ in range(reps):
        sh = []
        for t, ps in by.items():
            off = rng.randrange(n) if n else 0
            sh += [((p + off) % n, t) for p in ps]
        out.append(len(clusters(sh, gap, k)))
    return out


def summarise(real, null):
    """real count vs null replicates -> dict with mean, sd, z, p95 and empirical p."""
    null = list(null)
    if not null:
        return {"real": real, "null_mean": None}
    mu = sum(null) / len(null)
    sd = math.sqrt(sum((x - mu) ** 2 for x in null) / max(1, len(null) - 1))
    ge = sum(1 for x in null if x >= real)
    srt = sorted(null)
    return {"real": real, "null_mean": round(mu, 3), "null_sd": round(sd, 3),
            "null_p95": srt[min(len(srt) - 1, int(0.95 * len(srt)))],
            "z": round((real - mu) / sd, 2) if sd > 0 else None,
            "p_emp": round((ge + 1) / (len(null) + 1), 4), "reps": len(null)}


def text_rng(seed, name):
    return random.Random(f"{seed}:{name}")
