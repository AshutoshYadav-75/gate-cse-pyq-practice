#!/usr/bin/env bash
# push.sh — diagnose and push this repo to GitHub.  Run from the project folder:
#
#     bash scripts/push.sh                    # check everything, then push
#     bash scripts/push.sh --dry-run          # check only, do not push
#
# It never uses --force, never deletes a file, and prints plain English when a
# step fails.  If it says "sign in required", that part is yours: GitHub will not
# let any script (Copilot included) authenticate as you.
set -uo pipefail

REPO_URL="https://github.com/AshutoshYadav-75/gate-cse-pyq.git"
DRY=""
[ "${1:-}" = "--dry-run" ] && DRY=1

say()  { printf '\n\033[1m%s\033[0m\n' "$1"; }
ok()   { printf '  ok    %s\n' "$1"; }
bad()  { printf '  !!    %s\n' "$1"; }
info() { printf '        %s\n' "$1"; }

# ------------------------------------------------------------------ 1. are we
# ---------------------------------------------------------------------- ready?
say "1 · checking the local repo"
if ! git rev-parse --git-dir >/dev/null 2>&1; then
  bad "this folder is not a git repository"
  info "run:  git init -b main   then   bash scripts/stage-commits.sh"
  exit 1
fi
if ! git rev-parse --verify -q HEAD >/dev/null; then
  bad "the repo exists but has NO commits yet - there is nothing to push"
  info "run:  bash scripts/stage-commits.sh"
  info "if that prints nothing useful, you are in the wrong folder: index.html"
  info "must be next to this scripts/ folder (pwd should end in gate-cse-pyq)"
  exit 1
fi
N=$(git rev-list --count HEAD)
F=$(git ls-files | wc -l | tr -d ' ')
IMG=$(git ls-files data/img | wc -l | tr -d ' ')
ok "$N commits, $F tracked files"
[ "$IMG" -gt 0 ] && ok "$IMG question figures tracked" || bad "no figures tracked - data/img was never committed"
[ "$F" -gt 700 ] || bad "only $F files tracked; expected ~796"
for must in index.html data/pyq.json data/pyq.js .nojekyll; do
  git ls-files --error-unmatch "$must" >/dev/null 2>&1 && ok "$must is tracked" || bad "$must is MISSING - the site will 404"
done
DIRTY=$(git status --porcelain 2>/dev/null | grep -v '^?? scripts/push.sh$' | head -6)
if [ -n "$DIRTY" ]; then
  bad "uncommitted changes exist - the push would not contain them"
  echo "$DIRTY" | sed 's/^/        /'
  info "commit them with:  git add -A && git commit -m '...'   (or discard: git checkout -- <file>)"
fi

# --------------------------------------------------------------------- 2. branch
say "2 · branch"
BR=$(git branch --show-current)
if [ "$BR" != "main" ]; then
  info "current branch is '$BR' - GitHub Pages and the README assume 'main'"
  [ -n "$DRY" ] && info "(dry run: would rename it)" || { git branch -M main && ok "renamed '$BR' -> main"; }
else
  ok "on main"
fi

# ---------------------------------------------------------------------- 3. remote
say "3 · remote"
CUR=$(git remote get-url origin 2>/dev/null || echo "")
if [ -z "$CUR" ]; then
  [ -n "$DRY" ] && info "(dry run: would add origin)" || { git remote add origin "$REPO_URL"; ok "added origin"; }
elif [ "$CUR" != "$REPO_URL" ]; then
  bad "origin points somewhere else: $CUR"
  [ -n "$DRY" ] || { git remote set-url origin "$REPO_URL"; ok "re-pointed origin to $REPO_URL"; }
else
  ok "origin = $REPO_URL"
fi

if command -v curl >/dev/null 2>&1; then
  CODE=$(curl -s -o /dev/null -w '%{http_code}' -m 15 "$REPO_URL" 2>/dev/null || echo 000)
  case "$CODE" in
    200|301|302) ok "GitHub is reachable and the repository exists" ;;
    404)         bad "GitHub says that repository does not exist (404) - create it at https://github.com/new first" ;;
    000)         info "no network check available (offline sandbox?)" ;;
    *)           info "repository endpoint returned HTTP $CODE" ;;
  esac
fi

[ -n "$DRY" ] && { say "dry run complete - nothing pushed"; exit 0; }

# ---------------------------------------------------------------------- 4. push
say "4 · pushing"
OUT=$(git push -u origin main 2>&1); RC=$?
echo "$OUT" | sed 's/^/      /'
[ $RC -eq 0 ] && { say "done."; info "live at https://ashutoshyadav-75.github.io/gate-cse-pyq/ once you enable Settings -> Pages -> main -> / (root)"; exit 0; }

# ----------------------------------------------------------- 5. translate failure
say "what went wrong, and the fix"
if echo "$OUT" | grep -qiE "could not read (Username|Password)|authentication failed|invalid username or password|terminal prompts disabled"; then
  bad "GitHub needs you to sign in - a script cannot do this part as you"
  info "Easiest:  install GitHub CLI, run  gh auth login  (browser), then re-run this script"
  info "Or:       create a fine-grained token at https://github.com/settings/personal-access-tokens"
  info "          with  Contents: Read and write  on THIS repo, then push and paste it as the password"
  info "Windows:  if it signs in as the WRONG account, clear it in Control Panel -> Credential"
  info "          Manager -> remove the github.com entry, then try again"
elif echo "$OUT" | grep -qiE "permission denied|403"; then
  bad "your GitHub account does not have write access to that repository"
  info "check the owner name is spelled exactly AshutoshYadav-75 and that you are signed in as it"
elif echo "$OUT" | grep -qiE "repository not found|404"; then
  bad "repository not found - create it at https://github.com/new (public, no README)"
elif echo "$OUT" | grep -qiE "non-fast-forward|fetch first|rejected.*remote contains"; then
  bad "the remote has commits you don't have (you ticked 'Add a README')"
  info "run:  git pull origin main --rebase   then re-run this script"
elif echo "$OUT" | grep -qiE "RPC failed|curl [0-9]+|unexpected disconnect|the remote end hung up"; then
  bad "the upload was interrupted - usually a flaky connection on the 14 MB payload"
  info "run:  git config --global http.postBuffer 524288000"
  info "then: git -c http.version=HTTP/1.1 push -u origin main"
elif echo "$OUT" | grep -qiE "GH001|large files"; then
  bad "a committed file is too large - you likely committed data/pdf or node_modules"
  info "run:  git rm -r --cached data/pdf node_modules && git commit -m 'keep big inputs out' && re-push"
else
  bad "unrecognised failure - paste the block above to whoever is helping you"
fi
exit $RC
