"""Utkīlana / niṣkīlana, un-sealing (registry key: utkilana).

Definition (registry): a mantra sealed with a kīlaka is "un-sealed" by prepending and/or
appending stated bījas and reciting a stated number of times (Devīrahasya Paṭala 5 and 14).
The per-mantra operation table is data and is not shipped. `encode` applies a given
prefix/suffix (toolkit, trivial); `decode` removes them again.

`scan` is the ported attestation census (utkīl / niṣkīl are specific terms, no context
requirement). Source: an earlier scanner script.
"""
from ..scanners.attestation import census_scan

KEY = "utkilana"
NAME = "Utkīlana / Niṣkīlana (un-sealing)"
HAS_SCANNER = True


def encode(mantra, prefix="", suffix=""):
    return " ".join(x for x in (prefix, mantra, suffix) if x)


def decode(s, prefix="", suffix=""):
    """Remove a given prefix and/or suffix. Returns None if either is absent."""
    s = s.strip()
    if prefix:
        if not s.startswith(prefix):
            return None
        s = s[len(prefix):].strip()
    if suffix:
        if not s.endswith(suffix):
            return None
        s = s[:-len(suffix)].strip()
    return s


def scan(text):
    return census_scan(text, "utkilana", method_key=KEY)
