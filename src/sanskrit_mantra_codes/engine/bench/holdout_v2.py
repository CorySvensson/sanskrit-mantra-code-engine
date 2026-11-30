#!/usr/bin/env python3
"""Benchmark: the letter channel on the frozen holdout v2 (Prāṇatoṣiṇī Sargakāṇḍa letter-name blocks, 31 items).
Own-text tables excluded (traditions whose text is the Prāṇatoṣiṇī Sargakāṇḍa, text 724, and that book's inline
keys). Null: the same blocks with their names shuffled across blocks (same lengths), 5 draws.

  python -m sanskrit_mantra_codes.engine.bench.holdout_v2
"""
import random, sys
from .. import decoder as D, keys as K, gold as Gd
from .. import data as _data

def evaluate(inline=False):
    H = Gd.holdout("v2")["items"]
    D.INLINE = bool(inline); D.index.cache_clear()
    books, textof = K.inline_codebooks()
    ex = frozenset([r[0] for r in _data.traditions() if r[5] == 724] + [k for k, t in textof.items() if t == 724])
    def score(items):
        r1 = r5 = 0
        for it in items:
            out = [L for L, _ in D.decode_letter(it["input"], exclude=ex)]
            r1 += bool(out) and out[0] in it["accept"]; r5 += any(L in it["accept"] for L in out[:5])
        return r1 / len(items), r5 / len(items)
    real = score(H)
    toks = [t for it in H for t in it["input"].split()]; rnd = random.Random(5); nulls = []
    for _ in range(5):
        rnd.shuffle(toks); k = 0; sh = []
        for it in H:
            n = len(it["input"].split()); sh.append(dict(it, input=" ".join(toks[k:k + n]))); k += n
        nulls.append(score(sh))
    return dict(n=len(H), top1=real[0], top5=real[1], null_top1=sum(x[0] for x in nulls) / 5, null_top5=sum(x[1] for x in nulls) / 5)

def main(label="current"):
    r = evaluate(inline="--inline" in sys.argv)
    print(f"{label}: holdout n={r['n']} top1 {r['top1']:.3f} top5 {r['top5']:.3f} | shuffled-null top1 {r['null_top1']:.3f} top5 {r['null_top5']:.3f}")

if __name__ == "__main__":
    main()
