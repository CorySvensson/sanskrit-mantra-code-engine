"""Benchmarks P4 (metre, sandhi) and P5 (carriers). Need vidyut; the sentence-level sandhi scores also need DCS."""
import pytest
from conftest import needs_vidyut, needs_dcs, slow


@needs_vidyut
def test_p4_meter():
    from sanskrit_mantra_codes.engine.bench import p4_meter
    r = p4_meter.evaluate()
    assert (r["shaped"], r["recognised"]) == (573, 571)        # README: 0.997
    assert round(r["null"], 3) == 0.002


@needs_vidyut
@needs_dcs
def test_p4_sandhi_sentences():
    from sanskrit_mantra_codes.engine.bench import p4_sandhi
    r = p4_sandhi.evaluate(1000)
    assert (round(r["exact"], 3), round(r["null"], 3)) == (0.752, 0.037)


@needs_vidyut
@needs_dcs
def test_p4_sandhi_junctions(capsys):
    from sanskrit_mantra_codes.engine.bench import p4_boundary
    T, cls = p4_boundary.main(2000)
    assert T[0] == 11266
    assert (round(T[1] / T[0], 3), round(T[2] / T[0], 3), round(T[4] / T[3], 3), T[3]) == (0.994, 0.538, 0.993, 5200)


@needs_vidyut
def test_p5_cover_verse():
    from sanskrit_mantra_codes.engine.bench import p5_cover
    r = p5_cover.main()
    assert (r["composed"], r["scan"], r["keyed_exact"], r["blind_exact"]) == (18, 18, 18, 9)   # v0.2.1 (v0.1.1-v0.2.0 misreported 18/18; actual 14)
    assert round(r["blind_per_letter"], 2) == 0.58


@needs_vidyut
def test_p5_acrostic():
    from sanskrit_mantra_codes.engine.bench import p5_acrostic
    r = p5_acrostic.main()
    assert (r["openers"], r["letters"], r["composed"], r["scan"], r["read_back"]) == (33, 48, 30, 30, 30)


@needs_vidyut
def test_p5_katapayadi():
    from sanskrit_mantra_codes.engine.bench import p5_katapayadi
    r = p5_katapayadi.main()
    assert (r["composed"], r["scan"], r["exact_print"], r["exact_unjoined"], r["damage"], r["digits"]) == (28, 28, 28, 25, 12, 179)


@needs_vidyut
@slow
def test_p5_number():
    from sanskrit_mantra_codes.engine.bench import p5_number
    r = p5_number.main()
    assert (r["composed"], r["scan"], r["keyed_exact"], r["unkeyed_found"]) == (28, 28, 27, 27)
    assert (round(r["null_scan"], 3), round(r["null_keyed"], 3)) == (0.005, 0.0)


@needs_vidyut
@slow
def test_p5_interleave():
    from sanskrit_mantra_codes.engine.bench import p5_interleave
    r = p5_interleave.main()
    assert (r["composed"], r["scan"], r["keyed_exact"]) == (15, 15, 15)


def test_verse_templates_expand():
    from sanskrit_mantra_codes.engine import verse
    assert len(verse.expand("[atha|tu] devaḥ")) == 2
    c = verse.num_compounds(34, "aiḥ", limit=5)
    assert c and all(x.count("-") == 1 and x.endswith("aiḥ") for x in c)
    assert verse.attested("devaḥ") == 0          # corpus attestation is an optional hook, off by default


@needs_vidyut
def test_verse_reader_reads_bhutasamkhya():
    from sanskrit_mantra_codes.engine import verse
    txt = verse.samhita(["veda-agni-mite", "varṣe"])
    assert ("34" in [n for _, n in verse.read_bhuta(txt)])
