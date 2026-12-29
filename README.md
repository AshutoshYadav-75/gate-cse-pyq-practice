# GATE CSE PYQ Practice — offline web app

Practice **real GATE Computer Science previous-year questions**: 2,937 questions from
40 years of official papers (1987–2026, 50 papers), with the IIT answer keys, subject +
topic tags, step solutions, GATE marking (−0.33 / −0.66), question palette, timer and
result review.

Every one of the eight papers for which an IIT has published an answer key (2022–2026,
both sets in the two-shift years) is checked question-by-question against that key by
[`test_keys.js`](test_keys.js): 65/65 present, 100 marks, right type, right marks, right
answer. The published keys are committed as [`data/official_keys.json`](data/official_keys.json)
so anyone can re-run that check without downloading 33 MB of PDFs.

**Built by Ashutosh Yadav** — [github.com/AshutoshYadav-75](https://github.com/AshutoshYadav-75).
Source-available, **non-commercial** licence — read [LICENSE](LICENSE) and [CREDITS.md](CREDITS.md)
before reusing or rehosting any of it.

Plain HTML + JSON. **No build step, no framework, no CDN, no internet needed at runtime.**

Two ways to use it:

* **`gate-cse-single-file.zip`** — one `index.html` (10 MB) holding all 2,937 questions *and*
  every figure as inlined data URIs. Nothing else to upload, so nothing can go missing.
  Rebuild with `python3 scripts/make_standalone.py`, verify with
  `node scripts/test_standalone.js` (13 checks, run against a folder containing only that file).
* **this repository** — the same app with `data/` beside it: the question bank as JSON plus 768
  separate figure files, so the page loads ~5 MB instead of 10 and the figures are cached
  individually. Prefer this one if you want to rebuild the bank yourself.

```
gate-pyq-practice/
├── index.html            the whole app (UI + quiz engine + localStorage progress)
├── LICENSE               source-available, non-commercial licence (authorship)
├── CREDITS.md            provenance of every field + takedown policy
├── serve.py              optional cache-proof local server
├── data/
│   ├── pyq.json          2,937 questions  <-- loaded by index.html
│   ├── pyq.js            the same archive as a <script>, so file:// works too
│   ├── img/              ~410 question figures (jpg/webp), local files
│   ├── README.md         archive schema + provenance of every field
│   ├── parse.py          official PDF papers/keys  -> pdf_parsed.json   (needs pymupdf)
│   ├── keys.py           reads the 8 published IIT answer-key PDFs      (needs pymupdf)
│   ├── export_keys.py    keys.py  -> official_keys.json (the committed key table)
│   ├── official_keys.json the IIT answer keys, as JSON: 8 papers x 65 questions
│   ├── official2023.py   geometry-based re-extraction of the GATE 2023 CS paper
│   ├── build_archive.py  all sources               -> pyq.json
│   ├── fetch_images.py   downloads the figures
│   └── pdf_parsed.json   parsed official papers + answer keys (used to validate answers)
├── serve.py              optional local server that also disables caching
├── test_app.js           78 automated checks (UI, grading, data integrity, credit markers)
├── test_keys.js          12 checks: every official paper re-verified against the IIT keys
├── test_modes.js         13 checks: file:// vs http:// vs missing-data behaviour
├── fallback_test.js      9 checks: the offline fallback path
├── verify_repair.js      proves the 2023 re-keying + marks-to-all rows reach the grader
└── LICENSE / CREDITS.md  authorship, permitted use, data provenance
```

## Publish on GitHub Pages (5 minutes)

Everything is relative-path, so it works at `https://<you>.github.io/<repo>/` without
any base-path config. `.nojekyll` is included so Pages serves the files as-is.

```bash
cd gate-pyq-practice
git init -b main
git add index.html LICENSE CREDITS.md README.md serve.py \
        .gitignore .nojekyll .vscode package.json \
        test_app.js test_keys.js test_modes.js fallback_test.js verify_repair.js \
        data/pyq.json data/pyq.js data/img data/README.md \
        data/official_keys.json \
        data/pdf_parsed.json data/build_archive.py data/mathconv.py data/parse.py \
        data/keys.py data/export_keys.py data/official2023.py data/fetch_images.py
git commit -m "GATE CSE PYQ practice app - 2937 questions, official papers 1987-2026"
git remote add origin https://github.com/<you>/<repo>.git
git push -u origin main
```
Then **Settings → Pages → Build and deployment → Source: Deploy from a branch → `main` /
`/(root)` → Save**. Site goes live at `https://<you>.github.io/<repo>/` in a minute or two.

Last, click **⚙ About** on the repo home and set the description to
`GATE CSE previous-year question practice app — 2,937 real PYQs (1987–2026) with official IIT
answer keys, each paper verified against the published key. Built by Ashutosh Yadav.` and the website to your Pages URL. Because `LICENSE` sits
in the root, GitHub also shows a **License** label under the repo name — that is the provenance
marker that travels with every fork.

`.gitignore` deliberately keeps out the 33 MB of source PDFs, the 7 MB corpus snapshots
and `node_modules` — the app runs from `data/pyq.json` / `data/pyq.js` alone (~7 MB repo).

## Attribution & licence — can people copy it?

I am **Ashutosh Yadav** — [github.com/AshutoshYadav-75](https://github.com/AshutoshYadav-75).
The app is **source-available, non-commercial** (see `LICENSE`, provenance in `CREDITS.md`).

Say this honestly to yourself before publishing: on GitHub, **anyone can clone, download or fork
a public repository** — GitHub does not let you switch forking off for a public repo. Copying
cannot be *prevented*; it can only be made **attributed, licensed and traceable**. What is in
place here:

| Layer | Where | Stops |
|---|---|---|
| Visible footer credit | `index.html` → `<footer class="credit">` | anyone presenting it as their own UI |
| Copyright banner comment | top of `index.html` | silent credit-stripping in a copied file |
| `<meta name="author">` / `copyright` / `license` | `<head>` of `index.html` | scrapers / AI re-hosting |
| Author fields inside the data | `meta.author` in `data/pyq.json` **and** `data/pyq.js` | a copy that keeps the 2,937 questions but drops the file header |
| `LICENSE` + `CREDITS.md` | repo root | commercial reuse; gives you the text for a takedown request |
| Automated guard tests | `test_app.js` §10 (9 checks) | me accidentally shipping a build without the credit |

**To make copying actually harder, the only real option is a private repo** — but note that
private repos cannot use GitHub Pages on the free plan, so you would have to share the zip or
host it elsewhere instead. Recommended middle ground: keep the repo public (so Pages works and you
get a portfolio link), publish the zip as a **GitHub Release**, and put the non-commercial licence
front and centre. If someone rehosts it, the footer + `LICENSE` + commit history are your evidence
for a DMCA takedown to their host or GitHub support.

One more thing worth knowing: the *questions* themselves are **IIT / NCB-GATE copyright**, not
mine, and the two upstream datasets I parsed publish no data licence. So nobody — including me —
can honestly claim ownership of the content, only of the parsing, alignment and app code.
If a rights holder asks for removal, delete `data/` and the repo can stay as code-only.

## How to open it

**Double-clicking `index.html` works** as of build `gate-cse-pyq-archive-v3`: the app loads
`data/pyq.json` by `fetch()` when served over HTTP, and automatically falls back to
`data/pyq.js` (the same archive as a classic `<script>`, which browsers *do* allow from a
`file://` page). Nothing to configure.

**Check the pill in the top-right of the header** — it always tells you the truth:

| Pill | Meaning |
|---|---|
| `● 2,937 real PYQs` | correct. Hover it to see which path loaded |
| `⚠ SAMPLE BANK · 78 Qs` | the `data/` folder is missing or not next to `index.html` |
| *no pill at all* | you are looking at an **old copy** of `index.html` (browser cache or a second extracted folder) — hard-reload with `Ctrl+Shift+R` / `Cmd+Shift+R` |

If you would rather serve it (needed on some locked-down browsers, and it enables LAN access):

**Option A — VS Code Live Server extension**
1. Install the extension *Live Server* (Ritwick Dey).
2. Open this folder in VS Code (`File → Open Folder`).
3. Right-click `index.html` → **Open with Live Server**.

**Option B — no extension, one command** (Python 3 or Node)
```bash
cd gate-pyq-practice
python3 -m http.server 8000        # Windows: py -m http.server 8000
#  or
npx serve .
```
Then visit `http://localhost:8000`.

> If the data file is ever missing, the app does **not** break: it falls back to a
> built-in 78-question sample bank and shows a toast saying so.

## Run the automated checks (optional)

```bash
npm install jsdom          # dev-only dependency, the app itself needs nothing
node test_app.js           # 78 checks: paper counts, grading, negative marking, views, credit
node test_keys.js          # 12 checks: all 8 official papers vs the published IIT answer keys
node test_modes.js         # 13 checks: file:// , http:// and missing-data behaviour
node fallback_test.js      # 9 checks: the offline fallback path
node verify_repair.js      # the 2023 re-keying + cancelled-question handling, end to end
```

## What this package includes / omits

Included (≈12 MB): `index.html`, `data/pyq.json`, all 768 files in `data/img/`,
`data/pdf_parsed.json` (parsed official papers + answer keys, used to validate answers),
the build scripts, the test harnesses, `LICENSE` and `CREDITS.md`.

Deliberately omitted to keep the download small — nothing above is needed to *run* the app:

| Omitted | Size | How to get it back |
|---|---|---|
| `data/pdf/` (18 official IIT paper + key PDFs) | 33 MB | `curl` commands below |
| `data/source_anipriyo.json`, `data/source_gateqa.json` | 7 MB | `curl` commands below |
| `node_modules/` (jsdom, test-only) | 23 MB | `npm install jsdom` |

## How the answers were verified

Three separate things had to be true, and each has its own check:

| Claim | Where it comes from | How to re-check it |
| --- | --- | --- |
| The question text is really from that paper | the official question PDF from the organising IIT (`data/pdf/`, `data/parse.py`) | `data/pdf_parsed.json`, `data/official2023.py` |
| The number is the paper's own number | the `Q.NN` marker printed on each page | `node test_keys.js` (65/65 present, no holes) |
| The answer is the official answer | the answer key PDF IIT published after the exam | `data/official_keys.json` + `node test_keys.js` |

The audit that makes this honest is `meta.key_audit`, written by the builder and re-computed
independently by `test_keys.js`. Current result, all eight key-backed papers:

```
GATE 2022 CS     65/65 present | 100 marks | type 65/65 | marks 65/65 | answer 65/65
GATE 2023 CS     65/65 present | 100 marks | type 65/65 | marks 65/65 | answer 65/65
GATE 2024 CS-1   65/65 ... (same)          ... through GATE 2026 CS-2
```

That check is the reason GATE 2023 exists in this archive in its correct form. The first
version of this app shipped 2023 with **53 questions numbered one place early and 45 answers
taken from their neighbour's key**, because the `Q.NN` marker in that PDF is an absolutely
positioned block that PyMuPDF emits after the page footer, so a text-stream walk pairs every
marker with the previous question. `data/official2023.py` re-extracts the paper by block
geometry instead, which recovers exactly Q1–Q65, 100 marks and the key's own type sequence.

Two smaller honest-quirks that came out of the same audit:

* **Marks to all (MTA).** IIT cancelled some questions and awarded full marks to every
  candidate (GATE 2023 GA Q2, plus 13 legacy questions). They are real questions from real
  papers, so they are kept — with `mta: true`, no answer, and the app prints
  *"Official key: Marks to all"* instead of inventing one. Answering one earns its marks;
  leaving it blank still counts as skipped.
* **Alternative keys.** Where the published key says `"A, C, D or C, D"` (2023 Q27) or
  `"2 to 2 OR 4 to 4"` (2023 Q30), either form is accepted.

## Rebuilding the archive (optional)

Only needed if you want to regenerate `data/pyq.json` from source material. None of this
is required to run or practise in the app — `data/pyq.json` is already complete.

What each script needs:

| Script | Reads | Ships in this zip? |
|---|---|---|
| `data/parse.py` | `data/pdf/*.pdf` | ✗ re-download (33 MB) → produces `pdf_parsed.json` |
| `data/build_archive.py` | `source_anipriyo.json` + `source_gateqa.json` + `pdf_parsed.json` | sources ✗ / `pdf_parsed.json` ✓ |
| `data/fetch_images.py` | the two source JSONs | ✗ re-download → fills `data/img/` |

So the minimum to rebuild `pyq.json` is the two source JSONs plus `pdf_parsed.json`
(the latter is included, so you do **not** need the 18 PDFs unless you also want to
re-run `parse.py`). Expect ~1 minute for the JSON steps, a few for images.

```bash
pip install pymupdf
# 1. official IIT question papers + final answer keys (2021–2026), from gate2027.iitm.ac.in
mkdir -p data/pdf && cd data/pdf
base="https://gate2027.iitm.ac.in/static/doc/download"
curl -sL -o 2026_QPs_CS1.pdf   "$base/2026/QPs/CS1.pdf"
curl -sL -o 2026_QPs_CS2.pdf   "$base/2026/QPs/CS2.pdf"
curl -sL -o 2026_Keys_CS1_Keys.pdf "$base/2026/Keys/CS1_Keys.pdf"
curl -sL -o 2026_Keys_CS2_Keys.pdf "$base/2026/Keys/CS2_Keys.pdf"
curl -sL -o 2025_CS12025.pdf   "$base/2025/CS12025.pdf"
curl -sL -o 2025_CS22025.pdf   "$base/2025/CS22025.pdf"
curl -sL -o 2025_Key_CS1_Keys.pdf "$base/2025_Key/CS1_Keys.pdf"
curl -sL -o 2025_Key_CS2_Keys.pdf "$base/2025_Key/CS2_Keys.pdf"
curl -sL -o 2024_CS124S5.pdf  "$base/2024/CS124S5.pdf"
curl -sL -o 2024_CS224S6.pdf  "$base/2024/CS224S6.pdf"
curl -sL -o 2024_CS1FinalAnswerKey.pdf "$base/2024/CS1FinalAnswerKey.pdf"
curl -sL -o 2024_CS2FinalAnswerKey.pdf "$base/2024/CS2FinalAnswerKey.pdf"
curl -sL -o 2023_cs_2023.pdf  "$base/2023/cs_2023.pdf"
curl -sL -o Answer_keys2023_CS_ANS_GATE2023.pdf "$base/Answer_keys2023/CS_ANS_GATE2023.pdf"
curl -sL -o 2022_cs_2022.pdf  "$base/2022/cs_2022.pdf"
curl -sL -o Answer_keys2022_cs_2022.pdf "$base/Answer_keys2022/cs_2022.pdf"
curl -sL -o 2021_cs_2021.pdf  "$base/2021/cs_2021.pdf"
curl -sL -o Answer_keys2021_cs_merged_2021.pdf "$base/Answer_keys2021/cs_merged_2021.pdf"
cd ../..

# 2. text sources (also listed in data/README.md)
curl -sL -o data/source_anipriyo.json https://raw.githubusercontent.com/anipriyo/gate-cse-pyq/main/data/pyqs.json
curl -sL -o data/source_gateqa.json   https://raw.githubusercontent.com/superawat/Gate_QA/main/public/questions-with-answers.json

cd data && python3 parse.py && python3 build_archive.py && python3 fetch_images.py
```

## Notes on scope

* 2023 is complete (65/65). Its image options are rendered as local figure files.
* Pre-2010 papers were partly descriptive; only questions with a definite gradeable answer
  were kept (1987: 44, 1995: 53, 2005: 90).
* 520 answers — every question of all 8 papers for which an IIT has published a key — come
  from that key and are cross-checked by `node test_keys.js`. The rest come from the two open
  corpora described in `data/README.md`.
* 14 questions were **cancelled by the institute** and awarded to everyone ("MTA"). They are
  kept as real paper questions with `mta: true` and no answer, rather than dropped or guessed.
* Questions are the property of IIT / NCB-GATE. This is an unofficial personal study tool.
