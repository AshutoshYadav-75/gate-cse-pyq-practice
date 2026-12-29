# Credits, provenance and takedowns

## Author

**Ashutosh Yadav** — [github.com/AshutoshYadav-75](https://github.com/AshutoshYadav-75)
Application code, PDF parsing, answer-key transcription and alignment, subject/topic mapping,
math-to-Unicode conversion and test suites. 2,937 questions, 50 papers, 40 years.

## Where the content comes from

| Component | Origin | Notes |
|---|---|---|
| Question text, options, marks, types | **Official GATE CS question papers** published by the organising IITs | Questions are the property of IIT / NCB-GATE, Ministry of Education, Government of India. Reproduced here as an unofficial study aid. |
| Correct answers for 2022–2026 | **Official IIT final answer-key PDFs** (`gate2027.iitm.ac.in`), read by `data/keys.py` and committed as `data/official_keys.json` | 520 answers — all 65 questions of all 8 key-published papers — are compared with the examiner's own table and flagged `"checked": "official_iit_key"`. `node test_keys.js` re-runs that comparison from the JSON alone. |
| Papers 2014–2026, written solutions, subject/topic tags, figures | [`anipriyo/gate-cse-pyq`](https://github.com/anipriyo/gate-cse-pyq) (compiled from practicepaper.in) | That repository states it is an unofficial personal-study tool and publishes **no data licence**. Paper numbering there is CS 1–55 then GA 56–65; this project realigns it to the official paper order. |
| Legacy papers 1987–2013 | [`superawat/Gate_QA`](https://github.com/superawat/Gate_QA) (GATE Overflow corpus, official keys) | Also **no declared data licence**. Descriptive and multi-answer-ambiguous questions were dropped; **MTA ("marks to all") questions are kept** and shown with the official ruling instead of a fabricated answer. |
| Figures | `data/img/` — 768 files fetched from the two upstream repos | 4 upstream files are missing; those render as "figure unavailable". |
| Syllabus subjects | Official **GATE 2027 CS + GA syllabus** (IIT Madras) | Used for the 12 subject buckets and topic tags. |

## Known data limitations (stated so nobody claims otherwise)

- **2023: complete, 65/65.** The paper first shipped mis-numbered (a PDF text-layer artefact,
  explained in README "How the answers were verified"); it is now re-extracted by page geometry
  and re-keyed from the published answer key. Options that are images render as images.
- **2021:** the published paper is a scanned image, so its answers come from the corpus rather
  than a parsed official key.
- **Pre-2010:** GATE CS was largely descriptive; only questions with a definite gradeable answer
  were kept (1987: 44, 1995: 53, 2005: 90). Papers 2003–2013 are now complete except for
  questions whose answer the corpus never recorded.
- Numbers are reproducible: `data/build_archive.py` regenerates `pyq.json` field-for-field.

## Takedown policy

If you hold rights to any part of this repository — an organising institute, a publisher, or the
author of one of the upstream datasets — and want material removed, **open an issue on this
repository**. Removal will happen promptly; no legal notice required.

## Please don't

Rehosting this project or its `data/` files as your own app, stripping the in-app author credit,
or selling it as a course product. Personal use and a link back are welcome — see `LICENSE`.
