"""Viparīta, reversed order (registry key: viparita).

Definition: the mantra's letters are written in reverse order (Devīrahasya / Uddhārakośa,
citing the Vāmakeśvara-, Uḍḍāmara- and Rudrayāmala-tantras; registry source_refs).

Ported from an earlier scanner (whole-sequence reversal of the letter tokens) and the
attestation pattern of an earlier scanner script (`scan`).
Reversal is an involution: encode and decode are the same function.
`scan` finds lines that NAME the operation in a letter or mantra context. It does not find
covert reversed strings; the method names are also ordinary words ("opposite").
"""
from ..scanners.attestation import census_scan

KEY = "viparita"
NAME = "Viparīta (reversed-order transposition)"
HAS_SCANNER = True


def encode(letters):
    return list(reversed(list(letters)))


decode = encode


def scan(text):
    return census_scan(text, "viparita", method_key=KEY)
