#!/usr/bin/env python3
"""Benchmark P5 carrier 5 (verse-scale interleave / vidarbha): payload syllables at akṣara positions start + i*step of the
printed śloka; key = (start, step), drawn at random per trial. 30 payloads of 4-5 syllables from word-opening onsets.
Run: python -m sanskrit_mantra_codes.engine.bench.p5_interleave"""
import collections, os, random, sys, time
from .. import acrostic as A, grammar as G

def main(n=30):
    t0 = time.time(); V = A.vocab()
    starts = collections.Counter(A.first_aksara(w) for w in V); pool = [s for s, c in starts.items() if c >= 3]
    rnd = random.Random(14); rows = []
    for k in range(n):
        L = rnd.randint(4, 5); step = rnd.randint(3, 7); start = rnd.randint(0, 31 - step * (L - 1)) if 31 - step * (L - 1) >= 0 else 0
        pay = [rnd.choice(pool) for _ in range(L)]
        r = None
        for s in range(2):
            r = A.compose_interleave(pay, start=start, step=step, seed=k * 10 + s, max_nodes=3000)
            if r: break
        print(k, pay, (start, step), bool(r), f"{time.time()-t0:.0f}s", flush=True)
        if not r: rows.append((pay, None)); continue
        v, _ = r
        rows.append((pay, v, G.meter(" / ".join(v))[0] == "anuṣṭubh", A.read_interleave(v, start, step, L) == pay, (start, step)))
    made = [r for r in rows if r[1]]
    res = f"payloads {n} (4-5 syllables, random key start/step 3-7); composed {len(made)}; scan {sum(r[2] for r in made)}; keyed read exact {sum(r[3] for r in made)}; {time.time()-t0:.0f}s"
    print(res)
    for r in made[:4]: print("  ", r[0], r[4], "->", " / ".join(r[1]))
    return dict(payloads=n, composed=len(made), scan=sum(r[2] for r in made), keyed_exact=sum(r[3] for r in made))

if __name__ == "__main__":
    main()
