"""Benchmark P3 (blind bīja decoder on the frozen gold set) and the holdouts. The numbers are the README's."""
import pytest
from conftest import needs_mw

from sanskrit_mantra_codes.engine.bench import p3_decoder as P3, holdout_v2, seq_holdouts


@pytest.fixture(scope="module")
def p3():
    return P3.evaluate()[0]


def r3(x): return round(x, 3)


def test_p3_set_a(p3):
    a, b = p3["A"]["own_excluded"], p3["A"]["own_included"]
    assert a["n_nonleaky"] == 56
    assert (r3(a["top1"]), r3(a["top5"])) == (0.357, 0.589)   # v0.1.1: 0.393 -> 0.357 after the table corrections (CORRECTIONS.md)
    assert (r3(b["top1"]), r3(b["top5"])) == (0.661, 0.768)   # v0.1.1 (v0.1.0 top-5 0.821)
    assert r3(p3["fp_prose"]) == 0.035 and r3(p3["fp_shuffled"]) == 0.492   # v0.1.1 (v0.1.0: 0.035, 0.476)


def test_p3_set_b(p3):
    assert (p3["B"]["n"], p3["B"]["support"], p3["B"]["rank1"]) == (72, 0.833, 0.736)   # v0.1.1 (v0.1.0: 73 items, 0.781, 0.699)


@needs_mw
def test_p3_set_c(p3):
    assert [c["ok"] for c in p3["C"]] == [True] * 7
    assert r3(p3["fp_struct_prose"]) == 0.05


def test_p3_gate_fails_as_preregistered(p3):
    assert p3["gate"]["A_top5_ge_0_70"] is False and p3["gate"]["A_top1_ge_0_50"] is False


def test_holdout_v2_letter_channel():
    r = holdout_v2.evaluate()
    assert (r["n"], r3(r["top1"]), r3(r["top5"])) == (31, 0.71, 1.0)   # v0.1.1 (v0.1.0: 0.677)
    assert (r3(r["null_top1"]), r3(r["null_top5"])) == (0.026, 0.084)   # v0.1.1 (v0.1.0: 0.019, 0.090)


def test_seed_sequence_holdouts():
    r = seq_holdouts.evaluate()
    assert (r3(r["v3_final"]["recall"]), r3(r["v3_final"]["precision"]), r["v3_final"]["coded"]) == (0.302, 0.613, 189)
    assert (r3(r["v5"]["recall"]), r3(r["v5"]["precision"]), r["v5"]["coded"]) == (0.286, 0.635, 140)   # v0.1.1 (v0.1.0 precision 0.656)
    assert (r3(r["v3_dev"]["recall"]), r3(r["v3_test"]["recall"])) == (0.434, 0.377)


def test_family_key_on_its_own_text():
    """Fixed before the first run (2026-12-01): six Lakṣmītantra seed descriptions whose seed the 1959 gloss states, read
    with the common pool and with the Pāñcarātra family key. Result: no gain (README, "Limits and failed tests")."""
    import json
    from sanskrit_mantra_codes.engine import data, decoder as D
    items = json.load(open(data.path("gold", "engine_holdout_lt_family.json"), encoding="utf-8"))
    def score(fam):
        old = D.KEY_FAMILY; D.KEY_FAMILY = fam; D.index.cache_clear()
        try:
            ranks = []
            for it in items:
                seeds = [s for s, _ in D.decode_bija(it["input"])]
                ranks.append(seeds.index(it["answer"]) + 1 if it["answer"] in seeds else None)
        finally:
            D.KEY_FAMILY = old; D.index.cache_clear()
        return sum(r == 1 for r in ranks), sum(bool(r and r <= 5) for r in ranks)
    assert len(items) == 6
    assert score(None) == (1, 1)
    assert score("pancaratra") == (0, 1)
