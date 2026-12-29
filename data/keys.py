#!/usr/bin/env python3
"""Authoritative reader for the official GATE CS answer-key PDFs (2022-2026).

The key tables are laid out one field per line:

    <qno> <session> <MCQ|MSQ|NAT> <section> <key/range> <marks>

but the exact spacing and the header wording differ every year, so instead of a
single regex we anchor on the question-type token and read its neighbours.  The
result is the ground truth for question *number*, *type*, *marks* and *answer*.

Used by build_archive.py to catch mis-numbered parses: a paper parsed from the
question PDF can silently shift every question by one when the "Q.NN" marker is
printed at the bottom of the page instead of the top, and the only reliable way
to notice is to compare against the key's type/marks sequence.
"""
import re
import sys

TYPES = ("MCQ", "MSQ", "NAT")

PAPERS = {
    ("2022", "CS"):   "Answer_keys2022_cs_2022.pdf",
    ("2023", "CS"):   "Answer_keys2023_CS_ANS_GATE2023.pdf",
    ("2024", "CS-1"): "2024_CS1FinalAnswerKey.pdf",
    ("2024", "CS-2"): "2024_CS2FinalAnswerKey.pdf",
    ("2025", "CS-1"): "2025_Key_CS1_Keys.pdf",
    ("2025", "CS-2"): "2025_Key_CS2_Keys.pdf",
    ("2026", "CS-1"): "2026_Keys_CS1_Keys.pdf",
    ("2026", "CS-2"): "2026_Keys_CS2_Keys.pdf",
}


def _lines(pdf_path):
    import pymupdf  # PyMuPDF; the old `fitz` alias still works but is deprecated
    doc = pymupdf.open(pdf_path)
    out = []
    for page in doc:
        for ln in page.get_text().split("\n"):
            ln = ln.strip()
            if not ln:
                continue
            # GATE 2023 prints the session and the question type on ONE line
            # ("1 MCQ"), while every other year splits them. Splitting here keeps
            # the token walk below uniform across all eight key PDFs.
            m = re.fullmatch(r"(\d{1,2})\s+(MCQ|MSQ|NAT)", ln)
            if m:
                out.append(m.group(1))
                out.append(m.group(2))
                continue
            out.append(ln)
    doc.close()
    return out


def read(pdf_path):
    """Return {qno: {'type','section','key','marks'}} for one official key PDF."""
    ln = _lines(pdf_path)
    keys = {}
    for i, tok in enumerate(ln):
        if tok not in TYPES:
            continue
        # qno sits two or three tokens back (a session column is sometimes absent)
        qno = None
        for back in (2, 3, 1):
            if i - back >= 0 and re.fullmatch(r"\d{1,2}", ln[i - back]):
                qno = int(ln[i - back])
                break
        if qno is None or not (1 <= qno <= 100):
            continue
        section = ln[i + 1] if i + 1 < len(ln) else ""
        rawkey = ln[i + 2] if i + 2 < len(ln) else ""
        marks = None
        for fwd in (3, 4, 5):
            if i + fwd < len(ln) and re.fullmatch(r"\d", ln[i + fwd]):
                marks = int(ln[i + fwd])
                break
        if not re.fullmatch(r"[A-Z]{1,3}|(MCQ|MSQ|NAT)", section) and section not in (
                "GA", "CS", "CS-1", "CS-2", "MA"):
            continue
        keys[qno] = {"type": tok, "section": section, "key": rawkey, "marks": marks}
    return keys


def parse_key(raw):
    """'2 to 2 OR 4 to 4' / 'A, C, D or C, D' / 'MTA' -> structured answer.

    Returns (kind, value) where kind is one of:
      letters  -> value = list of 0-based option indices (single answer)
      altsets  -> value = list of alternative accepted answer-sets
      numeric  -> value = (lo, hi)
      numalts  -> value = list of alternative (lo, hi) ranges
      mta      -> value = None (marks to all; cannot be graded)
    """
    raw = (raw or "").strip()
    if not raw or raw.upper() == "MTA":
        return ("mta", None)
    # split on " or " / " OR " at the top level
    parts = [p.strip() for p in re.split(r"\s+or\s+|\s+OR\s+", raw)]
    kinds = []
    for p in parts:
        letters = re.findall(r"\b([A-D])\b", p)
        nums = re.findall(r"-?\d+(?:\.\d+)?", p)
        if letters and not re.search(r"\d\s*to\s*\d", p):
            kinds.append(("letters", [ord(c) - 65 for c in letters]))
        elif len(nums) >= 2:
            kinds.append(("numeric", (float(nums[0]), float(nums[-1]))))
        else:
            kinds.append(("unknown", p))
    if len(kinds) > 1:
        k0 = kinds[0][0]
        if k0 == "letters":
            return ("altsets", [v for _, v in kinds])
        if k0 == "numeric":
            return ("numalts", [v for _, v in kinds])
    return kinds[0]


def paper_key(pdf_dir, year, gset):
    """key dict for (year, set); set accepts 'CS', 'CS-1', '1', None."""
    s = (gset or "CS")
    s = "CS" if s in ("None", "", "CS") else ("CS-" + s.replace("CS-", "") if not s.startswith("CS") else s)
    for (y, st), fn in PAPERS.items():
        if y == str(year):
            want = str(gset)
            norm = {"None": "CS", "CS": "CS", "1": "CS-1", "2": "CS-2",
                    "CS-1": "CS-1", "CS-2": "CS-2", "": "CS"}.get(want, st)
            if norm == "CS" and st.startswith("CS"):
                return read(f"{pdf_dir}/{fn}")
            if norm == st:
                return read(f"{pdf_dir}/{fn}")
    return {}


if __name__ == "__main__":
    import os
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pdf")
    for (y, st), fn in PAPERS.items():
        k = read(f"{d}/{fn}")
        marks = sum(v["marks"] or 0 for v in k.values())
        types = {}
        for v in k.values():
            types[v["type"]] = types.get(v["type"], 0) + 1
        nums = sorted(k)
        holes = [n for n in range(1, (max(nums) if nums else 0) + 1) if n not in k]
        print(f"{y} {st:<5} qnos {len(k):>3} range {nums[0] if nums else '-'}-{nums[-1] if nums else '-'}"
              f" holes {holes} marks {marks} types {types}")
        if marks != 100:
            print("   ^^^ marks do not add to 100 - inspect", fn)
