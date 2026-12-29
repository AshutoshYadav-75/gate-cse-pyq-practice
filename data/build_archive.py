#!/usr/bin/env python3
"""
Build the unified GATE CSE PYQ archive (data/pyq.json) for the practice app.

Sources:
  source_anipriyo.json : 2014-2026, 23 official papers, 65 Q each, with written solutions
  source_gateqa.json   : 1987-2013 legacy CSE/IT papers (GATE Overflow corpus, official keys)
  pdf_parsed.json      : my own parse of the official IIT PDFs 2021-2026 (answer-key authority)
Output:
  pyq.json  : {meta, questions:[...]} in the app's question schema
"""
import json, re, os, sys, html, unicodedata
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))

SUBJ_MAP = {   # source subject name -> app subject key
    'General Aptitude': 'GA',
    'Engineering Mathematics': 'MA',
    'Digital Logic': 'DL',
    'Computer Organization and Architecture': 'COA',
    'Programming and Data Structures': 'PDS',
    'Algorithms': 'ALGO',
    'Theory of Computation': 'TOC',
    'Compiler Design': 'CD',
    'Operating System': 'OS',
    'Databases': 'DBMS',
    'Computer Networks': 'CN',
    'Software Engineering': 'SE',
    'Web Technology': 'SE',
}

# GATE Overflow tag -> app subject key (checked in listed order)
TAG_SUBJ = [
    ('general-aptitude', 'GA'), ('verbal-aptitude', 'GA'), ('quantitative-aptitude', 'GA'),
    ('analytical-aptitude', 'GA'), ('spatial-aptitude', 'GA'), ('data-interpretation', 'GA'),
    ('numerical-ability', 'GA'), ('aptitude', 'GA'),
    ('compiler-design', 'CD'), ('lexical-analysis', 'CD'), ('syntax-analysis', 'CD'),
    ('parsing', 'CD'), ('syntax-directed-translation', 'CD'), ('intermediate-code-generation', 'CD'),
    ('code-optimization', 'CD'), ('runtime-environments', 'CD'),
    ('theory-of-computation', 'TOC'), ('formal-languages', 'TOC'), ('toc', 'TOC'),
    ('automata', 'TOC'), ('regular-language', 'TOC'), ('context-free-grammar', 'TOC'),
    ('context-free-languages', 'TOC'), ('turing-machine', 'TOC'), ('undecidability', 'TOC'),
    ('computability', 'TOC'), ('pumping-lemma', 'TOC'),
    ('databases', 'DBMS'), ('database-management-system', 'DBMS'), ('normalization', 'DBMS'),
    ('sql', 'DBMS'), ('er-model', 'DBMS'), ('transaction-processing', 'DBMS'), ('indexing', 'DBMS'),
    ('operating-system', 'OS'), ('operating-systems', 'OS'), ('process-scheduling', 'OS'),
    ('deadlock', 'OS'), ('memory-management', 'OS'), ('virtual-memory', 'OS'),
    ('file-systems-and-directory-structure', 'OS'), ('file-management', 'OS'), ('paging', 'COA'),
    ('computer-networks', 'CN'), ('networks', 'CN'), ('tcp-ip', 'CN'), ('application-layer', 'CN'),
    ('transport-layer', 'CN'), ('network-layer', 'CN'), ('data-link-layer', 'CN'),
    ('physical-layer', 'CN'), ('network-security', 'CN'), ('wireless-technology', 'CN'),
    ('co-and-architecture', 'COA'), ('computer-organization-and-architecture', 'COA'),
    ('machine-instructions', 'COA'), ('addressing-modes', 'COA'), ('cache-memory', 'COA'),
    ('pipelining', 'COA'), ('io-system', 'COA'), ('digital-logic', 'DL'),
    ('boolean-algebra', 'DL'), ('combinational-circuit', 'DL'), ('logic-gates', 'DL'),
    ('sequential-circuit', 'DL'), ('flip-flops', 'DL'), ('number-system', 'DL'), ('k-map', 'DL'),
    ('algorithms', 'ALGO'), ('algorithm-design-strategy', 'ALGO'), ('asymptotic-complexity', 'ALGO'),
    ('dynamic-programming', 'ALGO'), ('greedy-method', 'ALGO'), ('graph-search', 'ALGO'),
    ('hashing', 'ALGO'), ('sorting', 'ALGO'), ('data-structures', 'PDS'),
    ('data-structure', 'PDS'), ('binary-tree', 'PDS'), ('trees', 'PDS'), ('stacks-and-queues', 'PDS'),
    ('linked-list', 'PDS'), ('programming-in-c', 'PDS'), ('c-programming', 'PDS'), ('recursion', 'PDS'),
    ('arrays-and-pointers', 'PDS'), ('matrices-and-determinants', 'MA'),
    ('linear-algebra', 'MA'), ('eigen-value', 'MA'), ('group-theory', 'MA'),
    ('generating-function', 'MA'), ('calculus', 'MA'), ('differential-equations', 'MA'),
    ('complex-analysis', 'MA'), ('numerical-accuracy', 'MA'), ('numerical-methods', 'MA'),
    ('probability', 'MA'), ('random-variable', 'MA'), ('distributions', 'MA'),
    ('conditional-probability', 'MA'), ('expectation', 'MA'), ('statistics', 'MA'),
    ('combinatorics', 'MA'), ('graph-theory', 'MA'), ('predicate-logic', 'MA'),
    ('propositional-logic', 'MA'), ('first-order-logic', 'MA'), ('set-theory', 'MA'),
    ('relations', 'MA'), ('functions', 'MA'), ('discrete-mathematics', 'MA'),
    ('engineering-mathematics', 'MA'), ('counting', 'MA'),
    ('software-engineering', 'SE'), ('web-technology', 'SE'),
]

