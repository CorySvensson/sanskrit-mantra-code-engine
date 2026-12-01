"""Mantroddhāra, code-word substitution (registry key: mantroddhara).

Definition: each letter of a mantra is named by a code-word (a deity, a body part, a
cosmological term). The tradition's key lexicons include the Tantrābhidhāna (Avalon 1913)
and the Agni Purāṇa ch. 316 (registry source_refs).

The method is a codebook: without the codebook the text is unreadable by construction, so
no key-free decoder exists. This module wraps the decode pipeline (`Codebook`): `decode` returns the consensus letter stream; `encode` writes one
code-word per letter from a codebook you give. The code tables ship in data/cipher_entries.csv
(`sanskrit_mantra_codes.db.load_codebook(db.default_db())`).
`scan` is the key-free presence screen (scanners/presence.py),
which flags a text that uses cipher metalanguage far more than ordinary Sanskrit. It is a
screen, not a decoder; its recall on labelled positives in a research corpus was 46.3 % (19 / 41).
"""
from ..decode import Codebook, smart_tokenize
from ..scanners.presence import presence_features

KEY = "mantroddhara"
NAME = "Mantroddhāra"
HAS_SCANNER = True


def encode(letters, table):
    """letters: list of letters; table: {letter: code-word}. Missing letters raise KeyError."""
    return " ".join(table[x] for x in letters)


def decode(text, codebook: Codebook):
    """Consensus letter of each word that the codebook knows (in order)."""
    known = set(codebook.global_map) | set(codebook.trunk)
    out = []
    for w in smart_tokenize(text, known):
        r = codebook.lookup_word(w, context=text)
        if r["consensus"]:
            out.append(r["consensus"]["letter"])
    return out


def scan(text):
    """Presence features for one text (see scanners/presence.py). Returns [] for short texts."""
    f = presence_features(text)
    return [dict(f, method=KEY)] if f else []
