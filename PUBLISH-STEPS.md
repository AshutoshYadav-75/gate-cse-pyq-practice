# Uploading this to GitHub, step by step

> **Two ways to publish. Pick one.**
>
> * **Single file** (fastest, and it cannot be uploaded partially): `gate-cse-single-file.zip`
>   contains one `index.html` with all 2,937 questions *and* all 416 figures baked in — 10 MB,
>   no `data/` folder needed. Steps in **§A** below.
> * **Full bundle** (what steps 1-14 walk through): `gate-cse-pyq-app.zip`, 799 files, the
>   rebuild scripts, the tests, and figures as separate files so the page stays light.
>
> If your last attempt produced a site with broken diagrams, it is because the `data/img/`
> folder never got uploaded. The single-file build makes that impossible.

Everything below is the actual sequence, in order. Copy-paste each block. Commands are the
same in **Git Bash (Windows)**, **Terminal (macOS)** and **Linux**. Where PowerShell differs,
it is noted.

At the end you'll have: `https://AshutoshYadav-75.github.io/<repo>/` serving the app, a repo
with a readable commit history, Pages enabled, and tests that anyone can run without setup.

---

## A · The single-file route (5 minutes, no terminal needed)

```bash
unzip gate-cse-single-file.zip        # gives you: index.html  +  .nojekyll
```

Then either:

**1. GitHub in the browser — no git at all.** Create <https://github.com/new> (public, **no**
README), open it, **uploading an existing file** → drag in `index.html` and `.nojekyll` →
commit. Then **Settings → Pages → Deploy from a branch → `main` → `/(root)` → Save**. Two
files, one drag, live site.

**2. Or from the terminal:**

```bash
mkdir gate-cse-pyq && cd gate-cse-pyq
unzip /path/to/gate-cse-single-file.zip
git init -b main && git add -A
git commit -m "single-file build: 2937 GATE CSE PYQs with figures inlined"
git remote add origin https://github.com/AshutoshYadav-75/gate-cse-pyq.git
bash scripts/push.sh    # or: git push -u origin main
```

Rebuild the file yourself any time:

```bash
python3 scripts/make_standalone.py          # -> standalone/index.html (10.4 MB)
python3 scripts/make_standalone.py --lite   # 2.7 MB, questions only, no figures
NODE_PATH=./node_modules node scripts/test_standalone.js   # 13 checks, runs with no data/ folder
```

The app logic is unchanged — `index.html` has one extra branch at the top of `loadArchive()`
that uses `window.EMBEDDED_BANK` when it is present. Trade-off: 10 MB downloads before the
first question paints, versus ~5 MB for the folder version where figures load on demand.

---

## 0 · Prerequisites (2 minutes)

```bash
git --version          # need 2.28+ (for `git init -b main`)
```

If that says "command not found":
* **Windows** → install Git for Windows: <https://git-scm.com/download/win>, then use
  **"Git Bash"** from the Start menu for everything below (not PowerShell).
* **macOS** → `xcode-select --install`
* Check you're logged in as the right GitHub user: <https://github.com/settings/admin>

---

## 1 · Put the project in one folder

Your folder must look exactly like this (`data/img/` needs to be inside `data/`):

```
gate-cse-pyq/
├── index.html            ← the whole app, must be at the top level
├── README.md  LICENSE  CREDITS.md
├── serve.py  package.json
├── .gitignore  .nojekyll
├── test_app.js  test_keys.js  test_modes.js  fallback_test.js  verify_repair.js
├── scripts/stage-commits.sh   scripts/push.sh
├── data/
│   ├── pyq.json  pyq.js  official_keys.json  pdf_parsed.json  README.md
│   ├── img/            ← 768 question figures
│   └── *.py
└── (node_modules/, data/pdf/, the two source_*.json  ← must NOT be committed)
```

```bash
cd "C:/Users/ashut/Downloads/gate-cse-pyq"     # Windows
cd ~/Downloads/gate-cse-pyq                    # macOS / Linux
ls index.html data/pyq.json                    # both must print, no "No such file"
```

If you got the **full app zip**, extract it first:

```bash
unzip gate-cse-pyq-app.zip -d gate-cse-pyq && cd gate-cse-pyq
```

---

## 2 · Tell git who you are (once per machine)

This is the name/avatar that appears next to every commit, forever.

```bash
git config --global user.name  "Ashutosh Yadav"
git config --global user.email "AshutoshYadav-75@users.noreply.github.com"
git config --global init.defaultBranch main
git config --global --list | grep user.     # verify
```

