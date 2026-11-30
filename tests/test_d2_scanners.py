"""Scanners added for this release: the 13 registered methods that had no corpus scanner.

Per method: a positive control (a planted synthetic instance is found and decoded), a negative
or shuffled control (the null does not produce it, or the planted count beats the null), and
edge cases (unspaced input, empty input, generic-sense look-alikes). Background text is the
GRETIL Agni Purāṇa 342 snippet. Tables used here are SYNTHETIC test tables, not the project's
codebooks (those are data and are not shipped).
"""
import random

import pytest

from sanskrit_mantra_codes.methods import REGISTRY
from sanskrit_mantra_codes.methods import _table
from sanskrit_mantra_codes.scanners import sites
from snippets import AGNI_PURANA_342_33_39 as AP, NARADAPURANA_PROHIBITION, TANTRALOKA_22_32

R = REGISTRY
D2 = ["adhomukha_orientation", "asva_krama_traversal", "bija_compound", "color_element_constraint",
      "herb_cipher", "mithuna", "ordinal_position", "phonetic_equivalence", "pigment_target_doshic",
      "positional_grid", "varada_semantic", "varga_to_ushma_transformation", "varga_element_constraint"]


def despace(t):
    return "".join(t.split())


def word_shuffle(t, seed=3):
    w = t.split()
    random.Random(seed).shuffle(w)
    return " ".join(w)


BG = AP.splitlines()


BG2 = (TANTRALOKA_22_32 + "\n" + NARADAPURANA_PROHIBITION).splitlines()   # no yantra words


def planted(sentence, n=5, bg=None):
    """n copies of `sentence`, separated by 1, 2, 3 ... background lines (aperiodic, so a
    circular shift cannot re-align them)."""
    bg = bg or BG
    out = list(bg)
    for i in range(n):
        out.append(sentence)
        out += bg * (3 + i) + bg[:i + 1]
    return "\n".join(out)


@pytest.mark.parametrize("key", D2)
def test_d2_module_has_scanner(key):
    m = R[key]
    assert m.HAS_SCANNER and m.scan is not None
    assert hasattr(m, "null_test")


@pytest.mark.parametrize("key", [k for k in D2 if k not in ("herb_cipher", "bija_compound")])
def test_d2_empty_input(key):
    assert R[key].scan("") == []


# ---------------------------------------------------------------- shared helpers
def test_flat_spacing_rule():
    assert sites.Flat(AP).spaced
    assert not sites.Flat(despace(AP)).spaced


def test_shift_null_breaks_colocation():
    A = list(range(0, 10000, 500))
    B = [a + 3 for a in A]
    rng = random.Random(0)
    assert sites.cooc_count(A, B, 10) == 20
    assert max(sites.shift_null(A, B, 10, 10000, 50, rng)) < 20


# ---------------------------------------------------------------- ordinal / positional
def test_ordinal_position_positive_decode():
    h = R["ordinal_position"].scan("tṛtīyaṃ varṇam uddharet")
    assert h and h[0]["letter"] == "i"
    assert R["ordinal_position"].decode_ordinal("pañcamam") == "u"


def test_ordinal_position_unspaced_and_null():
    t = planted("tṛtīyaṃ varṇam uddharet")
    assert len(R["ordinal_position"].scan(despace(t))) >= 5
    r = R["ordinal_position"].null_test(t, reps=50)["sites"]
    assert r["real"] > sorted(r["null"])[-3]


def test_ordinal_position_pipeline_layer_unchanged():
    assert R["ordinal_position"].decode(["x", "y", "z"]) == "aāi"


def test_positional_grid_positive_round_trip():
    g = R["positional_grid"]
    for L in ("ṅa", "ū", "ma", "ha", "a"):
        assert g.decode(g.encode(L)) == L
    h = g.scan("takārapūrvaḥ ṇakāraḥ")
    assert h and h[0]["kind"] == "LETTER_REL" and h[0]["letter"] == "ṇa"


def test_positional_grid_compound_and_null():
    h = R["positional_grid"].scan("ṣaṣṭhasvarayutaṃ bījam")
    assert h and h[0]["letter"] == "ū"
    t = planted("kavargasya pañcamaḥ")
    r = R["positional_grid"].null_test(t, reps=50)["sites"]
    assert r["real"] >= 5 and r["real"] > sorted(r["null"])[-3]


def test_positional_grid_negative_far_apart():
    # ordinal and varga name too far apart: no site
    assert R["positional_grid"].scan("kavargasya " + "ca " * 20 + "pañcamaḥ") == []


