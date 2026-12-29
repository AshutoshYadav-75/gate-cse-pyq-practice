#!/usr/bin/env python3
"""make_complete_bundle.py — build the ONE archive that contains the whole project.

Writes  gate-cse-pyq-complete.zip :
  * every app file, the data folder and all 768 figures
  * every document (README, PUBLISH-STEPS, CREDITS, LICENSE, data/README)
  * every test suite and helper script
  * the GitHub files (.gitignore, .nojekyll, package.json, .vscode)
  * deploy/index.html + deploy/.nojekyll  -> the self-contained single-file alternative
  * START-HERE.txt at the root

Fails loudly on a duplicate path or a missing expected file, because a silently
incomplete bundle is exactly what broke the first GitHub deploy.
"""
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "gate-cse-pyq-complete.zip")
LIST = "/tmp/full_list.txt"
START = "/tmp/START-HERE.txt"

MUST = [
    "index.html", "README.md", "CREDITS.md", "LICENSE", "PUBLISH-STEPS.md",
    ".gitignore", ".nojekyll", "package.json", "serve.py",
    "test_app.js", "test_keys.js", "test_modes.js", "fallback_test.js", "verify_repair.js",
    "scripts/stage-commits.sh", "scripts/push.sh", "scripts/make_standalone.py",
    "scripts/test_standalone.js", "scripts/check_deploy_folder.js",
    "data/pyq.json", "data/pyq.js", "data/official_keys.json", "data/pdf_parsed.json",
    "data/README.md", "data/build_archive.py", "data/keys.py", "data/export_keys.py",
    "data/official2023.py", "data/parse.py", "data/mathconv.py", "data/fetch_images.py",
    "deploy/index.html", "deploy/.nojekyll",
]


def main():
    entries = []
    seen = set()

    def add(arcname, path):
        if arcname in seen:
            raise SystemExit(f"duplicate archive path: {arcname}")
        if not os.path.isfile(path):
            raise SystemExit(f"missing source for {arcname}: {path}")
        seen.add(arcname)
        entries.append((arcname, path))

    add("START-HERE.txt", START)
    with open(LIST) as f:
        for line in f:
            rel = line.strip()
            if not rel or rel.startswith("deploy/"):
                continue
            add(rel, os.path.join(ROOT, rel))

    for dirpath, _dirs, files in os.walk(os.path.join(ROOT, "data", "img")):
        for fn in sorted(files):
            full = os.path.join(dirpath, fn)
            add(os.path.relpath(full, ROOT).replace(os.sep, "/"), full)

    add("deploy/index.html", os.path.join(ROOT, "deploy", "index.html"))
    add("deploy/.nojekyll", os.path.join(ROOT, "deploy", ".nojekyll"))

    missing = [m for m in MUST if m not in seen]
    if missing:
        raise SystemExit("expected files NOT in the bundle: " + ", ".join(missing))

    if os.path.exists(OUT):
        os.remove(OUT)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for arcname, path in entries:
            z.write(path, arcname)

    check = zipfile.ZipFile(OUT)
    bad = check.testzip()
    if bad:
        raise SystemExit(f"corrupt member: {bad}")
    imgs = len([n for n in check.namelist() if n.startswith("data/img/")])
    mb = os.path.getsize(OUT) / 1e6
    print(f"gate-cse-pyq-complete.zip : {len(check.namelist())} files, {mb:.2f} MB")
    print(f"  figures   : {imgs}")
    print(f"  must-haves: all {len(MUST)} present")
    print(f"  duplicates: none")
    print(f"  crc       : intact")


if __name__ == "__main__":
    sys.exit(main())
