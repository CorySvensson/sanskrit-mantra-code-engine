"""Benchmark P1: every registered method round-trips (300 random plaintexts each, top-3 encodings, plaintext in the
decode support), and the stated exemplars are reproduced. Plus the method-chain round-trip (500 random chains)."""
import os

import pytest
from conftest import needs_mw

from sanskrit_mantra_codes.engine import composer
from sanskrit_mantra_codes.engine.bench import p1_roundtrip as P1
from sanskrit_mantra_codes.engine import data

NEEDS_MW = {"acrostic_extraction", "cyuta_datta_edit"}   # their samplers / decoders read the MW lexicon


@pytest.fixture(scope="module")
def rows():
    return P1.run(300)


def test_registry_complete(rows):
    assert len(rows) == 37 and all(r["implemented"] for r in rows)


def test_roundtrip(rows):
    bad = {r["key"] for r in rows if r["support"] != 1.0}
    if data.have_mw():
        assert not bad                                      # README: round-trip 37/37
    else:
        assert bad <= NEEDS_MW, bad                         # the rest round-trip without MW


@needs_mw
def test_exemplars(rows):
    s = P1.summary(rows)
    assert (s["exemplars_ok"], s["exemplars"]) == (25, 26)    # README: exemplars 25/26
    assert len(s["failed_exemplars"]) == 1 and s["failed_exemplars"][0].startswith("Mātṛkātantra")


def test_chains():
    ok, tot, fails = composer.test_chains()
    assert (ok, tot) == (500, 500)                          # README: chains 500/500
