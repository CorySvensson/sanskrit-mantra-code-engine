"""Kaṭapayādi, bhūtasaṃkhyā, Āryabhaṭa numerals, atbash, viparīta, varga reversal,
ordinal position, mantroddhāra: positive controls, shuffle negatives, round trips, golden."""
import random

from sanskrit_mantra_codes.methods import REGISTRY
from sanskrit_mantra_codes.methods.atbash import ATBASH_ALPHABET, ATBASH_MAP
from sanskrit_mantra_codes.decode import Codebook
from snippets import AGNI_PURANA_342_33_39, ARYABHATIYA_1_3A, ARYABHATIYA_1_3A_NUMERALS

K = REGISTRY["katapayadi"]
B = REGISTRY["bhutasamkhya"]
A = REGISTRY["aryabhata_alphanumeral"]


def word_shuffle(line, seed):
    w = line.split()
    random.Random(seed).shuffle(w)
    return " ".join(w)


# ---------------------------------------------------------------- kaṭapayādi
def test_katapayadi_classical_table():
    # ka/ṭa/pa/ya rows start at 1; ña and na are 0; a lone vowel is 0
    expect = {"ka": 1, "kha": 2, "ga": 3, "gha": 4, "ṅa": 5, "ca": 6, "cha": 7, "ja": 8, "jha": 9,
              "ña": 0, "ṭa": 1, "ṭha": 2, "ḍa": 3, "ḍha": 4, "ṇa": 5, "ta": 6, "tha": 7, "da": 8,
              "dha": 9, "na": 0, "pa": 1, "pha": 2, "ba": 3, "bha": 4, "ma": 5, "ya": 1, "ra": 2,
              "la": 3, "va": 4, "śa": 5, "ṣa": 6, "sa": 7, "ha": 8, "a": 0}
    for syl, d in expect.items():
        assert K.kata_digit(syl) == d, syl


def test_katapayadi_round_trip():
    for ds in ("314159", "0", "9081726354"):
        assert K.decode(K.encode(ds)) == ds


def test_katapayadi_positive_planted():
    hits = K.scan(K.encode("314159"))
    assert any(h["name"] == "pi_6" and h["in"] == "forward" for h in hits)


def test_katapayadi_shuffle_negative():
    line = K.encode("314159")
    n = sum(1 for s in range(50) if any(h["name"] == "pi_6" for h in K.scan(word_shuffle(line, s))))
    assert n <= 3   # 6 tokens: a shuffle rarely restores the order


def test_katapayadi_gretil_no_long_constants():
    assert K.scan(AGNI_PURANA_342_33_39) == []


# ---------------------------------------------------------------- bhūtasaṃkhyā
def test_bhutasamkhya_round_trip():
    for n in (1, 34, 1234, 908172, 4320000):
        assert B.decode(B.encode(n)) == n


def test_bhutasamkhya_right_to_left():
    assert B.decode("veda agni") == 34      # units first: veda = 4, agni = 3


def test_bhutasamkhya_multidigit_word_group():
    # Rasasaṃketakalikā colophon (rsk 5.40): bhū 1, agni 3, tithi 15, read right to left = 1531
    assert B.decode("bhū agni tithi") == 1531


def test_bhutasamkhya_lookup_format():
    # context-aware format (the change that broke the earlier golden fixture): the record carries
    # candidates, note and ambiguous alongside stem and number.
    r = B.bhuta_lookup("vahni")
    assert r == {"stem": "vahni", "number": 3, "candidates": [3], "note": None, "ambiguous": False}
    d = B.bhuta_lookup("diś")
    assert d["number"] == 10 and d["candidates"] == [4, 10] and d["ambiguous"]
    assert B.bhuta_lookup("diś", "caturaṃśa")["number"] == 4
    assert B.bhuta_lookup("pātāla") is None                 # a place, not a numeral
    assert B.bhuta_lookup("pātāla", "utsedhāṃśa")["number"] == 7


def test_bhutasamkhya_positive_and_shuffle_negative():
    line = ("devadattaḥ candra netra agni veda bāṇa grāmaṃ gacchati pustakaṃ paṭhati "
            "jalaṃ pibati vanaṃ paśyati sūtraṃ likhati mārgaṃ vadati phalaṃ khādati")
    assert B.scan(line, min_run=5)
    n = sum(1 for s in range(50) if B.scan(word_shuffle(line, s), min_run=5))
    assert n <= 2


