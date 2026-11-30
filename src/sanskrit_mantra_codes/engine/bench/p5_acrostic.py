#!/usr/bin/env python3
"""Benchmark P5 carrier 3 (acrostic). (1) Which payload syllables can open a pāda at all (some cannot: no Sanskrit word
begins with ṇ, ṅ, ñ, ḷ, ṝ ...); (2) for 30 random 4-syllable payloads drawn from the openable onsets, how many compose,
scan, and read back exactly from the printed (sandhi-joined) verse.
Run: python -m sanskrit_mantra_codes.engine.bench.p5_acrostic"""
import collections, os, random, sys, time
from .. import acrostic as A, grammar as G, phon as P

def main(n=30):
    t0 = time.time(); V = A.vocab()
    starts = collections.Counter(A.first_aksara(w) for w in V)
    letters = [x for x in P.MATRKA50 if x not in ("aṃ", "aḥ")]
    unopen = [x for x in letters if starts.get(A.nucleus(x), 0) == 0]
    rnd = random.Random(12); pool = [s for s, c in starts.items() if c >= 3]
    rows = []
    for k in range(n):
        pay = [rnd.choice(pool) for _ in range(4)]
        r = None
        for s in range(3):
            r = A.compose_acrostic(pay, seed=k * 10 + s, max_nodes=20000)
            if r: break
        if not r: rows.append((pay, None)); continue
        v, _ = r
        rows.append((pay, v, G.meter(" / ".join(v))[0] == "anuṣṭubh", A.read_acrostic(v) == pay))
    made = [r for r in rows if r[1]]
    res = (f"mātṛkā letters found opening a word in the vocabulary: {len(letters) - len(unopen)}/{len(letters)} (absent as openers: {' '.join(unopen)}); "
           f"payloads {n}; composed {len(made)}; scan {sum(r[2] for r in made)}; read back exact {sum(r[3] for r in made)}; {time.time()-t0:.0f}s")
    print(res)
    for r in made[:4]: print("  ", r[0], "->", " / ".join(r[1]))
    return dict(openers=len(letters) - len(unopen), letters=len(letters), payloads=n, composed=len(made),
                scan=sum(r[2] for r in made), read_back=sum(r[3] for r in made))

if __name__ == "__main__":
    main()
