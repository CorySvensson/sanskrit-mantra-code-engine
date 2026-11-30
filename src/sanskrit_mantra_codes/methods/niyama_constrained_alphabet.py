"""Niyama, constrained composition (registry key: niyama_constrained_alphabet).

Definition: Agni Purāṇa 342.32-34 (GRETIL e-text): composition restricted by position,
vowel or consonant (e.g. a verse with one or two consonants only, or a pāda that reads the
same backwards).

Ported from an earlier scanner: the CONSTRAINED class rule. A block is flagged if
its distinct consonant inventory is <= 3 on >= 24 akṣaras, or a pāda (or half / quarter of a
long pāda, >= 6 akṣaras) is a palindrome, or two adjacent equal-length pādas share every
second syllable (gomūtrikā pair). Constrained blocks are candidates for concealed names or
keys, not proof of them. No encode is defined; `decode` returns the consonant inventory.
"""
from ..scanners import block_census as bc

KEY = "niyama_constrained_alphabet"
NAME = "Niyama (constrained composition)"
HAS_SCANNER = True
encode = None


def decode(text):
    """Distinct consonant inventory of a block (sorted)."""
    cons = set()
    for onset, _ in bc.aksaras(text.lower().translate(bc.NORM)):
        i = 0
        while i < len(onset):
            for c in bc.CONS_SORTED:
                if onset.startswith(c, i):
                    cons.add(c); i += len(c); break
            else:
                i += 1
    return sorted(cons)


def scan(text):
    hits = []
    for ls, le, blines in bc.iter_blocks(text):
        f = bc.block_features(blines)
        if f is None or f["n_aks"] < 4:
            continue
        why = []
        if f["ndist_cons"] <= 3 and f["n_aks"] >= 24:
            why.append("inventory<=3")
        if f["palin"] >= 1:
            why.append("palindrome")
        if f["gomu"] >= 1:
            why.append("gomutrika_pair")
        if why:
            hits.append({"method": KEY, "kind": "+".join(why), "ndist_cons": f["ndist_cons"],
                         "n_aks": f["n_aks"], "line_start": ls, "line_end": le,
                         "text": " ".join(blines)[:240]})
    return hits