def test_bhutasamkhya_gretil_negative():
    assert B.scan(AGNI_PURANA_342_33_39) == []


# ---------------------------------------------------------------- Āryabhaṭa
def test_aryabhata_golden_gretil():
    # values as given in the Āryabhaṭīya 1.3 (Clark 1930; Shukla 1976)
    for w, v in ARYABHATIYA_1_3A_NUMERALS.items():
        assert A.decode(w) == v
    found = {h["token"]: h["value"] for h in A.scan(ARYABHATIYA_1_3A)}
    for w, v in ARYABHATIYA_1_3A_NUMERALS.items():
        assert found.get(w) == v


def test_aryabhata_round_trip():
    for n in (1, 25, 27, 99, 100, 4320000, 57753336, 1582237500, 10 ** 17 + 5):
        assert A.decode(A.encode(n)) == n


def test_aryabhata_lm_negative():
    # with a trigram model of ordinary text and the 80 % recall rule on the gold words,
    # ordinary Agni Purana lines yield few numeral candidates
    lm = A.TriLM.from_texts([AGNI_PURANA_342_33_39] * 3)
    thr = A.calibrate_threshold(lm, list(ARYABHATIYA_1_3A_NUMERALS))
    plain = A.scan(AGNI_PURANA_342_33_39, lm=lm, threshold=thr)
    gold = A.scan(ARYABHATIYA_1_3A, lm=lm, threshold=thr)
    assert len(plain) <= 2
    assert len([h for h in gold if h["token"] in ARYABHATIYA_1_3A_NUMERALS]) >= 2


# ---------------------------------------------------------------- involutions
def test_atbash_involution_and_ends():
    assert len(ATBASH_ALPHABET) == 50
    assert ATBASH_MAP["a"] == "kṣa" and ATBASH_MAP["ā"] == "ha"
    letters = ["ka", "e", "ī", "la", "hrīṃ"]
    at = REGISTRY["atbash"]
    assert at.decode(at.encode(letters)) == letters


def test_viparita_and_varga_reversal_round_trip():
    v, g = REGISTRY["viparita"], REGISTRY["varga_reversal"]
    s = ["ka", "kha", "ga", "ṅa", "pa", "ya"]
    assert v.decode(v.encode(s)) == s and v.encode(s) == s[::-1]
    assert g.encode(s) == ["kha", "ka", "gha", "ṅa", "pha", "ya"]
    assert g.decode(g.encode(s)) == s


def test_attestation_scanners_positive_and_generic_negative():
    v, sp, ut = REGISTRY["viparita"], REGISTRY["samputa"], REGISTRY["utkilana"]
    assert v.scan("viparītākṣaraṃ mantraṃ likhet")
    assert not v.scan("viparītaṃ phalaṃ bhavati")          # no letter / mantra context
    assert sp.scan("saṃpuṭitaṃ mantraṃ japet")
    assert not sp.scan("ratnasaṃpuṭe mantraṃ nidhāya")       # gem casket sense excluded
    assert ut.scan("utkīlanaṃ kuryāt")
    assert not ut.scan("devadattaḥ grāmaṃ gacchati")


def test_ordinal_position():
    o = REGISTRY["ordinal_position"]
    assert o.decode(["x", "y", "z"]) == "aāi"


# ---------------------------------------------------------------- mantroddhāra
def _codebook():
    # synthetic codebook (the registry's own example: ka-e-ī-la = kāmadeva, indu, māyā, indra)
    return Codebook.from_tables({
        "trad_a": {"kāmadeva": "ka", "indu": "e", "māyā": "ī", "indra": "la"},
        "trad_b": {"kāmadeva": "ka", "indra": "la", "candra": "e"},
    })


def test_mantroddhara_decode_and_round_trip():
    m = REGISTRY["mantroddhara"]
    cb = _codebook()
    assert m.decode("kāmadeva indu māyā indra", cb) == ["ka", "e", "ī", "la"]
    inv = {"ka": "kāmadeva", "e": "indu", "ī": "māyā", "la": "indra"}
    letters = ["ka", "e", "ī", "la"]
    assert m.decode(m.encode(letters, inv), cb) == letters
    assert cb.trunk["kāmadeva"]["family_count"] == 2


def test_mantroddhara_negative_plain_text():
    m = REGISTRY["mantroddhara"]
    assert m.decode(AGNI_PURANA_342_33_39, _codebook()) == []
