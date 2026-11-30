"""Interface and registry checks: every module follows the common interface, and
METHODS.md lists all 34 registered methods. The 13 methods that had no corpus scanner before
(12 listed for this release plus varga_element_constraint) now have toolkit
scanners and must be listed as such."""
import os
import re

import pytest

from sanskrit_mantra_codes.methods import REGISTRY

HERE = os.path.dirname(os.path.abspath(__file__))
METHODS_MD = os.path.join(HERE, "..", "METHODS.md")

# The 34 keys of the toolkit's method registry (2026-11-22). The engine registry adds 3 (see data/cipher_methods.csv).
REGISTERED = {
    "mantroddhara", "bhutasamkhya", "bija_compound", "dhatu", "mithuna", "atbash", "herb_cipher",
    "utkilana", "samputa", "viparita", "katapayadi", "ordinal_position", "varga_reversal",
    "positional_grid", "asva_krama_traversal", "phonetic_equivalence",
    "varga_to_ushma_transformation", "adhomukha_orientation", "color_element_constraint",
    "pigment_target_doshic", "bhutalipi", "varada_semantic", "varga_element_constraint",
    "acrostic_extraction", "vyatyasta_krama", "grathana_interleave", "vidarbha_interleave",
    "rodhana_enclose", "yoga_pallava_affix", "citrabandha_traversal",
    "niyama_constrained_alphabet", "cyuta_datta_edit", "aryabhata_alphanumeral",
    "circulant_rotation",
}
NEW_SCANNERS = {
    "adhomukha_orientation", "asva_krama_traversal", "bija_compound", "color_element_constraint",
    "herb_cipher", "mithuna", "ordinal_position", "phonetic_equivalence", "pigment_target_doshic",
    "positional_grid", "varada_semantic", "varga_to_ushma_transformation", "varga_element_constraint",
}


def test_registry_count():
    assert len(REGISTERED) == 34
    assert len(NEW_SCANNERS) == 13


def test_modules_are_registered_methods():
    assert set(REGISTRY) <= REGISTERED


@pytest.mark.parametrize("key", sorted(REGISTRY))
def test_common_interface(key):
    m = REGISTRY[key]
    assert m.KEY == key
    assert isinstance(m.NAME, str) and m.NAME
    assert m.__doc__ and len(m.__doc__) > 100, "docstring must cite the defining source"
    for attr in ("encode", "decode", "scan", "HAS_SCANNER"):
        assert hasattr(m, attr)
    assert bool(m.HAS_SCANNER) == (m.scan is not None)


def test_d2_scanners_present():
    for key in NEW_SCANNERS:
        assert key in REGISTRY and REGISTRY[key].HAS_SCANNER, key


def test_methods_md_lists_all_34_and_d2():
    text = open(METHODS_MD, encoding="utf-8").read()
    rows = {}
    for line in text.splitlines():
        m = re.match(r"\|\s*`([a-z_]+)`\s*\|([^|]*)\|([^|]*)\|", line)
        if m:
            rows[m.group(1)] = (m.group(2).strip().lower(), m.group(3).strip().lower())
    assert set(rows) == REGISTERED
    for key in NEW_SCANNERS:
        assert "release scanner" in rows[key][1], f"{key} must be listed with its release scanner"
