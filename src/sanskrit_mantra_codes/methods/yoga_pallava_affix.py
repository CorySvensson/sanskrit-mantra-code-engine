"""Yoga / Pallava, prefix and suffix (registry key: yoga_pallava_affix).

Definition (registry): yoga = MANTRA + NAME; pallava = NAME + MANTRA. Tantrarāja v.72;
Śāradātilaka v.136 list; Kubjikāmata 4.32.

These layouts are the ordinary surface form of a mantra with a name, so there is no covert
signature by construction (an earlier census script). The scanner is the
ported attestation grep: lines that name or instruct the operation.
`encode`/`decode` are the definitional string operations (toolkit, trivial).
"""
from ..scanners.attestation import attest_scan

KEY = "yoga_pallava_affix"
NAME = "Yoga / Pallava (prefix / suffix)"
HAS_SCANNER = True


def encode(mantra, name, mode="yoga"):
    if mode == "yoga":
        return f"{mantra} {name}"
    if mode == "pallava":
        return f"{name} {mantra}"
    raise ValueError("mode must be 'yoga' or 'pallava'")


def decode(s, mantra):
    """Strip the known mantra from the head (yoga) or tail (pallava); return the residue."""
    s = s.strip()
    if s.startswith(mantra):
        return s[len(mantra):].strip()
    if s.endswith(mantra):
        return s[:-len(mantra)].strip()
    return None


def scan(text):
    return attest_scan(text, kinds={"yoga_pallava"}, method_key=KEY)
