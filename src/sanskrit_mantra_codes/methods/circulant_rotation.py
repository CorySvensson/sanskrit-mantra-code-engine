"""Circulant rotation (registry key: circulant_rotation).

Definition: a mantra of n syllables written in several of its n cyclic rotations, which
read in order fill a circulant Latin square. Tirumantiram 920-924 (Tantra 4; Project
Madurai e-text): śivāyanama, maśivāyana, namaśivāya, yanamaśivā, vāyanamaśi.

Ported unchanged from an earlier scanner (scan_stream and its
parameters). Rules: n = 4..8; each n-gram is keyed by its least rotation; periodic n-grams
are skipped; an occurrence counts only if BOUNDED (so a japa refrain of one rotation does
not count); a hit needs MIN_ROT distinct rotations within WINDOW lines.
`encode` writes rotations; `decode` returns the canonical (least) rotation.
"""
import collections

from ..iast import as_lines, iast_units, stream_of

KEY = "circulant_rotation"
NAME = "Circulant rotation (cyclic-shift Latin-square layout of a mantra)"
HAS_SCANNER = True

NMIN, NMAX, MIN_ROT, WINDOW = 4, 8, 3, 12


def scan_stream(U, L):
    hits = []
    N = len(U)
    for n in range(NMIN, NMAX + 1):
        occ = collections.defaultdict(list)   # canon -> [(line, offset, pos)]
        for i in range(0, N - n + 1):
            g = tuple(U[i:i + n])
            if i > 0 and U[i - 1] == g[-1]:
                continue
            if i + n < N and U[i + n] == g[0]:
                continue
            rots = [g[k:] + g[:k] for k in range(n)]
            if len(set(rots)) < n:
                continue
            c = min(rots)
            off = (n - rots.index(c)) % n       # g == c rotated left by off
            occ[c].append((L[i], off, i))
        for c, lst in occ.items():
            if len({o for _, o, _ in lst}) < MIN_ROT:
                continue
            lst.sort()
            # sliding window of WINDOW lines; qualifying windows (>= MIN_ROT distinct rotations) are merged
            j, merged = 0, []
            for k in range(len(lst)):
                while lst[k][0] - lst[j][0] > WINDOW:
                    j += 1
                win = lst[j:k + 1]
                offs = {o for _, o, _ in win}
                if len(offs) < MIN_ROT:
                    continue
                if merged and win[0][0] <= merged[-1]["line_end"]:
                    m = merged[-1]
                    m["rot"] |= offs; m["line_end"] = win[-1][0]; m["pos"] |= {p for _, _, p in win}
                else:
                    merged.append({"rot": set(offs), "line_start": win[0][0], "line_end": win[-1][0],
                                   "pos": {p for _, _, p in win}})
            for m in merged:
                hits.append({"n": n, "canon": "·".join(c), "rotations": sorted(m["rot"]),
                             "line_start": m["line_start"], "line_end": m["line_end"],
                             "occurrences": len(m["pos"])})
    return hits


def encode(mantra, rotations=None):
    """Return the mantra's cyclic rotations as strings (all n by default, or the given offsets)."""
    u = iast_units(mantra)
    n = len(u)
    offs = range(n) if rotations is None else rotations
    return ["".join(u[k:] + u[:k]) for k in offs]


def decode(rotation):
    """Canonical form (least rotation, as syllables) of one rotation."""
    u = tuple(iast_units(rotation))
    return min(u[k:] + u[:k] for k in range(len(u)))


def scan(text):
    U, L = stream_of(as_lines(text))
    return [dict(h, method=KEY) for h in scan_stream(U, L)]
