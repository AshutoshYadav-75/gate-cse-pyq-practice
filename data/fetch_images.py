#!/usr/bin/env python3
"""Download question figures used by the archive into data/img/ (kept relative to app root)."""
import json, re, os, sys, urllib.request, concurrent.futures as cf

BASE = os.path.dirname(os.path.abspath(__file__))
ANI = json.load(open(os.path.join(BASE, 'source_anipriyo.json')))
GO = json.load(open(os.path.join(BASE, 'source_gateqa.json')))

jobs = {}  # local_rel_path -> url
for q in ANI['questions']:
    for m in re.finditer(r'<img[^>]*src="([^"]+)"', q.get('text', '') + q.get('solution', '') + ' '.join(q.get('options') or [])):
        src = m.group(1)
        if src.startswith('http'):
            continue
        rel = src.lstrip('/')            # data/img/GATE/CS/...
        jobs[rel] = 'https://raw.githubusercontent.com/anipriyo/gate-cse-pyq/main/' + rel

for q in GO:
    for m in re.finditer(r'<img[^>]*src="([^"]+)"', q.get('question', '')):
        src = m.group(1)
        name = os.path.basename(src)
        rel = 'data/img/go/' + name
        jobs[rel] = 'https://raw.githubusercontent.com/superawat/Gate_QA/main/public/question-images/' + name

print(f"{len(jobs)} figures to fetch", flush=True)
ok = fail = skip = 0
errs = []

def fetch(item):
    rel, url = item
    dst = os.path.join(BASE, rel)
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        return ('skip', rel, 0)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=45) as r:
            data = r.read()
        if len(data) < 40:
            return ('fail', rel, 'empty')
        with open(dst, 'wb') as f:
            f.write(data)
        return ('ok', rel, len(data))
    except Exception as e:
        return ('fail', rel, str(e)[:80])

with cf.ThreadPoolExecutor(max_workers=16) as ex:
    for state, rel, info in ex.map(fetch, jobs.items()):
        if state == 'ok': ok += 1
        elif state == 'skip': skip += 1
        else:
            fail += 1
            if len(errs) < 8: errs.append((rel, info))
        if (ok + fail + skip) % 100 == 0:
            print(f"progress {ok+fail+skip}/{len(jobs)} ok={ok} fail={fail}", flush=True)

print(f"DONE ok={ok} skip={skip} fail={fail}", flush=True)
for e in errs: print("ERR", e)
