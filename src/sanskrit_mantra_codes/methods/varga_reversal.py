"""Varga reversal, intra-class pairwise swap (registry key: varga_reversal).

Definition: inside each stop class the unaspirated and aspirated letters swap
(ka <-> kha, ga <-> gha; the nasal stays). Attested in the nyāsa
ordering of the Prāṇatoṣiṇī, citing the Śāradātilaka.

Ported from an earlier scanner (_VARGAS / _VR). An involution: encode == decode.
`scan` is the attestation census pattern (an earlier census script).
"""
from ..scanners.attestation import census_scan

KEY = "varga_reversal"
NAME = "Varga-Reversal (intra-class pairwise)"
HAS_SCANNER = True

_VARGAS = [('ka', 'kha', 'ga', 'gha', 'ṅa'), ('ca', 'cha', 'ja', 'jha', 'ña'),
           ('ṭa', 'ṭha', 'ḍa', 'ḍha', 'ṇa'), ('ta', 'tha', 'da', 'dha', 'na'),
           ('pa', 'pha', 'ba', 'bha', 'ma')]
VR = {}
for g in _VARGAS:
    VR[g[0]], VR[g[1]] = g[1], g[0]
    VR[g[2]], VR[g[3]] = g[3], g[2]
    VR[g[4]] = g[4]


def encode(letters):
    return [VR.get(x, x) for x in letters]


decode = encode


def scan(text):
    return census_scan(text, "varga_reversal", method_key=KEY)
