#!/usr/bin/env python3
"""Export the published IIT answer keys to data/official_keys.json.

Reads the eight official answer-key PDFs (2022-2026, both sets where GATE ran two
shift papers) through keys.py and writes a plain JSON table:

    {"2023|CS": {"1": {"type": "MCQ", "section": "GA", "key": "B", "marks": 1}, ...}, ...}

Why the JSON exists
-------------------
build_archive.py and test_keys.py both need the published keys, but neither should
depend on PyMuPDF or on the 33 MB of PDFs, which are deliberately not committed
(see .gitignore).  This file is ~40 KB, it is the examiner's own table verbatim,
and it is what makes "did you really check every answer against IIT?" a question
anyone can answer by running `node test_keys.js`.

Regenerate with:  cd data && python3 export_keys.py     (needs pdf/*.pdf + PyMuPDF)
"""
import json
import os

import keys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "official_keys.json")


def main():
    out = {}
    for (year, st), fn in keys.PAPERS.items():
        path = os.path.join(HERE, "pdf", fn)
        if not os.path.exists(path):
            raise SystemExit(f"missing {path} - see the curl commands in README.md")
        tab = keys.read(path)
        missing = [n for n in range(1, 66) if n not in tab]
        marks = sum(v["marks"] or 0 for v in tab.values())
        if missing or marks != 100:
            raise SystemExit(f"{year} {st}: holes {missing}, marks {marks} - refusing to export")
        out[f"{year}|{st}"] = {str(n): v for n, v in sorted(tab.items())}
        print(f"  {year} {st:<5} 65 rows, 100 marks")
    with open(OUT, "w") as f:
        json.dump({"source": "official GATE CS answer keys published by the organising IITs",
                   "papers": out}, f, indent=1)
    print(f"wrote {OUT} ({os.path.getsize(OUT)} bytes, {len(out)} papers)")


if __name__ == "__main__":
    main()
