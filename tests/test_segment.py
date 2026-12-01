"""Segmenter for unspaced e-texts.

The lexicon here is built from the GRETIL snippets in snippets.py plus a few synthetic words.
No Muktabodha text is used (a full lexicon is not part of the package).
"""
from sanskrit_mantra_codes import segment as SEG
from sanskrit_mantra_codes.scanners import sites
from snippets import AGNI_PURANA_342_33_39 as AP, TANTRALOKA_22_32

SYNTH = {"ca": 50, "api": 30, "iti": 40, "ādi": 10, "so": 20, "eva": 30, "tathā": 10, "namas": 5,
         "tasmai": 4, "hy": 6, "aghorāya": 1, "śaṃkara": 2, "na": 40, "vā": 10}


def lex():
    c = dict(SYNTH)
    for t in (AP, TANTRALOKA_22_32):
        for _, line in SEG.as_lines(t):
            for w in SEG.norm(line).split():
                c[w] = c.get(w, 0) + 1
    return SEG.Lexicon(c)


def words(run):
    return [w for _, _, w, _ in SEG.segment_run(run, lex())]


def test_plain_lexical_split():
    assert words("namastasmaihyaghorāya") == ["namas", "tasmai", "hy", "aghorāya"]


def test_vowel_fusion_restored():
    assert words("cāpi") == ["ca", "api"]
    assert words("caiva") == ["ca", "eva"]
    assert words("tatheti") == ["tathā", "iti"]


def test_glide_and_elision():
    assert words("ityādi") == ["iti", "ādi"]
    assert words("sopi") == ["so", "api"]


def test_nasal_spelling_shares_key_and_keeps_source_spelling():
    assert words("śaṅkara") == ["śaṅkara"]
    assert words("śaṃkara") == ["śaṃkara"]


def test_unknown_stretch_is_one_token():
    toks = SEG.segment_run("qqqqcaapi", lex())
    assert toks[0][3] == "unk" and toks[0][2] == "qqqq"
    assert [w for _, _, w, _ in toks[1:]] == ["ca", "api"]


def test_empty():
    assert SEG.segment_run("", lex()) == []
    assert SEG.segment_lines([], lex()) == []


def test_lines_join_across_breaks_and_keep_numbering_and_marks():
    out = SEG.segment_lines([(10, "namastasmaihyaghorā"), (11, "yacāpi || 3 ||"), (12, "")], lex())
    assert out == [(10, "namas tasmai hy aghorāya"), (11, "ca api || 3 ||"), (12, "")]


def test_despaced_gretil_snippet_recovers_most_boundaries():
    # in-sample (the lexicon holds every snippet word), so this checks the mechanics, not accuracy
    r = SEG.evaluate(AP, lex())
    assert r["gold_boundaries"] > 20
    assert r["recall"] >= 0.9 and r["precision"] >= 0.8


def test_segmented_copy_reads_as_spaced_to_d2_flat():
    despaced = [(ln, "".join(t.split())) for ln, t in SEG.as_lines(AP)]
    assert not sites.Flat(despaced).spaced
    assert sites.Flat(SEG.segment_lines(despaced, lex())).spaced


def test_bija_strings_split_into_seeds():
    c = dict(SYNTH, **{"aiṃhrīṃśrīṃklīṃ": 50, "kaṃkhaṃgaṃghaṃṅaṃ": 20, "hrīṃ": 5, "kaṃ": 3, "khaṃ": 3,
                       "gaṃ": 3, "ghaṃ": 3, "ṅaṃ": 1, "svāhā": 9, "saṃbaṃdhaṃ": 4, "taṃtraṃ": 4})
    lx = SEG.Lexicon(c, protect=["sambandha"])
    seg = lambda r: [w for _, _, w, _ in SEG.segment_run(r, lx)]
    assert seg("aiṃhrīṃśrīṃklīṃsvāhā") == ["aiṃ", "hrīṃ", "śrīṃ", "klīṃ", "svāhā"]
    assert seg("kaṃkhaṃgaṃghaṃṅaṃ") == ["kaṃ", "khaṃ", "gaṃ", "ghaṃ", "ṅaṃ"]
    assert seg("saṃbaṃdhaṃ") == ["saṃbaṃdhaṃ"]        # protected headword
    assert seg("taṃtraṃ") == ["taṃtraṃ"]              # two units, no seed: a word
