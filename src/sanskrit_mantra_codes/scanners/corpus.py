"""Corpus driver: run one method's scan over many texts with a shuffle null.

Generalises the per-text worker shared by the project scanners
(an earlier scanner script, an earlier scanner script, an earlier scanner script):
real hits, then NULL_REPS shuffled replicates, compared corpus-wide. Single process here
(the project used multiprocessing pools; that is a deployment choice, not part of the method).

Null models:
  "syllables" (default): each line's syllables shuffled in place (the project null for the
              stream scanners: circulant, grathana, vidarbha, rodhana). For citrabandha the
              project shuffled within each verse; shuffling within lines is a close variant.
  "words":    each line's whitespace tokens shuffled in place (for word-level layers).
  "lines":    line order shuffled (for verse-order statistics such as the acrostic).
Outputs are returned, and written only if you pass `out_path`.
"""
import argparse
import json
import random
import sys

from ..iast import as_lines, line_units, read_lines


def shuffle_text(text, rng, mode="syllables"):
    lines = as_lines(text)
    if mode == "lines":
        ts = [t for _, t in lines]
        rng.shuffle(ts)
        return [(i, t) for i, t in enumerate(ts, 1)]
    out = []
    for ln, t in lines:
        parts = line_units(t) if mode == "syllables" else t.split()
        rng.shuffle(parts)
        # keep verse marks for verse-level scanners
        tail = " ||" if "||" in t or "॥" in t else ""
        out.append((ln, " ".join(parts) + tail))
    return out


def run(texts, scan_fn, null_reps=3, seed=0, null="syllables", out_path=None):
    """texts: {name: text}. Returns {'real': n, 'null': [n...], 'per_text': {...}, 'hits': [...]}."""
    real, nulls, per, hits = 0, [0] * null_reps, {}, []
    for name, text in texts.items():
        h = scan_fn(text)
        rng = random.Random(f"{seed}:{name}")
        nl = [len(scan_fn(shuffle_text(text, rng, null))) for _ in range(null_reps)]
        real += len(h)
        for i, v in enumerate(nl):
            nulls[i] += v
        per[name] = {"hits": len(h), "null": nl}
        hits += [dict(x, text=name) if "text" not in x else dict(x, source=name) for x in h]
    res = {"real": real, "null": nulls, "per_text": per, "hits": hits,
           "params": {"null_reps": null_reps, "seed": seed, "null": null}}
    if out_path:
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=1)
    return res


def main(argv=None):
    from ..methods import REGISTRY
    ap = argparse.ArgumentParser(prog="smc-scan", description="Run one method scanner over files")
    ap.add_argument("method", help="registry key, e.g. circulant_rotation")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--null-reps", type=int, default=3)
    ap.add_argument("--null", default="syllables", choices=["syllables", "words", "lines"])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", help="write JSON results here")
    a = ap.parse_args(argv)
    mod = REGISTRY.get(a.method)
    if mod is None or not getattr(mod, "scan", None):
        ap.error(f"no scanner for '{a.method}' (see METHODS.md)")
    texts = {}
    for f in a.files:
        lines = read_lines(f)
        if lines is None:
            print(f"missing: {f}", file=sys.stderr); continue
        texts[f] = lines
    res = run(texts, mod.scan, a.null_reps, a.seed, a.null, a.out)
    print(f"{a.method}: real hits {res['real']}; null hits per replicate {res['null']}")
    for name, v in res["per_text"].items():
        print(f"  {v['hits']:>5} (null {v['null']}) {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
