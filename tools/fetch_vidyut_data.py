#!/usr/bin/env python3
"""Download vidyut 0.4.0's linguistic data (MIT; Ambuda) with vidyut's own downloader, into SMC_VIDYUT_DATA or
<cache>/vidyut-0.4.0. Needs `pip install vidyut==0.4.0`.

  python tools/fetch_vidyut_data.py
  python tools/fetch_vidyut_data.py --from-zip data-0.4.0.zip   # use a copy you already have
"""
import argparse, os, sys, zipfile
import _paths  # noqa: F401
from sanskrit_mantra_codes.engine import data

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--from-zip"); ap.add_argument("--out", default=data.vidyut_dir())
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    if a.from_zip:
        zipfile.ZipFile(a.from_zip).extractall(a.out)
    else:
        import vidyut
        vidyut.download_data(a.out)
    # the archive may hold a top-level folder: point at the directory that has sandhi/ and chandas/
    for root, dirs, files in os.walk(a.out):
        if "sandhi" in dirs and "chandas" in dirs:
            if os.path.abspath(root) != os.path.abspath(a.out):
                print(f"data extracted under {root}; set SMC_VIDYUT_DATA={root}")
            break
    print("vidyut data ->", a.out)

if __name__ == "__main__":
    sys.exit(main())
