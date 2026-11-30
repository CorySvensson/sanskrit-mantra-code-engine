#!/usr/bin/env python3
"""Benchmark P3: the blind decoder on the frozen gold set (data/gold/engine_gold_v1.json) against the gate fixed
before any tuning: set A top-5 >= 0.70 and top-1 >= 0.50 (non-leaky items, own source book's tables excluded);
set B support >= 0.75; every set C item recovered with the method unnamed; false-positive rate <= 0.05.

  python -m sanskrit_mantra_codes.engine.bench.p3_decoder [--no-errata] [--no-names] [--formula] [--out f.json]

Nulls: (1) prose units = 400 Upaniṣad verse units (data/nulls/prose_units.csv, GRETIL), split in two halves:
half 1 sets the reporting threshold (95th percentile of the top score), half 2 measures the false-positive rate;
(2) shuffled phrases = tokens of all set-A phrases re-drawn at random into phrases of the same lengths (keeps the
code-word vocabulary, destroys the composition). Set A is scored twice: own source book's tables excluded
(primary, stricter) and included. Set C and the structural null need the Monier-Williams headwords
(tools/fetch_mw.py): without them the structural channel has no lexical signal.
"""
import json, random, re
from .. import decoder as D, keys as K, methods as M, gold as Gd
from .. import data as _data

OWN = {1045: frozenset({80, 81, 82})}   # Tantrābhidhāna (M00366) items -> its own glossary tables
# texts that are the same book in another file: GRETIL's Bījanighaṇṭu (380) is transcribed from Ram Kumar Rai's
# Dictionaries of Tantrashastra (1045), which reprints the Tantrābhidhāna (1046). Their keys never decode each other.
# 567 (Kaṅkālamālinī) <-> 380: the Bījanighaṇṭu quotes the Kaṅkālamālinī bīja verses word for word (v5-v15).
SAME_BOOK = {1045: {380, 1046}, 1046: {380, 1045}, 380: {1045, 1046, 567}, 567: {380}}

def top(lst): return lst[0] if lst else (None, -9)

