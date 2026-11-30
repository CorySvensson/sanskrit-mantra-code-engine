"""Bhūtalipi, positional permutation in nine groups (registry key: bhutalipi).

Definition (registry): Siddhasārasvata tantra via the Śrīvidyārṇava; the letters are read
from nine groups in a fixed positional order (last, first, second, penultimate, third).

Not ported as a decoder. The project's decode.py declines to script it without the exact
source table ("implementing them from memory would silently corrupt the exhaustive sweep"),
and the group table is in a source whose e-text may not be republished. What is shipped is
the attestation census (an earlier census script): lines that name
bhūtalipi. Status in METHODS.md: scanner = attestation only; decoder = gap.
"""
from ..scanners.attestation import census_scan

KEY = "bhutalipi"
NAME = "Bhūtalipi (positional-permutation, 9-group)"
HAS_SCANNER = True
encode = None
decode = None


def scan(text):
    return census_scan(text, "bhutalipi", method_key=KEY)