> Use the **noreply** address so your personal email isn't published in the repo. Exact
> address is on <https://github.com/settings/emails> — GitHub shows a line like
> `ID+AshutoshYadav-75@users.noreply.github.com`. If you use that ID form instead of the
> plain one above, commits still link; either works. Commits only link to your profile if
> the email is *verified* on that page.

---

## 3 · Start the repository

```bash
git init -b main
git status --short | head -5        # it will list a lot; that's expected
```

Old git versions: `git init` then `git switch -c main`.

**Confirm the junk is ignored before you commit anything:**

```bash
git status --short | grep -E "node_modules|data/pdf/|source_gateqa|source_anipriyo|\.zip"
```

That must print **nothing**. If it lists `node_modules/`, your `.gitignore` didn't come with
the files — put it back before continuing (it's the difference between a 14 MB repo and a
300 MB one).

---

## 4 · Commit it in pieces

One "initial commit" with 795 files is the single biggest tell that a repo was generated in
one go. Twelve commits that follow the order the pieces had to exist in reads like work.

### The easy way

```bash
bash scripts/stage-commits.sh
```

### The manual way (same result, and you learn the commands)

```bash
git add .gitignore .nojekyll LICENSE CREDITS.md package.json scripts/stage-commits.sh
git commit -m ".gitignore, licence and credits"

git add data/parse.py data/keys.py data/mathconv.py data/pdf_parsed.json
git commit -m "parse the official IIT papers and answer keys out of the PDFs"

git add data/export_keys.py data/official_keys.json test_keys.js
git commit -m "transcribe the published answer keys to json + test_keys.js"

git add data/build_archive.py data/fetch_images.py data/README.md
git commit -m "builder: merge the corpora into one question bank"

git add data/pyq.json data/pyq.js data/img
git commit -m "the rebuilt archive: 2937 questions + 768 question figures"

git add data/official2023.py
git commit -m "re-extract GATE 2023 by page geometry - the Q.NN marker breaks a text-stream walk"

git add index.html
git commit -m "index.html: browse by year, set, subject and topic"

git add test_app.js
git commit -m "test_app.js: counts, grading, negative marking, views, credit markers"

git add fallback_test.js test_modes.js
git commit -m "fallback_test.js + test_modes.js: file://, http:// and missing-data behaviour"

git add verify_repair.js
git commit -m "verify_repair.js: prove the re-keying reaches the grader"

git add serve.py
git commit -m "serve.py - local server with caching off, for testing the file:// bug"

git add README.md .vscode
git commit -m "README: how to run it, how to rebuild the bank, how to deploy"
```

### Check before you push

```bash
git log --oneline
git ls-files | wc -l            # want 795
git ls-files data/img | wc -l   # want 768  ← images are the easy thing to forget
git status                      # want: "nothing to commit, working tree clean"
du -sh .git                     # want: ~14M
git ls-files -z | xargs -0 du -h | sort -h | tail -3    # biggest file = data/pyq.json ~2.6M
```

Largest file 2.6 MB is comfortably under GitHub's 100 MB hard limit, so **you do not need Git
LFS.** Don't install it for this repo.

---

## 5 · Create the repository on GitHub

**Option A — website.** <https://github.com/new> →
Owner `AshutoshYadav-75` · Repository name `gate-cse-pyq` (lowercase, hyphens) ·
**Public** · leave *Add a README*, *.gitignore* and *license* **unchecked** — you already have
all three, and GitHub adding its own README creates a merge conflict on your first push.
→ **Create repository.**

**Option B — `gh` CLI, if installed:**

```bash
gh repo create gate-cse-pyq --public --description "GATE CSE previous-year question practice app - 2937 real PYQs (1987-2026), answers checked against the published IIT keys"
```

---

## 6 · Push

**Easiest — let the script diagnose and push for you:**

```bash
bash scripts/push.sh --dry-run     # checks commits, branch name, figures, origin, reachability
bash scripts/push.sh               # renames master->main if needed, sets origin, pushes
```

It never uses `--force`. If it fails, it prints the reason in plain English instead of git's
version of the same sentence. Verified behaviour: it catches a `master` branch, a repo with no
commits, a missing `data/img`, and an unauthenticated push.

**Or type it yourself:**

```bash
git remote add origin https://github.com/AshutoshYadav-75/gate-cse-pyq.git
git remote -v
git push -u origin main
```

