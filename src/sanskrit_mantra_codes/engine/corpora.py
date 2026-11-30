"""Readers for the external corpora the sentence-level benchmarks use. Nothing here is bundled.

DCS (Digital Corpus of Sanskrit, O. Hellwig; CC BY 4.0) CoNLL-U files: set SMC_DCS to the ``dcs/data/conllu/files``
directory of a checkout, or run ``python tools/fetch_dcs.py`` (see data.dcs_dir()).
"""
import glob, os, re
from . import data as _data


def dcs_root():
    d = _data.dcs_dir()
    if not _data.have_dcs():
        raise _data.MissingData("DCS CoNLL-U files not found: set SMC_DCS to dcs/data/conllu/files of a DCS checkout "
                                "or run `python tools/fetch_dcs.py`")
    return d


def sentences(n, books=("Mahābhārata", "Rāmāyaṇa")):
    """the first n DCS sentences (>= 4 words, no editorial brackets) of the books: [(printed text, [un-sandhied words])]."""
    DCS = dcs_root(); out = []
    for book in books:
        for fp in sorted(glob.glob(os.path.join(DCS, book, "*.conllu"))):
            txt = None; words = []
            for line in open(fp, encoding="utf-8"):
                if line.startswith("# text ="):
                    if txt and len(words) >= 4 and "[" not in txt: out.append((txt, words))
                    txt = line[8:].strip(); words = []
                elif line and line[0].isdigit() and "\t" in line:
                    f = line.split("\t")
                    if "-" in f[0]: continue
                    m = re.search(r"Unsandhied=([^|\n]+)", f[9])
                    if m: words.append(m.group(1))
                if len(out) >= n: return out
    return out