# ---------------------------------------------------------------- substrate methods
def test_adhomukha_positive_and_contrast():
    h = R["adhomukha_orientation"].scan("yantraṃ likhitvā adhomukhaṃ nikhanet uccāṭanāya")
    assert h and h[0]["kind"] == "face_down" and h[0]["hostile_near"]
    h = R["adhomukha_orientation"].scan("yantram ūrdhvamukhaṃ likhet")
    assert h and h[0]["kind"] == "face_up"


def test_adhomukha_needs_context_and_unspaced():
    assert R["adhomukha_orientation"].scan("adhomukhaḥ śete") == []
    assert R["adhomukha_orientation"].scan(despace("yantraṃ likhitvā adhomukhaṃ nikhanet"))


def test_adhomukha_shuffled_null():
    t = planted("yantraṃ likhitvā adhomukhaṃ nikhanet", bg=BG2 * 3)
    r = R["adhomukha_orientation"].null_test(t, reps=50)["sites"]
    assert r["real"] == 5 and sum(r["null"]) / 50 < 1.5


def test_color_element_concordance():
    h = R["color_element_constraint"].scan("pītena likhed yantraṃ stambhanāya")
    assert h and h[0]["color"] == "yellow" and h[0]["act"] == "stambhana" and h[0]["concordant"]
    h = R["color_element_constraint"].scan("pītena likhed yantraṃ māraṇāya")
    assert h and not h[0]["concordant"]


def test_color_element_label_null():
    t = "\n".join(planted(x, 4) for x in ("pītena likhed yantraṃ stambhanāya", "śvetena likhet śāntaye",
                                           "kṛṣṇena likhet māraṇāya"))
    r = R["color_element_constraint"].null_test(t, reps=100)["concordant"]
    assert r["real"] == 12 and sum(r["null"]) / 100 < 9


def test_pigment_target_positive_and_other():
    h = R["pigment_target_doshic"].scan("kharaśoṇitena likhet śatror mohanāya")
    assert h and h[0]["animal"] == "donkey" and h[0]["concordant"]
    h = R["pigment_target_doshic"].scan("mahiṣaraktena likhet")
    assert h and h[0]["animal"] == "other" and not h[0]["concordant"]


def test_pigment_target_negative():
    assert R["pigment_target_doshic"].scan("raktacandanena likhet") == []


# ---------------------------------------------------------------- letter-rule methods
def test_phonetic_equivalence_positive_class():
    # test sentence composed for the test (not quoted from any e-text)
    h = R["phonetic_equivalence"].scan("pakāraphakārayor abhedaḥ")
    assert h and set(h[0]["pair"]) == {"ph", "p"} and h[0]["related"]
    h = R["phonetic_equivalence"].scan("ralayor abhedaḥ")
    assert h and h[0]["related"]
    assert R["phonetic_equivalence"].decode("p", "ph") and not R["phonetic_equivalence"].decode("p", "k")


def test_phonetic_equivalence_needs_cue():
    assert R["phonetic_equivalence"].scan("balayoḥ madhye") == []


def test_varga_to_ushma_table_and_triple():
    v = R["varga_to_ushma_transformation"]
    assert v.decode("p", "v") == "h" and v.encode("ś") == ("c", "y")
    h = [x for x in v.scan("pavargasya vakārasya ca yogād hakāraḥ") if x["kind"] == "triple"]
    assert h and h[0]["concordant"]
    h = [x for x in v.scan("pavargasya yakārasya ca yogād hakāraḥ") if x["kind"] == "triple"]
    assert h and not h[0]["concordant"]


def test_varga_to_ushma_label_null():
    t = "\n".join(["pavargasya vakārasya ca hakāraḥ " + "x " * 120,
                   "tavargasya lakārasya ca sakāraḥ " + "x " * 120,
                   "cavargasya yakārasya ca śakāraḥ " + "x " * 120,
                   "ṭavargasya rakārasya ca ṣakāraḥ " + "x " * 120] * 2)
    r = R["varga_to_ushma_transformation"].null_test(t, reps=200)["concordant"]
    assert r["real"] == 8 and sum(r["null"]) / 200 < 4


def test_varada_gloss_table_positive_and_null():
    s = "hakāraḥ śivaḥ proktaḥ rakāro brahmā ucyate īkāro mahāmāyā smṛtā"
    h = R["varada_semantic"].scan(s)
    assert h and h[0]["kind"] == "gloss_table" and {"ha", "ra", "ī"} <= set(h[0]["phonemes"])
    assert R["varada_semantic"].registry_concordance(s) == 2
    r = R["varada_semantic"].null_test(planted(s), reps=50)["tables"]
    assert r["real"] == 5 and max(r["null"]) < 5


