#!/usr/bin/env python3
"""Benchmark P5 (code-word cover verse): composed cover verses must (1) scan as ślokas (rule validated in P4 on the Viṣṇu Purāṇa),
(2) decode exactly with the key (the tradition table), and (3) be recovered BLIND by the pooled decoder
(every tradition table, the key not given): reported per letter and per verse."""
import os, random, sys, time
from .. import generator as Gen, grammar as G, decoder as D, keys as K, phon as P
def blind(lines):
    """no key: vocabulary = every tradition's code-words (pooled) + particles; undo sandhi; plurality letter per code-word."""
    vocab = {}
    for f, d in D.index().items(): vocab[f] = d
    for f in Gen.FILLERS: vocab[f] = None
    out = []
    for tok in " ".join(lines).replace(" '", " a").replace("'", "").split():
        import itertools
        segs = list(itertools.islice(Gen.split_known(tok, vocab), 60))
        if not segs: continue
        seg = min(segs, key=lambda sg: (len(sg), -min(len(w) for w in sg)))   # fewest, longest pieces
        for w in seg:
            d = vocab[w]
            if d: out.append(max((L for L in d if L in P.MATRKA51), key=lambda L: d[L], default="?"))
    return out
def blind_old(lines):
    out = []; idx = D.index()
    for w in " ".join(lines).split():
        if w in Gen.FILLERS: continue
        segs = D.segment(w, idx, mincov=0.8)
        if segs:
            d = segs[0][1]; out.append(max((L for L in d if L in P.MATRKA51), key=lambda L: d[L], default="?"))
    return out
def main(n=20):
    rnd = random.Random(9); tab = K.tradition_table(82)
    letters = [l for l in tab if l in P.MATRKA51]
    rows = []; t0 = time.time()
    for k in range(n):
        pay = [rnd.choice(letters) for _ in range(rnd.randint(3, 6))]
        res = Gen.compose(pay, tid=82, seed=k, max_nodes=60000)
        if not res: rows.append((pay, None, False, False, 0.0)); continue
        v, words = res
        m = G.meter(" / ".join(v))[0] == "anuṣṭubh"
        keyed = Gen.keyed_decode_unsandhi(v) == pay
        b = blind(v); acc = sum(x == y for x, y in zip(b, pay)) / len(pay) if len(b) == len(pay) else 0.0
        rows.append((pay, v, m, keyed, acc))
    made = [r for r in rows if r[1]]
    print(f"payloads {n}; composed {len(made)}; scan as śloka {sum(r[2] for r in made)}; keyed decode exact {sum(r[3] for r in made)}; blind per-letter accuracy {sum(r[4] for r in made)/max(len(made),1):.2f}; blind exact {sum(r[4]==1.0 for r in made)}; {time.time()-t0:.0f}s")
    for r in made[:5]: print("  ", r[0], "->", " / ".join(r[1]))
    return dict(payloads=n, composed=len(made), scan=sum(r[2] for r in made), keyed_exact=sum(r[3] for r in made),
                blind_per_letter=sum(r[4] for r in made) / max(len(made), 1), blind_exact=sum(r[4] == 1.0 for r in made))

if __name__ == "__main__":
    main()
