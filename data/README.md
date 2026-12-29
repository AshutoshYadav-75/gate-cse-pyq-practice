# GATE CSE PYQ Archive — how this data was built

`pyq.json` is the question bank the app loads (`data/pyq.json`, fetched by `index.html`).

## Contents

| Field | Meaning |
|---|---|
| `id` | unique id (used for localStorage progress) |
| `year`, `set` | exam year and paper set (`null` = single-paper year) |
| `qno` | question number **in the official paper order** (GA Q1–Q10, Technical Q11–Q65) |
| `section` | `GA` or `CS` |
| `subject`, `topic` | GATE CS syllabus subject key + topic label |
| `type`, `marks` | `MCQ` / `MSQ` / `NAT`, 1 or 2 marks |
| `q`, `options` | question text and options, LaTeX converted to Unicode, figures as `<img class="fig" src="data/img/...">` |
| `answer` | MCQ/MSQ → option indices; NAT → representative value; empty only when `mta` is set |
| `range`, `ranges` | official accepted NAT interval(s) |
| `alt` | additional accepted option sets (keys published as "A, C, D or C, D") |
| `mta` | `true` → the institute cancelled this question and awarded **marks to all**; `answer` is empty on purpose and the app shows the official ruling |
| `exp` | step-by-step solution (present for the 2014–2026 papers) |
| `checked` | `"official_iit_key"` → this row's answer was **confirmed equal** to the IIT-published answer key by the build-time audit in `build_archive.py` (result also in `meta.key_audit`) |
| `fig`, `src`, `difficulty`, `syllabus` | figure present, reference link, difficulty tag, in-syllabus flag |

## Sources

1. **Official IIT GATE CS question papers + final answer keys (2021–2026)** — downloaded from
   `gate2027.iitm.ac.in` into `pdf/`, parsed with PyMuPDF by `parse.py` → `pdf_parsed.json`.
   These keys are the authority: paper order, marks, question type and the correct answer are
   taken from them wherever a question could be matched by text similarity (`mathconv.sim ≥ 0.55`).
2. **practicepaper-informed structured bank 2014–2026** (`source_anipriyo.json`, from
   github.com/anipriyo/gate-cse-pyq) — full 65-question papers with written solutions and
   GATE 2027 syllabus subject/topic tags. Note: it numbers CS Q1–Q55 and GA Q56–Q65, so
   `build_archive.py` realigns every question to the official numbering.
3. **GATE Overflow corpus 1987–2013** (`source_gateqa.json`, from github.com/superawat/Gate_QA) —
   legacy CSE papers with official answers; HTML options parsed into the same schema, and
   question figures fetched into `data/img/go/`.
4. Question figures: `data/img/GATE/...` (2014–2026 papers) and `data/img/go/...` (legacy).
   408 of 412 referenced files are on disk; the 4 missing ones are absent upstream and render as
   "figure unavailable".

Questions that cannot be practised as text (figure-only options, MTA / no official answer,
subjective answers) are dropped and reported in `meta.notes`.

## Rebuild

```bash
pip install pymupdf
python3 parse.py           # pdf/*.pdf       -> pdf_parsed.json  (official papers + keys)
python3 keys.py            # key PDFs only   -> prints the 8 published answer-key tables
python3 export_keys.py     # key PDFs        -> official_keys.json (what the tests use)
python3 build_archive.py   # all sources     -> pyq.json + pyq.js  (the app's bank)
python3 fetch_images.py    # figure files    -> img/
cd ..
node test_keys.js          # 12 checks: every official paper vs the published IIT key
node test_app.js           # 78 checks: counts, grading, views, negative marking, credit
node test_modes.js         # 13 checks: file:// , http://, missing data
node fallback_test.js      #  9 checks: offline fallback
node verify_repair.js      # the 2023 re-key + marks-to-all rows reach the grader
```

`build_archive.py` prints a `key audit` line per official paper and stores the full result in
`meta.key_audit`, so the archive always carries its own verification record.

Sources needed before rebuilding (`source_anipriyo.json`, `source_gateqa.json`) are not
committed; see README → "Rebuilding the archive" for where they come from.
`official_keys.json` (48 KB) *is* committed — it is the examiner's table, transcribed
from the published PDFs by `keys.py`, and it is what makes `test_keys.js` runnable by
anyone without PyMuPDF or the PDFs.
