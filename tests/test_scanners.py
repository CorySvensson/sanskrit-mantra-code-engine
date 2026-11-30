"""Corpus-level scanners: injunction detector, presence screen, block census, attestation,
corpus driver."""
import random

from sanskrit_mantra_codes.methods import REGISTRY
from sanskrit_mantra_codes.scanners import block_census, corpus, injunction, presence
from snippets import AGNI_PURANA_342_33_39, NARADAPURANA_PROHIBITION, TANTRALOKA_22_32


# ---------------------------------------------------------------- injunction
def test_injunction_gretil_golden():
    # Tantraloka 22.32 "rahasyam na prakasayet": one site, negated optative, not vacuous
    h = injunction.scan(TANTRALOKA_22_32)
    assert [(x["line_start"], x["secret"], x["conceal_kind"], x["conceal"], x["vacuous"]) for x in h] == \
        [(1, "rahasya", "negated_verb", "na prakasayet", False)]


def test_injunction_needs_secret_word():
    assert injunction.scan(NARADAPURANA_PROHIBITION) == []


def test_injunction_sign_inversion_fixed():
    # defect 1: "raktena dadyat" means "he should give with red"; must not count as "do not give"
    assert injunction.scan("rahasyaṃ pūjanaṃ raktena dadyāt arghyaṃ") == []
    # "nau" is the dual pronoun ("told by us two"), not a negative
    assert injunction.scan("guhyaṃ jñānam iti nau kathitaṃ sarvam") == []


def test_injunction_gerundive_and_vacuous_flag():
    h = injunction.scan("idaṃ śāstraṃ gopanīyaṃ prayatnataḥ")
    assert h and h[0]["conceal_kind"] == "gerundive" and h[0]["vacuous"]


def test_injunction_shuffle_negative():
    # the conjunction needs SECRET and CONCEAL within the window; spreading the two lines
    # far apart (line shuffle in a long plain text) removes the site
    filler = [AGNI_PURANA_342_33_39.splitlines()[i % 7] for i in range(40)]
    text = "\n".join(filler[:20] + TANTRALOKA_22_32.splitlines()[:1] + filler[20:] +
                     ["ity uktaṃ na prakāśayet"])
    assert len(injunction.scan(text)) == 0


# ---------------------------------------------------------------- presence screen
META = ("atha mantroddhāraṃ vakṣye bījaṃ varṇaṃ akṣaraṃ mātṛkā nyāsaṃ kūṭaṃ saṅketaṃ guptaṃ "
        "rahasyaṃ uddhāraḥ kīlakaṃ saṃpuṭaṃ viparītaṃ bindu lipiḥ ") * 3
PLAIN = ("devadattaḥ grāmaṃ gacchati pustakaṃ paṭhati jalaṃ pibati vanaṃ paśyati "
         "phalaṃ khādati mārgaṃ vadati sūtraṃ likhati ") * 3


def test_presence_features_positive_negative():
    fm, fp = presence.presence_features(META), presence.presence_features(PLAIN)
    assert fm["meta_density"] > 10 * max(fp["meta_density"], 1)
    assert presence.presence_features("too short") is None


def test_presence_screen_flags_outlier():
    texts = {f"plain{i}": PLAIN for i in range(6)}
    texts["meta"] = META
    res = presence.screen(texts)
    assert res["meta"]["score"] > max(v["score"] for k, v in res.items() if k != "meta")


def test_presence_vocabulary_is_shuffle_invariant():
    # documented property (an earlier census script): vocabulary features do not change under a word
    # shuffle; only the varga-walk feature is structural
    w = META.split()
    random.Random(1).shuffle(w)
    a, b = presence.presence_features(META), presence.presence_features(" ".join(w))
    assert a["meta_density"] == b["meta_density"]


# ---------------------------------------------------------------- block census
def test_block_census_classes():
    block_census.set_lexicon(["niyama", "vidarbha", "bandha", "bhavati", "sthāna", "svara",
                              "vyañjana", "pratiloma", "anuloma", "śabda", "artha", "prasiddha",
                              "vastu", "abhidhīyate", "cakra", "abja", "daṇḍa", "muraja", "gomūtrikā"])
    counts, recs = block_census.census("kalaramamaralaka | devadattaḥ paṭhati śāstram ||")
    assert counts.get("CONSTRAINED") == 1
    counts, recs = block_census.census("oṃ hrīṃ klīṃ hsauḥ namaḥ svāhā ||")
    assert counts.get("MANTRA") == 1
    counts, _ = block_census.census(AGNI_PURANA_342_33_39)
    assert "CONSTRAINED" not in counts
    block_census.set_lexicon([])


# ---------------------------------------------------------------- corpus driver
def test_corpus_driver_real_vs_null():
    texts = {"planted": "śivāyanama maśivāyana namaśivāya yanamaśivā vāyanamaśi",
             "plain": AGNI_PURANA_342_33_39}
    res = corpus.run(texts, REGISTRY["circulant_rotation"].scan, null_reps=5, seed=1)
    assert res["real"] == 1 and res["per_text"]["plain"]["hits"] == 0
    assert max(res["null"]) == 0


def test_corpus_driver_is_deterministic():
    texts = {"a": AGNI_PURANA_342_33_39}
    f = REGISTRY["niyama_constrained_alphabet"].scan
    assert corpus.run(texts, f, 3, 9) == corpus.run(texts, f, 3, 9)