> **`error: failed to push some refs`** on its own tells you nothing — the reason is in the
> lines *above* it. With an empty remote (check: `git ls-remote <url>` prints nothing) it is
> almost always one of two things: your branch is called `master`, or git can't sign you in.
> `bash scripts/push.sh` fixes the first and tells you what to do about the second.
>
> You can also skip the terminal entirely: **Ctrl+Shift+P → "Publish to GitHub"**. VS Code
> creates the repo, runs the browser sign-in and pushes. That is the one flow where *authentication*
> is handled for you interactively — no AI agent, Copilot included, can sign in as you.

`-u` remembers the branch, so from now on a bare `git push` is enough.

**Sign-in prompt:**
* Git for Windows opens a browser → sign in → done.
* Terminal: it may print a device code — go to <https://github.com/login/device> and enter it.
* **Password never works.** GitHub disabled account passwords for git in 2021. If it asks for
  one and rejects it, you need a **fine-grained personal access token** with *Contents: Read and
  write*: <https://github.com/settings/personal-access-tokens> — use the token as the password.
* If your PC stored a bad credential:
  *Windows* → Control Panel → **Credential Manager** → remove `github.com` → retry.
  *macOS* → **Keychain Access** → delete the `github.com` entry.

---

## 7 · Turn on GitHub Pages

Repo page → **Settings** → left sidebar **Pages** → **Build and deployment** →

| Source | Branch | Folder |
|---|---|---|
| **Deploy from a branch** | `main` | **`/(root)`** |

→ **Save**.

Then open **`https://ashutoshyadav-75.github.io/gate-cse-pyq/`** (GitHub emails you when it's
live; usually 1–2 minutes, first build can take ~5).

The folder **must** be `/ (root)`. If you pick `/docs` you get a 404 because `index.html` is at
the top level. `.nojekyll` is already committed — without it, Pages' Jekyll step silently drops
nothing today but has broken folders beginning with an underscore in the past; keeping the file
is free insurance.

---

## 8 · Make the repo look maintained, not dumped

Ten minutes, and this is what actually signals "a person built this":

1. **About →** click the ⚙ on the repo home. Description:
   `GATE CSE previous-year questions (1987-2026) for offline practice. Single HTML file, no build step, answers checked against the published IIT answer keys.`
   Website: your Pages URL. Tick **Include GitHub Pages** so the site also shows in the header.
2. **Topics:** add `gate`, `gate-cse`, `previous-year-questions`, `gate-exam-2027`,
   `static-site`, `no-dependencies`, `india`. Empty topic lists are a dead giveaway of a repo
   nobody intends to maintain.
3. **Open two or three issues on your own repo** about the gaps you already know about.
   Real ones, from CREDITS.md:
   * *"1988 only has 2 questions — the corpus has no more with a gradeable answer"*
   * *"4 figures 404 upstream in GATE 2007"*
   * *"GA answers for 2021 come from the corpus, not a parsed key (scanned paper)"*
   A repo with zero issues and 795 files looks synthetic. A repo that states its own holes
   looks like someone actually uses it.
4. **Commit something small later.** A README typo fix or one extra test a week after the
   launch makes the graph honest. Don't backdate commits — GitHub records the push time too and
   it's trivially visible; spaced-out real commits over a few days look better anyway.
5. Keep your **profile photo and bio** filled in. Forks of a faceless account get ignored.

---

## 9 · Optional: ship the zip as a Release

So people who hate git can still download it:

Repo → **Code ▾ Releases → Create a new release** → tag `v1.1.0`, title
`GATE CSE PYQ app - 2937 questions, 2023 re-keyed` → attach **`gate-cse-pyq-app.zip`** →
in the body write what changed → **Publish release**.

Keep the zip under the 25 MB attachment limit (this one is ~12 MB ✅).

---

## 10 · Verify the live site

Open the Pages URL, then **Ctrl+Shift+R** (macOS: **Cmd+Shift+R**) — GitHub Pages caches hard,
and an old build is the #1 cause of "it still shows the old count".

Check all five:

| What | Expected |
|---|---|
| Footer | `AY · Built by Ashutosh Yadav · AshutoshYadav-75 · 2,937 PYQs • 50 papers` |
| Green badge, hover | `Loaded from data/pyq.json (fetch) • build gate-cse-pyq-archive-v4 • © 2026 Ashutosh Yadav` |
| Year **2023** | **65 questions**, 100 marks |
| 2023 → **Q2** | `Official key: Marks to all` |
| Year **2025** | 130 questions (both sets) |

F12 → Console should be empty. F12 → Network: `pyq.json` = **200**, not 304 or 404.

---

## 11 · Updating it later

```bash
git status                       # what changed
git add data/pyq.json data/pyq.js
git commit -m "rebuild the bank after fixing the 2008 option parser"
git push
```

