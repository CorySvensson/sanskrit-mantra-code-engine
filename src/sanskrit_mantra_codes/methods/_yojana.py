"""Shared detectors for the yojanā string combinators (grathana, vidarbha, rodhana).

Ported unchanged from an earlier scanner: `interleave` (M1/M2) and
`rodhana` (M3). Both work on the syllable stream from `iast.stream_of` (visarga dropped).
R_INTER is the minimum number of periods for an interleave hit.
"""
import collections

R_INTER = 5

def interleave(U, L):
    hits, N, i = [], len(U), 0
    while i < N - 2 * R_INTER:
        b = U[i]
        k = 0                                   # grathana: B x B x ...
        while i + 2 * k + 1 < N and U[i + 2 * k] == b and U[i + 2 * k + 1] != b:
            k += 1
        if k >= R_INTER:
            var = [U[i + 2 * j + 1] for j in range(k)]
            if len(set(var)) >= 3:
                hits.append({"m": "grathana", "fixed": b, "periods": k, "name_stream": "".join(var),
                             "line_start": L[i], "line_end": L[i + 2 * k - 1]})
                i += 2 * k; continue
        if i + 1 < N:
            a, c = U[i], U[i + 1]               # vidarbha: A C x A C x ...
            k = 0
            while i + 3 * k + 2 < N and U[i + 3 * k] == a and U[i + 3 * k + 1] == c:
                k += 1
            if k >= R_INTER:
                var = [U[i + 3 * j + 2] for j in range(k)]
                same = sum(v in (a, c) for v in var)
                if len(set(var)) >= 3 and same * 3 <= k:
                    hits.append({"m": "vidarbha", "fixed": a + " " + c, "periods": k, "name_stream": "".join(var),
                                 "line_start": L[i], "line_end": L[min(i + 3 * k, N - 1)]})
                    i += 3 * k; continue
        i += 1
    return hits



def rodhana(U, L):
    hits, N = [], len(U)
    pos = collections.defaultdict(list)
    for i, u in enumerate(U):
        if u.endswith("ṃ"):
            pos[u].append(i)
    for s, P in pos.items():
        S = set(P)
        for x in range(len(P) - 2):
            a = P[x]
            for y in range(x + 1, len(P) - 1):
                b = P[y]; d1 = b - a
                if d1 > 9:
                    break
                if d1 < 3:
                    continue
                for c in (b + d1 - 1, b + d1, b + d1 + 1):
                    if c not in S or c - b < 3:
                        continue
                    if any(p in S for p in range(a + 1, b)) or any(p in S for p in range(b + 1, c)):
                        continue
                    if (a - d1) in S or (c + d1) in S or (a - d1 + 1) in S or (c + d1 - 1) in S:
                        continue                # part of a longer periodic run (litany / grathana)
                    g1, g2 = U[a + 1:b], U[b + 1:c]
                    if g1 == g2:
                        continue
                    hits.append({"m": "rodhana", "fixed": s, "seg1": "".join(g1), "seg2": "".join(g2),
                                 "line_start": L[a], "line_end": L[c]})
    return hits