from mathconv import latex_to_text, strip_math_delims, clean_html, plain, sig, sim

# (text/HTML/LaTeX normalisation lives in mathconv.py)

# ----------------------------- GateQA conversion -----------------------------
OL_RE = re.compile(r'<ol[^>]*>(.*?)</ol>', re.S | re.I)
LI_RE = re.compile(r'<li[^>]*>(.*?)</li>', re.S | re.I)

def go_year_set_title(q):
    t = q.get('title', '') or ''
    m = re.search(r'GATE\s+(CSE|IT)\s+(\d{4})(?:\s*\|\s*Set\s*(\d)|\s+Set\s*(\d))?', t)
    year = setn = None
    if m:
        year = int(m.group(2)); setn = m.group(3) or m.group(4)
    yf = q.get('year')
    if isinstance(yf, int):
        year = year or yf
    elif isinstance(yf, str):
        mm = re.search(r'(\d{4})', yf)
        if mm:
            year = year or int(mm.group(1))
        ms = re.search(r'set\s*(\d)', yf, re.I)
        if ms:
            setn = setn or ms.group(1)
    if not setn and q.get('cse_set'):
        try:
            setn = str(int(q['cse_set']))
        except Exception:
            setn = str(q['cse_set'])
    m2 = re.search(r'Question:\s*([\d.]+|[IVX]+|[A-C])', t, re.I)
    raw = m2.group(1) if m2 else ''
    return year, str(setn), raw, ('IT' if (m and m.group(1) == 'IT') else 'CSE')

def go_subject(q, text):
    tags = set(t.lower() for t in (q.get('tags') or []))
    # GA if any aptitude tag present (strongest signal)
    if tags & {'general-aptitude', 'verbal-aptitude', 'quantitative-aptitude', 'analytical-aptitude',
               'spatial-aptitude', 'data-interpretation', 'numerical-ability'}:
        return 'GA'
    low = text.lower()
    for tag, subj in TAG_SUBJ:
        if tag in tags:
            return subj
    kw = [('dfa', 'TOC'), ('nfa', 'TOC'), ('turing', 'TOC'), ('regular language', 'TOC'),
          ('context-free', 'TOC'), ('deadlock', 'OS'), ('page fault', 'OS'), ('tlb', 'OS'),
          ('normal form', 'DBMS'), ('sql', 'DBMS'), ('tcp', 'CN'), ('subnet', 'CN'),
          ('cache', 'COA'), ('pipeline', 'COA'), ('flip-flop', 'DL'), ('k-map', 'DL'),
          ('binary search tree', 'PDS'), ('linked list', 'PDS'), ('quicksort', 'ALGO'),
          ('dijkstra', 'ALGO'), ('eigenvalue', 'MA'), ('probability', 'MA'), ('parser', 'CD')]
    for k, s in kw:
        if k in low:
            return s
    return 'MA'

def parse_go(q):
    raw = q['question']
    opts = []
    # GATE Overflow marks the answer list with "list-style-type:upper-alpha" and uses
    # roman lists (upper-roman / lower-roman) for the assertion or statement block that
    # belongs to the question body.  Taking the FIRST <ol> therefore turned "I / II / III"
    # into the options and pushed the real key (usually D) out of range, which made the
    # question look ungradeable and dropped it.  Prefer the alpha list when both exist.
    lists = list(OL_RE.finditer(raw))
    ol = None
    for m in lists:
        tag = raw[max(0, m.start() - 120):m.start() + 40].lower().replace(' ', '')
        if 'upper-alpha' in tag:
            ol = m
            break
    if ol is None and lists:
        ol = lists[0]
    if ol:
        items = LI_RE.findall(ol.group(1))
        opts = [clean_html(i) for i in items]
        body = raw[:ol.start()] + ' ' + raw[ol.end():]
    else:
        body = raw
    text = clean_html(body)
    if not opts:
        m = re.search(r'\(\s*A\s*\)', text)
        if m:
            head = text[:m.start()].strip()
            tail = text[m.start():]
            parts = re.split(r'\(\s*([A-E])\s*\)', tail)
            if len(parts) >= 3:
                seq, vals = parts[1::2], parts[2::2]
                if ''.join(seq).startswith('A') and len(seq) >= 2:
                    opts = [p.strip() for p in vals]
                    text = head
    return text, opts

