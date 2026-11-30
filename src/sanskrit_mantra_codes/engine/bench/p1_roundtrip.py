#!/usr/bin/env python3
"""Benchmark P1: every registered method round-trips, and every exemplar is reproduced or its gap is named.

  python -m sanskrit_mantra_codes.engine.bench.p1_roundtrip [--trials 300] [--out report.json]

Round-trip: for each random plaintext x, take the top-3 encodings y; x must be in decode(y)
(support), and we report how often it is decode's top reading (rank-1) and the mean number of
readings (ambiguity). The registry list comes from data/cipher_methods.csv (never hardcoded).
"""
import argparse, json, random, traceback
from .. import methods as M
from .. import data as _data

def in_support(m, x, y, cands, p):
    if m.key == "varada_semantic":
        return m.roundtrip(x, y), 0
    if hasattr(m, "marginals"):  # substitution: recoverable iff every position's letter is in its candidate set
        marg = m.marginals(y, **p)
        ok = all(any(L == xi for L, _ in mg) for xi, mg in zip(x, marg))
        return ok, (0 if cands and m.same(cands[0][0], x) else 1)
    for i, (c, _) in enumerate(cands):
        if m.same(c, x): return True, i
    return False, None

def run(trials=300, seed=7):
    reg = list(_data.method_keys())
    rnd = random.Random(seed); rows = []
    for key in reg:
        m = M.REG.get(key)
        if m is None:
            rows.append(dict(key=key, implemented=False)); continue
        sup = r1 = tot = 0; amb = []; errs = []
        for _ in range(trials):
            try:
                x, p = m.sample(rnd)
                encs = m.encode(x, **p)[:3]
                if not encs: errs.append(f"no encoding for {x!r}"); tot += 1; continue
                for y, _ in encs:
                    cands = m.decode(y, **p); ok, rank = in_support(m, x, y, cands, p)
                    tot += 1; sup += ok; r1 += ok and rank == 0; amb.append(len(cands))
                    if not ok and len(errs) < 3: errs.append(f"x={x!r} y={y!r} top={cands[:2]!r}")
            except Exception as e:
                tot += 1
                if len(errs) < 3: errs.append(f"EXC {type(e).__name__}: {e} | {traceback.format_exc().splitlines()[-2].strip()}")
        ex = []
        for label, fn, src in m.exemplars:
            try:
                got, exp = fn(m); ex.append(dict(label=label, ok=got == exp, got=repr(got)[:120], expected=repr(exp)[:120], source=src))
            except Exception as e:
                ex.append(dict(label=label, ok=False, got=f"EXC {e}", expected="", source=src))
        rows.append(dict(key=key, implemented=True, plane=m.plane, klass=m.klass, trials=tot,
                         support=sup / tot if tot else 0, rank1=r1 / tot if tot else 0,
                         mean_readings=sum(amb) / len(amb) if amb else 0, errors=errs, exemplars=ex,
                         gap=M.GAPS.get(key, "")))
    return rows

def summary(rows):
    impl = [r for r in rows if r["implemented"]]; rt = [r for r in impl if r["support"] == 1.0]
    exs = [e for r in impl for e in r["exemplars"]]; exok = [e for e in exs if e["ok"]]
    return dict(registered=len(rows), implemented=len(impl), roundtrip=len(rt), exemplars=len(exs), exemplars_ok=len(exok),
                no_exemplar=[r["key"] for r in impl if not r["exemplars"]],
                failed_exemplars=[e["label"] for r in impl for e in r["exemplars"] if not e["ok"]])

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--trials", type=int, default=300); ap.add_argument("--out")
    a = ap.parse_args(); rows = run(a.trials)
    impl = [r for r in rows if r["implemented"]]; rt = [r for r in impl if r["support"] == 1.0]
    exs = [e for r in impl for e in r["exemplars"]]; exok = [e for e in exs if e["ok"]]
    noex = [r["key"] for r in impl if not r["exemplars"]]
    for r in rows:
        if not r["implemented"]: print(f"  MISSING {r['key']}"); continue
        flag = "ok " if r["support"] == 1.0 else "FAIL"
        exs_r = "".join("+" if e["ok"] else "x" for e in r["exemplars"]) or "-"
        print(f"  {flag} {r['key']:32s} {r['plane']:9s} support {r['support']:.3f} rank1 {r['rank1']:.3f} readings {r['mean_readings']:6.1f} exemplars {exs_r}")
        for e in r["errors"]: print("       ", e[:200])
        for e in r["exemplars"]:
            if not e["ok"]: print(f"        exemplar FAIL: {e['label'][:70]} got {e['got']} expected {e['expected']}")
    print(f"\nregistered {len(rows)}; implemented {len(impl)}; round-trip 100% {len(rt)}/{len(rows)}; exemplars {len(exok)}/{len(exs)}; methods without an exemplar {len(noex)}: {noex}")
    if a.out: json.dump(dict(rows=rows), open(a.out, "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