def evaluate(errata=True, names=True, formula=False, compose=False, compose_w=None, structural=None):
    """run P3; returns (summary, rows). Defaults = the current best configuration (errata + name lexicon).
    structural=None: score set C and the structural null only when the MW headwords are installed."""
    D.FORMULA = bool(formula); D.NAMES = bool(names); D.COMPOSE = bool(compose)
    if compose_w is not None: D.COMPOSE_W = float(compose_w)
    D.NAME_EXCLUDE_FILES = frozenset(); D.index.cache_clear()
    src = _data.text_source_ids()
    def own_files(tid):
        same = SAME_BOOK.get(tid, set()) | {tid}
        return frozenset(src[t] for t in same if src.get(t))
    items = Gd.gold_items(use_errata=errata)   # errata = post-hoc label corrections (the frozen file is not edited)
    A = [i for i in items if i["set"] == "A"]; C = [i for i in items if i["set"] == "C"]
    prose = list(_data.prose_units()); half1, half2 = prose[:200], prose[200:]
    thr = sorted(top(D.decode_bija(u))[1] for u in half1)[int(0.95 * len(half1))]
    fp_prose = sum(top(D.decode_bija(u))[1] > thr for u in half2) / len(half2)
    toks = [t for i in A for t in D.tokens(i["input"])]; rnd = random.Random(11)
    shuf = [" ".join(rnd.choice(toks) for _ in D.tokens(i["input"])) for i in A for _ in range(3)]
    fp_shuf = sum(top(D.decode_bija(u))[1] > thr for u in shuf) / len(shuf)
    res = {}
    for mode in ("own_excluded", "own_included"):
        r = []
        for it in A:
            ex = OWN.get(it["text_id"], frozenset()) if mode == "own_excluded" else frozenset()
            if D.FORMULA or D.INLINE:   # a book's own inline / formula keys never decode that book's own items (both modes)
                tx = {**K.inline_codebooks()[1], **K.formula_codebooks()[1]}
                same = SAME_BOOK.get(it["text_id"], set()) | {it["text_id"]}
                ex = frozenset(ex | {k for k, t in tx.items() if t in same})
            inp = it["input"]
            if it["leak"]:  # strip the printed answer before decoding
                for a in it["accept"]: inp = re.sub(r"(?<![a-zāīūṛṝḷḹṃḥṅñṭḍṇśṣ])" + re.escape(a) + r"(?![a-zāīūṛṝḷḹṃḥṅñṭḍṇśṣ])", " ", inp)
            D.NAME_EXCLUDE_FILES = own_files(it["text_id"])   # in both modes: a lexicon learned from the book itself is a leak
            out = D.decode_bija(inp, exclude=ex, n=10)
            names = [b for b, _ in out]
            rank = next((k + 1 for k, b in enumerate(names) if b in it["accept"]), None)
            r.append(dict(id=it["id"], kind=it["kind"], leak=it["leak"], accept=it["accept"], rank=rank, top=out[:3], above=out[0][1] > thr if out else False))
        nl = [x for x in r if not x["leak"]]
        res[mode] = dict(n=len(r), n_nonleaky=len(nl),
                         top1=sum(x["rank"] == 1 for x in nl) / len(nl), top5=sum(bool(x["rank"]) and x["rank"] <= 5 for x in nl) / len(nl),
                         top1_all=sum(x["rank"] == 1 for x in r) / len(r), above_thr=sum(x["above"] for x in nl) / len(nl), rows=r)
    crib = M.REG["mantroddhara"].crib_score()
    sc = []; sthr = fp_struct = None
    if structural is None: structural = _data.have_mw()
    if structural:   # set C and the structural null need the Monier-Williams headwords (lexical gain)
        prose_struct = sorted(max([g for _, _, g in D.decode_struct(u)] or [0]) for u in half1)
        sthr = prose_struct[int(0.95 * len(prose_struct))]
        for it in C:
            out = D.decode_struct(it["input"]); best = out[0] if out else (None, "", -9)
            ok = best[1].replace(" ", "") in [a.replace(" ", "") for a in it["accept"]] and best[2] > sthr
            anywhere = any(o[1].replace(" ", "") in [a.replace(" ", "") for a in it["accept"]] for o in out)
            sc.append(dict(id=it["id"], kind=it["kind"], ok=ok, found_anywhere=anywhere, best=best[:3]))
        fp_struct = sum(max([g for _, _, g in D.decode_struct(u)] or [0]) > sthr for u in half2) / len(half2)

    gate = dict(
        A_top5_ge_0_70=res["own_excluded"]["top5"] >= 0.70, A_top1_ge_0_50=res["own_excluded"]["top1"] >= 0.50,
        B_support_ge_0_75=crib[1] >= 0.75, C_all=all(x["ok"] for x in sc) if structural else None,
        FP_le_0_05=max(fp_prose, fp_shuf, fp_struct if structural else 0) <= 0.05)
    summary = dict(threshold_bija=thr, threshold_struct=sthr, fp_prose=fp_prose, fp_shuffled=fp_shuf, fp_struct_prose=fp_struct,
                   A={m: {k: v for k, v in d.items() if k != "rows"} for m, d in res.items()}, B=dict(n=crib[0], support=crib[1], rank1=crib[2]),
                   C=sc, gate=gate)
    return summary, res

def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--no-errata", action="store_true"); ap.add_argument("--no-names", action="store_true")
    ap.add_argument("--formula", action="store_true"); ap.add_argument("--compose", action="store_true"); ap.add_argument("--compose-w", type=float)
    ap.add_argument("--out", help="write summary + per-item rows as JSON")
    a = ap.parse_args()
    summary, res = evaluate(errata=not a.no_errata, names=not a.no_names, formula=a.formula, compose=a.compose, compose_w=a.compose_w)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    print("\nset A misses (own excluded):")
    for x in res["own_excluded"]["rows"]:
        if x["rank"] != 1: print(f"  {x['id']:5s} {x['kind'][:6]} {'LEAK' if x['leak'] else '    '} want {x['accept'][0]:8s} rank {x['rank']} top {[(b, round(s, 2)) for b, s in x['top']]}")
    if a.out: json.dump(dict(summary=summary, rows=res), open(a.out, "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
