#!/usr/bin/env python3
"""Benchmark P5 carrier 4 (kaṭapayādi number in the opening akṣaras of a śloka, read from the printed verse).
Also measured: sandhi damage. For each composed verse, the digits read from the UNJOINED words are compared with the
digits read from the printed (joined) text; a position that differs is one sandhi would have corrupted had the
composer not checked after joining.
Run: python -m sanskrit_mantra_codes.engine.bench.p5_katapayadi"""
import os, random, sys, time
from .. import acrostic as A, grammar as G

def main(n=30):
    rnd = random.Random(13); rows = []; t0 = time.time(); dmg = tot = 0
    for k in range(n):
        num = "".join(rnd.choice("0123456789") for _ in range(rnd.randint(3, 10)))
        r = None
        for s in range(3):
            r = A.compose_katapayadi(num, seed=k * 10 + s, max_nodes=20000)
            if r: break
        if not r: rows.append((num, None)); continue
        v, w = r
        printed = A.read_katapayadi(v, len(num))
        unjoined = "".join(map(str, A.kata_digits(w[0], len(num))))
        dmg += sum(a != b for a, b in zip(printed, unjoined)) + abs(len(printed) - len(unjoined)); tot += len(num)
        rows.append((num, v, G.meter(" / ".join(v))[0] == "anuṣṭubh", printed == num, unjoined == num))
    made = [r for r in rows if r[1]]
    res = (f"numbers {n} (3-10 digits); composed {len(made)}; scan {sum(r[2] for r in made)}; read exact from print {sum(r[3] for r in made)}; "
           f"would read exact from the unjoined words {sum(r[4] for r in made)}; digit positions changed by sandhi {dmg}/{tot} = {dmg/max(tot,1):.3f}; {time.time()-t0:.0f}s")
    print(res)
    for r in made[:4]: print("  ", r[0], "->", " / ".join(r[1]))
    return dict(numbers=n, composed=len(made), scan=sum(r[2] for r in made), exact_print=sum(r[3] for r in made),
                exact_unjoined=sum(r[4] for r in made), damage=dmg, digits=tot)

if __name__ == "__main__":
    main()
