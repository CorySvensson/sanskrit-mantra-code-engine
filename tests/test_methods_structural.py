"""Structural methods: circulant rotation, the yojanā combinators, citrabandha, niyama,
cyuta/datta, acrostic, vyatyasta. Positive controls (planted synthetic instance found),
shuffle negatives, round trips, and GRETIL negatives / golden attestations."""
import random

from sanskrit_mantra_codes.methods import REGISTRY
from sanskrit_mantra_codes.scanners.corpus import shuffle_text
from snippets import AGNI_PURANA_342_33_39

R = REGISTRY
STREAM = ["circulant_rotation", "grathana_interleave", "vidarbha_interleave", "rodhana_enclose",
          "citrabandha_traversal", "niyama_constrained_alphabet"]


def null_hits(key, text, reps=30, mode="syllables"):
    """Total hits over `reps` syllable-shuffled copies (the project null model)."""
    rng = random.Random(7)
    return sum(len(R[key].scan(shuffle_text(text, rng, mode))) for _ in range(reps))


def test_gretil_negative_for_stream_scanners():
    for key in STREAM + ["vyatyasta_krama"]:
        assert R[key].scan(AGNI_PURANA_342_33_39) == [], key


# ---------------------------------------------------------------- circulant
CIRC = "śivāyanama maśivāyana namaśivāya yanamaśivā vāyanamaśi"


def test_circulant_positive():
    h = R["circulant_rotation"].scan(CIRC)
    assert h and h[0]["n"] == 5 and len(h[0]["rotations"]) == 5


def test_circulant_japa_refrain_negative():
    assert R["circulant_rotation"].scan("\n".join(["oṃ namaḥ śivāya"] * 10)) == []


def test_circulant_shuffle_negative():
    assert null_hits("circulant_rotation", CIRC) <= 3


def test_circulant_round_trip():
    c = R["circulant_rotation"]
    rots = c.encode("namaḥśivāya")
    assert len(rots) == 5
    assert len({c.decode(r) for r in rots}) == 1
    assert c.scan(" ".join(rots[:4]))


# ---------------------------------------------------------------- grathana / vidarbha / rodhana
def test_grathana_positive_negative_round_trip():
    g = R["grathana_interleave"]
    units = g.encode("oṃ", "tatsaviturvareṇyaṃ")
    text = " ".join(units)
    h = g.scan(text)
    assert h and h[0]["fixed"] == "oṃ" and h[0]["name_stream"] == "tatsaviturvareṇyaṃ"
    assert g.decode(units) == "tatsaviturvareṇyaṃ"
    assert null_hits("grathana_interleave", text) <= 3


def test_vidarbha_positive_negative_round_trip():
    v = R["vidarbha_interleave"]
    units = v.encode(("hrīṃ", "śrīṃ"), "devadattasya")
    text = " ".join(units)
    h = v.scan(text)
    assert h and h[0]["fixed"] == "hrīṃ śrīṃ"
    assert v.decode(units) == "devadattasya"
    assert null_hits("vidarbha_interleave", text) <= 3


def test_rodhana_positive_negative_round_trip():
    r = R["rodhana_enclose"]
    text = "atha hrīṃ deva hrīṃ datta hrīṃ iti likhet"     # project control (synthetic)
    h = r.scan(text)
    assert h and h[0]["seg1"] == "deva" and h[0]["seg2"] == "datta"
    units = r.encode("hrīṃ", "devadatta")
    assert r.decode(units, "hrīṃ") == "devadatta"
    assert r.scan(" ".join(units))
    assert null_hits("rodhana_enclose", text) <= 6
    # a periodic litany is grathana, not rodhana
    assert r.scan(" ".join(["hrīṃ deva"] * 6)) == []


def test_yoga_pallava_round_trip_and_attestation():
    y = R["yoga_pallava_affix"]
    assert y.decode(y.encode("oṃ namaḥ", "devadatta", "yoga"), "oṃ namaḥ") == "devadatta"
    assert y.decode(y.encode("svāhā", "devadatta", "pallava"), "svāhā") == "devadatta"
    assert y.scan("nāmādau mantraṃ yojayet")
    assert y.scan(AGNI_PURANA_342_33_39) == []


def test_samputa_utkilana_round_trip():
    s, u = R["samputa"], R["utkilana"]
    assert s.decode(s.encode("devadatta", "hrīṃ"), "hrīṃ") == "devadatta"
    assert s.decode("devadatta", "hrīṃ") is None
    assert u.decode(u.encode("oṃ namaḥ śivāya", "hrīṃ", "klīṃ"), "hrīṃ", "klīṃ") == "oṃ namaḥ śivāya"


# ---------------------------------------------------------------- citrabandha
GOMU = "karamalatapasana karimalitapisani karamalatapasana karimalitapisani ||"
_A = [["sa", "ka", "ra", "ma"], ["ka", "la", "ta", "pa"], ["ra", "ta", "na", "va"], ["ma", "pa", "va", "ha"]]
SARVATO = " ".join("".join(row + row[::-1]) for row in _A) + " ||"
_H = [["sa", "ka", "ra", "ma", "ga", "ja", "da", "ba"], ["ka", "la", "ta", "pa", "gi", "ji", "di", "bi"],
      ["ra", "ta", "na", "va", "gu", "ju", "du", "bu"], ["ma", "pa", "va", "ha", "ge", "je", "de", "be"]]