def test_varada_decode_split():
    d = R["varada_semantic"].decode("hrīṃ", {"ha": "śiva", "ra": "agni", "ī": "māyā", "bindu": "duḥkhahara"})
    assert [p for p, _ in d] == ["ha", "ra", "ī", "bindu"] and d[0][1] == "śiva"


def test_varga_element_concordance_synthetic():
    v = R["varga_element_constraint"]
    words = {"agni": ["agni", "vahni"], "jala": ["jala"]}
    entries = [("agniḥ", "ca"), ("vahniḥ", "ja"), ("jalam", "ta"), ("jalam", "ka"), ("other", "ka")]
    r = v.concordance(entries, words, reps=200)
    assert r["n"] == 4 and r["real"] == 3
    assert v.decode("vahniḥ", words) == set(v.MAPPING["agni"])
    assert v.scan("vāyuvarṇāḥ kathitāḥ")


# ---------------------------------------------------------------- table methods (synthetic tables)
HERB = {"plantaa": "na", "plantbb": "ma", "plantcc": "aḥ", "plantdd": "śa", "plantee": "i",
        "plantff": "va", "plantgg": "ā", "planthh": "ya", "plantii": "ka", "plantjj": "ra"}


def test_herb_round_trip_and_cluster():
    h = R["herb_cipher"]
    names = h.encode("namaḥśivāya", HERB)
    assert h.decode(names, HERB) == "namaḥśivāya"
    text = AP + "\n" + " ".join(names) + "\n" + AP
    hits = [x for x in h.scan(text, HERB) if x["kind"] == "code_word_cluster"]
    assert hits and hits[0]["decode_iast"] == "namaḥśivāya"


def test_herb_key_permutation_and_unspaced():
    h = R["herb_cipher"]
    names = " ".join(h.encode("namaḥśivāya", HERB))

    class OracleLM:   # scores only the true plaintext high: tests the permutation machinery
        def score(self, s):
            return 1.0 if s == "namaḥśivāya" else 0.0
    hits = [x for x in h.scan(names, HERB, lm=OracleLM(), reps=99) if x["kind"] == "code_word_cluster"]
    assert hits[0]["p_key"] <= 0.05
    assert [x for x in h.scan(despace(names), HERB) if x["kind"] == "code_word_cluster"]


def test_herb_shuffled_null_and_attestation():
    h = R["herb_cipher"]
    text = AP + "\n" + " ".join(h.encode("namaḥśivāya", HERB)) + "\n" + AP * 3
    r = h.null_test(text, HERB, reps=50)["clusters"]
    assert r["real"] == 1 and sum(r["null"]) / 50 < 0.5
    assert [x for x in h.scan("varṇauṣadhayaḥ kathitāḥ") if x["kind"] == "attestation"]


def test_table_stem_rule():
    assert _table.stem("candana") == "candan" and _table.stem("kuśa") == "kuśa"


BIJA = {"māyā": "hrīṃ", "lakṣmī": "śrīṃ", "kāmaḥ": "klīṃ", "vāgbhava": "aiṃ"}


def test_bija_cluster_decode_and_null():
    b = R["bija_compound"]
    text = AP + "\nmāyā lakṣmī kāmaḥ\n" + AP
    hits = [x for x in b.scan(text, BIJA) if x["kind"] == "code_word_cluster"]
    assert hits and hits[0]["decode"] == ["hrīṃ", "śrīṃ", "klīṃ"]
    assert b.encode(["hrīṃ", "klīṃ"], BIJA) == ["māyā", "kāmaḥ"]
    r = b.null_test(text + "\n" + AP * 3, BIJA, reps=50)["clusters"]
    assert r["real"] == 1 and sum(r["null"]) / 50 < 0.5


def test_bija_attestation():
    assert [x for x in R["bija_compound"].scan("anṛtaṃ bījam idam") if x["kind"] == "attestation"]


def test_mithuna_attestation_and_block():
    m = R["mithuna"]
    assert m.scan("mithunaṃ varṇam uddharet")
    assert m.scan("mithunarāśau sūryaḥ") == []           # zodiac sense, no letter context
    hits = [x for x in m.scan("umāmaheśvarau lakṣmīnārāyaṇau", {"umāmaheśvara": "ha", "lakṣmīnārāyaṇ": "ka"})
            if x["kind"] == "code_word_cluster"]
    assert hits and hits[0]["decode"] == ["ha", "ka"]


# ---------------------------------------------------------------- aśva-krama
def _tour(R_, C, seed):
    A = REGISTRY["asva_krama_traversal"]
    rng = random.Random(seed)
    nb = A.neighbours(R_, C)
    while True:
        cur = rng.randrange(R_ * C)
        used, p = {cur}, [cur]
        while len(p) < R_ * C:
            c = [x for x in nb[cur] if x not in used]
            if not c:
                break
            rng.shuffle(c)
            c.sort(key=lambda x: sum(1 for y in nb[x] if y not in used))
            cur = c[0]; used.add(cur); p.append(cur)
        if len(p) == R_ * C:
            return p


