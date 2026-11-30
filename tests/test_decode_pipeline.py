"""Decode pipeline (port of an earlier scanner script).

Golden fixture note (bhūtasaṃkhyā format, recorded as required):
  The earlier golden test failed on
  the `bhutasamkhya` key only. The context-aware lookup added `candidates`, `note`
  and `ambiguous` to each record. Before any fixture was touched, the run was diffed: the
  values are unchanged (vahni = 3, śiva = 11, prāṇa = 5; single candidate, not ambiguous)
  and every other layer matched. The project fixture's bhutasamkhya list was then rewritten
  to the new format, nothing else. The KA passage comes from a restricted source, so it is
  not used here.
  This toolkit's own golden (tests/golden/gretil_decode.json) was generated once from the
  ported pipeline on GRETIL snippets with the synthetic codebook below, after the port was
  shown to give byte-identical decode_verse and per-tradition output to the original decoder on
  four passages with the full codebook. It already uses the
  new bhūtasaṃkhyā record format. Regenerate only after a reviewed, intentional change:
      SMC_BLESS=1 pytest tests/test_decode_pipeline.py
"""
import json
import os

import pytest

from sanskrit_mantra_codes.decode import Codebook, MWDict, decode_verse, decode_verse_per_tradition, \
    format_verse_md, parse_verses
from snippets import AGNI_PURANA_342_33_39, ARYABHATIYA_1_3A

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURE = os.path.join(HERE, "golden", "gretil_decode.json")
KEYS = ["consensus_letters", "trunk_letters", "atbash_letters", "katapayadi",
        "katapayadi_reversed", "bhutasamkhya", "dhatu", "herb", "mithuna",
        "bija", "active_layers", "family_sequences", "consensus_hits",
        "trunk_hits", "word_count", "viparita_letters", "vargarev_letters"]

# Synthetic codebook and lexicon (made up for the test; not project data).
TABLES = {
    "syn_a": {"bandha": "ba", "cakra": "ka", "gomūtrikā": "ga", "ravi": "ra", "śaśi": "śa", "svara": "sa"},
    "syn_b": {"bandha": "ba", "cakra": "ka", "vidarbha": "va", "ravi": "ra"},
    "syn_c": {"cakra": "ka", "ravi": "ra", "daṇḍa": "da"},
    "dhatu": {"svara": "a"},
    "mithuna": {"cakra": "ī"},
}
LEX = ["bara", "baka", "kara", "raka", "bandha", "cakra", "ravi", "śaśi", "niyama", "svara", "kava", "sara"]


def _pipeline():
    return Codebook.from_tables(TABLES), MWDict(LEX, {"kara": "hand", "cakra": "wheel"})


def _project(d):
    p = {k: d.get(k) for k in KEYS}
    p["_mw_word_count"] = len(d.get("consensus_mw_words", []))
    p["_checksum_count"] = len(d.get("checksums", []))
    return p


def test_decode_golden_gretil():
    cb, mw = _pipeline()
    cur = {"AB_1.3a": _project(decode_verse(ARYABHATIYA_1_3A, cb, mw)),
           "AP_342.33-39": _project(decode_verse(AGNI_PURANA_342_33_39, cb, mw))}
    if os.environ.get("SMC_BLESS"):
        os.makedirs(os.path.dirname(FIXTURE), exist_ok=True)
        with open(FIXTURE, "w", encoding="utf-8") as fh:
            json.dump(cur, fh, ensure_ascii=False, indent=2, sort_keys=True)
        pytest.skip("fixture blessed")
    gold = json.load(open(FIXTURE, encoding="utf-8"))
    assert json.loads(json.dumps(cur, ensure_ascii=False, sort_keys=True)) == gold


def test_bhutasamkhya_layer_uses_new_format():
    cb, mw = _pipeline()
    r = decode_verse(ARYABHATIYA_1_3A, cb, mw)
    # "yuga-ravi-bha-gaṇās" is one whitespace token; the compound splitter isolates yuga (= 4)
    yuga = [b for b in r["bhutasamkhya"] if b["stem"] == "yuga"]
    assert yuga == [{"stem": "yuga", "number": 4, "candidates": [4], "note": None, "ambiguous": False}]


def test_consensus_trunk_and_structural_layers():
    cb, mw = _pipeline()
    r = decode_verse("cakra bandha ravi", cb, mw)
    assert r["consensus_letters"] == "kabara"
    assert r["trunk_letters"] == "kabara"
    assert r["viparita_letters"] == "rabaka"
    assert r["mithuna"] == "ī"
    assert "mantroddhara" in r["active_layers"] and "trunk_keys" in r["active_layers"]
    words = {m["word"] for m in r["consensus_mw_words"]}
    assert "bara" in words


def test_shuffle_changes_consensus_order_not_letters():
    cb, mw = _pipeline()
    a = decode_verse("cakra bandha ravi", cb, mw)["consensus_letters"]
    b = decode_verse("ravi cakra bandha", cb, mw)["consensus_letters"]
    assert sorted([a[i:i + 2] for i in range(0, 6, 2)]) == sorted([b[i:i + 2] for i in range(0, 6, 2)])
    assert a != b


def test_exclude_family_guard():
    cb = Codebook.from_tables(TABLES, exclude_families={"syn_c"})
    assert "daṇḍa" not in cb.global_map           # removed from the cross-family vote
    assert cb.trad_tables["syn_c"]["daṇḍa"] == "da"  # still queryable per tradition


def test_non_phoneme_letters_do_not_vote():
    cb = Codebook.from_tables({"t1": {"jala": "jala-5"}, "t2": {"jala": "jala-5"}})
    assert "jala" not in cb.consensus


def test_per_tradition_and_markdown():
    cb, mw = _pipeline()
    res = decode_verse_per_tradition("cakra bandha ravi", cb, mw)
    assert res[0]["hits"] == 3
    md = format_verse_md("t", decode_verse("cakra bandha ravi", cb, mw), res)
    assert md.startswith("### t")


def test_parse_verses_gretil_format():
    vs = parse_verses(text=AGNI_PURANA_342_33_39)
    assert vs and all(v["text"] for v in vs)
    assert "gomūtrikāṃ" in " ".join(v["text"] for v in vs)


def _db():
    from sanskrit_mantra_codes.db import default_db
    return os.environ.get("SMC_DB") or default_db()


@pytest.mark.skipif(not _db(), reason="no database: build data/mantra_codes.sqlite with tools/csv_to_sqlite.py or set SMC_DB")
def test_db_adapter_complete_load():
    from sanskrit_mantra_codes.db import load_codebook, load_mwdict
    cb = load_codebook(_db())
    assert cb.traditions and cb.global_map
    mw = load_mwdict(_db())
    r = decode_verse(ARYABHATIYA_1_3A, cb, mw)
    assert any(b["stem"] == "yuga" and b["number"] == 4 for b in r["bhutasamkhya"])
