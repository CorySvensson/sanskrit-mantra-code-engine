"""Code-word table scanners (herb_cipher, bija_compound, mithuna).

The table (code-word -> letter or bīja) is passed in by the caller; the shipped tables are in data/cipher_entries.csv
(see METHODS.md). Method:
  1. Find every table code-word (character level; in spaced texts a code-word must start a
     token). Inflected forms match because a final a / ā is dropped from stems of 5+ letters.
  2. A cluster is a run of hits with gaps of at most `gap` characters holding at least `k`
     distinct code-words. The cluster's decode is the table value of each hit, in text order.
  3. Key-permutation test (when a `score` function is given): the real table's decode is scored
     and compared with the decodes under `reps` random re-assignments of the same values to the
     same code-words. p = (1 + number of random keys scoring >= real) / (reps + 1). Under the
     null (the list is not an encoding under this table) p is uniform, so the corpus test is
     the share of clusters with p <= 0.05 against the expected 5 %.
  4. term_shift null for the cluster count itself (do code-words bunch more than chance?).
"""
import random
import re

from ..scanners import sites


def stem(term):
    t = term.lower()
    return t[:-1] if t[-1:] in ("a", "ā") and len(t) - 1 >= 5 else t


def compile_table(table):
    stems = {}
    for k, v in table.items():
        stems.setdefault(stem(k), (k, v))
    alts = sorted(stems, key=len, reverse=True)
    return re.compile("(" + "|".join(re.escape(a) for a in alts) + ")"), stems


def hits(flat, table, compiled=None):
    rx, stems = compiled or compile_table(table)
    return [(p, stems[m.group(1)][0]) for p, m in sites.find(flat, rx)]


def permuted_table(table, rng):
    ks, vs = list(table), list(table.values())
    rng.shuffle(vs)
    return dict(zip(ks, vs))


def key_perm_p(terms, table, score, reps, rng):
    real = score([table[t] for t in terms])
    ge = 0
    for _ in range(reps):
        pt = permuted_table(table, rng)
        if score([pt[t] for t in terms]) >= real:
            ge += 1
    return real, (ge + 1) / (reps + 1)


def scan_clusters(text, table, gap=40, k=4, score=None, reps=200, seed=0, method="", compiled=None):
    f = sites.Flat(text)
    rng = random.Random(seed)
    out = []
    for c in sites.clusters(hits(f, table, compiled), gap, k):
        terms = [t for _, t in c]
        h = {"method": method, "kind": "code_word_cluster", "pos": c[0][0], "line_start": f.line(c[0][0]),
             "line_end": f.line(c[-1][0]), "terms": terms, "decode": [table[t] for t in terms],
             "context": f.s[max(0, c[0][0] - 30):c[-1][0] + 40]}
        if score is not None:
            h["score"], h["p_key"] = key_perm_p(terms, table, score, reps, rng)
        out.append(h)
    return out


def cluster_null(text, table, gap=40, k=4, reps=100, seed=0, name="", compiled=None):
    f = sites.Flat(text)
    hs = hits(f, table, compiled)
    return len(sites.clusters(hs, gap, k)), sites.term_shift_null(hs, len(f), gap, k, reps,
                                                                    sites.text_rng(seed, name))
