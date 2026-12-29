#!/usr/bin/env python3
"""Rebuild the GATE CS 2023 question list straight from the official PDF.

Why this exists
---------------
`parse.py` numbers a paper by walking the extracted text stream in order and
attaching each `Q.NN` marker to the question text that FOLLOWS it. That is right
for most years, because the marker sits in the reading flow. In the GATE 2023 CS
paper, however, `Q.NN` is an absolutely-positioned block at the top-LEFT of each
page (x~78, y~98) and PyMuPDF emits it *after* the page footer block. The parser
therefore paired every marker with the previous question and numbered the whole
CS block one place too low.

The damage was not cosmetic. Because the answer key is read by question number,
the shift silently moved every answer one question early. Two proofs, both
verifiable without any domain knowledge:

  * "Let f and g be functions of natural numbers, f(n)=n, g(n)=n^2. Which
    statements are TRUE? (A) f in O(g) (B) f in Omega(g) (C) f in o(g) (D) f in
    Theta(g)" is printed on the page marked Q.29, and the official key for Q.29
    is "A, C" - which is exactly right (n is O(n^2) and o(n^2), not Omega/Theta).
    The old parse called this question Q.28, whose key is "B, D".
  * "A particular number is written as 132 in radix-4 ... in radix-5" is Q.32
    (132_4 = 30_10 = 110_5) and the key for Q.32 is "110 to 110". The old parse
    called it Q.31, whose key is "0 to 0".

This module reads the PDF page by page, takes the marker from the top-left block
of the page, and pairs it with the text of the SAME page. Types, marks and keys
come from the official answer-key PDF via `keys.py`, so the output cannot drift
from the published key.

Run directly to print a validation report:  python3 official2023.py
"""
import os
import re
import sys

try:
    import pymupdf
except ImportError:                                    # older PyMuPDF releases
    import fitz as pymupdf

import keys as KEYS

HERE = os.path.dirname(os.path.abspath(__file__))
PDF_DIR = os.path.join(HERE, "pdf")
QP = os.path.join(PDF_DIR, "2023_cs_2023.pdf")

# A page marker is a top-left block starting with "Q.NN". On GA pages GATE 2023
# merges the marker and the first line of the question into ONE block
# ("Q.2 Kind : ___ : : Often : Frequently"), so the number is matched as a prefix
# and the remainder of the block is kept as question text.
MARKER_ONLY = re.compile(r"^Q\.\s*(\d{1,2})\s*$")
MARKER_PREFIX = re.compile(r"^Q\.\s*(\d{1,2})\b[\s.]*")
RANGE_LINE = re.compile(r"^Q\.\s*(\d{1,2})\s*[–-]\s*Q\.?\s*(\d{1,2})")
OPT = re.compile(r"^\(([A-D])\)\s*(.*)$")


def blocks_by_pos(page):
    """Text blocks of one page, sorted top-to-bottom, then left-to-right."""
    bs = [b for b in page.get_text("blocks") if (b[4] or "").strip()]
    return sorted(bs, key=lambda b: (round(b[1] / 2.0), b[0]))


def page_marker(bs):
    """The Q.NN printed at the top-left of the page, or None.

    A range line ("Q.36 - Q.65 Carry TWO mark each.") is a section header, not a
    question marker, so it returns None and the page contributes no question.
    """
    for b in bs:
        t = re.sub(r"\s+", " ", b[4]).strip()
        if b[0] >= 110 or b[1] >= 170:      # not the top-left gutter
            continue
        if RANGE_LINE.match(t):
            return None                      # section header page
        m = MARKER_ONLY.match(t) or MARKER_PREFIX.match(t)
        if m:
            return int(m.group(1))
    return None


def clean(lines):
    out = []
    for ln in lines:
        ln = ln.strip()
        if not ln:
            continue
        if ln.startswith("GATE 2023 Computer Science"):
            continue
        if re.fullmatch(r"CS\s*Page \d+ of \d+", ln) or re.fullmatch(r"Page \d+ of \d+", ln):
            continue
        if MARKER_ONLY.fullmatch(ln) or RANGE_LINE.match(ln) or MARKER_PREFIX.match(ln):
            continue
        out.append(ln)
    return out


