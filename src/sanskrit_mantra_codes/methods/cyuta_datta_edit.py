"""Cyuta / Datta / Cyutadatta, edit-distance second reading (registry key: cyuta_datta_edit).

Definition: Agni Purāṇa 342.22-31 (GRETIL e-text): a second sense appears by DROPPING a
vowel, consonant, bindu or visarga (cyuta), by ADDING one (datta), or by SUBSTITUTING one
(cyutadatta).

There is no covert signature without the intended second reading, so the project drain is
the attestation grep (Ported from an earlier scanner, M6). `decode` is a
toolkit addition that follows the registry's decipher procedure: it lists phoneme-level
edit-distance-1 neighbours of a word, optionally filtered by a lexicon you supply. A
neighbour in the lexicon is a candidate reading, not a finding. No encode is defined.
"""
from ..iast import CONS, VOW
from ..scanners.attestation import attest_scan

KEY = "cyuta_datta_edit"
NAME = "Cyuta / Datta / Cyutadatta (edit-distance second reading)"
HAS_SCANNER = True
encode = None

PHONEMES = sorted(set(VOW + CONS + ["ṃ", "ḥ"]), key=len, reverse=True)


def phonemes(word):
    out, i = [], 0
    while i < len(word):
        p = next((p for p in PHONEMES if word.startswith(p, i)), word[i])
        out.append(p); i += len(p)
    return out


def neighbours(word):
    """All strings one phoneme away (drop, add, replace)."""
    ph = phonemes(word)
    res = set()
    for i in range(len(ph)):
        res.add("".join(ph[:i] + ph[i + 1:]))
        for p in PHONEMES:
            res.add("".join(ph[:i] + [p] + ph[i + 1:]))
    for i in range(len(ph) + 1):
        for p in PHONEMES:
            res.add("".join(ph[:i] + [p] + ph[i:]))
    res.discard(word)
    res.discard("")
    return res


def decode(word, lexicon=None):
    n = neighbours(word)
    return sorted(n & set(lexicon)) if lexicon is not None else sorted(n)


def scan(text):
    return attest_scan(text, kinds={"cyuta_datta"}, method_key=KEY)
