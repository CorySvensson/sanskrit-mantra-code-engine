"""'X-ānta' = the letter after X (Padoux 1978: 72 n. 3; Kovalevskaya 2020: 69, 72).
Cases from commentators' own glosses: Bhāskararāya on Vāmakeśvarīmata 1.82 (śāntānta = sa), the Jayadrathayāmala
mālāmantra ṭīkā (varuṇa = va, its end śa), Kṣemarāja on Netra Tantra 6.34 (sānta = ha)."""
from sanskrit_mantra_codes.engine import decoder as D


def _top(tok):
    r = D.anta_shift(tok, D.index())
    return max(r, key=r.get) if r else None


def test_next_letter():
    assert _top("sānta") == "ha"
    assert _top("varuṇānta") == "śa"


def test_end_of_end():
    assert _top("śāntānta") == "sa"


def test_ordinary_words_left_alone():
    for w in ("ananta", "vasanta", "kṛtānta"):
        assert D.anta_shift(w, D.index()) is None


def test_flag_off_by_default():
    assert D.ANTA is False


def test_family_key_lakshmitantra():
    """The Pāñcarātra family key (Jayākhya 6 / Lakṣmītantra 25) is used only when asked for."""
    from sanskrit_mantra_codes.engine import keys as K
    assert 101 not in {r[0] for r in K.traditions()}
    D.KEY_FAMILY = "pancaratra"
    try:
        assert 0 < len(D.index()) < len(D._index(frozenset(), None))
    finally:
        D.KEY_FAMILY = None
