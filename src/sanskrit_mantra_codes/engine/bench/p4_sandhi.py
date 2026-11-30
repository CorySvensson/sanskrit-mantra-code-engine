#!/usr/bin/env python3
"""Benchmark P4 (sandhi, exact sentences): re-join DCS's un-sandhied word forms with the engine's sandhi
(engine/sandhi.py) and compare with the printed sentence (spaces ignored). Corpus: the first N Mahābhārata +
Rāmāyaṇa sentences with >= 4 words. Null: plain concatenation (no sandhi). Needs vidyut and a DCS checkout
(SMC_DCS or tools/fetch_dcs.py).

  python -m sanskrit_mantra_codes.engine.bench.p4_sandhi [N]
"""
import sys
from .. import grammar as G
from ..sandhi import join2, norm
from ..corpora import sentences

def evaluate(n=1000):
    S = sentences(n); exact = exact0 = 0
    for txt, words in S:
        w = [G.slp1(x) for x in words]
        j = w[0]
        for x in w[1:]: j = join2(j, x)
        exact += norm(G.iast(j)) == norm(txt); exact0 += norm(" ".join(words)) == norm(txt)
    return dict(sentences=len(S), exact=exact / len(S), null=exact0 / len(S))

def main():
    a = [x for x in sys.argv[1:] if x.isdigit()]
    r = evaluate(int(a[0]) if a else 1000)
    print(f"sentences {r['sentences']}; exact re-join with the engine's sandhi {r['exact']:.3f}; plain concatenation (null) {r['null']:.3f}")

if __name__ == "__main__":
    main()
