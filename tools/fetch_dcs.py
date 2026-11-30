#!/usr/bin/env python3
"""Fetch the Digital Corpus of Sanskrit CoNLL-U files (O. Hellwig, CC BY 4.0) for the sentence-level sandhi
benchmarks: a shallow, sparse git clone of https://github.com/OliverHellwig/sanskrit (only dcs/data/conllu/files)
into <cache>/dcs. Needs git. Alternatively point SMC_DCS at the conllu/files directory of an existing checkout.

  python tools/fetch_dcs.py
"""
import os, subprocess, sys
import _paths  # noqa: F401
from sanskrit_mantra_codes.engine import data

REPO = "https://github.com/OliverHellwig/sanskrit.git"

def main():
    dest = os.path.join(data.cache_dir(), "dcs")
    if os.path.isdir(os.path.join(dest, ".git")):
        print("already present:", dest); return
    os.makedirs(data.cache_dir(), exist_ok=True)
    subprocess.check_call(["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse", REPO, dest])
    subprocess.check_call(["git", "-C", dest, "sparse-checkout", "set", "dcs/data/conllu/files"])
    print("DCS ->", os.path.join(dest, "dcs", "data", "conllu", "files"))

if __name__ == "__main__":
    sys.exit(main())
