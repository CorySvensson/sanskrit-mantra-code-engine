"""Saṃpuṭa, bīja envelope (registry key: samputa).

Definition (registry): prepend bīja A and append bīja B around the mantra or name;
Devīrahasya Paṭala 9 gives per-deity envelopes; the technique is pan-tantric. Also listed
among the six yojanā (Śāradātilaka v.136-140).

`encode`/`decode` are the definitional operations (toolkit, trivial). The per-deity
envelope table is data and is not shipped here. `scan` is the ported attestation census
(an earlier census script): saṃpuṭa named in a letter or mantra
context, gem-casket sense excluded.
"""
from ..scanners.attestation import census_scan

KEY = "samputa"
NAME = "Saṃpuṭa (bīja-envelope encasing)"
HAS_SCANNER = True


def encode(core, a, b=None):
    b = a if b is None else b
    return f"{a} {core} {b}"


def decode(s, a, b=None):
    """Strip the envelope bījas a ... b. Returns None if the envelope is absent."""
    b = a if b is None else b
    s = s.strip()
    if s.startswith(a) and s.endswith(b) and len(s) > len(a) + len(b):
        return s[len(a):len(s) - len(b)].strip()
    return None


def scan(text):
    return census_scan(text, "samputa", method_key=KEY)