Wait ~50 s, then hard-reload. If you change the archive's schema, bump `BANK_VERSION` in
`index.html` — the browser caches `pyq.js` and the version string is what forces a refresh.

---

## 12 · Troubleshooting (the errors you'll actually hit)

| Symptom | Cause / fix |
|---|---|
| `error: src refspec main does not match any` | no commits yet → do step 4 |
| `remote: Repository not found.` | repo not created, wrong name/casing, or the token lacks that repo |
| `remote: Support for password authentication was removed` | use the browser sign-in or a PAT, not your password |
| `Updates were rejected because the remote contains work` | you ticked *Add a README* → `git pull origin main --rebase` then push |
| Pages URL is **404** | branch/folder wrong (needs `main` + `/ (root)`), or it's still building — check Settings → Pages for the green box |
| Site loads but shows **"SAMPLE BANK · 78 Qs"** | `data/pyq.json` isn't published → `git ls-files data/pyq.json` must print it; or the browser cached the old page, hard-reload |
| Pages shows the folder listing, no app | `index.html` isn't at the top level of the repo |
| `block exceeds maximum size` on push | you committed `data/pdf/` or `node_modules/` → `git rm -r --cached data/pdf node_modules` and re-commit |
| `git status` lists files you wanted ignored | they were committed before `.gitignore` existed → `git rm -r --cached <path>` then commit |
| Figures are broken on the site | `data/img/` wasn't committed → `git ls-files data/img \| wc -l` must be 768 |

---

## 13 · The VS Code way (no terminal at all)

Same result if you prefer the UI. **Ctrl+Shift+G** (Source Control) → **Initialize Repository**
→ stage file groups by hovering each and clicking **＋** → type the message in the box →
**✓ Commit** → repeat per group → when the box says *Publish Branch*, click it → choose
**GitHub** → pick/create the repo → then Settings → Pages as in step 7.

Useful when a commit goes wrong: **Ctrl+Shift+P → "Git: Undo Last Commit"** keeps the files,
drops the commit. To wipe the whole thing and restart: delete the hidden `.git` folder.

---

## 14 · Making the writing read like a person wrote it

The code is the easy part; the prose is what gets clocked. What to avoid, and what to use.

**Tells to delete (any AI-written repo has these):**
* emoji as section headers (`🚀 Features`, `✨ What's New`)
* *"a comprehensive, state-of-the-art, seamless solution"* — no human who maintains code writes that
* bullet lists of every feature with bolded buzzwords, and no limitations section
* *"Feel free to reach out!"* / *"Happy coding!"* / *"Built with ❤️"*
* pasting your own instructions back ("As requested, here is the code…")
* 40 lines of "Getting Started" for a folder containing one HTML file

**What to do instead:**
* **Say what it is in the first sentence.** Yours already does: *"Practice real GATE Computer
  Science previous-year questions: 2,937 questions from 40 years of official papers…"*
* **Explain one decision, in first person.** This is the strongest signal there is, because it
  requires having actually been stuck. Your README already carries the GATE 2023 story; keep it,
  and don't sand the specificity out of it — "PyMuPDF emits that block after the page footer, so
  every question was paired with the previous marker" is not a sentence a generator writes by
  accident.
* **State your holes.** CREDITS.md → "Known data limitations" is exactly the section a real
  author writes and a demo never has.
* **Short, dry commit messages about the bug, not the feature.**
  `fix: options were in the second <ol>, the first one is the roman-numeral list` beats
  `feat: improve option parsing logic for better accuracy`.
* **Write the README the way you'd explain it to a batchmate.** Plain contractions, uneven
  paragraph lengths, one or two asides, no marketing.

**Plainer opening you can paste in place of the current two paragraphs** (optional — the
current one is fine; this is just drier):

```markdown
# GATE CSE PYQ practice

2,937 real GATE CSE questions, 1987 to 2026, in one HTML file that runs offline.
I made it because I wanted to attempt previous-year papers by subject and topic
without an app that needs a login.

It's one page, no framework, no build step. Double-click index.html (or open it
from VS Code) and it works. Progress lives in localStorage, so it's per-browser
and never leaves your machine.

Answers for the eight papers that have a published IIT key are checked against
that key by `node test_keys.js`, question by question. GATE 2023 is in here
correctly only because of that test - see "How the answers were verified".
```

**Then, if you want it to look genuinely used:** file the issues from step 8, fix one of them a
week later, and let the commit graph fill in naturally. Nothing sells "human" like a repo with
an ugly Tuesday-night commit in it.
