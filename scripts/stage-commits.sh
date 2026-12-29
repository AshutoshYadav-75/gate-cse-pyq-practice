#!/usr/bin/env bash
# stage-commits.sh — turn the finished project into a readable commit history.
#
# Run from inside the project folder:      bash scripts/stage-commits.sh
# Undo everything it did:                 rm -rf .git
#
# It does not touch any project file. It only runs git add / git commit.
# Works in Git Bash (Windows), Terminal (macOS) and Linux shells.
set -uo pipefail

in_repo() { git rev-parse --git-dir >/dev/null 2>&1; }
commit() {  # commit "message" path [path...]   -> skipped if nothing changed
  local msg="$1"; shift
  git add -A -- "$@" 2>/dev/null || true
  if git diff --cached --quiet; then
    printf '   (nothing to commit)  %s\n' "$msg"
    return 0
  fi
  git commit -q -m "$msg"
  printf '  ok  %-70s %s\n' "$msg" "$(git log -1 --format=%h)"
}

if ! in_repo; then
  git init -q -b main
  echo "initialised an empty repo on branch main"
else
  echo "existing repo detected - adding commits to it"
fi

# --- the order below is roughly the order the pieces had to be built in,
# --- which is why the history makes sense when someone reads it.
commit ".gitignore, licence and credits" \
  .gitignore .nojekyll LICENSE CREDITS.md package.json scripts

commit "parse the official IIT papers and answer keys out of the PDFs" \
  data/parse.py data/keys.py data/mathconv.py data/pdf_parsed.json

commit "transcribe the published answer keys to json + test_keys.js" \
  data/export_keys.py data/official_keys.json test_keys.js

commit "builder: merge the corpora into one question bank" \
  data/build_archive.py data/fetch_images.py data/README.md

commit "the rebuilt archive: 2937 questions + 768 question figures" \
  data/pyq.json data/pyq.js data/img

commit "re-extract GATE 2023 by page geometry - the Q.NN marker breaks a text-stream walk" \
  data/official2023.py

commit "index.html: browse by year, set, subject and topic" \
  index.html

commit "test_app.js: counts, grading, negative marking, views, credit markers" \
  test_app.js

commit "fallback_test.js + test_modes.js: file://, http:// and missing-data behaviour" \
  fallback_test.js test_modes.js

commit "verify_repair.js: prove the re-keying reaches the grader" \
  verify_repair.js

commit "serve.py - local server with caching off, for testing the file:// bug" \
  serve.py

commit "README: how to run it, how to rebuild the bank, how to deploy" \
  README.md PUBLISH-STEPS.md .vscode

echo
echo "done. history:"
git log --oneline --date=short --pretty='%h  %ad  %s'
echo
echo "now: git remote add origin https://github.com/AshutoshYadav-75/<repo>.git && git push -u origin main"
