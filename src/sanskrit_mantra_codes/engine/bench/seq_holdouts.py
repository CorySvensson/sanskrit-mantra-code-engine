#!/usr/bin/env python3
"""Benchmark: the seed-sequence decoder on the frozen holdouts built from editors' printed decodes.

  holdout v3  Merutantra (Muktabodha M00195) editor's brackets, 149 items, split as items were viewed:
              dev (MT0-44, viewed while building), test (MT45-148, scored once), inspect2 (MT45-96, opened for a
              second tuning round), final (MT97-148, never inspected). Merutantra's own e-text is excluded from
              every learned table.
  holdout v5  Phetkāriṇītantra (Muktabodha M00190) editor's parentheses, 23 items: a second book, never inspected.
              M00190 excluded from the learned tables.
Metric: per item the CODED seeds (answer seeds not written literally in the input, as a multiset); recall = coded
seeds the decoder outputs / coded seeds; precision = outputs that are coded seeds / outputs (seeds written in the
input are not counted as outputs); micro-averaged.

  python -m sanskrit_mantra_codes.engine.bench.seq_holdouts
"""
from .. import seqdecode as S, gold as Gd

MERUTANTRA = frozenset({"M00195"})
PHETKARINI = frozenset({"M00190"})

def evaluate():
    out = {}
    for name in ("dev", "test", "inspect2", "final"):
        r = S.score(S.split(name), S.decode_seeds, MERUTANTRA)
        out[f"v3_{name}"] = dict(recall=r[0], precision=r[1], coded=r[2], outputs=r[3])
    r = S.score(Gd.holdout("v5")["items"], S.decode_seeds, PHETKARINI)
    out["v5"] = dict(recall=r[0], precision=r[1], coded=r[2], outputs=r[3])
    return out

def main():
    for k, r in evaluate().items():
        print(f"{k:12s} recall {r['recall']:.3f} precision {r['precision']:.3f} coded seeds {r['coded']} outputs {r['outputs']}")

if __name__ == "__main__":
    main()
