"""Co-occurrence helpers for the D2 attestation-and-association scanners.

`pair_sites` finds A-terms with a B-term within w characters. `pair_test` gives the real
count and a circular-shift null (sites.shift_null). `concordance_test` checks whether the
labels of paired sites follow a stated rule more often than when the B labels are permuted
among the same sites (sites.label_null).
"""
from ..scanners import sites


def pair_sites(flat, a_rx, b_rx, w, a_ws=None, b_ws=False):
    A = sites.find(flat, a_rx, a_ws)
    B = sites.find(flat, b_rx, b_ws)
    bpos = [p for p, _ in B]
    out = []
    for p, m in A:
        j = sites.near(p, bpos, w)
        if j is not None:
            out.append((p, m, B[j]))
    return out, A, B


def pair_test(flat, a_rx, b_rx, w, reps, rng, a_ws=None, b_ws=False):
    A = [p for p, _ in sites.find(flat, a_rx, a_ws)]
    B = [p for p, _ in sites.find(flat, b_rx, b_ws)]
    return sites.cooc_count(A, B, w), sites.shift_null(A, B, w, len(flat), reps, rng)


def concordance_test(pairs, rule, reps, rng):
    """pairs: list of (label_a, label_b). rule: set of allowed (label_a, label_b).
    Returns (real concordant count, null list)."""
    la = [a for a, _ in pairs]
    lb = [b for _, b in pairs]

    def stat(xa, xb):
        return sum(1 for a, b in zip(xa, xb) if (a, b) in rule)
    return stat(la, lb), sites.label_null(la, lb, stat, reps, rng)


def label_of(text, classes):
    """First class whose regex matches `text` (classes: dict name -> compiled regex)."""
    for k, rx in classes.items():
        if rx.search(text):
            return k
    return None


def site_dict(flat, pos, method, kind, **kw):
    return dict(method=method, kind=kind, pos=pos, line_start=flat.line(pos), line_end=flat.line(pos),
                context=flat.snippet(pos, pad=60), **kw)