def extract():
    """Return {qno: {'q': html, 'options': [...], 'pdf_marks': str}} for 2023 CS."""
    doc = pymupdf.open(QP)
    found = {}
    for page in doc:
        bs = blocks_by_pos(page)
        qno = page_marker(bs)
        if qno is None:
            continue
        # body text: everything below the marker, excluding the footer band
        body = []
        for b in bs:
            t = re.sub(r"\s+", " ", b[4]).strip()
            if b[1] > 700 or RANGE_LINE.match(t):        # footer / section header
                continue
            if MARKER_ONLY.match(t):                     # marker alone: drop it
                continue
            m = MARKER_PREFIX.match(t)                   # "Q.2 Kind : ..." -> strip prefix
            if m and b[0] < 110 and b[1] < 170:
                t = t[m.end():].strip()
                if not t:
                    continue
            body.append(t)
        txt = clean(body)
        if not txt:
            continue
        stem, opts, mode = [], [], None
        for ln in txt:
            m = OPT.match(ln)
            if m:
                mode = m.group(1)
                opts.append([m.group(2).strip()])
            elif mode:
                opts[-1].append(ln)
            else:
                stem.append(ln)
        found[qno] = {
            "q": " ".join(stem).strip(),
            "options": [" ".join(o).strip() for o in opts],
            "raw": " | ".join(txt)[:200],
        }
    doc.close()
    return found


def build():
    """{qno: record} using the PDF for text and the official key for the rest."""
    pdf = extract()
    key = KEYS.read(os.path.join(PDF_DIR, KEYS.PAPERS[("2023", "CS")]))
    out = {}
    for n in sorted(set(pdf) | set(key)):
        r = {"qno": n, "q": (pdf.get(n) or {}).get("q", ""),
             "options": (pdf.get(n) or {}).get("options", [])}
        k = key.get(n)
        if k:
            kind, val = KEYS.parse_key(k["key"])
            r["type"] = k["type"]
            r["marks"] = k["marks"]
            r["section"] = "GA" if n <= 10 else "CS"
            r["key_raw"] = k["key"]
            r["kind"] = kind
            r["value"] = val
        else:
            r["type"] = None
            out[n] = r
            continue
        # sanity: a letter key needs options, a numeric key must not have them
        if k["type"] == "NAT" and r["options"]:
            r["flag"] = f"NAT with {len(r['options'])} options in the PDF text layer"
        if k["type"] in ("MCQ", "MSQ") and len(r["options"]) < 2:
            r["flag"] = "options are a figure in the scan"
        if kind == "letters" and val and max(val) >= len(r["options"]):
            r["flag"] = f"key letter {chr(65+max(val))} has no option"
        out[n] = r
    return out


if __name__ == "__main__":
    rec = build()
    key = KEYS.read(os.path.join(PDF_DIR, KEYS.PAPERS[("2023", "CS")]))
    nums = sorted(rec)
    print(f"question numbers found: {len(nums)}  range {nums[0]}-{nums[-1]}")
    holes = [n for n in range(1, 66) if n not in rec]
    print("holes:", holes)
    print("total marks:", sum((rec[n].get("marks") or 0) for n in rec))
    print("types:", {t: sum(1 for n in rec if rec[n]["type"] == t) for t in ("MCQ", "MSQ", "NAT")})
    empty = [n for n in nums if not rec[n]["q"]]
    print("pages with no extractable stem:", empty)
    print("\nspot checks against the published key")
    for n in (29, 30, 32, 35, 36, 64):
        r = rec[n]
        print(f"  Q{n}: type={r['type']} marks={r['marks']} key={r.get('key_raw')!r} "
              f"opts={len(r['options'])}")
        print(f"        {r['q'][:88]}")
        if r.get("flag"):
            print(f"        NOTE: {r['flag']}")
    flagged = [(n, rec[n]['flag']) for n in nums if rec[n].get("flag")]
    print("\nflagged:", flagged)
