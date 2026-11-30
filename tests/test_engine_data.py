"""The release dataset loads and the loader explains what is missing."""
import pytest

from sanskrit_mantra_codes.engine import data, keys as K, gold as Gd


def test_tables_load():
    assert len(data.traditions()) == 97          # v0.1.1's 94 common-pool tables + 3 family keys (v0.2)
    assert len(data.cipher_entries()) == 10665
    assert len(K.traditions()) == 94              # the common pool leaves the family keys out
    assert {r[0] for r in K.traditions(family="pancaratra")} == {101, 102}
    assert len(data.method_keys()) == 37
    assert len(data.codeword_cribs()) == 72   # v0.1.1: one inferred row withheld
    assert data.known_constants()["314159"] == "pi to 6 digits"


def test_key_store():
    vbk = K.tradition_table(82)            # the Tantrābhidhāna index (sūcīpatra); called "Varṇabījakośa" in v0.1 by mistake
    assert vbk and all(isinstance(v, dict) for v in vbk.values())
    assert len(K.pooled_term_index()) > 1000


def test_gold_frozen():
    g = Gd.gold_v1()
    assert len(g["items"]) == 144
    assert {i["set"] for i in g["items"]} == {"A", "B", "C"}
    assert len(Gd.gold_items(use_errata=True)) == 143       # one item dropped by the errata
    assert len(Gd.holdout("v3")["split"]["final"]) == 52


def test_missing_mw_message(monkeypatch, tmp_path):
    monkeypatch.setenv("SMC_MW", str(tmp_path))
    data.mw_headwords_raw.cache_clear()
    try:
        with pytest.raises(data.MissingData, match="fetch_mw"):
            data.mw_headwords_raw()
    finally:
        data.mw_headwords_raw.cache_clear()