def _turagapada(seed=1):
    p = _tour(4, 8, seed)
    src = "dha rma kṣe tre ku ru kṣe tre sa ma ve tā yu yu tsa va".split()
    s, k = [None] * 32, 0
    for i in range(32):
        if s[i] is None:
            j = i
            while s[j] is None:
                s[j] = src[k % len(src)]; j = p[j]
            k += 1
    return s


def test_asva_knight_path_positive():
    A = REGISTRY["asva_krama_traversal"]
    s = _turagapada()
    p, ex = A.knight_path(s, 4, 8)
    assert p and not ex and [s[c] for c in p] == s
    h = [x for x in A.scan("|| " + " ".join(s) + " ||") if x["kind"] == "turagapada"]
    assert h and h[0]["shape"] == "4x8"


def test_asva_shuffled_negative():
    A = REGISTRY["asva_krama_traversal"]
    s = _turagapada()
    rng = random.Random(5)
    passes = 0
    for _ in range(50):
        t = s[:]
        rng.shuffle(t)
        passes += bool(A.knight_path(t, 4, 8)[0])
    assert passes <= 2
    assert A.scan(AP) == [] or all(x["kind"] != "turagapada" for x in A.scan(AP))


def test_asva_encode_decode_and_attestation():
    A = REGISTRY["asva_krama_traversal"]
    p = _tour(8, 8, 2)
    syl = [f"s{i}" for i in range(64)]
    assert A.decode(A.encode(syl, p, 8, 8), p) == syl
    assert [x for x in A.scan("vājinākramataḥ lekhyaṃ catuṣṣaṣṭipadam") if x["kind"].startswith("attestation")]


def test_mithuna_couple_extraction_spaced_and_unspaced():
    # formula lines written for the test in the standard mātṛkā-nyāsa form
    t = "aṃ śrīkaṇṭhapūrṇodarībhyāṃ namaḥ\nāṃ anantavirajābhyāṃ namaḥ\nkaṃ krodhīśamahākālībhyāṃ namaḥ"
    x = R["mithuna"].extract_couples(t)
    assert [(L, c) for L, c, _ in x] == [("a", "śrīkaṇṭhapūrṇodarī"), ("ā", "anantavirajā"),
                                         ("ka", "krodhīśamahākālī")]
    assert len(R["mithuna"].extract_couples(despace(t))) == 3
    tab = R["mithuna"].table_from_attestations({1: x, 2: x[:2]})
    assert tab == {"śrīkaṇṭhapūrṇodarī": "a", "anantavirajā": "ā"}


def test_varga_element_drops_placeholder_values():
    v = R["varga_element_constraint"]
    r = v.concordance([("agniḥ", "agni-1"), ("agniḥ", "ra"), ("agniḥ", "ca")], {"agni": ["agni"]}, reps=50)
    assert r["n"] == 2 and r["real"] == 1


def test_varga_element_attestation_not_colour():
    v = R["varga_element_constraint"]
    assert v.scan("agnivarṇaṃ kṣipet") == []
    assert v.scan("vahnyarṇāḥ kathitāḥ")


def test_ushma_ksa_is_not_ssa():
    v = R["varga_to_ushma_transformation"]
    assert not [x for x in v.scan("ṭavargasya rakārasya ca kṣakāraḥ") if x["kind"] == "triple"]


def test_pigment_genitive_form():
    h = R["pigment_target_doshic"].scan("turagasya ca raktena likhet mānamardanam")
    assert h and h[0]["animal"] == "horse" and h[0]["concordant"]


def test_positional_cardinal_compound_skipped():
    assert R["ordinal_position"].scan("dvādaśākṣaraṃ mantram") == []
    assert R["ordinal_position"].scan("sauvarṇaṃ saptamaṃ") == []
    h = R["positional_grid"].scan("tṛtīyaṃ dvitīyavargasya")
    assert h and h[0]["kind"] == "ORD_NVARGA"


def test_asva_beam_returns_full_knight_path():
    A = REGISTRY["asva_krama_traversal"]

    class FlatLM:
        def score(self, s):
            return 0.0
    grid = [f"s{i}" for i in range(32)]
    r = A.beam_decode(grid, 4, 8, FlatLM(), beam=500, top=1)
    assert r
    path = r[0][1]
    nb = A.neighbours(4, 8)
    assert len(set(path)) == 32 and all(b in nb[a] for a, b in zip(path, path[1:]))
