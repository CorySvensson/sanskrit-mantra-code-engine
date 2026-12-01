"""Bhūtalipi, positional permutation in nine groups (registry key: bhutalipi).

Definition (registry): Siddhasārasvata tantra via the Śrīvidyārṇava; the letters are read
from nine groups in a fixed positional order (last, first, second, penultimate, third).

This toolkit module holds only the attestation census (lines that name bhūtalipi). The encode / decode
pair is in the engine (`sanskrit_mantra_codes.engine.methods`, class Bhutalipi), which follows the
Śrīvidyārṇava 3.3-3.6 (Muktabodha M00217 L5003-5013): 42 letters in nine groups (5, 4, 5, the five stop
groups, 3), with the letters of each of the five stop groups reordered "last, first, second, penultimate,
third" (variant A).
"""
from ..scanners.attestation import census_scan

KEY = "bhutalipi"
NAME = "Bhūtalipi (positional-permutation, 9-group)"
HAS_SCANNER = True
encode = None
decode = None


def scan(text):
    return census_scan(text, "bhutalipi", method_key=KEY)
