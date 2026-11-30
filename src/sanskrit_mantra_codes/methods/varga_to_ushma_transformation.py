"""Varga to ūṣma transformation (registry key: varga_to_ushma_transformation).

Definition (registry, Mātṛkācakraviveka khaṇḍa 4 v. 19 with its commentary): an ūṣma letter is
the "release of contraction" of a sparśa varga joined with a semivowel:
pa-varga + va -> ha, ta-varga + la -> sa, ṭa-varga + ra -> ṣa, ca-varga + ya -> śa
(ka-varga resolves directly into ha / kṣa and is not a pair). `encode` / `decode` apply the
table.

D2 scanner, two parts:
  1. Attestation: the census pattern (a varga word within 12 characters of ūṣma), as in
     scanners/attestation.py, kept for continuity.
  2. Triple test: every named ūṣma letter (śakāra, ṣakāra, sakāra, hakāra) with a varga name
     AND a semivowel name (yakāra, rakāra / repha, lakāra, vakāra) within 200 characters.
     A triple is concordant if it is one of the four rule triples. Null: the ūṣma labels are
     permuted among the triple sites (label null), so the test asks whether the specific
     varga + semivowel -> ūṣma pairing is followed more often than chance, given the same
     letters are named in the same places.
Limits: lists of letter names (nyāsa, mātṛkā tables) put many names close together; the label
null controls the base rate but a long letter list can hold an accidental concordant triple.
Character level (unspaced covered).
"""
import re

from ..scanners import sites
from ..scanners.attestation import census_scan
from . import _cooc

KEY = "varga_to_ushma_transformation"
NAME = "Varga→Ūṣma Structural Transformation"
HAS_SCANNER = True

RULE_TABLE = {("p", "v"): "h", ("t", "l"): "s", ("ṭ", "r"): "ṣ", ("c", "y"): "ś"}
RULE = {(v, a, u) for (v, a), u in RULE_TABLE.items()}
VARGA_RE = re.compile(r"(k|c|ṭ|t|p)(?:a|ādi)\s?varg")
SEMI_RE = re.compile(r"(y|r|l|v)akār|(r)eph")
USMA_RE = re.compile(r"(ś|(?<!k)ṣ|s|h)akār")          # (?<!k): kṣakāra is not ṣakāra
W = 200


def encode(usma):
    """ūṣma consonant (h, s, ṣ, ś) -> (varga initial, semivowel) or None."""
    return next(((v, a) for (v, a), u in RULE_TABLE.items() if u == usma), None)


def decode(varga, semivowel):
    """(varga initial, semivowel) -> ūṣma consonant or None."""
    return RULE_TABLE.get((varga, semivowel))


def _triples(f):
    vs = sites.find(f, VARGA_RE, False)
    ss = sites.find(f, SEMI_RE, False)
    out = []
    for p, m in sites.find(f, USMA_RE, False):
        u = m.group(1)
        V = {mm.group(1) for q, mm in vs if abs(q - p) <= W}
        A = {(mm.group(1) or mm.group(2)) for q, mm in ss if abs(q - p) <= W and q != p}
        if V and A:
            out.append((p, frozenset(V), frozenset(A), u))
    return out


def _conc(VA, U):
    return sum(1 for (V, A), u in zip(VA, U) if any((v, a, u) in RULE for v in V for a in A))


def scan(text):
    f = sites.Flat(text)
    out = [_cooc.site_dict(f, p, KEY, "triple", vargas=sorted(V), semivowels=sorted(A), usma=u,
                           concordant=any((v, a, u) in RULE for v in V for a in A))
           for p, V, A, u in _triples(f)]
    out += [dict(h, kind="attestation") for h in census_scan(text, "varga_to_ushma", KEY)]
    return out


def null_test(text, reps=100, seed=0, name=""):
    f = sites.Flat(text)
    rng = sites.text_rng(seed, name)
    T = _triples(f)
    VA, U = [(V, A) for _, V, A, _ in T], [u for *_, u in T]
    return {"triples": {"real": len(T), "null": [len(T)] * reps},
            "concordant": {"real": _conc(VA, U), "null": sites.label_null(VA, U, _conc, reps, rng)},
            "attestation": {"real": len(census_scan(text, "varga_to_ushma")), "null": None}}
