#!/usr/bin/env python3
"""Benchmark P4 (metre): the śloka rule + vidyut syllable weights must recognise known anuṣṭubh verses.
Corpus: the first 600 verses of the Viṣṇu Purāṇa (GRETIL critical text; data/nulls/visnupurana_600.csv); every verse
of exactly 2 lines x 16 syllables (the śloka shape) is tested. Null: the same verses with their syllable weights
shuffled within the verse. Gate: >= 95% of real ślokas recognised; null recognition far below. Needs vidyut.

  python -m sanskrit_mantra_codes.engine.bench.p4_meter
"""
import random
from .. import grammar as G
from .. import data as _data

def verses():
    """[(line_a, line_b, reference)] of the frozen 600 Viṣṇu Purāṇa verses."""
    return list(_data.visnupurana_verses())

def evaluate():
    V = verses()
    rnd = random.Random(4); shape = ok = nul = 0; kinds = {}; fails = []
    for a, b, ref in V:
        W = [[w for _, w in ln] for ln in G.weights(a + "\n" + b)]
        if len(W) != 2 or any(len(x) != 16 for x in W): continue
        shape += 1
        res = [G.is_sloka_pada_pair(x[:8], x[8:]) for x in W]
        if all(res):
            ok += 1
            for r in res: kinds[r] = kinds.get(r, 0) + 1
        elif len(fails) < 8: fails.append((ref, a, b, ["".join(x) for x in W]))
        flat = [w for x in W for w in x]; rnd.shuffle(flat)
        nul += all(G.is_sloka_pada_pair(flat[i:i + 8], flat[i + 8:i + 16]) for i in (0, 16))
    return dict(verses=len(V), shaped=shape, recognised=ok, rate=ok / shape, null=nul / shape, forms=kinds, fails=fails)

def main():
    r = evaluate()
    print(f"verses parsed {r['verses']}; śloka-shaped (2 x 16 syllables) {r['shaped']}; recognised {r['recognised']} = {r['rate']:.3f}; shuffled-weight null {r['null']:.3f}")
    print("odd-pāda forms:", r["forms"])
    for f in r["fails"]: print("  FAIL", f)

if __name__ == "__main__":
    main()
