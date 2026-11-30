"""Suitability tool: values checked against the project study tool on the same inputs
(study/tools/mantra_suitability.py, run 2026-11-22)."""
import pytest

from sanskrit_mantra_codes import suitability as S


def test_parity_devadatta_namah_sivaya():
    r = S.check("devadatta", "namaḥ śivāya")
    assert r["mantra_letters"] == ["ś", "i", "v", "ā", "y", "a"]       # namaḥ excluded
    assert (r["four_cells"]["first"], r["four_cells"]["last"]) == ("siddha", "ari")
    assert (r["sum_rule"]["total"], r["sum_rule"]["class"]) == (15, "susiddha")
    assert (r["twelve_spokes"]["first"], r["twelve_spokes"]["last"]) == ("siddha", "ripu (ari)")
    assert r["four_cells"]["verdict"].startswith("reject")


def test_parity_rama_bija():
    r = S.check("rāma", "oṃ hrīṃ klīṃ")
    assert (r["four_cells"]["first"], r["four_cells"]["last"]) == ("susiddha", "sādhya")
    assert r["sum_rule"]["class"] == "sādhya"
    assert r["twelve_spokes"]["first"] == "mitra (susiddha)"


def test_neuter_vowels_excluded():
    assert S.letters("kṛṣṇa") == ["k", "ṣ", "ṇ", "a"]


def test_bad_input():
    with pytest.raises(ValueError):
        S.check("123", "456")