def _parse_key(raw):
    """Official key text -> (kind, value).  Mirrors keys.parse_key; duplicated on
    purpose so that rebuilding the archive needs nothing but the standard library."""
    raw = (raw or '').strip()
    if not raw or raw.upper() == 'MTA':
        return ('mta', None)
    parts = [p.strip() for p in re.split(r'\s+or\s+|\s+OR\s+', raw)]
    kinds = []
    for p in parts:
        letters = re.findall(r'\b([A-D])\b', p)
        nums = re.findall(r'-?\d+(?:\.\d+)?', p)
        if letters and not re.search(r'\d\s*to\s*\d', p):
            kinds.append(('letters', [ord(c) - 65 for c in letters]))
        elif len(nums) >= 2:
            kinds.append(('numeric', (float(nums[0]), float(nums[-1]))))
        else:
            kinds.append(('unknown', p))
    if len(kinds) > 1:
        if kinds[0][0] == 'letters':
            return ('altsets', [v for _, v in kinds])
        if kinds[0][0] == 'numeric':
            return ('numalts', [v for _, v in kinds])
    return kinds[0]


def norm_answer(q, opts, typ):
    """-> (type, answer_list, range) or None if ungradeable."""
    a = q.get('answer')
    meta = q.get('answer_meta') or {}
    tol = (meta.get('tolerance') or {}) if isinstance(meta, dict) else {}
    if isinstance(a, str):
        a = a.strip()
        if a.upper() == 'MTA' or not a:
            return None
        letters = re.findall(r'\b([A-E])\b', a.upper()) or list(re.findall(r'([A-E])', a.upper()))
        if letters and len(letters) <= 5 and re.fullmatch(r'[A-E,;|\s/orAND]+', a.upper() or 'X'):
            if ' or ' in a.lower() or ';' in a:
                alts = re.split(r'\s+or\s+|;', a)
                idx = [sorted(set(ord(c) - 65 for c in re.findall(r'[A-E]', x.upper()))) for x in alts]
                idx = [i for i in idx if i]
                if not idx:
                    return None
                return ('MSQ', idx[0], None, idx[1:] or None)
            idx = sorted(set(ord(c) - 65 for c in letters))
            idx = [i for i in idx if 0 <= i < max(len(opts), 1)]
            if not idx:
                return None
            return ('MSQ' if len(idx) > 1 else 'MCQ', idx, None, None)
    if isinstance(a, (int, float)) or (isinstance(a, str) and re.fullmatch(r'-?\d+(\.\d+)?', a or '')):
        v = float(a)
        d = tol.get('abs') or 0.01
        return ('NAT', [v], [v - d, v + d], None)
    if isinstance(a, list):
        if a and all(isinstance(x, str) for x in a):
            idx = sorted(set(ord(str(x).strip().upper()[0]) - 65 for x in a))
            idx = [i for i in idx if 0 <= i < max(len(opts), 1)]
            return ('MSQ', idx, None, None) if idx else None
        if a and all(isinstance(x, (int, float)) for x in a):
            return ('NAT', [float(a[0])], [float(min(a)), float(max(a))], None)
    return None

