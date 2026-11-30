#!/usr/bin/env python3
"""Benchmark P5 carrier 2 (bhūtasaṃkhyā number in a śloka).
Pre-stated checks: (1) composed verses scan as ślokas; (2) the reader who knows the convention (X-mite + cue noun)
reads the exact number; (3) a reader who scans for number-word runs WITHOUT the convention: does the true number
stand out, or do ordinary verses throw up as many 'numbers'? Null for (3) and for the keyed reader: 600 real
Viṣṇu Purāṇa verses (GRETIL critical text), which carry no hidden number by construction of the test.
Run: python -m sanskrit_mantra_codes.engine.bench.p5_number"""
import os, random, sys, time
from .. import numcarrier as N, grammar as G
from .p4_meter import verses

def main(n=30):
    rnd = random.Random(11); rows = []; t0 = time.time()
    for k in range(n):
        num = rnd.randint(10, 9999)
        res = None
        for s in range(2):
            res = N.compose_number(num, seed=k * 10 + s, max_nodes=30000)
            if res: break
        print(k, num, bool(res), f"{time.time()-t0:.0f}s", flush=True)
        if not res: rows.append((num, None)); continue
        v, _ = res
        m = G.meter(" / ".join(v))[0] == "anuṣṭubh"
        kr = N.keyed_read(v)
        sc = N.scan_numbers(v)
        rows.append((num, v, m, kr == str(num), any(x == str(num) for _, x in sc), sum(1 for _, x in sc if x != str(num))))
    made = [r for r in rows if r[1]]
    nm = len(made)
    print(f"numbers {n}; composed {nm}; scan {sum(r[2] for r in made)}; keyed exact {sum(r[3] for r in made)}; "
          f"unkeyed scan finds it {sum(r[4] for r in made)}; spurious runs per cover verse {sum(r[5] for r in made)/max(nm,1):.2f}")
    for r in made[:4]: print("  ", r[0], "->", " / ".join(r[1]))
    V = verses()
    print("null scan ...", flush=True)
    nul_scan = [N.scan_numbers([a, b]) for a, b, _ in V]
    nul_key = [N.keyed_read([a, b]) for a, b, _ in V]
    vs = sum(1 for x in nul_scan if x) / len(V); vk = sum(1 for x in nul_key if x) / len(V)
    ex = [(V[i][2], x) for i, x in enumerate(nul_scan) if x][:6]
    print(f"null (Viṣṇu Purāṇa, {len(V)} verses): verses with a number-word run {vs:.3f}; keyed reader fires {vk:.3f}")
    for e in ex: print("   null hit", e)
    print(f"{time.time()-t0:.0f}s")
    return dict(numbers=n, composed=nm, scan=sum(r[2] for r in made), keyed_exact=sum(r[3] for r in made),
                unkeyed_found=sum(r[4] for r in made), spurious_per_verse=sum(r[5] for r in made) / max(nm, 1), null_scan=vs, null_keyed=vk)

if __name__ == "__main__":
    main()