ARDHA = " ".join("".join(r) for r in _H) + " ||"


def test_citrabandha_positives():
    c = R["citrabandha_traversal"]
    assert c.scan(GOMU)[0]["kind"] == "gomutrika"
    assert c.scan(SARVATO)[0]["kind"] == "sarvatobhadra"
    assert c.scan(ARDHA)[0]["kind"] == "ardhabhrama"


def test_citrabandha_shuffle_negative():
    c = R["citrabandha_traversal"]
    rng = random.Random(11)
    for text in (GOMU, SARVATO, ARDHA):
        n = sum(len(c.scan(text, rng=rng)) for _ in range(30))
        assert n <= 1


def test_citrabandha_gretil_attestation_golden():
    # Agni Purana 342.038ab names the gomutrika figure (GRETIL)
    h = R["citrabandha_traversal"].scan(AGNI_PURANA_342_33_39, with_attestation=True)
    assert [(x["kind"], x["match"], x["line_start"]) for x in h] == [("citrabandha", "gomūtrik", 6)]


def test_citrabandha_decode_layout():
    rows = R["citrabandha_traversal"].decode(["x"] * 32)
    assert len(rows) == 4 and all(len(r) == 8 for r in rows)


# ---------------------------------------------------------------- niyama
def test_niyama_positives_and_negative():
    n = R["niyama_constrained_alphabet"]
    pal = n.scan("kalaramamaralaka | devadattaḥ paṭhati śāstram ||")
    assert pal and "palindrome" in pal[0]["kind"]
    inv = n.scan("nanamāmanune manomānamanūnam nanamāmanune manomānamanūnam ||")
    assert inv and "inventory<=3" in inv[0]["kind"]
    assert n.decode("nanamāmanune") == ["m", "n"]
    rng = random.Random(3)
    shuffled = [n.scan(shuffle_text("kalaramamaralaka | devadattaḥ paṭhati śāstram ||", rng))
                for _ in range(30)]
    assert sum(1 for s in shuffled if s) <= 2


# ---------------------------------------------------------------- cyuta / datta
def test_cyuta_datta_neighbours():
    c = R["cyuta_datta_edit"]
    nb = c.neighbours("rāma")
    assert "rāmā" in nb and "rma" in nb and "krāma" in nb       # replace, drop, add
    assert c.decode("rāma", lexicon={"kāma", "rāga", "dharma"}) == ["kāma", "rāga"]
    assert c.scan("cyutākṣaraṃ ślokaṃ paṭhet")
    assert c.scan(AGNI_PURANA_342_33_39) == []


# ---------------------------------------------------------------- acrostic
FILLERS = ["devadattaḥ paṭhati", "grāmaṃ gacchati sadā", "pustakaṃ likhati ca", "jalaṃ pibati naraḥ",
           "vanaṃ paśyati muniḥ"]
OTHER = ["ka", "ga", "ja", "ḍa", "ta", "da", "pa", "ba", "ra", "la", "va", "sa", "ha", "ku", "gu",
         "ju", "tu", "du", "pu", "bu"]


def _acrostic_text():
    target = ["na", "maḥ", "śi", "vā", "ya"] * 4 + OTHER
    fill = [FILLERS[i % len(FILLERS)] for i in range(len(target))]
    return R["acrostic_extraction"].encode(target, fill), target


def test_acrostic_positive_and_round_trip():
    a = R["acrostic_extraction"]
    text, target = _acrostic_text()
    assert a.decode(text) == "".join(target)
    res = a.scan(text, n_shuffle=30, seed=1)
    assert res and res[0]["positive"] and res[0]["hits"] >= 4


def test_acrostic_shuffle_negative():
    a = R["acrostic_extraction"]
    text, _ = _acrostic_text()
    units = [u for u in text.split("||") if u.strip()]
    random.Random(5).shuffle(units)
    res = a.scan(" || ".join(units) + " ||", n_shuffle=30, seed=1)
    assert res and not res[0]["positive"]


def test_acrostic_short_text_not_scored():
    assert R["acrostic_extraction"].scan(AGNI_PURANA_342_33_39) == []


# ---------------------------------------------------------------- vyatyasta
PLAIN = ["śa", "ṅka", "ra", "pā", "da", "yu", "ga", "la"]
LEX = {"śaṅkara", "pāda", "yugala"}


def test_vyatyasta_involution():
    v = R["vyatyasta_krama"]
    s = v.encode(PLAIN)
    assert s != PLAIN and v.decode(s) == PLAIN
    assert v.encode(PLAIN + ["x"]) [-1] == "x"         # ragged tail left as is


def test_vyatyasta_positive_with_lexicon():
    v = R["vyatyasta_krama"]
    scrambled = " ".join(v.encode(PLAIN))
    h = v.scan(scrambled, lexicon=LEX)
    assert h and h[0]["transform"] == "transpose8" and h[0]["after_cov"] == 1.0


def test_vyatyasta_plaintext_negative():
    v = R["vyatyasta_krama"]
    assert v.scan(" ".join(PLAIN), lexicon=LEX) == []


def test_bhutalipi_is_attestation_only():
    b = R["bhutalipi"]
    assert b.encode is None and b.decode is None
    assert b.scan("bhūtalipiṃ pravakṣyāmi")
