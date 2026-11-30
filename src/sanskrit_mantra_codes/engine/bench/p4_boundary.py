#!/usr/bin/env python3
"""Benchmark P4 (sandhi, junction level). Scoring lives in sandhi_junctions.py. Reports, over junctions that are annotated and not DCS form differences: share the engine reproduces,
share plain no-sandhi joining reproduces (null), and the same over CHANGED junctions (print differs from no-sandhi).
Run: python -m sanskrit_mantra_codes.engine.bench.p4_boundary [N] [--books=A,B] [--fails]"""
import sys, collections
from .sandhi_junctions import iter_sentences, junctions
BOOKS = ("Mahābhārata", "Rāmāyaṇa")
def main(n=2000, books=None, show=False):
    st = collections.defaultdict(lambda: [0, 0, 0, 0, 0]); cls = collections.Counter(); fails = collections.defaultdict(collections.Counter); ex = {}
    ns = 0
    for s in iter_sentences(books or BOOKS, n):
        ns += 1
        for r in junctions(s["toks"], s["text"]):
            if r["cls"] in ("U", "D", "P", "C", "O"): cls[r["cls"]] += 1; continue
            v = st[r["kind"]]; v[0] += 1; v[1] += r["ok"]; v[2] += r["okn"]; v[3] += not r["okn"]; v[4] += r["ok"] and not r["okn"]
            if not r["ok"]:
                cls[r["cls"]] += 1
                key = (r["left"][-1:], r["right"][:1], r["cls"]); fails[r["kind"]][key] += 1
                ex.setdefault((r["kind"], key), (r["left"], r["right"], r["pl"], r["pr"], r["out"]))
    T = [sum(v[i] for v in st.values()) for i in range(5)]
    print(f"sentences {ns}  junctions scored {T[0]}  set aside: unannotated {cls['U']}, DCS form differences {cls['D']}, pāda-break {cls['P']}, colophon {cls['C']}")
    print(f"ALL junctions:     engine {T[1]/T[0]:.3f}   no-sandhi null {T[2]/T[0]:.3f}")
    print(f"CHANGED junctions: engine {T[4]/max(1,T[3]):.3f}   (n={T[3]})")
    for k in sorted(st):
        v = st[k]; print(f"  {k:16s} n={v[0]:6d}  all {v[1]/v[0]:.3f}  null {v[2]/v[0]:.3f}  changed n={v[3]:5d} engine {v[4]/max(1,v[3]):.3f}")
    print("misses by class: " + ", ".join(f"{c} {cls[c]}" for c in "MHX"))
    if show:
        for k, C in fails.items():
            print(f"== failures {k} ({sum(C.values())})")
            for key, v in C.most_common(8): print("  ", v, key, ex[(k, key)])
    return T, cls
if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x.isdigit()]
    b = [x.split("=", 1)[1] for x in sys.argv if x.startswith("--books=")]
    main(int(a[0]) if a else 2000, b[0].split(",") if b else None, "--fails" in sys.argv)