# ----------------------------- build -----------------------------
def build():
    def need(name):
        fp = os.path.join(BASE, name)
        if not os.path.exists(fp):
            sys.exit(f"Missing {name}. It is not bundled with the app - fetch it first, e.g.\n"
                     f"  curl -sL -o data/{name} <url from the 'Rebuilding the archive' section of README.md>\n"
                     f"(The app itself needs none of this: data/pyq.json is already complete.)")
        return json.load(open(fp))

    ani = need('source_anipriyo.json')
    go = need('source_gateqa.json')
    pdfp = json.load(open(os.path.join(BASE, 'pdf_parsed.json'))) if os.path.exists(os.path.join(BASE, 'pdf_parsed.json')) else []
    out = []
    notes = Counter()
    align_report = {}

    # official key authority from my PDF parse: (year, set, qno) -> (type, marks, answer)
    official = {}
    for p in pdfp:
        official[(p['year'], p['set'], p['qno'])] = p

    # ---- GATE 2023: re-anchor the official table, then trust the published key -------
    # parse.py walks the extracted text stream and pairs every "Q.NN" marker with the
    # question that FOLLOWS it.  In the GATE 2023 CS paper the marker is an absolutely
    # positioned block at the top-left of each page that PyMuPDF emits *after* the page
    # footer, so every CS question was paired with the previous page's marker and the
    # whole CS block came out numbered one place early.  Because the answer key is
    # indexed by question number, each question also inherited its neighbour's key -
    # 53 wrong numbers and 45 wrong answers in the paper, while the other seven official
    # papers agree with their key 65/65 at shift 0.
    # Three independent checks pin the correct numbering down:
    #   Q.29 "f(n)=n, g(n)=n^2 - which are TRUE?" key "A, C"  (f is O(g) and o(g))
    #   Q.32 "132 in radix-4, same number in radix-5" key 110  (132_4 = 30 = 110_5)
    #   Q.65 forwarding table, 200.150.68.118 -> interface 3   (longest prefix match /24)
    # Re-extracting the PDF by block geometry gives exactly Q1-Q65, 100 marks and the
    # key's own type sequence (see official2023.py), which is what this repair encodes.
    OFFKEY = os.path.join(BASE, 'official_keys.json')      # published keys, no PyMuPDF needed
    okeys = json.load(open(OFFKEY))['papers'] if os.path.exists(OFFKEY) else {}

    def key_of(year, setn, qno):
        st = {'None': 'CS', None: 'CS', 'CS': 'CS', 'CS-1': 'CS-1', 'CS-2': 'CS-2',
              '1': 'CS-1', '2': 'CS-2'}.get(str(setn), str(setn))
        for cand in dict.fromkeys([st, 'CS', 'CS-1', 'CS-2']):
            tab = okeys.get(f'{year}|{cand}')
            if tab and str(qno) in tab:
                return tab[str(qno)]
        return None

    _k23 = {int(n): v for n, v in (okeys.get('2023|CS') or {}).items()}
    if not _k23:
        print('WARN: data/official_keys.json is missing - the 2023 re-anchor was skipped.'
              ' Regenerate it with: cd data && python3 export_keys.py')
    if _k23:
        for (y, st, qn) in list(official):
            if y != 2023 or st != 'CS':
                continue
            r = official.pop((y, st, qn))
            if not plain(r.get('q')):
                notes['2023: dropped empty parse row'] += 1
                continue
            new = qn if qn <= 10 else qn + 1          # GA keeps its number, CS shifts up one
            k = _k23.get(new)
            if not k:
                notes['2023: dropped parse row with no key entry'] += 1
                continue
            r['qno'] = new
            r['qno_parse'] = qn
            r['type'], r['marks'] = k['type'], k['marks']
            kind, val = _parse_key(k['key'])
            if kind == 'letters':
                r['answer'] = sorted(val)
            elif kind == 'altsets':
                r['answer'] = {'alts': val}
            elif kind == 'numeric':
                r['answer'] = {'range': [val[0], val[1]]}
            elif kind == 'numalts':
                r['answer'] = {'ranges': [list(x) for x in val]}
            else:                                     # marks to all - no key to practise
                r['answer'] = None
                r['key_mta'] = True
            if k['type'] == 'NAT':
                r['options'] = []                     # the PDF text layer had no options here
            official[(y, st, new)] = r
            notes['2023: official number re-anchored to the paper'] += 1

    def letters(idx, n=0):
        return ''.join(chr(65 + i) for i in idx)

    for q in ani['questions']:
        text = clean_html(q['text'])
        opts = [clean_html(o) for o in (q.get('options') or [])]
        typ = q['type']
        ans = q.get('answer') or {}
        rng = None
        if typ == 'NAT':
            lo, hi = ans.get('min'), ans.get('max')
            if lo is None or hi is None:
                notes['anipriyo: NAT without range'] += 1
                continue
            mid = (float(lo) + float(hi)) / 2
            answer = [round(mid, 6)]
            rng = [float(lo), float(hi)]
        else:
            key = 'correctSet' if typ == 'MSQ' else 'correct'
            val = ans.get(key)
            if val is None:
                notes['anipriyo: missing answer'] += 1
                continue
            answer = sorted(val) if isinstance(val, list) else [int(val)]
            answer = [i for i in answer if i < max(len(opts), 1)]
            if not answer:
                notes['anipriyo: bad answer index'] += 1
                continue
            if typ != 'MSQ' and len(answer) > 1:
                typ = 'MSQ'
        if typ in ('MCQ', 'MSQ') and len(opts) < 2:
            notes['anipriyo: optionless MCQ'] += 1
            continue
        # anipriyo numbers CS 1-55 then GA 56-65; official papers run GA Q1-Q10, CS Q11-Q65
        num = int(q['number'])
        qno = (num - 55) if q.get('section') == 'GA' else (num + 10)
        setn = str(q['set']) if q.get('set') else None
        # official IIT key cross-check (2021-2026) — only when the question text actually matches
        off = None
        if q['year'] >= 2021:
            cands = [f"CS-{setn}", 'CS-1', 'CS-2', 'CS'] if setn else ['CS', 'CS-1', 'CS-2']
            best = 0.0
            for cand in dict.fromkeys(cands):
                o = official.get((q['year'], cand, qno))
                if not o:
                    continue
                s = sim(text, o['q'])
                if s > best:
                    best, off = s, o
            if off and best < 0.55:
                notes['official key: text did not match (skipped)'] += 1
                off = None
        subject = SUBJ_MAP.get(q.get('subject'), 'MA')
        if q.get('section') == 'GA':
            subject = 'GA'
        marks = int(q.get('marks') or 1)
        diff = 'Hard' if marks == 2 else 'Medium'
        exp = clean_html(q.get('solution') or '')
        notes[f"anipriyo:{q['year']}"] += 1
        out.append({
            'id': len(out) + 1, 'year': int(q['year']), 'set': setn, 'qno': qno,
            'subject': subject, 'section': 'GA' if q.get('section') == 'GA' else 'CS',
            'marks': marks, 'type': typ, 'difficulty': diff, 'q': text, 'options': opts,
            'answer': answer, 'range': rng, 'alt': None, 'exp': exp,
            'topic': q.get('topic') or '', 'fig': bool(re.search(r'<img', text)),
            'src': q.get('go_url') or '', 'syllabus': q.get('in_syllabus', True),
        })
        if off:
            rec = out[-1]
            if (off.get('type') or '').upper() not in ('', typ):
                notes[f"official key type {off['type']} vs source {typ}"] += 1
                rec['type'] = off['type']
            if off.get('marks') and off['marks'] != marks:
                notes['official key marks differ'] += 1
                rec['marks'] = int(off['marks'])
            oa = off.get('answer')
            if rec['type'] == 'NAT':
                if isinstance(oa, dict) and oa.get('ranges'):
                    rec['ranges'] = [list(map(float, r)) for r in oa['ranges']]
                    rec['range'] = rec['ranges'][0]
                    rec['answer'] = [round(sum(rec['ranges'][0]) / 2, 6)]
                    rec['checked'] = 'official_iit_key'
                    notes['official key NAT has multiple accepted ranges'] += 1
                elif isinstance(oa, dict) and oa.get('range'):
                    lo, hi = oa['range']
                    if rng and (abs(lo - rng[0]) > 1e-6 or abs(hi - rng[1]) > 1e-6):
                        notes['official key NAT range differs'] += 1
                        rec['range'] = [lo, hi]
                        rec['answer'] = [round((lo + hi) / 2, 6)]
                    rec['checked'] = 'official_iit_key'
            elif isinstance(oa, dict) and oa.get('alts'):
                alts = [sorted(a) for a in oa['alts']]
                rec['answer'] = alts[0]
                rec['alt'] = alts[1:] or None
                rec['type'] = 'MSQ' if len(alts[0]) > 1 else rec['type']
                rec['checked'] = 'official_iit_key'
                notes['official key MSQ with alternative answer sets'] += 1
            elif isinstance(oa, list) and sorted(oa) != sorted(rec['answer']):
                notes['official key ANSWER applied (source disagreed)'] += 1
                rec['answer'] = sorted(oa)
                rec['checked'] = 'official_iit_key'
            else:
                rec['checked'] = 'official_iit_key'

    for q in go:
        year, setn, rawqno, branch = go_year_set_title(q)
        if not year or year >= 2014:
            continue
        scope = q.get('paper_scope')
        if scope not in ('official_cse', 'core'):
            notes[f'gateqa skipped scope {scope}'] += 1
            continue
        text, opts = parse_go(q)
        if not text or len(plain(text)) < 12:
            notes['gateqa empty text'] += 1
            continue
        raw_type = (q.get('type') or '').upper()
        if raw_type == 'MULTI_NAT':
            notes['gateqa skip MULTI_NAT'] += 1
            continue
        na = norm_answer(q, opts, raw_type)
        if not na:
            # "MTA" = Marks To All: the question WAS in the paper, but the institute
            # awarded full marks to every candidate (a cancelled or ambiguous question).
            # It is a real previous-year question, so keep it and let the app show it as
            # "marks to all" instead of silently dropping a numbered question from the paper.
            if str(q.get('answer') or '').strip().upper() == 'MTA':
                mm0 = re.match(r'^(\d+)', rawqno)
                out.append({
                    'id': len(out) + 1, 'year': int(year), 'set': (setn if setn and setn != '1' else None),
                    'qno': int(mm0.group(1)) if mm0 else 0, 'qno_label': rawqno,
                    'subject': go_subject(q, text),
                    'section': 'GA' if go_subject(q, text) == 'GA' else 'CS',
                    'marks': 2 if ('two-marks' in ' '.join(t.lower() for t in (q.get('tags') or []))) else 1,
                    # no options in the paper -> it was a numerical-answer question that the
                    # institute cancelled, so keep the real type and just carry the MTA flag
                    'type': 'NAT' if len(opts) < 2 else 'MCQ', 'difficulty': 'Medium',
                    'q': text, 'options': opts if len(opts) >= 2 else [],
                    'answer': [], 'range': None, 'alt': None, 'exp': '', 'topic': '',
                    'fig': bool(re.search(r'<img', text)), 'src': q.get('link') or '',
                    'syllabus': True, 'mta': True,
                })
                notes['gateqa MTA kept as marks-to-all'] += 1
                notes[f'gateqa:{year}'] += 1
                continue
            notes['gateqa skip ungradeable/MTA'] += 1
            continue
        typ, answer, rng, alt = na
        if typ in ('MCQ', 'MSQ') and len(opts) < 2:
            typ = 'NAT'
            answer = [float(answer[0])] if answer and isinstance(answer[0], int) and not rng else answer
            if not rng:
                notes['gateqa MCQ without options'] += 1
                continue
        tags = set(t.lower() for t in (q.get('tags') or []))
        marks = 2 if ('two-marks' in tags or 'two-mark' in tags) else 1
        subject = go_subject(q, text)
        diff = 'Easy' if 'easy' in tags else ('Hard' if 'hard' in tags else ('Medium' if 'medium' in tags else ('Hard' if marks == 2 else 'Medium')))
        mm = re.match(r'^(\d+)', rawqno)
        qno = int(mm.group(1)) if mm else 0
        setn = setn if setn and setn != '1' else None
        if year in (2014, 2015, 2016, 2017) or (q.get('cse_set') or 0) > 1:
            setn = setn or '1'
        out.append({
            'id': len(out) + 1, 'year': int(year), 'set': setn, 'qno': qno,
            'qno_label': rawqno, 'subject': subject,
            'section': 'GA' if subject == 'GA' else 'CS', 'marks': marks,
            'type': typ, 'difficulty': diff, 'q': text, 'options': opts if typ != 'NAT' else [],
            'answer': answer, 'range': rng, 'alt': alt, 'exp': '', 'topic': '',
            'fig': bool(re.search(r'<img', text)), 'src': q.get('link') or '',
            'syllabus': True,
        })
        notes[f'gateqa:{year}'] += 1

    # ---- align with the official PDFs: real paper order, marks, types and keys ----
    PDF_SUBJ = {'GA': 'GA', 'COA': 'COA', 'PDS': 'PDS', 'ALGO': 'ALGO', 'CN': 'CN', 'DL': 'DL',
                'TOC': 'TOC', 'OS': 'OS', 'DBMS': 'DBMS', 'CD': 'CD', 'EM': 'MA', 'MA': 'MA',
                'CD': 'CD', 'CS': None}
    if pdfp:
        try:
            from parse import classify_subject
        except Exception:
            classify_subject = lambda t: 'CS'
        groups = defaultdict(list)
        for r in out:
            if r['year'] >= 2021 and r.get('src') is not None and r['id'] <= len(ani['questions']):
                groups[(r['year'], r.get('set'))].append(r)
        for (year, setn), recs in groups.items():
            pdf_sets = {'1': ['CS-1'], '2': ['CS-2'], None: ['CS'], 'None': ['CS']}
            cands_sets = pdf_sets.get(str(setn), ['CS-1', 'CS-2', 'CS'])
            offs = [o for (y, st, qn), o in official.items() if y == year and st in cands_sets]
            if not offs:
                continue
            pairs = []
            for i, r in enumerate(recs):
                for o in offs:
                    pairs.append((sim(r['q'], o['q']), i, o['qno']))
            pairs.sort(reverse=True)
            used_r, used_o, mapping = set(), set(), {}
            for sc, i, qno in pairs:
                if sc < 0.55 or i in used_r or qno in used_o:
                    continue
                used_r.add(i); used_o.add(qno); mapping[i] = (qno, sc)
            for i, (qno, sc) in mapping.items():
                r = recs[i]
                o = next(x for x in offs if x['qno'] == qno)
                r['qno'] = qno
                if o.get('marks'):
                    r['marks'] = int(o['marks'])
                if o.get('type'):
                    r['type'] = o['type']
                oa = o.get('answer')
                if r['type'] == 'NAT':
                    if isinstance(oa, dict) and oa.get('ranges'):
                        r['ranges'] = [list(map(float, x)) for x in oa['ranges']]
                        r['range'] = r['ranges'][0]
                        r['answer'] = [round(sum(r['ranges'][0]) / 2, 6)]
                    elif isinstance(oa, dict) and oa.get('range'):
                        r['range'] = [float(x) for x in oa['range']]
                        r['answer'] = [round(sum(r['range']) / 2, 6)]
                        r.pop('ranges', None)
                elif isinstance(oa, dict) and oa.get('alts'):
                    alts = [sorted(a) for a in oa['alts']]
                    r['answer'] = alts[0]
                    r['alt'] = alts[1:] or None
                    r['type'] = 'MSQ'
                    notes['official key MSQ with alternative answer sets'] += 1
                elif isinstance(oa, list):
                    if sorted(oa) != sorted(r['answer']):
                        notes['official key ANSWER applied (source disagreed)'] += 1
                        r['answer'] = sorted(oa)
                        if len(oa) > 1:
                            r['type'] = 'MSQ'
                if o.get('key_mta'):
                    # the institute awarded full marks to everyone: no option is "correct"
                    r['mta'] = True
                    r['answer'] = []
                    r['alt'] = None
                r['checked'] = 'official_iit_key'
                if len(opts := r.get('options') or []) < 2 and r['type'] != 'NAT':
                    r['options'] = o.get('options') or r['options']
            # unaligned records whose computed number clashes with a confirmed official
            # number keep no number at all: they stay searchable in subject/topic mode but
            # never pretend to be a numbered question in the paper.  (This is where GATE 2023
            # archive id 1041 - official Q11 - sat before the key audit re-anchored it.)
            taken = set(used_o)
            for j, r in enumerate(recs):
                if j in mapping:
                    continue
                if r['qno'] in taken:
                    r['qno_alt'] = r['qno']
                    r['qno'] = None
            align_report[f'aligned {year} {setn}'] = f'{len(mapping)}/{len(offs)} official questions matched'
            # official questions absent from the source bank -> add them straight from the PDF
            for o in offs:
                if o['qno'] in used_o:
                    continue
                subj = PDF_SUBJ.get(o.get('subject'))
                if not subj:
                    cs = classify_subject(o['q'])
                    subj = {'CS': 'MA'}.get(cs, cs if cs in SUBJ_MAP.values() else 'MA')
                oa = o.get('answer')
                if isinstance(oa, dict) and oa.get('range'):
                    rng = [float(x) for x in oa['range']]; ans = [round(sum(rng) / 2, 6)]
                elif isinstance(oa, dict) and oa.get('ranges'):
                    rng = list(map(float, oa['ranges'][0])); ans = [round(sum(rng) / 2, 6)]
                elif isinstance(oa, list):
                    rng = None; ans = sorted(oa)
                else:
                    continue
                typ = o.get('type') or ('NAT' if not o.get('options') else 'MCQ')
                if typ in ('MCQ', 'MSQ') and len(o.get('options') or []) < 2:
                    # options were a figure in the scan -> not practiceable, skip
                    k = f'skipped unusable official {year} {setn}'
                    align_report[k] = align_report.get(k, 0) + 1
                    continue
                out.append({
                    'id': 0, 'year': int(year), 'set': setn, 'qno': int(o['qno']),
                    'subject': subj, 'section': 'GA' if o['qno'] <= 10 else 'CS',
                    'marks': int(o.get('marks') or 1), 'type': typ,
                    'difficulty': 'Hard' if (o.get('marks') or 1) == 2 else 'Medium',
                    'q': o['q'], 'options': o.get('options') or [], 'answer': ans,
                    'range': rng if typ == 'NAT' else None, 'ranges': None, 'alt': None,
                    'exp': '', 'topic': '', 'fig': False, 'src': '',
                    'syllabus': True, 'checked': 'official_iit_key',
                })
                align_report[f'added from official PDF {year} {setn}'] = align_report.get(f'added from official PDF {year} {setn}', 0) + 1

    # legacy papers number questions per section in the corpus -> make them sequential
    byp = defaultdict(list)
    for r in out:
        if r['year'] < 2021:
            byp[(r['year'], str(r.get('set')))].append(r)
    for k, recs in byp.items():
        nums = [r['qno'] for r in recs]
        if len(set(nums)) == len(nums):
            continue
        for i, r in enumerate(recs, 1):
            r['qno_label'] = str(r.get('qno'))
            r['qno'] = i

    # dedupe signature within same year+set (GateQA lists some questions twice)
    seen = set()
    final = []
    for r in out:
        k = (r['year'], r.get('set'), r.get('qno'), plain(r['q'])[:60])
        if k in seen:
            notes['duplicate (year,set,qno,text)'] += 1
            continue
        seen.add(k)
        final.append(r)

    # cross-paper duplicate signature (same question asked in two sets/years)
    groups = defaultdict(list)
    for r in final:
        groups[sig(r['q'])].append(r['id'])
    for g, ids in groups.items():
        if len(ids) > 1:
            for r in final:
                if r['id'] in ids:
                    r['dup'] = g[:16]

    # ---- final integrity pass: never ship an ungradeable question ----
    clean = []
    for r in final:
        if not plain(r['q']):
            notes['dropped: empty question text'] += 1
            continue
        if r.get('mta'):
            # marks to all: keep the question, drop any half-parsed option list, no key
            r['answer'] = []
            r['alt'] = None
            r['range'] = None
            r['ranges'] = None
            kept_opts = [o for o in (r['options'] or []) if plain(o)][:5]
            if len(kept_opts) >= 2:
                r['options'] = kept_opts
                if r['type'] != 'NAT':
                    r['type'] = 'MCQ'
            else:
                r['options'] = []
                r['type'] = 'NAT'
            clean.append(r)
            continue
        if r['type'] in ('MCQ', 'MSQ'):
            o = official.get((r['year'], {'1': 'CS-1', '2': 'CS-2'}.get(str(r.get('set')), 'CS'), r.get('qno'))) \
                if r['year'] >= 2021 else None
            if len(r['options'] or []) < 2 and o and len(o.get('options') or []) >= 2:
                r['options'] = o['options']
                notes['repaired options from official PDF'] += 1
            if len(r['options'] or []) < 2:
                notes['dropped: no usable options (figure-only question)'] += 1
                continue
            r['answer'] = [i for i in r['answer'] if isinstance(i, int) and 0 <= i < len(r['options'])]
            if not r['answer']:
                notes['dropped: answer outside option range'] += 1
                continue
            if r.get('alt'):
                r['alt'] = [a for a in r['alt'] if all(0 <= i < len(r['options']) for i in a)] or None
            if r['type'] == 'MCQ' and len(r['answer']) > 1:
                r['type'] = 'MSQ'
        else:
            if r.get('ranges'):
                r['ranges'] = [[float(a), float(b)] for a, b in r['ranges']]
                r['range'] = r['ranges'][0]
                r['answer'] = [round(sum(r['ranges'][0]) / 2, 6)]
            elif not r.get('range') and not (r['answer'] and isinstance(r['answer'][0], (int, float))):
                notes['dropped: NAT without value'] += 1
                continue
        clean.append(r)
    final = clean

    for i, r in enumerate(final, 1):
        r['id'] = i

    # ---- key audit: prove the shipped bank agrees with the published IIT keys --------
    # Every question whose number appears in an official answer key is re-checked here and
    # the per-paper result is written into meta.key_audit, so the claim "the answers are the
    # IIT keys" is something a reader can verify (node test_keys.js does the same check
    # independently, from data/official_keys.json, without rebuilding anything).
    key_audit = {}
    for paper, tab in okeys.items():
        yr, st = paper.split('|')
        aset = {'CS': (None, 'None', ''), 'CS-1': ('1', 1), 'CS-2': ('2', 2)}[st]
        rows = {r.get('qno'): r for r in final
                if str(r['year']) == yr and str(r.get('set')) in [str(x) for x in aset]}
        res = {'questions': len(rows), 'type_ok': 0, 'marks_ok': 0, 'answer_ok': 0,
               'missing': [], 'mismatch': []}
        for qn in range(1, 66):
            k = tab.get(str(qn))
            r = rows.get(qn)
            if r is None:
                res['missing'].append(qn)
                continue
            kind, val = _parse_key(k['key'])
            if r.get('type') == k['type']:
                res['type_ok'] += 1
            if int(r.get('marks') or 0) == int(k['marks'] or 0):
                res['marks_ok'] += 1
            ok = False
            if kind == 'mta':
                ok = bool(r.get('mta'))
            elif kind == 'letters':
                ok = sorted(r.get('answer') or []) == sorted(val)
            elif kind == 'altsets':
                got = sorted(r.get('answer') or [])
                # "A, C, D or C, D" - either set is officially correct
                ok = any(got == sorted(a) for a in val) or any(
                    got == sorted(a) for a in (r.get('alt') or []))
            elif kind == 'numeric':
                got = (r.get('answer') or [None])[0]
                ok = got is not None and (val[0] - 1e-6) <= got <= (val[1] + 1e-6)
            elif kind == 'numalts':
                got = (r.get('answer') or [None])[0]
                ok = got is not None and any(v[0] - 1e-6 <= got <= v[1] + 1e-6 for v in val)
            if ok:
                res['answer_ok'] += 1
                # agreement with the published key is a stronger claim than the fuzzy text
                # match that set this flag before, so the audit overwrites it from the key.
                r['checked'] = 'official_iit_key'
            else:
                res['mismatch'].append({'qno': qn, 'key': k['key'], 'stored': r.get('answer')})
        res['marks_total'] = sum(int(r.get('marks') or 0) for r in rows.values() if r)
        key_audit[paper] = res
        flag = 'OK ' if (res['type_ok'] == 65 and res['marks_ok'] == 65
                         and res['answer_ok'] + len(res['missing']) == 65) else 'CHECK'
        print(f"  key audit {paper:<9} {flag} rows {res['questions']:>2}/65 "
              f"type {res['type_ok']}/65 marks {res['marks_ok']}/65 "
              f"answer {res['answer_ok']}/65 missing {res['missing']} "
              f"total-marks {res['marks_total']}")

    years = Counter(r['year'] for r in final)
    subs = Counter(r['subject'] for r in final)
    types = Counter(r['type'] for r in final)
    meta = {
        'key_audit': key_audit,
        'author': 'Ashutosh Yadav',
        'repo': 'AshutoshYadav-75',
        'repository': 'https://github.com/AshutoshYadav-75',
        'license': 'Source-available, personal non-commercial use only - see LICENSE',
        'notice': 'Do not strip these fields. Questions (c) IIT / NCB-GATE; unofficial study aid.',
        'generated': '2026-12-29',
        'version': 'gate-cse-pyq-archive-v4',
        'total': len(final),
        'years': {str(k): v for k, v in sorted(years.items())},
        'subjects': dict(subs.most_common()),
        'types': dict(types),
        'papers': sorted({(r['year'], r.get('set')) for r in final if r.get('qno')}),
        'notes': dict(notes.most_common(90)),
        'alignment': align_report,
        'sources': ['Official IIT GATE CS question papers & answer keys (gate2027.iitm.ac.in)',
                    'GATE Overflow CSE corpus 1987-2013', 'practicepaper.in structured bank 2014-2026'],
    }
    payload = {'meta': meta, 'questions': final}
    json.dump(payload, open(os.path.join(BASE, 'pyq.json'), 'w'), ensure_ascii=False)
    # mirror as a classic script so a file:// page (double-clicked index.html) can still load it
    with open(os.path.join(BASE, 'pyq.js'), 'w', encoding='utf-8') as f:
        f.write('/* Generated from pyq.json - do not edit; run build_archive.py. */\n')
        f.write('window.PYQ_ARCHIVE = ')
        json.dump(payload, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print('TOTAL', len(final))
    print('years', dict(sorted(years.items())))
    print('subjects', dict(subs.most_common()))
    print('types', dict(types))
    print('with figures', sum(1 for r in final if r['fig']))
    print('with solution', sum(1 for r in final if r['exp']))
    print('notes', dict(notes.most_common(20)))
    for k, v in sorted(align_report.items()): print('  ', k, '::', v)
    print('meta written')

if __name__ == '__main__':
    build()
